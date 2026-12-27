"""Give the hot-side power nets a 0.6 mm clearance class in hw/rev0/sewing-rev0.kicad_pro, so KiCad's DRC enforces it
(before this, only the 0.2 mm Default class existed and the 0.6 mm figure lived only inside the Freerouting export).
0.6 mm is the IPC-2221B figure for uncoated outer-layer conductors at 101-300 V (from memory, not re-checked), which
covers the 187 V peak on VBUS / VSW. KiCad uses the larger clearance of the two items' classes, so anything beside a
power net also gets 0.6 mm. Run it any time; it rewrites the class and the patterns.
Usage: python -I tools/set_netclasses.py"""
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PRO = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pro")
NETS = ["VBUS", "/VSW", "/L_F", "/N", "Net-(J2-Pin_2)", "Net-(BR1-Pad3)"]

d = json.load(open(PRO, encoding="utf-8"))
ns = d["net_settings"]
default = [c for c in ns["classes"] if c["name"] == "Default"][0]
ns["classes"] = [c for c in ns["classes"] if c["name"] != "Power"]
power = dict(default)
power.update(name="Power", clearance=0.6, track_width=1.0, priority=0)
ns["classes"].append(power)
ns["netclass_patterns"] = [{"netclass": "Power", "pattern": n} for n in NETS]
json.dump(d, open(PRO, "w", encoding="utf-8"), indent=2)
print("Power class (0.6 mm clearance) set for", ", ".join(NETS))
