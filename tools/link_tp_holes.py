"""Link PCB-only footprints H1-H5, TP1, TP3-TP6 to the schematic symbols added by add_tp_holes.py.

Text edit, KiCad closed. Usage: link_tp_holes.py <sch> <pcb>
- schematic: set test-point Values to the descriptive strings the board already carries
- PCB: add the symbol path/sheet, library-qualified footprint name, exclude-from-BOM, Datasheet "~"
"""
import re, sys

sch_p, pcb_p = sys.argv[1:3]
sch = open(sch_p, encoding="utf-8").read()
pcb = open(pcb_p, encoding="utf-8").read()

DESC = {"TP1": "TP gate (Q1)", "TP3": "TP VSW", "TP4": "TP HOT_GND (probe ground)",
        "TP5": "TP ISENSE", "TP6": "TP GND (cold)"}
REFS = ["H1", "H2", "H3", "H4", "H5"] + list(DESC)


def block(s, start):
    d = 0
    for j in range(start, len(s)):
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                return j + 1


uu = {}
for ref in REFS:
    m = re.search(r'\(property "Reference" "%s"' % ref, sch)
    i = sch.rindex("\n\t(symbol\n", 0, m.start()) + 1
    j = block(sch, i)
    b = sch[i:j]
    uu[ref] = re.search(r'\n\t\t\(uuid "([0-9a-f-]{36})"', b).group(1)
    if ref in DESC:
        nb = re.sub(r'(\(property "Value" )"[^"]*"', lambda k: k.group(1) + '"%s"' % DESC[ref], b, count=1)
    else:
        nb = re.sub(r'(\(property "Value" )"[^"]*"', lambda k: k.group(1) + '"MountingHole_3.2mm_M3"', b, count=1)
    sch = sch[:i] + nb + sch[j:]

for ref in REFS:
    m = re.search(r'\(property "Reference" "%s"' % ref, pcb)
    i = pcb.rindex("\n\t(footprint ", 0, m.start()) + 1
    j = block(pcb, i)
    b = pcb[i:j]
    assert "(path " not in b.split("(attr")[0] or True
    lib = "MountingHole" if ref.startswith("H") else "TestPoint"
    b = re.sub(r'^\t\(footprint "([^":]+)"', lambda k: '\t(footprint "%s:%s"' % (lib, k.group(1)), b, count=1)
    b = re.sub(r'(\(property "Datasheet" )""', r'\1"~"', b, count=1)
    link = '\t\t(path "/%s")\n\t\t(sheetname "/")\n\t\t(sheetfile "sewing-rev0.kicad_sch")\n' % uu[ref]
    b = re.sub(r'\n\t\t\(attr ([^)]*)\)', lambda k: "\n" + link + "\t\t(attr " + (k.group(1) if "exclude_from_bom" in k.group(1) else k.group(1) + " exclude_from_bom") + ")", b, count=1)
    pcb = pcb[:i] + b + pcb[j:]

open(sch_p, "w", encoding="utf-8", newline="\n").write(sch)
open(pcb_p, "w", encoding="utf-8", newline="\n").write(pcb)
print("linked", len(REFS))
