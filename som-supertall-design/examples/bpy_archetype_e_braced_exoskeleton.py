"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype E — Linear Tapered Exoskeleton X-Diagrid.

Lineage: 875 North Michigan Avenue (John Hancock Center, 343.7 m) / CITIC Financial Center T1.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (5-tier exterior X-bracing at ~63-72 deg snapping to slab datums,
sloped corner & perimeter columns, horizontal tie spandrels, watertight tapered massing).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_e_braced_exoskeleton.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector


DEFAULT_PARAMS = {
    "height_m": 344.0,
    "base_w": 54.0,
    "base_d": 36.0,
    "taper": 0.62,
    "diagrid_tiers": 5,
    "f2f": 3.4,
    "podium_h": 27.2,
    "occ_h": 326.0,
    "bay_m": 9.0,
    "mullion_m": 1.5,
    "mech_floors": [18, 42, 74],
    "sky_lobbies": [44],
    "core_ratio": 0.21,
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
            "core_ratio": float(cv.get("target_core_to_floor_ratio", 0.21)),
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


def rect_ring(hw: float, hd: float) -> list[tuple[float, float]]:
    return [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]


def add_loft_rings(bm: bmesh.types.BMesh, r0: list, z0: float, r1: list, z1: float, cap_bot: bool = True, cap_top: bool = True):
    v0 = [bm.verts.new((x, y, z0)) for x, y in r0]
    v1 = [bm.verts.new((x, y, z1)) for x, y in r1]
    bridge_vertex_rings(bm, v0, v1)
    if cap_bot:
        bm.faces.new(list(reversed(v0)))
    if cap_top:
        bm.faces.new(v1)


def add_3d_strut(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, width: float, depth: float):
    """Build a closed manifold rectangular steel strut connecting p0 -> p1 in 3D."""
    axis = p1 - p0
    length = axis.length
    if length < 1e-4:
        return
    u = axis.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    v = u.cross(ref).normalized()
    w = u.cross(v).normalized()
    hw, hd = width * 0.5, depth * 0.5
    offsets = [(-hw * v - hd * w), (hw * v - hd * w), (hw * v + hd * w), (-hw * v + hd * w)]
    v0 = [bm.verts.new(p0 + o) for o in offsets]
    v1 = [bm.verts.new(p1 + o) for o in offsets]
    bridge_vertex_rings(bm, v0, v1)
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)


def half_extents_at_z(z: float, p: dict) -> tuple[float, float]:
    u = max(0.0, min(1.0, z / p["height_m"]))
    sc = 1.0 - (1.0 - p["taper"]) * u
    return 0.5 * p["base_w"] * sc, 0.5 * p["base_d"] * sc


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype E tapered braced-tube exoskeleton tower across 4 clean collections."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeE_Exoskeleton")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_E_Dark_CurtainWall", (0.16, 0.20, 0.24), metallic=0.18, roughness=0.07, transmission=0.40, ior=1.52)
    mat_slab = make_material("SOM_E_SteelDeck_Slab", (0.64, 0.63, 0.61), metallic=0.0, roughness=0.72)
    mat_exo = make_material("SOM_E_BlackSteel_Diagrid", (0.07, 0.08, 0.10), metallic=0.86, roughness=0.32)
    mat_mul = make_material("SOM_E_Mullion", (0.20, 0.22, 0.25), metallic=0.82, roughness=0.35)
    mat_louver = make_material("SOM_E_MEP_Louver", (0.05, 0.06, 0.07), metallic=0.60, roughness=0.60)

    n_floors = max(15, round(p["occ_h"] / p["f2f"]))
    shaft_top_z = n_floors * p["f2f"]
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])

    # 1. 01_Massing_Volumes: Watertight linearly tapered glazed shaft + crown parapet
    bm_mass = bmesh.new()
    prev_v = None
    prev_in = None
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else (0.28 if z0 < p["podium_h"] * 0.35 else 0.0)
        hw0, hd0 = half_extents_at_z(z0, p)
        hw1, hd1 = half_extents_at_z(z1, p)
        r0 = rect_ring(hw0 - inset, hd0 - inset)
        r1 = rect_ring(hw1 - inset, hd1 - inset)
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

    crown_top_z = max(p["height_m"], shaft_top_z + 5.0)
    hw_c0, hd_c0 = half_extents_at_z(shaft_top_z, p)
    hw_c1, hd_c1 = half_extents_at_z(crown_top_z, p)
    v_cb = [bm_mass.verts.new((x, y, shaft_top_z)) for x, y in rect_ring(hw_c0 - 0.15, hd_c0 - 0.15)]
    v_ct = [bm_mass.verts.new((x, y, crown_top_z)) for x, y in rect_ring(hw_c1 - 0.15, hd_c1 - 0.15)]
    bridge_vertex_rings(bm_mass, prev_v, v_cb)
    bridge_vertex_rings(bm_mass, v_cb, v_ct)
    bm_mass.faces.new(v_ct)
    obj_mass = create_mesh_object("SOM_E_Tapered_CurtainWall", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Stepped central gravity/elevator core + tapered floor slabs
    bm_core = bmesh.new()
    core_w = math.sqrt(p["base_w"] * p["base_d"] * p["core_ratio"])
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z + 3.0]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        cs = core_w * max(0.52, 1.0 - 0.18 * zi) * 0.5
        add_loft_rings(bm_core, rect_ring(cs, cs), zb, rect_ring(cs, cs), zt, cap_bot=True, cap_top=True)

    slab_t = 0.22
    for fl in range(1, n_floors + 1):
        zt = fl * p["f2f"]
        hw, hd = half_extents_at_z(zt, p)
        inset = 0.52 if fl in mech_set else 0.15
        ring = rect_ring(hw - inset, hd - inset)
        add_loft_rings(bm_core, ring, zt - slab_t, ring, zt, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_E_Core_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: Exterior X-Braced Steel Tube (corner cols, perimeter cols, 5 X-diagrid tiers, tie spandrels)
    bm_str = bmesh.new()
    n_tiers = max(4, min(6, int(p.get("diagrid_tiers", 5))))
    tier_fls = [round(n_floors * t / n_tiers) for t in range(n_tiers + 1)]
    hw_b, hd_b = half_extents_at_z(0.0, p)
    hw_t, hd_t = half_extents_at_z(crown_top_z, p)
    proud = 0.35

    # 4 corner megacolumns + intermediate sloped perimeter columns on all 4 faces
    n_bx = max(3, round(p["base_w"] / p["bay_m"]))
    n_by = max(2, round(p["base_d"] / p["bay_m"]))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_3d_strut(
                bm_str,
                Vector((sx * (hw_b + proud), sy * (hd_b + proud), 0.0)),
                Vector((sx * (hw_t + proud), sy * (hd_t + proud), crown_top_z)),
                0.95, 0.95,
            )
    for k in range(1, n_bx):
        fr = -1.0 + 2.0 * (k / n_bx)
        for sy in (-1.0, 1.0):
            add_3d_strut(
                bm_str,
                Vector((fr * hw_b, sy * (hd_b + proud * 0.7), 0.0)),
                Vector((fr * hw_t, sy * (hd_t + proud * 0.7), crown_top_z)),
                0.55, 0.55,
            )
    for k in range(1, n_by):
        fr = -1.0 + 2.0 * (k / n_by)
        for sx in (-1.0, 1.0):
            add_3d_strut(
                bm_str,
                Vector((sx * (hw_b + proud * 0.7), fr * hd_b, 0.0)),
                Vector((sx * (hw_t + proud * 0.7), fr * hd_t, crown_top_z)),
                0.55, 0.55,
            )

    # Stacked exterior X-diagrid tiers + horizontal primary tie spandrels on ALL 4 faces
    for ti in range(n_tiers):
        z0 = tier_fls[ti] * p["f2f"]
        z1 = tier_fls[ti + 1] * p["f2f"]
        zm = 0.5 * (z0 + z1)
        hw0, hd0 = half_extents_at_z(z0, p)
        hw1, hd1 = half_extents_at_z(z1, p)
        hwm, hdm = half_extents_at_z(zm, p)

        # +/-Y broad faces X-braces
        for sy in (-1.0, 1.0):
            p_bl = Vector((-(hw0 + proud), sy * (hd0 + proud), z0))
            p_br = Vector(((hw0 + proud), sy * (hd0 + proud), z0))
            p_tl = Vector((-(hw1 + proud), sy * (hd1 + proud), z1))
            p_tr = Vector(((hw1 + proud), sy * (hd1 + proud), z1))
            add_3d_strut(bm_str, p_bl, p_tr, 0.75, 0.75)
            add_3d_strut(bm_str, p_br, p_tl, 0.75, 0.75)
            # Primary tie spandrel at tier top and X-crossover mid-height
            add_3d_strut(bm_str, p_tl, p_tr, 0.70, 0.75)
            add_3d_strut(bm_str, Vector((-(hwm + proud), sy * (hdm + proud), zm)), Vector(((hwm + proud), sy * (hdm + proud), zm)), 0.55, 0.65)

        # +/-X side faces X-braces
        for sx in (-1.0, 1.0):
            p_bl = Vector((sx * (hw0 + proud), -(hd0 + proud), z0))
            p_br = Vector((sx * (hw0 + proud), (hd0 + proud), z0))
            p_tl = Vector((sx * (hw1 + proud), -(hd1 + proud), z1))
            p_tr = Vector((sx * (hw1 + proud), (hd1 + proud), z1))
            add_3d_strut(bm_str, p_bl, p_tr, 0.75, 0.75)
            add_3d_strut(bm_str, p_br, p_tl, 0.75, 0.75)
            add_3d_strut(bm_str, p_tl, p_tr, 0.70, 0.75)
            add_3d_strut(bm_str, Vector((sx * (hwm + proud), -(hdm + proud), zm)), Vector((sx * (hwm + proud), (hdm + proud), zm)), 0.55, 0.65)

    obj_str = create_mesh_object("SOM_E_XDiagrid_Exoskeleton", bm_str, c_str, mat_exo)

    # 4. 04_Facade_Tectonics: Tapered curtain wall mullions on all 4 faces + MEP louver bands
    bm_mul = bmesh.new()
    bm_louv = bmesh.new()
    n_mx = max(6, round(p["base_w"] / (p["mullion_m"] * 2.0)))
    n_my = max(4, round(p["base_d"] / (p["mullion_m"] * 2.0)))
    for k in range(1, n_mx):
        fr = -1.0 + 2.0 * (k / n_mx)
        for sy in (-1.0, 1.0):
            add_3d_strut(bm_mul, Vector((fr * hw_b, sy * (hd_b + 0.08), 0.0)), Vector((fr * hw_t, sy * (hd_t + 0.08), shaft_top_z)), 0.10, 0.16)
    for k in range(1, n_my):
        fr = -1.0 + 2.0 * (k / n_my)
        for sx in (-1.0, 1.0):
            add_3d_strut(bm_mul, Vector((sx * (hw_b + 0.08), fr * hd_b, 0.0)), Vector((sx * (hw_t + 0.08), fr * hd_t, shaft_top_z)), 0.10, 0.16)

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
            hw0, hd0 = half_extents_at_z(zm0 + 0.05, p)
            hw1, hd1 = half_extents_at_z(zm1 - 0.05, p)
            add_loft_rings(bm_louv, rect_ring(hw0 - 0.34, hd0 - 0.34), zm0 + 0.05, rect_ring(hw1 - 0.34, hd1 - 0.34), zm1 - 0.05, cap_bot=True, cap_top=True)

    obj_mul = create_mesh_object("SOM_E_CurtainWall_Mullions", bm_mul, c_fac, mat_mul)
    obj_louv = create_mesh_object("SOM_E_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_mul, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype E — Linear Tapered Exoskeleton X-Diagrid",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "diagrid_tiers": n_tiers,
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
