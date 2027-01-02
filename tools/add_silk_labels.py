"""Add the pin and polarity silkscreen labels from hw/rev0/silk-labels.md to a COPY of the board.

The label list matches the board as hand-finished on 2027-01-01 (1.2 mm / 0.15 mm text, J7 shortened,
J9 and J6 added), so on the current board a run adds nothing.

Run with KiCad's python (it has pcbnew), isolated:

    "C:/Users/tgreer/AppData/Local/Programs/KiCad/10.0/bin/python.exe" -I tools/add_silk_labels.py

By default it reads hw/rev0/sewing-rev0.kicad_pcb and writes hw/rev0/sewing-rev0-labels.kicad_pcb.
The source board is never written. Close the board in KiCad first or save it, so the copy has your
latest layout. Pass a different input and output as the two arguments. Re-running overwrites the copy.

Every label is checked before it is added: a label that would sit on a pad or on another footprint's
outline, or within 0.6 mm of the board edge, is skipped and reported, so moved parts do not get text
stamped over them. Coordinates are the ones in silk-labels.md (board coordinates, mm, text centre).
"""
import math
import os
import sys

import pcbnew

mm = pcbnew.ToMM
fmm = pcbnew.FromMM

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD_DIR = os.path.join(HERE, "..", "hw", "rev0")
SRC = os.path.join(BOARD_DIR, "sewing-rev0.kicad_pcb")
DST = os.path.join(BOARD_DIR, "sewing-rev0-labels.kicad_pcb")

# (ref the label belongs to, text, x, y, rotation degrees, height mm, stroke mm)
LABELS = [
    ("J1", "N", 12.3, 90.8, 0, 1.2, 0.15),
    ("J1", "L", 12.3, 104.2, 0, 1.2, 0.15),
    ("J2", "M+", 1.5, 66.0, 0, 1.2, 0.15),
    ("J2", "M-", 1.0, 60.0, 0, 1.2, 0.15),
    ("J9", "C+", 1.0, 51.5, 0, 1.2, 0.15),
    ("J9", "C-", 1.0, 46.0, 0, 1.2, 0.15),
    ("J6", "GROUND", 130.5, 39.7, 0, 1.2, 0.15),
    ("J6", "GROUND", 130.5, 34.0, 0, 1.2, 0.15),
    ("J3", "3V3", 142.0, 67.7, 0, 1.2, 0.15),
    ("J3", "GND", 142.0, 54.3, 0, 1.2, 0.15),
    ("J4", "3V3", 125.5, 114.65, 90, 1.2, 0.15),
    ("J4", "A", 128.0, 113.7, 90, 1.2, 0.15),
    ("J4", "B", 130.5, 113.7, 90, 1.2, 0.15),
    ("J4", "IDX", 133.0, 114.65, 90, 1.2, 0.15),
    ("J4", "GND", 135.5, 114.65, 90, 1.2, 0.15),
    ("J4", "GND", 138.0, 114.65, 90, 1.2, 0.15),
    ("J7", "U", 128.5, 57.3, 0, 1.2, 0.15),
    ("J7", "D", 126.0, 57.3, 0, 1.2, 0.15),
    ("J7", "S", 123.5, 57.3, 0, 1.2, 0.15),
    ("J7", "F+", 121.0, 57.3, 0, 1.2, 0.15),
    ("J7", "S+", 118.5, 57.3, 0, 1.2, 0.15),
    ("J7", "G", 116.0, 57.3, 0, 1.2, 0.15),
    ("BR1", "+", 17.42, 113.8, 0, 1.2, 0.15),
    ("BR1", "~", 22.5, 113.8, 0, 1.2, 0.15),
    ("BR1", "~", 27.58, 113.8, 0, 1.2, 0.15),
    ("BR1", "-", 32.66, 113.8, 0, 1.2, 0.15),
    ("C1", "+", 40.0, 70.0, 0, 1.2, 0.15),
]

# board outline (Edge.Cuts), see the PCB: x -2.5..148, y 20..121
EDGE = (-2.5, 20.0, 148.0, 121.0)
EDGE_CLEAR = 0.6


def text_box(text, x, y, rot, h):
    """Approximate bounding box of the text: about 0.95 h per character, h tall."""
    length = 0.95 * h * len(text) + 0.1
    w, t = (length, h) if rot % 180 == 0 else (h, length)
    return x - w / 2, y - t / 2, x + w / 2, y + t / 2


def blocked_by(board, ref, box):
    x0, y0, x1, y1 = box
    if x0 < EDGE[0] + EDGE_CLEAR or y0 < EDGE[1] + EDGE_CLEAR or x1 > EDGE[2] - EDGE_CLEAR or y1 > EDGE[3] - EDGE_CLEAR:
        return "board edge"
    for fp in board.GetFootprints():
        bb = fp.GetBoundingBox(False, False)
        if fp.GetReference() != ref and not (
            x1 < mm(bb.GetLeft()) or x0 > mm(bb.GetRight()) or y1 < mm(bb.GetTop()) or y0 > mm(bb.GetBottom())
        ):
            return "footprint " + fp.GetReference()
        for pad in fp.Pads():
            q = pad.GetBoundingBox()
            if not (
                x1 < mm(q.GetLeft()) - 0.2 or x0 > mm(q.GetRight()) + 0.2
                or y1 < mm(q.GetTop()) - 0.2 or y0 > mm(q.GetBottom()) + 0.2
            ):
                return "pad %s.%s" % (fp.GetReference(), pad.GetNumber())
    return None


def main(argv):
    src = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath(SRC)
    dst = os.path.abspath(argv[2]) if len(argv) > 2 else os.path.abspath(DST)
    if os.path.normcase(src) == os.path.normcase(dst):
        sys.exit("refusing to write over the source board")
    board = pcbnew.LoadBoard(src)
    existing = {
        (d.GetText(), round(mm(d.GetX()), 1), round(mm(d.GetY()), 1))
        for d in board.GetDrawings()
        if d.GetClass() == "PCB_TEXT"
    }
    added, skipped = 0, []
    for ref, text, x, y, rot, h, stroke in LABELS:
        if board.FindFootprintByReference(ref) is None:
            skipped.append((ref, text, "no such footprint"))
            continue
        if (text, round(x, 1), round(y, 1)) in existing:
            skipped.append((ref, text, "already on the board"))
            continue
        why = blocked_by(board, ref, text_box(text, x, y, rot, h))
        if why:
            skipped.append((ref, text, why))
            continue
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(fmm(x), fmm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(fmm(h), fmm(h)))
        t.SetTextThickness(fmm(stroke))
        t.SetTextAngleDegrees(rot)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetMirrored(False)
        board.Add(t)
        added += 1
    pcbnew.SaveBoard(dst, board)
    print("added %d labels, wrote %s" % (added, dst))
    for ref, text, why in skipped:
        print("  skipped %s '%s': %s" % (ref, text, why))
    if skipped:
        print("Skipped labels need a new spot: see hw/rev0/silk-labels.md.")


if __name__ == "__main__":
    main(sys.argv)
