import json
import os
import re
import time
import urllib.parse
import urllib.request
from pypdf import PdfReader

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPERS_DIR = os.path.join(BASE_DIR, "02_raw_sources", "papers_pdf")
TEXT_DIR = os.path.join(PAPERS_DIR, "extracted_text")
os.makedirs(TEXT_DIR, exist_ok=True)

AEC_KEYWORDS = [
    "structural", "skyscraper", "tall building", "supertall", "megatall", "high-rise",
    "wind", "seismic", "earthquake", "concrete", "steel", "composite", "outrigger",
    "buttressed core", "bundled tube", "diagrid", "ladder-core", "tube", "facade",
    "façade", "curtain wall", "architecture", "architectural", "skidmore", "owings",
    "merrill", "burj khalifa", "burj dubai", "willis tower", "sears tower",
    "hancock", "jin mao", "zifeng", "al hamra", "pearl river", "tianjin ctf",
    "cayan", "shum yip", "one world trade", "freedom tower", "topology optimization",
    "damping", "damper", "vortex", "aerodynamic", "foundation", "piled raft",
    "embodied carbon", "elevator", "vertical transportation", "fazlur khan",
    "sarkisian", "truss", "lateral load", "drift", "floorplate", "cantilever",
]

NEGATIVE_KEYWORDS = [
    "sigmoid", "stricture", "chondrite", "meteorite", "archaeolog", "dental",
    "morphology", "patient", "clinical", "tumor", "cancer", "protein", "gene",
    "mouse", "rat ", "fish-eaters", "prehistoric", "gpt", "prompt", "nlp",
    "soil carbon", "coral", "butterfly", "moth", "botanical", "bacteria",
]

QUERIES = [
    ("baker_wind_struct", 'search="William F. Baker" tall skyscraper Burj topology structural wind'),
    ("sarkisian", 'search="Mark Sarkisian" tall building structural seismic SOM'),
    ("fazlur_khan", 'search="Fazlur Khan" OR "Fazlur R. Khan"'),
    ("burj_khalifa", 'filter=title.search:"Burj Khalifa"|"Burj Dubai"'),
    ("one_wtc", 'search="One World Trade Center" structural wind concrete steel SOM'),
    ("tianjin_ctf", 'search="Tianjin CTF Finance Centre" OR "Tianjin Chow Tai Fook"'),
    ("willis_hancock", 'search="Willis Tower" OR "Sears Tower" OR "John Hancock Center" structural tube wind'),
    ("jin_mao_zifeng", 'search="Jin Mao Tower" OR "Zifeng Tower" structural wind concrete outrigger'),
    ("al_hamra_cayan", 'search="Al Hamra Tower" OR "Cayan Tower" structural wind concrete'),
    ("pearl_river", 'search="Pearl River Tower" wind turbine facade structural'),
    ("china_som_1", 'search="Shum Yip Upperhills" OR "Tianjin World Financial Center" OR "China World Tower" structural'),
    ("china_som_2", 'search="Sinar Mas Center" OR "White Magnolia Plaza" OR "Ningbo Center" OR "OKO Tower" structural'),
    ("som_supertall", 'search="Skidmore, Owings & Merrill" supertall outrigger wind tunnel embodied carbon'),
]


def reconstruct_abstract(inv_idx):
    if not inv_idx:
        return ""
    pos_map = {}
    for word, positions in inv_idx.items():
        for p in positions:
            pos_map[p] = word
    return " ".join(pos_map[k] for k in sorted(pos_map.keys()))


def is_relevant(work: dict) -> bool:
    title = (work.get("title") or "").lower()
    abstract = reconstruct_abstract(work.get("abstract_inverted_index")).lower()
    text = title + " " + abstract
    if any(neg in text for neg in NEGATIVE_KEYWORDS):
        return False
    # Check concepts/topics too
    concepts = " ".join((c.get("display_name") or "").lower() for c in work.get("concepts", []))
    full = text + " " + concepts
    hits = sum(1 for kw in AEC_KEYWORDS if kw in full)
    return hits >= 2 or any(k in title for k in [
        "burj khalifa", "burj dubai", "tianjin ctf", "pearl river tower",
        "jin mao", "willis tower", "sears tower", "john hancock",
        "al hamra tower", "cayan tower", "shum yip", "zifeng tower",
        "one world trade", "fazlur khan", "skidmore, owings",
    ])


def query_openalex(qtype: str, qexpr: str):
    if qexpr.startswith("search="):
        url = "https://api.openalex.org/works?" + qexpr.replace("search=", "search=" + urllib.parse.quote("")).split(" ", 1)[0]
    # Build cleanly
    if qexpr.startswith('search='):
        val = qexpr[len('search='):]
        url = f"https://api.openalex.org/works?search={urllib.parse.quote(val)}&per-page=25&sort=cited_by_count:desc"
    else:
        url = f"https://api.openalex.org/works?filter={urllib.parse.quote(qexpr)}&per-page=25&sort=cited_by_count:desc"
    req = urllib.request.Request(url, headers={"User-Agent": "mailto:som-research@example.org"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def safe_filename(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", s).strip("_")
    return s[:90]


def download_pdf(pdf_url: str, dest: str) -> bool:
    try:
        req = urllib.request.Request(
            pdf_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            data = r.read(15_000_000)
            if data[:4] == b"%PDF":
                with open(dest, "wb") as f:
                    f.write(data)
                return True
            else:
                print(f"    [skip non-PDF] ctype={ctype[:30]} url={pdf_url[:65]}")
    except Exception as e:
        print(f"    [dl err] {e} | {pdf_url[:65]}")
        return False
    return False


def extract_pdf_text(pdf_path: str, txt_path: str, max_pages: int = 20) -> int:
    try:
        reader = PdfReader(pdf_path)
        pages = []
        for i, page in enumerate(reader.pages[:max_pages]):
            t = page.extract_text() or ""
            if t.strip():
                pages.append(f"--- PAGE {i+1} ---\n{t.strip()}")
        full = "\n\n".join(pages)
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(full)
        return len(full)
    except Exception:
        return 0


def main():
    works_by_id = {}
    for tag, qexpr in QUERIES:
        try:
            if qexpr.startswith("search="):
                val = qexpr[7:]
                url = f"https://api.openalex.org/works?search={urllib.parse.quote(val)}&per-page=25&sort=cited_by_count:desc"
            elif qexpr.startswith("filter="):
                val = qexpr[7:]
                url = f"https://api.openalex.org/works?filter={urllib.parse.quote(val)}&per-page=25&sort=cited_by_count:desc"
            else:
                url = f"https://api.openalex.org/works?filter={urllib.parse.quote(qexpr)}&per-page=25&sort=cited_by_count:desc"

            req = urllib.request.Request(url, headers={"User-Agent": "mailto:som-research@example.org"})
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode("utf-8"))
            kept = 0
            for w in d.get("results", []):
                if not is_relevant(w):
                    continue
                wid = w["id"]
                if wid not in works_by_id:
                    works_by_id[wid] = {
                        "openalex_id": wid,
                        "doi": w.get("doi"),
                        "title": w.get("title"),
                        "year": w.get("publication_year"),
                        "cited_by_count": w.get("cited_by_count", 0),
                        "authors": [a["author"]["display_name"] for a in w.get("authorships", []) if a.get("author")],
                        "venue": (w.get("primary_location") or {}).get("source", {}).get("display_name") if (w.get("primary_location") or {}).get("source") else None,
                        "is_oa": (w.get("open_access") or {}).get("is_oa", False),
                        "oa_url": (w.get("open_access") or {}).get("oa_url"),
                        "pdf_url": ((w.get("best_oa_location") or {}).get("pdf_url")) or ((w.get("open_access") or {}).get("oa_url")),
                        "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
                        "query_tags": [tag],
                    }
                    kept += 1
                else:
                    if tag not in works_by_id[wid]["query_tags"]:
                        works_by_id[wid]["query_tags"].append(tag)
            print(f"Query {tag:22s}: total={d['meta']['count']:5d}, kept_new={kept}")
            time.sleep(0.2)
        except Exception as e:
            print(f"Query {tag:22s}: ERROR {e}")

    works = sorted(works_by_id.values(), key=lambda x: (-x["cited_by_count"], -(x["year"] or 0)))
    print(f"\nTotal unique relevant AEC works: {len(works)}")

    # Download top open-access PDFs (up to 35)
    dl_count = 0
    for idx, w in enumerate(works, 1):
        w["local_pdf"] = None
        w["local_text"] = None
        if dl_count >= 35:
            continue
        cand_urls = [u for u in [w.get("pdf_url"), w.get("oa_url")] if u]
        for cu in cand_urls:
            fname = f"{idx:03d}_{safe_filename(w.get('title') or 'paper')}.pdf"
            dest = os.path.join(PAPERS_DIR, fname)
            if os.path.exists(dest) or download_pdf(cu, dest):
                txt_name = fname.replace(".pdf", ".txt")
                txt_dest = os.path.join(TEXT_DIR, txt_name)
                nchars = extract_pdf_text(dest, txt_dest)
                if nchars > 300:
                    w["local_pdf"] = fname
                    w["local_text"] = txt_name
                    w["extracted_chars"] = nchars
                    dl_count += 1
                    print(f"  [PDF OK] {fname} ({nchars} chars)")
                else:
                    # remove unusable/empty PDF
                    if os.path.exists(dest):
                        os.remove(dest)
                break

    idx_json = os.path.join(PAPERS_DIR, "papers_index.json")
    with open(idx_json, "w", encoding="utf-8") as f:
        json.dump(works, f, ensure_ascii=False, indent=2)

    idx_md = os.path.join(PAPERS_DIR, "papers_index.md")
    with open(idx_md, "w", encoding="utf-8") as f:
        f.write(f"# OpenAlex Engineering & Architecture Papers Index ({len(works)} works, {dl_count} local OA PDFs)\n\n")
        for i, w in enumerate(works, 1):
            auths = ", ".join(w["authors"][:4])
            f.write(f"## {i}. {w['title']} ({w['year']})\n")
            f.write(f"- **Authors:** {auths}\n")
            f.write(f"- **Venue:** {w['venue']} | **Citations:** {w['cited_by_count']} | **DOI/URL:** {w['doi'] or w['openalex_id']}\n")
            if w["local_pdf"]:
                f.write(f"- **Local PDF:** `{w['local_pdf']}` ({w.get('extracted_chars', 0)} chars extracted)\n")
            elif w["oa_url"]:
                f.write(f"- **OA URL:** {w['oa_url']}\n")
            if w["abstract"]:
                f.write(f"- **Abstract:** {w['abstract'][:700]}\n")
            f.write("\n")

    print(f"Saved papers_index.json ({len(works)} works) and downloaded {dl_count} OA PDFs.")


if __name__ == "__main__":
    main()
