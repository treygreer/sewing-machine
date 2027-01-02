"""Guard the hand-maintained schematic and the project settings before the PCB pipeline runs.

1. NETLIST: exports the netlist of hw/rev0/sewing-rev0.kicad_sch with kicad-cli and compares it with the committed
   reference hw/rev0/netlist.ref.json (every net's pins, every part's value and footprint). Any difference is listed
   and the script exits non-zero. After a deliberate schematic change, run with --update to rewrite the reference
   and commit it together with the schematic.
2. RULES: hw/rev0/sewing-rev0.kicad_dru must hold the 0.6 mm hot-power-net clearance rule. (It used to be a "Power" net
   class in sewing-rev0.kicad_pro, but KiCad rewrote that file on save and dropped it, twice, on 2026-12-27. KiCad only
   reads the .kicad_dru file. tools/set_netclasses.py writes it.)

3. BOM: hw/rev0/BOM.csv (from tools/mk_bom.py) must list the same reference designators as the schematic, with
   matching quantities and, for resistors and capacitors, matching values.

Usage: "<KiCad>/bin/python.exe" -I tools/check_sources.py [--update]
"""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HW = os.path.join(ROOT, "hw", "rev0")
SCH = os.path.join(HW, "sewing-rev0.kicad_sch")
DRU = os.path.join(HW, "sewing-rev0.kicad_dru")
REF = os.path.join(HW, "netlist.ref.json")


def export():
    out = os.path.join(tempfile.gettempdir(), "check_sources.net")
    r = subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "sch", "export", "netlist", "-o", out, SCH], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        raise SystemExit("netlist export failed: " + r.stdout + r.stderr)
    t = open(out, encoding="utf-8").read()
    nets = {}
    for blk in re.split(r"\n\t\t\(net\b", t)[1:]:
        name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
        pins = sorted("%s.%s" % p for p in re.findall(r'\(node\s*\(ref "([^"]*)"\)\s*\(pin "([^"]*)"\)', blk))
        nets[name] = pins
    parts = {}
    for blk in re.split(r"\n\t\t\(comp\b", t)[1:]:
        ref = re.search(r'\(ref "([^"]*)"\)', blk).group(1)
        val = re.search(r'\(value "([^"]*)"\)', blk)
        fp = re.search(r'\(footprint "([^"]*)"\)', blk)
        parts[ref] = [val.group(1) if val else "", fp.group(1) if fp else ""]
    return {"nets": nets, "parts": parts}


def compare(ref, cur):
    problems = []
    rn = {tuple(v): k for k, v in ref["nets"].items() if len(v) > 1}
    cn = {tuple(v): k for k, v in cur["nets"].items() if len(v) > 1}
    for pins in sorted(set(rn) - set(cn)):
        problems.append("net changed or gone: %s %s" % (rn[pins], list(pins)))
    for pins in sorted(set(cn) - set(rn)):
        problems.append("net new or changed: %s %s" % (cn[pins], list(pins)))
    for r in sorted(set(ref["parts"]) | set(cur["parts"])):
        if ref["parts"].get(r) != cur["parts"].get(r):
            problems.append("part %s: %s -> %s" % (r, ref["parts"].get(r), cur["parts"].get(r)))
    return problems


def check_project():
    if not os.path.exists(DRU):
        return ["sewing-rev0.kicad_dru is missing: run tools/set_netclasses.py (it holds the 0.6 mm clearance rule)"]
    t = open(DRU, encoding="utf-8").read()
    if "clearance (min 0.6mm)" not in t or "A.NetName == 'VBUS'" not in t:
        return ["sewing-rev0.kicad_dru has lost the 0.6 mm hot power net rule: run tools/set_netclasses.py"]
    return []


def check_bom(parts):
    """The BOM (hw/rev0/BOM.csv, written by tools/mk_bom.py) must agree with the schematic.
    - every reference designator in the schematic is in the BOM, and every designator in the BOM is in the schematic
      (entries such as "(board)", "(panel)" or "D2 (FAULT)" are off-board items and are skipped);
    - each row's Qty equals the number of references in the row;
    - for resistors and capacitors the schematic value (first word) is one of the row's values."""
    path = os.path.join(HW, "BOM.csv")
    if not os.path.exists(path):
        return ["BOM.csv is missing: run tools/mk_bom.py"]
    problems = []
    seen = {}
    for row in csv.DictReader(open(path, encoding="utf-8", newline="")):
        refs = [r.strip() for r in row["Ref"].split(",")]
        board = [r for r in refs if re.fullmatch(r"[A-Z]{1,3}\d+", r)]
        qty = max(int(row["Sailrite_Qty"] or 0), int(row["Wheel_Qty"] or 0))   # variant rows: one build fits every reference
        if board and len(board) != qty:
            problems.append("BOM row %s: Sailrite_Qty %s / Wheel_Qty %s but %d references" % (row["Ref"], row["Sailrite_Qty"], row["Wheel_Qty"], len(board)))
        words = set(re.split(r"[\s,]+", row["Value"].strip()))
        for r in board:
            if r in seen:
                problems.append("BOM lists %s twice" % r)
            seen[r] = row["Value"]
            sch = parts.get(r)
            if sch is not None and re.fullmatch(r"[RC]\d+", r):   # not RV (MOV) or RT (NTC): their BOM text is a description
                first = sch[0].split()[0] if sch[0].split() else ""
                if first not in words:
                    problems.append("BOM value of %s is '%s' but the schematic has '%s'" % (r, row["Value"], sch[0]))
    for r in sorted(set(seen) - set(parts)):
        problems.append("BOM has %s but the schematic does not" % r)
    for r in sorted(set(parts) - set(seen)):
        if re.fullmatch(r"(H|TP)\d+", r):   # mounting holes and test points are board features, not purchased parts
            continue
        problems.append("schematic has %s but the BOM does not" % r)
    return problems


def main():
    cur = export()
    if "--update" in sys.argv:
        json.dump(cur, open(REF, "w", encoding="utf-8", newline="\n"), indent=1, sort_keys=True)
        print("reference updated: %d nets, %d parts" % (len(cur["nets"]), len(cur["parts"])))
        return
    if not os.path.exists(REF):
        raise SystemExit("no reference netlist: run with --update once")
    problems = compare(json.load(open(REF, encoding="utf-8")), cur) + check_bom(cur["parts"]) + check_project()
    if problems:
        print("check_sources FAILED:")
        for p in problems:
            print("  " + p)
        raise SystemExit(1)
    print("check_sources ok: %d nets, %d parts match the reference; clearance rule file present" % (len(cur["nets"]), len(cur["parts"])))


main()
