"""Write hw/rev0/sewing-rev0.kicad_dru: the DRC rules that keep the Rev 0 board honest.

 - 0.6 mm clearance on the hot power nets (VBUS, /VSW, /L_F, /N, Net-(J2-Pin_2), Net-(BR1-Pad3)). 0.6 mm is the IPC-2221B
   figure for uncoated outer-layer conductors at 101-300 V (from memory, not re-checked), which covers the 187 V peak.
   The rule applies when either item of a pair is on one of these nets.
 - 0.5 mm copper-to-edge and 0.25 mm hole-to-copper minimums.

These used to live in sewing-rev0.kicad_pro (a "Power" net class and the board minimums), but KiCad rewrites that file
whenever it saves and dropped them (2026-12-27). KiCad only reads the .kicad_dru file, so the rules survive.
The router has its own copy of the 0.6 mm figure (tools/route_rev0.py). Run any time; it rewrites the file.
Usage: python -I tools/set_netclasses.py"""
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DRU = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_dru")
NETS = ["VBUS", "/VSW", "/L_F", "/N", "Net-(J2-Pin_2)", "Net-(BR1-Pad3)"]

cond = " || ".join("A.NetName == '%s'" % n for n in NETS)
text = (
    "(version 1)\n"
    '(rule "hot power nets 0.6 mm"\n'
    "  (constraint clearance (min 0.6mm))\n"
    '  (condition "%s"))\n'
    '(rule "copper to board edge 0.5 mm"\n'
    "  (constraint edge_clearance (min 0.5mm)))\n"
    '(rule "copper to hole 0.25 mm"\n'
    "  (constraint hole_clearance (min 0.25mm)))\n" % cond
)
open(DRU, "w", encoding="utf-8", newline="\n").write(text)
print("wrote", DRU, "- 0.6 mm clearance on", ", ".join(NETS))
