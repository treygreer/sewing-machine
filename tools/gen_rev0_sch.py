"""RETIRED as the schematic writer (2026-12-27): hw/rev0/sewing-rev0.kicad_sch is now drawn and maintained by hand in KiCad.
By default this script only rewrites the project symbol library (sewing-rev0.kicad_sym) and sym-lib-table; it refuses to
overwrite an existing schematic unless you pass --force-schematic. tools/check_sources.py guards the hand-drawn netlist.

Originally: generate hw/rev0/sewing-rev0.kicad_sch and the project symbol library.

Run with KiCad's bundled Python so no extra installs are needed:
    "<KiCad>/bin/python.exe" -I tools/gen_rev0_sch.py

The schematic is drawn the way a person would: parts are wired to each other, rails are power
symbols, and net labels are used only where a signal crosses between blocks (Nucleo to the
field wiring and gate driver) or at the mains tap for the aux supply.
The pin map comes from hw/rev0/PINMAP.md. Pinouts were checked against the TI / RECOM datasheets.
"""
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kisexp import Str, parse, dump, find, walk  # noqa: E402

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "hw", "rev0")
PROJECT = "sewing-rev0"
ROOT_UUID = "da5a1e6a-2605-436b-a30c-1027586d5c0a"
LIB = "sewing-rev0"
G = 2.54

# net name -> (stock power symbol, direction its body hangs: 'down' for grounds, 'up' for rails)
POWER = {
    "GND": ("power:GND", "down"),
    "HOT_GND": ("power:GNDREF", "down"),
    "+3V3": ("power:+3V3", "up"),
    "VBUS": ("power:VBUS", "up"),
    "+5V": ("power:+5V", "up"),
    "+15V_ISO": ("power:+15V", "up"),
    "HOT_3V3": ("power:+3V3", "up"),
    "VEE_ISO": ("power:-5V", "down"),
}


def snap(v):
    return round(float(v) / 1.27) * 1.27


def uid():
    return str(uuid.uuid4())


def fmt(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


# --------------------------------------------------------------------------------------
# Custom symbols
# --------------------------------------------------------------------------------------
def make_symbol(name, ref, value, footprint, datasheet, desc, left=(), right=(), top=(), bottom=(), width=15.24):
    nside = max(len(left), len(right))
    h = (nside + 1) * G
    if top or bottom:
        h = max(h, 4 * G)
    m = max(len(top), len(bottom), 1)
    width = max(width, m * 2 * G)
    hh = h / 2

    def prop(k, v, x, y, hide=False):
        return ('\t\t(property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s))'
                % (k, v, fmt(x), fmt(y), " (hide yes)" if hide else ""))

    out = ['\t(symbol "%s"' % name, '\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)']
    out.append(prop("Reference", ref, 0, hh + 1.27 + (5.08 if top else 0)))
    out.append(prop("Value", value, 0, -hh - 1.27 - (5.08 if bottom else 0)))
    out.append(prop("Footprint", footprint, 0, 0, True))
    out.append(prop("Datasheet", datasheet, 0, 0, True))
    out.append(prop("Description", desc, 0, 0, True))
    out.append('\t\t(symbol "%s_0_1"' % name)
    out.append('\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))'
               % (fmt(-width / 2), fmt(hh), fmt(width / 2), fmt(-hh)))
    out.append('\t\t)')
    out.append('\t\t(symbol "%s_1_1"' % name)

    def pin(ptype, x, y, ang, pname, num):
        return ('\t\t\t(pin %s line (at %s %s %d) (length 5.08) (name "%s" (effects (font (size 1.0 1.0)))) (number "%s" (effects (font (size 1.0 1.0)))))'
                % (ptype, fmt(x), fmt(y), ang, pname, num))

    for side, pins in (("L", left), ("R", right)):
        n = len(pins)
        for i, (num, pname, ptype) in enumerate(pins):
            y = hh - G * (i + 1) if not (top or bottom) else hh - G * (i + 1)
            x = -width / 2 - 5.08 if side == "L" else width / 2 + 5.08
            out.append(pin(ptype, x, y, 0 if side == "L" else 180, pname, num))
    for pins, sy, ang in ((top, hh + 5.08, 270), (bottom, -hh - 5.08, 90)):
        n = len(pins)
        for i, (num, pname, ptype) in enumerate(pins):
            x = (i - (n - 1) / 2) * 2 * G
            out.append(pin(ptype, x, sy, ang, pname, num))
    out.append('\t\t)')
    out.append('\t)')
    return "\n".join(out)


def morpho_tables():
    cn7 = {
        1: "PC10", 2: "PC11", 3: "PC12", 4: "PD2", 5: "VDD", 6: "E5V", 7: "BOOT0", 8: "GND",
        9: "NC", 10: "NC", 11: "NC", 12: "IOREF", 13: "PA13_SWDIO", 14: "NRST", 15: "PA14_SWCLK",
        16: "3V3", 17: "PA15", 18: "5V", 19: "GND", 20: "GND", 21: "PB7", 22: "GND", 23: "PC13",
        24: "VIN", 25: "PC14", 26: "NC", 27: "PC15", 28: "PA0", 29: "PF0", 30: "PA1",
        31: "PF1", 32: "PA4", 33: "VBAT", 34: "PB0", 35: "PC2", 36: "PC1_PB9", 37: "PC3", 38: "PC0_PA15",
    }
    cn10 = {
        1: "PC9", 2: "PC8", 3: "PB8", 4: "PC6", 5: "PB9", 6: "PC5", 7: "VREFP", 8: "5V_USB_CHGR",
        9: "GND", 10: "NC", 11: "PA5", 12: "PA12", 13: "PA6", 14: "PA11", 15: "PA7", 16: "PB12",
        17: "PB6", 18: "PB11", 19: "PC7", 20: "GND", 21: "PA9", 22: "PB2", 23: "PA8", 24: "PB1",
        25: "PB10", 26: "PB15", 27: "PB4", 28: "PB14", 29: "PB5", 30: "PB13", 31: "PB3", 32: "AGND",
        33: "PA10", 34: "PC4", 35: "PA2_VCP_TX", 36: "NC", 37: "PA3_VCP_RX", 38: "NC",
    }
    used7 = {6: "power_in", 16: "power_out", 19: "passive", 20: "passive", 22: "passive",
             28: "passive", 30: "passive", 21: "passive", 35: "passive"}
    used10 = {9: "passive", 20: "passive", 23: "passive", 17: "passive", 25: "passive",
              19: "passive", 1: "passive", 2: "passive", 4: "passive", 12: "passive"}
    return cn7, used7, cn10, used10


def build_custom_lib():
    cn7, used7, cn10, used10 = morpho_tables()

    def morpho(name, table, used, desc):
        l, r = [], []
        for num in range(1, 39):
            ent = (str(num), table[num], used.get(num, "no_connect"))
            (l if num % 2 else r).append(ent)
        return make_symbol(name, "CN", name, "", "https://www.st.com/resource/en/user_manual/um2505.pdf", desc, l, r, width=20.32)

    s = []
    s.append(morpho("Nucleo64_CN7", cn7, used7, "NUCLEO-G491RE ST morpho CN7 (UM2505 Rev 7 Table 16). Unused pins are no_connect."))
    s.append(morpho("Nucleo64_CN10", cn10, used10, "NUCLEO-G491RE ST morpho CN10 (UM2505 Rev 7 Table 16). Unused pins are no_connect."))
    s.append(make_symbol(
        "UCC5320SC", "U", "UCC5320SCDWVR", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm",
        "https://www.ti.com/lit/ds/symlink/ucc5320.pdf", "Reinforced-isolation (5 kVrms, 8.5 mm DWV) single-channel gate driver, split outputs, 12 V UVLO, 8-SOIC wide",
        left=[("1", "VCC1", "power_in"), ("2", "IN+", "input"), ("3", "IN-", "input"), ("4", "GND1", "power_in")],
        right=[("5", "VCC2", "power_in"), ("6", "OUTH", "output"), ("7", "OUTL", "output"), ("8", "VEE2", "power_in")]))
    s.append(make_symbol(
        "TMCS1123B4A", "U", "TMCS1123B4AQDVGR", "",
        "https://www.ti.com/lit/ds/symlink/tmcs1123.pdf", "Reinforced-isolation (5 kVrms) Hall-effect current sensor, 100 mV/A, 1.65 V zero-current output at 3.3 V, DVG SOIC-10",
        left=[("1", "IN+", "passive")],
        right=[("2", "IN-", "passive")],
        top=[("8", "VS", "power_in"), ("9", "VOC", "input")],
        bottom=[("3", "GND", "power_in"), ("4", "ALERT", "passive"), ("7", "OC", "passive"),
                ("5", "VREF", "output"), ("6", "VOUT", "output"), ("10", "NC", "no_connect")]))
    s.append(make_symbol(
        "MGJ2D051505SC", "PS", "MGJ2D051505SC", "Converter_DCDC:Converter_DCDC_Murata_MGJ2DxxxxxxSC_THT",
        "https://www.murata.com/products/productdata/8807029997598/kdc-mgj2.pdf", "Murata 2 W gate-drive DC/DC, 5 V in, +15 V / -5 V out, 5.2 kVDC, SIP-7 (1 +Vin, 2 -Vin, 5 -Vout, 6 0V, 7 +Vout)",
        left=[("1", "+VIN", "power_in"), ("2", "-VIN", "power_in")],
        right=[("7", "+VOUT", "power_out"), ("6", "0V", "power_out"), ("5", "-VOUT", "power_out")]))
    s.append(make_symbol(
        "IRM-10-05", "PS", "IRM-10-5", "Converter_ACDC:Converter_ACDC_MeanWell_IRM-10-xx_THT",
        "https://www.meanwell.com/Upload/PDF/IRM-10/IRM-10-SPEC.PDF", "Mean Well 10 W AC/DC module, 5 V out (pins as KiCad IRM-10: 1 AC/N, 2 AC/L, 3 -Vo, 4 +Vo)",
        left=[("2", "AC/L", "power_in"), ("1", "AC/N", "power_in")],
        right=[("4", "+Vo", "power_out"), ("3", "-Vo", "power_out")]))
    s.append(make_symbol(
        "SIHP15N50E", "Q", "SIHP15N50E-GE3", "Package_TO_SOT_THT:TO-220-3_Vertical",
        "https://www.vishay.com/docs/91629/sihp15n50e.pdf", "500 V 14.5 A N-channel MOSFET, TO-220",
        left=[("1", "G", "input")], top=[("2", "D", "passive")], bottom=[("3", "S", "passive")], width=10.16))
    s.append(make_symbol(
        "AMC0311R", "U", "AMC0311R-Q1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "https://www.ti.com/lit/ds/symlink/amc0311r-q1.pdf", "Reinforced isolated amplifier, 2.25 V input, single-ended ratiometric output (VOUT = VIN / 2.56 V x REFIN), 3.0-5.5 V both sides (DWV wide SOIC-8)",
        left=[("1", "VDD1", "power_in"), ("2", "INP", "input"), ("3", "SNSN", "input"), ("4", "GND1", "power_in")],
        right=[("8", "VDD2", "power_in"), ("6", "REFIN", "input"), ("7", "OUT", "output"), ("5", "GND2", "power_in")]))
    s.append(make_symbol(
        "L78L33", "U", "L78L33ACUTR", "Package_TO_SOT_SMD:SOT-89-3",
        "https://www.st.com/resource/en/datasheet/l78l.pdf", "3.3 V 100 mA linear regulator, SOT-89 (verify pinout: 1 OUT, 2 GND, 3 IN)",
        left=[("3", "IN", "power_in")], right=[("1", "OUT", "power_out")], bottom=[("2", "GND", "power_in")], width=10.16))
    s.append(make_symbol(
        "MCP6001", "U", "MCP6001T-I/OT", "Package_TO_SOT_SMD:SOT-23-5",
        "https://ww1.microchip.com/downloads/en/DeviceDoc/MCP6001-1R-1U-2-4-1-MHz-Low-Power-Op-Amp-DS20001733L.pdf", "Rail-to-rail single op amp, SOT-23-5 (1 OUT, 2 VSS, 3 +IN, 4 -IN, 5 VDD)",
        left=[("4", "-", "input"), ("3", "+", "input")], right=[("1", "OUT", "output")],
        top=[("5", "V+", "power_in")], bottom=[("2", "V-", "power_in")], width=10.16))
    return ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "gen_rev0_sch.py")\n\t(generator_version "1")\n'
            + "\n".join(s) + "\n)\n")


# --------------------------------------------------------------------------------------
# Library access
# --------------------------------------------------------------------------------------
_libcache = {}


def load_lib(path):
    if path not in _libcache:
        t = parse(open(path, encoding="utf-8").read())
        _libcache[path] = {c[1]: c for c in find(t, "symbol")}
    return _libcache[path]


class Sym:
    def __init__(self, libid, node):
        self.libid = libid
        self.node = node
        self.pins = {}
        for p in walk(node, "pin"):
            at = find(p, "at")[0]
            self.pins[str(find(p, "number")[0][1])] = (
                str(find(p, "name")[0][1]), p[1], float(at[1]), float(at[2]), int(float(at[3])))


def get_symbol(libid, custom):
    lib, name = libid.split(":")
    node = custom[name] if lib == LIB else load_lib(os.path.join(SYMDIR, lib + ".kicad_sym"))[name]
    return Sym(libid, node)


def rotate(x, y, rot, mirror):
    if mirror:
        x = -x
    for _ in range(rot // 90):
        x, y = -y, x
    return x, y


# --------------------------------------------------------------------------------------
# Schematic writer
# --------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, custom):
        self.custom = custom
        self.syms = {}
        self.body = []
        self.inst = {}
        self.pwr_count = 0
        self.nets = {}

    def sym(self, libid):
        if libid not in self.syms:
            self.syms[libid] = get_symbol(libid, self.custom)
        return self.syms[libid]

    # ---- parts ----
    def body_box(self, s):
        """Body extents in lib coordinates (x1, y1, x2, y2)."""
        rects = walk(s.node, "rectangle")
        if rects:
            st, en = find(rects[0], "start")[0], find(rects[0], "end")[0]
            xs = [float(st[1]), float(en[1])]
            ys = [float(st[2]), float(en[2])]
            return min(xs), min(ys), max(xs), max(ys)
        xs = [v[2] for v in s.pins.values()]
        ys = [v[3] for v in s.pins.values()]
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
        if x2 - x1 < 2.54:
            x1, x2 = x1 - 1.27, x2 + 1.27
        if y2 - y1 < 2.54:
            y1, y2 = y1 - 1.27, y2 + 1.27
        return x1, y1, x2, y2

    def place(self, libid, ref, value, footprint, x, y, rot=0, mirror=False, extra=None, tref=None, tval=None, dnp=False):
        s = self.sym(libid)
        x, y = snap(x), snap(y)
        self.inst[ref] = (s, x, y, rot, mirror)
        lines = ['\t(symbol (lib_id "%s") (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp %s) (uuid "%s")'
                 % (libid, fmt(x), fmt(y), rot, " (mirror y)" if mirror else "", "yes" if dnp else "no", uid())]
        # default text placement: beside vertical parts, above / below horizontal ones
        bx1, by1, bx2, by2 = self.body_box(s)
        corners = [rotate(cx, cy, rot, mirror) for cx in (bx1, bx2) for cy in (by1, by2)]
        sx1, sx2 = min(c[0] for c in corners), max(c[0] for c in corners)
        sy1, sy2 = min(c[1] for c in corners), max(c[1] for c in corners)
        vertical = any(rotate(-1 if v[4] == 0 else 1 if v[4] == 180 else 0, -1 if v[4] == 270 else 1 if v[4] == 90 else 0, rot, mirror)[1] != 0
                       for v in s.pins.values())
        if vertical:
            dref = (sx2 + 1.27, -1.27, "left")
            dval = (sx2 + 1.27, 1.27, "left")
        else:
            cxm = (sx1 + sx2) / 2
            dref = (cxm, -(sy2 + 1.27), "center")
            dval = (cxm, -(sy1 - 1.27), "center")
        tref = tref or dref
        tval = tval or dval

        def prop(k, v, dx, dy, hide=False, just="left"):
            return ('\t\t(property "%s" "%s" (at %s %s %d) (effects (font (size 1.27 1.27))%s%s))'
                    % (k, v, fmt(x + dx), fmt(y + dy), 90 if rot in (90, 270) else 0, (" (justify %s)" % just) if (not hide and just != "center") else "", " (hide yes)" if hide else ""))

        lines.append(prop("Reference", ref, tref[0], tref[1], just=tref[2]))
        lines.append(prop("Value", value, tval[0], tval[1], just=tval[2]))
        lines.append(prop("Footprint", footprint, 0, 0, True))
        lines.append(prop("Datasheet", "~", 0, 0, True))
        for k, v in (extra or {}).items():
            lines.append(prop(k, v, 0, 0, True))
        for num in s.pins:
            lines.append('\t\t(pin "%s" (uuid "%s"))' % (num, uid()))
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))

    def P(self, ref, num):
        s, x, y, rot, mirror = self.inst[ref]
        name, ptype, px, py, ang = s.pins[str(num)]
        rx, ry = rotate(px, py, rot, mirror)
        return (round(x + rx, 4), round(y - ry, 4))

    # ---- wires / junctions / labels ----
    def W(self, *pts):
        pts = [self.P(*p) if isinstance(p[0], str) else (round(p[0], 4), round(p[1], 4)) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) > 1e-3 and abs(a[1] - b[1]) > 1e-3:
                raise ValueError("diagonal wire %s -> %s" % (a, b))
            if a == b:
                continue
            self.body.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'
                             % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1]), uid()))
        return pts[-1]

    def J(self, x, y):
        if isinstance(x, tuple):
            x, y = x
        self.body.append('\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (fmt(x), fmt(y), uid()))

    def NC(self, ref, num):
        x, y = self.P(ref, num)
        self.body.append('\t(no_connect (at %s %s) (uuid "%s"))' % (fmt(x), fmt(y), uid()))

    def label(self, net, x, y, direction):
        """Net label at (x,y); direction is the way the wire runs away from it ('l','r','u','d' = the label sits at that end)."""
        just, rot = {"l": ("right", 0), "r": ("left", 0), "u": ("left", 90), "d": ("left", 270)}[direction]
        self.body.append('\t(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))'
                         % (net, fmt(x), fmt(y), rot, just, uid()))

    def sig(self, ref, num, net, length=5.08):
        """Short wire out of a pin, ending in a net label."""
        x, y = self.P(ref, num)
        s, ix, iy, rot, mirror = self.inst[ref]
        name, ptype, px, py, ang = s.pins[str(num)]
        ox, oy = rotate(-1 if ang == 0 else 1 if ang == 180 else 0, 1 if ang == 270 else -1 if ang == 90 else 0, 0, False)
        ox, oy = rotate(ox, oy, rot, mirror)
        dx, dy = ox, -oy
        ex, ey = x + dx * length, y + dy * length
        self.W((x, y), (ex, ey))
        d = {(-1, 0): "l", (1, 0): "r", (0, -1): "u", (0, 1): "d"}[(round(dx), round(dy))]
        self.label(net, ex, ey, d)
        return (ex, ey)

    def sigpath(self, pts, net):
        end = self.W(*pts)
        a, b = [self.P(*p) if isinstance(p[0], str) else p for p in pts[-2:]]
        d = "r" if b[0] > a[0] else "l" if b[0] < a[0] else "d" if b[1] > a[1] else "u"
        self.label(net, end[0], end[1], d)

    def pwr(self, pts, net):
        """Wire a polyline and finish it with a power symbol that continues the last segment."""
        end = self.W(*pts)
        a, b = [self.P(*p) if isinstance(p[0], str) else p for p in pts[-2:]]
        dx = (b[0] > a[0]) - (b[0] < a[0])
        dy = (b[1] > a[1]) - (b[1] < a[1])
        self.power_symbol(net, end[0], end[1], (dx, dy))

    def power_symbol(self, net, x, y, d):
        libid, natural = POWER[net]
        s = self.sym(libid)
        # natural body direction in sheet coords: up rails extend up (0,-1), grounds extend down (0,1)
        nat = (0, -1) if natural == "up" else (0, 1)
        rot = None
        for r in (0, 90, 180, 270):
            lx, ly = rotate(nat[0], -nat[1], r, False)
            if (round(lx), round(-ly)) == d:
                rot = r
        if rot is None:
            raise ValueError("bad power direction %s" % (d,))
        self.pwr_count += 1
        ref = "#PWR%03d" % self.pwr_count
        tx = x + d[0] * 3.5
        ty = y + d[1] * 3.5
        ty += 1.27 if d[1] > 0 else (-1.27 if d[1] < 0 else 0)
        lines = ['\t(symbol (lib_id "%s") (at %s %s %d) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
                 % (libid, fmt(x), fmt(y), rot, uid())]
        lines.append('\t\t(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (ref, fmt(x), fmt(y)))
        lines.append('\t\t(property "Value" "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)))'
                     % (net, fmt(tx + (1.5 if d[0] > 0 else -1.5 if d[0] < 0 else 0)), fmt(ty - (0 if d[1] else 0)), 90 if rot in (90, 270) else 0,
                        "left" if d[0] > 0 else "right" if d[0] < 0 else "left"))
        lines.append('\t\t(pin "1" (uuid "%s"))' % uid())
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))

    def flag(self, x, y):
        self.pwr_count += 1
        ref = "#FLG%03d" % self.pwr_count
        self.sym("power:PWR_FLAG")
        lines = ['\t(symbol (lib_id "power:PWR_FLAG") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
                 % (fmt(x), fmt(y), uid())]
        lines.append('\t\t(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (ref, fmt(x), fmt(y)))
        lines.append('\t\t(property "Value" "PWR_FLAG" (at %s %s 0) (effects (font (size 1.0 1.0))))' % (fmt(x), fmt(y - 3.81)))
        lines.append('\t\t(pin "1" (uuid "%s"))' % uid())
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))
        self.J(x, y)

    def note(self, text, x, y, size=1.27):
        self.body.append('\t(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid "%s"))'
                         % (text.replace('"', "'"), fmt(x), fmt(y), size, size, uid()))

    def box(self, x1, y1, x2, y2):
        self.body.append('\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "%s"))'
                         % (fmt(x1), fmt(y1), fmt(x2), fmt(y2), uid()))

    def render(self):
        libs = []
        for libid, s in self.syms.items():
            node = list(s.node)
            node[1] = Str(libid)
            libs.append("\t\t" + dump(node, 2))
        head = ['(kicad_sch', '\t(version 20250114)', '\t(generator "gen_rev0_sch.py")', '\t(generator_version "1")',
                '\t(uuid "%s")' % ROOT_UUID, '\t(paper "A2")',
                '\t(title_block (title "Sewing machine motor controller, Rev 0") (date "2026-12-24") (rev "0")'
                ' (comment 1 "Generated by tools/gen_rev0_sch.py. Edit the script, not this file.")'
                ' (comment 2 "Nucleo-G491RE logic board, 120 V single-quadrant chopper"))',
                '\t(lib_symbols']
        head += libs
        head.append('\t)')
        tail = ['\t(sheet_instances (path "/" (page "1")))', '\t(embedded_fonts no)', ')']
        return "\n".join(head + self.body + tail) + "\n"


# --------------------------------------------------------------------------------------
# The Rev 0 design
# --------------------------------------------------------------------------------------
R = "Device:R"
C = "Device:C"
CP = "Device:C_Polarized"
FPR = "Resistor_SMD:R_0805_2012Metric"
FPC = "Capacitor_SMD:C_0805_2012Metric"


def decoupling(sh, ref, value, x, y, top_net, bottom_net, fp=FPC, lib=C):
    """A cap hanging between two rails, each end finished with a power symbol."""
    sh.place(lib, ref, value, fp, x, y)
    top = sh.P(ref, 1)
    bot = sh.P(ref, 2)
    sh.pwr([top, (top[0], top[1] - G)], top_net)
    sh.pwr([bot, (bot[0], bot[1] + G)], bottom_net)


def section_a(sh):
    sh.box(15, 22, 262, 100)
    sh.note("A. MAINS INPUT AND DC BUS (hot side, mains referenced)", 18, 28, 2.0)
    sh.place("Connector_Generic:Conn_01x03", "J1", "AC IN: L / N / PE",
             "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 30.48, 55.88, mirror=True)
    l, n, pe = sh.P("J1", 1), sh.P("J1", 2), sh.P("J1", 3)
    sh.place("Device:Thermistor_NTC", "RT1", "NTC 5R 5A", "Capacitor_THT:C_Disc_D14.5mm_W5.0mm_P7.50mm",
             104.14, l[1], rot=90)
    jx = 83.82
    sh.place("Device:Varistor", "RV1", "MOV-14D241K", "Varistor:RV_Disc_D15.5mm_W5.4mm_P7.5mm", jx, l[1] + 12.7,
             extra={"Note": "Pair with a thermal fuse (longevity plan)"})
    sh.place("Device:D_Bridge_+-AA", "BR1", "GBU8J 600V 8A", "Diode_THT:Diode_Bridge_Vishay_GBU", 142.24, l[1] + 12.7,
             tref=(-12.7, -8.89, "center"), tval=(-12.7, -6.35, "center"))
    # L path
    sh.W(l, (jx, l[1]), ("RT1", 1))
    sh.note("Fuse and switch are in the IEC inlet module (off-board); J1 is wired to it.", 18, 94)
    sh.J(jx, l[1])
    sh.W(("RV1", 1), (jx, l[1]))
    sh.W(("RT1", 2), (142.24, l[1]), ("BR1", 3))
    sh.label("L_F", 71.12, l[1], "r")
    sh.flag(91.44, l[1])
    # N path
    yn = 83.82
    nx = n[0] + 10.16
    sh.W(n, (nx, n[1]), (nx, yn), (jx, yn), (142.24, yn), ("BR1", 4))
    sh.J(jx, yn)
    sh.W(("RV1", 2), (jx, yn))
    sh.label("N", 114.3, yn, "r")
    sh.flag(124.46, yn)
    # PE lug
    px = pe[0] + 5.08
    sh.place("Connector_Generic:Conn_01x01", "J6", "PE lug", "Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical",
             px + 7.62, 93.98)
    sh.W(pe, (px, pe[1]), (px, 93.98), ("J6", 1))
    sh.label("PE", px, 88.9, "r")
    # DC side
    bp = sh.P("BR1", 1)
    sh.pwr([bp, (bp[0] + 7.62, bp[1]), (bp[0] + 7.62, bp[1] - 10.16)], "VBUS")
    bm = sh.P("BR1", 2)
    sh.pwr([bm, (bm[0] - 7.62, bm[1]), (bm[0] - 7.62, bm[1] + 7.62)], "HOT_GND")
    sh.place(CP, "C1", "470u 450V snap-in", "Capacitor_THT:CP_Radial_D35.0mm_P10.00mm_SnapIn", 185.42, 66.04,
             extra={"Note": "TDK B43548B5477M060 (450 V, 35 mm dia x 47 mm tall, 3.38 A at 105 C, 3000 h at 105 C). Check 47 mm height. About 10 V p-p ripple at 1.7 A."})
    sh.place(R, "R1", "47k 2W bleeder", "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal", 215.9, 66.04)
    sh.place(C, "C2", "2u2 450V film", "Capacitor_THT:C_Rect_L18.0mm_W11.0mm_P15.00mm_FKS3_FKP3", 241.3, 66.04,
             extra={"Note": "TDK B32672P4225K000 (15 mm pitch). Verify the footprint against the datasheet. Sits next to Q1/D1 for 20 kHz ripple."})
    for ref in ("C1", "R1", "C2"):
        t, b = sh.P(ref, 1), sh.P(ref, 2)
        sh.pwr([t, (t[0], t[1] - 7.62)], "VBUS")
        sh.pwr([b, (b[0], b[1] + 7.62)], "HOT_GND")
    # VBUS has no power-output pin (the bridge pins are passive), so flag it
    t = sh.P("C1", 1)
    sh.flag(t[0], t[1] - 3.81)


def section_b(sh):
    sh.box(15, 104, 262, 214)
    sh.note("B. CHOPPER, CURRENT SENSE AND ISOLATED GATE DRIVE", 18, 110, 2.0)
    sh.place("Connector_Generic:Conn_01x02", "J2", "MOTOR 1=M+ 2=M-",
             "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 30.48, 127, mirror=True)
    m1, m2 = sh.P("J2", 1), sh.P("J2", 2)
    sh.pwr([m1, (m1[0] + 5.08, m1[1]), (m1[0] + 5.08, m1[1] - 7.62)], "VBUS")
    sh.note("J2 pin 1 = M+ (VBUS). Pin 2 = M- (through U3 to Q1 / D1).", 18, 139)
    # optional motor-terminal cap, not fitted: costs about C x V^2 x f in the FET
    cx = m1[0] + 15.24
    sh.place(C, "C27", "1n 630V DNP", "Capacitor_THT:C_Rect_L13.0mm_W4.0mm_P10.00mm_FKS3_FKP3_MKS4", cx, m2[1] - 3.81, dnp=True,
             extra={"Note": "Optional RF cap across the motor terminals. Leave unfitted unless needed; 1 nF costs about 0.5 W (C x V^2 x f). Do not exceed a few nF."})
    ct, cb = sh.P("C27", 1), sh.P("C27", 2)
    sh.pwr([ct, (ct[0], ct[1] - G)], "VBUS")
    sh.J(cb[0], cb[1])
    # current sensor: IN+ left, IN- right
    sh.place(LIB + ":TMCS1123B4A", "U3", "TMCS1123B4AQDVGR", "", 88.9, 134.62,
             extra={"Note": "Footprint is generated in tools/gen_rev0_pcb.py (DVG0010A, HV land pattern, 8.1 mm creepage)"},
             tref=(-17.78, 12.7, "left"), tval=(-17.78, 15.24, "left"))
    a = sh.P("U3", 1)
    c = sh.P("U3", 2)
    lx = a[0] - 3.81
    mid = a[1]
    sh.W(m2, (lx, m2[1]), (lx, mid), a)
    rx = c[0] + 3.81
    sh.W(c, (rx, c[1]))
    sw_x = 160.02
    sh.W((rx, mid), (sw_x, mid))
    sh.J(rx, mid)
    vs, voc = sh.P("U3", 8), sh.P("U3", 9)
    sh.pwr([vs, (vs[0], vs[1] - 5.08)], "+3V3")
    sh.pwr([voc, (voc[0], voc[1] - 5.08)], "+3V3")   # overcurrent threshold input: VS when the comparator is not used
    decoupling(sh, "C3", "100n", vs[0] + 12.7, vs[1] - 2.54, "+3V3", "GND")
    for n in ("3", "4", "7"):                         # GND, and the open-drain ALERT / OC outputs tied low (datasheet: unused -> GND)
        q = sh.P("U3", n)
        sh.pwr([q, (q[0], q[1] + 5.08)], "GND")
    sh.NC("U3", 5)                                    # VREF: leave floating
    sh.NC("U3", 10)
    sh.sigpath([sh.P("U3", 6), (sh.P("U3", 6)[0], sh.P("U3", 6)[1] + 7.62)], "ISENSE")
    # freewheel diode and switch
    sh.place("Device:D", "D1", "STPSC10G065DY SiC 650V 10A", "Package_TO_SOT_THT:TO-220-2_Vertical", sw_x, 124.46, rot=270)
    k, an = sh.P("D1", 1), sh.P("D1", 2)
    sh.pwr([k, (k[0], k[1] - 5.08)], "VBUS")
    sh.W(an, (sw_x, mid))
    sh.sigpath([(sw_x, mid), (sw_x + 7.62, mid)], "VSW")
    sh.J(sw_x, mid)
    # optional RC snubber across the freewheel diode (VBUS to VSW), not fitted
    nx2 = sw_x + 30.48
    sh.place(R, "RS1", "47R 2W DNP", "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal", nx2, 119.38, dnp=True,
             extra={"Note": "Optional snubber with CS1. Start 47 R / 1 nF; about 0.5 W at 20 kHz. Not fitted."})
    sh.place(C, "CS1", "1n 630V DNP", "Capacitor_THT:C_Rect_L13.0mm_W4.0mm_P10.00mm_FKS3_FKP3_MKS4", nx2, 129.54, dnp=True)
    rt2, rb2 = sh.P("RS1", 1), sh.P("RS1", 2)
    ct2, cb2 = sh.P("CS1", 1), sh.P("CS1", 2)
    sh.pwr([rt2, (rt2[0], rt2[1] - G)], "VBUS")
    sh.W(rb2, ct2)
    sh.sigpath([cb2, (cb2[0], cb2[1] + 7.62)], "VSW")
    sh.note("RS1 + CS1: optional RC snubber across D1.", 175, 142)
    sh.note("C27: optional cap across J2. Not fitted.", 175, 145)
    sh.place(LIB + ":SIHP15N50E", "Q1", "SIHP15N50E-GE3 500V", "Package_TO_SOT_THT:TO-220-3_Vertical", sw_x, 149.86,
             extra={"Note": "250 V part on a 165 V bus is thin margin. Consider 300-400 V parts."})
    sh.W((sw_x, mid), ("Q1", 2))
    s = sh.P("Q1", 3)
    sh.pwr([s, (s[0], s[1] + 5.08)], "HOT_GND")
    # gate driver
    ux, uy = 73.66, 175.26
    sh.place(LIB + ":UCC5320SC", "U1", "UCC5320SCDWVR", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", ux, uy)
    vcc1, inp, inn, gnd1 = (sh.P("U1", i) for i in (1, 2, 3, 4))
    sh.pwr([vcc1, (vcc1[0] - 5.08, vcc1[1]), (vcc1[0] - 5.08, vcc1[1] - 7.62)], "+3V3")
    decoupling(sh, "C4", "100n", vcc1[0] - 17.78, vcc1[1] - 7.62, "+3V3", "GND")
    sh.W(inn, (inn[0] - 5.08, inn[1]), (inn[0] - 5.08, gnd1[1]), gnd1)
    sh.pwr([(inn[0] - 5.08, gnd1[1]), (inn[0] - 5.08, gnd1[1] + 5.08)], "GND")
    # PWM input: series resistor from the Nucleo and a pull-down at the driver
    nx = inp[0] - 10.16
    sh.W(inp, (nx, inp[1]))
    sh.J(nx, inp[1])
    sh.place(R, "R5", "10k pulldown", FPR, nx, inp[1] + 8.89)
    r5t, r5b = sh.P("R5", 1), sh.P("R5", 2)
    sh.W((nx, inp[1]), r5t)
    sh.pwr([r5b, (r5b[0], r5b[1] + 3.81)], "GND")
    sh.place(R, "R6", "100R", FPR, nx - 15.24, inp[1], rot=90)
    sh.W((nx, inp[1]), ("R6", 2))
    sh.sigpath([sh.P("R6", 1), (sh.P("R6", 1)[0] - 5.08, inp[1])], "PWM")
    # output side
    vcc2, outh, outl, vee2 = (sh.P("U1", i) for i in (5, 6, 7, 8))
    sh.pwr([vcc2, (vcc2[0] + 5.08, vcc2[1]), (vcc2[0] + 5.08, vcc2[1] - 7.62)], "+15V_ISO")
    sh.pwr([vee2, (vee2[0] + 5.08, vee2[1]), (vee2[0] + 5.08, vee2[1] + 7.62)], "VEE_ISO")   # -5 V off-bias rail from PS2
    gx = outh[0] + 30.48
    y2 = outh[1] - 7.62
    y3 = outl[1] + 7.62
    sh.place(R, "R2", "10R turn-on", FPR, outh[0] + 20.32, y2, rot=90)
    sh.place(R, "R3", "4R7 turn-off", FPR, outl[0] + 20.32, y3, rot=90)
    sh.W(outh, (outh[0] + 10.16, outh[1]), (outh[0] + 10.16, y2), ("R2", 1))
    sh.W(outl, (outl[0] + 10.16, outl[1]), (outl[0] + 10.16, y3), ("R3", 1))
    sh.W(("R2", 2), (gx, y2), (gx, y3))
    sh.W(("R3", 2), (gx, y3))
    sh.place(R, "R4", "10k gate pulldown", FPR, gx, y3 + 11.43)
    sh.W((gx, y3), ("R4", 1))
    r4b = sh.P("R4", 2)
    sh.pwr([r4b, (r4b[0], r4b[1] + 5.08)], "HOT_GND")
    g = sh.P("Q1", 1)
    sh.W((gx, y2), (gx, g[1]), g)
    sh.note("R2, R3, R4: starting values only. Tune with a scope at bring-up.", 20, 211)
    sh.J(gx, y2)
    decoupling(sh, "C5", "1u", gx + 16.51, y3 + 3.81, "+15V_ISO", "HOT_GND")
    decoupling(sh, "C6", "100n", gx + 31.75, y3 + 3.81, "+15V_ISO", "HOT_GND")
    decoupling(sh, "C28", "1u", gx + 47.0, y3 + 3.81, "HOT_GND", "VEE_ISO")
    decoupling(sh, "C29", "100n", gx + 62.2, y3 + 3.81, "HOT_GND", "VEE_ISO")
    # isolated 5 V to 15 V supply for the gate driver
    sh.place(LIB + ":MGJ2D051505SC", "PS2", "MGJ2D051505SC", "Converter_DCDC:Converter_DCDC_Murata_MGJ2DxxxxxxSC_THT", 198.12, 175.26,
             extra={"Note": "Reinforced rating: 150 Vrms working voltage, confirmed on the Murata MGJ2 datasheet 2026-12-27 (barrier sees about 120 Vrms, 132 V high line)"})
    pv, pg = sh.P("PS2", 1), sh.P("PS2", 2)
    # 1.25 A anti-surge fuse in the PS2 input, as the Murata MGJ2 datasheet requires for UL (UL recognised, 125 V or more)
    sh.place("Device:Fuse", "F2", "1.25 A slow blow", "Fuse:Fuse_1812_4532Metric", pv[0] - 7.62, pv[1] - 3.81,
             extra={"Note": "Murata MGJ2D05xxxxSC: anti-surge, UL recognised, 125 V or more, 1.25 A (datasheet fusing table)"})
    f1, f2 = sh.P("F2", 1), sh.P("F2", 2)
    sh.W(f2, pv)
    sh.label("PS2_VIN", f2[0], f2[1], "l")
    sh.flag((f2[0] + pv[0]) / 2, pv[1])   # the fuse is passive, so tell ERC the PS2 input net is powered
    sh.pwr([f1, (f1[0], f1[1] - 5.08)], "+5V")
    sh.pwr([pg, (pg[0] - 5.08, pg[1]), (pg[0] - 5.08, pg[1] + 5.08)], "GND")
    sh.place(C, "C16", "4u7 (input)", FPC, 165.1, 181.61)
    t16, b16 = sh.P("C16", 1), sh.P("C16", 2)
    sh.sigpath([t16, (t16[0], t16[1] - G)], "PS2_VIN")
    sh.pwr([b16, (b16[0], b16[1] + G)], "GND")
    po, p0, pn = sh.P("PS2", 7), sh.P("PS2", 6), sh.P("PS2", 5)
    sh.pwr([po, (po[0] + 7.62, po[1]), (po[0] + 7.62, po[1] - 5.08)], "+15V_ISO")
    sh.pwr([p0, (p0[0] + 5.08, p0[1]), (p0[0] + 5.08, p0[1] + 5.08)], "HOT_GND")
    sh.pwr([pn, (pn[0] + 10.16, pn[1]), (pn[0] + 10.16, pn[1] + 5.08)], "VEE_ISO")
    # unregulated brick: keep it at 10% load or more (spec needs 10-100%) so the output stays near 15 V
    sh.place(R, "R18", "2k2 min load", "Resistor_SMD:R_1206_3216Metric", 233.68, 177.8)
    t, b = sh.P("R18", 1), sh.P("R18", 2)
    sh.pwr([t, (t[0], t[1] - 5.08)], "+15V_ISO")
    sh.pwr([b, (b[0], b[1] + 5.08)], "HOT_GND")
    sh.place(R, "R26", "1k2 min load (-5 V)", "Resistor_SMD:R_1206_3216Metric", 243.84, 177.8)
    t, b = sh.P("R26", 1), sh.P("R26", 2)
    sh.pwr([t, (t[0], t[1] - 5.08)], "HOT_GND")
    sh.pwr([b, (b[0], b[1] + 5.08)], "VEE_ISO")


def section_c(sh):
    sh.box(15, 218, 190, 290)
    sh.note("C. AUX POWER (cold side)", 18, 224, 2.0)
    sh.place(LIB + ":IRM-10-05", "PS1", "IRM-10-5", "Converter_ACDC:Converter_ACDC_MeanWell_IRM-10-xx_THT", 50.8, 250.8)
    sh.sig("PS1", 2, "L_F")
    sh.sig("PS1", 1, "N")
    vo, vm = sh.P("PS1", 4), sh.P("PS1", 3)
    sh.pwr([vo, (vo[0] + 5.08, vo[1]), (vo[0] + 5.08, vo[1] - 7.62)], "+5V")
    sh.pwr([vm, (vm[0] + 7.62, vm[1]), (vm[0] + 7.62, vm[1] + 7.62)], "GND")
    decoupling(sh, "C7", "100u 10V", 88.9, 255.88, "+5V", "GND", fp="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", lib=CP)
    decoupling(sh, "C8", "100n", 104.14, 255.88, "+5V", "GND")
    # earth reference for the isolated cold side: high-value resistor in parallel with a Y2 capacitor to PE
    sh.place(R, "R17", "1M GND-PE bleed", "Resistor_SMD:R_1206_3216Metric", 142.24, 256.54,
             tref=(-3.81, -7.62, "left"), tval=(-3.81, 9.0, "left"))
    sh.place(C, "C15", "4n7 Y2 250VAC", "Capacitor_THT:C_Disc_D7.0mm_W2.5mm_P5.00mm", 152.4, 256.54,
             tref=(2.54, -3.81, "left"), tval=(2.54, 0, "left"))
    rt, ct = sh.P("R17", 1), sh.P("C15", 1)
    yt = rt[1] - 5.08
    sh.W(rt, (rt[0], yt), (ct[0], yt), ct)
    sh.label("PE", (rt[0] + ct[0]) / 2 - 1.27, yt, "r")
    for ref in ("R17", "C15"):
        b = sh.P(ref, 2)
        sh.pwr([b, (b[0], b[1] + 5.08)], "GND")
    sh.note("GND to PE reference", 130, 243)


def node_cell(sh, x, y, pull_ref, cap_ref, net, pull_val="10k", cap_val="100n"):
    """Signal node at (x,y): pull-up to +3V3 above-right, cap to GND below, net label at the right end."""
    sh.place(R, pull_ref, pull_val + " pullup", FPR, x + 10.16, y - 5.08)
    t, bt = sh.P(pull_ref, 1), sh.P(pull_ref, 2)
    sh.pwr([t, (t[0], t[1] - 3.81)], "+3V3")
    sh.W(bt, (bt[0], y), (x, y))
    sh.place(C, cap_ref, cap_val, FPC, x, y + 6.35)
    ct, cb = sh.P(cap_ref, 1), sh.P(cap_ref, 2)
    sh.W((x, y), ct)
    sh.pwr([cb, (cb[0], cb[1] + 3.81)], "GND")
    sh.sigpath([(bt[0], y), (bt[0] + 7.62, y)], net)
    sh.J(x, y)
    sh.J(bt[0], y)


def section_d(sh):
    sh.box(268, 22, 345, 250)
    sh.note("D. PEDAL, TACH", 271, 28, 2.0)
    fpx = "Connector_JST:JST_XH_B%dB-XH-A_1x0%d_P2.50mm_Vertical"
    # pedal
    sh.place("Connector_Generic:Conn_01x03", "J3", "PEDAL", fpx % (3, 3), 275.59, 50.8, mirror=True,
             tref=(-3.81, -8.89, "center"), tval=(-3.81, 12.7, "center"))
    p1, p2, p3 = sh.P("J3", 1), sh.P("J3", 2), sh.P("J3", 3)
    sh.pwr([p1, (p1[0] + 3.81, p1[1]), (p1[0] + 3.81, p1[1] - 5.08)], "+3V3")
    sh.pwr([p3, (p3[0] + 3.81, p3[1]), (p3[0] + 3.81, p3[1] + 5.08)], "GND")
    sh.place(R, "R7", "10k", FPR, p2[0] + 15.24, p2[1], rot=90)
    sh.W(p2, ("R7", 1))
    nx = sh.P("R7", 2)[0] + 6.35
    sh.W(("R7", 2), (nx, p2[1]))
    sh.place(R, "R8", "1M pulldown", FPR, nx, p2[1] + 8.89)
    sh.W((nx, p2[1]), ("R8", 1))
    r8b = sh.P("R8", 2)
    sh.pwr([r8b, (r8b[0], r8b[1] + 3.81)], "GND")
    sh.place(C, "C10", "100n", FPC, nx + 15.24, p2[1] + 8.89)
    sh.W((nx, p2[1]), (nx + 15.24, p2[1]), ("C10", 1))
    sh.J(nx, p2[1])
    cb = sh.P("C10", 2)
    sh.pwr([cb, (cb[0], cb[1] + 3.81)], "GND")
    sh.sigpath([(nx + 15.24, p2[1]), (nx + 20.32, p2[1])], "PEDAL")
    sh.J(nx + 15.24, p2[1])
    # tach: three channels fanned out so no wires cross
    sh.place("Connector_Generic:Conn_01x06", "J4", "TACH + SHIELD", fpx % (6, 6), 275.59, 91.44, mirror=True,
             tref=(-3.81, -12.7, "center"), tval=(-3.81, 16.51, "center"))
    q = [sh.P("J4", i) for i in range(1, 7)]
    sh.pwr([q[0], (q[0][0] + 3.81, q[0][1]), (q[0][0] + 3.81, q[0][1] - 5.08)], "+3V3")
    sh.pwr([q[4], (q[4][0] + 3.81, q[4][1]), (q[4][0] + 3.81, q[4][1] + 5.08)], "GND")
    sh.W(q[5], (q[5][0] + 3.81, q[5][1]))
    sh.J(q[5][0] + 3.81, q[5][1])
    sh.note("J4: 1 3V3, 2 A, 3 B, 4 INDEX, 5 GND, 6 SHIELD.", 271, 36)
    turn = {4: 292.1, 3: 297.18, 2: 302.26}
    rows = {2: 124.46, 3: 160.02, 4: 195.58}
    names = {2: ("R9", "R12", "C11", "TACH_A"), 3: ("R10", "R13", "C12", "TACH_B"), 4: ("R11", "R14", "C13", "INDEX")}
    for pin in (2, 3, 4):
        rs, rp, cc, net = names[pin]
        pt = q[pin - 1]
        ry = rows[pin]
        sh.place(R, rs, "470R", FPR, 314.96, ry, rot=90)
        sh.W(pt, (turn[pin], pt[1]), (turn[pin], ry), (rs, 1))
        xn = sh.P(rs, 2)[0] + 6.35
        sh.W((rs, 2), (xn, ry))
        node_cell(sh, xn, ry, rp, cc, net, cap_val="1n")


def section_e(sh):
    sh.box(348, 22, 415, 232)
    sh.note("E. NUCLEO-G491RE (morpho CN7, CN10)", 351, 28, 2.0)
    fp = "Connector_PinSocket_2.54mm:PinSocket_2x19_P2.54mm_Vertical"
    sh.place(LIB + ":Nucleo64_CN7", "CN7", "Nucleo CN7", fp, 381, 78.74,
             extra={"Note": "Gold-plated sockets and standoffs. 5 V into E5V (JP5 5-6)."})
    sh.place(LIB + ":Nucleo64_CN10", "CN10", "Nucleo CN10", fp, 381, 158.75)
    pwrpins = {"CN7": {6: "+5V", 16: "+3V3", 19: "GND", 20: "GND", 22: "GND"},
               "CN10": {9: "GND", 20: "GND"}}
    sigpins = {"CN7": {28: "ISENSE", 30: "PEDAL", 21: "TACH_B", 35: "VSW_SENSE"},
               "CN10": {23: "PWM", 17: "TACH_A", 25: "INDEX", 19: "FAULT_LED",
                       2: "MODE_UP", 1: "MODE_DOWN", 4: "SET", 12: "STATUS_LED"}}
    merged = {"CN7": [(20, 22)], "CN10": []}
    skip = {"CN7": {20, 22}, "CN10": set()}
    for ref in ("CN7", "CN10"):
        for num, net in pwrpins[ref].items():
            if num in skip[ref]:
                continue
            x, y = sh.P(ref, num)
            d = 1 if num % 2 == 0 else -1
            sh.pwr([(x, y), (x + d * 3.81, y)], net)
        for a1, a2 in merged[ref]:
            p1, p2 = sh.P(ref, a1), sh.P(ref, a2)
            xm = p1[0] + 3.81
            ym = (p1[1] + p2[1]) / 2
            sh.W(p1, (xm, p1[1]), (xm, p2[1]))
            sh.W(p2, (xm, p2[1]))
            sh.J(xm, ym)
            sh.pwr([(xm, ym), (xm + 3.81, ym)], "GND")
        for num, net in sigpins[ref].items():
            sh.sig(ref, num, net)
    # panel LEDs: FAULT and STATUS are on the box, wired through the front-panel header J7 (series resistors stay on the board)
    sh.place(R, "R16", "330R", FPR, 372.7, 190.5, rot=90)
    sh.sig("R16", 1, "FAULT_LED")
    sh.sig("R16", 2, "LED_F_A")
    sh.place(R, "R31", "330R", FPR, 372.7, 200.66, rot=90)
    sh.sig("R31", 1, "STATUS_LED")
    sh.sig("R31", 2, "LED_S_A")
    sh.note("LED_F_A / LED_S_A go to the front-panel header J7 (section F).", 351, 207)
    sh.note("Reserved for Rev 0a field stage: PA6 (CN10-13) field PWM, PA7 (CN10-15) field current.", 351, 216)
    sh.note("Jumpers: JP5 on E5V (5-6),", 351, 220)
    sh.note("JP8 (VREF+) to VDD. Verify.", 351, 224)
    sh.note("Power the 5 V rail before plugging in USB.", 351, 228)


def section_f(sh):
    """One front-panel header for all box switches and LEDs. Placed right of section E on the A2 sheet."""
    sh.box(420, 22, 495, 150)
    sh.note("F. FRONT PANEL (switches and LEDs)", 423, 28, 2.0)
    fpx = "Connector_JST:JST_XH_B%dB-XH-A_1x0%d_P2.50mm_Vertical"
    # J7: 1 UP, 2 DOWN, 3 SET, 4 FAULT LED anode, 5 STATUS LED anode, 6 GND (switch common and LED cathodes)
    sh.place("Connector_Generic:Conn_01x06", "J7", "FRONT PANEL", fpx % (6, 6), 430.53, 132.08, mirror=True,
             tref=(-3.81, -12.7, "center"), tval=(-3.81, 16.51, "center"))
    q = [sh.P("J7", i) for i in range(1, 7)]
    sh.note("J7: 1 UP, 2 DOWN, 3 SET, 4 FAULT anode, 5 STATUS anode, 6 GND.", 423, 36)
    sh.note("Switch centre = FREE; SET to GND.", 423, 40)
    ex = 459.74
    rows = {1: 55.88, 2: 81.28, 3: 106.68}
    names = {1: ("R19", "C17", "MODE_UP"), 2: ("R20", "C18", "MODE_DOWN"), 3: ("R21", "C19", "SET")}
    for pin in (1, 2, 3):
        pt = q[pin - 1]
        off = 2.54 * pin
        sh.W(pt, (pt[0] + off, pt[1]), (pt[0] + off, rows[pin]), (ex, rows[pin]))
        pull, cap, net = names[pin]
        node_cell(sh, ex, rows[pin], pull, cap, net)
    sh.sigpath([q[3], (q[3][0] + 3.81, q[3][1])], "LED_F_A")
    sh.sigpath([q[4], (q[4][0] + 3.81, q[4][1])], "LED_S_A")
    sh.pwr([q[5], (q[5][0] + 3.81, q[5][1]), (q[5][0] + 3.81, q[5][1] + 5.08)], "GND")


def section_g(sh):
    """Armature (switch node) voltage channel: divider on the switch node, AMC0311R isolated amplifier,
    op amp turns the differential output into a 0-3.3 V single-ended signal for the Nucleo ADC."""
    sh.box(15, 300, 215, 398)
    sh.note("G. SWITCH-NODE VOLTAGE SENSE (armature voltage = VBUS - VSW)", 18, 306, 2.0)
    sh.note("Divider ratio 100:1 (2 V at 200 V). Sample VSW in the PWM off-time for VBUS, on-time for ~0; difference = armature voltage.", 18, 311)
    FP1206 = "Resistor_SMD:R_1206_3216Metric"
    sh.place(LIB + ":AMC0311R", "U4", "AMC0311R-Q1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 80.01, 345.44,
             extra={"Note": "Placeholder footprint: the real part is the wide-body DWV SOIC-8. Use TI DWV land pattern; creepage across the barrier matters."})
    pin_vdd1, pin_in, pin_sd, pin_g1 = (sh.P("U4", i) for i in (1, 2, 3, 4))
    iy = pin_in[1]
    dx = 38.1
    r24 = ("R24", iy - 3.81)
    sh.place(R, "R24", "330k", FP1206, dx, iy - 3.81)
    sh.place(R, "R23", "330k", FP1206, dx, iy - 3.81 - 11.43)
    sh.place(R, "R22", "330k", FP1206, dx, iy - 3.81 - 22.86)
    sh.W(("R22", 2), ("R23", 1))
    sh.W(("R23", 2), ("R24", 1))
    t = sh.P("R22", 1)
    sh.sigpath([t, (t[0], t[1] - 5.08)], "VSW")
    sh.place(R, "R25", "10k", FPR, dx, iy + 3.81)
    sh.J(dx, iy)
    cx = dx + 10.16
    sh.place(C, "C20", "22p", FPC, cx, iy + 6.35)
    sh.W((dx, iy), (cx, iy), ("C20", 1))
    sh.J(cx, iy)
    for ref in ("R25", "C20"):
        b = sh.P(ref, 2)
        sh.pwr([b, (b[0], b[1] + 3.81)], "HOT_GND")
    sh.W((cx, iy), pin_in)
    # high-side supply of the amplifier: 15 V -> 3.3 V on the HOT_GND side
    sh.place(LIB + ":L78L33", "U5", "L78L33ACUTR", "Package_TO_SOT_SMD:SOT-89-3", 38.1, 380.0)
    li, lo, lg = sh.P("U5", 3), sh.P("U5", 1), sh.P("U5", 2)
    sh.pwr([li, (li[0] - 5.08, li[1]), (li[0] - 5.08, li[1] - 5.08)], "+15V_ISO")
    sh.pwr([lo, (lo[0] + 5.08, lo[1]), (lo[0] + 5.08, lo[1] - 5.08)], "HOT_3V3")
    sh.pwr([lg, (lg[0], lg[1] + 5.08)], "HOT_GND")
    decoupling(sh, "C23", "330n", 17.78 + 5.08, 385.0, "+15V_ISO", "HOT_GND")
    decoupling(sh, "C24", "100n", 66.04, 385.0, "HOT_3V3", "HOT_GND")
    # amplifier pins
    sh.pwr([pin_vdd1, (pin_vdd1[0] - 5.08, pin_vdd1[1]), (pin_vdd1[0] - 5.08, pin_vdd1[1] - 5.08)], "HOT_3V3")
    decoupling(sh, "C21", "100n", pin_vdd1[0] - 12.7, pin_vdd1[1] - 3.81, "HOT_3V3", "HOT_GND")
    xg = pin_sd[0] - 5.08
    sh.W(pin_sd, (xg, pin_sd[1]), (xg, pin_g1[1]))
    sh.W(pin_g1, (xg, pin_g1[1]))
    sh.J(xg, pin_g1[1])
    sh.pwr([(xg, pin_g1[1]), (xg, pin_g1[1] + 5.08)], "HOT_GND")
    v2, rf, out, g2 = (sh.P("U4", i) for i in (8, 6, 7, 5))
    sh.pwr([v2, (v2[0] + 5.08, v2[1]), (v2[0] + 5.08, v2[1] - 5.08)], "+3V3")
    sh.W(rf, (v2[0] + 5.08, rf[1]), (v2[0] + 5.08, v2[1]))
    sh.J(v2[0] + 5.08, v2[1])
    decoupling(sh, "C22", "100n", v2[0] + 12.7, v2[1] - 14.0, "+3V3", "GND")
    sh.pwr([g2, (g2[0] + 5.08, g2[1]), (g2[0] + 5.08, g2[1] + 5.08)], "GND")
    sh.note("REFIN = +3V3 (the ADC reference). VOUT = VIN / 2.56 V x REFIN: 2 V in gives 2.58 V out.", 100, 368)
    sh.note("VIN below about 0.12 V (VSW below about 12 V) is not linear: the FET-on state is not measured.", 100, 371)
    # output filter and net to the Nucleo
    sh.place(R, "R30", "100R", FPR, out[0] + 15.24, out[1], rot=90)
    a, b = sh.P("R30", 1), sh.P("R30", 2)
    l_, r_ = (a, b) if a[0] < b[0] else (b, a)
    sh.W(out, l_)
    x2 = r_[0] + 6.35
    sh.W(r_, (x2, r_[1]))
    sh.J(x2, r_[1])
    sh.place(C, "C26", "1n", FPC, x2, r_[1] + 6.35)
    sh.W((x2, r_[1]), ("C26", 1))
    b = sh.P("C26", 2)
    sh.pwr([b, (b[0], b[1] + 3.81)], "GND")
    sh.sigpath([(x2, r_[1]), (x2 + 6.35, r_[1])], "VSW_SENSE")
    sh.note("U5: HOT_GND side, powers U4 high side from +15V_ISO.", 18, 394)


def build(sh):
    section_a(sh)
    section_b(sh)
    section_c(sh)
    section_d(sh)
    section_e(sh)
    section_f(sh)
    section_g(sh)
    sh.note("HOT_GND (ground arrow) is the bus negative and floats with the mains. GND (bar) is the isolated cold side. Isolation barriers: PS1, PS2, U1, U3.", 18, 294)


def main():
    lib_text = build_custom_lib()
    open(os.path.join(OUT, LIB + ".kicad_sym"), "w", encoding="utf-8", newline="\n").write(lib_text)
    custom = {c[1]: c for c in find(parse(lib_text), "symbol")}
    sh = Sheet(custom)
    sch = os.path.join(OUT, PROJECT + ".kicad_sch")
    if os.path.exists(sch) and "--force-schematic" not in sys.argv:
        print("schematic NOT written: %s is hand-maintained now (pass --force-schematic to overwrite it)" % sch)
    else:
        build(sh)
        open(sch, "w", encoding="utf-8", newline="\n").write(sh.render())
    table = ('(sym_lib_table\n\t(version 7)\n\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Rev 0 project symbols"))\n)\n'
             % (LIB, LIB))
    open(os.path.join(OUT, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(table)
    print("written")


if __name__ == "__main__":
    main()
