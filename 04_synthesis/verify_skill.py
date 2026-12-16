import csv
import json
import os
import py_compile
import re
import subprocess
import sys

BASE_DIR = r"c:\Users\tumin\Downloads\SOM"
SKILL_DIR = os.path.join(BASE_DIR, "som-supertall-design")
SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")
CSV_PATH = os.path.join(SKILL_DIR, "resources", "som_supertalls_dataset.csv")
JSON_PATH = os.path.join(SKILL_DIR, "resources", "som_supertalls_dataset.json")
CATALOG_PATH = os.path.join(SKILL_DIR, "references", "07-building-catalog-57.md")
BIB_PATH = os.path.join(SKILL_DIR, "references", "08-bibliography-provenance.md")
CORE_REF_PATH = os.path.join(SKILL_DIR, "references", "04-core-floorplate-vertical.md")
ALL_PROFILES = os.path.join(BASE_DIR, "03_extracted", "all_57_profiles.json")
EVALUATOR = os.path.join(SKILL_DIR, "scripts", "som_prelim_evaluator.py")


def run_eval(args: list) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, EVALUATOR] + args, capture_output=True, text=True)


def main():
    errors = []

    # 1. CSV check + CTBUH material integrity
    with open(CSV_PATH, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"[CHECK 1] CSV rows: {len(rows)}")
    if len(rows) != 57:
        errors.append(f"Expected 57 CSV rows, got {len(rows)}")
    mats = {r.get("structural_material") for r in rows}
    if "All-Steel" not in mats or "All-Concrete" not in mats:
        errors.append(f"Missing All-Steel or All-Concrete in CSV materials: {sorted(mats)}")
    for r in rows:
        for req in ("name", "city", "height_architectural_m", "status"):
            if not r.get(req):
                errors.append(f"Missing {req} in row {r.get('slug')}")
        if "jpmorgan" in r["name"].lower():
            errors.append("JPMorganChase Tower should not be in dataset!")
        if r.get("status") == "Completed" and (not r.get("structural_material") or "Unspecified" in r["structural_material"]):
            errors.append(f"Completed tower missing structural_material: {r['slug']} -> {r.get('structural_material')}")

    # 2. JSON, all_57_profiles, curated twin DNA & outlier flag checks
    profs = json.load(open(ALL_PROFILES, encoding="utf-8"))
    ds_json = json.load(open(JSON_PATH, encoding="utf-8"))
    print(f"[CHECK 2] JSON profiles: all_57={len(profs)}, resource={len(ds_json)}")
    if len(profs) != 57 or len(ds_json) != 57:
        errors.append("JSON profile count != 57")

    by_id = {p["id"]: p for p in ds_json}
    for tid in (49, 51):
        p = by_id[tid]
        if p["data_provenance"]["engineering_dna"] != "Documented (SOM/CTBUH/Literature)" or "Skybridge" not in p["structural_system"]["typology_family"]:
            errors.append(f"Curated twin #{tid} fell back or lost Skybridge typology: {p['data_provenance']} | {p['structural_system']['typology_family']}")
    for tid in (53, 54):
        p = by_id[tid]
        if p["data_provenance"]["engineering_dna"] != "Documented (SOM/CTBUH/Literature)" or p["massing_aerodynamics"]["helical_twist_deg"] != 45.0:
            errors.append(f"Curated twin #{tid} fell back or lost 45-deg twist: {p['data_provenance']} | twist={p['massing_aerodynamics']['helical_twist_deg']}")
    for tid in (13, 47):
        if not by_id[tid].get("data_quality_flags"):
            errors.append(f"Expected non-empty data_quality_flags on outlier tower #{tid} ({by_id[tid]['name']})")

    # 3. SKILL.md YAML frontmatter, line count, and relative links
    skill_txt = open(SKILL_MD, encoding="utf-8").read()
    lines = skill_txt.splitlines()
    print(f"[CHECK 3] SKILL.md lines: {len(lines)}")
    if len(lines) >= 450:
        errors.append(f"SKILL.md too long: {len(lines)} lines (must be < 450)")
    if not (skill_txt.startswith("---\n") and "\nname: som-supertall-design\n" in skill_txt and "\ndescription:" in skill_txt):
        errors.append("Invalid SKILL.md YAML frontmatter")

    links = re.findall(r"\[[^\]]+\]\((\./[^)]+)\)", skill_txt)
    print(f"[CHECK 4] Relative links in SKILL.md: {len(links)}")
    for rel in links:
        target = os.path.normpath(os.path.join(SKILL_DIR, rel))
        if not os.path.exists(target) or os.path.getsize(target) < 100:
            errors.append(f"Broken or empty link in SKILL.md: {rel} -> {target}")
        else:
            print(f"  [OK] {rel} ({os.path.getsize(target)} bytes)")

    # 4. All 57 buildings appear in 07-building-catalog-57.md & clean 04 ref
    cat_txt = open(CATALOG_PATH, encoding="utf-8").read()
    missing_cat = [r["slug"] for r in rows if r["slug"] not in cat_txt]
    print(f"[CHECK 5] Catalog missing slugs: {len(missing_cat)}")
    if missing_cat:
        errors.append(f"Missing slugs in catalog: {missing_cat}")

    core_ref_txt = open(CORE_REF_PATH, encoding="utf-8").read()
    if "481 m²" in core_ref_txt or "481 m2" in core_ref_txt:
        errors.append("04-core-floorplate-vertical.md still cites 481 m2 outlier floor plate")

    # 5. Provenance URLs/DOIs & self-contained bibliography check
    bib_txt = open(BIB_PATH, encoding="utf-8").read()
    url_cnt = len(re.findall(r"https?://", bib_txt))
    print(f"[CHECK 6] Bibliography URLs/DOIs: {url_cnt}")
    if url_cnt < 57:
        errors.append(f"Too few verified URLs in bibliography: {url_cnt}")
    if "02_raw_sources/" in bib_txt:
        errors.append("08-bibliography-provenance.md contains out-of-skill path '02_raw_sources/'")
    bib_low = bib_txt.lower()
    for bad in ("additive manufacturing", "toponymic", "jakarta", "wood fabrication", "first-year studio"):
        if bad in bib_low:
            errors.append(f"08-bibliography-provenance.md contains excluded noise term: '{bad}'")

    # 6. CLI evaluator baseline + regression + edge-case tests
    scenarios = [
        ["--height", "420", "--width", "52", "--depth", "52", "--program", "mixed", "--wind-zone", "typhoon", "--seismic-zone", "moderate"],
        ["--height", "350", "--width", "30", "--depth", "30", "--program", "residential", "--wind-zone", "high", "--seismic-zone", "low"],
        ["--height", "550", "--width", "68", "--depth", "68", "--program", "mixed", "--wind-zone", "high", "--seismic-zone", "high", "--format", "json"],
    ]
    for idx, sc in enumerate(scenarios, 1):
        proc = run_eval(sc)
        print(f"[CHECK 7.{idx}] Evaluator exit={proc.returncode}, stdout_len={len(proc.stdout)}")
        if proc.returncode != 0:
            errors.append(f"Evaluator scenario {idx} failed: {proc.stderr}")
        elif "--format" in sc and "json" in sc:
            parsed = json.loads(proc.stdout)
            if len(parsed.get("closest_som_precedents", [])) < 3:
                errors.append("JSON evaluator returned < 3 precedents")

    # Regression 8.1: Burj-like GFA realism
    p_burj = run_eval(["--height", "828", "--width", "120", "--depth", "120", "--program", "residential", "--wind-zone", "high", "--seismic-zone", "low", "--format", "json"])
    if p_burj.returncode != 0:
        errors.append(f"Burj regression failed: {p_burj.stderr}")
    else:
        gfa = json.loads(p_burj.stdout)["core_and_vertical_transit"]["estimated_tower_gfa_m2"]
        print(f"[CHECK 8.1] Burj-like GFA = {gfa:,} m2")
        if not (200_000 <= gfa <= 650_000):
            errors.append(f"Burj-like GFA out of range [200k, 650k]: {gfa}")

    # Regression 8.2: Slender hotel -> All-Concrete & Gate #21 mullion 1.5m
    p_hot = run_eval(["--height", "400", "--width", "40", "--depth", "40", "--program", "hotel", "--wind-zone", "high", "--seismic-zone", "low", "--format", "json"])
    if p_hot.returncode != 0:
        errors.append(f"Slender hotel regression failed: {p_hot.stderr}")
    else:
        d = json.loads(p_hot.stdout)
        typ = d["structural_recommendation"]["typology"]
        mul = d["parametric_3d_bounds"]["curtain_wall_mullion_pitch_m"]
        print(f"[CHECK 8.2] Slender hotel typ='{typ}', mullion={mul}m")
        if "All-Concrete" not in typ or mul != 1.5:
            errors.append(f"Slender hotel failed All-Concrete or Gate #21 check: typ={typ}, mullion={mul}")

    # Regression 8.3: Ladder-Core -> outrigger_floors == []
    p_lad = run_eval(["--height", "360", "--width", "36", "--depth", "36", "--program", "office", "--wind-zone", "high", "--seismic-zone", "moderate", "--format", "json"])
    if p_lad.returncode != 0:
        errors.append(f"Ladder-Core regression failed: {p_lad.stderr}")
    else:
        d = json.loads(p_lad.stdout)
        typ = d["structural_recommendation"]["typology"]
        out_fl = d["geometry_and_ratios"]["outrigger_floors"]
        print(f"[CHECK 8.3] Ladder-Core typ='{typ}', outrigger_floors={out_fl}")
        if "Ladder-Core" not in typ or out_fl != []:
            errors.append(f"Ladder-Core failed check: typ={typ}, outrigger_floors={out_fl}")

    # Regression 8.4: Rail constraint -> Rail-Spanning
    p_rail = run_eval(["--height", "420", "--width", "55", "--depth", "55", "--program", "office", "--site-constraint", "rail-tracks", "--format", "json"])
    if p_rail.returncode != 0:
        errors.append(f"Rail constraint regression failed: {p_rail.stderr}")
    else:
        typ = json.loads(p_rail.stdout)["structural_recommendation"]["typology"]
        print(f"[CHECK 8.4] Rail constraint typ='{typ}'")
        if "Rail-Spanning" not in typ:
            errors.append(f"Rail constraint did not route to Rail-Spanning: {typ}")

    # Regression 8.5: Invalid inputs exit non-zero cleanly
    for bad_args in (["--height", "200", "--width", "40", "--depth", "40"], ["--height", "350", "--width", "0", "--depth", "30"]):
        p_bad = run_eval(bad_args)
        print(f"[CHECK 8.5] Invalid {bad_args} exit={p_bad.returncode}")
        if p_bad.returncode == 0 or "ZeroDivisionError" in p_bad.stderr:
            errors.append(f"Invalid input handling failed for {bad_args}: rc={p_bad.returncode}, stderr={p_bad.stderr}")

    # Regression 8.6: --lookup and --filter
    p_lk = run_eval(["--lookup", "burj", "--format", "json"])
    p_fl = run_eval(["--filter", "--material", "All-Steel", "--format", "json"])
    if p_lk.returncode != 0 or not any("Burj Khalifa" in x["name"] for x in json.loads(p_lk.stdout)):
        errors.append(f"--lookup burj failed: rc={p_lk.returncode}")
    else:
        print(f"[CHECK 8.6a] --lookup burj matched {len(json.loads(p_lk.stdout))} tower(s)")
    if p_fl.returncode != 0 or len(json.loads(p_fl.stdout)) < 3:
        errors.append(f"--filter All-Steel failed: rc={p_fl.returncode}")
    else:
        print(f"[CHECK 8.6b] --filter All-Steel matched {len(json.loads(p_fl.stdout))} tower(s)")

    # 9. Batch 3 Engineering Depth & Mode B Examples
    ref_checks = [
        ("02-structural-selection-matrix.md", ["Soil–Structure Interaction", "Axial Shortening"]),
        ("03-aerodynamics-and-massing.md", ["Vortex Lock-In", "V_{\\text{cr}}"]),
        ("04-core-floorplate-vertical.md", ["Stack-Effect", "500 m"]),
        ("06-parametric-3d-rules.md", ["Core Drop-Off", "blender-core", "blender-asset-qa"]),
    ]
    for fname, tokens in ref_checks:
        txt = open(os.path.join(SKILL_DIR, "references", fname), encoding="utf-8").read()
        for tok in tokens:
            if tok not in txt:
                errors.append(f"{fname} missing Batch 3 topic '{tok}'")
    print("[CHECK 9.1] Batch 3 reference depth topics verified.")

    for ex_name in ("bpy_archetype_c_chamfered_taper.py", "bpy_archetype_f_helical_twist.py"):
        ex_path = os.path.join(SKILL_DIR, "examples", ex_name)
        if not os.path.exists(ex_path):
            errors.append(f"Missing Mode B example: {ex_path}")
            continue
        try:
            py_compile.compile(ex_path, doraise=True)
        except Exception as e:
            errors.append(f"Syntax error in {ex_name}: {e}")
        ex_txt = open(ex_path, encoding="utf-8").read()
        if "BSDF_PRINCIPLED" not in ex_txt:
            errors.append(f"{ex_name} missing locale-safe 'BSDF_PRINCIPLED' lookup")
        if "material.use_nodes = True" in ex_txt or "bpy.ops.mesh." in ex_txt:
            errors.append(f"{ex_name} uses deprecated 'material.use_nodes = True' or 'bpy.ops.mesh.'")
    print("[CHECK 9.2] Mode B Blender 5.x example templates compiled & API-checked.")

    if errors:
        print("\nVERIFICATION FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("\nALL VERIFICATION CHECKS PASSED (0 errors).")


if __name__ == "__main__":
    main()
