"""Give the parts that KiCad's library has no 3D model for a simple STEP block model, attach it in the PCB, and add a
block model of the Nucleo-64 board above the board (plugged in from the top, face up).
Usage (KiCad's Python): python -I tools/add_3d_models.py
Writes hw/rev0/3d/*.step (mm, see tools/stepbox.py) and links them from hw/rev0/sewing-rev0.kicad_pcb as
${KIPRJMOD}/3d/<name>.step. STEP, not VRML, because KiCad's STEP export skips VRML models. Run last in the pipeline: the PCB
is regenerated from scratch. Bodies are block-and-lead approximations, good for fit and clearance checks, not for looks:
  PS1 Mean Well IRM-10   45.7 x 25.4 x 21.5 mm (datasheet), centred on the footprint's fab outline
  PS2 Murata MGJ2D       19.5 x 9.8 x 12.5 mm (KiCad footprint description)
  F2  1812 fuse          4.5 x 3.2 x 1.6 mm, placeholder like the footprint
  U3  TMCS1123 (DVG10)   7.5 x 10.3 x 2.65 mm body, leads to the pad columns
  NUC1 Nucleo-64         70 x 82.5 x 1.6 mm plate over CN7/CN10, 8.5 mm above the board (socket height); USB, two MCUs and
                         the morpho pin blocks only. ST's own CAD (my.st.com login) is better; the Arduino headers are not modelled.
The library models PS1/PS2/F2 point at (missing) files; those references are replaced."""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stepbox import write_step  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HW = os.path.join(ROOT, "hw", "rev0")
PCB = os.path.join(HW, "sewing-rev0.kicad_pcb")
OUT = os.path.join(HW, "3d")
MM = pcbnew.FromMM

BLACK = (0.08, 0.08, 0.09)
GREY = (0.22, 0.23, 0.25)
SILVER = (0.78, 0.78, 0.8)
TAN = (0.80, 0.70, 0.50)
GOLD = (0.85, 0.7, 0.25)
NUCPCB = (0.12, 0.30, 0.55)

# Nucleo plate origin (top-left corner as in gen_rev0_pcb.py: NUC_X0 = W - 75, NUC_Y0 = 4, plus the sheet offset 40, 30)
NUC_ORIGIN = (202.0 - 75.0 + 40.0, 4.0 + 30.0)
SOCKET_H = 8.5      # CN7/CN10 socket body height; the Nucleo plate's underside sits this far above the board
BOARD_T = 1.6


def write(name, boxes):
    """boxes in footprint coordinates (y down, as in the PCB); the model frame is y up, so y is negated."""
    os.makedirs(OUT, exist_ok=True)
    write_step(os.path.join(OUT, name + ".step"), name, [(a, -d, c, e, -b, f, rgb) for a, b, c, e, d, f, rgb in boxes])


def centred(cx, cy, w, d):
    return cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2


# PS1: fab outline x -3.65..42.15, y -11.25..14.25, pins at (0,0) (0,10.75) (38.5,10.75) (38.5,2.75)
x0, y0, x1, y1 = centred(19.25, 1.5, 45.7, 25.4)
write("ps1_irm10", [(x0, y0, 0.5, x1, y1, 21.5, GREY)])

# PS2: fab outline x -2.18..17.42, y -2.72..7.18, pins along y = 0
x0, y0, x1, y1 = centred(7.62, 2.23, 19.5, 9.8)
write("ps2_mgj2", [(x0, y0, 0.3, x1, y1, 12.5, BLACK)])

# F2: pads at x = -2.14 / +2.14
write("f2_1812", [(-2.25, -1.6, 0.0, 2.25, 1.6, 1.6, TAN),
                  (-2.25, -1.6, 0.0, -1.5, 1.6, 1.6, SILVER), (1.5, -1.6, 0.0, 2.25, 1.6, 1.6, SILVER)])

# U3: body x +-3.75, y +-5.15; left pads (current leads) at y = +-2.54, right pads 1.27 pitch from y = -4.445
leads = [(-5.7, -4.74, 0.0, -3.0, -0.34, 0.25, SILVER), (-5.7, 0.34, 0.0, -3.0, 4.74, 0.25, SILVER)]
for i in range(8):
    y = -4.445 + 1.27 * i
    leads.append((3.0, y - 0.2, 0.0, 5.7, y + 0.2, 0.25, SILVER))
write("u3_tmcs1123", [(-3.75, -5.15, 0.2, 3.75, 5.15, 2.65, BLACK)] + leads)

MODELS = {"PS1": "ps1_irm10", "PS2": "ps2_mgj2", "F2": "f2_1812", "U3": "u3_tmcs1123"}


def attach(fp, name, rot=(0, 0, 0), off=(0, 0, 0)):
    models = fp.Models()
    while len(models):
        models.pop_back()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/3d/%s.step" % name
    m.m_Scale = pcbnew.VECTOR3D(1, 1, 1)
    m.m_Rotation = pcbnew.VECTOR3D(*rot)
    m.m_Offset = pcbnew.VECTOR3D(*off)
    m.m_Show = True
    models.append(m)
    print(fp.GetReference(), "->", m.m_Filename)


board = pcbnew.LoadBoard(PCB)
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
for ref, name in MODELS.items():
    attach(fps[ref], name)

# ---- Nucleo-64 block, as a pad-less board-only footprint at the plate's top-left corner (y down in the footprint) ----
ox, oy = NUC_ORIGIN
blocks = []
pb = SOCKET_H                          # plate underside; the plate top is 1.6 above it and carries the components
blocks.append((0, 0, pb, 70, 82.5, pb + 1.6, NUCPCB))
for ref in ("CN7", "CN10"):           # morpho pin blocks, from the real pad positions (male pins stick down into the sockets)
    xs = [(p.GetX() / 1e6 - ox) for p in fps[ref].Pads()]
    ys = [(p.GetY() / 1e6 - oy) for p in fps[ref].Pads()]
    x0, x1, y0, y1 = min(xs) - 1.27, max(xs) + 1.27, min(ys) - 1.27, max(ys) + 1.27
    print(ref, "plate u %.2f..%.2f v %.2f..%.2f" % (x0, x1, y0, y1))
    blocks.append((x0, y0, pb - 2.5, x1, y1, pb, BLACK))
    blocks.append((x0 + 0.6, y0 + 0.6, 0.0, x1 - 0.6, y1 - 0.6, pb - 2.5, GOLD))
pt = pb + 1.6
blocks.append((31.5, -1.15, pt, 38.5, 4.4, pt + 2.7, SILVER))        # ST-LINK USB micro-B (approximate position)
blocks.append((35.0, 7.0, pt, 45.0, 17.0, pt + 1.4, BLACK))          # ST-LINK MCU, LQFP64
blocks.append((30.0, 43.0, pt, 40.0, 53.0, pt + 1.4, BLACK))         # target MCU, LQFP64
write("nucleo64_block", blocks)

if "NUC1" not in fps:
    nf = pcbnew.FOOTPRINT(board)
    nf.SetReference("NUC1")
    nf.SetValue("NUCLEO-G491RE (3D only)")
    nf.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    nf.Reference().SetVisible(False)
    nf.Value().SetVisible(False)
    nf.SetPosition(pcbnew.VECTOR2I(MM(ox), MM(oy)))
    board.Add(nf)
    fps["NUC1"] = nf
ST_STEP = "nucleo-g491re_MB1367C05"   # ST's own model (mb1367_manufacturing.zip, MB1367C/Mechanical/mb1367-G491RE-C05.step), kept local
if os.path.exists(os.path.join(OUT, ST_STEP + ".step")):
    # The model is the board seen from above: x 0..70, y 0..82.5 plus the USB overhang to 83.65 (USB at the high y end), z = 0 at
    # its top face, 1.6 mm board, male pins down to -10.2. Plugged in face up: no rotation; y - 82.5 puts the USB edge at v = 0
    # (the pin 1 row lands at v = 31.75, as the sockets), z + 8.5 + 1.6 puts its underside one socket height above the board.
    attach(fps["NUC1"], ST_STEP, off=(0.0, -82.5, SOCKET_H + BOARD_T))
else:
    attach(fps["NUC1"], "nucleo64_block")
board.Save(PCB)
