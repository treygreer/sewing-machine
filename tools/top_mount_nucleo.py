"""Move the Nucleo sockets CN7 and CN10 from the back (B.Cu, rotated 180) to the top (F.Cu, unrotated) in the existing PCB.
Usage (KiCad's Python): python -I tools/top_mount_nucleo.py
Pad positions are unchanged (they were already the Nucleo's face-up positions, see gen_rev0_pcb.py), so nets and routing are
untouched; only the socket body, silk and 3D side change. Idempotent: does nothing when both are already on F.Cu."""
import os

import pcbnew

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
LIBDIR = os.path.join(KICAD, "share", "kicad", "footprints", "Connector_PinSocket_2.54mm.pretty")
def mirror_footprint(fp):
    """Mirror a library footprint left-right IN PLACE while keeping it on its own layer: pin 2 goes to +x of pin 1 and pin 3
    stays below it. ST's face-up pin numbering for the Nucleo morpho headers (ODB++ of MB1367) is the mirror image of KiCad's
    2x19 header (pin 2 at -x)."""
    c = pcbnew.VECTOR2I(0, 0)
    fp.SetPosition(c)
    fp.SetOrientationDegrees(0)
    for pad in fp.Pads():
        pad.SetPosition(pcbnew.VECTOR2I(-pad.GetX(), pad.GetY()))
    for g in fp.GraphicalItems():
        g.Mirror(c, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetFPID(pcbnew.LIB_ID("", str(fp.GetFPID().GetLibItemName()) + "_NucleoFaceUp"))


board = pcbnew.LoadBoard(PCB)
for old in list(board.GetFootprints()):
    ref = old.GetReference()
    if ref not in ("CN7", "CN10") or old.GetLayer() == pcbnew.F_Cu:
        continue
    # A flip cannot do it, so swap in a fresh library footprint (mirrored, see mirror_footprint) with the same reference,
    # value, schematic link, pad nets and pin 1 position.
    before = {p.GetNumber(): (p.GetX(), p.GetY(), p.GetNetname()) for p in old.Pads()}
    new = pcbnew.FootprintLoad(LIBDIR, str(old.GetFPID().GetLibItemName()))
    mirror_footprint(new)
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetSheetname(old.GetSheetname())
    new.SetSheetfile(old.GetSheetfile())
    new.SetOrientationDegrees(0)
    p1 = [p for p in old.Pads() if p.GetNumber() == "1"][0]
    new.SetPosition(pcbnew.VECTOR2I(p1.GetX(), p1.GetY()))   # the library origin is pin 1
    board.Remove(old)
    board.Add(new)
    for p in new.Pads():
        p.SetNet(board.FindNet(before[p.GetNumber()][2]))
    moved = [p.GetNumber() for p in new.Pads()
             if abs(before[p.GetNumber()][0] - p.GetX()) > 10 or abs(before[p.GetNumber()][1] - p.GetY()) > 10
             or before[p.GetNumber()][2] != p.GetNetname()]
    print(ref, new.GetLayerName(), new.GetOrientationDegrees(), "pads moved or renetted:", moved)
    if moved:
        raise SystemExit("pad positions changed; not saving")
board.Save(PCB)
