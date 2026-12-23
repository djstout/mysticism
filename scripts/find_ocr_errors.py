#!/usr/bin/env python3
"""Compare the edition with two independent readings of the scan, word by word, and write proofreading/worklist.md.

    python3 scripts/find_ocr_errors.py

The edition's text comes from the built EPUB, so the worklist checks what readers get, after the build's own
changes. The readings are the Internet Archive's OCR and Apple Vision (proofreading/readings/, made by
read_scan.py). Each printed page of the edition is aligned with each reading; a word is listed when

  - both readings agree with each other and not with the edition ("Both readings disagree"), or
  - both readings have words at the same place that the edition lacks ("Missing from the edition"), or
  - neither reading has the edition's word ("Only in the edition").

Two OCRs rarely make the same mistake, so the first two kinds are usually the edition's mistakes. Settled cases go
into proofreading/book-errors.md as "Reading:" rows, with the page and the word, and are not listed again.
"""
import html
import unicodedata
import re
import sys
import zipfile
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_epub import page_label  # noqa: E402
import layout  # noqa: E402
MISPRINTS, KEEP_MISPRINTS = [], True


def two_columns(pdf):
    """The book is set in one column throughout."""
    return False

EPUB = ROOT / "build" / "Mysticism.epub"
READINGS = ROOT / "proofreading" / "readings"
OUT = ROOT / "proofreading" / "worklist.md"
SETTLED = ROOT / "proofreading" / "book-errors.md"


def norm_word(w):
    w = w.lower().replace("’", "'").replace("‘", "'")
    w = re.sub(r"^'+|'+$", "", w)
    return w


def tokens(text):
    """Words, case and punctuation ignored. Hyphens are dropped, so "enor-/mous" and "sought-for" compare equal
    whichever way a line end split them."""
    text = text.replace("′", "'").replace("″", "''")
    text = re.sub(r"-\s*\n\s*", "", text)          # line-end hyphens in the readings
    text = re.sub(r"(?<=\w)-(?=\w)", "", text)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))     # Brahmā
    text = text.replace("æ", "ae").replace("Æ", "Ae").replace("œ", "oe").replace("Œ", "Oe")      # anæsthesia
    return [norm_word(w) for w in re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*", text) if norm_word(w)]


# ---------------------------------------------------------------------------------------------------------------
# The edition, page by page
# ---------------------------------------------------------------------------------------------------------------

def edition_pages():
    z = zipfile.ZipFile(EPUB)
    opf = z.read("OEBPS/package.opf").decode()
    items = dict(re.findall(r'<item id="([^"]+)" href="([^"]+)"', opf))
    spine = [items[i] for i in re.findall(r'<itemref idref="([^"]+)"', opf)]
    pages, foot = defaultdict(str), defaultdict(str)
    last = None
    for f in spine:
        if f in ("about.xhtml", "nav.xhtml", "contents.xhtml", "cover.xhtml", "title.xhtml", "bibliography.xhtml", "index.xhtml"):
            continue                  # the edition's own pages
        x = z.read(f"OEBPS/{f}").decode()
        x = re.sub(r'<div class="(chapter|part)-header[^"]*">.*?</div>',
                   lambda m: "".join(re.findall(r'<span[^>]*class="pb"[^>]*></span>', m.group()))
                   + "\x11" + " ".join(re.findall(r'<h\d class="(?:part|chapter)-title">(.*?)</h\d>', m.group()))
                   + " " + " ".join(re.findall(r'<p class="chapter-dates">(.*?)</p>', m.group())) + "</p>\x12", x, flags=re.S)
        # a title whose page marker comes after it, in the first paragraph, is on that page
        x = re.sub(r'\x11([^\x12]*)\x12(\s*<p[^>]*>)(<span[^>]*class="pb"[^>]*></span>)', r"\2\3\1 ", x)
        x = x.replace("\x11", "").replace("\x12", "")
        x = re.sub(r'<p class="readers-note">.*?</p>', "", x, flags=re.S)
        x = re.sub(r'<p class="(readers-note|az-bar)[^"]*">.*?</p>', "", x, flags=re.S)
        x = re.sub(r'<span class="cited">.*?</span>', "", x, flags=re.S)
        x = re.sub(r'<h2 class="idx-letter"[^>]*>(<span class="pb"[^>]*></span>)*[^<]*</h2>',
                   lambda m: m.group(1) or "", x)
        # footnotes go back to the page they are printed on
        notes = re.findall(r'<aside class="footnote".*?</aside>', x, flags=re.S)
        x = re.sub(r'<section class="footnotes".*?</section>', "", x, flags=re.S)
        for n in notes:
            m = re.search(r'\(pp?\. ([^)–]+)(?:–[^)]+)?\)</span>', n)
            n = re.sub(r'<a class="fn-back"[^>]*>.*?</a>', "", n)
            foot[m.group(1)] += "\x1e" + re.sub(r"<[^>]+>", " ", n.replace(m.group(0), ""))
        x = re.sub(r'<a class="fn-ref"[^>]*>.*?</a>', "", x)
        x = x[x.find("<body"):]
        parts = re.split(r'<span class="pb" id="p([^"]+)"[^>]*></span>', x)
        parts = [None, last] + parts        # text before a file's first marker is on the page the last file ended on
        for k in range(1, len(parts), 2):
            if parts[k] is not None:
                pages[parts[k]] += "\n" + html.unescape(re.sub(r"<[^>]+>", " ",
                                                               re.sub(r"</(p|h\d|aside|div)>", "\x1e", parts[k + 1])))
        if len(parts) > 2:
            last = parts[-2]
    for label, t in foot.items():                     # footnotes are printed at the foot of the page
        pages[label] += "\n" + html.unescape(t)
    return pages


# ---------------------------------------------------------------------------------------------------------------
# The readings
# ---------------------------------------------------------------------------------------------------------------

# a running head: the page number and "Mysticism", or the chapter's title and the page number
HEAD = re.compile(r"^\s*[\d\]IlOoivxl]{0,5}\s*[A-Z][A-Za-z’'.,:;\- ]{2,50}?\s*[\d\]IlOoivxl]{0,5}\s*$|^\s*[\dixvl]{1,4}\s*$")
LIBRARY = re.compile(r"^\s*CHAPTER [IVXL]+\.?\s*$|^\s*PART [IVX]+\s*$", re.I)


def reading(kind, pdf):
    f = READINGS / kind / f"{pdf:03d}.txt"
    if not f.exists():
        return ""
    lines = f.read_text(encoding="utf-8").splitlines()
    out = []
    for i, l in enumerate(lines):
        s = l.strip()
        letters = re.sub(r"[^A-Za-z]", "", s)
        if i < 2 and HEAD.match(s) and len(s.split()) <= 7 and (re.search(r"\d", s) or "MYSTICISM" in s
                                                                  or i == 0 and len(lines) > 1 and HEAD.match(lines[1].strip())):
            continue                                  # running head and page number
        if LIBRARY.search(s) or re.fullmatch(r"(CHAPTER [IVXL]+|[*•%.\s]+)", s):
            continue                                  # the library's stamp, and the chapter number
        out.append(l)
    return "\n".join(out)


def align_columns(ed_text, rd):
    """A page set in two columns, which the readings take one column after the other: each paragraph of the edition
    is aligned with the whole reading on its own, and the reading's words count as missing only inside a paragraph."""
    mapped, inserted, base = [], defaultdict(list), 0
    for para in ed_text.split("\x1e"):
        ed = tokens(para)
        if not ed:
            continue
        # find where in the reading the paragraph is, then align it with that stretch alone
        blocks = [b for b in SequenceMatcher(None, ed, rd, autojunk=False).get_matching_blocks() if b.size >= 3]
        if blocks:
            lo, hi = max(0, blocks[0].b - blocks[0].a - 5), min(len(rd), blocks[-1].b + (len(ed) - blocks[-1].a) + 5)
            m, ins = align(ed, rd[lo:hi])
        else:
            m, ins = [""] * len(ed), {}
        # the reading's text before and after the paragraph is not missing from it
        for i, words in ins.items():
            if 0 < i < len(ed):
                inserted[base + i] += words
        mapped += m
        base += len(ed)
    return mapped, inserted


def align(ed, rd):
    """For each edition word: the reading's word at that place, or "" if the reading has none there. Also the words the reading has before each edition word that the edition lacks."""
    mapped = [None] * len(ed)
    inserted = defaultdict(list)
    for op, i1, i2, j1, j2 in SequenceMatcher(None, ed, rd, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                mapped[i1 + k] = rd[j1 + k]
        elif op == "replace" and "".join(ed[i1:i2]) == "".join(rd[j1:j2]):
            for k in range(i1, i2):                   # the same letters, split differently ("live—a" read "live-a")
                mapped[k] = ed[k]
        elif op == "delete" or op == "replace":
            # a stretch with more or fewer words than the reading has: not found there, and the reading's words
            # missing (a line read twice or dropped shows up only this way)
            for k in range(i1, i2):
                mapped[k] = ""
            inserted[i1] += rd[j1:j2] if op == "replace" else []
        elif op == "insert":
            inserted[i1] += rd[j1:j2]
    return mapped, inserted


# ---------------------------------------------------------------------------------------------------------------

def settled():
    """(page, word) pairs already checked: "Reading: word, p. N" rows in book-errors.md."""
    out = set()
    if SETTLED.exists():
        for word, page in re.findall(r"Reading: `?([^`,|]+?)`?, p\. ([0-9ivx]+)", SETTLED.read_text(encoding="utf-8")):
            out.add((page, norm_word(word.strip())))
    # the book's misprints the edition corrects: every word of the corrected form is settled on its page
    if not KEEP_MISPRINTS:
        for pdf, right, printed in MISPRINTS:
            for w in set(re.findall(r"[\w’']+", right)) - set(re.findall(r"[\w’']+", printed)):
                out.add((page_label(pdf), norm_word(w)))
    return out


OLDSTYLE = str.maketrans("ilo", "110")

# Footnotes that run on to the foot of the next page. The edition gives each note whole, on the page its marker is on,
# so the end of the note is "only in the edition" there and "missing" from the next page: long runs on these pages
# are not listed.
CONTINUED = {int(n) - 1 for n, body in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page|\Z)",
                                                   (ROOT / "proofreading" / "notes.md").read_text(encoding="utf-8"), re.S)
             if re.search(r"^\+ ", body, re.M)}      # read from notes.md: the pages whose last note runs on
# Tables and pictures, which the readings take column by column; checked by hand against the scan.
TABLES = set()
# Notes the readings garble line by line, which the edition has right: checked against the scan.
GARBLED = {270, 310}


def context(ed, i, n=5):
    return " ".join(ed[max(0, i - n):i]) + " **" + " ".join(ed[i:i + 1]) + "** " + " ".join(ed[i + 1:i + 1 + n])


def main():
    if not EPUB.exists():
        sys.exit("Build the EPUB first: python3 scripts/build_epub.py")
    pages = edition_pages()
    done = settled()
    disagree, missing, only = [], [], []
    moved = 0                       # words both readings have elsewhere on the page: text the columns put in another order
    for pdf in range(9, 497):     # the bibliography and the index were read from the scan's lines and checked there
        label = page_label(pdf)
        if label not in pages:
            continue
        ed = [w for para in pages[label].split("\x1e") for w in tokens(para)]
        a, b = tokens(reading("ia", pdf)), tokens(reading("vision", pdf))
        if not ed or not a or not b:
            continue
        if two_columns(pdf):
            ma, ia = align_columns(pages[label], a)
            mb, ib = align_columns(pages[label], b)
        else:
            ma, ia = align(ed, a)
            mb, ib = align(ed, b)
        where = f"p. {label} (scan {pdf})"
        grams = lambda ws: {tuple(ws[k:k + 4]) for k in range(len(ws) - 3)}
        ga, gb, ge = grams(a), grams(b), grams(ed)

        def elsewhere(ws, i, theirs):
            """Whether the four words around ws[i] stand together somewhere in each of `theirs`."""
            return any(all(tuple(ws[k:k + 4]) in g for g in theirs) for k in range(max(0, i - 3), i + 1)
                       if k + 4 <= len(ws))
        run = [0] * len(ed)                               # length of the run of words neither reading has
        for i in range(len(ed)):
            if ma[i] == "" and mb[i] == "":
                run[i] = run[i - 1] + 1 if i else 1
        for i in range(len(ed) - 2, -1, -1):
            if run[i] and run[i + 1]:
                run[i] = run[i + 1]
        for i, w in enumerate(ed):
            x, y = ma[i], mb[i]
            if (pdf in CONTINUED and run[i] >= 8) or pdf in TABLES or (pdf in GARBLED and run[i] >= 5):
                continue
            if (label, w) in done:
                continue
            if w.isdigit() and x and x.translate(OLDSTYLE) == w:
                continue                                  # the readings take old-style figures for letters (i2, ioi)
            if x and y and x == y and (x == w[1:] or x.replace("1", "l") == w or re.sub(r"^i(?=[xv])", "l", x) == w):
                continue                                  # a drop cap or a cropped first letter; "l." read "1."; "lxi" read "ixi"
            if x and y and x == y and x != w and not (x.startswith(w) and re.fullmatch(r"[0-9il]+", x[len(w):])):
                disagree.append((where, w, x, context(ed, i)))
            elif x == "" and y == "" and not w.isdigit() and w != "fig":    # captions: the readings garble "FIG."
                if elsewhere(ed, i, (ga, gb)):
                    moved += 1
                else:
                    only.append((where, w, context(ed, i)))
        for i in sorted(set(ia) & set(ib)):
            common = [w for w in ia[i] if w in ib[i] and not re.fullmatch(r"[0-9il]+|[a-z]", w)]   # single letters: labels in a figure
            if (pdf - 1 in CONTINUED and len(common) >= 8) or pdf in TABLES:
                continue
            if len(common) >= 4 and all(tuple(common[k:k + 4]) in ge for k in range(len(common) - 3)):
                moved += len(common)
                continue
            if common and not all((label, w) in done for w in common):
                missing.append((where, " ".join(common), context(ed, i) if i < len(ed) else "(end of page)"))

    lines = ["# Proofreading worklist", "",
             "Written by `scripts/find_ocr_errors.py`: the edition compared word by word with two other readings of "
             "the scan (the Internet Archive's OCR and Apple Vision). Check each against the scan. Fix the edition's "
             "mistakes in `PROOFREADING` in `scripts/proofreading.py`; record a reading that is right as printed in "
             "`proofreading/book-errors.md` as `Reading: word, p. N`.", "",
             f"- Both readings disagree with the edition: **{len(disagree)}**",
             f"- Missing from the edition: **{len(missing)}**",
             f"- Only in the edition: **{len(only)}**",
             f"- Words in another order (both readings have them elsewhere on the page; not listed): {moved}", ""]
    lines += [f"## Both readings disagree with the edition ({len(disagree)})", ""]
    lines += [f"- {p}: edition `{w}`, readings `{x}` — {c}" for p, w, x, c in disagree] or ["_None._"]
    lines += ["", f"## Missing from the edition ({len(missing)})", ""]
    lines += [f"- {p}: readings have `{w}` before — {c}" for p, w, c in missing] or ["_None._"]
    lines += ["", f"## Only in the edition ({len(only)})", ""]
    lines += [f"- {p}: `{w}` — {c}" for p, w, c in only] or ["_None._"]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(disagree)} disagreements, {len(missing)} missing, {len(only)} only in the edition")


if __name__ == "__main__":
    main()
