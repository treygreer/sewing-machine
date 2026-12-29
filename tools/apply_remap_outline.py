"""One-shot (2026-12-29): apply the MCU pin remap to the board's pad nets, square up the Edge.Cuts rectangle
(x 40..199, y 30..152), put the cold-side mounting holes H2/H4 on the same 5 mm inset as H1/H3, trim the cold GND pour to the edge.
Close KiCad first. Run: "<KiCad>\\bin\\python.exe" -I tools\\apply_remap_outline.py [--apply]"""
import sys, pcbnew
SRC = r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\sewing-rev0.kicad_pcb"
NM = dict((int(x.split()[0]), x.split()[1]) for x in "1 VBAT,2 PC13,3 PC14,4 PC15,5 PF0,6 PF1,7 NRST,8 PA0,9 PA1,10 PA2,11 PA3,12 PA4,13 PA5,14 PA6,15 PA7,16 PB0,17 PB1,18 PB2,19 VSSA,20 VREF,21 VDDA,22 PB10,23 VSS,24 VDD,25 PB11,26 PB12,27 PB13,28 PB14,29 PB15,30 PA8,31 PA9,32 PA10,33 PA11,34 PA12,35 VSS,36 VDD,37 PA13,38 PA14,39 PA15,40 PB3,41 PB4,42 PB5,43 PB6,44 PB7,45 PB8,46 PB9,47 VSS,48 VDD".split(","))
MOVES = {"/MODE_UP": (28, 2), "/MODE_DOWN": (29, 3), "/SET": (31, 4), "/FAULT_LED": (27, 5),
         "/STATUS_LED": (34, 6), "/INDEX": (22, 46), "/VSW_SENSE": (25, 13)}
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(SRC)
u = b.FindFootprintByReference("U6")
pads = {int(p.GetNumber()): p for p in u.Pads()}
for net, (old, new) in MOVES.items():
    ni = b.FindNet(net)
    assert ni is not None and pads[old].GetNetname() == net, net
    pads[new].SetNet(ni)
    nn = pcbnew.NETINFO_ITEM(b, "unconnected-(U6-%s-Pad%d)" % (NM[old], old))
    b.Add(nn)
    pads[old].SetNet(nn)
# outline
for d in b.GetDrawings():
    if d.GetLayerName() != "Edge.Cuts": continue
    s, e = d.GetStart(), d.GetEnd()
    xs, ys = sorted([(s.x, s.y), (e.x, e.y)])
    horiz = s.y == e.y
    if horiz:
        y = mm(30) if abs(pcbnew.ToMM(s.y) - 30) < 1 else mm(152)
        d.SetStart(pcbnew.VECTOR2I(mm(40), y)); d.SetEnd(pcbnew.VECTOR2I(mm(199), y))
    elif abs(pcbnew.ToMM(s.x) - 40) < 1:
        d.SetStart(pcbnew.VECTOR2I(mm(40), mm(30))); d.SetEnd(pcbnew.VECTOR2I(mm(40), mm(152)))
    else:
        d.SetStart(pcbnew.VECTOR2I(mm(199), mm(30))); d.SetEnd(pcbnew.VECTOR2I(mm(199), mm(152)))
for ref, (x, y) in {"H2": (194, 35), "H4": (194, 147)}.items():
    b.FindFootprintByReference(ref).SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
for z in b.Zones():
    if z.GetNetname() == "GND" and not z.GetIsRuleArea():
        o = z.Outline()
        for i in range(o.COutline(0).PointCount()):
            v = o.CVertex(i)
            if v.x > mm(199): o.SetVertex(i, pcbnew.VECTOR2I(mm(199), v.y)) if hasattr(o, "SetVertex") else None
filler = pcbnew.ZONE_FILLER(b)
filler.Fill([z for z in b.Zones() if z.GetNetname() == "GND" and not z.GetIsRuleArea()])
out = SRC if "--apply" in sys.argv else SRC.replace(".kicad_pcb", "_try.kicad_pcb")
b.Save(out); print("saved", out)
