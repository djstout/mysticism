#!/usr/bin/env python3
"""Find the book's italics from the slant of each word on the scan, and write proofreading/italics.md.

    python3 scripts/find_italics.py

ScanRead's text has no italics. read_slant.py scores every word on the scan by how much it leans
(proofreading/readings/slant/). Here a word counts as italic when it scores high, or fairly high next to another
italic word; runs of italic words become phrases. Each phrase is found in the text the build sets for its page, by
aligning the scan's words with it: the page's paragraphs (build_epub.page_italic_text), each of its notes as
proofreading/notes.md has them, or its bibliography entries. It is written to proofreading/italics.md as

    | scan page | where | occurrence | phrase | |

where is `text`, `note N` (`note +` for the end of a note carried over from the page before) or `bib`. The build
sets the occurrence-th match of the phrase there in italics. The list is generated, but it is also a proofreading
file: mark a wrong row `drop` in its last column, and add a missed one marked `keep`. A rerun remembers both; the
build skips `drop` rows. Words the text has in capitals are never italic: they are small capitals, which lean a
little too.
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_epub as B  # noqa: E402

SLANT = ROOT / "proofreading" / "readings" / "slant"
OUT = ROOT / "proofreading" / "italics.md"

HIGH = float(sys.argv[1]) if len(sys.argv) > 1 else 1.06   # italic on its own (words of three letters or more)
LOW = float(sys.argv[2]) if len(sys.argv) > 2 else 1.02    # italic next to an italic word in the same sentence
WORD = re.compile(r"[A-Za-zÀ-ÿŒœÆæ0-9]+")
FIRST, LAST = 9, 526          # the prefaces to the end of the bibliography; the index has only "seq."


def read_slant(pdf):
    """[(score or None, line, word)] in reading order."""
    f = SLANT / f"{pdf:03d}.txt"
    if not f.exists():
        return []
    out = []
    for row in filter(None, f.read_text(encoding="utf-8").splitlines()):
        sc, line, word = row.split("\t", 2)
        out.append((None if sc == "-" else float(sc), int(line), word))
    return out


def italic_flags(words):
    """Which words are italic: high scorers, then spread to fairly high neighbours until nothing changes."""
    n = len(words)
    letters = [len(re.sub(r"[^A-Za-zÀ-ÿ]", "", w)) for _, _, w in words]
    flag = [sc is not None and sc >= HIGH and letters[i] >= 3 for i, (sc, _, _) in enumerate(words)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            sc = words[i][0]
            if flag[i] or sc is None or sc < LOW or not letters[i]:
                continue
            ends = lambda k: re.search(r"[?!:;]\W*$", words[k][2]) or (   # a sentence (or clause) ends after word k:
                re.search(r"\.\W*$", words[k][2]) and letters[k] > 3)          # not an abbreviation ("op. cit.")
            if (i > 0 and flag[i - 1] and not ends(i - 1)) or (i + 1 < n and flag[i + 1] and not ends(i)):
                flag[i] = changed = True
    # a single short italic word on its own is more often noise than emphasis
    for i in range(n):
        if flag[i] and letters[i] < 4 and not ((i > 0 and flag[i - 1]) or (i + 1 < n and flag[i + 1])):
            if words[i][0] < 1.2:
                flag[i] = False
    return flag


def marked_rows(mark):
    """Rows marked by hand: `keep` (added, or checked) and `drop` (wrong), remembered by a rerun."""
    if not OUT.exists():
        return []
    return [(int(p), w, int(n), ph) for p, w, n, ph in
            re.findall(rf"^\| (\d+) \| (text|note \S+|bib) \| (\d+) \| (.+?) \| {mark} \|$",
                       OUT.read_text(encoding="utf-8"), re.M)]


def sources_of(p, pages, raw_notes, bib):
    """[(where, text)]: what the build searches for the italics of scan page p."""
    out = []
    if p in bib:
        return [("bib", B.bib_italic_text(bib[p]))]
    paras = B.clean_page(p, pages.get(p, ""))
    if paras:
        items, _ = B.page_blocks(p, paras)
        out.append(("text", B.page_italic_text(p, items)))
    for x in raw_notes.get(p, []):
        out.append(("note " + x.split(" ", 1)[0], x))
    return out


def main():
    pages, raw_notes = B.load()
    bib = {}
    for r in B.bibliography_rows(italics=False):
        if r[1] in ("entry", "note"):
            bib.setdefault(r[0], []).append(r)
    rows, unplaced, scored = [], 0, 0
    for pdf in range(FIRST, LAST + 1):
        words = read_slant(pdf)
        if not words:
            continue
        scored += 1
        flags = italic_flags(words)
        scan_tok, scan_it = [], []
        for (sc, line, w), f in zip(words, flags):
            for t in WORD.findall(w):
                scan_tok.append(t.lower())
                scan_it.append(f)
        srcs = sources_of(pdf, pages, raw_notes, bib)
        # one text for the alignment: the sources, each remembered by where it starts
        full, starts = "", []
        for where, t in srcs:
            starts.append((len(full), where))
            full += t + "\n\n"
        marks = [m.span() for m in B.MARK.finditer(full)]
        heads = [(a, a + len(where.split()[1])) for a, where in starts if where.startswith("note")]
        ocr, caps = [], []
        for m in WORD.finditer(full):
            if any(a <= m.start() < b for a, b in marks + heads):     # reference marks and note numbers
                continue
            ocr.append((m.group().lower(), m.start(), m.end()))
            caps.append(len(m.group()) > 1 and m.group().isupper())
        it = [False] * len(ocr)
        sm = SequenceMatcher(None, [t for t, _, _ in ocr], scan_tok, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
                for k in range(i2 - i1):
                    it[i1 + k] = scan_it[j1 + k] and not caps[i1 + k]
            elif op == "replace" and i2 - i1 <= 3 and j2 - j1 <= 3 and all(scan_it[j1:j2]):
                for k in range(i1, i2):     # words split or run together differently ("intellect- ual")
                    it[k] = not caps[k]
        # runs of italic words, never across a paragraph, a note or a source
        k = 0
        while k < len(ocr):
            if not it[k]:
                k += 1
                continue
            j = k
            while j + 1 < len(ocr) and it[j + 1] and not re.search(r"\n\n|\x00", full[ocr[j][2]:ocr[j + 1][1]]):
                j += 1
            start, end = ocr[k][1], ocr[j][2]
            while start > 0 and re.match(r"\w", full[start - 1]):
                start -= 1
            while end < len(full) and re.match(r"\w", full[end]):
                end += 1
            k = j + 1
            base, where = max((a, w) for a, w in starts if a <= start)
            src = dict((w, t) for w, t in srcs)[where]
            phrase = full[start:end]
            if re.search(r"[<>|\x01-\x08\x0b-\x1f]", phrase.replace("\x0e", " ")):
                unplaced += 1
                continue
            phrase = " ".join(phrase.replace("\x0e", " ").split())
            n = len(B.phrase_rx(phrase).findall(src[:start - base])) + 1
            rows.append((pdf, where, n, phrase))
    keep, drop = marked_rows("keep"), marked_rows("drop")
    rows = sorted(set(rows) | set(keep) | set(drop), key=lambda r: (r[0], r[1] != "text", r[1], r[2], r[3]))
    keepset, dropset = set(keep), set(drop)
    lines = ["# Italics", "",
             "Written by `scripts/find_italics.py` from the slant of each word on the scan (`scripts/read_slant.py`). "
             "The build sets each phrase in italics: the given occurrence of it in that place (`text`, a note, or "
             "the bibliography) of that scan page. Mark a wrong row `drop` in the last column, and add a missed one "
             "marked `keep`: a rerun remembers both.", "",
             f"{len(rows)} phrases (scores: italic at {HIGH}, next to italic at {LOW}).", "",
             "| scan page | where | occurrence | phrase | |", "| --- | --- | --- | --- | --- |"]
    for p, w, n, ph in rows:
        mark = "keep" if (p, w, n, ph) in keepset else "drop" if (p, w, n, ph) in dropset else ""
        lines.append(f"| {p} | {w} | {n} | {ph} | {mark} |".replace(" |  |", " | |"))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(rows)} italic phrases from {scored} scored pages "
          f"({unplaced} runs crossing markup skipped)")


if __name__ == "__main__":
    main()
