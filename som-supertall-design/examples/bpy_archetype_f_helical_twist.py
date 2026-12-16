"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype F — Helical Twisting Tower.

Lineage: Cayan Tower (90-deg helical twist) / Jiangxi Nanchang Greenland Central Plaza (45-deg morph).
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (untwisted cylindrical RC core + rotating slabs + zero Z-fighting).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_f_helical_twist.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector


DEFAULT_PARAMS = {
    "height_m": 310.0,
    "base_w": 45.0,
    "base_d": 45.0,
    "taper": 0.92,
    "twist_deg": 90.0,
    "f2f": 3.5,
    "podium_h": 28.0,
    "occ_h": 292.0,
    "bay_m": 7.5,
    "mullion_m": 1.5,
    "mech_floors": [20, 40, 60],
    "sky_lobbies": [42],
    "core_ratio": 0.21,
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
            "twist_deg": float(p3.get("recommended_twist_deg") or 90.0),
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


def rounded_rect_pts(hw: float, hd: float, radius: float, seg_per_corner: int = 4, angle_rad: float = 0.0) -> list[tuple[float, float]]:
    """Return CCW (x, y) vertices for a rotated rounded rectangle."""
    r = min(radius, hw * 0.4, hd * 0.4)
    corners = [
        (hw - r, -hd + r, -math.pi * 0.5, 0.0),
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
    ]
    cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
    pts = []
    for cx, cy, a0, a1 in corners:
        for s in range(seg_per_corner + 1):
            ang = a0 + (a1 - a0) * (s / seg_per_corner)
            lx = cx + r * math.cos(ang)
            ly = cy + r * math.sin(ang)
            pts.append((lx * cos_a - ly * sin_a, lx * sin_a + ly * cos_a))
    return pts


def add_loft_rings(bm: bmesh.types.BMesh, r_bot: list, z_bot: float, r_top: list, z_top: float, cap_bot: bool = False, cap_top: bool = False):
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in r_bot]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in r_top]
    n = len(r_bot)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
    if cap_bot:
        bm.faces.new(list(reversed(v_bot)))
    if cap_top:
        bm.faces.new(v_top)


def add_cylinder(bm: bmesh.types.BMesh, radius: float, z0: float, z1: float, segs: int = 24):
    r0 = [(radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    add_loft_rings(bm, r0, z0, r0, z1, cap_bot=True, cap_top=True)


def add_oriented_box(bm: bmesh.types.BMesh, center: Vector, size: Vector, yaw_rad: float):
    sx, sy, sz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    c_a, s_a = math.cos(yaw_rad), math.sin(yaw_rad)
    local_corners = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
    ]
    v = []
    for lx, ly, lz in local_corners:
        wx = center.x + lx * c_a - ly * s_a
        wy = center.y + lx * s_a + ly * c_a
        wz = center.z + lz
        v.append(bm.verts.new((wx, wy, wz)))
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[k] for k in f])


def state_at_z(z: float, p: dict) -> tuple[float, float, float, float]:
    """Return (half_w, half_d, corner_radius, twist_rad) at elevation Z."""
    u = max(0.0, min(1.0, z / p["occ_h"]))
    sc = 1.0 - (1.0 - p["taper"]) * u
    hw = 0.5 * p["base_w"] * sc
    hd = 0.5 * p["base_d"] * sc
    rad = min(hw, hd) * 0.28
    ang = math.radians(p["twist_deg"]) * u
    return hw, hd, rad, ang


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype F helical tower across 4 clean collections and return geometry stats."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeF_Helical")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_F_LowIron_Glass", (0.56, 0.70, 0.78), metallic=0.10, roughness=0.06, transmission=0.48, ior=1.52)
    mat_slab = make_material("SOM_F_Concrete", (0.72, 0.70, 0.67), metallic=0.0, roughness=0.72)
    mat_shade = make_material("SOM_F_Titanium_Shade", (0.55, 0.53, 0.50), metallic=0.86, roughness=0.32)
    mat_louver = make_material("SOM_F_MEP_Louver", (0.10, 0.12, 0.14), metallic=0.55, roughness=0.65)

    n_floors = max(10, round(p["occ_h"] / p["f2f"]))
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])

    # 1. 01_Massing_Volumes: Twisting glazed shaft + crown parapet
    bm_mass = bmesh.new()
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else 0.0
        hw0, hd0, rad0, a0 = state_at_z(z0, p)
        hw1, hd1, rad1, a1 = state_at_z(z1, p)
        r0 = rounded_rect_pts(hw0 - inset, hd0 - inset, rad0, angle_rad=a0)
        r1 = rounded_rect_pts(hw1 - inset, hd1 - inset, rad1, angle_rad=a1)
        add_loft_rings(bm_mass, r0, z0, r1, z1, cap_bot=(fl == 0), cap_top=(fl == n_floors - 1))

    hw_c, hd_c, rad_c, a_c = state_at_z(p["occ_h"], p)
    r_cb = rounded_rect_pts(hw_c * 0.96, hd_c * 0.96, rad_c, angle_rad=a_c)
    r_ct = rounded_rect_pts(hw_c * 0.88, hd_c * 0.88, rad_c, angle_rad=a_c + math.radians(3.0))
    add_loft_rings(bm_mass, r_cb, p["occ_h"], r_ct, p["height_m"], cap_bot=True, cap_top=True)
    obj_mass = create_mesh_object("SOM_F_Helical_CurtainWall", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Untwisted cylindrical RC core (with drop-off) + rotating floor slabs inset 0.15 m
    bm_core = bmesh.new()
    core_rad_base = math.sqrt((p["base_w"] * p["base_d"] * p["core_ratio"]) / math.pi)
    zone_bounds = [0.0] + [min(p["occ_h"] - 10.0, s * p["f2f"]) for s in sky_sorted] + [p["occ_h"] + 4.0]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        add_cylinder(bm_core, core_rad_base * max(0.55, 1.0 - 0.20 * zi), zb, zt)

    slab_t = 0.22
    for fl in range(1, n_floors + 1):
        zt = fl * p["f2f"]
        hw, hd, rad, ang = state_at_z(zt, p)
        inset = 0.55 if fl in mech_set else 0.15
        rb = rounded_rect_pts(hw - inset, hd - inset, rad, angle_rad=ang)
        rt = rounded_rect_pts(hw - inset, hd - inset, rad, angle_rad=ang)
        add_loft_rings(bm_core, rb, zt - slab_t, rt, zt, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_F_UntwistedCore_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: Helically stepping perimeter RC columns landing cleanly from Z=0
    bm_str = bmesh.new()
    n_bays = max(3, round(p["base_w"] / p["bay_m"]))
    fracs = [-0.42 + 0.84 * (i / (n_bays - 1)) for i in range(n_bays)]
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        zc = (z0 + z1) * 0.5
        hw, hd, _, ang = state_at_z(zc, p)
        ca, sa = math.cos(ang), math.sin(ang)
        col_sz = 0.90 * max(0.60, 1.0 - 0.35 * (zc / p["occ_h"]))
        for fr in fracs:
            for sy in (-1.0, 1.0):
                lx, ly = fr * hw, sy * (hd - col_sz * 0.45)
                wx, wy = lx * ca - ly * sa, lx * sa + ly * ca
                add_oriented_box(bm_str, Vector((wx, wy, zc)), Vector((col_sz, col_sz, p["f2f"])), ang)
    obj_str = create_mesh_object("SOM_F_Rotating_Perimeter_Cols", bm_str, c_str, mat_slab)

    # 4. 04_Facade_Tectonics: Rotating vertical titanium sunshade fins (proud +0.08 m) + recessed mech louvers
    bm_fin = bmesh.new()
    bm_louv = bmesh.new()
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        zc = (z0 + z1) * 0.5
        hw, hd, rad, ang = state_at_z(zc, p)
        if (fl + 1) in mech_set:
            rb = rounded_rect_pts(hw - 0.32, hd - 0.32, rad, angle_rad=ang)
            rt = rounded_rect_pts(hw - 0.32, hd - 0.32, rad, angle_rad=ang)
            add_loft_rings(bm_louv, rb, z0 + 0.04, rt, z1 - 0.04)
            continue
        ca, sa = math.cos(ang), math.sin(ang)
        span_x = max(1.0, 2.0 * (hw - rad))
        n_m = max(2, round(span_x / p["mullion_m"]))
        for k in range(n_m + 1):
            lx = -(hw - rad) + k * (span_x / n_m)
            for sy in (-1.0, 1.0):
                ly = sy * (hd + 0.12)
                wx, wy = lx * ca - ly * sa, lx * sa + ly * ca
                add_oriented_box(bm_fin, Vector((wx, wy, zc)), Vector((0.08, 0.24, p["f2f"])), ang)

    obj_fin = create_mesh_object("SOM_F_Sunshade_Fins", bm_fin, c_fac, mat_shade)
    obj_louv = create_mesh_object("SOM_F_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_fin, obj_louv]
    return {
        "archetype": "Archetype F — Helical Twisting Tower",
        "objects": [o.name for o in created],
        "total_tris": sum(len(o.data.polygons) * 2 for o in created),
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "twist_deg": p["twist_deg"],
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--params-json", type=str, default=None)
    args = parser.parse_args(argv)
    raw = None
    if args.params_json:
        with open(args.params_json, "r", encoding="utf-8") as f:
            raw = json.load(f)
    stats = build_tower(raw)
    print("@@JSON@@" + json.dumps(stats))


if __name__ == "__main__":
    main()
