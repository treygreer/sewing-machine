"""Move the router's B.Cu VBUS run from J2 pin 1 up to C1 away from J2 pin 2 so it can be 3 mm wide.
The router puts it at x = 11.2 mm, 2.4 mm from J2 pin 2, which caps it at 1.5 mm. This shifts the three B.Cu segments
(diagonal out of pin 1, vertical, diagonal into C1) so the vertical sits at x = 12.8 mm, and widens them to 3 mm.
Run after widen_rev0.py (and before link_bridge_dcminus.py). Does nothing if it cannot find the segments.
Usage: python -I tools/fix_vbus_neck.py"""
import json
import os
import subprocess
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
OFF = (40, 30)
mm, MM = pcbnew.ToMM, pcbnew.FromMM
OLD_X, NEW_X, W = 11.2, 12.8, 3.0


def P(x, y):
    return pcbnew.VECTOR2I(MM(x + OFF[0]), MM(y + OFF[1]))


def pt(v):
    return (round(mm(v.x) - OFF[0], 1), round(mm(v.y) - OFF[1], 1))


def drc(b):
    for z in b.Zones():
        z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    out = os.path.join(tempfile.gettempdir(), "neck_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
    d = json.load(open(out))
    return [v for v in d["violations"] if "silk" not in v["type"] and v["type"] != "starved_thermal"], len(d["unconnected_items"])


def main():
    b = pcbnew.LoadBoard(PCB)
    segs = [t for t in b.Tracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == "VBUS" and t.GetLayer() == pcbnew.B_Cu]
    vert = [t for t in segs if pt(t.GetStart())[0] == pt(t.GetEnd())[0] < 14.0 and mm(t.GetLength()) > 10 and mm(t.GetWidth()) < 2.9]
    if len(vert) != 1:
        print("narrow vertical B.Cu VBUS run near J2 not found: nothing to do")
        return
    v = vert[0]
    (_, y0), (_, y1) = pt(v.GetStart()), pt(v.GetEnd())
    before = [t for t in segs if pt(t.GetEnd()) == pt(v.GetStart()) and t is not v]
    after = [t for t in segs if pt(t.GetStart()) == pt(v.GetEnd()) and t is not v]
    if len(before) != 1 or len(after) != 1:
        print("unexpected neighbours: nothing to do")
        return
    a, c = before[0], after[0]
    a_start = a.GetStart()
    a.SetEnd(P(NEW_X, y0 if False else pt(a.GetStart())[1]))   # straight east out of pin 1 at its own y
    v.SetStart(P(NEW_X, pt(a_start)[1])); v.SetEnd(P(NEW_X, y1))
    c.SetStart(P(NEW_X, y1))
    for t in (a, v, c):
        t.SetWidth(MM(W))
    bad, unc = drc(b)
    print("VBUS J2 -> C1 run moved to x = %.1f, %.1f mm wide: %d violations, %d unconnected" % (NEW_X, W, len(bad), unc))
    for x in bad[:5]:
        print(" ", x["type"], [i["description"][:70] for i in x["items"]])


main()
