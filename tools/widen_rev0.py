"""Widen the high-current copper on the routed board (run after tools/route_rev0.py).

Each listed net is set to its target width, then DRC (kicad-cli) is run and any segment that causes a clearance
problem is first halved (down to 1.2 mm pieces) so only the stretch beside the obstacle narrows, then stepped down the width
ladder until the board is clean. Vias on these nets are enlarged.
HOT_GND current is carried by the B.Cu pour, which is set to connect solidly (no thermal spokes) to its pads.

    "<KiCad>/bin/python.exe" -I tools/widen_rev0.py
"""
import json
import os
import subprocess
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
LADDER = [3.0, 2.5, 2.0, 1.5, 1.0, 0.75, 0.5]
TARGET = {"VBUS": 3.0, "/VSW": 3.0, "Net-(J2-Pin_2)": 3.0, "Net-(BR1-Pad3)": 1.5, "/L_F": 1.5, "/N": 1.5}
MIN_SPLIT = 1.2    # mm: violating segments longer than this are halved before they are narrowed
VIA = (1.2, 0.6)    # diameter, drill (mm)
mm = pcbnew.ToMM
MM = pcbnew.FromMM


def drc(b):
    for z in b.Zones():
        z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    out = os.path.join(tempfile.gettempdir(), "widen_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
    return json.load(open(out))


def main():
    b = pcbnew.LoadBoard(PCB)
    for z in b.Zones():
        if z.GetNetname() == "HOT_GND":
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    segs = {}
    vias = {}
    shrunk = set()
    for t in b.Tracks():
        n = t.GetNetname()
        if n not in TARGET:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            t.SetWidth(MM(VIA[0]))
            t.SetDrill(MM(VIA[1]))
            vias[t.m_Uuid.AsString()] = t
        else:
            level = min(range(len(LADDER)), key=lambda i: abs(LADDER[i] - TARGET[n]))
            segs[t.m_Uuid.AsString()] = [t, level]
            t.SetWidth(MM(LADDER[level]))
    for it in range(30):
        d = drc(b)
        bad = [v for v in d["violations"] if v["type"] in ("clearance", "hole_clearance", "via_diameter", "annular_width", "copper_edge_clearance", "shorting_items", "solder_mask_bridge", "tracks_crossing", "items_not_allowed")]
        changed = 0
        for v in bad:
            for item in v["items"]:
                via = vias.get(item.get("uuid"))
                if via is not None and item.get("uuid") not in shrunk:   # too big for its neighbours: back to a standard via
                    via.SetWidth(MM(0.8))
                    via.SetDrill(MM(0.4))
                    shrunk.add(item.get("uuid"))
                    changed += 1
                s = segs.get(item.get("uuid"))
                if s and mm(s[0].GetLength()) > MIN_SPLIT:   # a long run: split it so only the stretch next to the obstacle narrows
                    t = s[0]
                    mid = pcbnew.VECTOR2I((t.GetStart().x + t.GetEnd().x) // 2, (t.GetStart().y + t.GetEnd().y) // 2)
                    new = pcbnew.PCB_TRACK(b)
                    new.SetLayer(t.GetLayer())
                    new.SetNetCode(t.GetNetCode())
                    new.SetStart(mid)
                    new.SetEnd(t.GetEnd())
                    new.SetWidth(t.GetWidth())
                    t.SetEnd(mid)
                    b.Add(new)
                    segs[new.m_Uuid.AsString()] = [new, s[1]]
                    changed += 1
                elif s and s[1] < len(LADDER) - 1:
                    s[1] += 1
                    s[0].SetWidth(MM(LADDER[s[1]]))
                    changed += 1
        print("pass", it, "violations", len(bad), "segments narrowed", changed)
        if not bad or not changed:
            break
    d = drc(b)
    print("final: violations", {k: sum(1 for v in d["violations"] if v["type"] == k) for k in {v["type"] for v in d["violations"]}},
          "unconnected", len(d["unconnected_items"]))
    byw = {}
    for t, lvl in segs.values():
        byw.setdefault(t.GetNetname(), {}).setdefault(LADDER[lvl], 0.0)
        byw[t.GetNetname()][LADDER[lvl]] += mm(t.GetLength())
    for n, w in byw.items():
        print(n, {k: round(v) for k, v in sorted(w.items(), reverse=True)}, "mm of track by width")


if __name__ == "__main__":
    main()
