"""Hand fixes for the routed board (run after tools/route_rev0.py and tools/widen_rev0.py).

These are tied to the current routing and refuse to run if the expected copper is not found.
 1. VBUS link between the bridge/C1/J2 side and the C2/D1 side was a 13.5 mm run at 1.0 mm (it carries the whole motor
    current). Rerouted as 3 mm on B.Cu, going around D1's VSW pad instead of squeezing past it.
 2. U3 (TMCS1100): the fan-out stubs were 0.75 to 1.5 mm. Replaced by small solid F.Cu pours over pins 1-2 (motor
    net) and pins 3-4 (VSW) so each pin pair is joined by wide copper.

    "<KiCad>/bin/python.exe" -I tools/polish_rev0.py
"""
import json
import os
import subprocess
import sys
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
OFF = (40.0, 30.0)
mm = pcbnew.ToMM
MM = pcbnew.FromMM


def pt(x, y):
    return pcbnew.VECTOR2I(MM(x + OFF[0]), MM(y + OFF[1]))


def near(p, x, y, tol=0.15):
    return abs(mm(p.x) - OFF[0] - x) < tol and abs(mm(p.y) - OFF[1] - y) < tol


def vbus_link(b):
    diag = stub = None
    for t in b.Tracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() != "VBUS" or t.GetLayer() != pcbnew.B_Cu:
            continue
        if near(t.GetStart(), 45.9, 100.3) and near(t.GetEnd(), 55.4, 90.8):
            diag = t
        if near(t.GetStart(), 57.5, 90.8) and near(t.GetEnd(), 55.4, 90.8):
            stub = t
    if not diag or not stub:
        sys.exit("VBUS link not found as expected; the routing changed, adjust tools/polish_rev0.py")
    w = MM(3.0)
    diag.SetStart(pt(45.9, 100.3)); diag.SetEnd(pt(51.9, 94.3)); diag.SetWidth(w)
    stub.SetStart(pt(57.5, 90.8)); stub.SetEnd(pt(57.5, 94.3)); stub.SetWidth(w)
    mid = pcbnew.PCB_TRACK(b)
    mid.SetStart(pt(51.9, 94.3)); mid.SetEnd(pt(57.5, 94.3)); mid.SetWidth(w)
    mid.SetLayer(pcbnew.B_Cu); mid.SetNet(diag.GetNet())
    b.Add(mid)


def u3_pours(b):
    u3 = b.FindFootprintByReference("U3")
    pads = {p.GetNumber(): p for p in u3.Pads()}
    x = mm(pads["1"].GetPosition().x) - OFF[0]
    ys = {n: mm(p.GetPosition().y) - OFF[1] for n, p in pads.items()}
    gap = (ys["2"] + ys["3"]) / 2
    for name, net, y0, y1 in (("U3_motor", "Net-(J2-Pin_2)", ys["1"] - 1.3, gap - 0.1), ("U3_vsw", "/VSW", gap + 0.1, ys["4"] + 1.3)):
        z = pcbnew.ZONE(b)
        z.SetLayer(pcbnew.F_Cu)
        z.SetNet(b.FindNet(net))
        z.SetZoneName(name)
        z.SetLocalClearance(MM(0.25))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        ol = z.Outline()
        ol.NewOutline()
        for px, py in ((x - 4.5, y0), (x + 1.0, y0), (x + 1.0, y1), (x - 4.5, y1)):
            ol.Append(MM(px + OFF[0]), MM(py + OFF[1]))
        b.Add(z)


def main():
    b = pcbnew.LoadBoard(PCB)
    if any(z.GetZoneName() == "U3_motor" for z in b.Zones()):
        sys.exit("polish already applied; regenerate (gen, route, widen) before running it again")
    vbus_link(b)
    u3_pours(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    out = os.path.join(tempfile.gettempdir(), "polish_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
    d = json.load(open(out))
    for v in d["violations"]:
        if not v["type"].startswith("silk"):
            print(v["type"], [i["description"][:60] for i in v["items"]])
    print("unconnected:", len(d["unconnected_items"]))
    for v in d["unconnected_items"]:
        print("  ", [i["description"][:60] for i in v["items"]])


if __name__ == "__main__":
    main()
