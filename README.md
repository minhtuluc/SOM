# SOM Supertall Design Skill & 57-Tower Engineering Pipeline

Architectural, structural, aerodynamic, and procedural 3D design DNA grounded in **Skidmore, Owings & Merrill (SOM)**'s 57-tower supertall (`>= 300 m`) portfolio (Fazlur R. Khan, William F. Baker, and Mark Sarkisian lineage).

## Repository Layout

- `som-supertall-design/` — Self-contained agent skill (`SKILL.md`, `references/01..08`, `resources/` 57-tower CSV/JSON with parallel canonical taxonomy `A–G` & `T1–T9` + 25-point rubric, `scripts/som_prelim_evaluator.py`, and all 7 `examples/bpy_archetype_*.py` Blender 5.x Mode B templates).
- `01_registry/` — Master & CTBUH-enriched 57-tower registry scripts and source lists.
- `02_raw_sources/` — CTBUH specs, SOM monographs, Wikipedia dossiers, and paper metadata/text extracts (`papers_pdf/*.pdf` excluded from Git via `.gitignore`).
- `03_extracted/` — Structured 8-axis JSON profiles (`all_57_profiles.json` and per-tower files) built by `build_57_profiles.py`.
- `04_synthesis/` — Quantitative portfolio analysis (`analyze_dataset.py`), catalog/bibliography generator (`generate_catalog_and_bib.py`), and automated verification suite (`verify_skill.py`).

## Quick Start

### 1. Run Preliminary Sizing & Precedent Lookup (Stdlib-Only)
```bash
python som-supertall-design/scripts/som_prelim_evaluator.py \
  --height 420 --width 54 --depth 54 --program mixed --wind-zone typhoon --seismic-zone moderate

python som-supertall-design/scripts/som_prelim_evaluator.py --lookup burj
python som-supertall-design/scripts/som_prelim_evaluator.py --filter --material All-Steel
python som-supertall-design/scripts/som_prelim_evaluator.py --filter --archetype E
python som-supertall-design/scripts/som_prelim_evaluator.py --filter --typology-group T5
```

### 2. Generate Mode B Parametric Massing in Blender 5.2+/5.3
```bash
python som-supertall-design/scripts/som_prelim_evaluator.py \
  --height 420 --width 54 --depth 54 --program office --format json > eval.json

blender -b --factory-startup -P som-supertall-design/examples/bpy_archetype_c_chamfered_taper.py -- --params-json eval.json
```

### 3. Run Automated Verification Suite
```bash
python 04_synthesis/verify_skill.py
```

## Installing the Skill

Copy `som-supertall-design/` into your agent's global skills directory (for example `~/.gemini/config/skills/som-supertall-design/`).
