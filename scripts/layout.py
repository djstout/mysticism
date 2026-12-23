"""Where each paragraph of the OCR sits on the printed page, from the Internet Archive's hOCR of the same scan.

ScanRead.AI's text keeps neither the size of the type nor the printed lines. The book sets its text in three sizes, by
the hOCR's x_size: the body about 50, block quotations and chapter synopses about 46, the footnotes about 38. Verse is set a line to a
line. The hOCR has every printed line with its box and its size (x_size), so each OCR paragraph is matched to the
printed lines it came from, word by word, and gets:

  lines     the hOCR lines it spans (indices into the page's lines)
  small     whether it is set in the quotations' smaller type (or the notes')
  note      whether its lines lie in the footnotes: the run of note-size lines at the foot of the page
  indent    how far its first line is set in from the left edge of the text (a share of the text width)
  gap       how far its last line stops short of the right edge
  single    whether it is a single printed line
  top       the top of its first line (a share of the page height)
"""
import re
import statistics
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import restore_notes  # noqa: E402

TOKEN = re.compile(r"[a-z0-9]+")
QUOTE_BELOW, NOTE_BELOW = 48.0, 42.5     # x_size: below the first, smaller type; below the second, the notes' size
_pages = None


def hocr():
    global _pages
    if _pages is None:
        _pages = restore_notes.hocr_pages(restore_notes.HOCR)
    return _pages


def tokens(s):
    s = re.sub(r"<[^>]+>|\$[^$]*\$", " ", s)
    return TOKEN.findall(s.lower().translate(str.maketrans("æœéèêëàâäîïôöûüùçñ", "aoeeeeaaaiioouuucn")))


class Para:
    def __init__(self, text):
        self.text = text
        self.lines = []
        self.small = self.note = self.single = False
        self.indent = self.gap = 0.0
        self.top = None

    def __repr__(self):
        return (f"<{'N' if self.note else 'S' if self.small else 'B'}{' 1' if self.single else ''} "
                f"in={self.indent:.3f} gap={self.gap:.3f} {self.text[:40]!r}>")


def page_layout(pdf, texts):
    """[Para] for the OCR paragraphs `texts` of scan page `pdf`."""
    paras = [Para(t) for t in texts]
    lines = hocr()[pdf] if pdf < len(hocr()) else []
    if not lines:
        return paras
    full = [l for l in lines if len(l["text"]) > 30 and l["xs"] >= QUOTE_BELOW] or lines
    left = statistics.median(sorted(l["x0"] for l in full)[:max(1, len(full) // 3)])
    right = statistics.median(sorted(l["x1"] for l in full)[-max(1, len(full) // 3):])
    width = max(right - left, 0.1)
    note_from = len(lines)
    while note_from > 0 and (lines[note_from - 1]["xs"] < NOTE_BELOW
                             or re.fullmatch(r"[\dIl]{1,3}|[ivxlc]+|\W*|[A-Z]{1,2}", lines[note_from - 1]["text"].strip())):
        note_from -= 1
    while note_from < len(lines) and lines[note_from]["xs"] >= NOTE_BELOW:     # a folio or signature mark only
        note_from += 1

    ht, hl = [], []
    for i, l in enumerate(lines):
        for t in tokens(l["text"]):
            ht.append(t)
            hl.append(i)
    ot, op = [], []
    for k, p in enumerate(paras):
        for t in tokens(p.text):
            ot.append(t)
            op.append(k)
    sm = SequenceMatcher(None, ot, ht, autojunk=False)
    hit = [[] for _ in paras]
    for a, b, n in sm.get_matching_blocks():
        for j in range(n):
            hit[op[a + j]].append(hl[b + j])
    for p, hs in zip(paras, hit):
        if not hs:
            continue
        # the lines it spans: drop stray matches far from the rest
        med = statistics.median(hs)
        hs = [h for h in hs if abs(h - med) <= max(3, len(set(hs)) * 1.5)]
        p.lines = sorted(set(range(min(hs), max(hs) + 1)))
        ls = [lines[i] for i in p.lines]
        p.small = statistics.median(l["xs"] for l in ls) < QUOTE_BELOW
        p.note = sum(i >= note_from for i in p.lines) > len(p.lines) / 2
        p.indent = (ls[0]["x0"] - left) / width
        p.gap = (right - ls[-1]["x1"]) / width
        p.single = len(ls) == 1
        p.top = ls[0]["y0"]
    return paras
