#!/usr/bin/env python3
"""Split ScanRead.AI's output, one section per packed sheet of two pages, back into scan pages.

    python3 scripts/split_sheets.py ~/Downloads/for-scanread-2.md

tools/compact_for_ocr.py packs two scan pages to a sheet and labels each half [[SCAN_PAGE:NNN]], so that its
`unpack` can put the text back page by page. In this run ScanRead.AI kept the sheet breaks (`<!-- Page N -->`, N the
sheet) but dropped all but a dozen of the labels, so `unpack` cannot split the sheets. Here each sheet's text is
split between its two pages where its words best match the Internet Archive's reading of each page (its hOCR):
the line at which the words before it are most often on the first page and those after it on the second. A label
that did survive is used as it is.

Writes original/Mysticism (1930) - OCR.md, with `<!-- Page N -->` markers for scan pages (N = the PDF page, as in
build/ocr-pack-dutton/page-map.json), and prints each split with the words on either side, and any split whose
match is weak, to check against the scan.
"""
import collections
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "build" / "ocr-pack-dutton" / "page-map.json"
HOCR = ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - Internet Archive hOCR.html"
OUT = ROOT / "original" / "Mysticism (1930) - OCR.md"
WORD = re.compile(r"[a-z]{3,}")
LABEL = re.compile(r"(?:#+ *)?(?:<div[^>]*>)?\[\[SCAN_PAGE:(\d+)\]\](?:</div>)?")


def hocr_words():
    pages = HOCR.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]
    return [collections.Counter(WORD.findall(" ".join(html.unescape(w) for w in
            re.findall(r'class="ocrx_word"[^>]*>([^<]*)<', p)).lower())) for p in pages]


def best_split(text, a, b):
    """The offset in `text` (a line start) that best divides it between pages with word counts a and b."""
    lines = text.split("\n")
    starts, pos = [], 0
    for line in lines:
        starts.append(pos)
        pos += len(line) + 1
    words = [WORD.findall(line.lower()) for line in lines]
    best, best_at = None, 0
    for k in range(len(lines) + 1):
        left = collections.Counter(w for ws in words[:k] for w in ws)
        right = collections.Counter(w for ws in words[k:] for w in ws)
        score = sum(min(n, a[w]) for w, n in left.items()) + sum(min(n, b[w]) for w, n in right.items())
        if best is None or score > best:
            best, best_at = score, k
    total = sum(len(ws) for ws in words)
    return (starts[best_at] if best_at < len(lines) else len(text)), best, total


NOTE = re.compile(r"^(\$ \^\{?\w\}? \$|[0-9]+\.?|[a-z²³¹⁴]|\*|†)\s+\S")
HEAD = re.compile(r"^(#+ )?([0-9IVXLivxl]+|[A-Z][A-Z.:,’' —-]+( [0-9IVXLivxl]+)?)$")


def norm(line):
    return " ".join(WORD.findall(line.lower()))


def move_notes(first, second, a, b):
    """Footnotes ScanRead.AI put at the top of the second page, before its running head: a repeat of one at the
    foot of the first page is dropped, and one whose words are on the first page in the hOCR is moved there."""
    blocks = second.strip().split("\n\n")
    lead = []
    while blocks and NOTE.match(blocks[0].strip()) and not HEAD.match(blocks[0].strip()):
        lead.append(blocks.pop(0).strip())
    if not lead or not blocks:
        return first, second
    tail = [norm(x) for x in first.strip().split("\n\n")[-8:]]
    keep_b, to_a = [], []
    for note in lead:
        n = norm(note)
        if n and any(n == t or (len(n) > 8 and (n in t or t in n) and t) for t in tail):
            continue                                     # a repeat of a note already on the first page
        ws = WORD.findall(note.lower())
        on_a = sum(min(1, a[w]) for w in ws)
        on_b = sum(min(1, b[w]) for w in ws)
        (to_a if on_a >= on_b else keep_b).append(note)
    first = first.rstrip() + "".join("\n\n" + x for x in to_a)
    second = "\n\n".join(keep_b + blocks)
    return first, second


def main(src):
    sheets = json.loads(MAP.read_text())["sheets"]
    raw = Path(src).expanduser().read_text(encoding="utf-8")
    parts = re.split(r"<!-- Page (\d+) -->", raw)
    texts = {1: parts[0]}
    for i in range(1, len(parts), 2):
        texts[int(parts[i])] = parts[i + 1]
    if len(texts) != len(sheets):
        sys.exit(f"{len(texts)} sheets in the OCR, {len(sheets)} in the page map")
    counts = hocr_words()
    out, report = [], []
    for sh in sheets:
        text = re.sub(r"\n---\s*$", "", texts[sh["sheet"]].strip()).strip()
        pages = sh["scan_pages"]
        if len(pages) == 1:
            halves = [(pages[0], text)]
        else:
            a, b = pages
            labels = {int(m.group(1)): m for m in LABEL.finditer(text)}
            if b in labels and len(WORD.findall(text[labels[b].end():])) > 0.2 * len(WORD.findall(text)):
                at, how = labels[b].start(), "label"     # a label left at the end of the sheet is ignored
            else:
                at, score, total = best_split(text, counts[a], counts[b])
                how = f"{score}/{total}"
                if total and score < 0.75 * total:
                    how += "  WEAK"
            first, second = move_notes(text[:at], text[at:], counts[a], counts[b])
            halves = [(a, first), (b, second)]
            before = " ".join(text[:at].split()[-6:])
            after = " ".join(text[at:].split()[:6])
            report.append(f"sheet {sh['sheet']:3d} {a}|{b} {how:>14}  …{before[-45:]} ‖ {after[:45]}…")
        for page, t in halves:
            t = LABEL.sub("", t).strip()
            out.append(f"<!-- Page {page} -->\n\n{t}\n\n---\n")
    OUT.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(report))
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(out)} pages from {len(sheets)} sheets")


if __name__ == "__main__":
    main(sys.argv[1])
