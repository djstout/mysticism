#!/usr/bin/env python3
"""Every footnote of the book, page by page and numbered as printed: proofreading/notes.md.

    python3 scripts/collect_notes.py

The book numbers its notes from 1 on each page. A page's notes come from two places:

  - ScanRead.AI's text, where they stand at the foot of the page, often with a wrong mark ("a" for 2, "*", ":",
    none at all) and sometimes broken one printed line to a paragraph;
  - proofreading/restored-notes.md, the notes ScanRead left out, taken from the scan and checked by eye
    (scripts/restore_notes.py, scripts/note_fixes.py). Their numbers are right.

ScanRead's note paragraphs are found at the end of each page: those whose words are the words of the note area of
the printed page (the small type at its foot, as Apple Vision and the Internet Archive read it). A paragraph with a
note mark begins a note; one without carries on the note before (a line of verse, a broken line), or, at the top of
the notes, carries on the last note of the page before. ScanRead's notes then take the numbers the restored notes
leave free, in their order on the page. NOTES in scripts/proofreading.py settles what this gets wrong, and MARKS there places the marks it can't find.

Each page's notes are checked against the reference marks in its text; mismatches go to
proofreading/notes-check.md. The text of each page, without its notes and with the marks put in, goes to
proofreading/text.md, which the build (scripts/build_epub.py) reads with notes.md.
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_marks  # noqa: E402
import restore_notes as R  # noqa: E402
import text as page_text  # noqa: E402

ROOT = R.ROOT
OUT = ROOT / "proofreading" / "notes.md"
CHECK = ROOT / "proofreading" / "notes-check.md"
MARKS = ROOT / "proofreading" / "ref-marks.md"
TEXT = ROOT / "proofreading" / "text.md"
READINGS = ROOT / "proofreading" / "readings"
FIRST, LAST = 9, 526                 # the preface to the index (the index and the pages before have no notes)

SUP = {"¹": 1, "²": 2, "³": 3, "⁴": 4, "⁵": 5, "⁶": 6, "⁷": 7, "⁸": 8, "⁹": 9}
# a note's mark as ScanRead gives it: right, or one of its misreadings
MARK = re.compile(r"^(?:\$ \^\{(\w)\} \$|(\d{1,2})\.?(?=\s)|([¹²³⁴⁵⁶⁷⁸⁹])|[*•:;‹¡ıтзᵗ,=]|[aez](?= [“\"‘'A-Z(]))\s*")
# a reference mark in the text: "$ ^{2} $", "²", or a figure set close after a word or punctuation ("Athanasius.4")
REF = re.compile(r"\$ \^\{(\d)\} \$|([¹²³⁴⁵⁶⁷⁸⁹])|(?<=[a-z.,;:!?”’\"')\]])([1-9])(?![\d,.]?\d)(?=[\s.,;:—)”’]|$)")
WORD = re.compile(r"[a-z]{3,}")

from proofreading import BODY, MARKS as MARK_EDITS, NOTES as NOTE_EDITS  # noqa: E402


def words(s):
    return WORD.findall(s.translate(R.QUOTES).lower())


def contained(a, b):
    """The share of a's words that are among b's."""
    wa, wb = words(a), set(words(b))
    return sum(w in wb for w in wa) / len(wa) if wa else 0.0


def refs_of(text):
    out = []
    for m in REF.finditer(text):
        n = int(m.group(1) or SUP.get(m.group(2) or "", 0) or m.group(3))
        out.append(n)
    return out


def mark_of(p):
    m = MARK.match(p)
    if not m:
        return None, p
    n = m.group(1) or m.group(2) or m.group(3)
    num = SUP.get(n) if n in SUP else int(n) if n and n.isdigit() else 0
    return num, p[m.end():]


def is_verse(p):
    return len(p) < 70 and not re.search(r"\.\s*$", p) or len(p) < 45


def collect():
    ocr = page_text.load()
    rest = {}
    for n, body in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)(?=\n<!-- Page|\Z)", R.OUT.read_text(encoding="utf-8"), re.S):
        rest[int(n)] = [x.strip() for x in body.split("\n\n") if x.strip()]
    hocr = R.hocr_pages(R.HOCR)
    pages, body_texts = {}, {}
    for p in sorted(x for x in ocr if FIRST <= x <= LAST):
        paras = [x.strip() for x in re.split(r"\n\n|\n(?=\d{1,2} [“\"A-Z])", ocr[p]) if x.strip() and "<img" not in x]
        area = R.note_area(hocr[p])
        if len(area) > 0.6 * len(hocr[p]):
            area = []                            # the hOCR's sizes are off on this page
        note_text = " ".join(l["text"] for l in area)
        if area:
            v = R.vision_notes(p, area[0]["y0"] - 0.004) or []
            note_text += " " + " ".join(R.join(n) for n in v)
        # ScanRead's note paragraphs: a run at the end of the page whose words are the note area's
        k = len(paras)
        while k > 0:
            x = paras[k - 1]
            num, _ = mark_of(x)
            marked = bool(MARK.match(x)) and not x.startswith("#")
            nw = len(words(x))
            c = contained(x, note_text) if note_text.strip() else 0.0
            below = k < len(paras)               # a note is already taken below this one
            if refs_of(MARK.sub("", x, count=1)) and not marked:
                break                            # it has a reference mark: the text, not a note
            if note_text.strip() and nw >= 2 and c >= (0.5 if marked else 0.75):
                k -= 1
            elif nw < 2 and (marked or below) and (c >= 0.5 or nw == 0):
                k -= 1
            elif not note_text.strip() and marked and num and len(x) < 1500 and not re.match(r"\d\. [A-Z]", x):
                k -= 1                           # no note area found: a numbered paragraph at the foot
            else:
                break
        if not note_text.strip() and k == len(paras):
            # no note area found: the notes are the paragraphs from the first numbered one in the run of short,
            # unmarked paragraphs (or numbered ones) at the foot of the page
            j = len(paras)
            while j > 0 and (mark_of(paras[j - 1])[0] or len(paras[j - 1]) < 300 and not refs_of(paras[j - 1])
                             and not paras[j - 1].startswith("#")):
                j -= 1
            first = next((i for i in range(j, len(paras)) if mark_of(paras[i])[0]
                          and not re.match(r"\d\. [A-Z]", paras[i])), None)
            if first is not None:
                k = first
        for pg, last in BODY:                   # the text ends with this paragraph; the notes follow it
            if pg == p:
                k = next(i for i, x in enumerate(paras) if x.startswith(last)) + 1
        body, tail = paras[:k], paras[k:]
        # paragraphs of the body that are really notes' lines (ScanRead put a note above the last body paragraph)
        notes, cont = [], []
        for x in tail:
            num, text = mark_of(x)
            if MARK.match(x) and re.search(r"[A-Za-z0-9]", text):
                notes.append([num, [text]])
            elif notes:
                notes[-1][1].append(x)
            else:
                cont.append(x)
        # a note ScanRead gives twice (once garbled): keep the copy nearer the other readings
        k = 0
        while k + 1 < len(notes):
            a, b = " ".join(notes[k][1]), " ".join(notes[k + 1][1])
            if SequenceMatcher(None, " ".join(words(a)), " ".join(words(b))).ratio() > 0.6:
                worse = k if contained(a, note_text) < contained(b, note_text) else k + 1
                del notes[worse]
                continue
            k += 1
        pages[p] = (notes, cont, rest.get(p, []))
        body_texts[p] = "\n\n".join(body)
    return pages, body_texts


TOK = re.compile(r"[A-Za-z]+")
CLOSE = "[.,;:!?”’\"')\\]]*"
# what the other readings make of a superscript figure: the figure, or a misreading of it
MISREAD = set("123456789¹²³⁴⁵⁶⁷⁸⁹tıiIl:*•»›zS§°")


def qnorm(s):
    return re.sub(r"[“”\"‘’'`]", "'", s)


def candidates(p, text):
    """Places in ScanRead's text of page p where the Vision or Internet Archive reading has a superscript after a
    word (a figure, or a misreading of one) that ScanRead hasn't: {offset in text: readings that saw it}."""
    tw = [(m.group().lower(), m.end()) for m in TOK.finditer(text)]
    index = {}
    for k in range(len(tw) - 2):
        index.setdefault(tuple(w for w, _ in tw[k:k + 3]), []).append(k + 2)
    found = {}
    for kind in ("vision", "ia"):
        f = READINGS / kind / f"{p:03d}.txt"
        if not f.exists():
            continue
        flat = " ".join(f.read_text(encoding="utf-8").splitlines())
        flat = re.sub(r"(\w)- (\w)", r"\1\2", flat)
        rw = list(re.finditer(r"[A-Za-z]+", flat))
        for k in range(2, len(rw)):
            m = re.match(CLOSE + r"(\S)(?=\s|$)", flat[rw[k].end():])
            if not m or m.group(1) not in MISREAD:
                continue
            hits = index.get(tuple(w.group().lower() for w in rw[k - 2:k + 1]), [])
            if len(hits) != 1:
                continue
            end = tw[hits[0]][1]
            tail = re.match(r"\S*", text[end:]).group()
            if re.search(r"\$|[¹²³⁴⁵⁶⁷⁸⁹]|\d", tail) or text[end:].lstrip(" ,;:.").startswith("$ ^"):
                continue        # ScanRead has a mark here already
            seen, x = flat[rw[k].end():rw[k].end() + m.end() - 1], m.group(1)
            if not (x.isdigit() or x in SUP) and qnorm(seen) != qnorm(re.match(CLOSE, tail).group()):
                continue        # a misread sign counts only as one character more than ScanRead has
            if not (x.isdigit() or x in SUP) and seen.endswith(("’", "'")) and x.isalpha():
                continue        # a possessive: man’ s
            at = end + re.match(CLOSE, text[end:]).end()
            found.setdefault(at, set()).add(kind)
    return found


def image_candidates(p, text):
    """Places in the text where the page image has a superscript mark that ScanRead's text hasn't: {offset: strong}.
    A mark is strong where the Internet Archive's reading of the word shows something after it other than a
    quotation mark ("formed.’’!", "argument.t") or nothing at all ("thing."); where it shows only a quotation mark
    the mark may be that quotation mark."""
    tw = [(m.group().lower(), m.end()) for m in TOK.finditer(text)]
    found = {}
    for word, h, w, x, y, before in find_marks.find(p):
        ctx = [t.lower() for t in TOK.findall(re.sub(r"(?<=[A-Za-z])[^A-Za-z\s]+[A-Za-z]?$", "", before))][-3:]
        if len(ctx) < 2:
            continue
        hits = [k for k in range(len(tw) - len(ctx) + 1) if [t for t, _ in tw[k:k + len(ctx)]] == ctx]
        if len(hits) != 1:
            continue
        end = tw[hits[0] + len(ctx) - 1][1]
        tail = text[end:end + 12]
        if re.match(r"\S*(\$|[¹²³⁴⁵⁶⁷⁸⁹]|\d)", tail) or tail.lstrip(" ,;:.").startswith("$ ^"):
            continue
        after = re.sub(r"^[A-Za-z]+", "", word)
        found[end + re.match(CLOSE, text[end:]).end()] = not re.search(r"[’”'\"]$", after)
    return found


def place_marks(p, missing, text):
    """Put the missing marks into the text where the page image or the other readings show them: [(number,
    offset)]. A place takes a number only where the marks around it leave it one: the marks run 1, 2, 3 down the
    page."""
    have = [(m.start(), n) for m, n in ((m, int(m.group(1) or SUP.get(m.group(2) or "", 0) or m.group(3)))
                                        for m in REF.finditer(text))]
    image = image_candidates(p, text)
    text_c = candidates(p, text)
    places = sorted(image)
    for at, seen in text_c.items():             # the other readings: where both see it, or the image saw nothing
        if all(abs(at - x) > 3 for x in places) and (len(seen) == 2 or not image):
            places.append(at)
    places.sort()
    both = sorted(at for at, seen in text_c.items() if len(seen) == 2)
    strong = sorted(k for k, v in image.items() if v)
    for option in (strong, sorted(image), both, sorted(text_c), places):
        if len(option) == len(missing):
            placed = list(zip(option, missing))
            order = [n for _, n in sorted(have + placed)]
            if order == sorted(order):
                return [(n, at) for at, n in placed]
    places = strong or both
    out = []
    for at in places:
        lo = max([n for x, n in have if x < at], default=0)
        hi = min([n for x, n in have if x > at], default=99)
        free = [n for n in missing if lo < n < hi]
        same_slot = [x for x in places if max([n for y, n in have if y < x], default=0) == lo]
        if len(free) == 1 and len(same_slot) == 1:
            out.append((free[0], at))
    return out


def join_note(lines):
    out = lines[0].strip()
    for prev, x in zip(lines, lines[1:]):
        x = x.strip()
        if out.endswith("-"):
            out = out[:-1] + x
        elif is_verse(prev) and is_verse(x):
            out += "\x0e" + x            # a line break: verse
        else:
            out += " " + x
    return out


def main():
    pages, body = collect()
    out = ["<!-- generated by scripts/collect_notes.py: correct notes in scripts/proofreading.py -->", ""]
    text_out = ["<!-- generated by scripts/collect_notes.py: ScanRead.AI's text without its notes, with the marks it "
                "left out; correct it in scripts/proofreading.py -->", ""]
    check = ["# Footnotes to check", "",
             "Pages whose notes don't agree with the reference marks in their text. Look at the scan and correct "
             "NOTES, MARKS or PROOFREADING in scripts/proofreading.py.", ""]
    total = 0
    marks = []
    for p, (notes, cont, restored) in pages.items():
        final = {}
        plus = []
        for r in restored:
            if r.startswith("+ "):
                plus.append(r[2:])
                continue
            m = re.match(r"(\d+) (.*)", r, re.S)
            final[int(m.group(1))] = m.group(2)
        # more marks in the text than notes: ScanRead's unmarked paragraphs are notes it left unnumbered (a line
        # that looks like a reference before a line of verse), and an unmarked first one is note 1, not the end of
        # the last note of the page before
        want = len(set(refs_of(body[p]))) - len(final)
        if len(notes) + (1 if cont else 0) <= want and cont:
            notes.insert(0, [None, cont])
            cont = []
        for k in range(len(notes)):
            if len(notes) >= want:
                break
            num, lines = notes[k]
            split = [i for i, x in enumerate(lines) if i and not is_verse(x)]
            if split:
                i = split[0]
                notes[k:k + 1] = [[num, lines[:i]], [None, lines[i:]]]
        if cont and not plus:
            plus = [join_note(cont)]
        texts = []
        for num, lines in notes:
            text = join_note(lines)
            if not any(SequenceMatcher(None, t[:150], text[:150]).ratio() > 0.75 for t in final.values()):
                texts.append((num, text))      # not a note restored already
        total_n = len(final) + len(texts)
        free = [n for n in range(1, total_n + 1) if n not in final]
        # ScanRead's own number where it is one of the free ones and not used twice; the rest in order
        counts = {}
        for num, _ in texts:
            counts[num] = counts.get(num, 0) + 1
        given = [num if num in free and counts[num] == 1 else None for num, _ in texts]
        rest_free = [n for n in free if n not in given]
        for (num, text), g in zip(texts, given):
            final[g if g else rest_free.pop(0)] = text
        for pg, n, text in NOTE_EDITS:
            if pg == p and n == 0:               # the end of the last note of the page before
                plus = [text] if text else []
            elif pg == p:
                if text is None:
                    final.pop(n, None)
                else:
                    final[n] = text
        final = dict(sorted(final.items()))
        for pg, n, before in MARK_EDITS:
            if pg == p:
                if body[p].count(before) != 1:
                    sys.exit(f"MARK_EDITS: page {p}: {before!r} found {body[p].count(before)} times")
                at = body[p].index(before) + len(before)
                at += re.match(CLOSE, body[p][at:]).end()
                marks.append(f"{p}\t{n}\tby eye\t{body[p][max(0, at - 40):at]}")
                body[p] = body[p][:at] + f"$ ^{{{n}}} $" + body[p][at:]
        refs = refs_of(body[p])
        missing = sorted(set(final) - set(refs))
        for n, at in sorted(place_marks(p, missing, body[p]) if missing else [], key=lambda x: -x[1]):
            marks.append(f"{p}\t{n}\tfound\t{body[p][max(0, at - 40):at]}")
            body[p] = body[p][:at] + f"$ ^{{{n}}} $" + body[p][at:]
        refs = refs_of(body[p])
        problems = []
        if list(final) != list(range(1, len(final) + 1)):
            problems.append(f"notes numbered {list(final)}")
        if sorted(set(refs)) != list(final):
            problems.append(f"marks in the text {refs}, notes {list(final)}")
        if problems:
            check.append(f"- page {p} (p. {p - 22 if p > 22 else '?'}): " + "; ".join(problems))
        # every mark in one form, "$ ^{n} $", where the page has that note
        def one_form(m):
            n = int(m.group(1) or SUP.get(m.group(2) or "", 0) or m.group(3))
            return f" $ ^{{{n}}} $" if n in final else m.group()
        norm = REF.sub(one_form, body[p])
        text_out += [f"<!-- Page {p} -->", "", re.sub(r"\s+(?= \$ \^)", "", norm), ""]
        if final or plus:
            out += [f"<!-- Page {p} -->", ""]
            out += [f"+ {t}\n" for t in plus]
            out += [f"{n} {t}\n" for n, t in final.items()]
            total += len(final)
    OUT.write_text("\n".join(out), encoding="utf-8")
    TEXT.write_text("\n".join(text_out), encoding="utf-8")
    CHECK.write_text("\n".join(check) + "\n", encoding="utf-8")
    MARKS.write_text("# Reference marks ScanRead.AI left out of the text, found in the other readings\n"
                     "# scan page<TAB>mark<TAB>placed by eye (scripts/proofreading.py) or found<TAB>the text before it\n"
                     + "\n".join(marks) + "\n", encoding="utf-8")
    print(f"{total} notes on {sum(1 for v in pages.values() if v[0] or v[2])} pages; {len(check) - 4} pages to check "
          f"in {CHECK.relative_to(ROOT)}; {len(marks)} missing marks found in the other readings")


if __name__ == "__main__":
    main()
