import re, collections, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import restore_notes as R
ocr = dict((int(n), x) for n, x in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n\n---\n", R.OCR.read_text(), re.S))
rest = {}
for n, body in re.findall(r"<!-- Page (\d+) -->\n\n(.*?)(?=\n<!-- Page|\Z)", R.OUT.read_text(), re.S):
    rest[int(n)] = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"(?m)^(\d+) (.*)$", body)]
SUP = {"¹":1,"²":2,"³":3,"⁴":4,"⁵":5,"⁶":6,"⁷":7,"⁸":8,"⁹":9}
NOTE = re.compile(r"^(?:\$ \^\{(\d)\} \$|(\d)\.?|([¹²³⁴⁵⁶⁷⁸⁹]))\s+(?=\S)")
flag = collections.OrderedDict()
for p in sorted(set(rest) | {q for q in ocr if q >= 27 and q <= 526}):
    rest.setdefault(p, [])
    paras = [x.strip() for x in ocr[p].split("\n\n") if x.strip()]
    have = {}
    for x in paras:
        m = NOTE.match(x)
        if m and len(x) < 1500:
            k = int(m.group(1) or m.group(2) or SUP[m.group(3)])
            have.setdefault(k, x)
    refs = set()
    for x in paras:
        if NOTE.match(x):
            x = NOTE.sub("", x, count=1)
        refs |= {int(a) for a in re.findall(r"\$ \^\{(\d)\} \$", x)} | {SUP[c] for c in re.findall(r"[¹²³⁴⁵⁶⁷⁸⁹]", x)}
    got = [n for n, _ in rest[p]]
    issues = []
    dup = [n for n in got if n in have and R.difflib.SequenceMatcher(None, have[n][:200].lower(), dict(rest[p])[n][:200].lower()).ratio() > 0.5]
    if dup: issues.append(f"restored {dup} already in ScanRead")
    allnums = sorted(set(have) | set(got))
    top = max(refs | set(allnums)) if refs | set(allnums) else 0
    missing = sorted(set(range(1, top + 1)) - set(allnums))
    if missing: issues.append(f"no note {missing}")
    if len(got) != len(set(got)): issues.append("numbers repeat")
    if issues: flag[p] = "; ".join(issues)
print(len(flag), "pages flagged of", len(rest))
for p, i in flag.items(): print(p, i)
