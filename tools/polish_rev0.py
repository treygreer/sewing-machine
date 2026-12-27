"""Hand fix for the routed board: U3 (TMCS1100) pin pairs.

Small solid F.Cu pours over pins 1-2 (motor net) and pins 3-4 (VSW) so each pin pair is joined by wide copper instead
of the autorouter's thin stubs. Run after tools/route_rev0.py and BEFORE tools/widen_rev0.py (widening then works
against the pours). The VBUS and VSW spine around Q1/D1/BR1 is not patched here any more: it is hand-drawn in
tools/gen_rev0_pcb.py (spine()) before routing.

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


def u3_pours(b):
    u3 = b.FindFootprintByReference("U3")
    pads = {p.GetNumber(): p for p in u3.Pads()}
    x = mm(pads["1"].GetPosition().x) - OFF[0]
    ys = {n: mm(p.GetPosition().y) - OFF[1] for n, p in pads.items()}
    gap = (ys["2"] + ys["3"]) / 2
    # the VSW block extends down and left to meet the 3 mm VSW trunk (replaces a thin diagonal stub)
    for name, net, y0, y1, xl in (("U3_motor", "Net-(J2-Pin_2)", ys["1"] - 1.3, gap - 0.1, x - 4.5), ("U3_vsw", "/VSW", gap + 0.1, ys["4"] + 8.0, x - 8.0)):
        z = pcbnew.ZONE(b)
        z.SetLayer(pcbnew.F_Cu)
        z.SetNet(b.FindNet(net))
        z.SetZoneName(name)
        z.SetLocalClearance(MM(0.25))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        ol = z.Outline()
        ol.NewOutline()
        for px, py in ((xl, y0), (x + 1.0, y0), (x + 1.0, y1), (xl, y1)):
            ol.Append(MM(px + OFF[0]), MM(py + OFF[1]))
        b.Add(z)


def main():
    b = pcbnew.LoadBoard(PCB)
    if any(z.GetZoneName().startswith("U3_") for z in b.Zones()):
        sys.exit("polish already applied; regenerate (gen, route) before running it again")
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
