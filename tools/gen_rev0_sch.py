"""Generate hw/rev0/sewing-rev0.kicad_sch and the project symbol library.

Run with KiCad's bundled Python so no extra installs are needed:
    "<KiCad>/bin/python.exe" -I tools/gen_rev0_sch.py

Every connection is made by net name: each used pin gets a short wire stub that ends in a
label (or a GND / +3V3 power symbol), so there is no hand routing to maintain.
The pin map comes from hw/rev0/PINMAP.md. Part pinouts were checked against the TI / RECOM
datasheets (see hw/README.md).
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
ROOT_UUID = "da5a1e6a-2605-436b-a30c-1027586d5c0a"  # kept from the Nucleo template
LIB = "sewing-rev0"  # project symbol library nickname

POWER_NETS = {"GND": "power:GND", "+3V3": "power:+3V3"}


def snap(v):
    return round(float(v) / 2.54) * 2.54


def uid():
    return str(uuid.uuid4())


# --------------------------------------------------------------------------------------
# Custom symbols
# --------------------------------------------------------------------------------------
def fmt(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def make_symbol(name, ref, value, footprint, datasheet, desc, left, right, width=15.24):
    """left / right: lists of (number, name, type). Returns an s-expression string."""
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    top = h / 2
    out = []
    out.append('\t(symbol "%s"' % name)
    out.append('\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)')

    def prop(k, v, x, y, hide=False):
        return ('\t\t(property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s))'
                % (k, v, fmt(x), fmt(y), " (hide yes)" if hide else ""))

    out.append(prop("Reference", ref, 0, top + 1.27))
    out.append(prop("Value", value, 0, -top - 1.27))
    out.append(prop("Footprint", footprint, 0, 0, True))
    out.append(prop("Datasheet", datasheet, 0, 0, True))
    out.append(prop("Description", desc, 0, 0, True))
    out.append('\t\t(symbol "%s_0_1"' % name)
    out.append('\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))'
               % (fmt(-width / 2), fmt(top), fmt(width / 2), fmt(-top)))
    out.append('\t\t)')
    out.append('\t\t(symbol "%s_1_1"' % name)
    for side, pins in (("L", left), ("R", right)):
        for i, (num, pname, ptype) in enumerate(pins):
            y = top - 2.54 * (i + 1)
            if side == "L":
                x, ang = -width / 2 - 5.08, 0
            else:
                x, ang = width / 2 + 5.08, 180
            out.append('\t\t\t(pin %s line (at %s %s %d) (length 5.08) (name "%s" (effects (font (size 1.0 1.0)))) (number "%s" (effects (font (size 1.0 1.0)))))'
                       % (ptype, fmt(x), fmt(y), ang, pname, num))
    out.append('\t\t)')
    out.append('\t)')
    return "\n".join(out)


def morpho_pins():
    # UM2505 Rev 7, Table 16. (number, name, type)
    # Types: signals we use -> passive; power -> as noted; everything else -> no_connect.
    cn7 = {
        1: "PC10", 2: "PC11", 3: "PC12", 4: "PD2", 5: "VDD", 6: "E5V", 7: "BOOT0", 8: "GND",
        9: "NC", 10: "NC", 11: "NC", 12: "IOREF", 13: "PA13_SWDIO", 14: "NRST", 15: "PA14_SWCLK",
        16: "3V3", 17: "PA15", 18: "5V", 19: "GND", 20: "GND", 21: "PB7", 22: "GND", 23: "PC13",
        24: "VIN", 25: "PC14", 26: "NC", 27: "PC15", 28: "PA0", 29: "PF0", 30: "PA1", 31: "PF1",
        32: "PA4", 33: "VBAT", 34: "PB0", 35: "PC2", 36: "PC1_PB9", 37: "PC3", 38: "PC0_PA15",
    }
    cn10 = {
        1: "PC9", 2: "PC8", 3: "PB8", 4: "PC6", 5: "PB9", 6: "PC5", 7: "VREFP", 8: "5V_USB_CHGR",
        9: "GND", 10: "NC", 11: "PA5", 12: "PA12", 13: "PA6", 14: "PA11", 15: "PA7", 16: "PB12",
        17: "PB6", 18: "PB11", 19: "PC7", 20: "GND", 21: "PA9", 22: "PB2", 23: "PA8", 24: "PB1",
        25: "PB10", 26: "PB15", 27: "PB4", 28: "PB14", 29: "PB5", 30: "PB13", 31: "PB3", 32: "AGND",
        33: "PA10", 34: "PC4", 35: "PA2_VCP_TX", 36: "NC", 37: "PA3_VCP_RX", 38: "NC",
    }
    used7 = {8: "passive", 16: "power_out", 19: "passive", 20: "passive", 22: "passive",
             24: "power_in", 28: "passive", 30: "passive", 21: "passive"}
    used10 = {9: "passive", 20: "passive", 23: "passive", 17: "passive", 25: "passive",
              29: "passive", 19: "passive"}
    return cn7, used7, cn10, used10


def build_custom_lib():
    cn7, used7, cn10, used10 = morpho_pins()

    def morpho(name, table, used, desc):
        pins_l, pins_r = [], []
        for num in range(1, 39):
            t = used.get(num, "no_connect")
            ent = (str(num), "%s" % table[num], t)
            (pins_l if num % 2 else pins_r).append(ent)
        return make_symbol(name, "CN", name, "", "https://www.st.com/resource/en/user_manual/um2505.pdf",
                           desc, pins_l, pins_r, width=20.32)

    syms = []
    syms.append(morpho("Nucleo64_CN7", cn7, used7,
                       "NUCLEO-G474RE ST morpho CN7 (UM2505 Rev 7 Table 16). Unused pins are no_connect."))
    syms.append(morpho("Nucleo64_CN10", cn10, used10,
                       "NUCLEO-G474RE ST morpho CN10 (UM2505 Rev 7 Table 16). Unused pins are no_connect."))
    # UCC5350SBDR, SOIC-8, TI datasheet SLLSER8J Table 5-1 (S version: OUTH pin 6, OUTL pin 7)
    syms.append(make_symbol(
        "UCC5350SB", "U", "UCC5350SBDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "https://www.ti.com/lit/ds/symlink/ucc5350.pdf", "Isolated single-channel gate driver, split outputs, 8-SOIC",
        [("1", "VCC1", "power_in"), ("2", "IN+", "input"), ("3", "IN-", "input"), ("4", "GND1", "power_in")],
        [("8", "VEE2", "power_in"), ("7", "OUTL", "output"), ("6", "OUTH", "output"), ("5", "VCC2", "power_in")]))
    # TMCS1100A2, SOIC-8, TI datasheet Pin Functions (pins 1,2 IN+ / 3,4 IN-)
    syms.append(make_symbol(
        "TMCS1100A2", "U", "TMCS1100A2", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "https://www.ti.com/lit/ds/symlink/tmcs1100.pdf", "Isolated Hall-effect current sensor, 100 mV/A (A2), SOIC-8",
        [("1", "IN+", "passive"), ("2", "IN+", "passive"), ("3", "IN-", "passive"), ("4", "IN-", "passive")],
        [("8", "VS", "power_in"), ("7", "VOUT", "output"), ("6", "VREF", "output"), ("5", "GND", "power_in")]))
    # RECOM RB-1215S, single output pinout from the RB datasheet: 1 +Vin, 2 -Vin, 5 -Vout, 6 +Vout
    syms.append(make_symbol(
        "RB-1215S", "PS", "RB-1215S", "",
        "https://recom-power.com/pdf/Econoline/RB.pdf", "RECOM 1 W isolated DC/DC 12 V in, 15 V out, SIP-4/6",
        [("1", "+VIN", "power_in"), ("2", "-VIN", "power_in")],
        [("6", "+VOUT", "power_out"), ("5", "-VOUT", "power_out")]))
    # Mean Well IRM-10-12 (AC L / N in, +V / -V out)
    syms.append(make_symbol(
        "IRM-10-12", "PS", "IRM-10-12", "Converter_ACDC:Converter_ACDC_MeanWell_IRM-10-xx_THT",
        "https://www.meanwell.com/Upload/PDF/IRM-10/IRM-10-SPEC.PDF", "Mean Well 10 W AC/DC module, 12 V out",
        [("1", "AC/L", "power_in"), ("2", "AC/N", "power_in")],
        [("3", "-Vo", "power_out"), ("4", "+Vo", "power_out")]))
    # Generic 3-terminal 9 V linear regulator (L7809, TO-220: 1 IN, 2 GND, 3 OUT)
    syms.append(make_symbol(
        "L7809", "U", "L7809CV", "Package_TO_SOT_THT:TO-220-3_Vertical",
        "https://www.st.com/resource/en/datasheet/l78.pdf", "9 V 1.5 A linear regulator, TO-220",
        [("1", "IN", "power_in"), ("2", "GND", "power_in")],
        [("3", "OUT", "power_out")], width=10.16))
    # IRFB4229PBF, TO-220 (1 G, 2 D, 3 S)
    syms.append(make_symbol(
        "IRFB4229", "Q", "IRFB4229PBF", "Package_TO_SOT_THT:TO-220-3_Vertical",
        "https://www.infineon.com/dgdl/irfb4229pbf.pdf", "250 V 46 A N-channel MOSFET, TO-220",
        [("1", "G", "input")], [("2", "D", "passive"), ("3", "S", "passive")], width=10.16))
    body = "\n".join(syms)
    return ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "gen_rev0_sch.py")\n\t(generator_version "1")\n'
            + body + "\n)\n")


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
        self.pins = {}  # number -> (name, type, x, y, angle)
        for p in walk(node, "pin"):
            at = find(p, "at")[0]
            num = str(find(p, "number")[0][1])
            self.pins[num] = (str(find(p, "name")[0][1]), p[1], float(at[1]), float(at[2]), int(float(at[3])))


def get_symbol(libid, custom):
    lib, name = libid.split(":")
    if lib == LIB:
        node = custom[name]
    else:
        node = load_lib(os.path.join(SYMDIR, lib + ".kicad_sym"))[name]
    return Sym(libid, node)


# --------------------------------------------------------------------------------------
# Schematic writer
# --------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, custom):
        self.custom = custom
        self.syms = {}
        self.body = []
        self.counter = 0
        self.refs = {}
        self.nets = {}

    def sym(self, libid):
        if libid not in self.syms:
            self.syms[libid] = get_symbol(libid, self.custom)
        return self.syms[libid]

    def place(self, libid, ref, value, footprint, x, y, nets, ds="~", dnp=False, extra=None):
        s = self.sym(libid)
        x, y = snap(x), snap(y)
        lines = ['\t(symbol (lib_id "%s") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp %s) (uuid "%s")'
                 % (libid, fmt(x), fmt(y), "yes" if dnp else "no", uid())]

        def prop(k, v, dx, dy, hide=False):
            return ('\t\t(property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s))'
                    % (k, v, fmt(x + dx), fmt(y + dy), " (hide yes)" if hide else ""))

        lines.append(prop("Reference", ref, 2.54, -5.08))
        lines.append(prop("Value", value, 2.54, 5.08))
        lines.append(prop("Footprint", footprint, 0, 0, True))
        lines.append(prop("Datasheet", ds, 0, 0, True))
        for k, v in (extra or {}).items():
            lines.append(prop(k, v, 0, 0, True))
        for num in s.pins:
            lines.append('\t\t(pin "%s" (uuid "%s"))' % (num, uid()))
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))
        self.refs[ref] = libid
        for key, net in nets.items():
            self.connect(s, x, y, key, net, ref)

    def connect(self, s, x, y, num, net, ref):
        num = str(num)
        if num not in s.pins:
            raise KeyError("%s has no pin %s" % (ref, num))
        name, ptype, px, py, ang = s.pins[num]
        sx, sy = x + px, y - py  # sheet coordinates (y flipped)
        self.nets.setdefault(net, []).append((ref, num))
        if net == "NC":
            self.body.append('\t(no_connect (at %s %s) (uuid "%s"))' % (fmt(sx), fmt(sy), uid()))
            return
        # outward direction in sheet coordinates
        dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
        # lib angle 90 = pin points up (connection point below body) -> outward is down on sheet (+y)
        ex, ey = sx + dx * 5.08, sy + dy * 5.08
        self.wire(sx, sy, ex, ey)
        if net in POWER_NETS:
            self.power(net, ex, ey, dy)
        else:
            just, rot = {(-1, 0): ("right", 0), (1, 0): ("left", 0), (0, 1): ("left", 270), (0, -1): ("left", 90)}[(dx, dy)]
            self.body.append('\t(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))'
                             % (net, fmt(ex), fmt(ey), rot, just, uid()))

    def wire(self, x1, y1, x2, y2):
        self.body.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'
                         % (fmt(x1), fmt(y1), fmt(x2), fmt(y2), uid()))

    def power(self, net, x, y, dy):
        libid = POWER_NETS[net]
        s = self.sym(libid)
        self.counter += 1
        ref = "#PWR%03d" % self.counter
        lines = ['\t(symbol (lib_id "%s") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
                 % (libid, fmt(x), fmt(y), uid())]
        lines.append('\t\t(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (ref, fmt(x), fmt(y)))
        lines.append('\t\t(property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))))' % (net, fmt(x), fmt(y + (2.54 if net == "GND" else -2.54))))
        lines.append('\t\t(pin "1" (uuid "%s"))' % uid())
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))

    def flag(self, net, x, y):
        """PWR_FLAG on a net, via its own stub + label."""
        x, y = snap(x), snap(y)
        self.counter += 1
        ref = "#FLG%03d" % self.counter
        s = self.sym("power:PWR_FLAG")
        lines = ['\t(symbol (lib_id "power:PWR_FLAG") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
                 % (fmt(x), fmt(y), uid())]
        lines.append('\t\t(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (ref, fmt(x), fmt(y)))
        lines.append('\t\t(property "Value" "PWR_FLAG" (at %s %s 0) (effects (font (size 1.27 1.27))))' % (fmt(x), fmt(y - 3.81)))
        lines.append('\t\t(pin "1" (uuid "%s"))' % uid())
        lines.append('\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
        lines.append('\t)')
        self.body.append("\n".join(lines))
        # PWR_FLAG pin points up (angle 90); put a label on its connection point
        self.body.append('\t(label "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "%s"))'
                         % (net, fmt(x), fmt(y), uid()))

    def note(self, text, x, y, size=1.27):
        self.body.append('\t(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid "%s"))'
                         % (text.replace('"', "'"), fmt(x), fmt(y), size, size, uid()))

    def render(self):
        libs = []
        for libid, s in self.syms.items():
            node = [c for c in s.node]
            node[1] = Str(libid)
            libs.append("\t\t" + dump(node, 2))
        head = ['(kicad_sch', '\t(version 20250114)', '\t(generator "gen_rev0_sch.py")', '\t(generator_version "1")',
                '\t(uuid "%s")' % ROOT_UUID, '\t(paper "A3")',
                '\t(title_block (title "Sewing machine motor controller, Rev 0") (date "2026-12-24") (rev "0")'
                ' (comment 1 "Generated by tools/gen_rev0_sch.py. Do not edit by hand; edit the script.")'
                ' (comment 2 "Nucleo-G474RE logic board, 120 V single-quadrant chopper"))',
                '\t(lib_symbols']
        head += libs
        head.append('\t)')
        tail = ['\t(sheet_instances (path "/" (page "1")))', '\t(embedded_fonts no)', ')']
        return "\n".join(head + self.body + tail) + "\n"


# --------------------------------------------------------------------------------------
# The Rev 0 design
# --------------------------------------------------------------------------------------
def build(sh):
    R = "Device:R"
    C = "Device:C"
    CP = "Device:C_Polarized"
    FP_R = "Resistor_SMD:R_0805_2012Metric"
    FP_C = "Capacitor_SMD:C_0805_2012Metric"
    FP_RTH = "Resistor_THT:R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal"

    # ---------------- Section A: mains, bridge, bus (hot side) ----------------
    sh.note("A. MAINS INPUT AND DC BUS (HOT SIDE, mains referenced)", 20, 20, 2.0)
    sh.place("Connector_Generic:Conn_01x03", "J1", "AC IN L / N / PE", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
             30, 50, {"1": "L_IN", "2": "N", "3": "PE"})
    sh.place("Device:Fuse", "F1", "T2A 250V slow-blow", "Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open", 60, 40, {"1": "L_IN", "2": "L_F"})
    sh.place("Device:Varistor", "RV1", "S14K150 (MOV)", "Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm", 90, 40, {"1": "L_F", "2": "N"},
             extra={"Note": "Pair with a thermal fuse (longevity plan)"})
    sh.place("Device:Thermistor_NTC", "RT1", "NTC 5R 3A", "Resistor_THT:R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal", 120, 40, {"1": "L_F", "2": "L_NTC"})
    sh.place("Device:D_Bridge_+-AA", "BR1", "GBU8J 600V 8A", "Diode_THT:Diode_Bridge_Vishay_GBU", 160, 50,
             {"1": "VBUS", "2": "HOT_GND", "3": "L_NTC", "4": "N"})
    sh.place(CP, "C1", "470u 250V (resize, see notes)", "Capacitor_THT:CP_Radial_D18.0mm_P7.50mm", 200, 50, {"1": "VBUS", "2": "HOT_GND"},
             extra={"Note": "Placeholder. Needs about 400 uF equivalent; 50 uF film was too small."})
    sh.place(R, "R1", "47k 1W bleeder", FP_RTH, 230, 50, {"1": "VBUS", "2": "HOT_GND"})
    sh.place("Device:C", "C2", "1u 250V film", "Capacitor_THT:C_Rect_L13.0mm_W5.0mm_P10.00mm_FKS3_FKP3_MKS4", 255, 50, {"1": "VBUS", "2": "HOT_GND"})
    sh.place("Connector_Generic:Conn_01x01", "J6", "PE LUG", "Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical", 30, 80, {"1": "PE"})
    sh.flag("L_F", 60, 75)
    sh.flag("N", 75, 75)
    sh.flag("VBUS", 90, 75)

    # ---------------- Section B: chopper ----------------
    sh.note("B. CHOPPER, GATE DRIVE, CURRENT SENSE (hot side, gate driver secondary and sensor input)", 20, 100, 2.0)
    sh.place("Connector_Generic:Conn_01x02", "J2", "MOTOR M+ / M-", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
             30, 130, {"1": "VBUS", "2": "MOT_N"})
    sh.place(LIB + ":TMCS1100A2", "U3", "TMCS1100A2", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 80, 130,
             {"1": "MOT_N", "2": "MOT_N", "3": "SW_NODE", "4": "SW_NODE", "5": "GND", "6": "NC", "7": "ISENSE", "8": "+3V3"})
    sh.place(C, "C3", "100n", FP_C, 105, 130, {"1": "+3V3", "2": "GND"})
    sh.place("Device:D", "D1", "C6D10065A SiC 650V 10A", "Package_TO_SOT_THT:TO-220-2_Vertical", 140, 105, {"1": "VBUS", "2": "SW_NODE"})
    sh.place(LIB + ":IRFB4229", "Q1", "IRFB4229PBF", "Package_TO_SOT_THT:TO-220-3_Vertical", 190, 160,
             {"1": "GATE", "2": "SW_NODE", "3": "HOT_GND"},
             extra={"Note": "250 V part on a 165 V bus is thin margin. Consider 300-400 V parts."})
    sh.place(R, "R4", "10k gate pulldown", FP_R, 150, 175, {"1": "GATE", "2": "HOT_GND"})
    sh.place(R, "R2", "10R turn-on", FP_R, 175, 125, {"1": "UCC_OUTH", "2": "GATE"})
    sh.place(R, "R3", "4R7 turn-off", FP_R, 200, 125, {"1": "UCC_OUTL", "2": "GATE"})

    sh.place(LIB + ":UCC5350SB", "U1", "UCC5350SBDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 80, 185,
             {"1": "+3V3", "2": "PWM_IN", "3": "GND", "4": "GND", "5": "+15V_ISO", "6": "UCC_OUTH", "7": "UCC_OUTL", "8": "HOT_GND"})
    sh.place(C, "C4", "100n VCC1", FP_C, 55, 215, {"1": "+3V3", "2": "GND"})
    sh.place(C, "C5", "1u VCC2", FP_C, 110, 215, {"1": "+15V_ISO", "2": "HOT_GND"})
    sh.place(C, "C6", "100n VCC2", FP_C, 125, 215, {"1": "+15V_ISO", "2": "HOT_GND"})
    sh.place(R, "R5", "10k PWM pulldown", FP_R, 40, 185, {"1": "PWM_IN", "2": "GND"})
    sh.place(R, "R6", "100R PWM series", FP_R, 20, 185, {"1": "PWM", "2": "PWM_IN"})
    sh.place(LIB + ":RB-1215S", "PS2", "RB-1215S", "", 160, 195,
             {"1": "+12V_AUX", "2": "GND", "6": "+15V_ISO", "5": "HOT_GND"},
             extra={"Note": "Footprint TODO: SIP, pins 1 +Vin, 2 -Vin, 5 -Vout, 6 +Vout (RECOM RB datasheet)"})

    # ---------------- Section C: aux power ----------------
    sh.note("C. AUX POWER (cold side)", 20, 232, 2.0)
    sh.place(LIB + ":IRM-10-12", "PS1", "IRM-10-12 (or 60 Hz transformer, TBD)", "Converter_ACDC:Converter_ACDC_MeanWell_IRM-10-xx_THT", 40, 255,
             {"1": "L_F", "2": "N", "3": "GND", "4": "+12V_AUX"})
    sh.place(CP, "C7", "47u 25V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 70, 255, {"1": "+12V_AUX", "2": "GND"})
    sh.place(LIB + ":L7809", "U4", "L7809CV (9 V for Nucleo VIN)", "Package_TO_SOT_THT:TO-220-3_Vertical", 110, 255,
             {"1": "+12V_AUX", "2": "GND", "3": "+9V"})
    sh.place(C, "C8", "330n", FP_C, 95, 272, {"1": "+12V_AUX", "2": "GND"})
    sh.place(C, "C9", "100n", FP_C, 145, 272, {"1": "+9V", "2": "GND"})

    # ---------------- Section D: field wiring ----------------
    sh.note("D. PEDAL, TACH, ENABLE, FAULT LED (cold side, SELV)", 230, 100, 2.0)
    sh.place("Connector_Generic:Conn_01x03", "J3", "PEDAL 3V3 / WIPER / GND", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
             240, 130, {"1": "+3V3", "2": "PEDAL_W", "3": "GND"})
    sh.place(R, "R7", "10k", FP_R, 270, 130, {"1": "PEDAL_W", "2": "PEDAL"})
    sh.place(R, "R8", "1M pulldown", FP_R, 290, 130, {"1": "PEDAL", "2": "GND"})
    sh.place(C, "C10", "100n", FP_C, 310, 130, {"1": "PEDAL", "2": "GND"})

    sh.place("Connector_Generic:Conn_01x05", "J4", "TACH +3V3 / GND / A / B / INDEX", "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
             240, 175, {"1": "+3V3", "2": "GND", "3": "HALL_A", "4": "HALL_B", "5": "HALL_IDX"})
    for i, (h, t) in enumerate((("HALL_A", "TACH_A"), ("HALL_B", "TACH_B"), ("HALL_IDX", "INDEX"))):
        x = 262 + i * 30
        sh.place(R, "R%d" % (9 + i), "470R", FP_R, x, 170, {"1": h, "2": t})
        sh.place(R, "R%d" % (12 + i), "10k pullup", FP_R, x + 12, 170, {"1": "+3V3", "2": t})
        sh.place(C, "C%d" % (11 + i), "1n", FP_C, x + 12, 195, {"1": t, "2": "GND"})

    sh.place("Connector_Generic:Conn_01x02", "J5", "ENABLE SWITCH", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
             240, 225, {"1": "ENABLE", "2": "GND"})
    sh.place(R, "R15", "10k pullup", FP_R, 270, 225, {"1": "+3V3", "2": "ENABLE"})
    sh.place(C, "C14", "100n", FP_C, 290, 225, {"1": "ENABLE", "2": "GND"})
    sh.place(R, "R16", "1k", FP_R, 320, 225, {"1": "FAULT_LED", "2": "LED_A"})
    sh.place("Device:LED", "D2", "FAULT (red)", "LED_SMD:LED_0805_2012Metric", 345, 225, {"1": "GND", "2": "LED_A"})

    # ---------------- Section E: Nucleo ----------------
    sh.note("E. NUCLEO-G474RE (CN7, CN10)", 345, 20, 2.0)
    cn_fp = "Connector_PinSocket_2.54mm:PinSocket_2x19_P2.54mm_Vertical"
    sh.place(LIB + ":Nucleo64_CN7", "CN7", "Nucleo CN7", cn_fp, 380, 60,
             {"8": "GND", "16": "+3V3", "19": "GND", "20": "GND", "22": "GND", "24": "+9V", "28": "ISENSE", "30": "PEDAL", "21": "TACH_B"},
             extra={"Note": "Gold-plated sockets and standoffs. 9 V on VIN (7-12 V allowed)."})
    sh.place(LIB + ":Nucleo64_CN10", "CN10", "Nucleo CN10", cn_fp, 380, 140,
             {"9": "GND", "20": "GND", "23": "PWM", "17": "TACH_A", "25": "INDEX", "29": "ENABLE", "19": "FAULT_LED"})
    sh.note("Set Nucleo JP8 (VREF+) to VDD. Verify on the board.", 345, 190)

    # ---------------- Notes ----------------
    sh.note("HOT_GND is the bus negative (mains referenced). GND is the isolated cold side. Isolation barriers: PS1, PS2, U1, U3.", 20, 292)


def main():
    lib_text = build_custom_lib()
    open(os.path.join(OUT, LIB + ".kicad_sym"), "w", encoding="utf-8", newline="\n").write(lib_text)
    custom = {c[1]: c for c in find(parse(lib_text), "symbol")}
    sh = Sheet(custom)
    build(sh)
    open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write(sh.render())
    table = ('(sym_lib_table\n\t(version 7)\n\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Rev 0 project symbols"))\n)\n'
             % (LIB, LIB))
    open(os.path.join(OUT, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(table)
    print("nets:", len(sh.nets))
    for n, pins in sorted(sh.nets.items()):
        if len(pins) < 2 and n != "NC":
            print("  single-ended net:", n, pins)


if __name__ == "__main__":
    main()
