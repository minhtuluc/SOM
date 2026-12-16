# Parametric & 3D Geometric Rules for SOM Supertall Generation

Use this specification whenever generating 3D geometry in **Blender (`bpy`)**, **Rhino/Grasshopper**, or **CAD**. Always run `../scripts/som_prelim_evaluator.py` first to obtain exact numerical parameters (`H`, `W_base`, `D_base`, `W_top`, `slenderness`, `setbacks`, `bay_m`, `mullion_m`, `mech_floors`) before writing geometry code.

---

## 1. Global Coordinate & Proportions Convention

- **Units & Axes:** 1 Blender/CAD unit = **1.0 meter**, Z-up (`Z = 0` at ground plaza level). Tower center axis at `(X=0, Y=0)`.
- **Vertical Zoning Proportions (as fractions of Architectural Height $H$):**
  - **Podium / Lobby Zone ($Z = 0$ to $H_{\text{podium}}$):** $0.06 H\text{–}0.10 H$ (typically 18–36 m; single-story clear lobby $12\text{–}24\text{ m}$).
  - **Lower Commercial / Office Shaft:** $H_{\text{podium}}$ to $\sim 0.45 H\text{–}0.55 H$ ($h_{\text{f2f}} = 4.2\text{–}4.5\text{ m}$).
  - **Upper Hotel / Residential Shaft:** $\sim 0.50 H$ to $H_{\text{occ}}$ ($h_{\text{f2f}} = 3.3\text{–}3.8\text{ m}$).
  - **Mechanical / Outrigger / Refuge Bands:** Insert 1- to 2-story bands ($h_{\text{band}} = 6.0\text{–}8.5\text{ m}$) every **20–25 floors** (or every **15–20 floors** in seismic/Chinese refuge-code towers). Inset facade glazing on mech bands by **0.4–0.8 m** with horizontal louver fins.
  - **Crown / Parapet / Spire Zone ($H_{\text{occ}}$ to $H$):**
    - *Flat/Porous Crown Towers* (*Tianjin CTF*, *Lucheng Square*): $H_{\text{occ}} \approx 0.88\text{–}0.94 H$; upper 6–12% is a hollow/sloped aerodynamic parapet or open lattice.
    - *Spired Towers* (*Burj Khalifa*, *One WTC*, *Zifeng*): $H_{\text{occ}} \approx 0.70\text{–}0.78 H$; upper 22–30% tapers smoothly into structural steel spire/mast.

---

## 2. Seven Canonical SOM Massing Archetypes (Mathematical Profiles)

Let $u = z / H_{\text{shaft}} \in [0, 1]$ be normalized shaft height, with base half-extents $(a_0, b_0) = (W_{\text{base}}/2, D_{\text{base}}/2)$ and top taper factor $\tau = W_{\text{top}}/W_{\text{base}} \in [0.18, 0.90]$.

### Archetype A — Tri-Wing Stepped Buttressed Core (*Burj Khalifa*)
- **Plan:** Central hexagonal hub (radius $r_0 \approx 0.22 W_{\text{base}}$) + 3 rectangular wings at $\theta_k = 0^\circ, 120^\circ, 240^\circ$, each extending to $R_0 = 0.5 W_{\text{base}}$ with semicircular bullnose tips (wing width $w_{\text{wing}} \approx 0.24 W_{\text{base}}$).
- **Elevation Law:** Discrete **helical setbacks**: step back Wing 1 at $z_1$, Wing 2 at $z_2$, Wing 3 at $z_3$ in repeating 3-floor to 7-floor staggered cycles ($20\text{–}26$ total setbacks), shrinking effective radius $R(u) \approx R_0 (1 - 0.82 u^{0.9})$ until only the hexagonal core + steel spire remain at $u > 0.72$.

### Archetype B — Asymmetric Bundled-Tube Matrix (*Willis Tower*)
- **Plan:** $3 \times 3$ grid of square modules of side $m = W_{\text{base}}/3$ (e.g., $22.9\text{ m}$).
- **Elevation Law:** Piecewise step-down by deleting corner/edge modules at discrete structural tiers:
  - $u \in [0.00, 0.46]$: all 9 modules ($3 \times 3$)
  - $u \in [0.46, 0.61]$: 7 modules (drop 2 opposite corner modules)
  - $u \in [0.61, 0.83]$: 5 modules (cruciform or L-cluster)
  - $u \in [0.83, 1.00]$: 2 adjacent modules (offset twin tower crown)
  - Maintain crisp column line expression every $m/5$ ($4.57\text{ m}$).

### Archetype C — Square-to-Octagon Chamfered Prism (*One WTC* / *Nanjing Jinmao*)
- **Plan:** Square at base $(W_0 \times W_0)$ transitioning linearly by cutting 4 corners at $45^\circ$ with chamfer depth $c(u)$:
  - *One WTC Law:* $c(u)$ grows linearly so at $u=0.5$ the cross-section is a regular octagon; above $u=0.5$, alternating triangular faces invert until $u=1.0$ forms a square rotated **$45^\circ$** with side $W_{\text{top}} \approx 0.71 W_0$.
  - *Standard Chamfered Taper:* Width $W(u) = W_0 [1 - (1 - \tau) u]$ with chamfer width $c(u) \in [0.10 W(u), 0.20 W(u)]$.

### Archetype D — Curved Undulating / Rounded-Corner Taper (*Tianjin CTF* / *Taipei Twin* / *Ningbo Center*)
- **Plan:** Rounded rectangle / superellipse $|x/a(u)|^n + |y/b(u)|^n = 1$ with exponent $n \in [2.0, 4.5]$ (elliptical at $n=2$, soft-corner square at $n=3.5\text{–}4.5$).
- **Elevation Law:** Smooth nonlinear entasis/undulation:
  $$a(u) = a_0 \left[1 - (1 - \tau) u^{1.15} + 0.04 \sin(2\pi u)\right]$$
  Keep corner fillet radius $R_{\text{corner}} \ge 0.12 W(u)$ so edges read smoothly in specular light.

### Archetype E — Linear Tapered Exoskeleton Tube (*875 N Michigan* / *CITIC Financial Center*)
- **Plan:** Rectangular base $(W_0 \times D_0)$ with linear side taper: $W(u) = W_0 (1 - (1-\tau)u)$, $D(u) = D_0 (1 - (1-\tau)u)$ ($\tau \approx 0.60\text{–}0.75$, slope $\approx 5^\circ\text{–}6.5^\circ$).
- **Exoskeleton Rule:** Overlay 4–6 stacked tiers of perimeter X-diagrids (each tier spanning $N_{\text{tier}} = 12\text{–}18$ floors so diagonal brace angle stays near optimal **$63^\circ\text{–}72^\circ$** from horizontal). Intersecting X-nodes MUST fall precisely on floor slab elevations and corner columns.

### Archetype F — Helical Twisting Tower (*Cayan Tower* / *Nanchang Greenland*)
- **Plan:** Identical (or subtly tapered) rounded hexagon/rectangle at every floor $i \in [0, N_f]$.
- **Elevation Law:** Rotate floor slab $i$ around Z-axis by $\theta_i = i \cdot \Delta\theta$, where $\Delta\theta \in [0.7^\circ, 1.3^\circ]$ per floor (total twist $\theta_{\text{total}} = 45^\circ\text{–}90^\circ$). Rotate **perimeter columns and slab edges cleanly** while keeping the central circular/polygonal core untwisted.

### Archetype G — Porous Wind-Portal / Split-Core Tower (*Pearl River* / *Lucheng* / *Hanoi Finance*)
- **Plan & Elevation:** Rectangular/curved-concave prism ($W_0 / D_0 \approx 1.8\text{–}2.4$ oriented broadside to prevailing wind) punched with 1–4 smooth elliptical or rectangular wind-relief portals ($h_{\text{portal}} \approx 8\text{–}12\text{ m}$) at mechanical tiers ($\sim 0.35 H$, $\sim 0.68 H$, or crown $0.90 H$). Bell-mouth entry chamfers ($r \approx 3\text{–}5\text{ m}$) accelerate airflow smoothly into portals.

---

## 3. Procedural Modeling LOD Progression (Blender `bpy` / CAD Best Practices)

When writing Blender `bpy` or parametric scripts, construct the model strictly in 4 clean layers/collections:
1. **`01_Massing_Volumes`:** Outer envelope lofted cleanly from floor-by-floor (or tier-by-tier) profile curves, including podium step-backs, setback terraces, and crown/spire. Verify non-overlapping faces and applied transforms (`scale = 1,1,1`).
2. **`02_Core_And_Slabs`:** Central structural core extruded inside `0.19–0.25` area ratio + horizontal floor plates at exact `floor_to_floor_m` intervals (recessed slightly `0.08–0.15 m` inside the curtain wall line).
3. **`03_Primary_Structure`:** Perimeter megacolumns (`0.8–1.8 m` width at base tapering upward), outrigger/belt trusses inside mech bands, base V-lattice/transfer columns if over transit, or exterior X-diagrid (`0.4–0.9 m` member thickness) snapped strictly to slab intersections.
4. **`04_Facade_Tectonics`:** Unitized curtain wall mullions spaced at exact `mullion_pitch_m` ($1.50\text{ m}$ or $1.524\text{ m}$), projecting vertical fins (`0.15–0.45 m` depth), recessed dark louver bands at mechanical floors, and crown lighting/parapet ribs.

> **Blender Viewport / Render Discipline:** Keep geometry clean (quad-dominant lofted strips along Z, bevel/chamfer modifiers with 2–4 segments on curved corners, instanced floor mullions/fins via `bmesh` or array/collection instances rather than 50,000 separate scene objects).

---

## 4. Core Drop-Off Geometry, Podium Transfers & PBR Material Baseline

- **Core Drop-Off Rule:** Step the structural core's outer width inward by **25–40%** in 2–3 discrete zones immediately above **sky lobbies** (as low/mid-rise elevator banks terminate) so the core never pierces tapered upper floor plates.
- **Podium-to-Tower Transfer Geometry:** Resolve primary perimeter columns and megastructure cleanly down to ground plaza (`Z = 0`) via visible base transfers (sloping corner columns, V-lattice piers, or recessed colonnade). Never leave tower edges floating over a disconnected box podium.
- **Lightweight PBR Material Palette (EEVEE / Preview Cycles):**
  - **Low-Iron Curtain Wall Glass:** Subtle cool blue-grey tint, low roughness (`0.05–0.08`), IOR `1.52`, moderate transmission (`0.45–0.65`) paired with opaque interior slabs/spandrels so glazing reads with real architectural depth.
  - **Anodized Aluminum / Stainless Mullions:** Metallic `0.85–0.92`, roughness `0.25–0.38`.
  - **Recessed MEP Louver Bands:** Dark charcoal (`#1A1E24`), metallic `0.55`, roughness `0.65`, inset `0.40–0.60 m` inside the glazing plane.
  - **Structural Steel / Concrete:** Blackened steel (`#1E2228`, metallic `0.80`, roughness `0.35`) or architectural concrete/limestone (`#C9C4BA`, metallic `0.0`, roughness `0.72`).

---

## 5. Cross-Skill Blender 5.x Execution & QA Protocol

When executing Mode B inside Blender:
1. **Load `blender-core` first:** Follow Blender 5.2+/5.3 Data API rules (`bmesh` + `bpy.data` over `bpy.ops.mesh.*`, locale-safe Principled BSDF lookup via `n.type == "BSDF_PRINCIPLED"`, avoid deprecated `material.use_nodes = True`, respect lightweight preview render settings, and never delete existing user scene data).
2. **Start from tested Mode B templates (100% `A–G` coverage):** Use the `recommended_bpy_template` returned by `../scripts/som_prelim_evaluator.py --format json`:
   - Archetype A: `../examples/bpy_archetype_a_buttressed_core.py` (Tri-Wing Buttressed Core)
   - Archetype B: `../examples/bpy_archetype_b_bundled_tube.py` (3x3 Asymmetric Bundled Tube)
   - Archetype C: `../examples/bpy_archetype_c_chamfered_taper.py` (Chamfered Tapered Composite)
   - Archetype D: `../examples/bpy_archetype_d_curved_taper.py` (Curved Superellipse Taper)
   - Archetype E: `../examples/bpy_archetype_e_braced_exoskeleton.py` (Tapered X-Diagrid Exoskeleton)
   - Archetype F: `../examples/bpy_archetype_f_helical_twist.py` (Helical Twisting Tower)
   - Archetype G: `../examples/bpy_archetype_g_wind_portal.py` (Porous Wind-Portal / Split-Core)
3. **Run `blender-asset-qa` before completion:** Execute `qa_check.py` (and multi-angle viewport/render inspection) to verify applied scale `(1, 1, 1)`, consistent outward normals, zero Z-fighting between slabs/mullions/glazing, and zero floating components.
