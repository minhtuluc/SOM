"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype F — Helical Twisting Tower.

Lineage: Cayan Tower (90-deg helical twist) / Jiangxi Nanchang Greenland Central Plaza (45-deg morph).
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (untwisted cylindrical RC core, rotating slabs, watertight manifold
massing, 4-face rotating columns & sunshade fins, helically twisted MEP louvers, zero Z-fighting).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_f_helical_twist.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy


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


def normalize_params(raw: dict | None) -> tuple[dict, bool]:
    """Accept either flat parameters or raw JSON output from som_prelim_evaluator.py."""
    p = dict(DEFAULT_PARAMS)
    twist_fallback_applied = False
    if not raw:
        return p, twist_fallback_applied
    if "inputs" in raw and "parametric_3d_bounds" in raw:
        inp = raw["inputs"]
        geo = raw["geometry_and_ratios"]
        p3 = raw["parametric_3d_bounds"]
        cv = raw["core_and_vertical_transit"]
        bw, bd = p3["base_footprint_m"]
        tw, _ = p3["top_footprint_m"]
        rec_twist = p3.get("recommended_twist_deg")
        if rec_twist is None or float(rec_twist) <= 0.0:
            twist_val = 90.0
            twist_fallback_applied = True
        else:
            twist_val = float(rec_twist)
        p.update({
            "height_m": float(inp["height_m"]),
            "base_w": float(bw),
            "base_d": float(bd),
            "taper": round(float(tw) / float(bw), 4),
            "twist_deg": twist_val,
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
    return p, twist_fallback_applied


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


def bridge_vertex_rings(bm: bmesh.types.BMesh, ring_a: list, ring_b: list):
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))


def add_loft_rings(bm: bmesh.types.BMesh, r_bot: list, z_bot: float, r_top: list, z_top: float, cap_bot: bool = False, cap_top: bool = False):
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in r_bot]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in r_top]
    bridge_vertex_rings(bm, v_bot, v_top)
    if cap_bot:
        bm.faces.new(list(reversed(v_bot)))
    if cap_top:
        bm.faces.new(v_top)


def add_cylinder(bm: bmesh.types.BMesh, radius: float, z0: float, z1: float, segs: int = 24):
    r0 = [(radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    add_loft_rings(bm, r0, z0, r0, z1, cap_bot=True, cap_top=True)


def add_helical_prism(
    bm: bmesh.types.BMesh,
    lx0: float, ly0: float, z0: float, a0: float, sx0: float, sy0: float,
    lx1: float, ly1: float, z1: float, a1: float, sx1: float, sy1: float,
):
    """Loft a closed manifold rectangular element from local frame (z0, a0) to (z1, a1)."""
    def _ring(lx, ly, ang, sx, sy):
        ca, sa = math.cos(ang), math.sin(ang)
        hx, hy = sx * 0.5, sy * 0.5
        out = []
        for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            px, py = lx + dx, ly + dy
            out.append((px * ca - py * sa, px * sa + py * ca))
        return out

    add_loft_rings(bm, _ring(lx0, ly0, a0, sx0, sy0), z0, _ring(lx1, ly1, a1, sx1, sy1), z1, cap_bot=True, cap_top=True)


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
    p, twist_fallback_applied = normalize_params(params)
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

    # 1. 01_Massing_Volumes: Watertight manifold twisting glazed shaft with bridged MEP soffits + crown
    bm_mass = bmesh.new()
    prev_top_verts = None
    prev_inset = None
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        inset = 0.45 if (fl + 1) in mech_set else 0.0
        hw0, hd0, rad0, a0 = state_at_z(z0, p)
        hw1, hd1, rad1, a1 = state_at_z(z1, p)
        r0 = rounded_rect_pts(hw0 - inset, hd0 - inset, rad0, angle_rad=a0)
        r1 = rounded_rect_pts(hw1 - inset, hd1 - inset, rad1, angle_rad=a1)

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

    shaft_top_z = n_floors * p["f2f"]
    crown_top_z = max(p["height_m"], shaft_top_z + 4.0)
    hw_c, hd_c, rad_c, a_c = state_at_z(shaft_top_z, p)
    v_cb = [bm_mass.verts.new((x, y, shaft_top_z)) for x, y in rounded_rect_pts(hw_c * 0.96, hd_c * 0.96, rad_c, angle_rad=a_c)]
    v_ct = [bm_mass.verts.new((x, y, crown_top_z)) for x, y in rounded_rect_pts(hw_c * 0.88, hd_c * 0.88, rad_c, angle_rad=a_c + math.radians(3.0))]
    bridge_vertex_rings(bm_mass, prev_top_verts, v_cb)
    bridge_vertex_rings(bm_mass, v_cb, v_ct)
    bm_mass.faces.new(v_ct)
    obj_mass = create_mesh_object("SOM_F_Helical_CurtainWall", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Untwisted cylindrical RC core (with drop-off) + rotating floor slabs inset 0.15 m
    bm_core = bmesh.new()
    core_rad_base = math.sqrt((p["base_w"] * p["base_d"] * p["core_ratio"]) / math.pi)
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z + 4.0]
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

    # 3. 03_Primary_Structure: Helically continuous perimeter RC columns on ALL 4 faces (+/-Y and +/-X)
    bm_str = bmesh.new()
    hw_b, hd_b, rad_b, _ = state_at_z(0.0, p)
    n_bays_x = max(2, round(2.0 * max(0.5, hw_b - rad_b - 0.55) / p["bay_m"]))
    n_bays_y = max(2, round(2.0 * max(0.5, hd_b - rad_b - 0.55) / p["bay_m"]))
    fracs_x = [-1.0 + 2.0 * (i / n_bays_x) for i in range(n_bays_x + 1)]
    fracs_y = [-1.0 + 2.0 * (i / n_bays_y) for i in range(n_bays_y + 1)]

    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        hw0, hd0, rad0, a0 = state_at_z(z0, p)
        hw1, hd1, rad1, a1 = state_at_z(z1, p)
        cs0 = 0.90 * max(0.60, 1.0 - 0.35 * (z0 / shaft_top_z))
        cs1 = 0.90 * max(0.60, 1.0 - 0.35 * (z1 / shaft_top_z))
        ux0, ux1 = max(0.5, hw0 - rad0 - cs0 * 0.55), max(0.5, hw1 - rad1 - cs1 * 0.55)
        uy0, uy1 = max(0.5, hd0 - rad0 - cs0 * 0.55), max(0.5, hd1 - rad1 - cs1 * 0.55)

        for fr in fracs_x:
            for sy in (-1.0, 1.0):
                add_helical_prism(
                    bm_str,
                    fr * ux0, sy * (hd0 - cs0 * 0.45), z0, a0, cs0, cs0,
                    fr * ux1, sy * (hd1 - cs1 * 0.45), z1, a1, cs1, cs1,
                )
        for fr in fracs_y:
            for sx in (-1.0, 1.0):
                add_helical_prism(
                    bm_str,
                    sx * (hw0 - cs0 * 0.45), fr * uy0, z0, a0, cs0, cs0,
                    sx * (hw1 - cs1 * 0.45), fr * uy1, z1, a1, cs1, cs1,
                )
    obj_str = create_mesh_object("SOM_F_Rotating_Perimeter_Cols", bm_str, c_str, mat_slab)

    # 4. 04_Facade_Tectonics: Rotating titanium sunshade fins on ALL 4 faces (+/-Y and +/-X) + twisted MEP louvers
    bm_fin = bmesh.new()
    bm_louv = bmesh.new()
    for fl in range(n_floors):
        z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
        hw0, hd0, rad0, a0 = state_at_z(z0, p)
        hw1, hd1, rad1, a1 = state_at_z(z1, p)
        if (fl + 1) in mech_set:
            hw_lb, hd_lb, rad_lb, a_lb = state_at_z(z0 + 0.04, p)
            hw_lt, hd_lt, rad_lt, a_lt = state_at_z(z1 - 0.04, p)
            rb = rounded_rect_pts(hw_lb - 0.32, hd_lb - 0.32, rad_lb, angle_rad=a_lb)
            rt = rounded_rect_pts(hw_lt - 0.32, hd_lt - 0.32, rad_lt, angle_rad=a_lt)
            add_loft_rings(bm_louv, rb, z0 + 0.04, rt, z1 - 0.04, cap_bot=True, cap_top=True)
            continue

        span_x0, span_x1 = max(1.0, 2.0 * (hw0 - rad0)), max(1.0, 2.0 * (hw1 - rad1))
        n_mx = max(2, round(span_x0 / p["mullion_m"]))
        for k in range(n_mx + 1):
            t = k / n_mx
            lx0 = -(hw0 - rad0) + t * span_x0
            lx1 = -(hw1 - rad1) + t * span_x1
            for sy in (-1.0, 1.0):
                add_helical_prism(
                    bm_fin,
                    lx0, sy * (hd0 + 0.12), z0, a0, 0.08, 0.24,
                    lx1, sy * (hd1 + 0.12), z1, a1, 0.08, 0.24,
                )

        span_y0, span_y1 = max(1.0, 2.0 * (hd0 - rad0)), max(1.0, 2.0 * (hd1 - rad1))
        n_my = max(2, round(span_y0 / p["mullion_m"]))
        for k in range(n_my + 1):
            t = k / n_my
            ly0 = -(hd0 - rad0) + t * span_y0
            ly1 = -(hd1 - rad1) + t * span_y1
            for sx in (-1.0, 1.0):
                add_helical_prism(
                    bm_fin,
                    sx * (hw0 + 0.12), ly0, z0, a0, 0.24, 0.08,
                    sx * (hw1 + 0.12), ly1, z1, a1, 0.24, 0.08,
                )

    obj_fin = create_mesh_object("SOM_F_Sunshade_Fins", bm_fin, c_fac, mat_shade)
    obj_louv = create_mesh_object("SOM_F_Mech_Louver_Bands", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_fin, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype F — Helical Twisting Tower",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "twist_deg": p["twist_deg"],
        "twist_fallback_applied": twist_fallback_applied,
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
