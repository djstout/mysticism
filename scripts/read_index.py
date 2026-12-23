"""Read the book's index (scans 531-541) from the scan's line geometry, into proofreading/index.md.

ScanRead lost the index's indents and split or joined its lines. The Internet Archive's hOCR keeps every printed
line and where it starts, which gives its level: a main entry at the column's edge, a sub-entry set in one em, a line
run over from the one before set in two. The page is a little skewed, so the column's edge is measured along its
height. The page numbers are then compared with ScanRead's reading of the same page: where they differ, both are
listed in proofreading/index-check.md, to be settled on the scan.

Run: python3 scripts/read_index.py
"""
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "proofreading" / "index.md"
CHECK = ROOT / "proofreading" / "index-check.md"
FIRST, LAST = 531, 541
EM = 0.0245            # the step of one indent, as a fraction of the page width


def left(r):
    """The leftmost position that at least three lines share: a single line read too far left is not the edge."""
    for x in r:
        if sum(1 for y in r if x <= y <= x + EM / 3) >= 3:
            return x
    return r[0]


def column_edge(lines):
    """The column's left edge at each height. The page's skew is the slope of x against y within each level (main
    entries, sub-entries, run-over lines), pooled; the edge is where three or more lines start furthest left."""
    k = 0.0
    for _ in range(4):
        base = left(sorted(l["x0"] - k * l["y0"] for l in lines))
        groups = {}
        for l in lines:
            lv = min(2, max(0, round((l["x0"] - k * l["y0"] - base) / EM)))
            groups.setdefault(lv, []).append((l["y0"], l["x0"]))
        num = den = 0.0
        for pts in groups.values():
            if len(pts) < 3:
                continue
            my = sum(y for y, _ in pts) / len(pts)
            mx = sum(x for _, x in pts) / len(pts)
            num += sum((y - my) * (x - mx) for y, x in pts)
            den += sum((y - my) ** 2 for y, _ in pts)
        k = num / den if den else 0.0
    base = left(sorted(l["x0"] - k * l["y0"] for l in lines))
    return lambda y: base + k * y


def merge_fragments(cl):
    """A figure the hOCR split off the end of its line ("38" + "6"): put it back."""
    out = []
    for l in cl:
        t = l["text"].strip()
        if re.fullmatch(r"\d{1,2},?", t) and out:
            prev = min(out[-3:], key=lambda o: abs(o["y0"] - l["y0"]))
            if abs(prev["y0"] - l["y0"]) < 0.02 and re.search(r"\d$", prev["text"].strip()):
                prev["text"] = prev["text"].rstrip() + t
                continue
        out.append(dict(l))
    return out


def clean(t):
    t = re.sub(r"(?<![A-Za-z])[sS5$]?[eéè€c]{1,2}[qg94][qg]?(?![A-Za-z])\.?", "seq.", t)     # "seq." misread
    t = re.sub(r"(?<=, )(ror|IoI|Io0I|I1or|Io1)(?=[,\s]|$)", "101", t)
    t = re.sub(r"(?<=, )%(?=\d\d,)", "1", t)
    # letters Vision reads for figures, inside a number
    t = re.sub(r"(?<![A-Za-z])[0-9IOlıбІgo]{1,3}(?=[,.;\s]|$)",
               lambda m: m.group().translate(str.maketrans("IOlıбІgo", "10116190"))
               if re.search(r"\d", m.group()) and not re.fullmatch(r"[a-z]+", m.group()) else m.group(), t)
    t = t.replace("seq..", "seq.")
    # figures read as letters: "IOI", "I9I", "9I", "Q2"
    t = re.sub(r"(?:(?<=^)|(?<=, )|(?<=,)|(?<=\()|(?<=_))[0-9IOlQ]{1,3}(?=[,.;\s)]|$| seq)",
               lambda m: m.group().translate(str.maketrans("IOlQ", "1019"))
               if re.search(r"\d", m.group()) or len(m.group()) > 1 else m.group(), t)
    t = re.sub(r"(?<=\d)[»¢]", ",", t)
    t = re.sub(r"(?<=, )_(?=\d)", "", t)
    t = re.sub(r"^_(?=\d)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


WORD = re.compile(r"[A-Za-zÀ-ÿ]{3,}")
VOCAB = None
MENDED = []


def mend_words(t, vt):
    """A word of the hOCR's the book never uses, where Vision read a like word that it does: Vision's."""
    global VOCAB
    if VOCAB is None:
        VOCAB = set(w.lower() for w in WORD.findall((ROOT / "proofreading" / "text.md").read_text(encoding="utf-8")))
    alts = [w for w in WORD.findall(vt) if w.lower() in VOCAB]

    def fix(m):
        w = m.group()
        if w.lower() in VOCAB or w.lower() == "seq":
            return w
        best = max(alts, key=lambda a: difflib.SequenceMatcher(None, w.lower(), a.lower()).ratio(), default=None)
        if best and difflib.SequenceMatcher(None, w.lower(), best.lower()).ratio() >= 0.6:
            new = best if not w.isupper() and not best.isupper() else best
            if w[:1].isupper() and not w.isupper():          # keep the hOCR's case: small capitals read as capitals
                new = best[:1].upper() + best[1:].lower() if best.isupper() else best
            MENDED.append((w, new))
            return new
        return w
    return WORD.sub(fix, t)


def vision_lines(p):
    rows = []
    for row in (ROOT / "proofreading" / "readings" / "vision-boxes" / f"{p}.tsv").read_text().splitlines():
        box, _, t = row.partition("\t")
        x0, y0, x1, y1 = map(float, box.split())
        rows.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "text": t})
    return rows


def twin(l, others):
    """The Vision line printed at the same place as the hOCR line l."""
    best, score = None, 0
    for o in others:
        if abs(o["x0"] - l["x0"]) > 0.03:
            continue
        ov = min(o["y1"], l["y1"]) - max(o["y0"], l["y0"])
        if ov > score:
            best, score = o, ov
    return best


NUM = re.compile(r"(?<![\w.])(\d{1,3})(?![\w])")


def nums(t):
    return NUM.findall(t)


def is_sub(a, b):
    """Is the list a a run of b?"""
    return any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1)) if a else True


def read():
    """[(scan, level, text, note)] in reading order; level 0 main, 1 sub-entry, 2 run over from the line before.
    note is empty where the readings agree on the line's figures, otherwise what is in doubt."""
    out = []
    pages = page_text.load()
    for p in range(FIRST, LAST + 1):
        lines = [l for l in layout.hocr()[p] if l["text"].strip()]
        vis = vision_lines(p)
        sr = [clean(x) for x in re.sub(r"<!--.*?-->", "", pages.get(p, "")).split("\n")]
        sr_nums = nums(" , ".join(sr))
        for col in (0, 1):
            cl = sorted((l for l in lines if (l["x0"] > 0.4) == bool(col)), key=lambda l: l["y0"])
            cl = [l for l in cl if l["y0"] > 0.06 and not re.fullmatch(r"\W*|INDEX", l["text"].strip())]  # folio
            for l in cl:
                l["text"] = re.sub(r"\s+MYSTICISM\s*$", "", l["text"])   # the signature line at a page's foot
            cl = merge_fragments(cl)
            if not cl:
                continue
            edge = column_edge(cl)
            for l in cl:
                d = (l["x0"] - edge(l["y0"])) / EM
                level = 0 if d < 0.5 else 1 if d < 1.5 else 2
                t = clean(l["text"])
                v = twin(l, vis)
                vt = clean(v["text"]) if v else ""
                note = ""
                if nums(t) != nums(vt):
                    a, b = is_sub(nums(t), sr_nums), is_sub(nums(vt), sr_nums)
                    if b and not a and v:
                        t = vt if len(re.sub(r"\W", "", vt)) >= len(re.sub(r"\W", "", t)) - 2 else t
                        if nums(t) != nums(vt):
                            note = f"Vision and ScanRead: {vt}"
                    elif a and is_sub(nums(vt), nums(t)):
                        pass                             # Vision read only part of the line
                    elif not (a and not b):
                        note = f"Vision: {vt}"
                t = mend_words(t, vt)
                out.append((p, level, t, note, l))
    return out


def flag_order(entries):
    """Figures that go backwards within an entry, or past the last page: a misreading or a misprint."""
    out = list(entries)
    start = 0
    for k in range(len(out) + 1):
        if k == len(out) or out[k][1] < 2:
            seq = [(int(n), j) for j in range(start, k) for n in nums(out[j][2])]
            for (a, _), (b, j) in zip(seq, seq[1:]):
                if b <= a or b > 504:
                    p, lv, t, note, l = out[j]
                    out[j] = (p, lv, t, (note + "; " if note else "") + f"order {a} then {b}", l)
            for j in range(start, k):
                if any(int(n) > 504 or int(n) == 0 for n in nums(out[j][2])) and "order" not in out[j][3]:
                    p, lv, t, note, l = out[j]
                    out[j] = (p, lv, t, (note + "; " if note else "") + "past the last page", l)
            start = k
    return out


def flag_levels(entries):
    """Lines whose level does not suit their text, and words the hOCR and Vision read differently."""
    out = []
    for p, lv, t, note, l in entries:
        why = []
        figures_only = re.fullmatch(r"[\d\s,.;]*(seq\.)?[\d\s,.;]*(seq\.)?[\d\s,.;]*", t)
        if lv == 2 and re.match(r"[A-Za-z“\"]", t) and not t.startswith("seq"):
            why.append("run-over line starting with a word")
        if lv < 2 and figures_only:
            why.append("entry of figures only")
        if lv == 0 and re.match(r"[a-z]", t):
            why.append("main entry in lower case")
        out.append((p, lv, t, "; ".join(filter(None, [note] + why)), l))
    return out


def main():
    entries = flag_order(read())
    with OUT.open("w", encoding="utf-8") as f:
        f.write("# The index, as printed (scan page | level | text)\n\n"
                "Level 0 is a main entry, 1 a sub-entry, 2 a line run over from the line before. Made by\n"
                "scripts/read_index.py; corrections go in INDEX in scripts/proofreading.py.\n\n")
        for p, level, t, _, _ in entries:
            f.write(f"{p} | {level} | {t}\n")
    entries = flag_levels(entries)
    doubt = [(p, t, note, l) for p, _, t, note, l in entries if note]
    with CHECK.open("w", encoding="utf-8") as f:
        f.write("# Index lines in doubt (scan | text | why), to settle on the scan\n\n")
        for p, t, note, l in doubt:
            f.write(f"{p} | {t} | {note}\n")
    levels = [sum(1 for e in entries if e[1] == k) for k in range(3)]
    print("mended:", ", ".join(f"{a}>{b}" for a, b in MENDED))
    print(f"{len(entries)} lines ({levels[0]} main, {levels[1]} sub, {levels[2]} run over); "
          f"{len(doubt)} in doubt, in {CHECK.relative_to(ROOT)}")
    return entries, doubt


def sheet(rows, path):
    """Crops of the scan at the lines in doubt, each with the line as read, to settle by eye."""
    import io
    import zipfile
    from PIL import Image, ImageDraw
    z = zipfile.ZipFile(ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - page images.zip")
    names = sorted(n for n in z.namelist() if n.endswith(".jp2"))
    pics = {}
    tiles = []
    for p, t, note, l in rows:
        if p not in pics:
            pics[p] = Image.open(io.BytesIO(z.read(names[p]))).convert("L")
        im = pics[p]
        w, h = im.size
        box = (int((l["x0"] - 0.03) * w), int((l["y0"] - 0.012) * h), int((l["x0"] + 0.45) * w), int((l["y1"] + 0.012) * h))
        c = im.crop(box)
        c = c.resize((900, int(900 * c.size[1] / c.size[0])))
        tile = Image.new("L", (900, c.size[1] + 30), 255)
        tile.paste(c, (0, 0))
        ImageDraw.Draw(tile).text((5, c.size[1] + 5), f"{len(tiles) + 1}. [{p}] {t}   ({note})"[:150], fill=0)
        tiles.append(tile)
    for k in range(0, len(tiles), 12):
        part = tiles[k:k + 12]
        out = Image.new("L", (900, sum(t.size[1] for t in part)), 255)
        y = 0
        for t in part:
            out.paste(t, (0, y))
            y += t.size[1]
        out.save(f"{path}-{k // 12 + 1}.png")


if __name__ == "__main__":
    _, doubt = main()
    if len(sys.argv) > 1:
        sheet(doubt, sys.argv[1])
