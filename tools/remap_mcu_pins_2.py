"""One-shot: third MCU pin remap, for the 2026-12-31 cold-side placement (see hw/rev0/PINMAP.md).

Moves seven UI/analog signals so the ratsnest lines from the LQFP-48 to J7, the switch caps and the pedal filter no longer cross
(straight-line crossings 11 -> 6; the rest are PWM / NRST / UART around J8, a placement matter).
Edits the hand-saved hw/rev0/mcu.kicad_sch as text (stub wire + hierarchical label to the new pin, no-connect flags follow).
Run once with KiCad CLOSED, using KiCad's Python:  "<KiCad>\\bin\\python.exe" -I tools\\remap_mcu_pins_2.py
"""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_mcu_sheet as gm
g = gm.g
PATH = gm.OUT
# signal: (old pin, new pin)
MOVES = {"PEDAL": (9, 5), "VSW_SENSE": (13, 18), "MODE_UP": (2, 6), "MODE_DOWN": (3, 10), "SET": (4, 11),
         "FAULT_LED": (5, 13), "STATUS_LED": (6, 16)}
OUT_SIGS = {"FAULT_LED", "STATUS_LED"}

def blocks(t, kind):
    out, i = [], 0
    while True:
        m = re.compile(r"^\t\(" + kind + r"[\s]", re.M).search(t, i)
        if not m: return out
        i = m.start(); d, j = 0, i
        while True:
            c = t[j]
            if c == "(": d += 1
            elif c == ")":
                d -= 1
                if d == 0: break
            j += 1
        out.append((i, j + 1)); i = j + 1

def same(a, b): return abs(float(a) - float(b)) < 0.02
def uid(): return str(uuid.uuid4())

sh = gm.build()
raw = open(PATH, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")
if "remap_mcu_pins_2" in t: sys.exit("already remapped")
def pinxy(n):
    x, y = sh.P("U6", n); ang = sh.inst["U6"][0].pins[str(n)][4]
    return x, y, (-1 if ang == 0 else 1)
def cut(t, kind, test):
    for s, e in blocks(t, kind):
        if test(t[s:e]): return t[:s] + t[e:]
    raise SystemExit("not found: " + kind)
def at(b): return re.search(r"\(at ([\d.\-]+) ([\d.\-]+)", b).groups()

# phase 1: remove every moved signal's old stub wire and hierarchical label
for net, (old, new) in MOVES.items():
    xo, yo, do = pinxy(old); xe = xo + do * 7.62
    def is_wire(b, xo=xo, yo=yo, xe=xe):
        pts = {(round(float(a), 2), round(float(c), 2)) for a, c in re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", b)}
        return pts == {(round(xo, 2), round(yo, 2)), (round(xe, 2), round(yo, 2))}
    t = cut(t, "wire", is_wire)
    t = cut(t, "hierarchical_label", lambda b, net=net: b.split('"')[1] == net)
olds = {o for o, n in MOVES.values()}; news = {n for o, n in MOVES.values()}
# phase 2: no-connect flags on pins that become occupied go away; flags go onto pins that become free
for n in sorted(news - olds):
    xn, yn, _ = pinxy(n)
    t = cut(t, "no_connect", lambda b, xn=xn, yn=yn: same(at(b)[0], xn) and same(at(b)[1], yn))
add = []
for n in sorted(olds - news):
    xo, yo, _ = pinxy(n)
    add.append('\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xo), g.fmt(yo), uid()))
# phase 3: stub wire + label at every new pin
for net, (old, new) in MOVES.items():
    xn, yn, dn = pinxy(new); xl = xn + dn * 7.62
    shape = "output" if net in OUT_SIGS else "input"
    ang, just = (180, "right") if dn < 0 else (0, "left")
    add.append('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xn), g.fmt(yn), g.fmt(xl), g.fmt(yn), uid()))
    add.append('\t(hierarchical_label "%s"\n\t\t(shape %s)\n\t\t(at %s %s %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (net, shape, g.fmt(xl), g.fmt(yn), ang, just, uid()))
k = t.rstrip().rindex(")")
k = t.rfind("\n", 0, k) + 1
t = t[:k] + "\n".join(add) + "\n" + t[k:]
t = t.replace('(comment 2 "REMAPPED 2026-12-29 (tools/remap_mcu_pins.py).', '(comment 2 "REMAPPED 2026-12-29 (tools/remap_mcu_pins.py), again 2026-12-31 (tools/remap_mcu_pins_2.py).', 1)
if crlf: t = t.replace("\n", "\r\n")
open(PATH, "w", encoding="utf-8", newline="").write(t)
print("remapped", len(MOVES), "signals; freed pins", sorted(olds - news), "newly used", sorted(news - olds))
