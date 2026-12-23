"""Read the book's bibliography (scans 497-526) into proofreading/bibliography.md: its entries, as printed.

The bibliography is set in columns of hanging indents, which ScanRead ran together and split apart. The Internet
Archive's hOCR keeps every printed line and where each word starts, which gives the structure: an author's heading,
a label ("Texts.", "Trans.", "Mons."), an entry and the lines it runs on to (set further in than its own start), a
note in brackets. The words are the three readings' (ScanRead, the hOCR, Apple Vision) aligned word by word: where
two agree, theirs; otherwise ScanRead's, which reads accents and ligatures best. Words that differ and were settled
so are listed in proofreading/bibliography-check.md, to be read on the scan.

Run: python3 scripts/read_bibliography.py
"""
import difflib
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "proofreading" / "bibliography.md"
CHECK = ROOT / "proofreading" / "bibliography-check.md"
FIRST, LAST = 497, 526
PARTS = {497: "I", 517: "II", 520: "III", 525: "IV"}
# how far an entry's run-on lines are set in from where the entry's text starts, in each part
HANG = {"I": 0.027, "II": 0.105, "III": 0.026, "IV": 0.026}
LABEL = re.compile(r"(Texts?|Trans(?:lations?)?|Mons?|Note|Translations?)[.,]$")


def norm(w):
    w = unicodedata.normalize("NFD", w.lower().replace("œ", "oe").replace("æ", "ae"))
    return re.sub(r"[^a-z0-9]", "", w)


def part_of(p):
    return PARTS[max(k for k in PARTS if k <= p)]


def lines_of(p):
    """The page's printed lines, top to bottom, without the running head: [(x of the line, x where its text
    starts after a label, label, words)]."""
    out = []
    for l in sorted(layout.hocr()[p], key=lambda l: l["y1"]):
        t = l["text"].strip()
        if not t or l["y0"] < 0.06 and re.search(r"MYSTICISM|BIBLIOGRAPHY|^\d+$", t):
            continue
        out += lines_of_one(l)
    return sorted(out + vision_only(p, out), key=lambda l: l["y1"])


def lines_of_one(l):
    out = []
    if True:
        words = [(w[0], w[1], re.sub(r"^\(?(CE|GE|\(E|E)(?=uvres)|^\(£(?=uvres)", "Œ", w[2])) for w in l["words"]
                 if w[2].strip()]
        if words and words[0][2] == "ext.":
            words[0] = (words[0][0], words[0][1], "Text.")
        # two printed lines the hOCR read as one: its words go back to the left
        back = [i for i in range(1, len(words)) if words[i][0] < words[i - 1][0] - 0.1]
        if back:
            i = back[0]
            rest = dict(l, words=words[i:], x0=words[i][0], text=" ".join(w[2] for w in words[i:]),
                        y0=l["y1"] - 0.001, y1=l["y1"] + 0.012)
            out += lines_of_one(rest)
            words = words[:i]
            l = dict(l, text=" ".join(w[2] for w in words))
        label = ""
        start = l["x0"]
        if len(words) > 1 and LABEL.match(words[0][2]) and (
                words[1][0] - words[0][1] > 0.025 or               # the label column
                len(words[0][2]) <= 6 and words[1][0] - words[0][0] > 0.09):
            label = words[0][2]
            start = words[1][0]
        out.append({"x": l["x0"], "start": start, "label": label, "y": l["y0"], "y1": l["y1"],
                    "words": [w[2] for w in words][1 if label else 0:]})
    return out


def vision_only(p, have):
    """Printed lines the hOCR missed and Vision read: Vision's boxes on one level, put together."""
    f = ROOT / "proofreading" / "readings" / "vision-boxes" / f"{p}.tsv"
    boxes = []
    for row in f.read_text(encoding="utf-8").splitlines():
        b, _, t = row.partition("\t")
        x0, y0, x1, y1 = map(float, b.split())
        if y0 < 0.06 or not t.strip():
            continue
        if any(min(y1, h["y1"]) - max(y0, h["y"]) > 0.5 * (y1 - y0) for h in have):
            continue
        boxes.append((x0, y0, x1, y1, t.strip()))
    lines = []
    for b in sorted(boxes, key=lambda b: (b[1], b[0])):
        for l in lines:
            if min(b[3], l["y1"]) - max(b[1], l["y"]) > 0.5 * (b[3] - b[1]):
                l["boxes"].append(b)
                break
        else:
            lines.append({"y": b[1], "y1": b[3], "boxes": [b]})
    out = []
    for l in lines:
        bs = sorted(l["boxes"])
        words = " ".join(b[4] for b in bs).split()
        label = words[0] if len(words) > 1 and LABEL.match(words[0]) else ""
        start = bs[1][0] if label and len(bs) > 1 and bs[0][4] == label else bs[0][0]
        text = norm(" ".join(words))
        if any(difflib.SequenceMatcher(None, text, norm(" ".join(h["words"]))).ratio() > 0.5 for h in have):
            continue                     # a line the hOCR has too, Vision's box out of place
        out.append({"x": bs[0][0], "start": start, "label": label, "y": l["y"], "y1": l["y1"],
                    "words": words[1 if label else 0:], "vision": True})
        print(f"  {p}: a line only Vision read: {' '.join(words)}")
    return out


def margin(lines):
    xs = sorted(l["x"] for l in lines)
    for x in xs:
        if sum(1 for y in xs if x <= y <= x + 0.008) >= 3:
            return x
    return xs[0]


def margin_at(lines):
    """The page's left margin at each height: a line fitted to the lines that start at the margin, for the skew."""
    m = margin(lines)
    pts = [(l["y"], l["x"]) for l in lines if l["x"] < m + 0.02]
    if len(pts) < 4:
        return lambda y: m
    for _ in range(3):
        n = len(pts)
        my, mx = sum(y for y, _ in pts) / n, sum(x for _, x in pts) / n
        var = sum((y - my) ** 2 for y, _ in pts) or 1
        k = sum((y - my) * (x - mx) for y, x in pts) / var
        fit = (lambda my, mx, k: lambda y: mx + k * (y - my))(my, mx, k)
        pts = [(y, x) for y, x in pts if abs(x - fit(y)) < 0.008] or pts
    return fit


def entries_of(p):
    """The page's entries: [{kind, label, words, x}] in order."""
    lines = lines_of(p)
    at = margin_at(lines)
    for l in lines:                      # every position measured from the margin at the line's height
        d = at(l["y"]) - at(0.5)
        l["x"] -= d
        l["start"] -= d
    m = at(0.5)
    part = part_of(p - 1) if p in PARTS and p > FIRST else part_of(p)
    out = []
    for l in lines:
        rel = l["x"] - m
        text = " ".join(l["words"])
        heading = re.fullmatch(r"PART ([IV]+)", text)
        if heading:
            part = heading.group(1)
        prev = out[-1] if out else None
        open_bracket = prev and sum(" ".join(" ".join(x["words"]) for x in prev["lines"]).count(c) for c in "([") > \
            sum(" ".join(" ".join(x["words"]) for x in prev["lines"]).count(c) for c in ")]")
        at_item = prev and abs(l["x"] - prev["item"]) < 0.012
        same_as_last = prev and len(prev["lines"]) > 1 and abs(l["x"] - prev["lines"][-1]["x"]) < 0.008 and \
            not (text == text.upper() and rel < 0.02) and rel > 0.05
        hang = (0.097 <= rel <= 0.13) if part == "II" else abs(l["x"] - (prev["start"] + HANG[part])) < 0.013 \
            if prev else False
        if prev and prev["kind"] in ("entry", "note") and not l["label"] and (
                hang or open_bracket and not at_item or same_as_last):
            prev["lines"].append(l)
            continue
        ditto = part == "I" and prev and 0.05 < l["x"] - (prev["item"]) < 0.08
        if ditto:                        # "—— Principales dates …": the rule, which the hOCR does not read
            l["start"] = prev["item"]
            l["words"] = ["——"] + [w for w in l["words"] if not re.fullmatch(r"[—–\-]+|Ps,", w)]
        if re.fullmatch(r"PART [IV]+", text) or (rel > 0.06 and text.isupper() and len(text) > 12):
            kind = "title"
        elif not l["label"] and rel < 0.02 and (text == text.upper() and re.match(r"[A-Z]{2}", text) or
                                                re.fullmatch(r"[A-Z]{4,}\.? \([^)]*\)\.?", text)):
            kind = "author"
        elif text.startswith("(") and 0.015 < rel:
            kind = "note"
        elif part in ("III", "IV") and rel < 0.02 and not l["label"] and re.match(r"Translations?\.", text):
            kind = "entry"                   # the label of the translations: the text runs on under the works
            l["label"], l["words"] = l["words"][0], l["words"][1:]
            l["start"] = prev["item"] if prev else l["start"]
        elif part in ("III", "IV") and rel < 0.02 and not l["label"] and len(text) < 50 and \
                not re.search(r"\d{4}", text):
            kind = "author"                  # the author's name, the works set in below
        else:
            kind = "entry"
        start = m if part == "II" else l["start"]          # Part II runs every entry on at one indent
        if part in ("III", "IV") and kind == "entry" and rel < 0.02 and not l["label"]:
            start = l["x"] + 0.075           # name and work on one line: run on under the works
        item = l["start"] if (l["label"] or kind == "entry" and rel > 0.05) else (prev["item"] if prev else l["start"])
        if ditto:
            item = prev["item"]
        out.append({"kind": kind, "label": l["label"], "start": start, "item": item, "rel": round(rel, 3),
                    "lines": [l]})
    return out


def scanread_words(p, pages):
    t = re.sub(r"<!--.*?-->|^## (\d+|MYSTICISM|BIBLIOGRAPHY( \d+)?)$", " ", pages.get(p, ""), flags=re.M)
    t = re.sub(r"^## ", "", t, flags=re.M)
    t = re.sub(r"\$\s*\^\{?(\d+)\}?\s*\$", r"\1", t)
    return t.split()


def vision_words(p):
    f = ROOT / "proofreading" / "readings" / "vision" / f"{p:03d}.txt"
    return f.read_text(encoding="utf-8").split() if f.exists() else []


def vote(hocr, sr, vis, log, p):
    """For each of the hOCR's words, the word the three readings settle on."""
    hn, sn, vn = [norm(w) for w in hocr], [norm(w) for w in sr], [norm(w) for w in vis]
    vmap = {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, hn, vn, autojunk=False).get_opcodes():
        if op in ("equal", "replace") and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                vmap[i1 + k] = vis[j1 + k]
    out = list(hocr)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, hn, sn, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                out[i1 + k] = sr[j1 + k]
        elif op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                h, s, v = hocr[i1 + k], sr[j1 + k], vmap.get(i1 + k, "")
                if norm(v) == norm(h) and norm(v) != norm(s):
                    out[i1 + k] = h                  # the hOCR and Vision agree against ScanRead
                    log.append(f"{p} | {s} | {h} | hOCR and Vision")
                else:
                    out[i1 + k] = s
                    if norm(v) != norm(s):
                        log.append(f"{p} | {h} | {s} | ScanRead alone (Vision: {v})")
        elif op == "replace":
            a, b = " ".join(hocr[i1:i2]), " ".join(sr[j1:j2])
            if difflib.SequenceMatcher(None, norm(a), norm(b)).ratio() >= 0.6:
                # ScanRead's words, shared out over the hOCR's
                for k in range(i2 - i1):
                    out[i1 + k] = ""
                out[i1] = b
                log.append(f"{p} | {a} | {b} | ScanRead, words differ")
            else:
                log.append(f"{p} | {a} | {b} | kept the hOCR's")
        elif op == "insert":
            b = " ".join(sr[j1:j2])
            if re.fullmatch(r"[—–-]+", b) and i1 < len(out):
                out[i1] = b + " " + out[i1]          # the ditto rule the hOCR does not read
            elif norm(b):
                log.append(f"{p} | - | {b} | ScanRead only, left out")
    return out


def main():
    pages = page_text.load()
    rows, log = [], []
    joined_at = None
    for p in range(FIRST, LAST + 1):
        ents = entries_of(p)
        hocr = [w for e in ents for l in e["lines"] for w in ([l["label"]] if l["label"] else []) + l["words"]]
        voted = vote(hocr, scanread_words(p, pages), vision_words(p), log, p)
        k = 0
        for e in ents:
            words = []
            for l in e["lines"]:
                n = len(l["words"]) + (1 if l["label"] else 0)
                ws = voted[k:k + n]
                k += n
                if l["label"]:
                    ws = ws[1:]
                if words and words[-1].endswith("-") and ws and ws[0][:1].islower():
                    words[-1] = words[-1][:-1] + ws[0]   # a word broken at the line's end
                    ws = ws[1:]
                words += [w for w in ws if w]
            text = re.sub(r"\s+", " ", " ".join(words)).strip()
            text = tidy(text, e["kind"])
            if not re.search(r"[A-Za-z]{3}|\d{4}", text):
                continue                                     # a speck read as letters
            if e["kind"] == "author" and rows and rows[-1].split(" | ")[1] == "author" and \
                    norm(rows[-1].split(" | ")[4]) == norm(text):
                continue                                     # the same heading, read twice
            label = e["label"] and voted_label(e["label"])
            if text.startswith(("(", "{")) and 0.015 < e["rel"] < 0.07:
                e["kind"] = "note"
                text = "(" + text[1:]
            first_here = not rows or not rows[-1].startswith(f"{p} |")
            if joined_at and joined_at[0] == p and e["kind"] == "entry" and not e["label"] and \
                    abs(e["rel"] - joined_at[1]) < 0.01 and rows[-1].startswith(f"{p - 1} |"):
                rows[-1] += " " + text                   # the next line of the entry run over the page
                continue
            if first_here and rows and e["kind"] == "entry" and not e["label"] and e["rel"] > 0.05:
                last = rows[-1].split(" | ")
                if last[1] in ("entry", "note") and (last[4].endswith(("-", ",")) or
                                                    not re.search(r"[.)\]]$", last[4])):
                    # the entry runs on from the page before
                    joined = (last[4][:-1] + f"{{{{pb:{p}}}}}" + text if last[4].endswith("-") and text[:1].islower()
                              else last[4] + f" {{{{pb:{p}}}}}" + text)
                    rows[-1] = " | ".join(last[:4] + [joined])
                    joined_at = (p, e["rel"])
                    continue
            if rows and re.fullmatch(r"\d+ \| entry \|  \| [-\d.]+ \| (Texts?|Trans|Mons?|Translations?)[.,]?", rows[-1]):
                label = voted_label(rows.pop().split(" | ")[4].rstrip(",") + ("." if not rows else ""))
                label = label if label.endswith(".") else label + "."     # a label the hOCR set on a line of its own
            rows.append(f"{p} | {e['kind']} | {label} | {e['rel']} | {text}")
    OUT.write_text("# The bibliography, as printed (scan | kind | label | indent | text)\n\n"
                   "Made by scripts/read_bibliography.py; corrections go in BIBLIOGRAPHY in scripts/proofreading.py.\n\n"
                   + "\n".join(rows) + "\n", encoding="utf-8")
    CHECK.write_text("# Bibliography words the readings differ on (scan | hOCR | taken | why)\n\n"
                     + "\n".join(log) + "\n", encoding="utf-8")
    kinds = {}
    for r in rows:
        kinds[r.split(" | ")[1]] = kinds.get(r.split(" | ")[1], 0) + 1
    print(f"{len(rows)} entries {kinds}; {len(log)} differences in {CHECK.relative_to(ROOT)}")


def tidy(text, kind):
    """Specks the readings took for letters, at the end or start of an entry."""
    text = re.sub(r"^[|_]\s*", "", text)
    for _ in range(3):
        m = re.search(r"(?<=[.,);:A-Za-z])\s+(\S+)$", text)
        if not m:
            break
        w = m.group(1)
        if re.fullmatch(r"[A-Z]\.|\d+\.?|&c\.?|[IVX]+\.?", w):
            break                                            # an initial, a number
        speck = re.fullmatch(r"[^\w(]*\w?[^\w)]*", w) or (re.fullmatch(r"[a-z]{1,2}", w) and
                                                         re.search(r"[.)]\s+\w+$", text)) or \
            (kind == "author" and re.fullmatch(r"[A-Z]|[;,'‘ ]+", w))
        if not speck:
            break
        text = text[:m.start()]
    text = re.sub(r"\s+[.,;]$", "", text)
    if kind == "author":
        text = re.sub(r"[\s;,'‘]+$", "", text)
    return text.strip()


def voted_label(label):
    return {"Trans,": "Trans.", "Mon,": "Mon.", "Mons,": "Mons.", "Text,": "Text.", "Texts,": "Texts."}.get(label, label)


if __name__ == "__main__":
    main()
