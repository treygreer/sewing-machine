"""One-shot: move seven MCU signals to pins that suit the 2026-12-29 layout (see hw/rev0/PINMAP.md).

Edits the hand-saved hw/rev0/mcu.kicad_sch as text (stub wire + hierarchical label move to the new pin, no-connect flags swap).
Run once with KiCad's Python:  "<KiCad>\\bin\\python.exe" -I tools\\remap_mcu_pins.py
"""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_mcu_sheet as gm
g = gm.g
PATH = gm.OUT
MOVES = {"MODE_UP": (28, 2), "MODE_DOWN": (29, 3), "SET": (31, 4), "FAULT_LED": (27, 5),
         "STATUS_LED": (34, 6), "INDEX": (22, 46), "VSW_SENSE": (25, 13)}
OUT_SIGS = {"FAULT_LED", "STATUS_LED"}

def blocks(t, kind):
    out, i = [], 0
    while True:
        m = re.compile(r"^\t\(" + kind + r"[\s]", re.M).search(t, i)
        if not m: return out
        i = m.start()
        d, j = 0, i
        while True:
            c = t[j]
            if c == "(": d += 1
            elif c == ")":
                d -= 1
                if d == 0: break
            j += 1
        out.append((i, j + 1)); i = j + 1

def same(a, b): return abs(float(a) - float(b)) < 0.02

sh = gm.build()
t = open(PATH, encoding="utf-8").read()
if "REMAPPED" in t: sys.exit("already remapped")
def pinxy(n):
    x, y = sh.P("U6", n); ang = sh.inst["U6"][0].pins[str(n)][4]
    return x, y, (-1 if ang == 0 else 1)
def cut(t, kind, test):
    for s, e in blocks(t, kind):
        if test(t[s:e]): return t[:s] + t[e:].lstrip("\n").join(["", ""]) if False else t[:s].rstrip("\t") + t[e:].lstrip("\n") if False else t[:s] + t[e:]
    raise SystemExit("not found: " + kind)
def uid(): return str(uuid.uuid4())
add = []
for net, (old, new) in MOVES.items():
    xo, yo, do = pinxy(old); xe = xo + do * 7.62
    def is_wire(b):
        m = re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", b)
        pts = {(round(float(a), 2), round(float(c), 2)) for a, c in m}
        return pts == {(round(xo, 2), round(yo, 2)), (round(xe, 2), round(yo, 2))}
    t = cut(t, "wire", is_wire)
    t = cut(t, "hierarchical_label", lambda b: b.split('"')[1] == net)
    xn, yn, dn = pinxy(new)
    t = cut(t, "no_connect", lambda b: (lambda m: same(m[0], xn) and same(m[1], yn))(re.search(r"\(at ([\d.\-]+) ([\d.\-]+)\)", b).groups()))
    shape = "output" if net in OUT_SIGS else "input"
    xl = xn + dn * 7.62
    ang, just = (180, "right") if dn < 0 else (0, "left")
    add.append('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xn), g.fmt(yn), g.fmt(xl), g.fmt(yn), uid()))
    add.append('\t(hierarchical_label "%s"\n\t\t(shape %s)\n\t\t(at %s %s %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (net, shape, g.fmt(xl), g.fmt(yn), ang, just, uid()))
    add.append('\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xo), g.fmt(yo), uid()))
k = t.rstrip().rindex(")")
k = t.rfind("\n", 0, k) + 1
t = t[:k] + "\n".join(add) + "\n" + t[k:]
t = t.replace('(comment 2 "Bare LQFP-48', '(comment 2 "REMAPPED 2026-12-29 (tools/remap_mcu_pins.py). Bare LQFP-48', 1) if '(comment 2 "Bare LQFP-48' in t else t.replace('"Bare LQFP-48 MCU, STDC14 ST-LINK header, 3V3 from +5V"', '"REMAPPED 2026-12-29 (tools/remap_mcu_pins.py). Bare LQFP-48 MCU, STDC14 ST-LINK header, 3V3 from +5V"', 1)
open(PATH, "w", encoding="utf-8", newline="\n").write(t)
print("remapped", len(MOVES), "signals")
