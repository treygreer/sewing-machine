"""One-shot: give the duplicated hidden #PWR references in mcu.kicad_sch new numbers above the highest in use.
(The root and MCU sheets were numbered independently when generated; KiCad's Annotate with 'keep existing' did not clear them.)
Usage (KiCad editors closed): python -I tools/renumber_dup_power_refs.py <root.kicad_sch> <mcu.kicad_sch>"""
import re, sys, collections
root, mcu = sys.argv[1:3]
refs = collections.defaultdict(list)
txt = {}
for f in (root, mcu):
    txt[f] = open(f, encoding="utf8", newline="").read()
    for m in re.finditer(r'\(property "Reference" "(#PWR\d+)"', txt[f]): refs[m.group(1)].append(f)
dups = sorted(k for k, v in refs.items() if len(v) > 1)
top = max(int(k[4:]) for k in refs)
mapping = {k: "#PWR%03d" % (top + 1 + i) for i, k in enumerate(dups)}
t = txt[mcu]
def rep(m): return m.group(1) + mapping.get(m.group(2), m.group(2)) + '"'
t, n = re.subn(r'(\(property "Reference" ")(#PWR\d+)"', rep, t)
t, n2 = re.subn(r'(\(reference ")(#PWR\d+)"', rep, t)
open(mcu, "w", encoding="utf8", newline="").write(t)
print(len(dups), "duplicates renumbered:", mapping)
