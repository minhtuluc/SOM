"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype D — Curved Undulating Superellipse Taper.

Lineage: Tianjin CTF Finance Centre (530 m) / Taipei Twin Towers D1 / Ningbo Center.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (superellipse |x/a|^n + |y/b|^n = 1, undulating entasis taper,
8 sloping perimeter CFT megacolumns, watertight MEP soffits, porous open-lattice crown).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_d_curved_taper.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy


DEFAULT_PARAMS = {
    "height_m": 530.0,
    "base_w": 60.0,
    "base_d": 60.0,
    "taper": 0.45,
    "superellipse_n": 3.8,
    "f2f": 4.2,
    "podium_h": 33.6,
    "occ_h": 466.0,
    "bay_m": 9.0,
    "mullion_m": 1.5,
    "mech_floors": [22, 44, 66, 88],
    "sky_lobbies": [45, 78],
    "core_ratio": 0.24,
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


def superellipse_pt(a: float, b: float, n_exp: float, theta: float) -> tuple[float, float]:
    c, s = math.cos(theta), math.sin(theta)
    p = 2.0 / n_exp
    x = a * math.copysign(abs(c) ** p, c)
    y = b * math.copysign(abs(s) ** p, s)
    return x, y


def superellipse_ring(a: float, b: float, n_exp: float, segs: int = 40) -> list[tuple[float, float]]:
    return [superellipse_pt(a, b, n_exp, 2.0 * math.pi * i / segs) for i in range(segs)]


def half_extents_at_z(z: float, p: dict) -> tuple[float, float]:
    """Undulating entasis profile per 06-parametric-3d-rules.md."""
    u = max(0.0, min(1.0, z / p["height_m"]))
    sc = 1.0 - (1.0 - p["taper"]) * (u ** 1.15) + 0.04 * math.sin(2.0 * math.pi * u)
    sc = max(p["taper"] * 0.85, sc)
    return 0.5 * p["base_w"] * sc, 0.5 * p["base_d"] * sc


def add_sloped_cyl_col(bm: bmesh.types.BMesh, c0: tuple, c1: tuple, r0: float, r1: float, segs: int = 10):
    rb = [(c0[0] + r0 * math.cos(2 * math.pi * i / segs), c0[1] + r0 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    rt = [(c1[0] + r1 * math.cos(2 * math.pi * i / segs), c1[1] + r1 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    add_loft_rings(bm, rb, c0[2], rt, c1[2], cap_bot=True, cap_top=True)


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype D curved undulating superellipse tower across 4 clean collections."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeD_CurvedTaper")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_D_Curved_Glass", (0.58, 0.74, 0.83), metallic=0.12, roughness=0.05, transmission=0.52, ior=1.52)
    mat_slab = make_material("SOM_D_Concrete", (0.70, 0.69, 0.67), metallic=0.0, roughness=0.72)
    mat_cft = make_material("SOM_D_CFT_MegaCol", (0.20, 0.23, 0.27), metallic=0.82, roughness=0.32)
    mat_fin = make_material("SOM_D_Curved_Mullion", (0.76, 0.79, 0.82), metallic=0.88, roughness=0.26)
    mat_louver = make_material("SOM_D_MEP_Louver", (0.10, 0.12, 0.15), metallic=0.55, roughness=0.65)

    n_floors = max(12, round(p["occ_h"] / p["f2f"]))
    shaft_top_z = n_floors * p["f2f"]
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])
    n_exp = float(p.get("superellipse_n", 3.8))

    # 1. 01_Massing_Volumes: Watertight undulating superellipse glazed shaft + tapered crown ring
    bm_mass = bmesh.new()
    prev_v = None
    prev_in = None
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else (0.30 if z0 < p["podium_h"] * 0.35 else 0.0)
        a0, b0 = half_extents_at_z(z0, p)
        a1, b1 = half_extents_at_z(z1, p)
        r0 = superellipse_ring(a0 - inset, b0 - inset, n_exp)
        r1 = superellipse_ring(a1 - inset, b1 - inset, n_exp)
        if prev_v is None:
            v0 = [bm_mass.verts.new((x, y, z0)) for x, y in r0]
            bm_mass.faces.new(list(reversed(v0)))
        elif abs(inset - prev_in) > 1e-6:
            v0 = [bm_mass.verts.new((x, y, z0)) for x, y in r0]
            bridge_vertex_rings(bm_mass, prev_v, v0)
        else:
            v0 = prev_v
        v1 = [bm_mass.verts.new((x, y, z1)) for x, y in r1]
        bridge_vertex_rings(bm_mass, v0, v1)
        prev_v = v1
        prev_in = inset

    # Seamless transition into tapered crown parapet up to height_m
    crown_top_z = max(p["height_m"], shaft_top_z + 6.0)
    ac0, bc0 = half_extents_at_z(shaft_top_z, p)
    ac1, bc1 = half_extents_at_z(crown_top_z, p)
    v_cb = [bm_mass.verts.new((x, y, shaft_top_z)) for x, y in superellipse_ring(ac0 * 0.95, bc0 * 0.95, n_exp)]
    v_ct = [bm_mass.verts.new((x, y, crown_top_z)) for x, y in superellipse_ring(ac1 * 0.84, bc1 * 0.84, n_exp)]
    bridge_vertex_rings(bm_mass, prev_v, v_cb)
    bridge_vertex_rings(bm_mass, v_cb, v_ct)
    bm_mass.faces.new(v_ct)
    obj_mass = create_mesh_object("SOM_D_Curved_CurtainWall", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Stepped central RC core + curved superellipse slabs
    bm_core = bmesh.new()
    core_side = math.sqrt(p["base_w"] * p["base_d"] * p["core_ratio"])
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z + 4.0]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        cs = core_side * max(0.50, 1.0 - 0.18 * zi) * 0.5
        ring = [(-cs, -cs), (cs, -cs), (cs, cs), (-cs, cs)]
        add_loft_rings(bm_core, ring, zb, ring, zt, cap_bot=True, cap_top=True)

    slab_t = 0.24
    for fl in range(1, n_floors + 1):
        zt = fl * p["f2f"]
        a, b = half_extents_at_z(zt, p)
        inset = 0.55 if fl in mech_set else 0.15
        ring = superellipse_ring(a - inset, b - inset, n_exp)
        add_loft_rings(bm_core, ring, zt - slab_t, ring, zt, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_D_Core_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: 8 continuously sloping perimeter CFT megacolumns tracking undulating curve + belt rings
    bm_str = bmesh.new()
    mega_angles = [math.radians(a) for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)]
    for seg in range(0, n_floors, 3):
        seg_top = min(n_floors, seg + 3)
        z0, z1 = seg * p["f2f"], seg_top * p["f2f"]
        a0, b0 = half_extents_at_z(z0, p)
        a1, b1 = half_extents_at_z(z1, p)
        r0 = 0.85 * max(0.55, 1.0 - 0.40 * (z0 / shaft_top_z))
        r1 = 0.85 * max(0.55, 1.0 - 0.40 * (z1 / shaft_top_z))
        for ang in mega_angles:
            x0, y0 = superellipse_pt(a0 - r0 * 0.65, b0 - r0 * 0.65, n_exp, ang)
            x1, y1 = superellipse_pt(a1 - r1 * 0.65, b1 - r1 * 0.65, n_exp, ang)
            add_sloped_cyl_col(bm_str, (x0, y0, z0), (x1, y1, z1), r0, r1, segs=10)

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
            for zc in (zm0 + 0.15, zm1 - 0.45):
                ac, bc = half_extents_at_z(zc, p)
                ring = superellipse_ring(ac - 0.22, bc - 0.22, n_exp)
                add_loft_rings(bm_str, ring, zc, ring, zc + 0.30, cap_bot=True, cap_top=True)
    obj_str = create_mesh_object("SOM_D_Sloping_CFT_MegaCols", bm_str, c_str, mat_cft)

    # 4. 04_Facade_Tectonics: Curved-tracking vertical facade ribs + porous crown lattice ribs + MEP louvers
    bm_fin = bmesh.new()
    bm_louv = bmesh.new()
    perim_est = 2.0 * (p["base_w"] + p["base_d"])
    n_ribs = max(24, min(64, round(perim_est / (p["mullion_m"] * 3.0))))
    rib_angles = [2.0 * math.pi * k / n_ribs for k in range(n_ribs)]
    for seg in range(0, n_floors, 4):
        seg_top = min(n_floors, seg + 4)
        z0, z1 = seg * p["f2f"], seg_top * p["f2f"]
        a0, b0 = half_extents_at_z(z0, p)
        a1, b1 = half_extents_at_z(z1, p)
        for ang in rib_angles:
            x0, y0 = superellipse_pt(a0 + 0.12, b0 + 0.12, n_exp, ang)
            x1, y1 = superellipse_pt(a1 + 0.12, b1 + 0.12, n_exp, ang)
            add_sloped_cyl_col(bm_fin, (x0, y0, z0), (x1, y1, z1), 0.08, 0.08, segs=6)
    # Open lattice crown ribs extending to height_m
    for ang in rib_angles[::2]:
        x0, y0 = superellipse_pt(ac0 * 0.97, bc0 * 0.97, n_exp, ang)
        x1, y1 = superellipse_pt(ac1 * 0.86, bc1 * 0.86, n_exp, ang)
        add_sloped_cyl_col(bm_fin, (x0, y0, shaft_top_z), (x1, y1, crown_top_z), 0.14, 0.12, segs=6)

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
            a0, b0 = half_extents_at_z(zm0 + 0.05, p)
            a1, b1 = half_extents_at_z(zm1 - 0.05, p)
            add_loft_rings(bm_louv, superellipse_ring(a0 - 0.34, b0 - 0.34, n_exp), zm0 + 0.05, superellipse_ring(a1 - 0.34, b1 - 0.34, n_exp), zm1 - 0.05, cap_bot=True, cap_top=True)

    obj_fin = create_mesh_object("SOM_D_Curved_Facade_Ribs", bm_fin, c_fac, mat_fin)
    obj_louv = create_mesh_object("SOM_D_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_fin, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype D — Curved Undulating Superellipse Taper",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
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
