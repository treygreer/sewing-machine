"""Finish nets the router left unconnected: join the two closest copper islands of each such net with a short track.
Each candidate (direct, or an L in either order) is tried on a scratch copy and kept only if DRC reports no new
violation and one fewer unconnected item. Run last in the pipeline. Does nothing if nothing is unconnected.
Usage: python -I tools/finish_routes.py"""
import itertools
import json
import os
import re
import subprocess
import tempfile

import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
TMP = os.path.join(tempfile.gettempdir(), "finish_trial.kicad_pcb")
mm, MM = pcbnew.ToMM, pcbnew.FromMM
WIDTH = 0.25


def drc(path):
    out = os.path.join(tempfile.gettempdir(), "finish_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, path], capture_output=True)
    d = json.load(open(out))
    bad = [v for v in d["violations"] if "silk" not in v["type"] and v["type"] not in ("starved_thermal", "courtyards_overlap")]
    return len(bad), d["unconnected_items"]


def islands(b, net):
    """Union-find over the net's track ends, vias and pads; returns list of islands, each a list of (x, y, layer) points."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, c):
        parent[find(a)] = find(c)

    pts = []   # (key, x, y, layer or None for all layers)
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
    for i, p in enumerate(pads):
        pts.append((("pad", i), p.GetX(), p.GetY(), None if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else p.GetLayer()))
    for i, t in enumerate(b.Tracks()):
        if t.GetNetname() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            pts.append((("via", i), t.GetX(), t.GetY(), None))
        else:
            union(("trk", i, 0), ("trk", i, 1))
            pts.append((("trk", i, 0), t.GetStart().x, t.GetStart().y, t.GetLayer()))
            pts.append((("trk", i, 1), t.GetEnd().x, t.GetEnd().y, t.GetLayer()))
    for (k1, x1, y1, l1), (k2, x2, y2, l2) in itertools.combinations(pts, 2):
        if (l1 is None or l2 is None or l1 == l2) and abs(x1 - x2) + abs(y1 - y2) <= MM(0.6):
            if k1[0] in ("pad", "via") or k2[0] in ("pad", "via") or (abs(x1 - x2) + abs(y1 - y2) < MM(0.01)):
                union(k1, k2)
    groups = {}
    for k, x, y, l in pts:
        groups.setdefault(find(k), []).append((x, y, l))
    return list(groups.values())


def candidates(a, c):
    (x1, y1, l1), (x2, y2, l2) = a, c
    layers = [l for l in ([l1] if l1 is not None else [pcbnew.F_Cu, pcbnew.B_Cu]) if l2 is None or l2 == l]
    for layer in layers:
        yield layer, [(x1, y1), (x2, y2)]
        yield layer, [(x1, y1), (x2, y1), (x2, y2)]
        yield layer, [(x1, y1), (x1, y2), (x2, y2)]


def add(b, net, layer, path, vias=False):
    code = b.FindNet(net).GetNetCode()
    if vias:   # layer change: a small via at each end of the run (the run itself is on `layer`)
        for x, y in (path[0], path[-1]):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(x, y))
            v.SetNet(b.FindNet(net))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetWidth(MM(0.8))
            v.SetDrill(MM(0.4))
            b.Add(v)
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        if (xa, ya) == (xb, yb):
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetLayer(layer)
        t.SetNetCode(code)
        t.SetStart(pcbnew.VECTOR2I(xa, ya))
        t.SetEnd(pcbnew.VECTOR2I(xb, yb))
        t.SetWidth(MM(WIDTH))
        b.Add(t)


def main():
    base_bad, unc = drc(PCB)
    nets = sorted({m for u in unc for i in u["items"] for m in re.findall(r"\[(.+?)\]", i["description"])[:1]})
    if not nets:
        print("nothing unconnected")
        return
    for net in nets:
        b = pcbnew.LoadBoard(PCB)
        isl = islands(b, net)
        if len(isl) < 2:
            print(net, ": one island, nothing to join")
            continue
        pairs = sorted(((abs(p[0] - q[0]) + abs(p[1] - q[1]), p, q) for a_, c_ in itertools.combinations(isl, 2) for p in a_ for q in c_), key=lambda r: r[0])
        done = False
        for _, p, q in pairs[:6]:
            tries = [(layer, path, False) for layer, path in candidates(p, q)]
            tries += [(pcbnew.B_Cu if p[2] != pcbnew.B_Cu else pcbnew.F_Cu, path, True) for _, path in candidates(p, q)]
            for layer, path, vias in tries:
                t = pcbnew.LoadBoard(PCB)
                add(t, net, layer, path, vias)
                for z in t.Zones():
                    z.SetNeedRefill(True)
                pcbnew.ZONE_FILLER(t).Fill(t.Zones())
                t.Save(TMP)
                bad, u2 = drc(TMP)
                if bad <= base_bad and len(u2) < len(unc):
                    for z in t.Zones():
                        z.SetNeedRefill(True)
                    t.Save(PCB)
                    print(net, ": joined on", pcbnew.BOARD.GetStandardLayerName(layer), "with", len(path) - 1, "segment(s)")
                    base_bad, unc = bad, u2
                    done = True
                    break
            if done:
                break
        if not done:
            print(net, ": no clean joining track found")
    print("finish_routes: unconnected", len(unc), "violations", base_bad)


main()
