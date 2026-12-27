"""BR1 pin 2 (bridge DC-) sits in a B.Cu pour pocket closed off by the 3 mm VBUS link (y = 104) and the two VBUS
legs down to BR1 pin 1 and D1 pin 1. The router tied it to Q1's source with a 0.5 mm B.Cu + F.Cu run about 48 mm long.
This step removes that run and instead bridges the pocket to the main HOT_GND pour with a wide F.Cu strip over the VBUS
link (vias at both ends), so the bridge return current flows through pour copper.
Run last (after widen_rev0.py), once.  Usage: python -I tools/link_bridge_dcminus.py"""
import json
import os
import subprocess
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
OFF = (40, 30)
mm = pcbnew.ToMM
MM = pcbnew.FromMM
JX, Y_IN, Y_OUT = 44.0, 109.5, 99.0     # jumper column and its ends (board frame)
LADDER = [3.0, 2.5, 2.0, 1.5, 1.0]


def P(x, y):
    return pcbnew.VECTOR2I(MM(x + OFF[0]), MM(y + OFF[1]))


def drc(b):
    for z in b.Zones():
        z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    out = os.path.join(tempfile.gettempdir(), "link_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
    d = json.load(open(out))
    bad = [v for v in d["violations"] if "silk" not in v["type"] and v["type"] != "starved_thermal"]   # starved_thermal is a known GND warning
    return bad, len(d["unconnected_items"])


def main():
    import sys
    b = pcbnew.LoadBoard(PCB)
    stage2 = len(sys.argv) > 1 and sys.argv[1] == "stage2"
    net = b.FindNet("HOT_GND")
    have_strip = any(t.GetNetname() == "HOT_GND" and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.F_Cu and abs(mm(t.GetStart().x) - OFF[0] - JX) < 0.01 for t in b.Tracks())
    # the strip is normally drawn by gen_rev0_pcb.py before routing; this step then only removes the router's run
    # 1. drop the long narrow BR1 -> Q1 run (everything HOT_GND with y > 115.5 and x between BR1 pin 2 and Q1's stub via)
    gone = 0
    for t in ([] if stage2 else list(b.Tracks())):
        if t.GetNetname() != "HOT_GND":
            continue
        s = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()
        e = s if t.Type() == pcbnew.PCB_VIA_T else t.GetEnd()
        ys = (mm(s.y) - OFF[1], mm(e.y) - OFF[1])
        xs = (mm(s.x) - OFF[0], mm(e.x) - OFF[0])
        in_run = min(ys) > 115.5 and max(ys) < 117.5 and 25.0 <= min(xs) and max(xs) <= 74.0
        q1_tail = t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.F_Cu and min(ys) > 115.5 and 72.0 <= min(xs) and max(xs) <= 77.5
        if in_run or q1_tail:   # q1_tail: F.Cu stub left between the run's via and Q1's source pad
            b.Remove(t)
            gone += 1
    if not stage2:
        print("removed", gone, "items of the old run")
        b.Save(PCB)   # Remove() leaves the zone wrappers unusable in this process: continue in a fresh one
        subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "stage2"], check=True)
        return
    if have_strip:
        bad, unc = drc(b)
        print("strip already on the board: %d violations, %d unconnected" % (len(bad), unc))
        return
    # 2. F.Cu strip + vias (only for a board whose strip was not pre-drawn)
    def trk(w):
        t = pcbnew.PCB_TRACK(b)
        t.SetLayer(pcbnew.F_Cu); t.SetStart(P(JX, Y_IN)); t.SetEnd(P(JX, Y_OUT)); t.SetWidth(MM(w)); t.SetNet(net)
        b.Add(t); return t
    t = trk(LADDER[0])
    vias = []
    for y in (Y_IN, Y_IN - 2.0, Y_OUT, Y_OUT + 2.0):   # two rows of two vias at each end
        for dx in (-1.0, 1.0):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(P(JX + dx, y)); v.SetNet(net)
            v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetWidth(MM(1.2)); v.SetDrill(MM(0.6))
            b.Add(v); vias.append(v)
    i = 0
    while True:
        bad, unc = drc(b)
        print("strip %.1f mm: %d violations, %d unconnected" % (LADDER[i], len(bad), unc))
        if not bad and not unc:
            break
        if i == len(LADDER) - 1:
            print([ (v["type"], v["description"]) for v in bad][:6]); break
        i += 1
        t.SetWidth(MM(LADDER[i]))


main()
