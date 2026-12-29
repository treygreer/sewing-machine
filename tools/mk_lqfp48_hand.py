"""Generate a hand-solder LQFP-48 footprint (7x7 mm, 0.5 mm pitch) from KiCad's stock one.

KiCad has no HandSolder variant for QFP, so this copies Package_QFP:LQFP-48_7x7mm_P0.5mm and
lengthens every pad outward by EXTRA mm (a bigger toe fillet to touch an iron or drag-solder tip to),
keeps the inner edge and the 0.3 mm pad width, and grows the courtyard to match.

Output: hw/rev0/fp/sewing.pretty/LQFP-48_7x7mm_P0.5mm_HandSolder.kicad_mod
Run with KiCad's Python:  <KiCad>\\bin\\python.exe tools\\mk_lqfp48_hand.py
"""
import os, re

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
SRC = os.path.join(KICAD, "share", "kicad", "footprints", "Package_QFP.pretty", "LQFP-48_7x7mm_P0.5mm.kicad_mod")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "hw", "rev0", "fp", "sewing.pretty")
OUT = os.path.join(OUT_DIR, "LQFP-48_7x7mm_P0.5mm_HandSolder.kicad_mod")
EXTRA = 0.6   # mm of extra pad length, all outward


def main():
    text = open(SRC, encoding="utf-8").read()

    def fix_pad(m):
        x, y, w, h = (float(v) for v in m.group(2, 3, 4, 5))
        if w > h:      # left/right side pads: long axis is x
            sgn = 1 if x > 0 else -1
            x += sgn * EXTRA / 2
            w += EXTRA
        else:          # top/bottom side pads: long axis is y
            sgn = 1 if y > 0 else -1
            y += sgn * EXTRA / 2
            h += EXTRA
        return f'{m.group(1)}(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})'

    text, n = re.subn(r'(\(pad "\d+" smd roundrect\s*)\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([-\d.]+) ([-\d.]+)\)',
                      fix_pad, text)
    assert n == 48, n

    # courtyard: grow the outer edge (|coord| > 4.5) by EXTRA
    out = []
    blk = re.split(r'(?=\t\(fp_(?:line|rect|circle|arc|poly)\b)', text)
    for b in blk:
        if '(layer "F.CrtYd")' in b:
            b = re.sub(r'(?<=\(start )([-\d.]+) ([-\d.]+)', lambda m: grow2(m), b)
            b = re.sub(r'(?<=\(end )([-\d.]+) ([-\d.]+)', lambda m: grow2(m), b)
        out.append(b)
    text = ''.join(out)

    text = text.replace('"LQFP-48_7x7mm_P0.5mm"', '"LQFP-48_7x7mm_P0.5mm_HandSolder"', 1)
    text = re.sub(r'(\(descr "[^"]*)"', r'\1; pads lengthened 0.6 mm outward for hand soldering"', text, count=1)
    os.makedirs(OUT_DIR, exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(text)
    print("wrote", os.path.normpath(OUT))


def grow2(m):
    def g(s):
        v = float(s)
        return f'{v + (EXTRA if v > 0 else -EXTRA):g}' if abs(v) > 4.5 else s   # only the outer courtyard edge
    return f'{g(m.group(1))} {g(m.group(2))}'


main()
