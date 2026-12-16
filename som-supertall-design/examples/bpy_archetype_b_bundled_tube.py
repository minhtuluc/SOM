"""Blender 5.2+/5.3 Mode B Procedural Template: SOM Archetype B — Asymmetric Bundled-Tube Matrix.

Lineage: Willis Tower (442.1 m, 3x3 modular steel framed tubes stepping 9 -> 7 -> 5 -> 2).
Follows blender-core (Data API + bmesh, locale-safe BSDF_PRINCIPLED lookup, zero bpy.ops.mesh)
and 06-parametric-3d-rules.md (3x3 bundled tubes, 4.57 m perimeter column rhythm, black belt bands).

Run inside Blender MCP or headless CLI:
    blender -b --factory-startup -P bpy_archetype_b_bundled_tube.py -- --params-json eval.json
"""

import argparse
import json
import math
import sys

import bmesh
import bpy


DEFAULT_PARAMS = {
    "height_m": 442.0,
    "base_w": 68.7,
    "base_d": 68.7,
    "taper": 0.33,
    "f2f": 4.1,
    "podium_h": 32.8,
    "occ_h": 414.0,
    "bay_m": 4.58,
    "mullion_m": 1.524,
    "mech_floors": [30, 66, 90],
    "sky_lobbies": [33, 66],
    "core_ratio": 0.22,
}

# Canonical Willis Tower 3x3 asymmetric module height fractions (9 -> 7 -> 5 -> 2)
MODULE_HEIGHT_FRAC = {
    (0, 0): 0.46, (1, 0): 0.61, (2, 0): 0.61,
    (0, 1): 0.83, (1, 1): 1.00, (2, 1): 0.83,
    (0, 2): 0.61, (1, 2): 1.00, (2, 2): 0.46,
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
        p.update({
            "height_m": float(inp["height_m"]),
            "base_w": float(bw),
            "base_d": float(bd),
            "f2f": float(geo["typical_floor_to_floor_m"]),
            "podium_h": float(geo["podium_height_m"]),
            "occ_h": float(geo["occupied_height_m"]),
            "bay_m": round(float(bw) / 15.0, 3),
            "mullion_m": float(p3["curtain_wall_mullion_pitch_m"]),
            "mech_floors": list(geo.get("mech_refuge_floors") or []),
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


def rect_pts(cx: float, cy: float, w: float, d: float) -> list[tuple[float, float]]:
    hw, hd = w * 0.5, d * 0.5
    return [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]


def add_prism(bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, z0: float, z1: float):
    pts = rect_pts(cx, cy, w, d)
    v0 = [bm.verts.new((x, y, z0)) for x, y in pts]
    v1 = [bm.verts.new((x, y, z1)) for x, y in pts]
    bridge_vertex_rings(bm, v0, v1)
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)


def build_tower(params: dict | None = None) -> dict:
    """Build SOM Archetype B 3x3 bundled-tube tower across 4 clean collections."""
    p = normalize_params(params)
    root = get_or_create_collection("SOM_ArchetypeB_BundledTube")
    c_mass = get_or_create_collection("01_Massing_Volumes", root)
    c_core = get_or_create_collection("02_Core_And_Slabs", root)
    c_str = get_or_create_collection("03_Primary_Structure", root)
    c_fac = get_or_create_collection("04_Facade_Tectonics", root)

    mat_glass = make_material("SOM_B_Bronze_Glass", (0.18, 0.20, 0.22), metallic=0.20, roughness=0.08, transmission=0.35, ior=1.52)
    mat_slab = make_material("SOM_B_Composite_Slab", (0.64, 0.64, 0.62), metallic=0.0, roughness=0.72)
    mat_steel = make_material("SOM_B_Blackened_TubeSteel", (0.08, 0.09, 0.11), metallic=0.85, roughness=0.34)
    mat_louver = make_material("SOM_B_BeltTruss_Louver", (0.05, 0.06, 0.07), metallic=0.65, roughness=0.58)

    n_floors = max(20, round(p["occ_h"] / p["f2f"]))
    shaft_top_z = n_floors * p["f2f"]
    mech_set = set(p["mech_floors"])
    sky_sorted = sorted(p["sky_lobbies"])

    cell_w = p["base_w"] / 3.0
    cell_d = p["base_d"] / 3.0
    cell_floors = {
        k: (n_floors if frac >= 0.99 else max(10, round(n_floors * frac)))
        for k, frac in MODULE_HEIGHT_FRAC.items()
    }

    # 1. 01_Massing_Volumes: 9 bundled square tube prisms with watertight MEP band insets + crown parapet
    bm_mass = bmesh.new()
    for (ix, iy), n_cf in cell_floors.items():
        cx = (ix - 1) * cell_w
        cy = (iy - 1) * cell_d
        prev_v = None
        prev_in = None
        for fl in range(n_cf):
            z0, z1 = fl * p["f2f"], (fl + 1) * p["f2f"]
            inset = 0.28 if (fl + 1) in mech_set else 0.04
            pts = rect_pts(cx, cy, cell_w - 2.0 * inset, cell_d - 2.0 * inset)
            if prev_v is None:
                v0 = [bm_mass.verts.new((x, y, z0)) for x, y in pts]
                bm_mass.faces.new(list(reversed(v0)))
            elif abs(inset - prev_in) > 1e-6:
                v0 = [bm_mass.verts.new((x, y, z0)) for x, y in pts]
                bridge_vertex_rings(bm_mass, prev_v, v0)
            else:
                v0 = prev_v
            v1 = [bm_mass.verts.new((x, y, z1)) for x, y in pts]
            bridge_vertex_rings(bm_mass, v0, v1)
            prev_v = v1
            prev_in = inset
        # Parapet cap on top of each tube (tallest 2 cells reach height_m)
        top_z = p["height_m"] if n_cf == n_floors else (n_cf * p["f2f"] + 3.0)
        if top_z > n_cf * p["f2f"] + 0.1:
            pts_c = rect_pts(cx, cy, cell_w - 0.12, cell_d - 0.12)
            v_cb = [bm_mass.verts.new((x, y, n_cf * p["f2f"])) for x, y in pts_c]
            v_ct = [bm_mass.verts.new((x, y, top_z)) for x, y in pts_c]
            bridge_vertex_rings(bm_mass, prev_v, v_cb)
            bridge_vertex_rings(bm_mass, v_cb, v_ct)
            bm_mass.faces.new(v_ct)
        else:
            bm_mass.faces.new(prev_v)
    obj_mass = create_mesh_object("SOM_B_BundledTube_Massing", bm_mass, c_mass, mat_glass)

    # 2. 02_Core_And_Slabs: Central stepped core + active cell floor plates
    bm_core = bmesh.new()
    core_w = math.sqrt(p["base_w"] * p["base_d"] * p["core_ratio"])
    zone_bounds = [0.0] + [min(shaft_top_z - 10.0, s * p["f2f"]) for s in sky_sorted] + [shaft_top_z]
    for zi in range(len(zone_bounds) - 1):
        zb, zt = zone_bounds[zi], zone_bounds[zi + 1]
        if zt <= zb:
            continue
        cw = min(cell_w * 0.88, core_w * max(0.55, 1.0 - 0.18 * zi))
        add_prism(bm_core, 0.0, 0.0, cw, cw, zb, zt)

    slab_t = 0.22
    for (ix, iy), n_cf in cell_floors.items():
        cx = (ix - 1) * cell_w
        cy = (iy - 1) * cell_d
        for fl in range(1, n_cf + 1):
            zt = fl * p["f2f"]
            add_prism(bm_core, cx, cy, cell_w - 0.35, cell_d - 0.35, zt - slab_t, zt)
    obj_core = create_mesh_object("SOM_B_Core_And_Slabs", bm_core, c_core, mat_slab)

    # 3. 03_Primary_Structure: Exposed framed-tube perimeter steel columns (5 bays per module = ~4.57 m) + belt spandrels
    bm_str = bmesh.new()
    bays_per_cell = 5
    col_sz = 0.65
    for (ix, iy), n_cf in cell_floors.items():
        cx = (ix - 1) * cell_w
        cy = (iy - 1) * cell_d
        z_top = n_cf * p["f2f"]
        # 4 tube faces (columns placed around each cell perimeter at exact m/5 pitch)
        for k in range(bays_per_cell + 1):
            ox = -cell_w * 0.5 + cell_w * (k / bays_per_cell)
            for sy in (-1.0, 1.0):
                add_prism(bm_str, cx + ox, cy + sy * (cell_d * 0.5), col_sz, col_sz, 0.0, z_top)
        for k in range(1, bays_per_cell):
            oy = -cell_d * 0.5 + cell_d * (k / bays_per_cell)
            for sx in (-1.0, 1.0):
                add_prism(bm_str, cx + sx * (cell_w * 0.5), cy + oy, col_sz, col_sz, 0.0, z_top)
        # Belt-truss spandrel rings at mechanical levels
        for mfl in mech_set:
            if 1 <= mfl <= n_cf:
                zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
                add_prism(bm_str, cx, cy, cell_w + 0.10, cell_d + 0.10, zm0, zm0 + 0.45)
                add_prism(bm_str, cx, cy, cell_w + 0.10, cell_d + 0.10, zm1 - 0.45, zm1)
    obj_str = create_mesh_object("SOM_B_FramedTube_Structure", bm_str, c_str, mat_steel)

    # 4. 04_Facade_Tectonics: Spandrel bands + recessed dark MEP belt-truss louvers
    bm_louv = bmesh.new()
    for (ix, iy), n_cf in cell_floors.items():
        cx = (ix - 1) * cell_w
        cy = (iy - 1) * cell_d
        for mfl in mech_set:
            if 1 <= mfl <= n_cf:
                zm0, zm1 = (mfl - 1) * p["f2f"], mfl * p["f2f"]
                add_prism(bm_louv, cx, cy, cell_w - 0.40, cell_d - 0.40, zm0 + 0.05, zm1 - 0.05)
    obj_louv = create_mesh_object("SOM_B_BeltTruss_Louvers", bm_louv, c_fac, mat_louver)

    created = [obj_mass, obj_core, obj_str, obj_louv]
    total_tris = sum(max(0, len(poly.vertices) - 2) for o in created for poly in o.data.polygons)
    return {
        "archetype": "Archetype B — Asymmetric Bundled-Tube Matrix",
        "objects": [o.name for o in created],
        "total_tris": total_tris,
        "dimensions_m": [round(float(v), 2) for v in obj_mass.dimensions],
        "floors_modeled": n_floors,
        "module_size_m": [round(cell_w, 2), round(cell_d, 2)],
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
