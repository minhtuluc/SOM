import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILES_JSON = os.path.join(BASE_DIR, "03_extracted", "all_57_profiles.json")
MONO_DIR = os.path.join(BASE_DIR, "02_raw_sources", "som_monographs")
PAPERS_JSON = os.path.join(BASE_DIR, "02_raw_sources", "papers_pdf", "papers_index.json")
WIKI_COV = os.path.join(BASE_DIR, "02_raw_sources", "editorial_tech", "wiki_coverage.json")
REFS_DIR = os.path.join(BASE_DIR, "som-supertall-design", "references")
os.makedirs(REFS_DIR, exist_ok=True)


def build_catalog(profiles):
    out_p = os.path.join(REFS_DIR, "07-building-catalog-57.md")
    canon = [p for p in profiles if p["tier"] == "canon"]
    full = [p for p in profiles if p["tier"] != "canon"]

    lines = [
        "# Complete SOM Supertall Catalog (N = 57 Design-Architect Towers >= 300 m)",
        "",
        "Covers all **57** skyscrapers >= 300 m (including borderline 299.7 m *8 Shenton Way*, 305 m per SOM) where **Skidmore, Owings & Merrill (SOM)** serves as **Design Architect** (excluding *JPMorganChase Tower* at 270 Park Ave, designed by Foster + Partners).",
        "",
        "---",
        "",
        f"## Part 1: Core Canon Technical Monographs ({len(canon)} Landmark Towers)",
        "",
    ]

    for p in canon:
        slug = p["slug"]
        gfa_str = f"{p['tower_gfa_m2']:,} m²" if p.get("tower_gfa_m2") else "N/A"
        if p.get("num_elevators") and p.get("top_elevator_speed_ms"):
            el_str = f"{p['num_elevators']} (@ up to {p['top_elevator_speed_ms']} m/s)"
        elif p.get("num_elevators"):
            el_str = f"{p['num_elevators']} (top speed N/A)"
        else:
            el_str = "N/A"
        lines += [
            f"### {p['id']:02d}. {p['name']} (`{slug}` | `{p['canonical_archetype']}` / `{p['canonical_typology_group']}`)",
            f"- **Location & Status:** {p['city']}, {p['country']} | **{p['status']}** ({p.get('completion_year') or 'TBD'})",
            f"- **CTBUH Metrics:** Architectural **{p['height_architectural_m']} m** | Tip: {p.get('height_tip_m') or '—'} m | Occupied: {p.get('height_occupied_m') or '—'} m | Floors: {p.get('floors_above') or '—'} | GFA: {gfa_str} | Elevators: {el_str}",
            f"- **Program & Material:** {p['functions']} | {p['structural_material']}",
            f"- **Structural Typology (`{p['structural_system']['typology_family']}`):** {p['structural_system']['lateral_system']}",
            f"- **Massing & Aerodynamics:** {p['massing_aerodynamics']['plan_archetype']} | Tactic: *{p['massing_aerodynamics']['primary_aero_tactic']}* | Taper: `{p['massing_aerodynamics']['taper_ratio_top_to_base']}` | Setbacks: `{p['massing_aerodynamics']['setback_count']}` | Twist: `{p['massing_aerodynamics']['helical_twist_deg']}°` — {p['massing_aerodynamics']['wind_notes']}",
            f"- **Core, Floor Plate & 3D Params:** Est. Slenderness $H/B \\approx {p['parametric_3d_geometry']['slenderness_hb_est']}$ (`{p['parametric_3d_geometry']['base_width_est_m']} m` base -> `{p['parametric_3d_geometry']['top_width_est_m']} m` top) | Core Ratio `{p['core_floorplate_vertical']['estimated_core_to_floor_ratio']}` | Lease Span `{p['core_floorplate_vertical']['target_lease_span_m']} m` | Bay `{p['parametric_3d_geometry']['structural_bay_grid_m']} m` / Mullion `{p['parametric_3d_geometry']['mullion_pitch_m']} m`",
            f"- **Facade & Damping:** {p['facade_tectonics']['expression']} | Damping: {p['wind_seismic_damping']['damping_strategy']}",
            f"- **Urbanism & Sustainability:** {p['urban_site']['podium_integration']} | {p['sustainability_mep']['highlights']}",
            f"- **CTBUH Reference:** {p['ctbuh_url']}",
            "",
        ]

    lines += [
        "---",
        "",
        f"## Part 2: Complete Remaining Portfolio Sheets ({len(full)} Towers)",
        "",
        "| ID | Slug | Arch/Typ | Building | City, Country | Status | Height (m) | Floors | Structural Material | SOM Typology Family | Plan Archetype & Aero Tactic |",
        "|---:|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for p in full:
        fl = p.get("floors_above") or "—"
        yr = f" ({p['completion_year']})" if p.get("completion_year") else ""
        note = f" *[{p['source_note']}]*" if p.get("source_note") else ""
        lines.append(
            f"| {p['id']:02d} | `{p['slug']}` | `{p['canonical_archetype']}/{p['canonical_typology_group']}` | **{p['name']}**{note} | {p['city']}, {p['country']} | {p['status']}{yr} | {p['height_architectural_m']} | {fl} | {p['structural_material']} | {p['structural_system']['typology_family']} | {p['massing_aerodynamics']['plan_archetype']} — {p['massing_aerodynamics']['primary_aero_tactic']} |"
        )

    lines += ["", "### Detailed Engineering Notes for Full-Coverage Towers", ""]
    for p in full:
        gfa_str = f"{p['tower_gfa_m2']:,} m²" if p.get("tower_gfa_m2") else "N/A"
        lines += [
            f"- **`{p['slug']}` — {p['name']} ({p['city']}, {p['height_architectural_m']} m, {p['status']}):** "
            f"Typology: *{p['structural_system']['typology_family']}* ({p['structural_system']['lateral_system']}). "
            f"Aero: {p['massing_aerodynamics']['wind_notes']}. "
            f"Facade: {p['facade_tectonics']['expression']}. "
            f"GFA: {gfa_str} | Provenance: `{p['data_provenance']['engineering_dna']}` | [CTBUH]({p['ctbuh_url']})"
        ]

    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {out_p} ({len(lines)} lines)")


def build_bibliography(profiles):
    out_p = os.path.join(REFS_DIR, "08-bibliography-provenance.md")
    papers = json.load(open(PAPERS_JSON, encoding="utf-8")) if os.path.exists(PAPERS_JSON) else []
    wiki = json.load(open(WIKI_COV, encoding="utf-8")) if os.path.exists(WIKI_COV) else {}

    # Filter papers to genuinely relevant tall-building / SOM engineering works & deduplicate titles
    bad_terms = [
        "additive manufacturing", "moon", "prayers", "fasting", "urban wind energy",
        "computer vision", "first-year studio", "toponymic commodification",
        "city branding", "wood fabrication", "jakarta", "cultural-theoretical",
        "filament winding", "tom cruise", "hollywood", "film production",
        "simondon", "making of the tallest", "project management", "doğal çevre",
        "catalog of responses to september 11",
    ]
    rel_papers = []
    seen_titles = set()
    for w in papers:
        title = w.get("title") or ""
        low = title.lower()
        if any(bad in low for bad in bad_terms):
            continue
        norm_t = re.sub(r"[^a-z0-9]+", " ", low).strip()
        if norm_t in seen_titles:
            continue
        seen_titles.add(norm_t)
        rel_papers.append(w)
        if len(rel_papers) >= 40:
            break

    lines = [
        "# Bibliography & Data Provenance",
        "",
        "Every metric, structural classification, and precedent in this skill is grounded in retrieved primary databases, peer-reviewed papers, and official SOM/CTBUH documentation.",
        "",
        "## 1. Primary Structural & Tall-Building Databases",
        "- **CTBUH / Council on Vertical Urbanism — The Skyscraper Center:** Firm portfolio profile for Skidmore, Owings & Merrill LLP (`https://www.skyscrapercenter.com/company/354`) plus 57 individual building technical records archived in the skill build pipeline.",
        "- **SOM Official Project & Structural Monographs:** Retrieved via indexed searches across `som.com/projects/` and `som.com` structural engineering features.",
        "- **Wikipedia Engineering & Architectural Articles:** 40 building articles extracted via the official MediaWiki API in the skill build pipeline.",
        "",
        "## 2. Peer-Reviewed & Academic Engineering Papers (Retrieved via OpenAlex)",
        "",
    ]

    for i, w in enumerate(rel_papers, 1):
        auths = ", ".join(w.get("authors", [])[:3]) or "Unknown Author"
        link = w.get("doi") or w.get("oa_url") or w.get("openalex_id")
        local = f" | **Local OA PDF:** `{w['local_pdf']}`" if w.get("local_pdf") else ""
        lines.append(f"{i}. **{w['title']}** ({w.get('year')}) — {auths}. *{w.get('venue') or 'Journal/Conference'}*. Citations: {w.get('cited_by_count', 0)}. Link: {link}{local}")

    lines += [
        "",
        "## 3. Seminal Books & Foundational SOM References",
        "- **Baker, W. F., Korista, D. S., & Novak, L. C.** *Engineering the World's Tallest — Burj Dubai.* CTBUH 8th World Congress / Structural Engineering International.",
        "- **Sarkisian, M.** *Designing Tall Buildings: Structure as Architecture* (Routledge, 2012 / 2nd ed. 2016).",
        "- **Khan, F. R.** *Recent Structural Systems in Steel for High-Rise Buildings* & *100-Story John Hancock Center* (Lehigh University Fazlur R. Khan Archive).",
        "",
        "## 4. Complete CTBUH Building Registry URLs (All 57 Towers)",
        "",
    ]
    for p in profiles:
        note = f" — *{p['source_note']}*" if p.get("source_note") else ""
        lines.append(f"- `{p['id']:02d}` **{p['name']}** ({p['city']}, {p['height_architectural_m']} m, {p['status']}): {p['ctbuh_url']}{note}")

    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {out_p} ({len(lines)} lines)")


def main():
    profiles = json.load(open(PROFILES_JSON, encoding="utf-8"))
    build_catalog(profiles)
    build_bibliography(profiles)


if __name__ == "__main__":
    main()
