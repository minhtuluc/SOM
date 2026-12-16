import csv
import json
import os
import re
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_master.json")
SPECS_DIR = os.path.join(BASE_DIR, "02_raw_sources", "ctbuh_specs")
ENRICHED_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_enriched.json")
ENRICHED_CSV = os.path.join(BASE_DIR, "01_registry", "som_supertalls_enriched.csv")


def fetch_html(url: str, retries: int = 3) -> str:
    last_err = None
    for attempt in range(retries):
        try:
            time.sleep(0.25)
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept-Encoding": "gzip",
                    "Connection": "close",
                },
            )
            with urllib.request.urlopen(req, timeout=25) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = zlib.decompress(raw, 16 + zlib.MAX_WBITS)
                return raw.decode("utf-8", errors="ignore")
        except Exception as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed {url}: {last_err}")


def parse_number(val: str):
    if not val:
        return None
    m = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", val)
    if not m:
        return None
    num_str = m.group(1).replace(",", "")
    return float(num_str) if "." in num_str else int(num_str)


def parse_ctbuh_building(html: str, record: dict) -> dict:
    soup = BeautifulSoup(html, "lxml")
    for t in soup.select(".tooltip, .tooltip-text, .con-tooltip .tooltip"):
        t.decompose()

    ov = soup.select_one("#overview") or soup
    lines = [re.sub(r"\s+", " ", x).strip() for x in ov.get_text("\n").splitlines() if x.strip()]

    # Parse Official Website section onward up to Rankings / Construction Schedule
    spec = {
        "id": record["id"],
        "slug": record["slug"],
        "name": record["name"],
        "ctbuh_url": record["ctbuh_url"],
        "height_architectural_m": record["height_architectural_m"],
        "height_tip_m": None,
        "height_occupied_m": None,
        "height_observatory_m": None,
        "height_roof_m": None,
        "floors_above": record["floors_above"],
        "floors_below": None,
        "tower_gfa_m2": None,
        "development_gfa_m2": None,
        "num_elevators": None,
        "top_elevator_speed_ms": None,
        "num_apartments": None,
        "num_hotel_rooms": None,
        "num_parking_spaces": None,
        "structural_material": None,
        "structural_system": None,
        "facade_material": None,
        "structural_details": {},
        "functions": record["functions"],
        "proposed_year": None,
        "construction_start_year": None,
        "completion_year": record["completion_year"],
        "other_names": None,
        "address": None,
        "companies_involved": {},
        "raw_metrics": {},
    }

    # Find Facts block between "Official Name" and "Rankings" (or "Construction Schedule")
    start_idx = 0
    for i, ln in enumerate(lines):
        if ln == "Official Name":
            start_idx = i
            break

    # Extract basic metadata before Height duplicate section
    i = start_idx
    while i < len(lines):
        ln = lines[i]
        if ln in ("Rankings", "Construction Schedule", "CVU Member Companies Involved", "All Companies Involved"):
            break
        if ln == "Other Names" and i + 1 < len(lines) and lines[i + 1] != "Type":
            spec["other_names"] = lines[i + 1]
        elif ln == "Address" and i + 1 < len(lines) and lines[i + 1] not in ("Function", "Structural Material"):
            spec["address"] = lines[i + 1]
        elif ln == "Function" and i + 1 < len(lines):
            spec["functions"] = lines[i + 1]
        elif ln == "Structural Material" and i + 1 < len(lines):
            nxt = lines[i + 1]
            if nxt not in ("Official Website", "Facts", "Metrics", "Height", "Structural Details:", "Rankings", "Construction Schedule"):
                spec["structural_material"] = nxt
        elif ln == "Structural System" and i + 1 < len(lines):
            spec["structural_system"] = lines[i + 1]
        elif ln in ("Facade Material", "Façade Material") and i + 1 < len(lines):
            spec["facade_material"] = lines[i + 1]
        elif ln == "Architectural" and i + 1 < len(lines) and "m" in lines[i + 1]:
            val = parse_number(lines[i + 1])
            if val:
                spec["height_architectural_m"] = float(val)
        elif ln == "To Tip" and i + 1 < len(lines) and "m" in lines[i + 1]:
            val = parse_number(lines[i + 1])
            if val:
                spec["height_tip_m"] = float(val)
        elif ln == "Occupied" and i + 1 < len(lines) and "m" in lines[i + 1]:
            val = parse_number(lines[i + 1])
            if val:
                spec["height_occupied_m"] = float(val)
        elif ln == "Observatory" and i + 1 < len(lines) and "m" in lines[i + 1]:
            val = parse_number(lines[i + 1])
            if val:
                spec["height_observatory_m"] = float(val)
        elif ln == "Roof" and i + 1 < len(lines) and "m" in lines[i + 1]:
            val = parse_number(lines[i + 1])
            if val:
                spec["height_roof_m"] = float(val)
        elif ln == "Floors Above Ground" and i + 1 < len(lines):
            val = parse_number(lines[i + 1])
            if val is not None:
                spec["floors_above"] = int(val)
        elif ln == "Floors Below Ground" and i + 1 < len(lines):
            val = parse_number(lines[i + 1])
            if val is not None:
                spec["floors_below"] = int(val)
        elif ln == "# of Apartments" and i + 1 < len(lines):
            spec["num_apartments"] = parse_number(lines[i + 1])
        elif ln == "# of Hotel Rooms" and i + 1 < len(lines):
            spec["num_hotel_rooms"] = parse_number(lines[i + 1])
        elif ln == "# of Parking Spaces" and i + 1 < len(lines):
            spec["num_parking_spaces"] = parse_number(lines[i + 1])
        elif ln == "# of Elevators" and i + 1 < len(lines):
            spec["num_elevators"] = parse_number(lines[i + 1])
        elif ln == "Top Elevator Speed" and i + 1 < len(lines):
            spec["top_elevator_speed_ms"] = parse_number(lines[i + 1])
        elif ln == "Tower GFA" and i + 1 < len(lines):
            spec["tower_gfa_m2"] = parse_number(lines[i + 1])
        elif ln == "Development GFA" and i + 1 < len(lines):
            spec["development_gfa_m2"] = parse_number(lines[i + 1])
        elif ln == "Structural Details:" and i + 1 < len(lines):
            # Collect lines until Rankings / Construction Schedule
            j = i + 1
            cur_sec = "General"
            while j < len(lines) and lines[j] not in ("Rankings", "Construction Schedule", "CVU Member Companies Involved", "All Companies Involved"):
                l2 = lines[j]
                if l2 in ("Bottom of Building", "Middle of Building", "Top of Building", "Entire Building"):
                    cur_sec = l2
                    spec["structural_details"].setdefault(cur_sec, {})
                elif l2 in ("Core", "Columns", "Floor Spanning", "Shear Wall", "Lateral System", "Foundation") and j + 1 < len(lines):
                    spec["structural_details"].setdefault(cur_sec, {})[l2] = lines[j + 1]
                    j += 1
                j += 1
            i = j - 1
        i += 1

    # Construction Schedule
    if "Construction Schedule" in lines:
        cs_idx = lines.index("Construction Schedule")
        j = cs_idx + 1
        while j < len(lines) and lines[j] not in ("CVU Member Companies Involved", "All Companies Involved"):
            if j + 1 < len(lines) and lines[j + 1] in ("Proposed", "Construction Start", "Completed", "Architecturally Topped Out", "Structurally Topped Out"):
                yr = parse_number(lines[j])
                lbl = lines[j + 1]
                if lbl == "Proposed" and yr:
                    spec["proposed_year"] = int(yr)
                elif lbl == "Construction Start" and yr:
                    spec["construction_start_year"] = int(yr)
                elif lbl == "Completed" and yr:
                    spec["completion_year"] = int(yr)
            j += 1

    # Companies Involved (prefer #allCompanies if present, else #memberCompanies)
    comp_pane = soup.select_one("#allCompanies") or soup.select_one("#memberCompanies")
    if comp_pane:
        cur_cat = ""
        for row in comp_pane.select("div.flex"):
            cols = row.find_all("div", recursive=False)
            sub_el = row.select_one(".subcategory")
            if len(cols) == 1 and sub_el is None:
                cur_cat = re.sub(r"\s+", " ", cols[0].get_text(" ", strip=True))
                continue
            if len(cols) >= 2:
                val = re.sub(r"\s+", " ", cols[1].get_text(" ", strip=True))
                val = re.sub(r"\s*;\s*", "; ", val).strip(" ;")
                if sub_el is not None:
                    sub = re.sub(r"\s+", " ", sub_el.get_text(" ", strip=True))
                    role = f"{cur_cat}: {sub}" if cur_cat else sub
                else:
                    role = re.sub(r"\s+", " ", cols[0].get_text(" ", strip=True))
                if role and val:
                    if role in spec["companies_involved"] and val not in spec["companies_involved"][role]:
                        spec["companies_involved"][role] += "; " + val
                    else:
                        spec["companies_involved"][role] = val

    return spec


def process_one(rec: dict) -> dict:
    out_path = os.path.join(SPECS_DIR, f"{rec['slug']}.json")
    try:
        html = fetch_html(rec["ctbuh_url"])
        spec = parse_ctbuh_building(html, rec)
        spec["fetch_status"] = "ok"
    except Exception as e:
        spec = dict(rec)
        spec["fetch_status"] = f"error: {e}"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    return spec


def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    print(f"Fetching CTBUH building specs for {len(records)} buildings...")
    with ThreadPoolExecutor(max_workers=6) as ex:
        specs = list(ex.map(process_one, records))

    ok_cnt = sum(1 for s in specs if s.get("fetch_status") == "ok")
    print(f"Fetched: {ok_cnt}/{len(specs)} OK")

    # Merge enriched fields into master records
    enriched = []
    for rec, sp in zip(records, specs):
        merged = dict(rec)
        for k in [
            "height_tip_m", "height_occupied_m", "height_observatory_m", "height_roof_m",
            "floors_above", "floors_below", "tower_gfa_m2", "development_gfa_m2",
            "num_elevators", "top_elevator_speed_ms", "num_apartments", "num_hotel_rooms",
            "structural_material", "structural_system", "facade_material",
            "structural_details", "proposed_year", "construction_start_year", "completion_year",
            "other_names", "address", "functions", "companies_involved",
        ]:
            if sp.get(k) not in (None, "", {}):
                merged[k] = sp[k]
            else:
                merged.setdefault(k, None)
        merged["ctbuh_fetch_status"] = sp.get("fetch_status")
        enriched.append(merged)

    with open(ENRICHED_JSON, "w", encoding="utf-8") as f:
        json.dump(enriched, f, ensure_ascii=False, indent=2)

    csv_fields = [
        "id", "slug", "tier", "name", "city", "country", "status",
        "height_architectural_m", "height_tip_m", "height_occupied_m",
        "floors_above", "floors_below", "tower_gfa_m2", "development_gfa_m2",
        "num_elevators", "top_elevator_speed_ms", "structural_material",
        "functions", "proposed_year", "construction_start_year", "completion_year",
        "ctbuh_url", "source_note",
    ]
    with open(ENRICHED_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for r in enriched:
            w.writerow({k: r.get(k) for k in csv_fields})

    # Quick summary of coverage
    print("GFA coverage:", sum(1 for r in enriched if r.get("tower_gfa_m2") or r.get("development_gfa_m2")), "/ 57")
    print("Structural Material coverage:", sum(1 for r in enriched if r.get("structural_material")), "/ 57")
    print("Elevators coverage:", sum(1 for r in enriched if r.get("num_elevators")), "/ 57")


if __name__ == "__main__":
    main()
