"""Add test-point and mounting-hole symbols to sewing-rev0.kicad_sch (text edit, KiCad closed).

Adds H1-H5 (MountingHole, no net) and TP1,TP3-TP6 (TestPoint on /GATE, /VSW, HOT_GND,
/ISENSE, GND), all excluded from the BOM, in the free area right of the main drawing.
Run with KiCad's python (-I). Refuses to run twice.
"""
import re, sys, uuid

SCH = sys.argv[1]
LIBDIR = sys.argv[2]
ROOT = "da5a1e6a-2605-436b-a30c-1027586d5c0a"

t = open(SCH, encoding="utf-8").read()
if '(lib_id "Connector:TestPoint")' in t:
    sys.exit("already applied")


def grab(path, name):
    s = open(path, encoding="utf-8").read()
    i = s.index('\t(symbol "%s"\n' % name)
    d = 0
    for j in range(i, len(s)):
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                return s[i:j + 1]


def lib_entry(path, name, prefix):
    blk = grab(path, name)
    blk = blk.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (prefix, name), 1)
    return "\t" + blk.replace("\n", "\n\t") + "\n" if not blk.startswith("\t") else blk


tp_lib = grab(LIBDIR + "/Connector.kicad_sym", "TestPoint")
mh_lib = grab(LIBDIR + "/Mechanical.kicad_sym", "MountingHole")
tp_lib = tp_lib.replace('(symbol "TestPoint"', '(symbol "Connector:TestPoint"', 1)
mh_lib = mh_lib.replace('(symbol "MountingHole"', '(symbol "Mechanical:MountingHole"', 1)
# grab() returned text starting at the tab; indent is already as in the library (one tab)
i = t.index("\t(lib_symbols\n") + len("\t(lib_symbols\n")
t = t[:i] + "\t" + tp_lib.lstrip("\t").replace("\n", "\n\t") + "\n\t" + mh_lib.lstrip("\t").replace("\n", "\n\t") + "\n" + t[i:]


def prop(name, val, x, y, hide=False, just=None):
    h = "\t\t\t(hide yes)\n" if hide else ""
    j = "\t\t\t\t(justify %s)\n" % just if just else ""
    return ('\t\t(property "%s" "%s"\n\t\t\t(at %g %g 0)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n%s'
            '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n%s\t\t\t)\n\t\t)\n') % (name, val, x, y, h, j)


def sym(lib, ref, val, fp, x, y, pins):
    u = str(uuid.uuid4())
    s = '\t(symbol\n\t\t(lib_id "%s")\n\t\t(at %g %g 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n' % (lib, x, y)
    s += "\t\t(exclude_from_sim no)\n\t\t(in_bom no)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n"
    s += '\t\t(uuid "%s")\n' % u
    s += prop("Reference", ref, x + 2.54, y - 1.27, just="left")
    s += prop("Value", val, x + 2.54, y + 1.27, just="left")
    s += prop("Footprint", fp, x, y, hide=True)
    s += prop("Datasheet", "~", x, y, hide=True)
    s += prop("Description", "", x, y, hide=True)
    for p in pins:
        s += '\t\t(pin "%s"\n\t\t\t(uuid "%s")\n\t\t)\n' % (p, uuid.uuid4())
    s += ('\t\t(instances\n\t\t\t(project "sewing-rev0"\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(reference "%s")\n'
          '\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n') % (ROOT, ref)
    return s


def label(name, x, y):
    return ('\t(label "%s"\n\t\t(at %g %g 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            '\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "%s")\n\t)\n') % (name, x, y, uuid.uuid4())


def power(lib, val, ref, x, y):
    """GND / GNDREF power symbol placed with its pin on (x,y). Cloned from an existing instance."""
    i = t_orig.index('\t(symbol\n\t\t(lib_id "%s")\n' % lib)
    d = 0
    for j in range(i, len(t_orig)):
        if t_orig[j] == "(":
            d += 1
        elif t_orig[j] == ")":
            d -= 1
            if d == 0:
                break
    b = t_orig[i:j + 1]
    ax, ay = re.search(r"\(at ([\d.]+) ([\d.]+) 0\)", b).groups()
    # property text positions: shift by the same offset
    def shift(m):
        return "(at %g %g 0)" % (float(m.group(1)) + x - float(ax), float(m.group(2)) + y - float(ay))
    b = re.sub(r"\(at ([\d.]+) ([\d.]+) 0\)", shift, b)
    b = re.sub(r'\(property "Reference" "#PWR\d+"', '(property "Reference" "%s"' % ref, b)
    b = re.sub(r'\(reference "#PWR\d+"\)', '(reference "%s")' % ref, b)
    b = re.sub(r'\(uuid "[0-9a-f-]{36}"\)', lambda m: '(uuid "%s")' % uuid.uuid4(), b)
    b = re.sub(r'(\(pin "\d+"\s+\(uuid ")[0-9a-f-]{36}', lambda m: m.group(1) + str(uuid.uuid4()), b)
    assert '"%s"' % val in b, val
    return b + "\n"


t_orig = t
pwr = [int(x) for x in re.findall(r'"#PWR(\d+)"', t)]
nxt = max(pwr) + 1

TPFP = "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm"
MHFP = "MountingHole:MountingHole_3.2mm_M3"
X0, Y0 = 508.0, 299.72
out = ""
# test points in a column: (ref, net, kind)
tps = [("TP1", "GATE", "L"), ("TP3", "VSW", "L"), ("TP5", "ISENSE", "L"), ("TP4", "HOT_GND", "GNDREF"), ("TP6", "GND", "GND")]
out += '\t(text "Test points and mounting holes (PCB-only parts, excluded from the BOM)"\n\t\t(exclude_from_sim no)\n\t\t(at %g %g 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (X0, Y0 - 6, uuid.uuid4())
for k, (ref, net, kind) in enumerate(tps):
    x, y = X0 + 25.4 * k, Y0 + 12.7
    out += sym("Connector:TestPoint", ref, "TestPoint", TPFP, x, y, ["1"])
    if kind == "L":
        out += label(net, x, y)
    else:
        out += ("\t(wire\n\t\t(pts\n\t\t\t(xy %g %g) (xy %g %g)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid \"%s\")\n\t)\n" % (x, y, x, y + 5.08, uuid.uuid4())) + power("power:" + kind, net, "#PWR%03d" % nxt, x, y + 5.08)
        nxt += 1
for k in range(1, 6):
    x, y = X0 + 25.4 * (k - 1), Y0 + 40.64
    out += sym("Mechanical:MountingHole", "H%d" % k, "MountingHole_3.2mm", MHFP, x, y, [])

# insert before sheet_instances
j = t.index("\t(sheet_instances")
t = t[:j] + out + t[j:]
open(SCH, "w", encoding="utf-8", newline="\n").write(t)
print("added", len(tps) + 5, "symbols")
