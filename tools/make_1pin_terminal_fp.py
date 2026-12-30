"""Derive a 1-position copy of the stock Phoenix MKDS 1,5 / 2-5.08 footprint into fp/sewing.pretty.
(KiCad has no 1-pin MKDS; pad 1 and the 5.08 mm body width are the same as the 2-pin part.)"""
import re, sys
src = r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints\TerminalBlock_Phoenix.pretty\TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.kicad_mod"
dst = r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\fp\sewing.pretty\TerminalBlock_Phoenix_MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal.kicad_mod"
t = open(src, encoding="utf8").read()
# split into top-level children
body_start = t.index("\n\t(") + 1
head, rest = t[:body_start], t[body_start:]
items = []; depth = 0; s = None
for k, ch in enumerate(rest):
    if ch == '(':
        if depth == 0: s = k
        depth += 1
    elif ch == ')':
        depth -= 1
        if depth == 0: items.append(rest[s:k + 1])
keep = []
for it in items:
    if re.search(r'\(pad "2"', it): continue
    if it.startswith("(model"): continue
    if it.startswith("(fp_circle") and "(center 5.08 0)" in it: continue
    if it.startswith("(fp_line") and re.search(r'\(start (6\.035|6\.218) ', it): continue
    for a, b in (("7.74", "2.66"), ("7.62", "2.54"), ("8.13", "3.04")):
        it = it.replace("(start %s " % a, "(start %s " % b).replace("(end %s " % a, "(end %s " % b)
    it = it.replace("(at 2.54 ", "(at 0 ")
    keep.append(it)
out = t[:t.index("\t(property")] if False else None
name = "TerminalBlock_Phoenix_MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal"
hdr = head.replace("MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal").replace("2 pins", "1 pin (derived from the 2-pin footprint)")
text = hdr.rstrip("\n") + "\n\t" + "\n\t".join(keep) + "\n)\n"
text = text.replace("MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal")
open(dst, "w", encoding="utf8", newline="").write(text)
print("wrote", dst)
