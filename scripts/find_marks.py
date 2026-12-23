#!/usr/bin/env python3
"""Find the superscript reference marks in the scan's page images.

    python3 scripts/find_marks.py 30 43      # print what it finds on some scan pages

ScanRead.AI often leaves a note's reference mark out of the text, and the other readings misread the tiny old-style
figures ("argument.t", "thing.:") or lose them. A mark is found in the page image instead: at the end of a word of a
body line (the hOCR gives the lines, their baselines and the words' boxes), a single small mark, cut off from the
letters, standing clear above the baseline, as tall as about half to one x-height of its word and not hair-thin. Two
such marks side by side are a quotation mark. Used by scripts/collect_notes.py. Pillow only.
"""
import html
import io
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
Z = zipfile.ZipFile(ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - page images.zip")
N = sorted(x for x in Z.namelist() if x.endswith(".jp2"))
H = (ROOT / "original" / "Mysticism (1930 text, Dutton reprint) - Internet Archive hOCR.html").read_text(
    encoding="utf-8").split('<div class="ocr_page"')[1:]


def lines(p):
    out=[]
    for ch in re.split(r'(?=<span class="ocr_line")', H[p])[1:]:
        m=re.match(r'<span class="ocr_line"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+); baseline ([-\d.]+) ([-\d.]+); x_size ([\d.]+)',ch)
        ws=[(tuple(map(int,b.split())),html.unescape(t).strip()) for b,t in re.findall(r'class="ocrx_word"[^>]*bbox (\d+ \d+ \d+ \d+)[^>]*>([^<]*)<',ch)]
        if m and ws: out.append((tuple(int(v) for v in m.groups()[:4]), float(m.group(5)), float(m.group(6)), float(m.group(7)), ws))
    return out
def comps(img, w, h):
    px=img.load(); seen=set(); out=[]
    for y in range(h):
        for x in range(w):
            if px[x,y]<120 and (x,y) not in seen:
                st=[(x,y)]; seen.add((x,y)); xs=[];ys=[]
                while st:
                    a,b=st.pop(); xs.append(a); ys.append(b)
                    for c,d in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                        if 0<=c<w and 0<=d<h and (c,d) not in seen and px[c,d]<120:
                            seen.add((c,d)); st.append((c,d))
                if len(xs)>6: out.append((min(xs),min(ys),max(xs),max(ys),len(xs)))
    return out
def find(p):
    """[(the hOCR word it follows, height and width in x-heights, x, y, the line up to that word)] on scan page p."""
    im=Image.open(io.BytesIO(Z.read(N[p]))).convert('L')
    res=[]
    ls = lines(p)
    for li, ((x0,y0,x1,y1),slope,off,xs,ws) in enumerate(ls):
        prev = ls[li - 1][4] if li else None
        if xs < 44: continue                     # the notes
        for k, ((a,b,c,d),t) in enumerate(ws):
            if not re.search(r"[A-Za-z]", t) or re.search(r"[A-Za-z][?!]$", t):
                continue        # a question or exclamation mark is raised too
            base=y1+off+slope*(c-x0)
            # x-height from this word's own short letters
            reg=im.crop((a,int(base-xs*1.1),c+int(xs*0.4),int(base+xs*0.1))); W,Hh=reg.size
            cs=comps(reg,W,Hh)
            top=int(base-xs*1.1)
            lows=[cy1-cy0+1 for cx0,cy0,cx1,cy1,n in cs if abs(top+cy1-base)<=xs*0.08]
            if not lows: continue
            xh=sorted(lows)[len(lows)//3]
            raised=[(cx0,cy0,cx1,cy1) for cx0,cy0,cx1,cy1,n in cs
                    if top+cy1 < base-0.4*xh and cy0>0 and 0.55*xh <= cy1-cy0+1 <= 1.15*xh and 0.2*xh <= cx1-cx0+1 <= 0.75*xh
                    and a+cx0 >= c-0.9*xh]
            # a quotation mark is two raised marks side by side: group the raised marks that nearly touch, and
            # take the last group if it is a single mark standing apart
            raised.sort()
            groups = []
            for r in raised:
                if groups and r[0] - groups[-1][-1][2] < 0.45 * xh:
                    groups[-1].append(r)
                else:
                    groups.append([r])
            if groups and len(groups[-1]) == 1 and len(groups) <= 2 and groups[-1][0][2] - groups[-1][0][0] + 1 >= 0.38 * xh:
                cx0, cy0, cx1, cy1 = groups[-1][0]
                res.append((t, round((cy1-cy0+1)/xh,2), round((cx1-cx0+1)/xh,2), a+cx0, top+cy0,
                            " ".join(([w for _, w in prev[-4:]] if prev else []) + [w for _, w in ws[:k + 1]])))
    return res
if __name__ == "__main__":
    for p in map(int, sys.argv[1:]):
        print(p, [(w, h, wd) for w, h, wd, *_ in find(p)])
