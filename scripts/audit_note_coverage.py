"""Every hOCR line of every page: are its words in ScanRead's page plus the restored notes? Uses Vision too, so a
line garbled in the hOCR but read by Vision is judged by Vision's words."""
import re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import restore_notes as R
W = re.compile(r"[a-z]{4,}")
ocr = dict((int(n), x) for n, x in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n\n---\n", R.OCR.read_text(), re.S))
rest = dict((int(n), b) for n, b in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)(?=\n<!-- Page|\Z)", R.OUT.read_text(), re.S))
pages = R.hocr_pages(R.HOCR)
VIS = R.ROOT / "proofreading" / "readings" / "vision"
def words(s): return set(W.findall(s.translate(R.QUOTES).lower()))
out = []
for p, lines in enumerate(pages):
    if p < 3 or p in R.CONTENTS or p > 526 or p not in ocr: continue
    have = words(ocr.get(p, "") + " " + rest.get(p, ""))
    vf = VIS / f"{p:03d}.txt"
    vis = vf.read_text().splitlines() if vf.exists() else []
    vw = words(" ".join(vis))
    bad = []
    for l in lines:
        ws = words(l["text"])
        ws = {w for w in ws if w in vw} or set()   # only words Vision also saw: drops hOCR garble
        if len(ws) < 3: continue
        miss = ws - have
        if len(miss) / len(ws) > 0.5:
            bad.append((round(l["y0"], 2), "small" if l["xs"] < 42 else "body", l["text"][:90]))
    if bad: out.append((p, bad))
for p, bad in out:
    print("##", p)
    for b in bad: print("  ", *b)
print(len(out), "pages with uncovered lines")
