#!/usr/bin/env python3
"""List text on the scan that the edition may have lost.

    python3 scripts/find_dropped_text.py            # the text, scan pages 9-496
    python3 scripts/find_dropped_text.py 102 272    # given scan pages

The worklist compares word by word, page by page, so it cannot see a passage that the OCR left out when the same
words occur elsewhere on the page (Reality, the Absolute). This looks instead for runs of the Internet
Archive's reading of a page in which no four words in a row occur anywhere in the edition, and prints each run of
six or more. Most are noise: that reading's mistakes in hyphenated words, accents and Greek, and in the running heads. A real run is a passage to check against the scan; restore it in PROOFREADING.
"""
import html
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPUB = ROOT / "build" / "Mysticism.epub"
HOCR = ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - Internet Archive hOCR.html"


def norm(t):
    t = unicodedata.normalize("NFKD", html.unescape(t).lower())
    return re.findall(r"[a-z]+", "".join(c for c in t if not unicodedata.combining(c)))


def main():
    with zipfile.ZipFile(EPUB) as z:
        ed = " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode()) for n in z.namelist() if n.endswith(".xhtml"))
    words = norm(re.sub(r"(\w)-\s+(\w)", r"\1\2", html.unescape(ed)))
    grams = {tuple(words[i:i + 4]) for i in range(len(words))}
    pages = HOCR.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]
    for pdf in [int(a) for a in sys.argv[1:]] or range(9, 497):
        scan = []
        for w in (html.unescape(w) for w in re.findall(r'class="ocrx_word"[^>]*>([^<]*)<', pages[pdf])):
            if scan and scan[-1].endswith("-"):
                scan[-1] = scan[-1][:-1] + w          # a word broken at the end of a line
            else:
                scan.append(w)
        t = [x for w in scan for x in norm(w)]
        missing = [tuple(t[i:i + 4]) not in grams for i in range(len(t) - 3)]
        i = 0
        while i < len(missing):
            if not missing[i]:
                i += 1
                continue
            j = i
            while j < len(missing) and missing[j]:
                j += 1
            if j - i >= 6:
                print(f"scan {pdf}: {' '.join(t[i:j + 3])[:200]}")
            i = j


if __name__ == "__main__":
    main()
