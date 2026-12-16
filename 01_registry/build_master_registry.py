import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH_VERIFIED = os.path.join(BASE_DIR, "01_registry", "som_300m_verified.json")

DIRS = [
    "01_registry",
    "02_raw_sources/ctbuh_specs",
    "02_raw_sources/papers_pdf/extracted_text",
    "02_raw_sources/som_monographs",
    "02_raw_sources/editorial_tech",
    "03_extracted",
    "04_synthesis",
    "som-supertall-design/references",
    "som-supertall-design/resources",
    "som-supertall-design/scripts",
]

for d in DIRS:
    os.makedirs(os.path.join(BASE_DIR, d), exist_ok=True)

STATUS_MAP = {
    "COM": "Completed",
    "UCT": "Architecturally Topped Out",
    "STO": "Structurally Topped Out",
    "UC": "Under Construction",
    "OH": "On Hold",
    "PRO": "Proposed",
}

CANON_SLUGS_MATCH = {
    "burj-khalifa",
    "one-world-trade-center",
    "tianjin-ctf-finance-centre",
    "zifeng-tower",
    "willis-tower",
    "trump-international-hotel-tower",
    "jin-mao-tower",
    "al-hamra-tower",
    "ningbo-center-tower-1",
    "shum-yip-upperhills-tower-1",
    "875-north-michigan-avenue",
    "pearl-river-tower",
    "cayan-tower",
    "the-franklin-north-tower",
    "1000-louisiana",
    "175-park-avenue",
    "hanoi-finance-tower",
}


def make_slug(idx: int, name: str) -> str:
    clean = name.lower()
    clean = clean.replace("&", "and")
    clean = re.sub(r"[^a-z0-9]+", "-", clean).strip("-")
    # Keep slug concise
    parts = clean.split("-")
    short = "-".join(parts[:6])
    return f"{idx:02d}-{short}"


def main():
    with open(SCRATCH_VERIFIED, "r", encoding="utf-8") as f:
        raw = json.load(f)

    records = []
    for item in raw:
        name = item["name"].replace(" (check)", "").strip()
        if "JPMorganChase Tower" in name:
            continue

        st_code = item["st"]
        country = item.get("country", "").strip()
        if "Taipei Twins" in name and not country:
            country = "Taiwan"

        source_note = ""
        if "Hon Kwok City Center" in name:
            source_note = "Attributed to SOM via Wikipedia/SkyscraperPage; CTBUH listing omits Design Architect"
        elif "8 Shenton Way" in name:
            source_note = "299.7m CTBUH / 305m SOM"

        # Sort key: height desc, name asc
        records.append({
            "name": name,
            "city": item["city"].strip(),
            "country": country,
            "height_architectural_m": float(item["h"]),
            "floors_above": None if item["fl"] in ("N/A", "", "-") else int(re.sub(r"[^0-9]", "", item["fl"])),
            "status_code": st_code,
            "status": STATUS_MAP.get(st_code, st_code),
            "completion_year": None if item["yr"] in ("-", "") else int(item["yr"]),
            "functions": "" if item["fn"] in ("N/A", "") else item["fn"].strip(),
            "ctbuh_url": "https://www.skyscrapercenter.com" + item["url"],
            "ctbuh_path": item["url"],
            "source_note": source_note,
        })

    records.sort(key=lambda x: (-x["height_architectural_m"], x["name"]))
    assert len(records) == 57, f"Expected 57 records, got {len(records)}"

    for idx, rec in enumerate(records, 1):
        rec["id"] = idx
        rec["slug"] = make_slug(idx, rec["name"])
        path_slug = rec["ctbuh_path"].split("/")[2] if len(rec["ctbuh_path"].split("/")) > 2 else ""
        rec["tier"] = "canon" if path_slug in CANON_SLUGS_MATCH else "full"

    canon_count = sum(1 for r in records if r["tier"] == "canon")
    assert canon_count == 17, f"Expected 17 canon buildings, got {canon_count}"

    json_path = os.path.join(BASE_DIR, "01_registry", "som_supertalls_master.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join(BASE_DIR, "01_registry", "som_supertalls_master.csv")
    fieldnames = [
        "id", "slug", "tier", "name", "city", "country",
        "height_architectural_m", "floors_above", "status_code", "status",
        "completion_year", "functions", "ctbuh_url", "source_note",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            w.writerow({k: r[k] for k in fieldnames})

    print(f"Created master registry: {len(records)} buildings ({canon_count} canon, {len(records)-canon_count} full)")
    for r in records:
        if r["tier"] == "canon" or r["source_note"]:
            print(f"  [{r['tier']:5s}] {r['slug']:42s} | {r['height_architectural_m']:6.1f}m | {r['country']} | {r['source_note']}")


if __name__ == "__main__":
    main()
