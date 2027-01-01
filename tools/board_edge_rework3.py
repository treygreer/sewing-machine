"""Second follow-up: left edge to x=-2.5 so the VBUS copper (0.5 mm from the old edge) keeps 2.0 mm;
move BR1 reference text off the wall edge; refill. KiCad closed."""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm, tomm, V = pcbnew.FromMM, pcbnew.ToMM, pcbnew.VECTOR2I
NEWX = -2.5

for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    for get, setp in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
        p = get()
        if abs(tomm(p.x) + 1.0) < 1e-6:
            setp(V(mm(NEWX), p.y))

for z in b.Zones():
    if z.GetIsRuleArea() and z.GetZoneName() == "moat":
        o = z.Outline().Outline(0)
        for i in range(o.PointCount()):
            p = o.CPoint(i)
            if abs(tomm(p.x) + 1.0) < 1e-6:
                o.SetPoint(i, V(mm(NEWX), p.y))

t = b.FindFootprintByReference("BR1").Reference()
t.SetPosition(V(mm(25.04), mm(114.3)))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("saved")
