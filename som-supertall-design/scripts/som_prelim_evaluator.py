#!/usr/bin/env python3
"""SOM Supertall Preliminary Evaluator, Precedent Lookup & Parametric Geometry Specifier.

Standard-library-only CLI that:
1. Evaluates a supertall brief (>=300 m) against SOM structural, aerodynamic,
   core/vertical-transit, and 3D parametric rules, matching closest SOM precedents.
2. Provides token-efficient `--lookup` and `--filter` queries over the 57-tower
   SOM dataset without needing to load large JSON/catalog files into context.
"""

import argparse
import csv
import json
import os


RES_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources")
)
DATASET_CSV = os.path.join(RES_DIR, "som_supertalls_dataset.csv")
DATASET_JSON = os.path.join(RES_DIR, "som_supertalls_dataset.json")

PROGRAM_DEFAULTS = {
    "office": {"f2f": 4.3, "lease_span": (11.5, 14.5), "core_ratio": 0.23, "elev_per_10f": 6.5, "milli_g_limit": 22},
    "residential": {"f2f": 3.4, "lease_span": (8.0, 11.0), "core_ratio": 0.20, "elev_per_10f": 3.2, "milli_g_limit": 15},
    "hotel": {"f2f": 3.7, "lease_span": (8.5, 11.5), "core_ratio": 0.21, "elev_per_10f": 4.2, "milli_g_limit": 15},
    "mixed": {"f2f": 4.05, "lease_span": (10.5, 13.5), "core_ratio": 0.23, "elev_per_10f": 5.2, "milli_g_limit": 18},
}

ARCHETYPE_TEMPLATE_MAP = {
    "A": "./examples/bpy_archetype_a_buttressed_core.py",
    "B": "./examples/bpy_archetype_b_bundled_tube.py",
    "C": "./examples/bpy_archetype_c_chamfered_taper.py",
    "D": "./examples/bpy_archetype_d_curved_taper.py",
    "E": "./examples/bpy_archetype_e_braced_exoskeleton.py",
    "F": "./examples/bpy_archetype_f_helical_twist.py",
    "G": "./examples/bpy_archetype_g_wind_portal.py",
}

SITE_CONSTRAINT_NOTES = {
    "none": "Standard deep foundation / urban site — verify geotechnical bearing capacity and podium downdraft mitigation.",
    "rail-tracks": "Subterranean rail/transit clearance — resolve column transfers visibly via V-lattice piers, sloping core-funneling columns, or concrete buttress walls (175 Park Ave / One Manhattan West / 35 Hudson Yards / Taipei Twins lineage).",
    "existing-foundation": "Substructure / pile reuse opportunity — audit existing caissons/piles to slash upfront embodied carbon (8 Shenton Way lineage).",
    "coastal-typhoon": "Coastal typhoon exposure — prioritize curved/elliptical or porous-crown aerodynamics, marine-grade curtain wall seals, and evaluate Tuned Sloshing Dampers (TSD) if residential/hotel (LCT Sharp / Taipei Twins lineage).",
    "hot-arid": "Hot-arid high-solar climate — deploy solid stone/opaque shield or deep recessed metal shading fins on high-solar azimuths plus condensate recovery (Al Hamra / Cayan / Burj Khalifa lineage).",
}


def select_structural_system(
    height: float,
    slenderness: float,
    base_area: float,
    program: str,
    wind: str,
    seismic: str,
    site_constraint: str = "none",
) -> dict:
    """Select primary SOM lateral-force-resisting system and geometric traits."""
    effective_wind = "typhoon" if site_constraint == "coastal-typhoon" else wind

    def _apply_site_overlays(rec: dict) -> dict:
        if site_constraint == "existing-foundation":
            rec["material"] += " (low-carbon SCM concrete + reused existing substructure/piles)"
            rec["lateral_notes"] += " Cap total gravity & overturning demands to audited existing pile/raft capacity (8 Shenton Way lineage)."
        elif site_constraint == "coastal-typhoon" and "TSD" not in rec["damping_tier"]:
            rec["damping_tier"] += " Coastal typhoon exposure: verify marine facade seals & evaluate Tier 3 TSD if residential/hotel."
        elif site_constraint == "hot-arid":
            rec["lateral_notes"] += " Pair structural envelope with solid/deep solar shading on high-solar azimuths (Al Hamra / Cayan lineage)."
        return rec

    if height >= 600 or (height >= 500 and slenderness >= 10.0):
        return _apply_site_overlays({
            "typology_group": "T1",
            "typology": "Buttressed Core (Y-Shaped Tri-Wing)",
            "material": "High-strength RC (C60-C80+) transitioning to structural steel spire above ~0.72H",
            "lateral_notes": "Hexagonal central RC core buttressed by three 120-deg wing corridor shear walls + mechanical-level outriggers.",
            "damping_tier": "Tier 1 (Helical stepped setbacks) + Tier 2 (Buttressed core stiffness); auxiliary TMD typically unnecessary.",
            "archetype_code": "A",
            "archetype": "Archetype A — Tri-Wing Stepped Buttressed Core (Burj Khalifa lineage)",
            "uses_discrete_outriggers": True,
            "plan_fill_factor": 0.32,
            "recommended_twist_deg": 0.0,
        })

    if site_constraint == "rail-tracks":
        needs_outriggers = slenderness >= 7.5 or height >= 380
        return _apply_site_overlays({
            "typology_group": "T8",
            "typology": "Rail-Spanning / Subterranean-Avoiding Transfer Frame + Core",
            "material": "Composite / Steel V-Lattice or Inward-Sloping Perimeter Columns + High-Strength RC Core",
            "lateral_notes": "Concentrate perimeter gravity & lateral loads onto rail-avoiding touchdown piers, V-lattice, buttress walls, or core-funneling transfers.",
            "damping_tier": "Tier 1 (Stepped setbacks or rounded corners) + Tier 2 (Transfer frame + core" + (" + outriggers" if needs_outriggers else "") + ").",
            "archetype_code": "C",
            "archetype": "Archetype C/D — Rail-Spanning Transfer Tower (175 Park Ave / One Manhattan West / Taipei Twins lineage)",
            "uses_discrete_outriggers": needs_outriggers,
            "plan_fill_factor": 0.85,
            "recommended_twist_deg": 0.0,
        })

    if slenderness >= 9.0 and program in ("residential", "hotel"):
        return _apply_site_overlays({
            "typology_group": "T4",
            "typology": "High-Strength All-Concrete Core + Outrigger & Belt Walls",
            "material": "High-strength cast-in-place RC (70-110 MPa)",
            "lateral_notes": "Central RC shear core coupled to perimeter columns via concrete outrigger and belt walls at setback/mech tiers.",
            "damping_tier": "Tier 1 (Asymmetric setbacks + rounded corners) + Tier 2 (High RC mass & damping); verify <=15 milli-g.",
            "archetype_code": "D",
            "archetype": "Archetype D/C — Slender Concrete Setback Tower (Trump Chicago / LCT Sharp lineage)",
            "uses_discrete_outriggers": True,
            "plan_fill_factor": 0.85,
            "recommended_twist_deg": 0.0,
        })

    if 320 <= height <= 430 and slenderness >= 8.5 and program in ("office", "mixed"):
        return _apply_site_overlays({
            "typology_group": "T6",
            "typology": "SOM Ladder-Core System (Floor-by-Floor Composite Coupling)",
            "material": "Composite (RC core + 8 CFT/SRC perimeter megacolumns + composite coupling beams)",
            "lateral_notes": "Couples central RC core to 8 perimeter megacolumns on every floor, eliminating obstructive discrete 2-story outrigger floors.",
            "damping_tier": "Tier 1 (Beveled corners + micro-taper) + Tier 2 (Continuous Ladder-Core ductility).",
            "archetype_code": "C",
            "archetype": "Archetype C/D — Slender Beveled Ladder-Core Tower (Shum Yip Upperhills T1 lineage)",
            "uses_discrete_outriggers": False,
            "plan_fill_factor": 0.85,
            "recommended_twist_deg": 0.0,
        })

    if height >= 400 and program == "office" and slenderness <= 7.2 and base_area >= 3600 and seismic != "high":
        return _apply_site_overlays({
            "typology_group": "T5",
            "typology": "Bundled Steel Framed Tube / Multi-Volume Megaframe",
            "material": "Structural Steel Framed Tube or Composite Multi-Volume Megaframe",
            "lateral_notes": "3x3 modular framed tubes (4.57 m column spacing) or linked slender shafts stepping back at major tiers to disrupt vortices.",
            "damping_tier": "Tier 1 (Asymmetric bundled-tube step-backs) + Tier 2 (High perimeter tube stiffness).",
            "archetype_code": "B",
            "archetype": "Archetype B — Asymmetric Bundled-Tube Matrix (Willis Tower / Suzhou CSC lineage)",
            "uses_discrete_outriggers": False,
            "plan_fill_factor": 0.92,
            "recommended_twist_deg": 0.0,
        })

    if height >= 400:
        if seismic == "high" and program == "office":
            return _apply_site_overlays({
                "typology_group": "T3",
                "typology": "Hybrid RC Core + Perimeter Steel Moment Frame (+ Outriggers if H/B > 8.5)",
                "material": "High-strength RC core (80-96 MPa) + ductile perimeter steel frame",
                "lateral_notes": "Monolithic RC core resists shear while redundant perimeter steel frame delivers seismic ductility and column-free spans.",
                "damping_tier": "Tier 1 (45-deg chamfered taper) + Tier 2 (Hybrid stiffness); evaluate EBF/viscous dampers if high seismic+typhoon.",
                "archetype_code": "C",
                "archetype": "Archetype C — Square-to-Octagon Chamfered Prism (One WTC lineage)",
                "uses_discrete_outriggers": slenderness > 8.5,
                "plan_fill_factor": 0.85,
                "recommended_twist_deg": 45.0,
            })
        return _apply_site_overlays({
            "typology_group": "T2",
            "typology": "Composite Core + Sloping Perimeter Megaframe + Outrigger/Belt Trusses",
            "material": "Concrete-Steel Composite (RC core + CFT/SRC megacolumns + steel floor framing)",
            "lateral_notes": "Central RC core linked to 8-12 sloping/stepped perimeter megacolumns via 2-story outriggers & belt trusses every ~20-25 floors.",
            "damping_tier": "Tier 1 (Continuous taper + rounded/chamfered corners + porous crown) + Tier 2 (Outrigger megaframe); Tier 3 TSD only if typhoon + H/B > 8.5.",
            "archetype_code": "D",
            "archetype": "Archetype D — Curved Undulating Taper (Tianjin CTF / Jin Mao / Ningbo Center lineage)",
            "uses_discrete_outriggers": True,
            "plan_fill_factor": 0.85,
            "recommended_twist_deg": 0.0,
        })

    # 300 - 399 m tier
    if seismic == "high" or effective_wind == "typhoon":
        arch_code = "G" if effective_wind == "typhoon" and seismic != "high" else "E"
        return _apply_site_overlays({
            "typology_group": "T7" if arch_code == "E" else "T9",
            "typology": "Load-Responsive Exoskeleton / Composite Core + Outriggers & Ductile Steel Links (EBF)",
            "material": "Composite (CFT diagrid/megacolumns + RC core + replaceable steel shear links)",
            "lateral_notes": "Pair stiff core-outrigger or exterior variable-angle diagrid with Eccentrically Braced Frames (EBF) or ductile fuse links.",
            "damping_tier": "Tier 1 (Elliptical/chamfered taper or wind portals) + Tier 2 (Ductile EBF/diagrid) + Tier 3 (TSD if typhoon residential/hotel).",
            "archetype_code": arch_code,
            "archetype": "Archetype E or G — Braced Exoskeleton or Aerodynamic Portal (CITIC T1 / Taipei Twin / Pearl River lineage)",
            "uses_discrete_outriggers": True,
            "plan_fill_factor": 0.85,
            "recommended_twist_deg": 0.0,
        })

    if slenderness <= 6.8:
        if program in ("residential", "hotel"):
            return _apply_site_overlays({
                "typology_group": "T9",
                "typology": "Circular RC Core + Rotating Perimeter Frame (Helical Twist)",
                "material": "High-strength Cast-in-Place RC Core + Rotating Perimeter Columns",
                "lateral_notes": "Cylindrical central RC core with identical floor plates rotating 1.2 deg/floor (90 deg total) to disrupt vortex shedding.",
                "damping_tier": "Tier 1 (90-deg helical twist) + Tier 2 (Cylindrical RC core stiffness).",
                "archetype_code": "F",
                "archetype": "Archetype F — Helical Twisting Tower (Cayan Tower lineage)",
                "uses_discrete_outriggers": False,
                "plan_fill_factor": 0.85,
                "recommended_twist_deg": 90.0,
            })
        return _apply_site_overlays({
            "typology_group": "T2",
            "typology": "Composite Core + Perimeter Moment/Framed Tube",
            "material": "Concrete-Steel Composite (RC core + perimeter composite frame)",
            "lateral_notes": "Stiff central RC core working with perimeter frame/tube; discrete outriggers optional at this moderate slenderness.",
            "damping_tier": "Tier 1 (Corner chamfers, fillets, or 45-deg planar morph) + Tier 2 (Core-frame interaction).",
            "archetype_code": "C",
            "archetype": "Archetype C or F — Chamfered Prism or 45-Deg Planar Morph (One Manhattan West / Nanchang Greenland lineage)",
            "uses_discrete_outriggers": False,
            "plan_fill_factor": 0.88,
            "recommended_twist_deg": 0.0,
        })

    return _apply_site_overlays({
        "typology_group": "T2",
        "typology": "Composite Core + Single/Dual Outrigger & Belt Trusses",
        "material": "Concrete-Steel Composite (RC core + composite perimeter megacolumns)",
        "lateral_notes": "Central RC core + 1-2 outrigger/belt levels co-located within mechanical/refuge bands.",
        "damping_tier": "Tier 1 (Tapering + corner chamfer/fillet) + Tier 2 (Outrigger stiffness).",
        "archetype_code": "C",
        "archetype": "Archetype C/D — Tapered Chamfered or Rounded-Corner Tower",
        "uses_discrete_outriggers": True,
        "plan_fill_factor": 0.85,
        "recommended_twist_deg": 0.0,
    })


def select_aerodynamics(height: float, slenderness: float, wind: str, twist_deg: float = 0.0, site_constraint: str = "none") -> dict:
    """Determine aerodynamic shaping parameters and taper targets."""
    effective_wind = "typhoon" if site_constraint == "coastal-typhoon" else wind
    if height >= 550:
        taper = 0.25 if height >= 650 else 0.48
        setbacks = 18 if height >= 650 else 4
        tactic = "Multi-tier helical/staggered setbacks + continuous tapering + porous crown or split-core void"
    elif height >= 400 or slenderness >= 8.5 or effective_wind == "typhoon":
        taper = 0.55 if slenderness >= 8.5 else 0.65
        setbacks = 3
        tactic = "Continuous taper + corner fillets/chamfers (>=12% width) + 3 setbacks or porous wind-bleed crown"
    elif twist_deg >= 45.0:
        taper = 0.90 if twist_deg >= 90.0 else 0.85
        setbacks = 0
        tactic = f"{int(twist_deg)}-deg helical twist / planar morph + rounded/chamfered corners"
    else:
        taper = 0.75
        setbacks = 2
        tactic = "Corner chamfers/fillets (10-15% width) + subtle taper OR 45-90 deg helical twist"
    return {
        "recommended_tactic": tactic,
        "target_taper_top_to_base": taper,
        "recommended_setback_tiers": setbacks,
        "recommended_twist_deg": twist_deg,
        "corner_chamfer_or_fillet_ratio": "12-15% of local face width",
    }


def load_precedents(
    height: float,
    width: float,
    depth: float,
    program: str,
    slenderness: float,
    wind: str,
    seismic: str,
    site_constraint: str = "none",
    top_n: int = 4,
) -> list:
    """Rank closest real SOM supertall precedents using multi-factor similarity."""
    if not os.path.exists(DATASET_JSON):
        return []
    with open(DATASET_JSON, "r", encoding="utf-8") as f:
        profiles = json.load(f)

    aspect = max(width, depth) / min(width, depth)
    scored = []
    for p in profiles:
        h = float(p["height_architectural_m"])
        hb = float(p["parametric_3d_geometry"].get("slenderness_hb_est") or 7.5)
        fn = (p.get("functions") or "").lower()
        typ = (p["structural_system"].get("typology_family") or "").lower()
        lat = (p["structural_system"].get("lateral_system") or "").lower()
        aero = (p["massing_aerodynamics"].get("primary_aero_tactic") or "").lower()
        wind_notes = (p["massing_aerodynamics"].get("wind_notes") or "").lower()
        podium = (p["urban_site"].get("podium_integration") or "").lower()
        sust = (p["sustainability_mep"].get("highlights") or "").lower()
        blob = " ".join([typ, lat, aero, wind_notes, podium, sust])

        prog_pen = 0.0 if (program == "mixed" or program in fn) else 35.0
        score = abs(h - height) * 0.7 + abs(hb - slenderness) * 18.0 + prog_pen

        if p.get("tier") == "canon":
            score -= 10.0
        if wind == "typhoon" and any(k in blob for k in ("typhoon", "portal", "porous", "tsd", "sloshing", "elliptical", "curved")):
            score -= 18.0
        if seismic == "high" and any(k in blob for k in ("seismic", "ebf", "ductile", "link", "ladder-core", "moment frame")):
            score -= 18.0
        if site_constraint == "rail-tracks" and any(k in blob for k in ("rail", "track", "buttress", "funnel", "v-lattice", "v-shaped")):
            score -= 40.0
        elif site_constraint == "existing-foundation" and "reused" in blob:
            score -= 40.0
        elif site_constraint == "hot-arid" and any(k in blob for k in ("desert", "solar", "stone", "dubai", "kuwait")):
            score -= 22.0
        elif site_constraint == "coastal-typhoon" and any(k in blob for k in ("coastal", "typhoon", "marine", "taipei", "busan")):
            score -= 25.0

        if aspect >= 1.6 and any(k in (p["massing_aerodynamics"].get("plan_archetype") or "").lower() for k in ("square", "y-shaped", "3x3")):
            score += 18.0

        scored.append((score, p))

    scored.sort(key=lambda x: x[0])
    out = []
    for _, p in scored[:top_n]:
        out.append({
            "slug": p["slug"],
            "name": p["name"],
            "city": p["city"],
            "country": p["country"],
            "status": p["status"],
            "height_m": float(p["height_architectural_m"]),
            "floors": p.get("floors_above") or "N/A",
            "typology": p["structural_system"]["typology_family"],
            "aero_tactic": p["massing_aerodynamics"]["primary_aero_tactic"],
            "slenderness_est": float(p["parametric_3d_geometry"]["slenderness_hb_est"]),
            "ctbuh_url": p["ctbuh_url"],
        })
    return out


def evaluate(args) -> dict:
    """Compute preliminary engineering, core/transit, and 3D parameters for a brief."""
    min_b = min(args.width, args.depth)
    slenderness = round(args.height / min_b, 2)
    prog = PROGRAM_DEFAULTS[args.program]

    podium_h = round(args.height * (0.08 if args.height >= 400 else 0.10), 1)
    occ_ratio = 0.76 if args.height >= 600 else (0.88 if args.height >= 450 else 0.93)
    occ_h = round(args.height * occ_ratio, 1)
    crown_h = round(args.height - occ_h, 1)

    est_floors = max(1, round((occ_h - 8.0) / prog["f2f"]))
    mech_interval = 22 if args.height >= 450 else 20
    mech_floors = list(range(mech_interval, est_floors, mech_interval))

    base_area = args.width * args.depth
    struct = select_structural_system(
        args.height, slenderness, base_area, args.program, args.wind_zone, args.seismic_zone, args.site_constraint
    )
    aero = select_aerodynamics(
        args.height, slenderness, args.wind_zone, struct["recommended_twist_deg"], args.site_constraint
    )
    taper = aero["target_taper_top_to_base"]
    top_w = round(args.width * taper, 2)
    top_d = round(args.depth * taper, 2)

    taper_area_factor = (1.0 + taper + taper ** 2) / 3.0
    est_gfa = round(base_area * struct["plan_fill_factor"] * taper_area_factor * est_floors)
    elev_by_floors = (est_floors / 10.0) * prog["elev_per_10f"]
    elev_by_gfa = est_gfa / 4696.0
    est_elevators = max(8, round(0.55 * elev_by_floors + 0.45 * elev_by_gfa))
    elev_speed = 10.0 if args.height >= 480 else (8.0 if args.height >= 360 else 7.0)
    if args.height >= 700:
        sky_lobbies = [round(est_floors * 0.28), round(est_floors * 0.52), round(est_floors * 0.76)]
    elif args.height >= 420:
        sky_lobbies = [round(est_floors * 0.42), round(est_floors * 0.72)]
    elif args.height >= 350:
        sky_lobbies = [round(est_floors * 0.50)]
    else:
        sky_lobbies = []

    outrigger_floors = mech_floors if struct["uses_discrete_outriggers"] else []
    if "Ladder-Core" in struct["typology"]:
        outrigger_note = "None — continuous floor-by-floor Ladder-Core coupling eliminates discrete outriggers"
    elif outrigger_floors:
        outrigger_note = "Co-located within mechanical/refuge bands"
    else:
        outrigger_note = "Optional / not required at moderate slenderness"

    # Gate #21: curtain wall module 1.50 m divides structural bay grid cleanly
    mullion_m = 1.5
    bay_m = 9.0 if args.program in ("office", "mixed") else 7.5

    # Feasibility & Gate #21 warnings
    warnings = []
    if slenderness > 11.5:
        warnings.append(
            f"Extreme slenderness H/B={slenderness} exceeds SOM empirical envelope (<=10.5-11.0); "
            f"widen base min dimension to >= {round(args.height / 10.5, 1)} m or switch to Buttressed Core / TMD-assisted residential profile."
        )
    core_w_base = (base_area * prog["core_ratio"]) ** 0.5
    core_w_top = core_w_base * 0.65
    min_top_lease = (min(top_w, top_d) - core_w_top) * 0.5
    if min_top_lease < 6.0 and args.height < 600:
        warnings.append(
            f"Upper tapered footprint ({top_w} x {top_d} m) leaves est. lease span ~{round(min_top_lease, 1)} m (<6.0 m) "
            f"around dropped-off core (~{round(core_w_top, 1)} m); reduce taper aggressiveness or widen base."
        )
    rem_w = min(args.width % bay_m, bay_m - (args.width % bay_m))
    rem_d = min(args.depth % bay_m, bay_m - (args.depth % bay_m))
    if rem_w > 0.35 or rem_d > 0.35:
        snap_w = max(bay_m, round(args.width / bay_m) * bay_m)
        snap_d = max(bay_m, round(args.depth / bay_m) * bay_m)
        warnings.append(
            f"Gate #21 bay alignment: base footprint [{args.width}, {args.depth}] m is not an integer multiple of "
            f"{bay_m} m bay grid (nearest snapped footprint: [{snap_w:.1f}, {snap_d:.1f}] m)."
        )

    setback_z = []
    setback_floors = []
    tiers = aero["recommended_setback_tiers"]
    if tiers > 0:
        seen_fl = set()
        for k in range(1, tiers + 1):
            frac = 0.28 + 0.62 * (k / (tiers + 0.5))
            fl_idx = max(1, min(est_floors - 1, round(est_floors * frac)))
            if mech_floors and tiers <= 4:
                nearest_m = min(mech_floors, key=lambda mf: abs(mf - fl_idx))
                if abs(nearest_m - fl_idx) <= 5 and nearest_m not in seen_fl:
                    fl_idx = nearest_m
            if fl_idx not in seen_fl:
                seen_fl.add(fl_idx)
                setback_floors.append(fl_idx)
                setback_z.append(round(fl_idx * prog["f2f"], 1))

    return {
        "inputs": {
            "height_m": args.height,
            "base_width_m": args.width,
            "base_depth_m": args.depth,
            "program": args.program,
            "wind_zone": args.wind_zone,
            "seismic_zone": args.seismic_zone,
            "site_constraint": args.site_constraint,
        },
        "site_notes": SITE_CONSTRAINT_NOTES[args.site_constraint],
        "feasibility_warnings": warnings,
        "geometry_and_ratios": {
            "slenderness_hb": slenderness,
            "slenderness_assessment": (
                "Ultra-slender (>9.5) — requires Buttressed Core, Ladder-Core, or high-mass RC + aggressive setbacks"
                if slenderness > 9.5
                else ("Slender (7.5-9.5) — outriggers/megaframe + aerodynamic shaping mandatory" if slenderness >= 7.5 else "Moderate supertall slenderness (<7.5)")
            ),
            "podium_height_m": podium_h,
            "occupied_height_m": occ_h,
            "crown_or_spire_height_m": crown_h,
            "estimated_floors_above": est_floors,
            "typical_floor_to_floor_m": prog["f2f"],
            "mech_refuge_floors": mech_floors,
            "outrigger_floors": outrigger_floors,
            "outrigger_notes": outrigger_note,
        },
        "structural_recommendation": struct,
        "aerodynamic_recommendation": aero,
        "core_and_vertical_transit": {
            "target_core_to_floor_ratio": prog["core_ratio"],
            "target_net_to_gross_efficiency": "68-75%",
            "target_lease_span_m": f"{prog['lease_span'][0]}-{prog['lease_span'][1]} m",
            "estimated_tower_gfa_m2": est_gfa,
            "estimated_elevators": est_elevators,
            "recommended_top_elevator_speed_ms": elev_speed,
            "recommended_sky_lobby_floors": sky_lobbies,
            "drift_limit": "H/450 - H/500 (50-100 yr wind)",
            "peak_10yr_accel_limit_milli_g": prog["milli_g_limit"],
        },
        "parametric_3d_bounds": {
            "coordinate_system": "Z-up, 1 unit = 1 meter, tower centered at (0, 0)",
            "recommended_archetype_code": struct["archetype_code"],
            "recommended_bpy_template": ARCHETYPE_TEMPLATE_MAP[struct["archetype_code"]],
            "base_footprint_m": [args.width, args.depth],
            "top_footprint_m": [top_w, top_d],
            "corner_chamfer_m": round(min_b * 0.12, 2),
            "setback_floors": setback_floors,
            "setback_elevations_m": setback_z,
            "recommended_twist_deg": aero["recommended_twist_deg"],
            "structural_bay_grid_m": bay_m,
            "curtain_wall_mullion_pitch_m": mullion_m,
            "modules_per_bay": round(bay_m / mullion_m),
        },
        "closest_som_precedents": load_precedents(
            args.height, args.width, args.depth, args.program, slenderness,
            args.wind_zone, args.seismic_zone, args.site_constraint, top_n=4
        ),
    }


def format_markdown(res: dict) -> str:
    """Render evaluation dict as concise engineering markdown."""
    inp = res["inputs"]
    geo = res["geometry_and_ratios"]
    st = res["structural_recommendation"]
    ae = res["aerodynamic_recommendation"]
    cv = res["core_and_vertical_transit"]
    p3 = res["parametric_3d_bounds"]

    lines = [
        f"# SOM Supertall Preliminary Evaluation ({inp['height_m']} m {inp['program'].title()} Tower)",
        "",
        "## 1. Geometry, Site & Slenderness",
        f"- **Footprint & Slenderness:** {inp['base_width_m']} m x {inp['base_depth_m']} m | **$H/B_{{\\min}} = {geo['slenderness_hb']}$** ({geo['slenderness_assessment']})",
        f"- **Vertical Zoning:** Podium `0-{geo['podium_height_m']} m` | Occupied up to `{geo['occupied_height_m']} m` (~{geo['estimated_floors_above']} floors @ `{geo['typical_floor_to_floor_m']} m` f2f) | Crown/Spire `{geo['crown_or_spire_height_m']} m`",
        f"- **Mechanical / Refuge Bands:** Floors `{geo['mech_refuge_floors']}` | **Outriggers:** `{geo['outrigger_floors']}` ({geo['outrigger_notes']})",
        f"- **Site Context (`{inp['site_constraint']}`):** {res['site_notes']}",
    ]
    if res.get("feasibility_warnings"):
        lines.append("")
        lines.append("> **Feasibility & Gate Warnings:**")
        for w in res["feasibility_warnings"]:
            lines.append(f"> - {w}")
    lines += [
        "",
        "## 2. Recommended SOM Structural System",
        f"- **Typology:** **{st['typology']}**",
        f"- **Material:** {st['material']}",
        f"- **Lateral Mechanics:** {st['lateral_notes']}",
        f"- **3-Tier Damping Hierarchy:** {st['damping_tier']}",
        "",
        "## 3. Aerodynamic Shaping (Tier 1)",
        f"- **Strategy:** {ae['recommended_tactic']}",
        f"- **Target Taper ($W_{{top}}/W_{{base}}$):** `{ae['target_taper_top_to_base']}` | **Setback Tiers:** `{ae['recommended_setback_tiers']}` | **Twist:** `{ae['recommended_twist_deg']}°` | **Corners:** {ae['corner_chamfer_or_fillet_ratio']}",
        "",
        "## 4. Core, Lease Span & Vertical Transit",
        f"- **Core-to-Floor Target:** `{int(cv['target_core_to_floor_ratio']*100)}%` | **Net-to-Gross:** {cv['target_net_to_gross_efficiency']} | **Lease Span:** {cv['target_lease_span_m']}",
        f"- **Estimated GFA:** ~{cv['estimated_tower_gfa_m2']:,} m² | **Elevators:** ~{cv['estimated_elevators']} (@ {cv['recommended_top_elevator_speed_ms']} m/s) | **Sky Lobbies:** `{cv['recommended_sky_lobby_floors']}`",
        f"- **Serviceability Targets:** Drift `{cv['drift_limit']}` | 10-yr Peak Acceleration `<= {cv['peak_10yr_accel_limit_milli_g']} milli-g`",
        "",
        "## 5. Parametric 3D Generation Bounds (Blender / CAD)",
        f"- **Archetype & Template:** {st['archetype']} (`{p3['recommended_archetype_code']}` -> `{p3['recommended_bpy_template']}`)",
        f"- **Base -> Top Extents:** `{p3['base_footprint_m']}` m -> `{p3['top_footprint_m']}` m | **Corner Chamfer/Fillet:** `{p3['corner_chamfer_m']} m` | **Twist:** `{p3['recommended_twist_deg']}°`",
        f"- **Setback Floors & Elevations (Z):** Floors `{p3['setback_floors']}` -> `{p3['setback_elevations_m']}` m",
        f"- **Tectonic Grid:** `{p3['structural_bay_grid_m']} m` structural bay = `{p3['modules_per_bay']}` x `{p3['curtain_wall_mullion_pitch_m']} m` curtain wall modules",
        "",
        "## 6. Closest Real SOM Precedents",
    ]
    for pr in res["closest_som_precedents"]:
        lines.append(
            f"- **{pr['name']}** ({pr['city']}, {pr['country']} — {pr['height_m']} m, {pr['floors']}F, {pr['status']}): "
            f"*{pr['typology']}* | Aero: *{pr['aero_tactic']}* | Est. $H/B$: `{pr['slenderness_est']}` | {pr['ctbuh_url']}"
        )
    return "\n".join(lines)


def run_lookup(query: str, fmt: str) -> None:
    """Look up specific SOM tower profile(s) by slug or name substring."""
    with open(DATASET_JSON, "r", encoding="utf-8") as f:
        profiles = json.load(f)
    q = query.strip().lower()
    matches = [p for p in profiles if q in p["slug"].lower() or q in p["name"].lower()]
    if fmt == "json":
        print(json.dumps(matches, indent=2, ensure_ascii=False))
        return
    if not matches:
        print(f"No SOM tower matched query: `{query}`")
        return
    for p in matches:
        print(f"### {p['id']:02d}. {p['name']} (`{p['slug']}`, tier `{p['tier']}`, `{p.get('canonical_archetype', '?')}/{p.get('canonical_typology_group', '?')}`)")
        print(f"- **Location & Status:** {p['city']}, {p['country']} | {p['status']} ({p.get('completion_year') or 'TBD'})")
        print(f"- **Metrics:** Arch `{p['height_architectural_m']} m` | Occ `{p.get('height_occupied_m')} m` | Floors `{p.get('floors_above')}` | GFA `{p.get('tower_gfa_m2')}` m² | Elevators `{p.get('num_elevators')}` @ `{p.get('top_elevator_speed_ms')}` m/s")
        print(f"- **Material & Program:** {p['structural_material']} (canonical: `{p.get('canonical_material', '?')}`) | {p['functions']}")
        print(f"- **Structure:** `{p['structural_system']['typology_family']}` — {p['structural_system']['lateral_system']}")
        print(f"- **Aero & 3D:** {p['massing_aerodynamics']['plan_archetype']} | *{p['massing_aerodynamics']['primary_aero_tactic']}* | Taper `{p['massing_aerodynamics']['taper_ratio_top_to_base']}` | Twist `{p['massing_aerodynamics']['helical_twist_deg']}°` | Est. $H/B$ `{p['parametric_3d_geometry']['slenderness_hb_est']}`")
        print(f"- **Facade & Damping:** {p['facade_tectonics']['expression']} | Damping: {p['wind_seismic_damping']['damping_strategy']}")
        if p.get("data_quality_flags"):
            print(f"- **Data Flags:** {'; '.join(p['data_quality_flags'])}")
        print(f"- **CTBUH:** {p['ctbuh_url']}\n")


def run_filter(args) -> None:
    """Filter SOM 57-tower CSV dataset by height, material, typology, country, or status."""
    with open(DATASET_CSV, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        h = float(r["height_architectural_m"])
        if args.min_height is not None and h < args.min_height:
            continue
        if args.max_height is not None and h > args.max_height:
            continue
        if args.material:
            ml = args.material.lower()
            raw_m = (r.get("structural_material") or "").lower()
            can_m = (r.get("canonical_material") or "").lower()
            if ml not in raw_m and ml != can_m:
                continue
        if args.typology and args.typology.lower() not in (r.get("typology_family") or "").lower():
            continue
        if args.typology_group and args.typology_group.upper() != (r.get("canonical_typology_group") or "").upper():
            continue
        if args.archetype and args.archetype.upper() != (r.get("canonical_archetype") or "").upper():
            continue
        if args.country and args.country.lower() not in (r.get("country") or "").lower():
            continue
        if args.status and args.status.lower() not in (r.get("status") or "").lower():
            continue
        out.append(r)

    if args.format == "json":
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return
    print(f"Matched {len(out)} / {len(rows)} SOM supertalls:\n")
    print("| ID | Arch/Typ | Name | City, Country | H (m) | Status | Material | Typology |")
    print("|---:|---|---|---|---:|---|---|---|")
    for r in out:
        print(f"| {r['id']} | `{r.get('canonical_archetype','')}/{r.get('canonical_typology_group','')}` | {r['name']} | {r['city']}, {r['country']} | {r['height_architectural_m']} | {r['status']} | {r['structural_material']} | {r['typology_family']} |")


def main():
    parser = argparse.ArgumentParser(description="Evaluate a supertall brief or query SOM's 57-tower dataset.")
    parser.add_argument("--height", type=float, help="Target architectural height in meters (>=300)")
    parser.add_argument("--width", type=float, help="Base width in meters (>0)")
    parser.add_argument("--depth", type=float, help="Base depth in meters (>0)")
    parser.add_argument("--program", choices=["office", "residential", "hotel", "mixed"], default="mixed")
    parser.add_argument("--wind-zone", choices=["low", "moderate", "high", "typhoon"], default="high")
    parser.add_argument("--seismic-zone", choices=["low", "moderate", "high"], default="moderate")
    parser.add_argument(
        "--site-constraint",
        choices=["none", "rail-tracks", "existing-foundation", "coastal-typhoon", "hot-arid"],
        default="none",
        help="Site or climate constraint guiding transfer/foundation/envelope selection",
    )
    parser.add_argument("--lookup", type=str, help="Query tower profile(s) by slug or name substring")
    parser.add_argument("--filter", action="store_true", help="Filter the 57-tower dataset using filter flags below")
    parser.add_argument("--min-height", type=float, help="Minimum height (m) for --filter")
    parser.add_argument("--max-height", type=float, help="Maximum height (m) for --filter")
    parser.add_argument("--material", type=str, help="Material substring or canonical family filter (e.g. Composite, All-Steel, All-Concrete)")
    parser.add_argument("--typology", type=str, help="Detailed typology substring filter for --filter")
    parser.add_argument("--typology-group", type=str, choices=["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9"], help="Canonical structural typology group (T1–T9) for --filter")
    parser.add_argument("--archetype", type=str, choices=["A", "B", "C", "D", "E", "F", "G"], help="Canonical 3D massing archetype (A–G) for --filter")
    parser.add_argument("--country", type=str, help="Country substring filter for --filter")
    parser.add_argument("--status", type=str, help="Status substring filter for --filter")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()

    if args.lookup:
        run_lookup(args.lookup, args.format)
        return
    if args.filter:
        run_filter(args)
        return

    if args.height is None or args.width is None or args.depth is None:
        parser.error("--height, --width, and --depth are required unless using --lookup or --filter.")
    if args.height < 300:
        parser.error("--height must be >= 300 meters for supertall evaluation.")
    if args.width <= 0 or args.depth <= 0:
        parser.error("--width and --depth must be strictly > 0 meters.")

    res = evaluate(args)
    if args.format == "json":
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(format_markdown(res))


if __name__ == "__main__":
    main()
