import glob
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_DIR = os.path.join(BASE_DIR, "02_raw_sources", "papers_pdf", "extracted_text")
OUT_MD = os.path.join(BASE_DIR, "02_raw_sources", "papers_pdf", "key_excerpts.md")

KEYWORDS = [
    "burj", "willis", "sears", "hancock", "jin mao", "pearl river",
    "al hamra", "cayan", "tianjin", "zifeng", "khan", "baker",
    "sarkisian", "skidmore", "buttressed", "bundled tube", "lease span",
    "space efficiency", "slenderness", "outrigger", "core-to", "sky lobby",
    "damping", "tuned mass", "milli-g",
]

with open(OUT_MD, "w", encoding="utf-8") as out:
    out.write("# Key Quantitative & Technical Excerpts from Open-Access Academic Papers\n\n")
    for p in sorted(glob.glob(os.path.join(TEXT_DIR, "*.txt"))):
        fname = os.path.basename(p)
        if fname.startswith("007_"):  # unrelated additive mfg steel
            continue
        txt = open(p, encoding="utf-8", errors="ignore").read()
        out.write(f"## Source: {fname}\n\n")
        # Split into sentences/paragraphs ~400 chars around hits
        paras = re.split(r"\n{2,}", txt)
        kept = 0
        for para in paras:
            clean = re.sub(r"\s+", " ", para).strip()
            if len(clean) < 60:
                continue
            low = clean.lower()
            if any(k in low for k in KEYWORDS):
                out.write(f"- {clean[:900]}\n\n")
                kept += 1
                if kept >= 25:
                    break
print("Wrote key_excerpts.md")
