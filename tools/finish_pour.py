"""Bridge separate B.Cu HOT_GND pour regions that the router's signal tracks have walled apart.

HOT_GND is not autorouted: every SMD pad has a via down to the B.Cu pour (tools/gen_rev0_pcb.py) and THT pads connect
through their barrels. Signal tracks the router puts on B.Cu can split the pour into regions that nothing else joins.
While DRC reports unconnected items, this finds the closest spots between pairs of pour regions and tries a via in each
region joined by a short F.Cu track (straight, or an L either way), nearest first. A bridge is kept only if DRC shows no
new violation and fewer unconnected items. Run last in the pipeline. Does nothing if nothing is unconnected.
Usage: python -I tools/finish_pour.py"""
import itertools
import json
import os
import subprocess
import tempfile

import numpy as np
import pcbnew

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
TMP = os.path.join(tempfile.gettempdir(), "finish_pour_trial.kicad_pcb")
mm = pcbnew.ToMM
MM = lambda v: pcbnew.FromMM(float(v))
GRID, MAX_GAP, PER_PAIR, ROUNDS = 1.0, 15.0, 5, 4


def drc(path):
    out = os.path.join(tempfile.gettempdir(), "finish_pour_drc.json")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, path], capture_output=True)
    d = json.load(open(out))
    bad = [v for v in d["violations"] if "silk" not in v["type"] and v["type"] not in ("starved_thermal", "courtyards_overlap")]
    return len(bad), len(d["unconnected_items"])


def fill(b):
    for z in b.Zones():
        z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    return [z for z in b.Zones() if z.GetNetname() == "HOT_GND"][0].GetFilledPolysList(pcbnew.B_Cu)


def region_points(b):
    """Grid points (mm, board frame offset included) at least 0.9 mm inside each pour region."""
    poly = fill(b)
    inner = pcbnew.SHAPE_POLY_SET(poly)
    inner.Deflate(MM(0.9), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.05))
    bb = inner.BBox()
    x0, x1, y0, y1 = mm(bb.GetLeft()), mm(bb.GetRight()), mm(bb.GetTop()), mm(bb.GetBottom())
    pts = {i: [] for i in range(inner.OutlineCount())}
    for x in np.arange(x0, x1, GRID):
        for y in np.arange(y0, y1, GRID):
            p = pcbnew.VECTOR2I(MM(x), MM(y))
            for i in pts:
                if inner.Contains(p, i):
                    pts[i].append((x, y))
                    break
    return {i: np.array(v) for i, v in pts.items() if len(v) > 0}


def candidate_bridges(regions):
    out = []
    for a, b in itertools.combinations(regions, 2):
        A, B = regions[a], regions[b]
        d = np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1))
        picked = []
        for k in np.argsort(d, axis=None):
            i, j = divmod(int(k), d.shape[1])
            if d[i, j] > MAX_GAP:
                break
            if all(np.hypot(*(A[i] - A[pi])) > 2.5 or np.hypot(*(B[j] - B[pj])) > 2.5 for pi, pj in picked):
                picked.append((i, j))
                out.append((float(d[i, j]), (float(A[i][0]), float(A[i][1])), (float(B[j][0]), float(B[j][1]))))
            if len(picked) >= PER_PAIR:
                break
    return sorted(out)


def trial(pa, pb, shape):
    t = pcbnew.LoadBoard(PCB)
    net = t.FindNet("HOT_GND")
    (xa, ya), (xb, yb) = pa, pb
    path = [(xa, ya), (xb, yb)] if shape == 0 else [(xa, ya), (xb, ya), (xb, yb)] if shape == 1 else [(xa, ya), (xa, yb), (xb, yb)]
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        if (x0, y0) == (x1, y1):
            continue
        tr = pcbnew.PCB_TRACK(t)
        tr.SetLayer(pcbnew.F_Cu)
        tr.SetNet(net)
        tr.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
        tr.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        tr.SetWidth(MM(0.5))
        t.Add(tr)
    for x, y in (pa, pb):
        v = pcbnew.PCB_VIA(t)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetNet(net)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(MM(0.8))
        v.SetDrill(MM(0.4))
        t.Add(v)
    fill(t)
    t.Save(TMP)
    return t, drc(TMP)


def main():
    base_bad, base_unc = drc(PCB)
    for rnd in range(ROUNDS):
        if not base_unc:
            break
        regions = region_points(pcbnew.LoadBoard(PCB))
        cands = candidate_bridges(regions)
        print("round", rnd + 1, ":", len(regions), "pour regions,", len(cands), "bridge candidates, unconnected", base_unc)
        done = False
        for d, pa, pb in cands:
            for shape in (0, 1, 2):
                t, (bad, unc) = trial(pa, pb, shape)
                if bad <= base_bad and unc < base_unc:
                    t.Save(PCB)
                    print("  bridge (%.1f, %.1f) -> (%.1f, %.1f), %.1f mm: unconnected %d -> %d" % (pa[0] - 40, pa[1] - 30, pb[0] - 40, pb[1] - 30, d, base_unc, unc))
                    base_bad, base_unc = bad, unc
                    done = True
                    break
            if done:
                break
        if not done:
            print("  no clean bridge found")
            break
    print("finish_pour: unconnected", base_unc, "violations", base_bad)


main()
