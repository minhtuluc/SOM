import csv
import glob
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(BASE_DIR, "som-supertall-design")
SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")
CHECKLIST_PATH = os.path.join(SKILL_DIR, "resources", "som_design_review_checklist.md")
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

    # 0. Portability check: zero hardcoded user paths in Python scripts
    hardcoded = []
    for root_dir, dirs, files in os.walk(BASE_DIR):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for fn in files:
            if fn.endswith(".py"):
                fp = os.path.join(root_dir, fn)
                txt = open(fp, encoding="utf-8").read()
                if re.search(r"[cC]:\\Users\\|[cC]:/Users/", txt):
                    hardcoded.append(os.path.relpath(fp, BASE_DIR))
    print(f"[CHECK 0] Hardcoded user paths in .py scripts: {len(hardcoded)}")
    if hardcoded:
        errors.append(f"Hardcoded user paths found in: {hardcoded}")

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
    for tid in (13, 47, 57):
        if not by_id[tid].get("data_quality_flags"):
            errors.append(f"Expected non-empty data_quality_flags on flagged tower #{tid} ({by_id[tid]['name']})")
    if "All-Steel" not in by_id[25]["structural_system"]["typology_family"]:
        errors.append(f"Tower #25 (All-Steel) has mismatched typology: {by_id[25]['structural_system']['typology_family']}")
    bad_sync = []
    for p in ds_json:
        b = p["parametric_3d_geometry"]["structural_bay_grid_m"]
        m = p["parametric_3d_geometry"]["mullion_pitch_m"]
        if abs((b / m) - round(b / m)) > 0.03:
            bad_sync.append((p["id"], p["name"], b, m))
    if bad_sync:
        errors.append(f"Gate #21 bay-to-mullion integer sync failed on dataset profiles: {bad_sync}")

    # 2b. Parallel canonical taxonomy checks (A-G, T1-T9, normalized material)
    valid_arch = set("ABCDEFG")
    valid_typ = {f"T{i}" for i in range(1, 10)}
    valid_mat = {"Composite", "All-Concrete", "All-Steel", "Steel Over Concrete", "Unspecified"}
    csv_by_id = {int(r["id"]): r for r in rows}
    seen_arch = set()
    seen_typ = set()
    for p in ds_json:
        ca = p.get("canonical_archetype")
        ct = p.get("canonical_typology_group")
        cm = p.get("canonical_material")
        if ca not in valid_arch:
            errors.append(f"Invalid canonical_archetype on #{p['id']}: {ca}")
        if ct not in valid_typ:
            errors.append(f"Invalid canonical_typology_group on #{p['id']}: {ct}")
        if cm not in valid_mat:
            errors.append(f"Invalid canonical_material on #{p['id']}: {cm}")
        r = csv_by_id[p["id"]]
        if r.get("canonical_archetype") != ca or r.get("canonical_typology_group") != ct or r.get("canonical_material") != cm:
            errors.append(f"CSV/JSON canonical taxonomy mismatch on #{p['id']}")
        seen_arch.add(ca)
        seen_typ.add(ct)
    if seen_arch != valid_arch or seen_typ != valid_typ:
        errors.append(f"Incomplete canonical taxonomy coverage: arch={sorted(seen_arch)}, typ={sorted(seen_typ)}")
    print(f"[CHECK 2b] Canonical taxonomy 57/57 verified: 7/7 archetypes (A-G), 9/9 typology groups (T1-T9).")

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
    if "None m/s" in cat_txt:
        errors.append("07-building-catalog-57.md contains literal 'None m/s'")

    chk_txt = open(CHECKLIST_PATH, encoding="utf-8").read()
    if "5.38" not in chk_txt or "4,696" not in chk_txt:
        errors.append("som_design_review_checklist.md elevator medians out of sync with quantitative_analysis.md (expected 5.38 & 4,696)")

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
    for bad in ("additive manufacturing", "toponymic", "jakarta", "wood fabrication", "first-year studio", "tom cruise", "hollywood", "simondon"):
        if bad in bib_low:
            errors.append(f"08-bibliography-provenance.md contains excluded noise term: '{bad}'")
    if "tianjin ctf" not in bib_low:
        errors.append("08-bibliography-provenance.md missing Tianjin CTF Finance Centre engineering reference")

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

    # Regression 8.7: coastal-typhoon, existing-foundation & extreme H/B warnings
    p_ct = run_eval(["--height", "300", "--width", "45", "--depth", "45", "--program", "office", "--wind-zone", "moderate", "--site-constraint", "coastal-typhoon", "--format", "json"])
    if p_ct.returncode != 0:
        errors.append(f"coastal-typhoon regression failed: {p_ct.stderr}")
    else:
        d_ct = json.loads(p_ct.stdout)
        if "EBF" not in d_ct["structural_recommendation"]["typology"] and "Exoskeleton" not in d_ct["structural_recommendation"]["typology"]:
            errors.append(f"coastal-typhoon did not trigger typhoon structural routing: {d_ct['structural_recommendation']['typology']}")
    p_ef = run_eval(["--height", "305", "--width", "54", "--depth", "54", "--program", "mixed", "--site-constraint", "existing-foundation", "--format", "json"])
    if p_ef.returncode != 0 or "reused existing substructure" not in json.loads(p_ef.stdout)["structural_recommendation"]["material"].lower():
        errors.append("existing-foundation did not surface substructure reuse in structural_recommendation")
    p_ex = run_eval(["--height", "400", "--width", "25", "--depth", "75", "--program", "office", "--format", "json"])
    if p_ex.returncode != 0 or len(json.loads(p_ex.stdout).get("feasibility_warnings", [])) < 2:
        errors.append("Extreme slenderness / unaligned footprint failed to emit feasibility_warnings")
    print("[CHECK 8.7] Site constraint overlays & feasibility_warnings verified.")

    # Regression 8.8: Canonical taxonomy CLI filters (--archetype, --typology-group) & Mode B template routing
    p_ar = run_eval(["--filter", "--archetype", "E", "--format", "json"])
    p_tg = run_eval(["--filter", "--typology-group", "T5", "--format", "json"])
    if p_ar.returncode != 0 or len(json.loads(p_ar.stdout)) < 4:
        errors.append(f"--filter --archetype E failed: rc={p_ar.returncode}")
    if p_tg.returncode != 0 or len(json.loads(p_tg.stdout)) < 3:
        errors.append(f"--filter --typology-group T5 failed: rc={p_tg.returncode}")
    p_route = run_eval(["--height", "442", "--width", "68", "--depth", "68", "--program", "office", "--wind-zone", "high", "--seismic-zone", "low", "--format", "json"])
    if p_route.returncode != 0:
        errors.append(f"Mode B routing check failed: {p_route.stderr}")
    else:
        p3 = json.loads(p_route.stdout)["parametric_3d_bounds"]
        tpl = p3.get("recommended_bpy_template", "")
        tpl_path = os.path.normpath(os.path.join(SKILL_DIR, tpl))
        if p3.get("recommended_archetype_code") != "B" or not os.path.exists(tpl_path):
            errors.append(f"Expected Archetype B template routing, got code={p3.get('recommended_archetype_code')}, tpl={tpl}")
    print("[CHECK 8.8] Canonical CLI filters (--archetype / --typology-group) & Mode B template routing verified.")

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

    all_examples = (
        "bpy_archetype_a_buttressed_core.py",
        "bpy_archetype_b_bundled_tube.py",
        "bpy_archetype_c_chamfered_taper.py",
        "bpy_archetype_d_curved_taper.py",
        "bpy_archetype_e_braced_exoskeleton.py",
        "bpy_archetype_f_helical_twist.py",
        "bpy_archetype_g_wind_portal.py",
    )
    for ex_name in all_examples:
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
        if "bridge_vertex_rings" not in ex_txt:
            errors.append(f"{ex_name} missing watertight soffit ring bridging ('bridge_vertex_rings')")
        if "utf-8-sig" not in ex_txt:
            errors.append(f"{ex_name} missing BOM-safe 'utf-8-sig' JSON loading")
        if ex_name == "bpy_archetype_f_helical_twist.py" and ("for sx in (-1.0, 1.0):" not in ex_txt or "for sy in (-1.0, 1.0):" not in ex_txt):
            errors.append(f"{ex_name} missing symmetric +/-X and +/-Y facade loops")
    print(f"[CHECK 9.2] All {len(all_examples)}/7 Mode B Blender 5.x templates compiled, manifold-bridged & API-checked.")

    # 9.3 Live headless Blender 5.x bmesh manifold & collection QA (when Blender is installed)
    blender_exe = shutil.which("blender")
    if not blender_exe:
        candidates = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender 5.*\blender.exe"), reverse=True)
        if candidates:
            blender_exe = candidates[0]
    if blender_exe:
        qa_code = (
            "import bmesh, bpy, importlib.util, json, os, sys\n"
            "ex_dir = sys.argv[sys.argv.index('--') + 1]\n"
            "files = sys.argv[sys.argv.index('--') + 2:]\n"
            "report = {}\n"
            "for fn in files:\n"
            "    bpy.ops.wm.read_factory_settings(use_empty=True)\n"
            "    spec = importlib.util.spec_from_file_location('m', os.path.join(ex_dir, fn))\n"
            "    mod = importlib.util.module_from_spec(spec)\n"
            "    spec.loader.exec_module(mod)\n"
            "    stats = mod.build_tower()\n"
            "    cols = [c.name for c in bpy.data.collections]\n"
            "    bad_man = {}\n"
            "    bad_area = {}\n"
            "    for obj in bpy.data.objects:\n"
            "        if obj.type != 'MESH': continue\n"
            "        bm = bmesh.new(); bm.from_mesh(obj.data)\n"
            "        nm = sum(1 for e in bm.edges if not e.is_manifold)\n"
            "        za = sum(1 for f in bm.faces if f.calc_area() < 1e-6)\n"
            "        bm.free()\n"
            "        if nm: bad_man[obj.name] = nm\n"
            "        if za: bad_area[obj.name] = za\n"
            "    report[fn] = {'tris': stats['total_tris'], 'cols': cols, 'bad_man': bad_man, 'bad_area': bad_area}\n"
            "print('@@BLENDER_QA@@' + json.dumps(report))\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write(qa_code)
            qa_path = tf.name
        try:
            proc_b = subprocess.run(
                [blender_exe, "-b", "--factory-startup", "-P", qa_path, "--", os.path.join(SKILL_DIR, "examples")] + list(all_examples),
                capture_output=True, text=True, timeout=120,
            )
            if proc_b.returncode != 0:
                errors.append(f"Live Blender 5.x QA failed (rc={proc_b.returncode}): {proc_b.stderr[-400:]}")
            else:
                qa_line = next((ln for ln in proc_b.stdout.splitlines() if ln.startswith("@@BLENDER_QA@@")), None)
                if not qa_line:
                    errors.append("Live Blender 5.x QA did not emit @@BLENDER_QA@@ summary")
                else:
                    rep = json.loads(qa_line.replace("@@BLENDER_QA@@", ""))
                    req_cols = {"01_Massing_Volumes", "02_Core_And_Slabs", "03_Primary_Structure", "04_Facade_Tectonics"}
                    for fn, info in rep.items():
                        ok_fn = True
                        if info["bad_man"]:
                            errors.append(f"Live Blender QA non-manifold edges in {fn}: {info['bad_man']}")
                            ok_fn = False
                        if info["bad_area"]:
                            errors.append(f"Live Blender QA zero-area faces in {fn}: {info['bad_area']}")
                            ok_fn = False
                        if not req_cols.issubset(set(info["cols"])):
                            errors.append(f"Live Blender QA missing standard collections in {fn}: {info['cols']}")
                            ok_fn = False
                        if ok_fn:
                            print(f"  [BLENDER OK] {fn}: {info['tris']:,} tris, 0 non-manifold, 0 zero-area")
        finally:
            if os.path.exists(qa_path):
                os.remove(qa_path)
    else:
        print("[CHECK 9.3] Blender CLI not found on host; skipped live bmesh QA.")

    if errors:
        print("\nVERIFICATION FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("\nALL VERIFICATION CHECKS PASSED (0 errors).")


if __name__ == "__main__":
    main()
