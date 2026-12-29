"""One-shot (2026-12-29): U4 (AMC0311R-Q1, DWV wide-body SOIC-8) had the narrow 3.9 mm SOIC-8 placeholder footprint, which
put its barrier-side pads about 5 mm apart. Swap in the DWV land pattern (pads 1.8 x 0.6 mm, 10.9 mm centre to centre,
TI DWV0008A example board layout, same as U1), in the board and in the schematic's footprint field.
With --link, tracks that ended on the old pad centres are joined to the new pads by straight links; by default the pads are left for you to route.
Close KiCad first. Run: "<KiCad>\\bin\\python.exe" -I tools\\swap_u4_footprint.py"""
import os, re, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, "..", "hw", "rev0", "sewing-rev0.kicad_pcb"))
SCH = os.path.normpath(os.path.join(HERE, "..", "hw", "rev0", "sewing-rev0.kicad_sch"))
LIB = r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints\Package_SO.pretty"
NAME = "SOIC-8_7.5x5.85mm_P1.27mm"
OLD, NEW = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Package_SO:" + NAME
b = pcbnew.LoadBoard(PCB)
old = b.FindFootprintByReference("U4")
pos, rot, layer = old.GetPosition(), old.GetOrientationDegrees(), old.GetLayer()
new = pcbnew.FootprintLoad(LIB, NAME)
HALF = pcbnew.FromMM(5.45)
for p in new.Pads():
    q = p.GetFPRelativePosition()
    p.SetFPRelativePosition(pcbnew.VECTOR2I(-HALF if q.x < 0 else HALF, q.y))
new.SetReference("U4"); new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
b.Add(new)
if old.GetLayer() != new.GetLayer(): new.Flip(new.GetPosition(), False)
new.SetOrientationDegrees(rot); new.SetPosition(pos)
oldpads = {p.GetNumber(): (p.GetNetCode(), p.GetPosition()) for p in old.Pads()}
newpads = {p.GetNumber(): p for p in new.Pads()}
for num, p in newpads.items():
    p.SetNetCode(oldpads[num][0])
b.Remove(old)
import sys
links = 0
for num, (code, opos) in (oldpads.items() if '--link' in sys.argv else []):
    npos = newpads[num].GetPosition()
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA" or t.GetNetCode() != code: continue
        for end in (t.GetStart(), t.GetEnd()):
            if abs(end.x - opos.x) < 1000 and abs(end.y - opos.y) < 1000:
                lk = pcbnew.PCB_TRACK(b); lk.SetStart(opos); lk.SetEnd(npos); lk.SetWidth(t.GetWidth()); lk.SetLayer(t.GetLayer()); lk.SetNetCode(code)
                b.Add(lk); links += 1; break
        else: continue
        break
b.Save(PCB)
t = open(SCH, encoding="utf-8").read()
n = t.count(OLD); t = t.replace(OLD, NEW)
open(SCH, "w", encoding="utf-8", newline="").write(t)
print("U4 swapped; link tracks added:", links, "; schematic footprint strings replaced:", n)
