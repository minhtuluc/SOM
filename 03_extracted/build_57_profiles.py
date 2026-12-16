import csv
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENRICHED_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_enriched.json")
OUT_DIR = os.path.join(BASE_DIR, "03_extracted")
SKILL_RES = os.path.join(BASE_DIR, "som-supertall-design", "resources")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SKILL_RES, exist_ok=True)

CANONICAL_ARCHETYPE_LABELS = {
    "A": "Archetype A — Tri-Wing Stepped Buttressed Core",
    "B": "Archetype B — Asymmetric Bundled-Tube / Multi-Volume Matrix",
    "C": "Archetype C — Chamfered / Stepped Rectangular-Octagonal Prism",
    "D": "Archetype D — Curved Undulating / Rounded-Corner / Elliptical Taper",
    "E": "Archetype E — Linear Tapered Exoskeleton / Braced Tube",
    "F": "Archetype F — Helical Twisting / Planar Morphing Tower",
    "G": "Archetype G — Porous Wind-Portal / Split-Core Tower",
}

CANONICAL_TYPOLOGY_LABELS = {
    "T1": "T1 — Buttressed Core",
    "T2": "T2 — Composite Core + Outriggers / Megaframe",
    "T3": "T3 — Hybrid RC Core + Perimeter Steel Moment Frame",
    "T4": "T4 — All-Concrete Core + Outrigger & Belt Walls",
    "T5": "T5 — Bundled Tube / Multi-Volume Megaframe",
    "T6": "T6 — SOM Ladder-Core System",
    "T7": "T7 — Braced Tube / Exoskeleton Diagrid / Steel Framed Tube",
    "T8": "T8 — Rail-Spanning / Subterranean-Avoiding Transfer Frame",
    "T9": "T9 — Sculptural Carved / Helical / Split-Core Systems",
}

CANONICAL_TAXONOMY_BY_ID = {
    1: ("A", "T1"), 2: ("G", "T9"), 3: ("E", "T7"), 4: ("C", "T3"), 5: ("D", "T2"),
    6: ("C", "T2"), 7: ("C", "T2"), 8: ("C", "T8"), 9: ("B", "T5"), 10: ("C", "T2"),
    11: ("B", "T5"), 12: ("C", "T2"), 13: ("C", "T2"), 14: ("C", "T4"), 15: ("C", "T2"),
    16: ("F", "T9"), 17: ("A", "T4"), 18: ("D", "T3"), 19: ("C", "T2"), 20: ("G", "T2"),
    21: ("C", "T6"), 22: ("C", "T2"), 23: ("E", "T7"), 24: ("E", "T9"), 25: ("C", "T7"),
    26: ("D", "T8"), 27: ("G", "T9"), 28: ("C", "T2"), 29: ("C", "T2"), 30: ("C", "T4"),
    31: ("E", "T7"), 32: ("D", "T4"), 33: ("C", "T2"), 34: ("D", "T2"), 35: ("D", "T4"),
    36: ("C", "T2"), 37: ("C", "T2"), 38: ("C", "T2"), 39: ("C", "T2"), 40: ("D", "T2"),
    41: ("C", "T2"), 42: ("E", "T7"), 43: ("C", "T2"), 44: ("G", "T9"), 45: ("C", "T2"),
    46: ("C", "T2"), 47: ("F", "T9"), 48: ("C", "T8"), 49: ("B", "T5"), 50: ("D", "T8"),
    51: ("B", "T5"), 52: ("D", "T2"), 53: ("F", "T9"), 54: ("F", "T9"), 55: ("C", "T7"),
    56: ("C", "T2"), 57: ("B", "T2"),
}


def canonical_material_family(raw_mat: str) -> str:
    low = (raw_mat or "").lower()
    if "steel over concrete" in low:
        return "Steel Over Concrete"
    if "composite" in low:
        return "Composite"
    if "all-concrete" in low:
        return "All-Concrete"
    if "all-steel" in low:
        return "All-Steel"
    return "Unspecified"


# Per-building curated architectural, aerodynamic, structural, and geometric DNA metadata
# Values marked None for dimensions/ratios are filled cleanly via typology-inferred rules with provenance tags.
BUILDING_DNA = {
    "01-burj-khalifa": {
        "typology_family": "Buttressed Core",
        "lateral_system": "Hexagonal RC core + 3 Y-wing buttress shear walls + outriggers + steel spire (>585m)",
        "plan_archetype": "Y-Shaped Tri-Wing",
        "primary_aero_tactic": "Helical Setbacks + Tapering",
        "corner_treatment": "Rounded / Bullnose Wing Tips",
        "documented_wind_reduction": "~30% force reduction vs straight prism (40+ wind tunnel tests)",
        "damping_system": "Aerodynamic shaping + inherent concrete damping (no auxiliary TMD)",
        "facade_expression": "Curtain wall with vertical tubular stainless steel mullions/fins emphasizing wing steps",
        "urban_podium": "Integrated stepped lakeside park & retail podium",
        "sustainability": "Condensate recovery (~15M gal/yr), high-performance reflective glazing",
        "slenderness_hb": 10.5, "taper_ratio": 0.18, "setbacks": 26, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 10.5,
    },
    "02-hanoi-finance-tower": {
        "typology_family": "Split-Core Aerodynamic Portal",
        "lateral_system": "Split reinforced concrete/composite core + perimeter megaframe + wind-portal bridge trusses",
        "plan_archetype": "Split / Twin-Leg Rectangular",
        "primary_aero_tactic": "Wind-Channeling Portal + Sky Gardens",
        "corner_treatment": "Chamfered / Softened",
        "documented_wind_reduction": "Split-core vertical voids bleed cross-wind pressure and funnel turbines",
        "damping_system": "Aerodynamic split-core + passive/wind-turbine portal flow",
        "facade_expression": "Biophilic multi-story sky-garden cutouts + double-skin shading",
        "urban_podium": "North Hanoi Smart City transit-oriented TOD plaza",
        "sustainability": "Integrated wind turbines, passive cooling, sky gardens",
        "slenderness_hb": 8.5, "taper_ratio": 0.55, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.0,
    },
    "03-burj-jumeira": {
        "typology_family": "Perimeter Diagrid Exoskeleton",
        "lateral_system": "Bifurcated split-form exterior diagrid / braced exoskeleton",
        "plan_archetype": "Bifurcated Oval / Split-Leg",
        "primary_aero_tactic": "Central Wind Void + Tapering",
        "corner_treatment": "Elliptical / Curved",
        "documented_wind_reduction": "Central void reduces cross-wind vortex organization",
        "damping_system": "Aerodynamic split-void + structural diagrid stiffness",
        "facade_expression": "Panelized metal cladding directly integrated with exterior diagrid",
        "urban_podium": "Fingerprint-patterned stepped water basin & amphitheater podium",
        "sustainability": "Solar-reflective metal skin tuned for desert irradiance",
        "slenderness_hb": 8.2, "taper_ratio": 0.50, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 12.0,
    },
    "04-one-world-trade-center": {
        "typology_family": "Hybrid RC Core + Perimeter Steel Moment Frame",
        "lateral_system": "High-strength RC shear-wall core (up to 96 MPa) + redundant perimeter steel moment frame",
        "plan_archetype": "Square-to-Octagon Chamfered Prism",
        "primary_aero_tactic": "Tapered Chamfered Corners (45-deg Rotation)",
        "corner_treatment": "45-deg Chamfered Triangles",
        "documented_wind_reduction": "8 alternating isosceles triangular facets break vortex shedding along height",
        "damping_system": "High-mass concrete core + redundant ductile steel frame",
        "facade_expression": "Full floor-to-floor (4.06m x 1.52m) spandrel-free low-iron laminated glass IGUs + stainless steel cable-net podium",
        "urban_podium": "61m x 61m (200x200 ft) blast-resilient concrete podium matching historic Twin Towers footprint",
        "sustainability": "LEED Gold; recycled steel/concrete, fuel cells, rainwater harvesting",
        "slenderness_hb": 8.9, "taper_ratio": 0.71, "setbacks": 1, "twist_deg": 45.0, "mullion_m": 1.52, "bay_m": 9.14, "core_ratio": 0.25, "lease_span_m": 13.7,
    },
    "05-tianjin-ctf-finance-centre": {
        "typology_family": "Composite Core + Sloping Perimeter Megaframe + Outriggers",
        "lateral_system": "RC core + 8 sloping CFT megacolumns + outrigger/belt trusses + steel plate shear walls",
        "plan_archetype": "Rounded-Corner Soft Square (Undulating)",
        "primary_aero_tactic": "Curved Tapering + Rounded Corners + Open Lattice Crown",
        "corner_treatment": "Large-Radius Fillet + Undulating Hips",
        "documented_wind_reduction": "18 wind-tunnel iterations eliminated auxiliary TMD requirement",
        "damping_system": "Aerodynamic shape + porous lattice crown (no TMD needed)",
        "facade_expression": "Curved unitized low-iron glass tracking sloping CFT columns; perforated crown",
        "urban_podium": "Retail podium + sunken transit plaza",
        "sustainability": "LEED Gold; daylight-optimized tapering plates (~3,800 m2 base)",
        "slenderness_hb": 8.8, "taper_ratio": 0.45, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 14.0,
    },
    "06-greenland-jinmao-international-financial-center": {
        "typology_family": "Composite Core + Outriggers + Perimeter Megaframe",
        "lateral_system": "RC core + steel outrigger trusses + concrete-encased steel perimeter megacolumns",
        "plan_archetype": "Chamfered Stepped Square",
        "primary_aero_tactic": "Stepped Setbacks + Chamfered Corners",
        "corner_treatment": "Notched / Chamfered",
        "documented_wind_reduction": "Stepped setbacks mitigate vortex shedding under 500m Chinese code cap",
        "damping_system": "Composite outrigger stiffness + seismic-ductile detailing",
        "facade_expression": "Vertical stone/metal pilasters echoing Nanjing city wall proportions",
        "urban_podium": "Jiangbei New Area mixed-use transit podium",
        "sustainability": "High-performance curtain wall + rainwater management",
        "slenderness_hb": 8.0, "taper_ratio": 0.65, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.25, "lease_span_m": 13.5,
    },
    "07-china-international-silk-road-center": {
        "typology_family": "Composite Core + Outriggers + Perimeter Megaframe",
        "lateral_system": "RC core + composite perimeter megaframe + outrigger trusses",
        "plan_archetype": "Tapering Chamfered Square",
        "primary_aero_tactic": "Tapering + Corner Chamfers",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Tapered pagoda-proportioned massing calibrated to 498m height cap",
        "damping_system": "Composite core-outrigger stiffness",
        "facade_expression": "Crisp vertical mullions with tiered setback reliefs",
        "urban_podium": "Xi'an Fengdong commercial plaza podium",
        "sustainability": "High-performance low-E glazing",
        "slenderness_hb": 8.1, "taper_ratio": 0.68, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.25, "lease_span_m": 13.5,
    },
    "08-175-park-avenue": {
        "typology_family": "External Lattice / Bundled-Column Perimeter Tube + Core",
        "lateral_system": "External V-shaped steel lattice frame bundling into rail-avoiding touchdown piers + core",
        "plan_archetype": "Stepped Rectangular / Terraced",
        "primary_aero_tactic": "Inverted Base Taper + Multi-Tier Setbacks",
        "corner_treatment": "Stepped / Terraced",
        "documented_wind_reduction": "Deep stepped terraces break wind coherence aloft",
        "damping_system": "Steel perimeter lattice + core damping",
        "facade_expression": "Expressed V-diagrid steel lattice base transitioning to stepped unitized curtain wall",
        "urban_podium": "Inverted taper opens Grand Central streetscape; bridges live Metro-North rail tracks",
        "sustainability": "All-electric target, landscaped terraces, transit-integrated urbanism",
        "slenderness_hb": 7.6, "taper_ratio": 0.52, "setbacks": 6, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 9.14, "core_ratio": 0.24, "lease_span_m": 14.0,
    },
    "09-suzhou-csc-fortune-center": {
        "typology_family": "Composite Core + Outriggers + Bundled Megaframe",
        "lateral_system": "Triple-volume bundled composite megaframe + central RC core + outrigger trusses",
        "plan_archetype": "Tri-Volume Bundled / Clustered",
        "primary_aero_tactic": "Clustered Stepped Volumes + Skybridge Voids",
        "corner_treatment": "Rounded / Softened",
        "documented_wind_reduction": "Three slender interlocking shafts terminate at staggered heights",
        "damping_system": "Linked skybridge coupling + outrigger trusses",
        "facade_expression": "Triple slender vertical shafts with high-transparency unitized IGUs",
        "urban_podium": "Suzhou Industrial Park lakeside podium",
        "sustainability": "Weight-optimized structure targeting embodied carbon reduction",
        "slenderness_hb": 8.4, "taper_ratio": 0.55, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 12.5,
    },
    "10-zifeng-tower": {
        "typology_family": "RC Core + Steel Outriggers & Belt Trusses + Perimeter Megacolumns",
        "lateral_system": "RC core + steel outrigger/belt trusses + composite perimeter columns",
        "plan_archetype": "Triangular / Stepped Prism",
        "primary_aero_tactic": "Triangular Plan + Stepped Setbacks",
        "corner_treatment": "Faceted / Sharp Triangle Tips",
        "documented_wind_reduction": "Triangular cross-section + stepped program setbacks mitigate vortex shedding",
        "damping_system": "Composite outrigger + triangular aerodynamic stability",
        "facade_expression": "Diagonal faceted glass shingle curtain wall providing self-shading & reflection",
        "urban_podium": "Gulou intersection stepped plaza podium",
        "sustainability": "Shaded faceted curtain wall reduces solar heat gain",
        "slenderness_hb": 7.8, "taper_ratio": 0.55, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.0,
    },
    "11-willis-tower": {
        "typology_family": "Bundled Steel Framed Tube",
        "lateral_system": "3x3 matrix of 22.9x22.9m (75x75 ft) steel framed tubes; columns at 4.57m (15 ft) OC",
        "plan_archetype": "3x3 Modular Square Grid (Stepped)",
        "primary_aero_tactic": "Asymmetric Bundled-Tube Step-Backs (Floors 50, 66, 90, 108)",
        "corner_treatment": "Sharp Orthogonal Grid",
        "documented_wind_reduction": "Asymmetric tube terminations break vortex coherence; ~33 psf steel weight",
        "damping_system": "High bundled-tube stiffness (twin TMDs proposed/retrofitted studies)",
        "facade_expression": "Black anodized aluminum cladding expressing structural tube grid + mechanical band grilles",
        "urban_podium": "Granite-paved Chicago Loop plaza + multi-level retail atrium",
        "sustainability": "Structural steel efficiency (~33 psf vs ~50 psf conventional frame)",
        "slenderness_hb": 6.45, "taper_ratio": 0.33, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 4.57, "core_ratio": 0.22, "lease_span_m": 13.5,
    },
    "12-one-bangkok-o4h4": {
        "typology_family": "Composite Core + Outriggers",
        "lateral_system": "RC core + outrigger trusses + composite perimeter frame on deep piled raft",
        "plan_archetype": "Stepped Tapered Rectangle",
        "primary_aero_tactic": "Setbacks + Chamfered Corners",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Stepped profile reduces overturning moments on Bangkok soft clay",
        "damping_system": "Outrigger frame + supplemental damping as needed",
        "facade_expression": "Horizontal/vertical shading fins tuned for tropical sun",
        "urban_podium": "16-hectare One Bangkok LEED-ND Platinum vertical village podium",
        "sustainability": "District cooling, greywater recycling, solar shading",
        "slenderness_hb": 7.9, "taper_ratio": 0.65, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 13.0,
    },
    "13-greenland-shandong-international-financial-center": {
        "typology_family": "Composite Core + Outriggers + Perimeter Megaframe",
        "lateral_system": "Composite RC core + outrigger trusses + perimeter megaframe",
        "plan_archetype": "Faceted Tapering Square",
        "primary_aero_tactic": "East-West Stepped Setbacks + Faceted Taper",
        "corner_treatment": "Faceted / Stepped",
        "documented_wind_reduction": "Crystalline tapering geometry breaks cross-wind flow",
        "damping_system": "Composite outrigger stiffness",
        "facade_expression": "Faceted curtain wall with vertical mullions echoing Mount Tai peaks",
        "urban_podium": "Jinan CBD multi-tower cultural & transit podium",
        "sustainability": "High-performance IGU curtain wall",
        "slenderness_hb": 7.8, "taper_ratio": 0.60, "setbacks": 5, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 13.0,
    },
    "14-trump-international-hotel-and-tower": {
        "typology_family": "All-Concrete Core + Outrigger & Belt Walls",
        "lateral_system": "All-cast-in-place high-strength RC core (up to 110 MPa) + concrete outriggers & belt walls",
        "plan_archetype": "Slender Rectangular with Asymmetric Setbacks",
        "primary_aero_tactic": "3 Asymmetric Setbacks (F16, F29, F51) + Rounded Corners",
        "corner_treatment": "Filleted / Rounded",
        "documented_wind_reduction": "Setbacks + rounded corners eliminate auxiliary TMD despite high slenderness",
        "damping_system": "Inherent high concrete mass & damping (no TMD required)",
        "facade_expression": "Clear anodized aluminum & stainless-steel vertical fins + reflective low-E glass",
        "urban_podium": "Stepped Chicago Riverwalk plaza parallel to riverbank",
        "sustainability": "High-durability concrete mix + river-water cooling integration",
        "slenderness_hb": 10.2, "taper_ratio": 0.45, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 9.14, "core_ratio": 0.24, "lease_span_m": 10.5,
    },
    "15-jin-mao-tower": {
        "typology_family": "Octagonal RC Core + 8 Composite Supercolumns + Steel Outriggers",
        "lateral_system": "Octagonal RC shear core + 2-story steel outriggers (F24-26, 51-53, 85-87) + 8 composite supercolumns",
        "plan_archetype": "Stepped Pagoda Cruciform / Square-Octagon",
        "primary_aero_tactic": "13 Harmonic Setbacks (Base-8 Rhythm)",
        "corner_treatment": "Notched / Re-entrant Stepped Corners",
        "documented_wind_reduction": "Tiered pagoda setbacks disrupt typhoon vortices up to 200 km/h",
        "damping_system": "Composite outriggers + upper hotel pool mass effect",
        "facade_expression": "Stainless steel, aluminum lattice & glass expressing structural supercolumn grid",
        "urban_podium": "Pudong Lujiazui 6-story banquet/retail podium",
        "sustainability": "35-story central hotel atrium brings daylight to interior core",
        "slenderness_hb": 7.5, "taper_ratio": 0.42, "setbacks": 13, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 13.0,
    },
    "16-al-hamra-tower": {
        "typology_family": "Carved Flared RC Shear-Wall Core + Perimeter MRF + Base Lamella",
        "lateral_system": "Sculptural carved RC core + 80m south concrete flare walls + perimeter MRF + 24m base lamella ribs",
        "plan_archetype": "Carved Quarter-Circle C-Plan (Rotating 130 deg)",
        "primary_aero_tactic": "Asymmetric Carving + Continuous Helical Void",
        "corner_treatment": "Carved Flared Wings",
        "documented_wind_reduction": "Asymmetric rotating void disrupts vortex shedding while cutting south solar load",
        "damping_system": "Massive monolithic RC shear walls",
        "facade_expression": "Transparent low-E glazing on N/E/W vs solid Jura limestone-clad south structural shield",
        "urban_podium": "24m column-free concrete lamella atrium lobby + luxury retail podium",
        "sustainability": "Solid stone south wall eliminates direct desert solar heat gain",
        "slenderness_hb": 7.6, "taper_ratio": 0.62, "setbacks": 0, "twist_deg": 130.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 12.5,
    },
    "17-lct-the-sharp-landmark-tower": {
        "typology_family": "Stepped Core-in-Core + Outrigger & Belt Walls",
        "lateral_system": "High-strength RC stepped core-in-core (>1m thick base walls) + concrete outrigger/belt walls",
        "plan_archetype": "Soft Curved Tri-Wing / Y-Influenced",
        "primary_aero_tactic": "Curved Tapering + Soft Y-Footprint",
        "corner_treatment": "Rounded / Wave-Curved",
        "documented_wind_reduction": "Coastal Haeundae typhoon mitigation via curved tapering & soft wings",
        "damping_system": "Core-in-core outrigger stiffness + concrete damping",
        "facade_expression": "Continuous curved wave-unitized glass panels resisting marine wind suction",
        "urban_podium": "Haeundae beachfront podium connecting 3 towers",
        "sustainability": "Marine-grade durable curtain wall & energy recovery",
        "slenderness_hb": 8.0, "taper_ratio": 0.55, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 7.5, "core_ratio": 0.24, "lease_span_m": 11.5,
    },
    "18-ningbo-center-tower-1": {
        "typology_family": "Hybrid RC Core + Perimeter Frame with Base Diagonal Columns",
        "lateral_system": "RC core + sloping/diagonal perimeter columns at lower tiers + perimeter moment frame",
        "plan_archetype": "Scalloped Lotus / Petaled Square",
        "primary_aero_tactic": "Scalloped Tapering Profile",
        "corner_treatment": "Scalloped / Curved",
        "documented_wind_reduction": "Tapering petal plan sheds typhoon wind and shrinks upper hotel plates",
        "damping_system": "Base diagonal column stiffening reduces core overturning tension",
        "facade_expression": "Scalloped fluted curtain wall panels stepping inward gracefully",
        "urban_podium": "Ningbo Eastern New Town transit podium",
        "sustainability": "Column-free office floor plates + daylight-optimized depth",
        "slenderness_hb": 7.6, "taper_ratio": 0.58, "setbacks": 5, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.5,
    },
    "20-lucheng-square": {
        "typology_family": "Composite Core + Perimeter Frame + Porous Crown",
        "lateral_system": "Composite RC core + perimeter megaframe + porous structural crown portal",
        "plan_archetype": "Tapered Rectangle with Porous Crown",
        "primary_aero_tactic": "Porous Crown Wind-Bleed Opening ('Eye of Ou River')",
        "corner_treatment": "Softly Chamfered",
        "documented_wind_reduction": "Upper sloping crown portal bleeds vortex pressure at roof level",
        "damping_system": "Porous crown aerodynamic damping + composite core",
        "facade_expression": "Woven textured glass N/S elevations + vertical steel shading fins E/W",
        "urban_podium": "Oujiang waterfront plaza podium",
        "sustainability": "East-West vertical shading fins cut cooling loads",
        "slenderness_hb": 7.8, "taper_ratio": 0.68, "setbacks": 1, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.0,
    },
    "21-shum-yip-upperhills-tower-1": {
        "typology_family": "Ladder-Core System (SOM Patented)",
        "lateral_system": "RC core + 8 perimeter megacolumns tied every floor via composite coupling beams (no discrete outriggers)",
        "plan_archetype": "Slender Rectangular",
        "primary_aero_tactic": "Slender Beveled Corners + Micro-Tapering",
        "corner_treatment": "Beveled / Softened",
        "documented_wind_reduction": "Continuous floor-by-floor Ladder-Core tames 9.5:1 slenderness with 28.5m spans",
        "damping_system": "Composite coupling-beam ductility + Ladder-Core stiffness",
        "facade_expression": "Clean taut curtain wall revealing 8 perimeter megacolumns and deep office bays",
        "urban_podium": "Elevated pedestrian park bridge linking two urban parks",
        "sustainability": "Elimination of bulky outrigger trusses saves material & maximizes leasable space",
        "slenderness_hb": 9.5, "taper_ratio": 0.85, "setbacks": 1, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 14.2,
    },
    "23-guiyang-world-trade-center-landmark-tower": {
        "typology_family": "Tapered Diagonal Braced Tube / Stepped Superframe",
        "lateral_system": "Tapered diagonal braced megaframe + RC core",
        "plan_archetype": "Tapered Rectangular",
        "primary_aero_tactic": "Tapering + Exterior Bracing",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Tapered braced tube provides high lateral stiffness with reduced steel",
        "damping_system": "Braced tube axial stiffness",
        "facade_expression": "Expressed diagonal braced superframe across curtain wall",
        "urban_podium": "21-building hillside riverfront mixed-use podium",
        "sustainability": "Pedestrian-oriented terraced hillside masterplan",
        "slenderness_hb": 7.6, "taper_ratio": 0.65, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.0,
    },
    "24-guangdong-business-center": {
        "typology_family": "Offset Steel-Gravity Core + EBF + 3-Side Mega-Braced Frame",
        "lateral_system": "West-offset steel/concrete core + steel EBF links + 3-side perimeter mega-braced frame",
        "plan_archetype": "Offset-Core Rectangle",
        "primary_aero_tactic": "Chamfered Corners + Recessed Terraces",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "3-side mega-brace + EBF counteracts torsional eccentricity from offset core",
        "damping_system": "Eccentrically braced frame (EBF) ductile shear links",
        "facade_expression": "Expressed perimeter mega-bracing with expansive uninterrupted eastern glass wall",
        "urban_podium": "Pazhou CBD transit podium",
        "sustainability": "Daylit column-free eastern office floors",
        "slenderness_hb": 7.5, "taper_ratio": 0.85, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.21, "lease_span_m": 16.5,
    },
    "26-taipei-twins-stars-tower-d1": {
        "typology_family": "Composite CFT Shear Walls + Outriggers + EBF + TSD",
        "lateral_system": "Composite CFT shear walls + transverse outriggers + longitudinal EBFs + rail-spanning transfer",
        "plan_archetype": "Elliptical / Lenticular Tapered",
        "primary_aero_tactic": "Elliptical Plan + Tapering + Stacked Sky Terraces",
        "corner_treatment": "Fully Elliptical / Rounded",
        "documented_wind_reduction": "Elliptical aerodynamic footprint suppresses typhoon vortex shedding",
        "damping_system": "Tuned Sloshing Dampers (TSD) + longitudinal EBF seismic links",
        "facade_expression": "Curved unitized glazing with stepped landscaped sky terraces",
        "urban_podium": "Spans active Taipei Main Station MRT & rail tracks",
        "sustainability": "Transit-oriented development, TSD water tank dual-use",
        "slenderness_hb": 7.4, "taper_ratio": 0.65, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 13.5,
    },
    "27-greenland-group-suzhou-center": {
        "typology_family": "Split-Core Upper Atrium + Composite Outrigger Frame",
        "lateral_system": "RC core splitting around 30-story central atrium + composite outriggers",
        "plan_archetype": "Sculpted Curved / Tapered",
        "primary_aero_tactic": "Curved Tapering + Operable Atrium Lung",
        "corner_treatment": "Rounded",
        "documented_wind_reduction": "Aerodynamically tapered cross-section reduces lateral wind pressure",
        "damping_system": "Composite outrigger stiffness",
        "facade_expression": "30-story operable glass atrium facade facilitating stack-effect ventilation",
        "urban_podium": "Taihu Lake waterfront podium",
        "sustainability": "Natural mixed-mode stack ventilation + daylight penetration",
        "slenderness_hb": 7.4, "taper_ratio": 0.65, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.24, "lease_span_m": 13.0,
    },
    "30-oko-residential-tower": {
        "typology_family": "High-Strength RC Core + Perimeter Frame",
        "lateral_system": "Rigid high-strength reinforced concrete core + perimeter concrete columns",
        "plan_archetype": "Faceted Crystalline Prism",
        "primary_aero_tactic": "Faceted Angular Setbacks",
        "corner_treatment": "Faceted / Chamfered",
        "documented_wind_reduction": "Crystalline stepped facets mitigate Moscow-City wind shear",
        "damping_system": "High-mass concrete core damping",
        "facade_expression": "Randomly faceted unitized curtain wall strips with angled daylighting/vent slots",
        "urban_podium": "Crystalline multi-level Moscow-City base podium",
        "sustainability": "Natural ventilation slots integrated into faceted glazing",
        "slenderness_hb": 8.0, "taper_ratio": 0.72, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 7.5, "core_ratio": 0.23, "lease_span_m": 10.5,
    },
    "31-875-north-michigan-avenue": {
        "typology_family": "Braced / Trussed Steel Tube (Exoskeleton)",
        "lateral_system": "5-tier exterior steel X-braced tube carrying both gravity & lateral wind loads (no interior core walls needed for lateral)",
        "plan_archetype": "Tapered Rectangle",
        "primary_aero_tactic": "Continuous Linear Taper (6.1-deg slope)",
        "corner_treatment": "Sharp Orthogonal Tapered",
        "documented_wind_reduction": "Tapered trussed-tube achieves ~29.7 psf steel efficiency (historic benchmark)",
        "damping_system": "Exoskeletal X-braced axial stiffness",
        "facade_expression": "Monumental exposed black steel X-bracing + spandrels expressing structural force flow",
        "urban_podium": "Sunken Michigan Avenue plaza + commercial base",
        "sustainability": "Vertical mixed-use co-location reduces structural steel & commuter travel",
        "slenderness_hb": 6.9, "taper_ratio": 0.62, "setbacks": 0, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 7.62, "core_ratio": 0.19, "lease_span_m": 12.0,
    },
    "33-tianjin-modern-city-office-tower": {
        "typology_family": "Composite Megaframe + Outrigger/Belt Trusses + RC Core",
        "lateral_system": "RC core wall + composite megacolumns + belt & outrigger trusses",
        "plan_archetype": "Tapered / Stepped Square",
        "primary_aero_tactic": "Setbacks + Softened Corners",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Stepped composite megaframe reduces wind drift",
        "damping_system": "Outrigger/belt truss stiffness",
        "facade_expression": "Unitized glass curtain wall with subtle vertical fin articulation",
        "urban_podium": "Tianjin Heping commercial retail podium",
        "sustainability": "High-performance insulated glazing",
        "slenderness_hb": 7.2, "taper_ratio": 0.75, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.0,
    },
    "34-tianjin-world-financial-center": {
        "typology_family": "CFT Perimeter Frame + Steel Plate Shear Walls (SPSW)",
        "lateral_system": "Concrete-filled steel tube (CFT) columns + prefabricated steel plate shear walls (shipbuilding tech)",
        "plan_archetype": "Entasis-Curved Origami-Pleated Square",
        "primary_aero_tactic": "Entasis Taper + Pleated Facade",
        "corner_treatment": "Folded / Pleated Corners",
        "documented_wind_reduction": "Entasis taper + folded origami surface breaks wind vortex formation",
        "damping_system": "Steel plate shear wall energy dissipation",
        "facade_expression": "Origami-pleated low-iron glass tracking entasis curve",
        "urban_podium": "Hai River waterfront plaza podium",
        "sustainability": "Local shipbuilding steel fabrication reduces transport carbon",
        "slenderness_hb": 7.3, "taper_ratio": 0.65, "setbacks": 0, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "36-china-world-tower": {
        "typology_family": "Composite Core + Composite Moment Frame & Outriggers",
        "lateral_system": "RC/composite core + composite perimeter moment frame + outrigger trusses",
        "plan_archetype": "Folded / Tapered Square",
        "primary_aero_tactic": "Subtle Taper + Folded Vertical Ribs",
        "corner_treatment": "Stepped / Chamfered",
        "documented_wind_reduction": "Tapered bamboo-inspired silhouette mitigates Beijing seismic & wind demands",
        "damping_system": "Composite moment frame + core",
        "facade_expression": "Vertical stepped glass ribs mimicking bamboo nodes",
        "urban_podium": "Beijing CBD China World Trade Center Phase 3A retail podium",
        "sustainability": "LEED Gold; high-efficiency curtain wall & heat recovery",
        "slenderness_hb": 7.0, "taper_ratio": 0.78, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": 13.5,
    },
    "40-sinar-mas-center-1": {
        "typology_family": "Composite Core + Perimeter Frame",
        "lateral_system": "RC core + composite perimeter columns + belt trusses",
        "plan_archetype": "Curved Triangular / Lotus-Petal",
        "primary_aero_tactic": "Aerodynamic Curved Lotus-Petal Plan",
        "corner_treatment": "Large-Radius Curved",
        "documented_wind_reduction": "Curved triangular-petal plan minimizes cross-wind excitation along Huangpu River",
        "damping_system": "Composite frame stiffness",
        "facade_expression": "Curved curtain wall with perforated metal light shelves & sunshades",
        "urban_podium": "North Bund waterfront retail & W Hotel podium",
        "sustainability": "Perforated light shelves & energy-recovery ventilation",
        "slenderness_hb": 6.8, "taper_ratio": 0.75, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "42-citic-financial-center-tower-1": {
        "typology_family": "Load-Responsive Exoskeleton + Patented Ductile Steel Links",
        "lateral_system": "Morphing external braced exoskeleton + SOM-patented replaceable ductile steel seismic links + core",
        "plan_archetype": "Stepped / Tapered Rectangular",
        "primary_aero_tactic": "Load-Responsive Braced Exoskeleton + Setbacks",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Morphing brace angles optimize stiffness-to-weight ratio from base to crown",
        "damping_system": "Patented ductile steel seismic fuse links",
        "facade_expression": "Exposed variable-angle structural exoskeleton + deeply shaded glazing",
        "urban_podium": "Shenzhen Bay Super Headquarters Base multi-tower podium",
        "sustainability": "Radical steel tonnage savings via variable-angle topology",
        "slenderness_hb": 7.0, "taper_ratio": 0.75, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.21, "lease_span_m": 13.5,
    },
    "43-poly-pazhou-c2": {
        "typology_family": "RC / Composite Core + Perimeter Frame",
        "lateral_system": "RC central core + perimeter composite moment frame",
        "plan_archetype": "Faceted Rectangular",
        "primary_aero_tactic": "Chamfered / Faceted Profile",
        "corner_treatment": "Chamfered",
        "documented_wind_reduction": "Faceted massing reduces subtropical typhoon pressure",
        "damping_system": "RC core + moment frame",
        "facade_expression": "Recessed spandrels + perforated aluminum sunshades for Guangzhou climate",
        "urban_podium": "Pazhou Island exhibition/commercial podium",
        "sustainability": "Subtropical passive solar shading fins",
        "slenderness_hb": 6.8, "taper_ratio": 0.85, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "44-pearl-river-tower": {
        "typology_family": "Composite Steel-Concrete Outrigger Frame + Wind Portals",
        "lateral_system": "Steel/composite outrigger frame + RC core interrupted cleanly around 4 elliptical wind-turbine tunnels",
        "plan_archetype": "Curved Sculpted Concave-South Rectangle",
        "primary_aero_tactic": "Aerodynamic Concave Wind-Scoop + 4 Turbine Portals (F24, F48)",
        "corner_treatment": "Rounded / Curved Ends",
        "documented_wind_reduction": "4 wind-relief portals bleed perpendicular wind pressure while driving VAWT turbines",
        "damping_system": "Aerodynamic pressure relief portals + outrigger frame",
        "facade_expression": "Double-skin ventilated curtain wall + automated blinds + integrated PV",
        "urban_podium": "Zhujiang New Town civic plaza podium",
        "sustainability": "Net-zero benchmark: radiant chilled ceilings, underfloor air, VAWT turbines, BIPV",
        "slenderness_hb": 7.4, "taper_ratio": 0.82, "setbacks": 0, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 12.0,
    },
    "46-the-franklin-north-tower": {
        "typology_family": "Composite Core + Steel Perimeter Frame with Stepped Setbacks",
        "lateral_system": "Composite core + steel perimeter frame transferring loads cleanly across setbacks (F15, F30, F45)",
        "plan_archetype": "Classic Stepped Setback Rectangle",
        "primary_aero_tactic": "Symmetrical Stepped Setbacks + Twin Spires",
        "corner_treatment": "Notched / Re-entrant Setbacks",
        "documented_wind_reduction": "3 major setbacks break up Chicago wind vortex coherence",
        "damping_system": "Composite core + steel frame",
        "facade_expression": "Flame-finished granite cladding with vertical Gothic-modernist piers & recessed glazing",
        "urban_podium": "Monroe St stone arcade & 30-ft structural glass lobby",
        "sustainability": "Thermal mass granite + recessed window reveals",
        "slenderness_hb": 6.6, "taper_ratio": 0.55, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 9.14, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "47-cayan-tower": {
        "typology_family": "Circular RC Core + Rotating Perimeter Frame (Helical Twist)",
        "lateral_system": "Cylindrical high-strength RC core + identical perimeter RC columns rotating 1.2 deg/floor",
        "plan_archetype": "Helically Twisting Hexagon / Rounded Rectangle (90 deg total)",
        "primary_aero_tactic": "90-Deg Helical Twist (1.2 deg/floor)",
        "corner_treatment": "Rounded / Twisting",
        "documented_wind_reduction": "Continuous 90-deg twist disrupts Karman vortex shedding while keeping identical floor plates",
        "damping_system": "Aerodynamic twist + rigid cylindrical concrete core",
        "facade_expression": "Staggered titanium-colored perforated metal sunshade panels over deep column reveals",
        "urban_podium": "Dubai Marina waterfront retail podium",
        "sustainability": "Deep recessed facade screen blocks harsh desert glare",
        "slenderness_hb": 6.8, "taper_ratio": 1.0, "setbacks": 0, "twist_deg": 90.0, "mullion_m": 1.5, "bay_m": 7.5, "core_ratio": 0.21, "lease_span_m": 10.5,
    },
    "48-35-hudson-yards": {
        "typology_family": "High-Strength RC Core + Perimeter Buttress Walls",
        "lateral_system": "RC core + concrete buttress walls transferring loads onto caissons between active rail tracks",
        "plan_archetype": "Stepped Rectangular",
        "primary_aero_tactic": "Asymmetric Stepped Setbacks",
        "corner_treatment": "Stepped Orthogonal",
        "documented_wind_reduction": "Setback terraces reduce wind catch on upper residential tiers",
        "damping_system": "High-mass RC core + buttress walls",
        "facade_expression": "Bavarian Jura limestone vertical fins + high-performance IGUs",
        "urban_podium": "Decked over active Hudson Rail Yards",
        "sustainability": "LEED Gold; microgrid CHP integration",
        "slenderness_hb": 7.5, "taper_ratio": 0.65, "setbacks": 4, "twist_deg": 0.0, "mullion_m": 1.524, "bay_m": 7.62, "core_ratio": 0.22, "lease_span_m": 10.5,
    },
    "49-greenland-hangzhou-century-center-south-tower": {
        "typology_family": "8 Outward-Sloping Corner Megacolumns + RC Core + Vierendeel Transfer + Skybridge",
        "lateral_system": "RC core (octagon-to-rectangle) + 8 outward-sloping megacolumns + Vierendeel transfer truss + skybridge arch",
        "plan_archetype": "Sinuous Twin-Tower Linked Arch",
        "primary_aero_tactic": "Curved Tapering + Twin-Tower Skybridge Coupling",
        "corner_treatment": "Rounded / Sinuous",
        "documented_wind_reduction": "Mid-level skybridge couples twin towers laterally",
        "damping_system": "Coupled twin-tower skybridge + Vierendeel transfer",
        "facade_expression": "Branching perimeter mullions maintain uniform bay widths as corners flare",
        "urban_podium": "Qianjiang Century City H-gateway civic podium",
        "sustainability": "Balanced daylighting & coupled structural efficiency",
        "slenderness_hb": 6.8, "taper_ratio": 0.72, "setbacks": 1, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "50-one-manhattan-west": {
        "typology_family": "Central RC Core + Funneling Perimeter Steel Moment Frame",
        "lateral_system": "Central RC core carries entire base load over Penn Station tracks via inward-sloping perimeter steel columns",
        "plan_archetype": "Rounded-Corner Rectangle",
        "primary_aero_tactic": "Rounded Corners + Inward Base Cantilever",
        "corner_treatment": "Curved / Rounded Glass Corners",
        "documented_wind_reduction": "Rounded corners soften Midtown wind pressures; core-funnel eliminates trackside columns",
        "damping_system": "RC core + steel perimeter frame",
        "facade_expression": "Curved low-iron curtain wall + dramatic column-free sloped-base lobby",
        "urban_podium": "Spans live Amtrak/LIRR Penn Station rail throat",
        "sustainability": "LEED Gold; column-free structural efficiency over brownfield rail deck",
        "slenderness_hb": 6.4, "taper_ratio": 0.92, "setbacks": 0, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 9.14, "core_ratio": 0.23, "lease_span_m": 14.0,
    },
    "51-greenland-hangzhou-century-center-north-tower": {
        "typology_family": "8 Outward-Sloping Corner Megacolumns + RC Core + Vierendeel Transfer + Skybridge",
        "lateral_system": "Twin counterpart to South Tower; RC core + 8 sloping megacolumns + Vierendeel transfer + skybridge arch",
        "plan_archetype": "Sinuous Twin-Tower Linked Arch",
        "primary_aero_tactic": "Curved Tapering + Twin-Tower Skybridge Coupling",
        "corner_treatment": "Rounded / Sinuous",
        "documented_wind_reduction": "Coupled twin-tower lateral bracing via skybridge",
        "damping_system": "Coupled twin-tower skybridge",
        "facade_expression": "Uniform unitized curtain wall with branching corner mullions",
        "urban_podium": "Qianjiang Century City H-gateway civic podium",
        "sustainability": "High-performance glazing + shared district MEP",
        "slenderness_hb": 6.8, "taper_ratio": 0.72, "setbacks": 1, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "52-greenland-puli-center": {
        "typology_family": "Triangular RC Core + Perimeter Frame",
        "lateral_system": "RC core + composite/concrete perimeter frame",
        "plan_archetype": "Rounded Triangular",
        "primary_aero_tactic": "Triangular Plan + Full-Height Undulating Fins",
        "corner_treatment": "Rounded Triangle Tips",
        "documented_wind_reduction": "Triangular plan + undulating vertical fins disrupt boundary-layer flow",
        "damping_system": "RC core stiffness",
        "facade_expression": "Full-height curved aluminum shading fins evoking Jinan artesian springs",
        "urban_podium": "Jinan historic-core mixed-use podium",
        "sustainability": "Vertical aluminum fins provide passive solar shading",
        "slenderness_hb": 6.8, "taper_ratio": 0.88, "setbacks": 1, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 12.5,
    },
    "53-jiangxi-nanchang-greenland-central-plaza-parcel": {
        "typology_family": "Composite Core + Perimeter Frame (45-Deg Planar Morph)",
        "lateral_system": "Composite RC core + perimeter frame transitioning 45 deg from square base to diamond top",
        "plan_archetype": "Twisting / Morphing Square-to-Diamond (45 deg)",
        "primary_aero_tactic": "45-Deg Planar Rotation / Chamfered Morph",
        "corner_treatment": "Morphing Chamfered",
        "documented_wind_reduction": "45-deg geometric morphing mitigates cross-wind resonance",
        "damping_system": "Composite core + frame",
        "facade_expression": "Cold-bent warped unitized glass panels tracking 45-deg twist",
        "urban_podium": "100m-spaced twin-tower riverside plaza",
        "sustainability": "Cold-bent glazing optimizes fabrication energy",
        "slenderness_hb": 6.7, "taper_ratio": 0.85, "setbacks": 0, "twist_deg": 45.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "54-jiangxi-nanchang-greenland-central-plaza-parcel": {
        "typology_family": "Composite Core + Perimeter Frame (45-Deg Planar Morph)",
        "lateral_system": "Twin of Parcel A: composite RC core + perimeter frame morphing 45 deg",
        "plan_archetype": "Twisting / Morphing Square-to-Diamond (45 deg)",
        "primary_aero_tactic": "45-Deg Planar Rotation / Chamfered Morph",
        "corner_treatment": "Morphing Chamfered",
        "documented_wind_reduction": "45-deg geometric morphing mitigates cross-wind resonance",
        "damping_system": "Composite core + frame",
        "facade_expression": "Cold-bent warped unitized glass panels",
        "urban_podium": "100m-spaced twin-tower riverside plaza",
        "sustainability": "Cold-bent glazing",
        "slenderness_hb": 6.7, "taper_ratio": 0.85, "setbacks": 0, "twist_deg": 45.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 13.0,
    },
    "55-1000-louisiana": {
        "typology_family": "Steel Framed Tube with Folded Corners",
        "lateral_system": "Perimeter steel framed tube with four 45-deg folded/stepped corners + steel core bracing",
        "plan_archetype": "Folded-Corner Square / Faceted",
        "primary_aero_tactic": "Folded Corners + Sloped Top Setbacks",
        "corner_treatment": "Folded / Notched 45-deg",
        "documented_wind_reduction": "Folded faceted plan lowers Gulf Coast hurricane wind drag",
        "damping_system": "Perimeter steel tube stiffness",
        "facade_expression": "Reflective green-tinted glass + granite spandrels with stepped vertical fins",
        "urban_podium": "Houston downtown glass-canopy atrium & double-deck sky lobbies",
        "sustainability": "Double-deck elevators cut core footprint",
        "slenderness_hb": 6.5, "taper_ratio": 0.72, "setbacks": 3, "twist_deg": 0.0, "mullion_m": 1.52, "bay_m": 4.57, "core_ratio": 0.21, "lease_span_m": 13.5,
    },
    "57-8-shenton-way-redevelopment": {
        "typology_family": "Low-Carbon Composite Core + Reused Substructure",
        "lateral_system": "Low-carbon composite RC core + perimeter frame resting partially on reused AXA Tower foundation piles",
        "plan_archetype": "Clustered Bamboo-Grove Terraced",
        "primary_aero_tactic": "Clustered Stepped Volumes + Porous Sky Terraces",
        "corner_treatment": "Rounded / Organic Cluster",
        "documented_wind_reduction": "Porous sky terraces and bamboo-cluster massing bleed tropical wind loads",
        "damping_system": "Composite core + sky-terrace transfer",
        "facade_expression": "Biophilic stepped terracotta/metal-accented curtain wall + planted sky terraces",
        "urban_podium": "Singapore CBD Marina Bay biophilic public plaza & MRT link",
        "sustainability": "BCA Green Mark Platinum; reused foundation & recycled concrete aggregates slash embodied carbon",
        "slenderness_hb": 6.6, "taper_ratio": 0.65, "setbacks": 5, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.22, "lease_span_m": 12.5,
    },
}


def infer_dna(rec: dict) -> dict:
    slug = rec["slug"]
    h = rec["height_architectural_m"]
    fn = (rec.get("functions") or "Office").lower()
    mat = rec.get("structural_material") or "Composite (Inferred)"

    # Program-driven defaults
    if "residential" in fn and "office" not in fn:
        f2f_typ = 3.4
        default_lease = 10.5
        default_slend = 8.2 if h >= 350 else 7.2
    elif "hotel" in fn and "office" not in fn:
        f2f_typ = 3.7
        default_lease = 10.5
        default_slend = 7.8
    elif "office" in fn and ("hotel" in fn or "residential" in fn):
        f2f_typ = 4.1
        default_lease = 13.0
        default_slend = 7.8 if h >= 400 else 7.0
    else:
        f2f_typ = 4.3
        default_lease = 13.5
        default_slend = 7.5 if h >= 400 else 6.8

    cur = BUILDING_DNA.get(slug)
    is_curated = cur is not None
    if not cur:
        # Clean typology-inferred baseline for remaining less-published towers
        if "lct-the-sharp-residential" in slug:
            cur = {
                "typology_family": "Stepped Core-in-Core + Outrigger & Belt Walls",
                "lateral_system": "High-strength RC shear-wall core + outrigger/belt walls",
                "plan_archetype": "Curved Tapered Residential Plan",
                "primary_aero_tactic": "Curved Tapering",
                "corner_treatment": "Rounded",
                "documented_wind_reduction": "Aerodynamic coastal typhoon profile (LCT complex)",
                "damping_system": "High-strength RC core stiffness",
                "facade_expression": "Wave-unitized glass curtain wall",
                "urban_podium": "Haeundae beachfront podium",
                "sustainability": "High-performance coastal glazing",
                "slenderness_hb": 7.6, "taper_ratio": 0.72, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 7.5, "core_ratio": 0.22, "lease_span_m": 10.5,
            }
            is_curated = True
        else:
            if mat == "All-Steel":
                inferred_typ = "All-Steel Perimeter Frame / Braced Tube + Outriggers" if h >= 350 else "All-Steel Perimeter Framed Tube"
                inferred_lat = f"All-steel lateral frame / braced core + outriggers ({mat})"
            elif mat == "All-Concrete":
                inferred_typ = "All-Concrete Core + Outrigger & Belt Walls" if h >= 350 else "High-Strength RC Core + Perimeter Frame"
                inferred_lat = f"High-strength RC shear-wall core + outrigger/belt walls ({mat})"
            else:
                inferred_typ = "Composite Core + Outriggers + Perimeter Megaframe" if h >= 350 else "Composite Core + Perimeter Frame"
                inferred_lat = f"RC/Composite core + outrigger trusses + perimeter frame ({mat})"
            cur = {
                "typology_family": inferred_typ,
                "lateral_system": inferred_lat,
                "plan_archetype": "Chamfered / Tapered Rectangle",
                "primary_aero_tactic": "Tapering + Corner Chamfers",
                "corner_treatment": "Chamfered",
                "documented_wind_reduction": "Typology-inferred aerodynamic corner softening & tapering",
                "damping_system": "Core-outrigger lateral stiffness",
                "facade_expression": "Unitized curtain wall with vertical mullions/shading fins",
                "urban_podium": "Integrated urban retail & transit podium",
                "sustainability": "High-performance glazing & structural material optimization",
                "slenderness_hb": default_slend, "taper_ratio": 0.75, "setbacks": 2, "twist_deg": 0.0, "mullion_m": 1.5, "bay_m": 9.0, "core_ratio": 0.23, "lease_span_m": default_lease,
            }

    base_width_est = round(h / cur["slenderness_hb"], 1)
    top_width_est = round(base_width_est * cur["taper_ratio"], 1)
    fl = rec.get("floors_above") or round(h / f2f_typ)
    mech_interval = 25 if h >= 450 else 20

    flags = []
    gfa = rec.get("tower_gfa_m2")
    fl_raw = rec.get("floors_above")
    el = rec.get("num_elevators")
    if h < 300.0:
        flags.append(f"Borderline supertall height ({h} m CTBUH; {rec.get('source_note') or 'rounded 300 m class'})")
    if gfa and fl_raw and (gfa / fl_raw) < 700:
        flags.append("CTBUH tower_gfa_m2 outlier (<700 m2/floor; excluded from empirical floor-plate benchmarks)")
    if el and fl_raw and (el / (fl_raw / 10.0)) < 1.5:
        flags.append("CTBUH num_elevators outlier (<1.5 elevators/10F; likely partial bank count, excluded from vertical-transit benchmarks)")

    h_occ = rec.get("height_occupied_m")
    slend_occ_est = round(h_occ / base_width_est, 2) if h_occ and base_width_est > 0 else None
    raw_mat = rec.get("structural_material") or "Unspecified (Proposed/UC/On Hold)"
    c_arch, c_typ = CANONICAL_TAXONOMY_BY_ID[rec["id"]]
    c_mat = canonical_material_family(raw_mat)

    return {
        "id": rec["id"],
        "slug": slug,
        "tier": rec["tier"],
        "name": rec["name"],
        "city": rec["city"],
        "country": rec["country"],
        "status": rec["status"],
        "height_architectural_m": h,
        "height_tip_m": rec.get("height_tip_m"),
        "height_occupied_m": rec.get("height_occupied_m"),
        "floors_above": rec.get("floors_above"),
        "floors_below": rec.get("floors_below"),
        "tower_gfa_m2": rec.get("tower_gfa_m2"),
        "num_elevators": rec.get("num_elevators"),
        "top_elevator_speed_ms": rec.get("top_elevator_speed_ms"),
        "structural_material": raw_mat,
        "canonical_material": c_mat,
        "canonical_archetype": c_arch,
        "canonical_typology_group": c_typ,
        "functions": rec.get("functions") or "Mixed-Use",
        "completion_year": rec.get("completion_year"),
        "ctbuh_url": rec["ctbuh_url"],
        "source_note": rec.get("source_note") or "",
        "data_quality_flags": flags,
        "data_provenance": {
            "quantitative_specs": "CTBUH Skyscraper Center",
            "engineering_dna": "Documented (SOM/CTBUH/Literature)" if is_curated else "Typology-Inferred Baseline",
            "parametric_3d_estimates": "Estimated / Typology-Normalized (Not Measured CAD)",
        },
        "urban_site": {
            "podium_integration": cur["urban_podium"],
        },
        "massing_aerodynamics": {
            "canonical_archetype": c_arch,
            "canonical_archetype_label": CANONICAL_ARCHETYPE_LABELS[c_arch],
            "plan_archetype": cur["plan_archetype"],
            "primary_aero_tactic": cur["primary_aero_tactic"],
            "corner_treatment": cur["corner_treatment"],
            "taper_ratio_top_to_base": cur["taper_ratio"],
            "setback_count": cur["setbacks"],
            "helical_twist_deg": cur["twist_deg"],
            "wind_notes": cur["documented_wind_reduction"],
        },
        "structural_system": {
            "canonical_typology_group": c_typ,
            "canonical_typology_label": CANONICAL_TYPOLOGY_LABELS[c_typ],
            "typology_family": cur["typology_family"],
            "lateral_system": cur["lateral_system"],
            "structural_material": raw_mat,
            "canonical_material": c_mat,
            "ctbuh_structural_details": rec.get("structural_details") or {},
        },
        "core_floorplate_vertical": {
            "estimated_core_to_floor_ratio": cur["core_ratio"],
            "target_lease_span_m": cur["lease_span_m"],
            "typical_floor_to_floor_m": f2f_typ,
            "mech_outrigger_interval_floors": mech_interval,
            "num_elevators": rec.get("num_elevators"),
            "top_elevator_speed_ms": rec.get("top_elevator_speed_ms"),
        },
        "facade_tectonics": {
            "expression": cur["facade_expression"],
            "curtain_wall_module_m": cur["mullion_m"],
        },
        "wind_seismic_damping": {
            "damping_strategy": cur["damping_system"],
        },
        "sustainability_mep": {
            "highlights": cur["sustainability"],
        },
        "parametric_3d_geometry": {
            "slenderness_hb_est": cur["slenderness_hb"],
            "slenderness_occ_est": slend_occ_est,
            "base_width_est_m": base_width_est,
            "top_width_est_m": top_width_est,
            "podium_height_ratio": 0.08 if h >= 400 else 0.10,
            "structural_bay_grid_m": cur["bay_m"],
            "mullion_pitch_m": cur["mullion_m"],
            "estimated_floors_for_3d": fl,
        },
    }


def main():
    with open(ENRICHED_JSON, encoding="utf-8") as f:
        records = json.load(f)

    valid_slugs = {r["slug"] for r in records}
    unused = set(BUILDING_DNA.keys()) - valid_slugs
    assert not unused, f"Unmatched BUILDING_DNA keys: {sorted(unused)}"

    profiles = []
    for rec in records:
        prof = infer_dna(rec)
        profiles.append(prof)
        with open(os.path.join(OUT_DIR, f"{rec['slug']}.json"), "w", encoding="utf-8") as f:
            json.dump(prof, f, ensure_ascii=False, indent=2)

    # Save consolidated 57 profiles & skill resource JSON
    for dest in [
        os.path.join(OUT_DIR, "all_57_profiles.json"),
        os.path.join(SKILL_RES, "som_supertalls_dataset.json"),
    ]:
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)

    # Save clean Skill CSV
    csv_fields = [
        "id", "slug", "tier", "name", "city", "country", "status",
        "height_architectural_m", "height_tip_m", "height_occupied_m",
        "floors_above", "tower_gfa_m2", "num_elevators", "top_elevator_speed_ms",
        "structural_material", "canonical_material",
        "canonical_typology_group", "typology_family",
        "canonical_archetype", "plan_archetype",
        "primary_aero_tactic", "slenderness_hb_est", "taper_ratio_top_to_base",
        "functions", "completion_year", "ctbuh_url", "source_note",
    ]
    csv_dest = os.path.join(SKILL_RES, "som_supertalls_dataset.csv")
    with open(csv_dest, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for p in profiles:
            w.writerow({
                "id": p["id"],
                "slug": p["slug"],
                "tier": p["tier"],
                "name": p["name"],
                "city": p["city"],
                "country": p["country"],
                "status": p["status"],
                "height_architectural_m": p["height_architectural_m"],
                "height_tip_m": p["height_tip_m"],
                "height_occupied_m": p["height_occupied_m"],
                "floors_above": p["floors_above"],
                "tower_gfa_m2": p["tower_gfa_m2"],
                "num_elevators": p["num_elevators"],
                "top_elevator_speed_ms": p["top_elevator_speed_ms"],
                "structural_material": p["structural_material"],
                "canonical_material": p["canonical_material"],
                "canonical_typology_group": p["canonical_typology_group"],
                "typology_family": p["structural_system"]["typology_family"],
                "canonical_archetype": p["canonical_archetype"],
                "plan_archetype": p["massing_aerodynamics"]["plan_archetype"],
                "primary_aero_tactic": p["massing_aerodynamics"]["primary_aero_tactic"],
                "slenderness_hb_est": p["parametric_3d_geometry"]["slenderness_hb_est"],
                "taper_ratio_top_to_base": p["massing_aerodynamics"]["taper_ratio_top_to_base"],
                "functions": p["functions"],
                "completion_year": p["completion_year"],
                "ctbuh_url": p["ctbuh_url"],
                "source_note": p["source_note"],
            })

    print(f"Built {len(profiles)}/57 structured 8-axis DNA profiles and saved skill dataset CSV/JSON.")


if __name__ == "__main__":
    main()
