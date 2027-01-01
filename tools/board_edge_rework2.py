"""Follow-up to board_edge_rework.py: trim D1 track ends out of the 2 mm wall strip and nudge the
HOT_GND 4 mm run 0.1 mm away from BR1 pad 1 (BR1 moved 0.1 mm up). Refills zones. KiCad closed."""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm, tomm, V = pcbnew.FromMM, pcbnew.ToMM, pcbnew.VECTOR2I

def near(p, x, y, tol=0.03):
    return abs(tomm(p.x) - x) < tol and abs(tomm(p.y) - y) < tol

n = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    net, lay = t.GetNetname(), t.GetLayerName()
    # D1 pad tracks: end the round cap at y=117.4 (bottom 118.9)
    if net == "/VSW" and lay == "B.Cu" and abs(tomm(t.GetStartX()) - 51.42) < 0.03 and abs(tomm(t.GetEndX()) - 51.42) < 0.03:
        for get, setp in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            if tomm(get().y) > 117.5:
                setp(V(get().x, mm(117.4))); n += 1
    if net == "VBUS" and lay == "F.Cu" and abs(tomm(t.GetStartX()) - 56.5) < 0.03 and abs(tomm(t.GetEndX()) - 56.5) < 0.03:
        for get, setp in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            if tomm(get().y) > 117.5:
                setp(V(get().x, mm(117.4))); n += 1
    # HOT_GND run near BR1 pad 1
    if net == "HOT_GND" and lay == "B.Cu":
        for get, setp in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            p = get()
            if near(p, 22.02, 112.9) or near(p, 18.5, 112.9):
                setp(V(p.x, mm(112.8))); n += 1
print("ends moved", n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("saved")
