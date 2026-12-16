"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype G — Porous Wind-Portal / Split-Core Tower.

Lineage: Pearl River Tower (309.6 m, wind-scoop portals at F24/F48) / Lucheng Square / Hanoi Finance Tower.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (broadside concave aerodynamic profile, twin wind-relief portal voids
at mechanical tiers with flanking structural piers, split dual RC cores, portal bridge trusses).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_g_wind_portal.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy


DEFAULT_PARAMS = {
    "height_m": 310.0,
    "base_w": 63.0,
    "base_d": 31.5,
    "taper": 0.85,
    "f2f": 4.2,
    "podium_h": 25.2,
    "occ_h": 290.0,
    "bay_m": 9.0,
    "mullion_m": 1.5,
    "mech_floors": [24, 48],
    "sky_lobbies": [36],
    "core_ratio": 0.22,
}


def normalize_params(raw: dict | None) -> dict:
    p = dict(DEFAULT_PARAMS)
    if not raw:
        return p
    if "inputs" in raw and "parametric_3d_bounds" in raw:
        inp = raw["inputs"]
        geo = raw["geometry_and_ratios"]
        p3 = raw["parametric_3d_bounds"]
        cv = raw["core_and_vertical_transit"]
        bw, bd = p3["base_footprint_m"]
        tw, _ = p3["top_footprint_m"]
        # Ensure broadside aspect ratio >= 1.5 for wind-portal efficiency
        w_val = max(float(bw), float(bd))
        d_val = min(float(bw), float(bd))
        if w_val / max(1.0, d_val) < 1.5:
            w_val = round(w_val * 1.25, 2)
            d_val = round(d_val * 0.78, 2)
        p.update({
            "height_m": float(inp["height_m"]),
            "base_w": w_val,
            "base_d": d_val,
            "taper": round(float(tw) / float(bw), 4),
            "f2f": float(geo["typical_floor_to_floor_m"]),
            "podium_h": float(geo["podium_height_m"]),
            "occ_h": float(geo["occupied_height_m"]),
            "bay_m": float(p3["structural_bay_grid_m"]),
            "mullion_m": float(p3["curtain_wall_mullion_pitch_m"]),
            "mech_floors": list(geo.get("mech_refuge_floors") or [24, 48]),
            "sky_lobbies": list(cv.get("recommended_sky_lobby_floors") or []),
            "core_ratio": float(cv.get("target_core_to_floor_ratio", 0.22)),
        })
    else:
        p.update(raw)
    return p


def get_or_create_collection(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def make_material(name: str, base_color: tuple, metallic: float, roughness: float, transmission: float = 0.0, ior: float = 1.45):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    return mat


def create_mesh_object(name: str, bm: bmesh.types.BMesh, col, mat) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def bridge_vertex_rings(bm: bmesh.types.BMesh, ring_a: list, ring_b: list):
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))


def add_loft_rings(bm: bmesh.types.BMesh, r0: list, z0: float, r1: list, z1: float, cap_bot: bool = True, cap_top: bool = True):
    v0 = [bm.verts.new((x, y, z0)) for x, y in r0]
    v1 = [bm.verts.new((x, y, z1)) for x, y in r1]
    bridge_vertex_rings(bm, v0, v1)
    if cap_bot:
        bm.faces.new(list(reversed(v0)))
    if cap_top:
        bm.faces.new(v1)


def sculpted_broad_ring(hw: float, hd: float, scoop_depth: float = 1.6, segs_x: int = 8) -> list[tuple[float, float]]:
    """Return CCW (x, y) vertices for a broadside aerodynamic wind-scoop profile."""
    pts = []
    # South windward concave face (-Y)
    for i in range(segs_x + 1):
        t = -1.0 + 2.0 * (i / segs_x)
        x = hw * t
        y = -hd + scoop_depth * (1.0 - t * t)
        pts.append((x, y))
    # East rounded end
    pts.append((hw + 0.55, 0.0))
    # North leeward subtly curved face (+Y)
    for i in range(segs_x, -1, -1):
        t = -1.0 + 2.0 * (i / segs_x)
        x = hw * t
        y = hd - (scoop_depth * 0.45) * (1.0 - t * t)
        pts.append((x, y))
    # West rounded end
    pts.append((-(hw + 0.55), 0.0))
    return pts


def pier_ring(x_min: float, x_max: float, hd: float) -> list[tuple[float, float]]:
    return [(x_min, -hd), (x_max, -hd), (x_max, hd), (x_min, hd)]


def half_extents_at_z(z: float, p: dict) -> tuple[float, float]:
    u = max(0.0, min(1.0, z / p["height_m"]))
    sc = 1.0 - (1.0 - p["taper"]) * u
    return 0.5 * p["base_w"] * sc, 0.5 * p["base_d"] * sc


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype G porous wind-portal tower across 4 clean collections."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeG_WindPortal")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_G_DoubleSkin_Glass", (0.55, 0.72, 0.80), metallic=0.12, roughness=0.05, transmission=0.52, ior=1.52)
    mat_slab = make_material("SOM_G_Concrete", (0.70, 0.69, 0.66), metallic=0.0, roughness=0.72)
    mat_steel = make_material("SOM_G_Portal_TrussSteel", (0.16, 0.19, 0.23), metallic=0.84, roughness=0.32)
    mat_fin = make_material("SOM_G_Solar_Fin", (0.76, 0.78, 0.81), metallic=0.88, roughness=0.28)
    mat_portal = make_material("SOM_G_Portal_Lining", (0.10, 0.13, 0.16), metallic=0.65, roughness=0.48)

    n_floors = max(18, round(p["occ_h"] / p["f2f"]))
    shaft_top_z = n_floors * p["f2f"]
    # Two 2-story aerodynamic wind portals at ~35% and ~68% height
    p1_fl = max(6, round(n_floors * 0.34))
    p2_fl = max(p1_fl + 8, round(n_floors * 0.68))
    portal_ranges = [(p1_fl, min(n_floors - 4, p1_fl + 2)), (p2_fl, min(n_floors - 2, p2_fl + 2))]
    portal_floors = set()
    for a, b in portal_ranges:
        for fl in range(a, b):
            portal_floors.add(fl)

    # 1. 01_Massing_Volumes: Closed watertight shaft segments separated cleanly by open wind-portal piers
    bm_mass = bmesh.new()
    # Partition floors into contiguous solid runs vs portal runs
    segments = []
    cur_type = None
    cur_start = 0
    for fl in range(n_floors):
        t = "portal" if fl in portal_floors else "solid"
        if t != cur_type:
            if cur_type is not None:
                segments.append((cur_type, cur_start, fl))
            cur_type = t
            cur_start = fl
    segments.append((cur_type, cur_start, n_floors))

    for seg_type, f0, f1 in segments:
        z0, z1 = f0 * p["f2f"], f1 * p["f2f"]
        hw0, hd0 = half_extents_at_z(z0, p)
        hw1, hd1 = half_extents_at_z(z1, p)
        if seg_type == "solid":
            # Loft solid shaft segment smoothly floor-by-floor as a closed watertight volume
            prev_v = None
            for fl in range(f0, f1):
                za, zb = fl * p["f2f"], (fl + 1) * p["f2f"]
                hwa, hda = half_extents_at_z(za, p)
                hwb, hdb = half_extents_at_z(zb, p)
                ra = sculpted_broad_ring(hwa, hda)
                rb = sculpted_broad_ring(hwb, hdb)
                if prev_v is None:
                    v0 = [bm_mass.verts.new((x, y, za)) for x, y in ra]
                    bm_mass.faces.new(list(reversed(v0)))
                else:
                    v0 = prev_v
                v1 = [bm_mass.verts.new((x, y, zb)) for x, y in rb]
                bridge_vertex_rings(bm_mass, v0, v1)
                prev_v = v1
            bm_mass.faces.new(prev_v)
        else:
            # Portal tier: 3 watertight piers (West wing, Center spine, East wing) creating 2 clean open wind portals
            for x0_f, x1_f in ((-1.0, -0.58), (-0.12, 0.12), (0.58, 1.0)):
                r_b = pier_ring(hw0 * x0_f, hw0 * x1_f, hd0 * 0.94)
                r_t = pier_ring(hw1 * x0_f, hw1 * x1_f, hd1 * 0.94)
                add_loft_rings(bm_mass, r_b, z0, r_t, z1, cap_bot=True, cap_top=True)

    # Open porous crown frame (occ_h to height_m)
    crown_top_z = max(p["height_m"], shaft_top_z + 6.0)
    hw_c0, hd_c0 = half_extents_at_z(shaft_top_z, p)
    hw_c1, hd_c1 = half_extents_at_z(crown_top_z, p)
    # West and East crown piers + crown cap beam leaving open wind-bleed slot in crown
    for x0_f, x1_f in ((-0.95, -0.58), (0.58, 0.95)):
        add_loft_rings(
            bm_mass,
            pier_ring(hw_c0 * x0_f, hw_c0 * x1_f, hd_c0 * 0.90), shaft_top_z,
            pier_ring(hw_c1 * x0_f, hw_c1 * x1_f, hd_c1 * 0.85), crown_top_z - 2.2,
            cap_bot=True, cap_top=True,
        )
    add_loft_rings(
        bm_mass,
        sculpted_broad_ring(hw_c1 * 0.96, hd_c1 * 0.88, scoop_depth=0.9), crown_top_z - 2.2,
        sculpted_broad_ring(hw_c1 * 0.92, hd_c1 * 0.84, scoop_depth=0.9), crown_top_z,
        cap_bot=True, cap_top=True,
    )
    obj_mass = create_mesh_object("SOM_G_WindPortal_Massing", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Split dual RC cores tucked cleanly inside West/East wing piers + floor slabs
    bm_core = bmesh.new()
    core_area_each = 0.5 * p["base_w"] * p["base_d"] * p["core_ratio"]
    core_w = math.sqrt(core_area_each * 1.15)
    core_d = core_area_each / core_w
    for sx in (-1.0, 1.0):
        cx = sx * p["base_w"] * 0.36
        add_loft_rings(
            bm_core,
            pier_ring(cx - core_w * 0.5, cx + core_w * 0.5, core_d * 0.5), 0.0,
            pier_ring(cx - core_w * 0.42, cx + core_w * 0.42, core_d * 0.44), shaft_top_z,
            cap_bot=True, cap_top=True,
        )

    slab_t = 0.24
    for fl in range(1, n_floors + 1):
        if (fl - 1) in portal_floors:
            continue
        zt = fl * p["f2f"]
        hw, hd = half_extents_at_z(zt, p)
        ring = sculpted_broad_ring(hw - 0.18, hd - 0.18)
        add_loft_rings(bm_core, ring, zt - slab_t, ring, zt, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_G_SplitCores_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: Perimeter columns + deep portal bridge transfer trusses above/below every portal
    bm_str = bmesh.new()
    hw_b, hd_b = half_extents_at_z(0.0, p)
    hw_t, hd_t = half_extents_at_z(shaft_top_z, p)
    col_fracs = [-0.90, -0.64, -0.10, 0.10, 0.64, 0.90]
    for fr in col_fracs:
        for sy in (-1.0, 1.0):
            x0, y0 = fr * hw_b, sy * (hd_b * 0.86)
            x1, y1 = fr * hw_t, sy * (hd_t * 0.86)
            add_loft_rings(
                bm_str,
                [(x0 - 0.55, y0 - 0.55), (x0 + 0.55, y0 - 0.55), (x0 + 0.55, y0 + 0.55), (x0 - 0.55, y0 + 0.55)], 0.0,
                [(x1 - 0.40, y1 - 0.40), (x1 + 0.40, y1 - 0.40), (x1 + 0.40, y1 + 0.40), (x1 - 0.40, y1 + 0.40)], shaft_top_z,
                cap_bot=True, cap_top=True,
            )

    for a, b in portal_ranges:
        for z_truss in (a * p["f2f"] - 1.2, b * p["f2f"]):
            hw, hd = half_extents_at_z(z_truss, p)
            r_tr = pier_ring(-hw * 0.96, hw * 0.96, hd * 0.90)
            add_loft_rings(bm_str, r_tr, z_truss, r_tr, z_truss + 1.2, cap_bot=True, cap_top=True)
    obj_str = create_mesh_object("SOM_G_Portal_Trusses_And_Cols", bm_str, c_str, mat_steel)

    # 4. 04_Facade_Tectonics: Horizontal solar shading fins + bell-mouth aerodynamic portal frame linings
    bm_fin = bmesh.new()
    bm_port = bmesh.new()
    for fl in range(1, n_floors):
        if fl in portal_floors or (fl - 1) in portal_floors:
            continue
        zf = fl * p["f2f"]
        hw, hd = half_extents_at_z(zf, p)
        r_out = sculpted_broad_ring(hw + 0.25, hd + 0.25)
        add_loft_rings(bm_fin, r_out, zf - 0.12, r_out, zf + 0.04, cap_bot=True, cap_top=True)

    for a, b in portal_ranges:
        z0, z1 = a * p["f2f"], b * p["f2f"]
        hw0, hd0 = half_extents_at_z(z0, p)
        hw1, hd1 = half_extents_at_z(z1, p)
        # Bell-mouth portal sill & soffit frames lining the 2 aerodynamic openings
        for x0_f, x1_f in ((-0.58, -0.12), (0.12, 0.58)):
            add_loft_rings(bm_port, pier_ring(hw0 * x0_f, hw0 * x1_f, hd0 * 0.98), z0, pier_ring(hw0 * x0_f, hw0 * x1_f, hd0 * 0.98), z0 + 0.45, cap_bot=True, cap_top=True)
            add_loft_rings(bm_port, pier_ring(hw1 * x0_f, hw1 * x1_f, hd1 * 0.98), z1 - 0.45, pier_ring(hw1 * x0_f, hw1 * x1_f, hd1 * 0.98), z1, cap_bot=True, cap_top=True)

    obj_fin = create_mesh_object("SOM_G_Horizontal_SolarFins", bm_fin, c_fac, mat_fin)
    obj_port = create_mesh_object("SOM_G_WindPortal_Linings", bm_port, c_fac, mat_portal)

    created = [obj_mass, obj_core, obj_str, obj_fin, obj_port]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype G — Porous Wind-Portal / Split-Core Tower",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "portal_floor_bands": [[a, b] for a, b in portal_ranges],
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--params-json", type=str, default=None)
    args = parser.parse_args(argv)
    raw = None
    if args.params_json:
        with open(args.params_json, "r", encoding="utf-8-sig") as f:
            raw = json.load(f)
    stats = build_tower(raw)
    print("@@JSON@@" + json.dumps(stats))


if __name__ == "__main__":
    main()
