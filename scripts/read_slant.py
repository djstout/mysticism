#!/usr/bin/env python3
"""Measure how much each word on each page of the scan leans, to find the italics the OCR lost.

    python3 scripts/read_slant.py            # every page
    python3 scripts/read_slant.py 120 140    # some pages

Apple Vision finds each word's box on the full-resolution page image (scripts/tools/vision_words.swift, compiled on
first use). The word is then un-sheared by italic angles: italic letters lean about 12°, so un-shearing makes their
strokes stand straighter and the column profile of the ink sharper. The score is the best sharpness un-sheared over
the sharpness as printed: about 0.9 for upright type, over 1.1 for italic.

Writes proofreading/readings/slant/NNN.txt: one line per word, "score<TAB>line<TAB>word". find_italics.py turns these
into the list of italic phrases the build uses. Needs the page images, macOS with Xcode's command-line tools,
opj_decompress and Pillow, like read_scan.py.
"""
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - page images.zip"
HELPER_SRC = ROOT / "scripts" / "tools" / "vision_words.swift"
OUT = ROOT / "proofreading" / "readings" / "slant"
SHEARS = (0.15, 0.2, 0.25, 0.3)


def column_sharpness(img):
    cols = list(img.resize((img.width, 1), Image.BOX).get_flattened_data())
    s = sum(cols)
    return sum(v * v for v in cols) / (s * s) * len(cols) if s else 0


def slant_score(page, box):
    x0, y0, x1, y1 = box
    word = page.crop((x0 - 4, y0, x1 + 4, y1)).point(lambda v: 255 if v < 128 else 0)
    w, h = word.size
    if h < 10 or w < 10:
        return None
    base = Image.new("L", (w + 2 * h, h), 0)
    base.paste(word, (h, 0))
    upright = column_sharpness(base)
    if not upright:
        return None
    leaning = max(column_sharpness(base.transform(base.size, Image.AFFINE, (1, -a, a * h / 2, 0, 1, 0),
                                                  resample=Image.NEAREST)) for a in SHEARS)
    return leaning / upright


def main():
    args = [int(a) for a in sys.argv[1:]]
    OUT.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(IMAGES)
    jp2 = sorted(n for n in z.namelist() if n.endswith(".jp2"))
    # scan page p is jp2[p], as in the hOCR and OCR.md
    first, last = (args + [1, len(jp2) - 2])[:2] if len(args) != 1 else (args[0], args[0])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        exe = tmp / "vision_words"
        subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True, capture_output=True)
        for pdf in range(first, last + 1):
            src, png = tmp / "page.jp2", tmp / "page.png"
            src.write_bytes(z.read(jp2[pdf]))
            subprocess.run(["opj_decompress", "-i", str(src), "-o", str(png)], capture_output=True, check=True)
            rows = subprocess.run([str(exe), str(png)], capture_output=True, text=True, check=True).stdout.splitlines()
            page = Image.open(png).convert("L")
            out = []
            for r in rows[1:]:
                line, x0, y0, x1, y1, word = r.split("\t", 5)
                sc = slant_score(page, (int(x0), int(y0), int(x1), int(y1)))
                out.append(f"{sc:.2f}\t{line}\t{word}" if sc else f"-\t{line}\t{word}")
            (OUT / f"{pdf:03d}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
            print(f"scan page {pdf}: {len(out)} words", flush=True)


if __name__ == "__main__":
    main()
