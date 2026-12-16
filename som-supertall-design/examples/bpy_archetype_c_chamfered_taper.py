"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype C — Chamfered Tapered Composite Tower.

Lineage: One World Trade Center / Greenland Jinmao IFC / Ningbo Center.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (4 clean sub-collections, core drop-off, zero Z-fighting).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_c_chamfered_taper.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector


DEFAULT_PARAMS = {
    "height_m": 420.0,
    "base_w": 52.0,
    "base_d": 52.0,
    "taper": 0.65,
    "chamfer_ratio": 0.14,
    "f2f": 4.2,
    "podium_h": 33.6,
    "occ_h": 378.0,
    "bay_m": 9.0,
    "mullion_m": 1.5,
    "mech_floors": [20, 40, 60],
    "sky_lobbies": [38, 65],
    "core_ratio": 0.23,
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
            "chamfer_ratio": float(p3["corner_chamfer_m"]) / min(float(bw), float(bd)),
            "f2f": float(geo["typical_floor_to_floor_m"]),
            "podium_h": float(geo["podium_height_m"]),
            "occ_h": float(geo["occupied_height_m"]),
            "bay_m": float(p3["structural_bay_grid_m"]),
            "mullion_m": float(p3["curtain_wall_mullion_pitch_m"]),
            "mech_floors": list(geo.get("mech_refuge_floors") or []),
            "sky_lobbies": list(cv.get("recommended_sky_lobby_floors") or []),
            "core_ratio": float(cv.get("target_core_to_floor_ratio", 0.23)),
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


def chamfered_ring_pts(hw: float, hd: float, chamfer: float) -> list[tuple[float, float]]:
    """Return 8 CCW (x, y) vertices for a chamfered rectangle centered at (0, 0)."""
    c = min(chamfer, hw * 0.45, hd * 0.45)
    return [
        (hw - c, -hd),
        (hw, -hd + c),
        (hw, hd - c),
        (hw - c, hd),
        (-hw + c, hd),
        (-hw, hd - c),
        (-hw, -hd + c),
        (-hw + c, -hd),
    ]


def add_prism_between_rings(bm: bmesh.types.BMesh, pts_bot: list, z_bot: float, pts_top: list, z_top: float, cap_bot: bool = False, cap_top: bool = False):
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in pts_bot]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in pts_top]
    n = len(pts_bot)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
    if cap_bot:
        bm.faces.new(list(reversed(v_bot)))
    if cap_top:
        bm.faces.new(v_top)


def add_box(bm: bmesh.types.BMesh, center: Vector, size: Vector):
    sx, sy, sz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    cx, cy, cz = center.x, center.y, center.z
    coords = [
        (cx - sx, cy - sy, cz - sz), (cx + sx, cy - sy, cz - sz),
        (cx + sx, cy + sy, cz - sz), (cx - sx, cy + sy, cz - sz),
        (cx - sx, cy - sy, cz + sz), (cx + sx, cy - sy, cz + sz),
        (cx + sx, cy + sy, cz + sz), (cx - sx, cy + sy, cz + sz),
    ]
    v = [bm.verts.new(c) for c in coords]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    for f in faces:
        bm.faces.new([v[k] for k in f])


def extent_at_z(z: float, p: dict) -> tuple[float, float, float]:
    """Return (half_w, half_d, chamfer) along height Z."""
    u = max(0.0, min(1.0, z / p["height_m"]))
    scale = 1.0 - (1.0 - p["taper"]) * u
    hw = 0.5 * p["base_w"] * scale
    hd = 0.5 * p["base_d"] * scale
    ch = min(hw, hd) * 2.0 * p["chamfer_ratio"]
    return hw, hd, ch


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype C tower across 4 clean collections and return geometry stats."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeC_Tower")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_LowIron_Glass", (0.58, 0.72, 0.80), metallic=0.10, roughness=0.06, transmission=0.50, ior=1.52)
    mat_slab = make_material("SOM_Concrete_Slab", (0.68, 0.67, 0.65), metallic=0.0, roughness=0.72)
    mat_steel = make_material("SOM_Structural_Steel", (0.14, 0.16, 0.19), metallic=0.82, roughness=0.35)
    mat_mullion = make_material("SOM_Anodized_Mullion", (0.72, 0.75, 0.78), metallic=0.88, roughness=0.28)
    mat_louver = make_material("SOM_MEP_Louver", (0.10, 0.12, 0.14), metallic=0.55, roughness=0.65)

    n_floors = max(10, round(p["occ_h"] / p["f2f"]))
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])

    # 1. 01_Massing_Volumes: Glazed shaft bands (skipping mech floors) + recessed podium + tapered crown
    bm_mass = bmesh.new()
    for fl in range(n_floors):
        z0 = fl * p["f2f"]
        z1 = (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else (0.35 if z0 < p["podium_h"] * 0.4 else 0.0)
        hw0, hd0, ch0 = extent_at_z(z0, p)
        hw1, hd1, ch1 = extent_at_z(z1, p)
        r0 = chamfered_ring_pts(hw0 - inset, hd0 - inset, ch0)
        r1 = chamfered_ring_pts(hw1 - inset, hd1 - inset, ch1)
        add_prism_between_rings(bm_mass, r0, z0, r1, z1, cap_bot=(fl == 0), cap_top=(fl == n_floors - 1))

    # Porous / stepped crown parapet (occ_h to height_m)
    hw_c0, hd_c0, ch_c0 = extent_at_z(p["occ_h"], p)
    hw_c1, hd_c1, ch_c1 = extent_at_z(p["height_m"], p)
    add_prism_between_rings(
        bm_mass,
        chamfered_ring_pts(hw_c0 * 0.94, hd_c0 * 0.94, ch_c0), p["occ_h"],
        chamfered_ring_pts(hw_c1 * 0.85, hd_c1 * 0.85, ch_c1), p["height_m"],
        cap_bot=True, cap_top=True,
    )
    obj_mass = create_mesh_object("SOM_C_CurtainWall_Massing", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Stepped RC core (drop-off above sky lobbies) + floor slabs inset 0.15 m
    bm_core = bmesh.new()
    core_side_base = math.sqrt(p["base_w"] * p["base_d"] * p["core_ratio"])
    zone_bounds = [0.0] + [min(p["occ_h"] - 10.0, s * p["f2f"]) for s in sky_sorted] + [p["occ_h"] + 4.0]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        drop_scale = max(0.52, 1.0 - 0.18 * zi)
        cs = core_side_base * drop_scale
        add_box(bm_core, Vector((0.0, 0.0, (zb + zt) * 0.5)), Vector((cs, cs, zt - zb)))

    slab_t = 0.24
    for fl in range(1, n_floors + 1):
        z_top = fl * p["f2f"]
        hw, hd, ch = extent_at_z(z_top, p)
        inset = 0.55 if fl in mech_set else 0.15
        r_bot = chamfered_ring_pts(hw - inset, hd - inset, ch)
        r_top = chamfered_ring_pts(hw - inset, hd - inset, ch)
        add_prism_between_rings(bm_core, r_bot, z_top - slab_t, r_top, z_top, cap_bot=True, cap_top=True)
    obj_core = create_mesh_object("SOM_C_Core_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: Sloping perimeter megacolumns aligned to bay_m + belt/outrigger bands
    bm_str = bmesh.new()
    n_bays = max(3, round(p["base_w"] / p["bay_m"]))
    col_fracs = [-0.5 + i / n_bays for i in range(1, n_bays)]
    col_w = 1.15
    for seg in range(0, n_floors, 4):
        seg_top = min(n_floors, seg + 4)
        z0, z1 = seg * p["f2f"], seg_top * p["f2f"]
        hw0, hd0, _ = extent_at_z(z0, p)
        hw1, hd1, _ = extent_at_z(z1, p)
        taper_col = max(0.55, 1.0 - 0.4 * (z0 / p["occ_h"]))
        cw = col_w * taper_col
        for fr in col_fracs:
            for sign_y in (-1.0, 1.0):
                cx = (fr * 2.0) * (hw0 + hw1) * 0.5
                cy = sign_y * ((hd0 + hd1) * 0.5 - cw * 0.3)
                add_box(bm_str, Vector((cx, cy, (z0 + z1) * 0.5)), Vector((cw, cw, z1 - z0)))
            for sign_x in (-1.0, 1.0):
                cy = (fr * 2.0) * (hd0 + hd1) * 0.5
                cx = sign_x * ((hw0 + hw1) * 0.5 - cw * 0.3)
                add_box(bm_str, Vector((cx, cy, (z0 + z1) * 0.5)), Vector((cw, cw, z1 - z0)))
    obj_str = create_mesh_object("SOM_C_Primary_Structure", bm_str, c_str, mat_steel)

    # 4. 04_Facade_Tectonics: Vertical mullions at exact mullion_m pitch + recessed mech louver bands
    bm_mul = bmesh.new()
    bm_louv = bmesh.new()
    tier_step = 5
    for fl in range(0, n_floors, tier_step):
        fl_top = min(n_floors, fl + tier_step)
        z0, z1 = fl * p["f2f"], fl_top * p["f2f"]
        hw, hd, ch = extent_at_z((z0 + z1) * 0.5, p)
        span_x = max(1.0, 2.0 * (hw - ch))
        n_m = max(2, round(span_x / p["mullion_m"]))
        for k in range(n_m + 1):
            mx = -(hw - ch) + k * (span_x / n_m)
            for sy in (-1.0, 1.0):
                add_box(bm_mul, Vector((mx, sy * (hd + 0.08), (z0 + z1) * 0.5)), Vector((0.10, 0.22, z1 - z0)))
        span_y = max(1.0, 2.0 * (hd - ch))
        n_my = max(2, round(span_y / p["mullion_m"]))
        for k in range(n_my + 1):
            my = -(hd - ch) + k * (span_y / n_my)
            for sx in (-1.0, 1.0):
                add_box(bm_mul, Vector((sx * (hw + 0.08), my, (z0 + z1) * 0.5)), Vector((0.22, 0.10, z1 - z0)))

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0 = (mfl - 1) * p["f2f"]
            zm1 = mfl * p["f2f"]
            hw, hd, ch = extent_at_z((zm0 + zm1) * 0.5, p)
            r_b = chamfered_ring_pts(hw - 0.32, hd - 0.32, ch)
            r_t = chamfered_ring_pts(hw - 0.32, hd - 0.32, ch)
            add_prism_between_rings(bm_louv, r_b, zm0 + 0.05, r_t, zm1 - 0.05)

    obj_mul = create_mesh_object("SOM_C_CurtainWall_Mullions", bm_mul, c_fac, mat_mullion)
    obj_louv = create_mesh_object("SOM_C_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_mul, obj_louv]
    return {
        "archetype": "Archetype C — Chamfered Tapered Composite Tower",
        "objects": [o.name for o in created],
        "total_tris": sum(len(o.data.polygons) * 2 for o in created),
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
        with open(args.params_json, "r", encoding="utf-8") as f:
            raw = json.load(f)
    stats = build_tower(raw)
    print("@@JSON@@" + json.dumps(stats))


if __name__ == "__main__":
    main()
