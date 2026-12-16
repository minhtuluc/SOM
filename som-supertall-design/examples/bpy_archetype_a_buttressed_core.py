"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype A — Tri-Wing Stepped Buttressed Core.

Lineage: Burj Khalifa (828 m) / LCT The Sharp Landmark Tower.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (central hexagonal RC hub, 3 bullnose wings at 0/120/240 deg with
staggered helical setbacks, wing corridor shear walls, stainless vertical fins, telescopic spire).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_a_buttressed_core.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy


DEFAULT_PARAMS = {
    "height_m": 660.0,
    "base_w": 76.0,
    "base_d": 76.0,
    "taper": 0.22,
    "f2f": 3.8,
    "podium_h": 36.0,
    "occ_h": 500.0,
    "bay_m": 9.0,
    "mullion_m": 1.5,
    "mech_floors": [22, 44, 66, 88, 110],
    "sky_lobbies": [37, 68, 100],
    "core_ratio": 0.24,
}


def normalize_params(raw: dict | None) -> dict:
    """Accept either flat parameters or raw JSON output from som_prelim_evaluator.py."""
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
        p.update({
            "height_m": float(inp["height_m"]),
            "base_w": float(bw),
            "base_d": float(bd),
            "taper": round(float(tw) / float(bw), 4),
            "f2f": float(geo["typical_floor_to_floor_m"]),
            "podium_h": float(geo["podium_height_m"]),
            "occ_h": float(geo["occupied_height_m"]),
            "bay_m": float(p3["structural_bay_grid_m"]),
            "mullion_m": float(p3["curtain_wall_mullion_pitch_m"]),
            "mech_floors": list(geo.get("mech_refuge_floors") or []),
            "sky_lobbies": list(cv.get("recommended_sky_lobby_floors") or []),
            "core_ratio": float(cv.get("target_core_to_floor_ratio", 0.24)),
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


def add_loft_rings(bm: bmesh.types.BMesh, r_bot: list, z_bot: float, r_top: list, z_top: float, cap_bot: bool = True, cap_top: bool = True):
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in r_bot]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in r_top]
    bridge_vertex_rings(bm, v_bot, v_top)
    if cap_bot:
        bm.faces.new(list(reversed(v_bot)))
    if cap_top:
        bm.faces.new(v_top)


def hex_ring_pts(radius: float, angle_offset: float = 0.0) -> list[tuple[float, float]]:
    return [
        (radius * math.cos(angle_offset + math.pi * i / 3.0), radius * math.sin(angle_offset + math.pi * i / 3.0))
        for i in range(6)
    ]


def bullnose_wing_pts(reach: float, half_w: float, angle_rad: float, root_x: float = 0.0, arc_segs: int = 8) -> list[tuple[float, float]]:
    """Return CCW (x, y) vertices for one wing lobe extending from root_x to reach with semicircular tip."""
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    cx = max(root_x + 0.5, reach - half_w)
    local = [(root_x, -half_w)]
    for s in range(arc_segs + 1):
        a = -math.pi * 0.5 + math.pi * (s / arc_segs)
        local.append((cx + half_w * math.cos(a), half_w * math.sin(a)))
    local.append((root_x, half_w))
    return [(lx * ca - ly * sa, lx * sa + ly * ca) for lx, ly in local]


def oriented_rect_pts(cx: float, cy: float, sx: float, sy: float, angle_rad: float) -> list[tuple[float, float]]:
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    hx, hy = sx * 0.5, sy * 0.5
    pts = []
    for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
        lx, ly = cx + dx, cy + dy
        pts.append((lx * ca - ly * sa, lx * sa + ly * ca))
    return pts


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype A tri-wing buttressed-core tower across 4 clean collections."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeA_ButtressedCore")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_A_Reflective_Glass", (0.56, 0.70, 0.79), metallic=0.14, roughness=0.06, transmission=0.45, ior=1.52)
    mat_rc = make_material("SOM_A_HighStrength_RC", (0.72, 0.71, 0.68), metallic=0.0, roughness=0.72)
    mat_steel = make_material("SOM_A_Stainless_Fin", (0.78, 0.80, 0.83), metallic=0.90, roughness=0.25)
    mat_louver = make_material("SOM_A_MEP_Louver", (0.12, 0.14, 0.17), metallic=0.55, roughness=0.65)

    n_floors = max(20, round(p["occ_h"] / p["f2f"]))
    shaft_top_z = n_floors * p["f2f"]
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])

    r_base = 0.5 * min(p["base_w"], p["base_d"])
    r_hub = max(5.0, r_base * 0.34)
    wing_hw_base = max(3.5, r_base * 0.22)
    wing_angles = [math.radians(a) for a in (0.0, 120.0, 240.0)]

    # Generate 24 helical staggered setbacks (8 steps per wing, offset by 1/3 cycle)
    steps_per_wing = 8
    wing_tiers = [[] for _ in range(3)]
    for wi in range(3):
        for st in range(steps_per_wing):
            u0 = max(0.0, (st * 3 + wi - 2) / (steps_per_wing * 3 + 1))
            u1 = min(0.96, ((st + 1) * 3 + wi) / (steps_per_wing * 3 + 1))
            if st == 0:
                u0 = 0.0
            if u1 <= u0 + 0.01:
                continue
            decay = 1.0 - 0.72 * ((st + 0.35 * wi) / steps_per_wing) ** 0.92
            reach = max(r_hub + 2.5, r_base * decay)
            hw = wing_hw_base * max(0.55, 1.0 - 0.38 * (st / steps_per_wing))
            z0 = round(u0 * n_floors) * p["f2f"]
            z1 = round(u1 * n_floors) * p["f2f"]
            if z1 > z0:
                wing_tiers[wi].append((z0, z1, reach, hw))

    # 1. 01_Massing_Volumes: Central hexagonal shaft + 3 helically stepped bullnose wing masses + telescopic spire
    bm_mass = bmesh.new()
    # Central hexagonal shaft with bridged MEP insets
    prev_verts = None
    prev_in = None
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        u = z0 / shaft_top_z
        inset = 0.40 if (fl + 1) in mech_set else 0.0
        r_cur0 = max(4.0, r_hub * (1.0 - 0.32 * u) - inset)
        r_cur1 = max(4.0, r_hub * (1.0 - 0.32 * (z1 / shaft_top_z)) - inset)
        p0 = hex_ring_pts(r_cur0)
        p1 = hex_ring_pts(r_cur1)
        if prev_verts is None:
            v0 = [bm_mass.verts.new((x, y, z0)) for x, y in p0]
            bm_mass.faces.new(list(reversed(v0)))
        elif abs(inset - prev_in) > 1e-6:
            v0 = [bm_mass.verts.new((x, y, z0)) for x, y in p0]
            bridge_vertex_rings(bm_mass, prev_verts, v0)
        else:
            v0 = prev_verts
        v1 = [bm_mass.verts.new((x, y, z1)) for x, y in p1]
        bridge_vertex_rings(bm_mass, v0, v1)
        prev_verts = v1
        prev_in = inset
    bm_mass.faces.new(prev_verts)

    # 3 Helically stepped wing lobes (each closed & manifold)
    for wi, ang in enumerate(wing_angles):
        for z0, z1, reach, hw in wing_tiers[wi]:
            pts = bullnose_wing_pts(reach, hw, ang, root_x=r_hub * 0.45)
            add_loft_rings(bm_mass, pts, z0, pts, z1, cap_bot=True, cap_top=True)

    # Telescopic spire (occ_h to height_m) with crisp discrete step-ins at each tier
    spire_h = max(20.0, p["height_m"] - shaft_top_z)
    spire_segs = 5
    sp_prev = None
    for si in range(spire_segs):
        sz0 = shaft_top_z + spire_h * (si / spire_segs)
        sz1 = shaft_top_z + spire_h * ((si + 1) / spire_segs)
        sr0 = max(0.45, r_hub * 0.58 * (0.76 ** si))
        sr1 = max(0.32, sr0 * 0.90)
        r_b = hex_ring_pts(sr0)
        r_t = hex_ring_pts(sr1)
        if sp_prev is None:
            v0 = [bm_mass.verts.new((x, y, sz0)) for x, y in r_b]
            bm_mass.faces.new(list(reversed(v0)))
        else:
            v0 = [bm_mass.verts.new((x, y, sz0)) for x, y in r_b]
            bridge_vertex_rings(bm_mass, sp_prev, v0)
        v1 = [bm_mass.verts.new((x, y, sz1)) for x, y in r_t]
        bridge_vertex_rings(bm_mass, v0, v1)
        sp_prev = v1
    bm_mass.faces.new(sp_prev)
    obj_mass = create_mesh_object("SOM_A_TriWing_Massing", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Hexagonal RC core (drop-off at sky lobbies) + wing slabs
    bm_core = bmesh.new()
    core_r_base = max(4.0, r_hub * 0.78)
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z + 6.0]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        rc = core_r_base * max(0.50, 1.0 - 0.16 * zi)
        ring = hex_ring_pts(rc)
        add_loft_rings(bm_core, ring, zb, ring, zt, cap_bot=True, cap_top=True)

    slab_t = 0.24
    for wi, ang in enumerate(wing_angles):
        for z0, z1, reach, hw in wing_tiers[wi]:
            fl0 = max(1, round(z0 / p["f2f"]) + 1)
            fl1 = round(z1 / p["f2f"])
            pts = bullnose_wing_pts(reach - 0.18, hw - 0.18, ang, root_x=r_hub * 0.40)
            for fl in range(fl0, fl1 + 1):
                zt = fl * p["f2f"]
                add_loft_rings(bm_core, pts, zt - slab_t, pts, zt, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_A_HexCore_And_Slabs", bm_core, c_core, mat_rc)

    # 3. 03_Primary_Structure: Wing corridor buttress shear walls + hammerhead nose columns + outrigger ties
    bm_str = bmesh.new()
    for wi, ang in enumerate(wing_angles):
        for z0, z1, reach, hw in wing_tiers[wi]:
            wall_len = max(1.0, reach - r_hub * 0.55 - 1.2)
            cx = r_hub * 0.55 + wall_len * 0.5
            # Pair of corridor buttress shear walls per wing
            for sy in (-1.0, 1.0):
                w_pts = oriented_rect_pts(cx, sy * (hw * 0.34), wall_len, 0.65, ang)
                add_loft_rings(bm_str, w_pts, z0, w_pts, z1, cap_bot=True, cap_top=True)
            # Hammerhead nose wall/column near wing tip
            n_pts = oriented_rect_pts(reach - hw * 0.55, 0.0, 1.1, hw * 0.90, ang)
            add_loft_rings(bm_str, n_pts, z0, n_pts, z1, cap_bot=True, cap_top=True)
    obj_str = create_mesh_object("SOM_A_Buttress_ShearWalls", bm_str, c_str, mat_rc)

    # 4. 04_Facade_Tectonics: Tubular stainless vertical mullions along all 3 wings + recessed MEP bands
    bm_fin = bmesh.new()
    bm_louv = bmesh.new()
    for wi, ang in enumerate(wing_angles):
        ca, sa = math.cos(ang), math.sin(ang)
        for z0, z1, reach, hw in wing_tiers[wi]:
            flank_start = r_hub * 0.60
            flank_end = max(flank_start + 1.0, reach - hw)
            span = flank_end - flank_start
            n_m = max(2, round(span / (p["mullion_m"] * 2.0)))
            for k in range(n_m + 1):
                lx = flank_start + span * (k / n_m)
                for sy in (-1.0, 1.0):
                    ly = sy * (hw + 0.14)
                    f_pts = oriented_rect_pts(lx, ly, 0.12, 0.24, ang)
                    add_loft_rings(bm_fin, f_pts, z0, f_pts, z1, cap_bot=True, cap_top=True)
            # Bullnose tip vertical fins (5 radial fins around nose)
            tip_cx = max(flank_start + 0.5, reach - hw)
            for k in range(5):
                fa = -math.pi * 0.4 + math.pi * 0.8 * (k / 4.0)
                lx = tip_cx + (hw + 0.14) * math.cos(fa)
                ly = (hw + 0.14) * math.sin(fa)
                f_pts = oriented_rect_pts(lx, ly, 0.14, 0.14, ang + fa)
                add_loft_rings(bm_fin, f_pts, z0, f_pts, z1, cap_bot=True, cap_top=True)

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
            u = zm0 / shaft_top_z
            r_m = max(4.0, r_hub * (1.0 - 0.32 * u) - 0.25)
            ring = hex_ring_pts(r_m)
            add_loft_rings(bm_louv, ring, zm0 + 0.05, ring, zm1 - 0.05, cap_bot=True, cap_top=True)

    obj_fin = create_mesh_object("SOM_A_Tubular_Fins", bm_fin, c_fac, mat_steel)
    obj_louv = create_mesh_object("SOM_A_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_fin, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype A — Tri-Wing Stepped Buttressed Core",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "wing_setback_tiers": sum(len(t) for t in wing_tiers),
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
