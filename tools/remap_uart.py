"""One-shot (2026-12-29, second layout pass): move the J8 serial lines from PA2/PA3 (top edge) to USART1 on PA9/PA10 (bottom edge).

Edits the hand-saved hw/rev0/mcu.kicad_sch as text (stub wire + hierarchical label move to the new pin, no-connect flags swap).
Run once with KiCad's Python:  "<KiCad>\\bin\\python.exe" -I tools\\remap_mcu_pins.py
"""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_mcu_sheet as gm
g = gm.g
PATH = gm.OUT
MOVES = {"UART_TX": (10, 31), "UART_RX": (11, 32)}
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
def cut(t, kind, test):
    for s, e in blocks(t, kind):
        if test(t[s:e]): return t[:s] + t[e:]
    raise SystemExit("not found: " + kind)
def uid(): return str(uuid.uuid4())
sh = gm.build()
t = open(PATH, encoding="utf-8").read()
def pinxy(n):
    x, y = sh.P("U6", n); ang = sh.inst["U6"][0].pins[str(n)][4]
    return x, y, (-1 if ang == 0 else 1)
add = []
for net, (old, new) in MOVES.items():
    xo, yo, do = pinxy(old); xe = xo + do * 7.62
    def is_wire(b):
        pts = {(round(float(a), 2), round(float(c), 2)) for a, c in re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", b)}
        return pts == {(round(xo, 2), round(yo, 2)), (round(xe, 2), round(yo, 2))}
    t = cut(t, "wire", is_wire)
    def is_label(b):
        m = re.search(r"\(at ([\d.\-]+) ([\d.\-]+)", b)
        return b.split('"')[1] == net and same(m.group(1), xe) and same(m.group(2), yo)
    t = cut(t, "label", is_label)
    xn, yn, dn = pinxy(new)
    t = cut(t, "no_connect", lambda b: (lambda m: same(m[0], xn) and same(m[1], yn))(re.search(r"\(at ([\d.\-]+) ([\d.\-]+)\)", b).groups()))
    xl = xn + dn * 7.62
    just = "right bottom" if dn < 0 else "left bottom"
    add.append('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xn), g.fmt(yn), g.fmt(xl), g.fmt(yn), uid()))
    add.append('\t(label "%s"\n\t\t(at %s %s 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (net, g.fmt(xl), g.fmt(yn), just, uid()))
    add.append('\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid "%s")\n\t)' % (g.fmt(xo), g.fmt(yo), uid()))
k = t.rstrip().rindex(")"); k = t.rfind("\n", 0, k) + 1
t = t[:k] + "\n".join(add) + "\n" + t[k:]
open(PATH, "w", encoding="utf-8", newline="\n").write(t)
print("schematic: UART moved to PA9/PA10")
# board pad nets
import pcbnew
PCB = r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\sewing-rev0.kicad_pcb"
b = pcbnew.LoadBoard(PCB); u = b.FindFootprintByReference("U6"); pads = {int(p.GetNumber()): p for p in u.Pads()}
NM = {10: "PA2", 11: "PA3", 31: "PA9", 32: "PA10"}
for net, (old, new) in {"/MCU/UART_TX": (10, 31), "/MCU/UART_RX": (11, 32)}.items():
    if pads[new].GetNetname() == net: continue          # board already done
    ni = b.FindNet(net); assert pads[old].GetNetname() == net
    pads[new].SetNet(ni)
    nn = pcbnew.NETINFO_ITEM(b, "unconnected-(U6-%s-Pad%d)" % (NM[old], old)); b.Add(nn); pads[old].SetNet(nn)
b.Save(PCB); print("board pad nets updated")
