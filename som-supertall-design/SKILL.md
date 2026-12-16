---
name: som-supertall-design
description: >-
  Use this skill when designing, critiquing, evaluating, or parametrically modeling
  supertall and megatall skyscrapers (>=300 m) in the architectural and structural
  engineering DNA of Skidmore, Owings & Merrill (SOM). Covers both (A) integrated
  architectural-structural-aerodynamic design consulting and review, and (B) procedural
  3D geometric rules for Blender, CAD, or Grasshopper generation grounded in SOM's
  57-tower >=300 m portfolio.
---

# SOM Supertall Skyscraper Design & Parametric DNA

Apply **Skidmore, Owings & Merrill (SOM)**'s integrated design methodology—rooted in Fazlur R. Khan's *"Premium for Height"* and structural typology hierarchy, William F. Baker's aerodynamic *"Confusing the Wind"* and *Buttressed Core* engineering, and Mark Sarkisian's *"Structure as Architecture"*—across all supertall (>=300 m) projects.

## Dual-Mode Activation Routing

Determine the user's primary intent and load only the targeted references needed:

1. **Mode A — Architectural, Structural & Aerodynamic Design / Critique**
   - **Consult / Concept Design:** Run the **6-Step Integrated Workflow** below, invoke `./scripts/som_prelim_evaluator.py` (passing `--site-constraint` when rail tracks, foundation reuse, coastal typhoon, or hot-arid conditions apply), and consult `./references/01-som-dna-principles.md`, `./references/02-structural-selection-matrix.md`, `./references/03-aerodynamics-and-massing.md`, `./references/04-core-floorplate-vertical.md`, and `./references/05-facade-tectonics-carbon.md`.
   - **Design Critique / Audit:** Score the proposed tower against the 25-point rubric in `./resources/som_design_review_checklist.md` and query real SOM precedents via `./scripts/som_prelim_evaluator.py --lookup <name>` or `--filter` (supports `--archetype A..G`, `--typology-group T1..T9`, `--material`, `--country`, `--status`; avoid loading the full 57-tower JSON/catalog unless needed).
2. **Mode B — Parametric & 3D Geometric Generation (Blender `bpy` / CAD / Grasshopper)**
   - Run `./scripts/som_prelim_evaluator.py --format json` first to obtain concrete numerical bounds (`base_footprint_m`, `top_footprint_m`, `setback_elevations_m`, `recommended_twist_deg`, `structural_bay_grid_m`, `curtain_wall_mullion_pitch_m`, `mech_refuge_floors`, and exact `recommended_bpy_template`).
   - Read `./references/06-parametric-3d-rules.md` for canonical massing archetypes (`A–G`), core drop-off, facade-to-structure grid alignment, and LOD progression.
   - When executing in Blender, load `blender-core` (Blender 5.2+/5.3 Data API & lightweight preview render budget), adapt the matching starter template from `./examples/` (all 7 archetypes `A–G` covered), and run `blender-asset-qa` before completing the model.

---

## The 6-Step SOM Integrated Supertall Design Process

Do not treat architecture, structure, wind engineering, and MEP as sequential handoffs. Execute these six steps iteratively:

### Step 1: Ground Brief, Site & Environmental Constraints
- Establish target architectural height $H$ ($\ge 300\text{ m}$), program mix (office, residential, hotel, mixed-use), wind hazard (`low` / `moderate` / `high` / `typhoon`), and seismic zone (`low` / `moderate` / `high`).
- Check subterranean transit/rail corridors or brownfield foundations early: if perimeter column landings are blocked (e.g., *One Manhattan West*, *175 Park Avenue*, *35 Hudson Yards*, *Taipei Twin Towers*), design load-funneling transfer trusses, buttress walls, or V-lattice piers at the base as architectural centerpieces.
- Check foundation reuse opportunities (e.g., *8 Shenton Way*) to cut embodied carbon.

### Step 2: Size Program Plates, Core & Vertical Transportation
- Calibrate typical floor-to-floor heights by program (details in `./references/04-core-floorplate-vertical.md`):
  - **Office:** $4.1\text{–}4.5\text{ m}$ (clear ceiling $\ge 2.85\text{–}3.0\text{ m}$)
  - **Hotel:** $3.5\text{–}3.9\text{ m}$
  - **Residential:** $3.2\text{–}3.5\text{ m}$
  - **Mechanical / Outrigger / Sky Lobby:** $6.0\text{–}9.0\text{ m}$ (double-height) at intervals of ~20–25 floors.
- Maintain target **net-to-gross efficiency** of $68\text{–}75\%$ (world supertall mean $\approx 68.5\%$; core-to-floor ratio $19\text{–}25\%$).
- Keep **lease span** (core face to perimeter glazing) within $10.0\text{–}14.5\text{ m}$ for office (daylight + structural economy) and $8.5\text{–}11.5\text{ m}$ for residential/hotel.
- Size vertical transit using SOM empirical scaling ($N=27$ valid CTBUH towers): median **5.38 elevators per 10 floors** (office-heavy ~6–9/10F; residential ~2.0–4.5/10F), median **4,696 m² GFA per elevator**, and top speeds of **8–10 m/s**, deploying sky lobbies above ~350–400 m.

### Step 3: Co-Select Structural Typology & Slenderness Ratio
Run `./scripts/som_prelim_evaluator.py` and select the primary lateral-force-resisting system from the decision tree below (full quantitative matrix in `./references/02-structural-selection-matrix.md`):

```text
What is the target height H and slenderness H/B_min?
├── H >= 600 m (Megatall) or H/B > 10.5 with multi-wing/residential program
│     └── Buttressed Core (Y/tri-wing RC core + wing shear walls + outriggers + steel spire) [e.g., Burj Khalifa]
├── H = 400–600 m:
│     ├── Mixed-use / Hotel over Office with gradual taper
│     │     └── Composite Core + Sloping CFT/Composite Megacolumns + Outrigger/Belt Trusses [e.g., Tianjin CTF, Jin Mao]
│     ├── High-slenderness (H/B >= 9.0) pure concrete residential/hotel
│     │     └── High-Strength RC Core + Concrete Outrigger/Belt Walls [e.g., Trump Chicago, LCT Sharp]
│     ├── High seismic + large office column-free spans
│     │     └── Hybrid RC Core + Perimeter Steel Moment Frame [e.g., One WTC]
│     └── Mega-plate modular commercial / stepped office
│           └── Bundled Steel Framed Tube [e.g., Willis Tower] or Tri-Volume Bundled Megaframe [e.g., Suzhou CSC]
└── H = 300–399 m:
      ├── Need zero obstructive discrete outrigger floors + slenderness 8.5–10
      │     └── SOM Ladder-Core (8 megacolumns + floor-by-floor composite coupling beams) [e.g., Shum Yip Upperhills T1]
      ├── Iconic structural expression / high seismic / low steel tonnage
      │     └── Braced Tube / Variable-Angle Exoskeleton Diagrid + Ductile Steel Links [e.g., 875 N Michigan, CITIC T1]
      ├── Subterranean rail avoidance at base
      │     └── Core-Funneling / V-Lattice / Perimeter Buttress Walls [e.g., One Manhattan West, 175 Park Ave]
      └── Standard 300–380 m mixed/office
            └── Composite RC Core + Perimeter Frame (with Outriggers if H/B > 7.5)
```

### Step 4: Shape Aerodynamics Before Adding Mass ("Confusing the Wind")
Follow SOM's strict **3-tier dynamic response hierarchy** (details in `./references/03-aerodynamics-and-massing.md`):
1. **Tier 1 — Aerodynamic Form Shaping (First & Highest Leverage):** Disrupt coherent Karman vortex shedding by varying cross-section along height. Choose from SOM's proven repertoire:
   - *Stepped Setbacks* (vertical intervals breaking vortex correlation: *Burj Khalifa*, *Willis*, *Jin Mao*, *Trump Chicago*)
   - *Continuous Taper + Softened Corners* (chamfered 45° corners or large-radius fillets: *One WTC*, *Tianjin CTF*, *Tianjin WFC*)
   - *Helical Twist or Planar Rotation* (1.2°/floor twist in *Cayan Tower*; 45° square-to-diamond morph in *Nanchang Greenland*)
   - *Wind-Relief Portals / Porous Crowns* (elliptical turbine portals in *Pearl River Tower*; open crown in *Lucheng Square* & *Tianjin CTF*; split core in *Hanoi Finance Tower*)
   - *Asymmetric Solar-Wind Carving* (*Al Hamra Tower* rotating south cutout)
2. **Tier 2 — Structural Stiffness Distribution:** Target service drift $\le H/400\text{–}H/500$ and 10-year peak acceleration $\le 15\text{–}25\text{ milli-g}$ ($\le 15\text{ milli-g}$ residential, $\le 20\text{–}25\text{ milli-g}$ office).
3. **Tier 3 — Supplemental Damping (Last Resort):** Only deploy Tuned Mass/Sloshing Dampers (*Taipei Twin Towers* TSD) or ductile/friction fuses (*CITIC Financial Center*, *Guangdong Business Center* EBF) after Tier 1 & 2 are exhausted.

### Step 5: Articulate Tectonic Facade & Minimize Embodied Carbon
- Enforce **structural honesty**: align curtain wall module pitch ($1.5\text{ m}$ metric / $1.524\text{ m}$ [5 ft] imperial) as an exact integer divisor of the structural bay grid ($4.57\text{ m}$, $7.62\text{ m}$, $9.0\text{ m}$, or $9.14\text{ m}$).
- Express mechanical/outrigger floors honestly as recessed louvred bands, porous wind portals, or structural belt zones rather than faking office glazing.
- Tune envelope to climate: solid stone/opaque shield or deep metal shading fins on high-solar elevations (*Al Hamra*, *Lucheng Square*, *Pearl River Tower*); low-iron unitized IGUs with full floor-to-floor glass where blast/glare permits (*One WTC*).
- Cut upfront embodied carbon primarily by **reducing structural tonnage through aerodynamic form + structural topology** (e.g., *Burj Khalifa* -30% wind load; *875 N Michigan* 29.7 psf steel), specifying slag/fly-ash high-strength concrete, and reusing existing foundations where viable.

### Step 6: Verify Quantitatively & Run Critique Checklist
- Execute `./scripts/som_prelim_evaluator.py` with the proposed parameters and verify slenderness, floor count, core ratio, lease span, and structural/aerodynamic pairing against the closest real SOM precedents in `./resources/som_supertalls_dataset.csv`.
- Audit every design or 3D model against `./resources/som_design_review_checklist.md`.

---

## SOM Design Anti-Patterns (Never Generate These)

- **Prismatic Extruded Box > 350 m:** Sharp 90° corners with constant width from base to roof invite severe cross-wind vortex resonance and massive structural steel/concrete penalties.
- **Cosmetic "Applied" Diagrids or Outriggers:** Never place decorative diagonal cladding that does not carry real axial load, or hide structural grids behind arbitrary curtain wall mullions.
- **Disproportionate Podium Disconnection:** Never plop a glass shaft onto an unrelated blank-wall podium; continue primary tower columns/megastructure cleanly to ground (or visibly resolve transfers via Vierendeel/V-lattice/lamella).
- **Column-Cluttered Office Lease Spans:** Avoid closely spaced interior columns inside the office lease zone; resolve lateral loads at the core + perimeter so the lease depth stays open.
- **Adding Dampers Before Shaping Mass:** Never reach for a massive TMD as a band-aid for a poorly shaped tower profile.

---

## Reference & Tooling Index

| File | Purpose | When to Read |
|---|---|---|
| [01-som-dna-principles.md](./references/01-som-dna-principles.md) | 10 invariant SOM principles & Khan–Baker–Sarkisian lineage | Always on first design task |
| [02-structural-selection-matrix.md](./references/02-structural-selection-matrix.md) | Quantitative structural typology decision tables & thresholds | Step 3 structural selection |
| [03-aerodynamics-and-massing.md](./references/03-aerodynamics-and-massing.md) | Wind-tunnel shaping rules & geometric tactics | Step 4 massing & wind optimization |
| [04-core-floorplate-vertical.md](./references/04-core-floorplate-vertical.md) | Core ratios, lease spans, floor heights, elevators, MEP bands | Step 2 spatial & vertical sizing |
| [05-facade-tectonics-carbon.md](./references/05-facade-tectonics-carbon.md) | Curtain wall modules, solar shading, crown & embodied carbon | Step 5 facade & sustainability |
| [06-parametric-3d-rules.md](./references/06-parametric-3d-rules.md) | Mathematical profiles & Blender/CAD procedural geometry rules | Mode B 3D generation |
| [07-building-catalog-57.md](./references/07-building-catalog-57.md) | Technical monographs (17 Canon) + sheets for all 57 towers | Precedent lookup & benchmarking |
| [08-bibliography-provenance.md](./references/08-bibliography-provenance.md) | Verified CTBUH, OpenAlex PDFs, Wikipedia & SOM references | Citations & source verification |
| [som_design_review_checklist.md](./resources/som_design_review_checklist.md) | 25-point SOM design & 3D quality audit rubric | Step 6 design critique |
| [som_supertalls_dataset.csv](./resources/som_supertalls_dataset.csv) | Clean 57-row empirical dataset of SOM >=300 m towers | Programmatic lookup |
| [som_supertalls_dataset.json](./resources/som_supertalls_dataset.json) | Full 8-axis structured JSON dataset of all 57 towers | Detailed precedent queries |
| [som_prelim_evaluator.py](./scripts/som_prelim_evaluator.py) | CLI sizing, typology, 3D bounds, `--lookup` & `--filter` (`A–G`, `T1–T9`) | Every new brief, precedent query, or 3D prompt |
| [bpy_archetype_a_buttressed_core.py](./examples/bpy_archetype_a_buttressed_core.py) | Blender 5.x Mode B template — Archetype A (Tri-Wing Buttressed Core) | Mode B 3D generation (Megatall / Y-Plan) |
| [bpy_archetype_b_bundled_tube.py](./examples/bpy_archetype_b_bundled_tube.py) | Blender 5.x Mode B template — Archetype B (3x3 Asymmetric Bundled Tube) | Mode B 3D generation (Modular Office) |
| [bpy_archetype_c_chamfered_taper.py](./examples/bpy_archetype_c_chamfered_taper.py) | Blender 5.x Mode B template — Archetype C (Chamfered Tapered Composite) | Mode B 3D generation (Chamfered Prism) |
| [bpy_archetype_d_curved_taper.py](./examples/bpy_archetype_d_curved_taper.py) | Blender 5.x Mode B template — Archetype D (Curved Superellipse Taper) | Mode B 3D generation (Undulating Curve) |
| [bpy_archetype_e_braced_exoskeleton.py](./examples/bpy_archetype_e_braced_exoskeleton.py) | Blender 5.x Mode B template — Archetype E (Tapered X-Diagrid Exoskeleton) | Mode B 3D generation (Braced Steel Tube) |
| [bpy_archetype_f_helical_twist.py](./examples/bpy_archetype_f_helical_twist.py) | Blender 5.x Mode B template — Archetype F (Helical Twisting Tower) | Mode B 3D generation (Helical Twist) |
| [bpy_archetype_g_wind_portal.py](./examples/bpy_archetype_g_wind_portal.py) | Blender 5.x Mode B template — Archetype G (Porous Wind-Portal / Split-Core) | Mode B 3D generation (Wind Portals) |
