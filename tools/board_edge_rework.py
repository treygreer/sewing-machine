"""Board outline, wall-edge parts and mounting-hole rework for sewing-rev0.kicad_pcb.

Run with KiCad's python (-I), KiCad closed:  board_edge_rework.py <board.kicad_pcb>

- Outline: x -1..148, y 20..121 (bottom edge y=121 is the enclosure wall; the board touches it).
- Mounting holes H1-H4 on an exact rectangle (4,25) (143,25) (4,116) (143,116); H5 stays on a 1 mm grid.
- Q1, D1 (TO-220, Sil-Pad 0.229 mm behind the tab): pins 3.15 + 0.229 mm inside the wall edge.
- BR1 (GBU, no pad, leads doglegged): pins 3.6 mm inside the wall edge.
- Hot-side keepout strip along the wall widened to 2.0 mm (tracks, vias, pours), tracks follow the moved pads,
  the wide VBUS diagonal is pulled back to clear the strip, all zones refilled.
"""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = pcbnew.FromMM
tomm = pcbnew.ToMM
V = pcbnew.VECTOR2I

WALL = 121.0
X0, X1, Y0 = -1.0, 148.0, 20.0

# --- outline -------------------------------------------------------------
edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
assert len(edges) == 4, len(edges)
want = {
    "top": ((X0, Y0), (X1, Y0)), "bottom": ((X0, WALL), (X1, WALL)),
    "left": ((X0, Y0), (X0, WALL)), "right": ((X1, Y0), (X1, WALL)),
}
for d in edges:
    sx, sy, ex, ey = (tomm(v) for v in (d.GetStartX(), d.GetStartY(), d.GetEndX(), d.GetEndY()))
    horiz = abs(sy - ey) < 1e-6
    if horiz:
        key = "bottom" if abs(sy - WALL) < 1e-6 else "top"
    else:
        key = "left" if sx < 50 else "right"
    (a, c), (e, f) = want[key]
    d.SetStart(V(mm(a), mm(c)))
    d.SetEnd(V(mm(e), mm(f)))

# --- mounting holes ------------------------------------------------------
HOLES = {"H1": (4, 25), "H2": (143, 25), "H3": (4, 116), "H4": (143, 116), "H5": (86, 71)}
for ref, (x, y) in HOLES.items():
    b.FindFootprintByReference(ref).SetPosition(V(mm(x), mm(y)))

# --- wall parts ----------------------------------------------------------
NEW_Y = {"BR1": WALL - 3.6, "Q1": WALL - 0.229 - 3.15, "D1": WALL - 0.229 - 3.15}
old_pads = []  # (net, x, y, newx, newy)
for ref, ny in NEW_Y.items():
    f = b.FindFootprintByReference(ref)
    dy = mm(ny) - f.GetY()
    for p in f.Pads():
        old_pads.append((p.GetNetname(), p.GetX(), p.GetY(), p.GetX(), p.GetY() + dy))
    f.SetY(mm(ny))

TOL = mm(0.02)
def retarget(t, getter, setter):
    pt = getter()
    for net, ox, oy, nx, ny in old_pads:
        if t.GetNetname() == net and abs(pt.x - ox) <= TOL and abs(pt.y - oy) <= TOL:
            setter(V(nx, ny))
            return True
    return False

moved = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    moved += retarget(t, t.GetStart, t.SetStart)
    moved += retarget(t, t.GetEnd, t.SetEnd)
print("track ends moved", moved)

# pull the 4 mm VBUS diagonal back so its round end clears the 2 mm wall strip
J_OLD, J_NEW = (15.0, 117.5), (14.5, 117.0)
fixed = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA" or t.GetNetname() != "VBUS":
        continue
    for get, setp in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        p = get()
        if abs(tomm(p.x) - J_OLD[0]) < 0.02 and abs(tomm(p.y) - J_OLD[1]) < 0.02:
            setp(V(mm(J_NEW[0]), mm(J_NEW[1])))
            fixed += 1
print("junction ends moved", fixed)

# --- wall keepout strip (hot side) --------------------------------------
strip = None
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetZoneName() == "moat":
        o = z.Outline().Outline(0)
        ys = [tomm(o.CPoint(i).y) for i in range(o.PointCount())]
        xs = [tomm(o.CPoint(i).x) for i in range(o.PointCount())]
        if min(xs) < 0 and max(ys) > 120.5 and min(ys) > 119.5:   # the -1..93 x 120..121 strip
            strip = z
assert strip is not None
o = strip.Outline().Outline(0)
for i in range(o.PointCount()):
    p = o.CPoint(i)
    x = X0 if tomm(p.x) < 0 else tomm(p.x)
    y = WALL - 2.0 if tomm(p.y) < 120.5 else WALL
    o.SetPoint(i, V(mm(x), mm(y)))

# --- refill ---------------------------------------------------------------
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("saved")
