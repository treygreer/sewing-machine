"""Guard the hand-maintained schematic and the project settings before the PCB pipeline runs.

1. NETLIST: exports the netlist of hw/rev0/sewing-rev0.kicad_sch with kicad-cli and compares it with the committed
   reference hw/rev0/netlist.ref.json (every net's pins, every part's value and footprint). Any difference is listed
   and the script exits non-zero. After a deliberate schematic change, run with --update to rewrite the reference
   and commit it together with the schematic.
2. PROJECT: hw/rev0/sewing-rev0.kicad_pro must still hold the 0.6 mm "Power" net class. KiCad rewrites that file
   from its in-memory copy when you save, which silently wiped the class once (2026-12-27): close the KiCad project
   before running the pipeline, and reopen it afterwards.

Usage: "<KiCad>/bin/python.exe" -I tools/check_sources.py [--update]
"""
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
PRO = os.path.join(HW, "sewing-rev0.kicad_pro")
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
    p = json.load(open(PRO, encoding="utf-8"))
    classes = {c.get("name"): c for c in p.get("net_settings", {}).get("classes", [])}
    power = classes.get("Power")
    if not power or abs(power.get("clearance", 0) - 0.6) > 1e-6:
        return ["sewing-rev0.kicad_pro has lost the 0.6 mm Power net class (KiCad saved a stale copy?). Close the KiCad project, "
                "restore the file from git (commit 9d8e47f or later) or run tools/set_netclasses.py, then reopen it."]
    return []


def main():
    cur = export()
    if "--update" in sys.argv:
        json.dump(cur, open(REF, "w", encoding="utf-8", newline="\n"), indent=1, sort_keys=True)
        print("reference updated: %d nets, %d parts" % (len(cur["nets"]), len(cur["parts"])))
        return
    if not os.path.exists(REF):
        raise SystemExit("no reference netlist: run with --update once")
    problems = compare(json.load(open(REF, encoding="utf-8")), cur) + check_project()
    if problems:
        print("check_sources FAILED:")
        for p in problems:
            print("  " + p)
        raise SystemExit(1)
    print("check_sources ok: %d nets, %d parts match the reference; Power net class present" % (len(cur["nets"]), len(cur["parts"])))


main()
