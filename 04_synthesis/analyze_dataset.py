import json
import os
import statistics
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENRICHED_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_enriched.json")
PROFILES_JSON = os.path.join(BASE_DIR, "03_extracted", "all_57_profiles.json")
OUT_MD = os.path.join(BASE_DIR, "04_synthesis", "quantitative_analysis.md")


def bucket_height(h):
    if h >= 600:
        return "Megatall (>=600m)"
    if h >= 500:
        return "500-599m"
    if h >= 400:
        return "400-499m"
    if h >= 350:
        return "350-399m"
    return "300-349m (incl. 299.7m)"


def bucket_decade(yr):
    if not yr:
        return "TBD / Proposed"
    if yr >= 2025:
        return "2025-2035"
    if yr >= 2020:
        return "2020-2024"
    if yr >= 2010:
        return "2010-2019"
    if yr >= 2000:
        return "2000-2009"
    if yr >= 1990:
        return "1990-1999"
    return "1969-1989"


def main():
    with open(ENRICHED_JSON, encoding="utf-8") as f:
        data = json.load(f)

    profiles = []
    if os.path.exists(PROFILES_JSON):
        with open(PROFILES_JSON, encoding="utf-8") as f:
            profiles = json.load(f)

    n = len(data)
    statuses = Counter(r["status"] for r in data)
    countries = Counter(r["country"] for r in data)
    cities = Counter(r["city"] for r in data)
    heights_b = Counter(bucket_height(r["height_architectural_m"]) for r in data)
    materials = Counter((r.get("structural_material") or "Unspecified (Proposed/UC/On Hold)") for r in data)
    decades = Counter(bucket_decade(r.get("completion_year")) for r in data)

    # Quantitative ratios where measured (filtering extreme CTBUH reporting anomalies)
    floor_to_floors = []
    gfa_per_floor = []
    elev_per_10_floors = []
    gfa_per_elev = []
    excluded_gfa_outliers = []
    excluded_elev_outliers = []

    for r in data:
        h = r["height_architectural_m"]
        fl = r.get("floors_above")
        gfa = r.get("tower_gfa_m2")
        el = r.get("num_elevators")
        gfa_ok = True
        elev_ok = True
        if fl and fl > 0:
            # Estimate effective avg floor-to-floor using occupied height when available
            eff_h = r.get("height_occupied_m") or (h * 0.88 if h > 400 else h * 0.93)
            floor_to_floors.append((r["name"], round(eff_h / fl, 2), r.get("functions") or ""))
        if gfa and fl and fl > 0:
            fp = gfa / fl
            if fp < 700:
                gfa_ok = False
                excluded_gfa_outliers.append(f"{r['name']} ({gfa:,} m2 / {fl}F = {fp:.0f} m2/F)")
            else:
                gfa_per_floor.append((r["name"], round(fp, 0), gfa, fl))
        if el and fl and fl > 0:
            e10 = el / (fl / 10.0)
            if e10 < 1.5:
                elev_ok = False
                excluded_elev_outliers.append(f"{r['name']} ({el} lifts / {fl}F = {e10:.2f}/10F)")
            else:
                elev_per_10_floors.append((r["name"], round(e10, 2), el, fl))
        if el and gfa and gfa_ok and elev_ok:
            gfa_per_elev.append((r["name"], round(gfa / el, 0)))

    typ_counts = Counter(p["structural_system"]["typology_family"] for p in profiles) if profiles else Counter()
    aero_counts = Counter(p["massing_aerodynamics"]["primary_aero_tactic"] for p in profiles) if profiles else Counter()
    plan_counts = Counter(p["massing_aerodynamics"]["plan_archetype"] for p in profiles) if profiles else Counter()
    canon_typ_counts = Counter(p["structural_system"]["canonical_typology_label"] for p in profiles) if profiles else Counter()
    canon_arch_counts = Counter(p["massing_aerodynamics"]["canonical_archetype_label"] for p in profiles) if profiles else Counter()
    canon_mat_counts = Counter(p.get("canonical_material", "Unspecified") for p in profiles) if profiles else Counter()

    lines = [
        "# Quantitative Synthesis: SOM 300m+ Supertall Portfolio (N = 57)",
        "",
        "## 1. Portfolio Composition",
        f"- **Total Design-Architect Supertalls (>=300m / borderline 299.7m):** {n}",
        f"- **Core Canon Towers:** {sum(1 for r in data if r['tier']=='canon')}",
        f"- **Median Architectural Height:** {statistics.median(r['height_architectural_m'] for r in data):.1f} m",
        f"- **Mean Architectural Height:** {statistics.mean(r['height_architectural_m'] for r in data):.1f} m",
        f"- **Height Range:** {min(r['height_architectural_m'] for r in data):.1f} m to {max(r['height_architectural_m'] for r in data):.1f} m",
        "",
        "### Status Distribution",
    ]
    for k, v in statuses.most_common():
        lines.append(f"- **{k}:** {v} ({v*100/n:.1f}%)")

    lines += ["", "### Height Band Distribution"]
    for k in ["Megatall (>=600m)", "500-599m", "400-499m", "350-399m", "300-349m (incl. 299.7m)"]:
        v = heights_b.get(k, 0)
        lines.append(f"- **{k}:** {v} ({v*100/n:.1f}%)")

    lines += ["", "### Geographic Distribution (Top Countries & Cities)"]
    for k, v in countries.most_common():
        lines.append(f"- **{k}:** {v} ({v*100/n:.1f}%)")
    lines.append("")
    lines.append("Top Cities: " + ", ".join(f"{c} ({cnt})" for c, cnt in cities.most_common(12)))

    lines += ["", "## 2. Structural Material & Era Evolution"]
    for k, v in materials.most_common():
        lines.append(f"- **{k}:** {v}")
    lines += ["", "### Completion Decade"]
    for k in ["1969-1989", "1990-1999", "2000-2009", "2010-2019", "2020-2024", "2025-2035", "TBD / Proposed"]:
        lines.append(f"- **{k}:** {decades.get(k, 0)}")

    if profiles:
        lines += ["", "## 3. SOM Canonical & Detailed Structural / Massing Distribution"]
        lines.append("### Canonical Material Families (Normalized)")
        for k, v in canon_mat_counts.most_common():
            lines.append(f"- **{k}:** {v} ({v*100/len(profiles):.1f}%)")
        lines.append("")
        lines.append("### Canonical Structural Typology Groups (T1–T9)")
        for k, v in sorted(canon_typ_counts.items()):
            lines.append(f"- **{k}:** {v} ({v*100/len(profiles):.1f}%)")
        lines.append("")
        lines.append("### Canonical 3D Massing Archetypes (A–G)")
        for k, v in sorted(canon_arch_counts.items()):
            lines.append(f"- **{k}:** {v} ({v*100/len(profiles):.1f}%)")
        lines.append("")
        lines.append("### Detailed Structural Typology Descriptions (Per-Tower)")
        for k, v in typ_counts.most_common():
            lines.append(f"- **{k}:** {v} ({v*100/len(profiles):.1f}%)")
        lines.append("")
        lines.append("### Primary Plan Archetypes")
        for k, v in plan_counts.most_common():
            lines.append(f"- **{k}:** {v}")
        lines.append("")
        lines.append("### Primary Aerodynamic Tactics")
        for k, v in aero_counts.most_common():
            lines.append(f"- **{k}:** {v}")

    lines += ["", "## 4. Empirical Floor-Plate & Vertical Transportation Benchmarks (CTBUH Measured Subset)"]
    if gfa_per_floor:
        vals = [x[1] for x in gfa_per_floor]
        lines.append(f"- **Average Gross Floor Plate (Tower GFA / Floors Above, n={len(vals)}):** median {statistics.median(vals):.0f} m2, range {min(vals):.0f}-{max(vals):.0f} m2")
    if elev_per_10_floors:
        vals = [x[1] for x in elev_per_10_floors]
        lines.append(f"- **Elevators per 10 Floors (n={len(vals)}):** median {statistics.median(vals):.2f}, range {min(vals):.2f}-{max(vals):.2f}")
    if gfa_per_elev:
        vals = [x[1] for x in gfa_per_elev]
        lines.append(f"- **Tower GFA per Elevator (n={len(vals)}):** median {statistics.median(vals):.0f} m2/elevator, range {min(vals):.0f}-{max(vals):.0f} m2/elevator")
    speeds = [r["top_elevator_speed_ms"] for r in data if r.get("top_elevator_speed_ms")]
    if speeds:
        lines.append(f"- **Top Elevator Speed (n={len(speeds)}):** median {statistics.median(speeds):.1f} m/s, range {min(speeds):.1f}-{max(speeds):.1f} m/s")
    if floor_to_floors:
        vals = [x[1] for x in floor_to_floors]
        lines.append(f"- **Implied Effective Floor-to-Floor Height (Occupied/Adjusted Height / Floors, n={len(vals)}):** median {statistics.median(vals):.2f} m (office-heavy ~4.2-4.6m; residential/hotel ~3.4-3.9m)")
    if excluded_gfa_outliers or excluded_elev_outliers:
        lines.append("")
        lines.append("### Excluded CTBUH Reporting Outliers")
        if excluded_gfa_outliers:
            lines.append("- **Excluded GFA outliers (<700 m2/floor):** " + "; ".join(excluded_gfa_outliers))
        if excluded_elev_outliers:
            lines.append("- **Excluded Elevator outliers (<1.5 lifts/10F):** " + "; ".join(excluded_elev_outliers))

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {OUT_MD} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
