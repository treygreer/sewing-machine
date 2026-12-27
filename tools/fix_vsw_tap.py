"""Narrow the /VSW divider tap at R22 pad 1 to 1.0 mm so the J2 motor-net band beside it can be 3 mm everywhere.
The router leaves a 1.5 mm stub into R22 pad 1 that sits 0.5875 mm from a 3 mm J2 band (0.6 mm needed), so
widen_rev0.py steps the whole band down to 2.0 mm. The divider branch carries ~0.17 mA, so 1.0 mm is plenty.
Run after widen_rev0.py (and before link_bridge_dcminus.py). Does nothing if there is nothing to narrow.
Usage: python -I tools/fix_vsw_tap.py"""
import json
import os
import subprocess
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
mm, MM = pcbnew.ToMM, pcbnew.FromMM


def drc(b):
    for z in b.Zones():
        z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    out = os.path.join(tempfile.gettempdir(), "tap_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
    d = json.load(open(out))
    return [v for v in d["violations"] if "silk" not in v["type"] and v["type"] != "starved_thermal"], len(d["unconnected_items"])


def main():
    b = pcbnew.LoadBoard(PCB)
    pad = [p for p in b.FindFootprintByReference("R22").Pads() if p.GetNetname() == "/VSW"][0]
    px, py = pad.GetX(), pad.GetY()
    tracks = [t for t in b.Tracks() if t.Type() != pcbnew.PCB_VIA_T]
    stubs = [t for t in tracks if t.GetNetname() == "/VSW" and mm(t.GetWidth()) > 1.01 and t.GetLayer() == pcbnew.F_Cu
             and min(abs(t.GetEnd().x - px) + abs(t.GetEnd().y - py), abs(t.GetStart().x - px) + abs(t.GetStart().y - py)) < MM(2.0)]
    if not stubs:
        print("no wide /VSW stub at R22 pad 1: nothing to do")
        return
    for t in stubs:
        t.SetWidth(MM(1.0))
    band = [t for t in tracks if t.GetNetname() == "Net-(J2-Pin_2)" and t.GetLayer() == pcbnew.F_Cu and mm(t.GetWidth()) < 2.99
            and abs(t.GetStart().y - t.GetEnd().y) < MM(0.01)]
    for t in band:
        t.SetWidth(MM(3.0))
    bad, unc = drc(b)
    if bad:   # a /VSW via the router left beside the band sits inside the 0.6 mm clearance: shrink only the vias named in violations
        spots = [(i["pos"]["x"], i["pos"]["y"]) for v in bad for i in v["items"] if i["description"].startswith("Via [/VSW]")]
        shrunk = 0
        for t in b.Tracks():
            if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "/VSW" and mm(t.GetWidth(pcbnew.F_Cu)) > 0.85 \
                    and any(abs(mm(t.GetX()) - x) < 0.05 and abs(mm(t.GetY()) - y) < 0.05 for x, y in spots):
                t.SetWidth(MM(0.8))
                t.SetDrill(MM(0.4))
                shrunk += 1
        if shrunk:
            bad, unc = drc(b)
            print("shrank %d /VSW via(s) to 0.8/0.4 mm" % shrunk)
    print("R22 tap narrowed (%d seg), J2 band widened to 3 mm (%d seg): %d violations, %d unconnected" % (len(stubs), len(band), len(bad), unc))
    for x in bad[:5]:
        print(" ", x["type"], [i["description"][:70] for i in x["items"]])


main()
