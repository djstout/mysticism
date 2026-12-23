#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *Mysticism* (Evelyn Underhill; the twelfth edition, revised, 1930).

    python3 scripts/build_epub.py      # writes build/Mysticism.epub

Reads proofreading/text.md and proofreading/notes.md, which scripts/collect_notes.py makes from ScanRead.AI's OCR
with the corrections in scripts/proofreading.py: each page's text without its notes, the reference marks in place,
and each page's notes. The layout comes from the Internet Archive's hOCR of the same scan (scripts/layout.py): where
paragraphs begin, which lines are verse and how far each is set in.

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDF. The printed page is N - 22 from the Part One
title (scan 23, p. 1) to the index; the prefaces and contents (scans 9-20) are pp. vii-xviii.
"""
import html
import difflib
import re
import unicodedata
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text.md"
NOTES = ROOT / "proofreading" / "notes.md"
ITALICS = ROOT / "proofreading" / "italics.md"   # by scripts/find_italics.py, checked by eye
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
OUT = ROOT / "build" / "Mysticism.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/mysticism/1930"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.2", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/mysticism"


# ---------------------------------------------------------------------------------------------------------------
# Pages and sections
# ---------------------------------------------------------------------------------------------------------------

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii",
         "xviii", "xix", "xx"]


def page_label(pdf):
    if 9 <= pdf <= 20:
        return ROMAN[pdf - 3]
    if 23 <= pdf <= 526 or 531 <= pdf <= 541:
        return str(pdf - 22)
    return None


PARTS = {1: ("One", "The Mystic Fact", 23, 24), 2: ("Two", "The Mystic Way", 187, 188)}

# (first scan page, kind, part, chapter number, title)
SECTIONS = [
    (9, "preface", None, None, "Preface to the Twelfth Edition"),
    (14, "preface", None, None, "Preface to the First Edition"),
    (25, "chapter", 1, "I", "The Point of Departure"),
    (48, "chapter", 1, "II", "Mysticism and Vitalism"),
    (66, "chapter", 1, "III", "Mysticism and Psychology"),
    (92, "chapter", 1, "IV", "The Characteristics of Mysticism"),
    (117, "chapter", 1, "V", "Mysticism and Theology"),
    (147, "chapter", 1, "VI", "Mysticism and Symbolism"),
    (171, "chapter", 1, "VII", "Mysticism and Magic"),
    (189, "chapter", 2, "I", "Introductory"),
    (198, "chapter", 2, "II", "The Awakening of the Self"),
    (220, "chapter", 2, "III", "The Purification of the Self"),
    (254, "chapter", 2, "IV", "The Illumination of the Self"),
    (288, "chapter", 2, "V", "Voices and Visions"),
    (320, "chapter", 2, "VI", "Introversion. Part I: Recollection and Quiet"),
    (350, "chapter", 2, "VII", "Introversion. Part II: Contemplation"),
    (380, "chapter", 2, "VIII", "Ecstasy and Rapture"),
    (402, "chapter", 2, "IX", "The Dark Night of the Soul"),
    (435, "chapter", 2, "X", "The Unitive Life"),
    (466, "end", None, None, "Conclusion"),
    (475, "end", None, None, "Appendix"),
    (497, "end", None, None, "Bibliography"),
]
LAST_PAGE = {14: 18, 171: 186, 435: 465, 497: 526}       # where the next section does not start the next page
SUBTITLES = {475: "A Historical Sketch of European Mysticism from the Beginning of the Christian Era to the Death "
                  "of Blake"}

# running heads: the book's title and each chapter's
HEADS = {"MYSTICISM", "PREFACE", "PREFACE TO THE TWELFTH EDITION", "PREFACE TO THE FIRST EDITION", "CONTENTS",
         "INTROVERSION: CONTEMPLATION", "INTROVERSION: RECOLLECTION AND QUIET", "INTROVERSION CONTEMPLATION",
         "APPENDIX", "CONCLUSION", "BIBLIOGRAPHY", "INDEX"} | {s[4].upper() for s in SECTIONS}

VERSE_LINE = "\x0e"     # a line break inside a paragraph, put in by scripts/proofreading.py
MARK = re.compile(r"\s*\$ \^\{(\d+)\} \$")


def load():
    t = TEXT.read_text(encoding="utf-8")
    pages = page_text.load()          # pages the collector leaves alone (front matter, index): ScanRead's own
    pages.update({int(n): b for n, b in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n(?=<!-- Page|\Z)", t, re.S)})
    sup = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")
    for k in pages:                    # marks ScanRead set as superscript figures
        pages[k] = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹][⁰¹²³⁴⁵⁶⁷⁸⁹]*", lambda m: f" $ ^{{{m.group().translate(sup)}}} $", pages[k])
    notes = {}
    for n, b in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)(?=\n<!-- Page|\Z)", NOTES.read_text(encoding="utf-8"),
                           re.S):
        notes[int(n)] = [x.strip() for x in b.split("\n\n") if x.strip() and not x.startswith("<!--")]
    return pages, notes


def plain_head(x):
    """A paragraph as a running head would read: without #, folios and marks."""
    x = MARK.sub("", x).lstrip("#").strip()
    return re.sub(r"^(\d{1,3}|[ivxlc]+)\s+|\s+(\d{1,3}|[ivxlc]+)$", "", x).strip()


def is_folio(x):
    return bool(re.fullmatch(r"#*\s*(\d{1,3}|[ivxlc]{1,6}|(?=[\dIl]*\d)[\dIl]{2,3})\s*", x))


IT_OPEN, IT_CLOSE = "\x11", "\x12"   # italics, from proofreading/italics.md, until typeset() makes them <i>
ITALIC_SKIP = ("heading", "number")   # the edition styles these itself


def plain(s):
    """Text without the italic markers, for the rules that look at how a paragraph begins or ends."""
    return s.replace(IT_OPEN, "").replace(IT_CLOSE, "")


_italic_rows = None


def italic_rows():
    """{(scan page, where): [(occurrence, phrase)]}: the rows of proofreading/italics.md not marked drop."""
    global _italic_rows
    if _italic_rows is None:
        _italic_rows = {}
        if ITALICS.exists():
            for p, where, n, ph in re.findall(r"^\| (\d+) \| (text|note \S+|bib) \| (\d+) \| (.+?) \| (?:keep)? ?\|$",
                                              ITALICS.read_text(encoding="utf-8"), re.M):
                _italic_rows.setdefault((int(p), where), []).append((int(n), ph.replace("\\|", "|")))
    return _italic_rows


def phrase_rx(phrase):
    """A phrase of italics.md as it stands in the text: any spacing or verse line break between its words."""
    return re.compile(r"(?<!\w)" + r"[\s\x0e]+".join(map(re.escape, phrase.split())) + r"(?!\w)")


def italicise(text, p, where):
    """Set the listed phrases of scan page p (in its text, a note, or the bibliography) in italics."""
    spans = []
    for n, ph in italic_rows().get((p, where), []):
        found = list(phrase_rx(ph).finditer(text))
        if len(found) < n:
            sys.exit(f"italics.md: {ph!r} is in {where} of scan page {p} {len(found)} times, not {n} or more")
        a, b = found[n - 1].span()
        # an abbreviation keeps its full stop in the italics: "op. cit.", "J. G.", "seq."
        if text[b:b + 1] == "." and re.search(r"(?:^|[\s.])(?:[A-Za-zÀ-ÿ]{1,4}|[a-z]+\.[a-z]+)$", ph):
            b += 1
        spans.append((a, b))
    last = None
    for a, b in sorted(spans, reverse=True):
        if last is not None and b > last:
            continue
        text = text[:a] + IT_OPEN + text[a:b] + IT_CLOSE + text[b:]
        last = a
    return text


def italic_items(p, items):
    """A page's blocks (page_blocks) with their italics: the phrases are found in the text the blocks join to."""
    if not italic_rows().get((p, "text")):
        return items
    idx = [k for k, (kind, _, _) in enumerate(items) if kind not in ITALIC_SKIP]
    done = italicise("\x00".join(items[k][1] for k in idx), p, "text").split("\x00")
    items = list(items)
    for k, t in zip(idx, done):
        items[k] = (items[k][0], t, items[k][2])
    return items


def page_italic_text(p, items):
    """What italic_items() searches: find_italics.py aligns the scan's words with it."""
    return "\x00".join(x for kind, x, _ in items if kind not in ITALIC_SKIP)


def note_seq(s):
    """The notes set "seq." (and "et seq.") in italics throughout."""
    return re.sub(r"(?<![\w\x11])((?:et )?seq\.)", IT_OPEN + r"\1" + IT_CLOSE, s)


def balance_italics(s):
    """Italic markers paired: nested or stray ones dropped, one left open closed at the end."""
    out, depth = [], 0
    for ch in s:
        if ch == IT_OPEN:
            depth += 1
            if depth > 1:
                continue
        elif ch == IT_CLOSE:
            if depth == 0:
                continue
            depth -= 1
            if depth:
                continue
        out.append(ch)
    return "".join(out) + (IT_CLOSE if depth else "")


def clean_page(p, body):
    """The page's paragraphs, without the running head, folio and signature mark."""
    paras = [x.strip() for x in body.split("\n\n") if x.strip() and "<img" not in x and x.strip() != "---"]
    k = 0
    while k < min(3, len(paras)) and (is_folio(paras[k]) or plain_head(paras[k]) in HEADS
                                      or paras[k] in ("1910", "1930")):
        k += 1
    paras = paras[k:]
    if paras and "\n" in paras[0]:     # a running head ScanRead ran into the first paragraph's lines
        head, rest = paras[0].split("\n", 1)
        if plain_head(head) in HEADS:
            paras[0] = rest
    while paras and (is_folio(paras[-1]) or re.fullmatch(r"[A-Z]{1,2}", paras[-1])):
        paras.pop()
    return paras


# ---------------------------------------------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------------------------------------------

VOCAB = set()


def join_hyphen(left, right):
    """Join a word split at a page end: keep the hyphen only where the book uses the hyphenated form."""
    a = re.search(r"([A-Za-z]+)-$", left)
    b = re.match(r"(?:\x03[^\x04]*\x04)*([A-Za-z]+)", right)
    if a and b:
        whole, hyph = (a.group(1) + b.group(1)).lower(), (a.group(1) + "-" + b.group(1)).lower()
        if hyph in VOCAB and whole not in VOCAB:
            return left + right
    return left[:-1] + right


def double_quotes(s):
    """Curl the straight double quotes of one paragraph."""
    out, open_, i = [], False, 0
    for m in re.finditer(r' *["“”] *', s):
        before, after = s[:m.start()], s[m.end():m.end() + 1]
        spaced_before = m.group().startswith(" ") or not before or before[-1] in "(—[\x04‘"
        spaced_after = m.group().endswith(" ") or not after or after in ".,;:!?)]—\x03\x05\x06"
        if "“" in m.group() or "”" in m.group():
            opening = "“" in m.group()
        elif spaced_before and not spaced_after:
            opening = True
        elif spaced_after and not spaced_before:
            opening = False
        else:
            opening = not open_
        out.append(s[i:m.start()])
        if opening:
            out.append((" " if m.group().startswith(" ") and before else "") + "“")
        else:
            out.append("”" + (" " if m.group().endswith(" ") and after not in ",;:!?)]" else ""))
        open_, i = opening, m.end()
    out.append(s[i:])
    return "".join(out)


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def typeset(s, refs=None):
    """Escape, then set quotation marks, apostrophes, dashes and spacing; marks become note references."""
    s = balance_italics(html.unescape(s))
    s = MARK.sub(lambda m: f"\x05{m.group(1)}\x05", s)
    s = html.escape(s, quote=False)
    s = re.sub(r"\s+([:;!?])(?!\x05)", r"\1", s)
    s = re.sub(r"\s+,", ",", s)
    s = s.replace("--", "—")
    s = re.sub(r"\s*—\s*", "—", s)
    s = re.sub(r"\.\s?\.\s?\.", ". . .", s)
    s = s.replace("''", '"').replace("‘‘", "“").replace("’’", "”")
    s = double_quotes(s)
    s = re.sub(r"“\s+", "“", s)
    s = re.sub(r"(?<=[^\s])\s+”", "”", s)
    s = re.sub(r"(^|[\s(—\[“\x04\x11])'", lambda m: m.group(1) + "‘", s)
    s = s.replace("'", "’")
    s = re.sub(r"‘\s+", "‘", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    s = re.sub(r"\s*" + VERSE_LINE + r"\s*", "<br/>", s)
    s = re.sub(r"(\s*)\x12", lambda m: "</i>" + m.group(1), s.replace(IT_OPEN, "<i>"))
    s = s.replace("<i></i>", "")
    s = re.sub(r"\x03([^\x04]+)\x04", lambda m: pb(m.group(1)), s)
    if refs is not None:
        s = re.sub(r"\x05(\d+)\x05", lambda m: refs(int(m.group(1))), s)
    return re.sub(r"\x05(\d+)\x05", r"<sup>\1</sup>", s)


SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "nor", "of", "on", "or", "the",
               "to", "with"}


def title_case(s):
    words = s.lower().split(" ")
    out = []
    for k, w in enumerate(words):
        if k and w in SMALL_WORDS:
            out.append(w)
        else:
            out.append(re.sub(r"^([^a-z]*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), w))
    return " ".join(out)


def opening_caps(s):
    """The first word of a chapter, set in capitals: "THE most" -> "The most"."""
    m = re.match(r"((?:[A-Z][A-Z’']+\s)+)", s)
    if not m:
        m = re.match(r"([A-Z][A-Z’']+)(?=[\s,;:.—])", s)
    if not m:
        return s
    run = m.group(1)
    fixed = " ".join(w if w in ("I", "God") else w[0] + w[1:].lower() for w in run.split(" ") if w)
    return fixed + (" " if run.endswith(" ") else "") + s[m.end():]


# ---------------------------------------------------------------------------------------------------------------
# Blocks: paragraphs, verse and headings, from the pages of a section
# ---------------------------------------------------------------------------------------------------------------

class Block:
    def __init__(self, kind, text, pdf, cls=""):
        self.kind, self.text, self.pdf, self.cls = kind, text, pdf, cls
        self.lines = []          # verse: [(text, indent, new stanza)]


PARA_INDENT = 0.027       # a first line set in by more than this (share of the text width) begins a paragraph
VERSE_INDENT = 0.11       # a single line set in by more than this is verse
STANZA_GAP = 1.6          # a gap above a verse line of more than this many line pitches begins a stanza


def norm(s):
    return re.sub(r"[^a-z]", "", MARK.sub("", s).lower())


def printed_lines(p, q, x):
    """A verse paragraph cut where its printed lines end: ScanRead sometimes runs a poem's lines together.
    The cuts are found by counting letters, so a misread word or two does not matter."""
    x = re.sub(r"\s*\n\s*", VERSE_LINE, x.strip())
    if VERSE_LINE in x or len(q.lines) < 2:
        return x
    count = lambda s: len(re.findall(r"[^\W\d_]", MARK.sub("", re.sub("\x01\\d+\x01", "", s))))
    sizes = [count(layout.hocr()[p][i]["text"]) for i in q.lines]
    total = count(x)
    if not total or abs(sum(sizes) - total) > 0.08 * total:
        return x
    glued = re.sub(r"\s*\$ \^\{(\d+)\} \$", lambda m: "\x01" + m.group(1) + "\x01", x)   # a mark stays with its word
    words, out, line, seen, k = glued.split(), [], [], 0, 0
    goal = sizes[0]
    for w in words:
        line.append(w)
        seen += count(w)
        if seen >= goal - 1 and k < len(sizes) - 1:
            out.append(" ".join(line))
            line, k = [], k + 1
            goal += sizes[k]
    if line:
        out.append(" ".join(line))
    return re.sub("\x01(\\d+)\x01", r" $ ^{\1} $", VERSE_LINE.join(out))


def repeated(a, b):
    """Is a, give or take a misread letter, among the last words of b?"""
    tail = b[-len(a) - 30:]
    return any(difflib.SequenceMatcher(None, a, tail[i:i + len(a)]).ratio() > 0.85 for i in range(len(tail)))


def page_blocks(p, paras):
    """The page's paragraphs with their layout: [(kind, text, layout.Para)]."""
    # running heads ScanRead put in the middle of the page
    paras = [x for x in paras if not (x.startswith("#") and plain_head(x) in HEADS)]
    lay = layout.page_layout(p, [MARK.sub("", x) for x in paras])
    # fragments ScanRead repeated from the end of the paragraph before, matching no printed line
    keep = [k for k, (x, q) in enumerate(zip(paras, lay))
            if not (k and not q.lines and len(x) < 40 and repeated(norm(x), norm(paras[k - 1])))]
    paras, lay = [paras[k] for k in keep], [lay[k] for k in keep]
    tops = [q.top for q in lay if q.top is not None]
    out = []
    for x, q in zip(paras, lay):
        if x.startswith("#"):
            bare = x.lstrip("#").strip()
            if re.match(r"[“\"‘']", bare):
                out.append(("verse", bare, q))
            elif re.fullmatch(r"[IVX]{1,4}", bare):
                out.append(("number", bare, q))
            elif bare.startswith("("):
                out.append(("display", bare, q))
            else:
                out.append(("heading", bare, q))
        elif re.fullmatch(r"(AUDITION|VISION|AUTOMATIC SCRIPT|RECOLLECTION|QUIET|RAPTURE)", x):
            out.append(("heading", x, q))
        elif re.fullmatch(r"Op\. cit\., cap\. [ivxl]+\.", plain(x).strip()):
            out.append(("source", x, q))         # a quotation's source, set under it on the right (p. 209)
        elif VERSE_LINE in x or ("\n" in x.strip() and all(len(l) < 80 for l in x.strip().split("\n"))):
            out.append(("verse", x, q))      # ScanRead kept the printed lines
        elif q.lines and q.single and q.indent > VERSE_INDENT and len(x) < 90:
            out.append(("verse", x, q))
        elif q.lines and q.small and q.indent > 0.15 and q.gap > 0.1 and len(x) < 150:
            out.append(("verse", x, q))          # lines set centred, as Pascal's Memorial
        else:
            out.append(("para", x, q))
    # verse in the smaller type, set in less far (Blake, Browning): two or more such lines together
    near = [q.lines and q.single and q.small and q.indent > 0.052 and len(x) < 110 for _, x, q in out]
    for k in range(len(out)):
        if out[k][0] == "para" and near[k] and ((k and near[k - 1]) or (k + 1 < len(out) and near[k + 1])):
            out[k] = ("verse",) + out[k][1:]
    out = [(kind, printed_lines(p, q, x) if kind == "verse" else x, q) for kind, x, q in out]
    return out, (sorted(b - a for a, b in zip(tops, tops[1:]) if b > a) or [0.03])[len(tops) // 3 if tops else 0]


def section_blocks(first, last, pages, heading_drop=True):
    """The blocks of scan pages first..last; the headings at the top of the first page are left out."""
    blocks = []
    for p in range(first, last + 1):
        paras = clean_page(p, pages.get(p, ""))
        if p == first and heading_drop:
            while paras and (paras[0].startswith("#") or re.fullmatch(r"CHAPTER [IVX]+", paras[0])):
                paras.pop(0)
        if not paras:
            if page_label(p) and blocks and blocks[-1].kind == "verse":
                t, ind, st = blocks[-1].lines[-1]
                blocks[-1].lines[-1] = (t + f"\x03{page_label(p)}\x04", ind, st)
            elif page_label(p) and blocks:
                blocks[-1].text += f"\x03{page_label(p)}\x04"        # a blank page
            continue
        items, pitch = page_blocks(p, paras)
        items = italic_items(p, items)
        marker = f"\x03{page_label(p)}\x04" if page_label(p) else ""
        prev_top = None
        for k, (kind, x, q) in enumerate(items):
            last_b = blocks[-1] if blocks else None
            if kind == "verse":
                lines = x.split(VERSE_LINE)
                gap = q.top is not None and prev_top is not None and q.top - prev_top > STANZA_GAP * pitch
                if last_b and last_b.kind == "verse" and (k or True):
                    stanza = bool(gap)
                    last_b.lines.append((marker + lines[0], q.indent, stanza))
                else:
                    last_b = Block("verse", "", p)
                    last_b.lines.append((marker + lines[0], q.indent, False))
                    blocks.append(last_b)
                for l in lines[1:]:
                    last_b.lines.append((l, q.indent, False))
            elif kind == "para":
                bare, before = plain(x), plain(MARK.sub("", last_b.text)) if last_b else ""
                mid = last_b is not None and last_b.kind == "para" and (
                    re.match(r"[a-z]", bare) or not re.search(r"[.!?:”’\"'—]\s*$", before))
                cont = (last_b is not None and last_b.kind == "para" and q.lines
                        and (q.indent < PARA_INDENT or (k == 0 and mid and q.indent < 0.04))
                        and not re.match(r"\d+\. |\([a-z0-9]\) ", bare)
                        and not (re.match(r"[“\"‘']", bare) and not mid))   # a new speech after a full stop
                if last_b is not None and last_b.kind == "para" and k == 0 and not q.lines:
                    cont = not re.search(r"[.!?:”’\"]\s*$", before)
                if cont:
                    prev = last_b.text.rstrip()
                    if prev.endswith("-") and not prev.endswith("--") and re.match(r"[a-z]", bare):
                        last_b.text = join_hyphen(prev, marker + x)
                    else:
                        last_b.text = prev + " " + marker + x
                else:
                    flush = last_b is not None and last_b.kind == "verse" and q.lines and q.indent < PARA_INDENT
                    blocks.append(Block("para", marker + x, p, "cont" if flush else ""))
            else:
                blocks.append(Block(kind, marker + x, p))
            marker = ""
            if q.top is not None:
                prev_top = q.top
    return blocks


# ---------------------------------------------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------------------------------------------

def page_notes(notes):
    """{scan page: {n: text}}, with each page's "+" lines added to the last note of the page before."""
    out = {}
    for p in sorted(notes):
        out.setdefault(p, {})
        for x in notes[p]:
            if x.startswith("+ "):
                q = max((k for k in out if k < p and out[k]), default=None)
                if q is None:
                    sys.exit(f"notes.md: page {p} carries on a note, but no page before it has one")
                last = max(out[q])
                out[q][last] += " " + x[2:]
            else:
                m = re.match(r"(\d+) (.*)", x, re.S)
                out[p][int(m.group(1))] = m.group(2)
    return out


class Notes:
    """A section's notes, numbered in order through the section; refs() makes the references."""

    def __init__(self, notes):
        self.notes, self.used, self.page = notes, [], None

    def ref(self, n):
        p = self.page
        if n not in self.notes.get(p, {}):
            sys.exit(f"scan page {p}: reference {n} but no such note")
        if (p, n) in self.used:                  # the book refers to one note twice (p. 221)
            k = self.used.index((p, n)) + 1
            return (f'<a class="fn-ref" href="#note{k}" epub:type="noteref" role="doc-noteref">'
                    f'<sup>{k}</sup></a>')
        self.used.append((p, n))
        k = len(self.used)
        return (f'<a class="fn-ref" id="ref{k}" href="#note{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    def html(self, first, last):
        missing = [(p, n) for p in range(first, last + 1) for n in self.notes.get(p, {}) if (p, n) not in self.used]
        if missing:
            sys.exit(f"notes without a reference: {missing}")
        if not self.used:
            return ""
        asides = []
        for k, (p, n) in enumerate(self.used, 1):
            # a word ScanRead left broken at a line end ("dis- position")
            note = re.sub(r"\b([A-Za-z]+)- ([a-z]+)\b", lambda m: m.group(1) + m.group(2)
                          if (m.group(1) + m.group(2)).lower() in VOCAB else m.group(), self.notes[p][n])
            t = typeset(note)
            asides.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="note{k}"><p>'
                          f'<a class="fn-back" href="#ref{k}" title="Back to the text">{k}</a> {t} '
                          f'<span class="fn-page">(p. {page_label(p)})</span></p></aside>')
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(asides) + "</section>")


def render(blocks, notes, level=2):
    """XHTML for blocks; each mark becomes a reference to its note, numbered through the section."""
    out = []

    def ts(s, pdf):
        # a mark refers to a note of the page it stands on: follow the page markers through the text
        parts = re.split(r"(\x03[^\x04]+\x04)", s)
        page, done, links = pdf, [], []
        for part in parts:
            m = re.fullmatch(r"\x03([^\x04]+)\x04", part)
            if m:
                page = label_pdf(m.group(1))
                done.append(part)
                continue
            notes.page = page
            def link(mm):
                links.append(notes.ref(int(mm.group(1))))
                return f"\x06{len(links) - 1}\x07"
            done.append(re.sub(r"\s*\$ \^\{(\d+)\} \$", link, part))
        t = typeset("".join(done))
        return re.sub(r"\x06(\d+)\x07", lambda m: links[int(m.group(1))], t)

    first_para = True
    for b in blocks:
        if b.kind == "para":
            cls = b.cls
            text = b.text
            if first_para:
                text = re.sub(r"^((?:\x03[^\x04]*\x04)?)(.*)", lambda m: m.group(1) + opening_caps(m.group(2)), text,
                              flags=re.S)
                cls = "first"
            first_para = False
            out.append(f'<p{f" class=\"{cls}\"" if cls else ""}>{ts(text, b.pdf)}</p>')
        elif b.kind == "verse":
            base = min(i for _, i, _ in b.lines)
            rows = []
            page = b.pdf
            for k, (l, ind, stanza) in enumerate(b.lines):
                cls = ["line"] + (["indent"] if ind > base + 0.02 else []) + (["stanza"] if stanza and k else [])
                rows.append(f'<p class="{" ".join(cls)}">{ts(l, page)}</p>')
                for m in re.finditer(r"\x03([^\x04]+)\x04", l):   # the lines after a page break are that page's
                    page = label_pdf(m.group(1))
            out.append('<div class="poem">' + "".join(rows) + "</div>")
        elif b.kind == "number":
            out.append(f'<h{level + 1} class="section-number">{ts(b.text, b.pdf)}</h{level + 1}>')
            first_para = True
        elif b.kind == "source":
            out.append(f'<p class="quote-source">{ts(b.text, b.pdf)}</p>')
        elif b.kind == "display":
            out.append(f'<p class="display">{ts(b.text, b.pdf)}</p>')
        else:
            t = re.sub(r"^((?:\x03[^\x04]*\x04)?)(.*)", lambda m: m.group(1) + title_case(m.group(2)), b.text,
                       flags=re.S)
            t = re.sub(r"^((?:\x03[^\x04]*\x04)?)I\. ", r"\g<1>1. ", t)        # "I. Detachment": the figure 1
            out.append(f'<h{level + 1} class="subheading">{ts(t, b.pdf)}</h{level + 1}>')
            first_para = True
    return out


def label_pdf(label):
    if label in ROMAN:
        return ROMAN.index(label) + 3
    return int(label) + 22


# ---------------------------------------------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------------------------------------------

def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(h, kicker=None, level=1, marks=""):
    return (f'<div class="chapter-header">{marks}' + (f'<p class="chapter-kicker">{kicker}</p>' if kicker else "")
            + f'<h{level} class="chapter-title">{h}</h{level}>'
            + '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>')


class Section:
    def __init__(self, first, kind, part, number, title):
        self.first, self.kind, self.part, self.number, self.title = first, kind, part, number, title
        self.file = (f"part{part}-ch{number.lower()}.xhtml" if kind == "chapter"
                     else re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") + ".xhtml")
        self.start = page_label(first)


def chapter_doc(sec, last, pages, notes):
    marks = pb(page_label(sec.first)) if page_label(sec.first) else ""
    head = ""
    if sec.kind == "chapter":
        head = header(typeset(sec.title), f"Chapter {sec.number}", marks=marks)
    else:
        head = header(typeset(sec.title), marks=marks)
        if sec.first in SUBTITLES:
            head = head.replace('</h1>', f'</h1><p class="chapter-subtitle">{typeset(SUBTITLES[sec.first])}</p>')
    blocks = section_blocks(sec.first, last, pages)
    if blocks and pages.get(sec.first) and blocks[0].text.startswith(f"\x03{page_label(sec.first)}\x04"):
        blocks[0].text = blocks[0].text[len(f"\x03{page_label(sec.first)}\x04"):]
    elif blocks and blocks[0].kind == "verse":
        l0, i0, s0 = blocks[0].lines[0]
        blocks[0].lines[0] = (re.sub(r"^\x03[^\x04]*\x04", "", l0), i0, s0)
    summary = ""
    if sec.kind == "chapter" and blocks and blocks[0].kind == "para":
        summary = f'<p class="chapter-summary">{typeset(blocks.pop(0).text)}</p>'
    n = Notes(notes)
    body = render(blocks, n)
    return page_doc(sec.title, head + summary + "\n".join(body) + n.html(sec.first, last)), len(n.used)


EPIGRAPHS = {
    8: [("verse", "Lume è lassù, che visibile face\x0elo Creatore a quella creatura\x0eche solo in lui vedere ha la "
                  "sua pace."), ("source", "Par. xxx. 100"),
        ("text", None), ("source", "Ruysbroeck"), ("text", None), ("source", "Rudolph Eucken")],
    24: [("text", None), ("source", "Coventry Patmore, “The Rod, the Root, and the Flower”")],
    188: [("verse", None), ("source", "Blake, “Jerusalem.”")],
}


def epigraph_html(p, pages):
    """An epigraph page, as EPIGRAPHS sets it; None takes the text from the page, in order."""
    paras = [x for x in clean_page(p, pages[p]) if not x.startswith("#")]
    quotes = [x for x in paras if re.match(r"[“\"]", x)]
    verse_q = [x for x in paras if re.match(r"[“\"]", x) or (quotes and False)]
    rows = []
    for kind, t in EPIGRAPHS[p]:
        if t is None and kind == "text":
            t = quotes.pop(0)
        elif t is None:                          # verse: the quoted line and those after it, up to the source
            i = paras.index(quotes.pop(0))
            lines = [paras[i]]
            while i + 1 < len(paras) and not paras[i + 1].isupper() and not re.match(r"[A-Z]{3}", paras[i + 1]):
                i += 1
                lines.append(paras[i])
            t = VERSE_LINE.join(lines)
        rows.append(f'<p class="epigraph-attr">{typeset(t)}</p>' if kind == "source" else f"<p>{typeset(t)}</p>")
    return '<div class="epigraph">' + "".join(rows) + "</div>"


def part_doc(part, pages):
    num, title, tp, ep = PARTS[part]
    return page_doc(f"Part {num}: {title}",
                    f'<div class="part-header solo">{pb(page_label(tp))}<p class="part-number">Part {num}</p>'
                    f'<h1 class="part-title">{title}</h1></div>{pb(page_label(ep))}' + epigraph_html(ep, pages))


def title_page():
    return page_doc("Mysticism", f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">Twelfth Edition, 1930 · Anamnesis Edition</p>
  <h1 class="book-title">Mysticism</h1>
  <p class="book-subtitle">A Study in the Nature and Development of Man’s Spiritual Consciousness</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Evelyn Underhill</p>
  <p class="colophon-small">New York: E. P. Dutton and Company Inc. · Twelfth Edition, Revised, 1930</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def dedication_page(pages):
    return page_doc("Dedication", '<div class="dedication-page"><p class="centre">'
                    '<i>In honorem omnium animarum mysticarum</i></p></div>'
                    + '<div class="epigraph-page">' + epigraph_html(8, pages) + "</div>")


def contents_page(sections):
    rows = ['<ul class="toc-list">']
    part = None
    for s in sections:
        if s.part != part and s.part:
            num, title, tp, _ = PARTS[s.part]
            rows.append(f'</ul><h2 class="toc-group"><a href="part{s.part}.xhtml">Part {num}: {title}</a></h2>'
                        '<ul class="toc-list">')
        elif s.part != part:
            rows.append('</ul><ul class="toc-list">')
        part = s.part
        name = f"{s.number}. {typeset(s.title)}" if s.number else typeset(s.title)
        rows.append(f'<li><a href="{s.file}">{name}</a> <span class="toc-pg">p. {s.start}</span></li>')
    rows.append(f'<li><a href="index.xhtml">Index</a> <span class="toc-pg">p. {page_label(INDEX_FIRST)}</span></li>')
    rows.append('</ul><h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
                '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", header("Contents") + pb("xvii") + "\n".join(rows) + pb("xviii"))


def nav_doc(sections, page_targets):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="dedication.xhtml">Dedication</a></li>',
           '<li><a href="contents.xhtml">Contents</a></li>']
    i = 0
    while i < len(sections):
        s = sections[i]
        if s.part:
            group = [c for c in sections if c.part == s.part]
            num, title, _, _ = PARTS[s.part]
            toc.append(f'<li><a href="part{s.part}.xhtml">Part {num}: {title}</a><ol>'
                       + "".join(f'<li><a href="{c.file}">{c.number}. {typeset(c.title)}</a></li>' for c in group)
                       + "</ol></li>")
            i += len(group)
        else:
            toc.append(f'<li><a href="{s.file}">{typeset(s.title)}</a></li>')
            i += 1
    toc.append('<li><a href="index.xhtml">Index</a></li>')
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    first = next(s.file for s in sections if s.part)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="part1.xhtml">Part One</a></li>
<li><a epub:type="index" href="index.xhtml">Index</a></li>
</ol></nav>
</body>
</html>
"""


BIB_MD = ROOT / "proofreading" / "bibliography.md"   # by scripts/read_bibliography.py
BIB_FIRST, BIB_LAST = 497, 526
BIB_INTRO = (       # p. 475 above the first author, set as printed
    '<p class="bib-parts"><span class="bib-label">Parts.</span> I. The Works and Lives of the Mystics. '
    'II. General Works on Mysticism. III. Philosophy, Psychology, Theology. IV. Alchemy and Magic.</p>'
    '<h2 class="bib-part">Part I<br/><span class="bib-part-title">The Works and Lives of the Mystics</span></h2>'
    '<p class="bib-scheme">1. Texts. 2. Translations. 3. Biographies and Monographs.</p>'
    '<p class="bib-note"><span class="bib-label">Note.</span> For early lives and legends of all canonized and '
    'beatified Christian mystics, see <i>Acta Sanctorum Bollandiana</i>, Jan.–Oct. vi. Brussels, 1643–1794; '
    'Oct. vii.–Nov., Brussels and Paris, 1845–1910. (In progress.)</p>'
    '<p class="bib-note">See also <i>Dictionnaire de Théologie Catholique</i> for biographies, with '
    'bibliographical notes.</p>')


def bibliography_rows(italics=True):
    """The bibliography's entries, [(scan, kind, label, text, indent)], with the corrections of BIBLIOGRAPHY."""
    from proofreading import BIBLIOGRAPHY
    rows = [[int(p), k, lab, t, float(ind)] for p, k, lab, ind, t in
            re.findall(r"^(\d{3}) \| (\w+) \| ([^|]*?) ?\| ([-\d.]+) \| (.*)$", BIB_MD.read_text(encoding="utf-8"), re.M)]
    for scan, old, new in BIBLIOGRAPHY:
        hits = [r for r in rows if r[0] == scan and (old == r[3] if new is None else old in r[3])]
        if len(hits) != 1:
            sys.exit(f"proofreading.py BIBLIOGRAPHY: {old!r} is in {len(hits)} entries of page {scan}")
        r = hits[0]
        if new is None:
            rows.remove(r)
            continue
        if "|" in new:
            r[2], new = new.split("|", 1)
        r[3] = r[3].replace(old, new)
    if italics:
        for scan in sorted({r[0] for r in rows}):
            rs = [r for r in rows if r[0] == scan and r[1] in ("entry", "note")]
            if italic_rows().get((scan, "bib")):
                for r, t in zip(rs, italicise(bib_italic_text(rs), scan, "bib").split("\x00")):
                    r[3] = t
    return rows


def bib_italic_text(rs):
    """What italicise() searches on a page of the bibliography: its entries and notes."""
    return "\x00".join(r[3] for r in rs)


def name_case(name):
    """A name set in capitals, in upper and lower case: "ANGELA OF FOLIGNO" Angela of Foligno."""
    small = {"of", "the", "de", "dei", "da", "von", "à", "la", "le", "du", "van", "i"}
    out = []
    for k, w in enumerate(name.lower().split()):
        if k and w.strip(",.:;()") in small:
            out.append(w)
        else:
            out.append(re.sub(r"(^|[-(])(\w)", lambda m: m.group(1) + m.group(2).upper(), w))
    return re.sub(r"\b(L|D)’(\w)", lambda m: m.group(1).lower() + "’" + m.group(2).upper(), " ".join(out))


BIB_NAME_WORD = re.compile(r"(?:[A-ZÀ-Þ]\.|[A-ZÀ-Þ][a-zà-ÿ]+\.?|v\.|(?:de|of|da|von)\.?|Ven\.|St\.)$")


def bold_name(body):
    """Part II: the author's name, in bold as the book sets it: "Inge, W. R." "Devine, Rev. A." "Godfernaux." """
    if re.match(r"(Translation|Anon|The |A |An )", body):
        return body
    m = re.match(r"([^\s,.(]+(?: [^\s,.(]+){0,2})(\.|, | \()", body)
    if not m:
        return body
    if m.group(2) == ".":
        end = m.end()
    else:
        end = m.end() if m.group(2) == ", " else m.start(2)
        if m.group(2) == " (":
            close = body.find(").", end)
            if close < 0:
                return body
            return f"<b>{body[:close + 2]}</b>{body[close + 2:]}"
        words = body[end:].split(" ")
        took = 0
        for k, w in enumerate(words):
            if not BIB_NAME_WORD.match(w.rstrip(",")):
                break
            took = k + 1
            nxt = words[k + 1] if k + 1 < len(words) else ""
            if w.endswith(".") and w not in ("Ven.", "Rev.", "Mgr.") and not re.fullmatch(r"(?:[A-ZÀ-Þ]\.|v\.)", nxt):
                break
        if not took or not words[took - 1].endswith("."):
            return body
        end += len(" ".join(words[:took]))
    return f"<b>{body[:end]}</b>{body[end:]}".replace(" </b>", "</b> ")


def bibliography_doc(sec):
    """The bibliography: authors' headings, the entries under them with their labels, the notes; the four Parts."""
    out = [header(typeset(sec.title), marks=pb(page_label(BIB_FIRST))), BIB_INTRO]
    rows = bibliography_rows()
    started = False
    scan = BIB_FIRST
    inside = set()
    pending_title = None
    part = "I"
    for p, kind, label, t, indent in rows:
        if not started:                      # p. 475's head is BIB_INTRO
            if t.startswith("ANONYMOUS"):
                started = True
            else:
                continue
        marks = ""
        while scan < p:
            scan += 1
            if page_label(scan) and scan not in inside:
                marks += pb(page_label(scan))
        for q in map(int, re.findall(r"\{\{pb:(\d+)\}\}", t)):
            inside.add(q)                    # an entry that runs over the page: the page begins inside it
        t = re.sub(r"\{\{pb:(\d+)\}\}", lambda m: f"\x03{page_label(int(m.group(1)))}\x04", t)
        t = re.sub(r"^— ", "—— ", t)        # the rule for the same author again
        if kind == "title":
            if re.fullmatch(r"PART [IV]+", t):
                part = t.split()[1]
                pending_title = t.title().replace("Part Iv", "Part IV").replace("Part Iii", "Part III") \
                    .replace("Part Ii", "Part II")
                if marks:
                    out.append(f'<p class="idx-pb">{marks}</p>')
                continue
            out.append(f'<h2 class="bib-part">{marks}{pending_title or ""}<br/>'
                       f'<span class="bib-part-title">{typeset(title_case(t))}</span></h2>')
            pending_title = None
            continue
        if kind == "author":
            name = re.sub(r"(?<=[A-Za-zÀ-ÿ]{3})\.$", "", t)
            if name == name.upper():         # set in capitals: small capitals here
                out.append(f'<h3 class="bib-author">{marks}<span class="sc">{typeset(name_case(name))}</span></h3>')
            else:
                out.append(f'<h3 class="bib-author bib-author-plain">{marks}{typeset(name)}</h3>')
            continue
        if part == "II" and label:           # Part II sets "Translation." as text, not in a label column
            t, label = f"{label} {t}", ""
        lab = f'<span class="bib-label">{typeset(label)}</span> ' if label else ""
        cls = "bib-note" if kind == "note" else "bib-entry" + (" bib-labelled" if label else "")
        body = typeset(t)
        if part != "I" and kind == "entry":
            if indent > 0.05:
                cls += " bib-more"           # a work of the author above
            elif not label:
                body = bold_name(body)
        out.append(f'<p class="{cls}">{marks}{lab}{body}</p>')
    while scan < BIB_LAST:
        scan += 1
        if scan not in inside:
            out.append(f'<p class="idx-pb">{pb(page_label(scan))}</p>')
    return page_doc(sec.title, "\n".join(out))


INDEX_MD = ROOT / "proofreading" / "index.md"        # by scripts/read_index.py
INDEX_FIRST = 531


def index_lines():
    """The index's printed lines, [(scan, level, text)], with the corrections of INDEX in proofreading.py."""
    from proofreading import INDEX
    rows = [(int(p), int(l), t) for p, l, t in
            re.findall(r"^(\d{3}) \| (\d) \| (.*)$", INDEX_MD.read_text(encoding="utf-8"), re.M)]
    for scan, old, new in INDEX:
        hits = [i for i, r in enumerate(rows) if r[0] == scan and r[2] == old]
        if len(hits) != 1:
            sys.exit(f"proofreading.py INDEX: {old!r} is on page {scan} {len(hits)} times")
        i = hits[0]
        repl = []
        for part in ([] if new is None else new.split("\n")):
            m = re.match(r"(\d)\|(.*)", part)
            repl.append((scan, int(m.group(1)), m.group(2)) if m else (scan, rows[i][1], part))
        rows[i:i + 1] = repl
    return rows


def index_key(t):
    """What a "see" reference names: the heading up to its first comma, in plain letters only."""
    t = re.sub(r"<[^>]+>|\x03[^\x04]*\x04", "", t)
    t = unicodedata.normalize("NFD", re.split(r",|—| \(", t)[0].lower())
    return re.sub(r"[^a-z]", "", t)


def index_doc(page_file):
    """The book's index: its page numbers link to the pages, its "see" references to the entries they name."""
    entries = []                         # [level, text, scan, small capitals]
    for scan, level, t in index_lines():
        t = t.strip().lstrip("_ ")                         # specks before a line
        t = re.sub(r"(\d)\s*[;)](?=\s*\d|\s*$)", r"\1,", t)  # "99;" "337)": a comma misread
        t = re.sub(r"\s+;$", "", t)
        t = re.sub(r",(?=\d)", ", ", t)
        t = re.sub(r"(\d) (?=\d)", r"\1, ", t)                # a comma the reading lost
        t = re.sub(r",$", ",", t)
        if re.search(r"\(continued\)", t):
            continue                     # a heading repeated at the head of a column
        if level == 2 and entries:
            e = entries[-1]
            e[1] = join_hyphen(e[1], t) if e[1].endswith("-") and t[:1].islower() else e[1] + " " + t
            continue
        caps = level == 0 and bool(re.match(r"[‘“*]?[A-Z][A-Za-z]*[A-Z][A-Za-z]*\b", t)) and \
            sum(c.isupper() for c in re.match(r"\W*(\w+)", t).group(1)) >= 2
        if caps:                         # a letter's first entry, its first word in small capitals
            t = re.sub(r"^(\W*)(\w+)", lambda m: m.group(1) + m.group(2).capitalize(), t)
        entries.append([level, t, scan, caps])

    for e in entries:
        e[1] = re.sub(r",\s*$", "", e[1])

    def initial(t):
        return (re.findall(r"[A-Z]", re.sub(r"^(d’|de |l’)", "", t)) or [""])[0]

    mains = [(i, initial(e[1])) for i, e in enumerate(entries) if e[0] == 0]
    opens, current = set(), ""
    for k, (i, c) in enumerate(mains):
        if c > current and (entries[i][3] or all(c2 == c for _, c2 in mains[k + 1:k + 3])):
            opens.add(i)
            current = c
    keys = {}
    for i, e in enumerate(entries):
        if e[0] == 0:
            keys.setdefault(index_key(e[1]), f"ix{i}")

    linked = missing = 0

    def link(m):
        nonlocal linked, missing
        n = m.group(1)
        if n not in page_file:
            missing += 1
            return n
        linked += 1
        return f'<a class="idx-link" href="{page_file[n]}#p{n}">{n}</a>'

    def target(nm, where):
        """The entry a "see" names: its heading; or the one heading that begins with it, or shares its stem
        ("see Alchemy": Alchemists); of two, the one that names the referring entry ("Aquinas, see Thomas")."""
        k = index_key(nm)
        if not k:
            return None
        if k in keys:
            return keys[k]
        for near in ([v for h, v in keys.items() if h.startswith(k) or k.startswith(h) and len(h) > 3],
                     [v for h, v in keys.items() if len(k) >= 6 and h[:6] == k[:6]]):
            if len(near) > 1:
                near = [v for v in near if index_key(where) in index_key(entries[int(v[2:])][1]) +
                        re.sub(r"[^a-z]", "", entries[int(v[2:])][1].lower())]
            if len(near) == 1:
                return near[0]
        return None

    def see(m, where):
        out = []
        for nm in re.split(r"( and )", m.group(2)):
            t = target(nm, where) if nm != " and " else None
            out.append(f'<a class="xref" href="#{t}">{nm}</a>' if t else nm)
        return f"<i>{m.group(1)}</i> " + "".join(out)

    out = [header("Index"),
           '<p class="readers-note first">The book’s index. Tap a page number to go to that page, or a '
           '<i>see</i> reference to go to the entry.</p>']
    letters = [initial(entries[i][1]) for i in sorted(opens)]
    out.append('<p class="az-bar">' + " ".join(f'<a href="#idx-{c}">{c}</a>' for c in letters) + "</p>")
    scan = None
    for i, (level, t, p, _) in enumerate(entries):
        marks = ""
        while scan is None or scan < p:
            scan = INDEX_FIRST if scan is None else scan + 1
            marks += pb(page_label(scan))
        if i in opens:
            c = initial(t)
            out.append(f'<h2 class="idx-letter" id="idx-{c}">{c}</h2>')
        body = typeset(t)
        body = re.sub(r"(?<![\w.])(\d{1,3})(?![\w])", link, body)
        body = re.sub(r"\bseq\.", "<i>seq.</i>", body)
        body = re.sub(r"\b(see also|see)\b (.+)$", lambda m: see(m, t), body)
        anchor = f' id="ix{i}"' if level == 0 and keys.get(index_key(t)) == f"ix{i}" else ""
        out.append(f'<p class="idx-entry{" idx-sub" if level else ""}"{anchor}>{marks}{body}</p>')
    if missing:
        sys.exit(f"index: {missing} page numbers with no page")
    return page_doc("Index", "\n".join(out)), linked


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scan it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


ABOUT = ROOT / "proofreading" / "about.html"


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>Mysticism</dc:title>
<dc:creator>Evelyn Underhill</dc:creator>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1930</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>A Study in the Nature and Development of Man's Spiritual Consciousness. The twelfth edition, revised (1930), rebuilt from a scan of the Dutton printing, keeping its page numbers, with its footnotes linked.</dc:description>
<dc:source>https://archive.org/details/mysticism0000evel_s2q6</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes, and the printed page numbers.</meta>
<meta property="pageBreakSource">Mysticism, E. P. Dutton, New York, twelfth edition, 1930</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def with_dimensions(doc):
    """Give every image its width and height, which KOReader needs to lay out a page before the image loads."""
    def add(m):
        tag = m.group(0)
        src = re.search(r'src="images/([^"]+)"', tag)
        if " width=" in tag or not src:
            return tag
        name = src.group(1)
        with Image.open(COVER) as im:
            w, h = im.size
        return tag.replace("<img ", f'<img width="{w}" height="{h}" ', 1)
    return re.sub(r"<img [^>]*>", add, doc)


def main():
    pages, raw_notes = load()
    for t in pages.values():
        VOCAB.update(w.lower() for w in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*", t))
    notes = page_notes({p: [note_seq(italicise(x, p, "note " + x.split(" ", 1)[0])) for x in xs]
                        for p, xs in raw_notes.items()})
    sections = [Section(*s) for s in SECTIONS]
    starts = [s.first for s in sections]

    docs = {}
    if COVER.exists():
        docs["cover.xhtml"] = page_doc("Cover", '<div class="cover"><img src="images/cover.jpg" alt="Cover"/></div>')
    docs["title.xhtml"] = title_page()
    docs["dedication.xhtml"] = dedication_page(pages)
    docs["contents.xhtml"] = ""
    nnotes = 0
    for k, s in enumerate(sections):
        if s.part and (k == 0 or sections[k - 1].part != s.part):
            docs[f"part{s.part}.xhtml"] = part_doc(s.part, pages)
        last = LAST_PAGE.get(s.first, (starts[k + 1] - 1) if k + 1 < len(starts) else 526)
        if s.part == 1 and s.number == "VII":
            last = 186
        if s.title == "Bibliography":
            docs[s.file] = bibliography_doc(s)
            continue
        docs[s.file], n = chapter_doc(s, last, pages, notes)
        nnotes += n
    if sum(len(v) for v in notes.values()) != nnotes:
        sys.exit(f"{nnotes} notes referred to, but notes.md has {sum(len(v) for v in notes.values())}")
    page_file = {pid: f for f, x in docs.items() for pid in re.findall(r'<span class="pb" id="p([^"]+)"', x)}
    docs["index.xhtml"], nlinks = index_doc(page_file)
    docs["contents.xhtml"] = contents_page(sections)
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    order = {l: i for i, l in enumerate([*ROMAN, *map(str, range(1, 600))])}
    page_targets.sort(key=lambda t: order[t[0]])
    if len({l for l, _ in page_targets}) != len(page_targets):
        dup = sorted({l for l, _ in page_targets if sum(1 for m, _ in page_targets if m == l) > 1}, key=order.get)
        sys.exit(f"page markers in the book twice: {dup}")

    files = list(docs)
    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    docs = {f: with_dimensions(d) for f, d in docs.items()}
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(sections, page_targets), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        if COVER.exists():
            z.write(COVER, "OEBPS/images/cover.jpg", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(sections)} sections, "
          f"{nnotes} notes, {len(page_targets)} page markers, {nlinks} index links")


if __name__ == "__main__":
    main()
