import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_master.json")
OUT_DIR = os.path.join(BASE_DIR, "02_raw_sources", "editorial_tech")
os.makedirs(OUT_DIR, exist_ok=True)

# Manual title hints where Wikipedia article title differs from CTBUH name
WIKI_TITLE_HINTS = {
    "04-one-world-trade-center": "One World Trade Center",
    "11-willis-tower": "Willis Tower",
    "14-trump-international-hotel-and-tower": "Trump International Hotel and Tower (Chicago)",
    "17-lct-the-sharp-landmark-tower": "Haeundae LCT The Sharp",
    "30-oko-residential-tower": "OKO (building)",
    "31-875-north-michigan-avenue": "875 North Michigan Avenue",
    "32-lct-the-sharp-residential-tower-a": "Haeundae LCT The Sharp",
    "35-lct-the-sharp-residential-tower-b": "Haeundae LCT The Sharp",
    "36-china-world-tower": "China World Trade Center Tower III",
    "40-sinar-mas-center-1": "White Magnolia Plaza",
    "37-hon-kwok-city-center": "Hon Kwok City Center",
    "43-poly-pazhou-c2": "Poly Pazhou",
    "46-the-franklin-north-tower": "Franklin Center (Chicago)",
    "49-greenland-hangzhou-century-center-south": "Greenland Hangzhou Center",
    "51-greenland-hangzhou-century-center-north": "Greenland Hangzhou Center",
    "55-1000-louisiana": "Wells Fargo Plaza (Houston)",
    "26-taipei-twins-stars-tower-d1": "Taipei Twin Towers",
    "57-8-shenton-way-redevelopment": "8 Shenton Way",
    "02-hanoi-finance-tower": "North Hanoi Smart City",
    "06-greenland-jinmao-international-financial-center": "Greenland Jinmao International Financial Center",
    "07-china-international-silk-road-center": "China International Silk Road Center",
    "12-one-bangkok-o4h4": "One Bangkok",
    "13-greenland-shandong-international-financial-center": "Greenland Shandong International Financial Center",
    "18-ningbo-center-tower-1": "Ningbo Center",
    "21-shum-yip-upperhills-tower-1": "Shum Yip Upperhills",
    "24-guangdong-business-center": "Guangdong Business Center",
    "33-tianjin-modern-city-office-tower": "Tianjin Modern City Office Tower",
    "34-tianjin-world-financial-center": "Tianjin World Financial Center",
    "52-greenland-puli-center": "Greenland Puli Center",
    "53-jiangxi-nanchang-greenland-central-plaza": "Jiangxi Nanchang Greenland Central Plaza",
    "54-jiangxi-nanchang-greenland-central-plaza": "Jiangxi Nanchang Greenland Central Plaza",
    "27-greenland-group-suzhou-center": "Greenland Group Suzhou Center",
}


def wiki_api(params: dict, retries: int = 4) -> dict:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            time.sleep(0.8)
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "SOMSupertallResearch/1.0 (https://github.com/research; research@example.org)"},
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 3.0 * (attempt + 1)
                time.sleep(wait)
            else:
                raise
    return {}


def find_wiki_page(rec: dict):
    for k, v in WIKI_TITLE_HINTS.items():
        if rec["slug"].startswith(k) or k in rec["slug"]:
            return v
    q = f'"{rec["name"]}" {rec["city"]}'
    d = wiki_api({"action": "query", "list": "search", "srsearch": q, "srlimit": 3, "format": "json"})
    hits = d.get("query", {}).get("search", [])
    if hits:
        top = hits[0]["title"]
        ntoks = set(re.findall(r"[a-z0-9]{3,}", rec["name"].lower()))
        ttoks = set(re.findall(r"[a-z0-9]{3,}", top.lower()))
        if ntoks & ttoks:
            return top
    return None


def fetch_wiki_extract(title: str) -> str:
    d = wiki_api({
        "action": "query",
        "prop": "extracts",
        "explaintext": "1",
        "titles": title,
        "redirects": "1",
        "format": "json",
    })
    pages = d.get("query", {}).get("pages", {})
    for pid, p in pages.items():
        if pid != "-1" and p.get("extract"):
            return p["extract"]
    return ""


def main():
    import urllib.error
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    # Phase 1: check already cached or resolve titles
    title_map = {}
    for rec in records:
        out_p = os.path.join(OUT_DIR, f"{rec['slug']}_wiki.md")
        if os.path.exists(out_p) and os.path.getsize(out_p) > 200:
            title_map[rec["slug"]] = "__CACHED__"
            continue
        title = find_wiki_page(rec)
        title_map[rec["slug"]] = title

    # Phase 2: fetch extracts 1 unique title at a time (MediaWiki limits whole-article extracts to exlimit=1)
    need_titles = sorted({t for t in title_map.values() if t and t != "__CACHED__"})
    extracts = {}
    for orig in need_titles:
        txt = fetch_wiki_extract(orig)
        if txt:
            extracts[orig] = txt

    found = 0
    summary = {}
    for rec in records:
        slug = rec["slug"]
        out_p = os.path.join(OUT_DIR, f"{slug}_wiki.md")
        t = title_map[slug]
        if t == "__CACHED__":
            chars = os.path.getsize(out_p)
            found += 1
            summary[slug] = {"wiki_title": "cached", "chars": chars}
            continue
        text = extracts.get(t, "") if t else ""
        if text:
            found += 1
            with open(out_p, "w", encoding="utf-8") as f:
                f.write(f"# {rec['name']} — Wikipedia ({t})\n")
                f.write(f"URL: https://en.wikipedia.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}\n\n")
                f.write(text)
        summary[slug] = {"wiki_title": t if text else None, "chars": len(text)}
        print(f"  {slug:45s} -> {str(t):42s} ({len(text)} chars)")

    with open(os.path.join(OUT_DIR, "wiki_coverage.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nWikipedia articles found: {found}/{len(records)}")


if __name__ == "__main__":
    main()
