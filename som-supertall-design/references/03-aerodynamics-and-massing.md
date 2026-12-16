# SOM Aerodynamics & Massing Playbook ("Confusing the Wind")

At heights $\ge 300\text{ m}$, cross-wind excitation from **Karman vortex shedding**—not along-wind static pressure—normally dictates structural sizing and occupant comfort. SOM's core aerodynamic doctrine, articulated by William F. Baker, is **"Confusing the Wind"**: vary the tower's geometry vertically and soften its cross-sectional corners so vortices cannot shed coherently at a single lock-in frequency.

---

## 1. The Seven Canonical SOM Aerodynamic Tactics

### Tactic 1: Asymmetric Stepped Setbacks (Vortex Coherence Disruption)
- **Mechanism:** Stepping the cross-section inward at non-uniform or harmonic heights forces the shedding frequency $f_s = St \cdot V / D$ to jump across tiers (because characteristic width $D$ changes), preventing resonant build-up over the full height.
- **SOM Benchmarks:**
  - *Burj Khalifa* (828 m): **26 helical setbacks** around a 3-wing Y-plan achieved **~30% reduction in wind forces** compared to an equivalent prismatic tower across 40+ wind tunnel tests.
  - *Willis Tower* (442.1 m): 3x3 bundled tubes drop off asymmetrically at floors **50, 66, 90, and 108** (taper ratio top/base = 0.33).
  - *Trump Chicago* (423.2 m): 3 setbacks at floors **16, 29, and 51** align with neighboring landmarks while eliminating the need for a Tuned Mass Damper despite a 10.2:1 slenderness ratio.
  - *Jin Mao Tower* (420.5 m): **13 harmonic setbacks** following base-8 pagoda proportions.

### Tactic 2: Continuous Tapering + Corner Softening (Chamfers, Fillets, Pleats)
- **Mechanism:** Tapering narrows upper wind-catch area (where wind velocity is highest) and shifts vortex frequency continuously; chamfered or rounded corners prevent sharp flow separation and shrink wake width.
- **SOM Benchmarks:**
  - *Tianjin CTF Finance Centre* (530 m): Developed over **18 wind-tunnel iterations**, combining undulating continuous taper (top/base $\approx 0.45$) with large-radius corner fillets and an open-lattice crown—eliminating an auxiliary TMD.
  - *One World Trade Center* (541.3 m): Square base ($61\times 61\text{ m}$) chamfers via 8 alternating isosceles triangular facets into an octagon at mid-height and rotates **45°** to a smaller square roof (top/base $\approx 0.71$).
  - *Tianjin World Financial Center* (336.9 m): *Entasis* vertical taper combined with origami-pleated curtain wall facets.
  - *875 North Michigan Avenue* (343.7 m): Continuous ~6.1° linear taper (top/base $\approx 0.62$).

### Tactic 3: Helical Twist & Planar Morphing
- **Mechanism:** Rotating the building cross-section continuously along the vertical axis ensures that at any wind azimuth, different floors present different projected widths and aerodynamic attack angles.
- **SOM Benchmarks:**
  - *Cayan Tower* (306.4 m): Identical rounded-hexagonal/rectangular floor plates rotate **1.2° per floor** for a **90° total twist**, disrupting Karman vortices while preserving repetitive slab formwork.
  - *Jiangxi Nanchang Greenland Central Plaza* (303.0 m twins): Square base rotates **45°** to a diamond crown via cold-bent warped glass.

### Tactic 4: Wind-Relief Portals & Porous Crowns
- **Mechanism:** Opening aerodynamic voids through the upper shaft or crown bleeds high-pressure windward stagnation into the low-pressure leeward wake, collapsing cross-wind suction differentials.
- **SOM Benchmarks:**
  - *Pearl River Tower* (309.6 m): Concave south wall funnels prevailing wind through **4 elliptical portals** at mechanical floors 24 and 48, simultaneously cutting perpendicular wind loads and driving vertical-axis wind turbines.
  - *Lucheng Square* (388.8 m): Features the sloped, porous **"Eye of Ou River"** crown portal to bleed vortex forces at the roof.
  - *Hanoi Finance Tower* (555 m) & *Burj Jumeira* (550 m): Split-core / bifurcated central voids allow wind passage through the tower's spine.

### Tactic 5: Elliptical & Curved-Triangle Footprints
- **Mechanism:** Streamlined convex curves encourage smooth boundary-layer attachment and delay flow separation.
- **SOM Benchmarks:** *Taipei Twin Towers D1* (360 m, elliptical tapered typhoon profile), *Sinar Mas Center 1* (320 m, curved lotus-petal triangle), *LCT The Sharp* (411.6 m, soft curved tri-wing).

### Tactic 6: Asymmetric Solar-Aerodynamic Carving
- **Mechanism:** Carving out a major continuous void breaks geometric symmetry both aerodynamically and thermally.
- **SOM Benchmark:** *Al Hamra Tower* (412.6 m) carves a quarter-circle out of its south floor plate rotating **130°** over height, breaking wind vortices while shielding the building from desert sun.

### Tactic 7: Multi-Tower Coupled Aerodynamics
- **Mechanism:** Linking twin or triple slender shafts with mid-height skybridges modifies modal frequencies and shares lateral stiffness, while staggered tower heights break wake synchronization.
- **SOM Benchmarks:** *Greenland Hangzhou Century Center* (303.7 m & 303.3 m twin towers linked by mid-level skybridge arch), *Suzhou CSC Fortune Center* (460 m triple bundled shafts linked by skybridges).

---

## 2. Quantitative Massing Guidelines for Designers & 3D Agents

| Height Band | Target Slenderness ($H/B_{\min}$) | Recommended Taper Ratio ($B_{\text{top}}/B_{\text{base}}$) | Minimum Aerodynamic Intervention |
|---|---|---|---|
| **300–349 m** | $6.4\text{–}8.0$ | $0.65\text{–}0.90$ | Chamfered/filleted corners ($\ge 10\%$ of width) OR 1–2 setbacks OR helical twist ($\ge 45^\circ$–$90^\circ$) |
| **350–449 m** | $7.0\text{–}10.2$ | $0.45\text{–}0.78$ | Multi-tier setbacks (3+ tiers) OR continuous taper + rounded corners OR porous crown + chamfer |
| **450–599 m** | $7.6\text{–}9.0$ | $0.45\text{–}0.71$ | Continuous 3D tapering + corner chamfers/fillets + porous crown or split-core portal |
| **>= 600 m** | $8.5\text{–}11.0$ | $0.18\text{–}0.40$ | Multi-wing plan (e.g., Y-shape) + 15–26 helical/staggered setbacks + spire transition |

### Pedestrian-Level Wind & Podium Rules
- High-velocity downdrafts off sheer vertical walls create dangerous plaza winds. SOM mitigates downdrafts via **stepped podium terraces**, **sculpted canopies**, **inward-sloping or splayed bases** (*175 Park Ave* inverted taper; *One Manhattan West* sloped lobby), and **rounded lower shoulders**.

---

## 3. Preliminary Wind Dynamics & Vortex Lock-In Screening

- **Along-Wind vs. Cross-Wind Dominance:** Along-wind buffeting drag scales roughly with $V^2$ and projected width $D$, whereas cross-wind **Karman vortex shedding** scales steeply (~$V^3$ in resonant bands) and governs peak occupant acceleration and base overturning moments on slender towers ($H \ge 300\text{ m}$ or $H/B > 6.5$).
- **Preliminary Screening Equations:**
  - **Fundamental Period ($T_1$) & Frequency ($f_1$):** Estimate $T_1 \approx 0.08\text{–}0.11 \times N_{\text{floors}}$ (or $H / 46\text{ to }H/55$ in seconds for stiff concrete/composite supertalls), giving fundamental frequency $f_1 = 1 / T_1$ (Hz).
  - **Strouhal Shedding Frequency ($f_s$):** $f_s = St \cdot V / D$, where Strouhal number $St \approx 0.10\text{–}0.14$ for square/chamfered sections and $0.18\text{–}0.22$ for rounded or elliptical sections.
  - **Critical Vortex Lock-In Velocity:**
    $$V_{\text{cr}} = \frac{f_1 \cdot D}{St}$$
- **Screening Rule:** Keep $V_{\text{cr}}$ safely above the 10-year service wind speed at upper occupied tiers—or vary characteristic width $D(z)$ continuously along height via setbacks, taper, twist, or porous portals so lock-in ($f_s \approx f_1$) can never organize coherently across the upper third of the tower.
