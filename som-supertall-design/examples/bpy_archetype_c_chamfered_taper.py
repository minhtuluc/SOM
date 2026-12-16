"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype C — Chamfered Tapered Composite Tower.

Lineage: One World Trade Center / Greenland Jinmao IFC / Ningbo Center.
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (4 clean sub-collections, core drop-off, watertight manifold massing,
sloped megacolumns constrained within flat chamfered faces, belt-truss rings, zero Z-fighting).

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
    "base_w": 54.0,
    "base_d": 54.0,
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


def bridge_vertex_rings(bm: bmesh.types.BMesh, ring_a: list, ring_b: list):
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))


def add_prism_between_rings(bm: bmesh.types.BMesh, pts_bot: list, z_bot: float, pts_top: list, z_top: float, cap_bot: bool = False, cap_top: bool = False):
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in pts_bot]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in pts_top]
    bridge_vertex_rings(bm, v_bot, v_top)
    if cap_bot:
        bm.faces.new(list(reversed(v_bot)))
    if cap_top:
        bm.faces.new(v_top)


def add_sloped_rect_prism(
    bm: bmesh.types.BMesh,
    c_bot: tuple[float, float, float],
    c_top: tuple[float, float, float],
    sx_bot: float,
    sy_bot: float,
    sx_top: float,
    sy_top: float,
):
    """Build a closed manifold rectangular prism lofted continuously from c_bot to c_top."""
    bx, by, bz = c_bot
    tx, ty, tz = c_top
    hx0, hy0 = sx_bot * 0.5, sy_bot * 0.5
    hx1, hy1 = sx_top * 0.5, sy_top * 0.5
    r_bot = [(bx - hx0, by - hy0), (bx + hx0, by - hy0), (bx + hx0, by + hy0), (bx - hx0, by + hy0)]
    r_top = [(tx - hx1, ty - hy1), (tx + hx1, ty - hy1), (tx + hx1, ty + hy1), (tx - hx1, ty + hy1)]
    add_prism_between_rings(bm, r_bot, bz, r_top, tz, cap_bot=True, cap_top=True)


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


def face_column_positions(half_span: float, chamfer: float, bay_m: float, col_w: float) -> list[float]:
    """Compute symmetric column center coordinates strictly inside the flat chamfered face."""
    usable_half = max(0.5, half_span - chamfer - col_w * 0.6)
    usable_span = 2.0 * usable_half
    n_bays = max(2, round(usable_span / bay_m))
    return [-usable_half + usable_span * (i / n_bays) for i in range(n_bays + 1)]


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

    # 1. 01_Massing_Volumes: Watertight manifold glazed shaft with bridged soffits at podium/MEP insets + crown
    bm_mass = bmesh.new()
    prev_top_verts = None
    prev_inset = None
    for fl in range(n_floors):
        z0 = fl * p["f2f"]
        z1 = (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else (0.35 if z0 < p["podium_h"] * 0.4 else 0.0)
        hw0, hd0, ch0 = extent_at_z(z0, p)
        hw1, hd1, ch1 = extent_at_z(z1, p)
        r0 = chamfered_ring_pts(hw0 - inset, hd0 - inset, ch0)
        r1 = chamfered_ring_pts(hw1 - inset, hd1 - inset, ch1)

        if prev_top_verts is None:
            v_bot = [bm_mass.verts.new((x, y, z0)) for x, y in r0]
            bm_mass.faces.new(list(reversed(v_bot)))
        elif abs(inset - prev_inset) > 1e-6:
            v_bot = [bm_mass.verts.new((x, y, z0)) for x, y in r0]
            bridge_vertex_rings(bm_mass, prev_top_verts, v_bot)
        else:
            v_bot = prev_top_verts

        v_top = [bm_mass.verts.new((x, y, z1)) for x, y in r1]
        bridge_vertex_rings(bm_mass, v_bot, v_top)
        prev_top_verts = v_top
        prev_inset = inset

    # Bridge shaft top smoothly into tapered crown parapet (single closed watertight manifold shell)
    shaft_top_z = n_floors * p["f2f"]
    crown_top_z = max(p["height_m"], shaft_top_z + 4.0)
    hw_c0, hd_c0, ch_c0 = extent_at_z(shaft_top_z, p)
    hw_c1, hd_c1, ch_c1 = extent_at_z(crown_top_z, p)
    v_crown_bot = [bm_mass.verts.new((x, y, shaft_top_z)) for x, y in chamfered_ring_pts(hw_c0 * 0.94, hd_c0 * 0.94, ch_c0)]
    v_crown_top = [bm_mass.verts.new((x, y, crown_top_z)) for x, y in chamfered_ring_pts(hw_c1 * 0.85, hd_c1 * 0.85, ch_c1)]
    bridge_vertex_rings(bm_mass, prev_top_verts, v_crown_bot)
    bridge_vertex_rings(bm_mass, v_crown_bot, v_crown_top)
    bm_mass.faces.new(v_crown_top)
    obj_mass = create_mesh_object("SOM_C_CurtainWall_Massing", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Stepped RC core (drop-off above sky lobbies) + floor slabs inset 0.15 m
    bm_core = bmesh.new()
    core_side_base = math.sqrt(p["base_w"] * p["base_d"] * p["core_ratio"])
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z + 4.0]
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

    # 3. 03_Primary_Structure: Continuously sloped megacolumns inside flat faces + belt/outrigger bands
    bm_str = bmesh.new()
    col_w = 1.15
    hw_b, hd_b, ch_b = extent_at_z(0.0, p)
    n_bays_x = max(2, round(2.0 * max(0.5, hw_b - ch_b - col_w * 0.6) / p["bay_m"]))
    n_bays_y = max(2, round(2.0 * max(0.5, hd_b - ch_b - col_w * 0.6) / p["bay_m"]))
    fracs_x = [-1.0 + 2.0 * (i / n_bays_x) for i in range(n_bays_x + 1)]
    fracs_y = [-1.0 + 2.0 * (i / n_bays_y) for i in range(n_bays_y + 1)]

    for seg in range(0, n_floors, 4):
        seg_top = min(n_floors, seg + 4)
        z0, z1 = seg * p["f2f"], seg_top * p["f2f"]
        hw0, hd0, ch0 = extent_at_z(z0, p)
        hw1, hd1, ch1 = extent_at_z(z1, p)
        cw0 = col_w * max(0.55, 1.0 - 0.4 * (z0 / shaft_top_z))
        cw1 = col_w * max(0.55, 1.0 - 0.4 * (z1 / shaft_top_z))

        ux0 = max(0.5, hw0 - ch0 - cw0 * 0.6)
        ux1 = max(0.5, hw1 - ch1 - cw1 * 0.6)
        uy0 = max(0.5, hd0 - ch0 - cw0 * 0.6)
        uy1 = max(0.5, hd1 - ch1 - cw1 * 0.6)

        for fr in fracs_x:
            for sign_y in (-1.0, 1.0):
                add_sloped_rect_prism(
                    bm_str,
                    (fr * ux0, sign_y * (hd0 - cw0 * 0.35), z0),
                    (fr * ux1, sign_y * (hd1 - cw1 * 0.35), z1),
                    cw0, cw0, cw1, cw1,
                )
        for fr in fracs_y:
            for sign_x in (-1.0, 1.0):
                add_sloped_rect_prism(
                    bm_str,
                    (sign_x * (hw0 - cw0 * 0.35), fr * uy0, z0),
                    (sign_x * (hw1 - cw1 * 0.35), fr * uy1, z1),
                    cw0, cw0, cw1, cw1,
                )

    # Perimeter belt-truss spandrel rings at mechanical/outrigger bands
    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0 = (mfl - 1) * p["f2f"]
            zm1 = mfl * p["f2f"]
            hw0, hd0, ch0 = extent_at_z(zm0, p)
            hw1, hd1, ch1 = extent_at_z(zm1, p)
            for z_chord in (zm0 + 0.15, zm1 - 0.45):
                hwc, hdc, chc = extent_at_z(z_chord, p)
                rb = chamfered_ring_pts(hwc - 0.20, hdc - 0.20, chc)
                rt = chamfered_ring_pts(hwc - 0.20, hdc - 0.20, chc)
                add_prism_between_rings(bm_str, rb, z_chord, rt, z_chord + 0.30, cap_bot=True, cap_top=True)

    obj_str = create_mesh_object("SOM_C_Primary_Structure", bm_str, c_str, mat_steel)

    # 4. 04_Facade_Tectonics: Sloped vertical mullions at mullion_m pitch (skipping recessed mech floors) + louvers
    bm_mul = bmesh.new()
    bm_louv = bmesh.new()
    for fl in range(n_floors):
        if (fl + 1) in mech_set:
            continue
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        inset = 0.35 if z0 < p["podium_h"] * 0.4 else 0.0
        hw0, hd0, ch0 = extent_at_z(z0, p)
        hw1, hd1, ch1 = extent_at_z(z1, p)
        hw0_i, hd0_i = hw0 - inset, hd0 - inset
        hw1_i, hd1_i = hw1 - inset, hd1 - inset

        span_x0 = max(1.0, 2.0 * (hw0_i - ch0))
        span_x1 = max(1.0, 2.0 * (hw1_i - ch1))
        n_mx = max(2, round(span_x0 / p["mullion_m"]))
        for k in range(n_mx + 1):
            t = k / n_mx
            mx0 = -(hw0_i - ch0) + t * span_x0
            mx1 = -(hw1_i - ch1) + t * span_x1
            for sy in (-1.0, 1.0):
                add_sloped_rect_prism(
                    bm_mul,
                    (mx0, sy * (hd0_i + 0.09), z0),
                    (mx1, sy * (hd1_i + 0.09), z1),
                    0.10, 0.20, 0.10, 0.20,
                )

        span_y0 = max(1.0, 2.0 * (hd0_i - ch0))
        span_y1 = max(1.0, 2.0 * (hd1_i - ch1))
        n_my = max(2, round(span_y0 / p["mullion_m"]))
        for k in range(n_my + 1):
            t = k / n_my
            my0 = -(hd0_i - ch0) + t * span_y0
            my1 = -(hd1_i - ch1) + t * span_y1
            for sx in (-1.0, 1.0):
                add_sloped_rect_prism(
                    bm_mul,
                    (sx * (hw0_i + 0.09), my0, z0),
                    (sx * (hw1_i + 0.09), my1, z1),
                    0.20, 0.10, 0.20, 0.10,
                )

    for mfl in mech_set:
        if 1 <= mfl <= n_floors:
            zm0 = (mfl - 1) * p["f2f"]
            zm1 = mfl * p["f2f"]
            hw0, hd0, ch0 = extent_at_z(zm0 + 0.05, p)
            hw1, hd1, ch1 = extent_at_z(zm1 - 0.05, p)
            r_b = chamfered_ring_pts(hw0 - 0.32, hd0 - 0.32, ch0)
            r_t = chamfered_ring_pts(hw1 - 0.32, hd1 - 0.32, ch1)
            add_prism_between_rings(bm_louv, r_b, zm0 + 0.05, r_t, zm1 - 0.05, cap_bot=True, cap_top=True)

    obj_mul = create_mesh_object("SOM_C_CurtainWall_Mullions", bm_mul, c_fac, mat_mullion)
    obj_louv = create_mesh_object("SOM_C_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_mul, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype C — Chamfered Tapered Composite Tower",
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
