"""Generate hw/rev0/sewing-rev0.kicad_pcb: board outline, isolation moat, and a first-pass PLACEMENT (no routing).

KiCad cannot "update PCB from schematic" headless, so this script does the same job: it exports the netlist with
kicad-cli, loads each footprint from KiCad's libraries, assigns pad nets, and places the parts by block.

Run with KiCad's bundled Python (after regenerating the schematic if it changed):
    "<KiCad>/bin/python.exe" -I tools/gen_rev0_pcb.py

Edit PLACE below, not the .kicad_pcb, or your changes are lost the next time this runs. Once you start hand-editing
the board in KiCad, stop running this script (it overwrites the file).

Board frame: x to the right, y down, origin at the board's top-left corner (mm). The whole thing is shifted by
SHEET_OFFSET when written so it sits inside the A4 page.
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kisexp import parse, find  # noqa: E402
import pcbnew  # noqa: E402

KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
FPDIR = os.path.join(KICAD, "share", "kicad", "footprints")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HW = os.path.join(ROOT, "hw", "rev0")
SCH = os.path.join(HW, "sewing-rev0.kicad_sch")
PCB = os.path.join(HW, "sewing-rev0.kicad_pcb")

MM = pcbnew.FromMM
SHEET_OFFSET = (40.0, 30.0)

# ---- board frame ---------------------------------------------------------------------------------------------
W, H = 202.0, 122.0
MOAT_X = 98.0           # centre of the hot/cold moat
MOAT_W = 8.0            # keep copper out of this band except where a part straddles it
NUC_X0 = W - 75.0       # left edge of the Nucleo-64 plate (70 wide)
NUC_Y0 = 4.0            # top of the Nucleo plate (USB end, toward the front panel)
# Nucleo-64 Morpho geometry, taken from KiCad's STM32 Nucleo-64 template (shield outline 70 x 57.5, plate 70 x 82.5)
CN7_X = NUC_X0 + 3.25
CN10_X = NUC_X0 + 64.21
MORPHO_Y0 = NUC_Y0 + 25.0 + 6.74
NUC_HOLES = [(NUC_X0 + 10.87, NUC_Y0 + 25 + 2.93), (NUC_X0 + 59.13, NUC_Y0 + 25 + 4.2), (NUC_X0 + 43.89, NUC_Y0 + 25 + 54.9)]
BOARD_HOLES = [(5, 5), (W - 5, 5), (5, H - 5), (W - 5, H - 5), (MOAT_X - 21, 60)]

# ref -> (x, y, rotation) : the CENTRE of the footprint's courtyard goes at (x, y).
# Block A, mains and bus (hot)
PLACE = {
    "J1": (8.5, 18, 90), "J6": (8, 38, 0),
    "RV1": (31, 12, 0), "RT1": (54, 11, 0),
    "C15": (MOAT_X, 47, 0), "R17": (MOAT_X, 53, 0),
    "C1": (24, 62, 0), "C2": (62, 56, 0), "R1": (62, 72, 0),
    # Q1, D1 and BR1 stand upright along the bottom edge (see ORIGIN below)
    "CS1": (68, 107, 0), "RS1": (68, 100, 0), "C27": (28, 86, 0),
    # Block B, gate drive and current sense
    "U1": (MOAT_X, 112, 180), "U3": (MOAT_X, 78.34, 0), "J2": (8.5, 86, 90),   # U3: pad 1 at y = 75.8, pad 2 at y = 80.88
    "R2": (89.5, 110.5, 90), "R3": (89.5, 115, 90), "R4": (86, 115, 90),
    # Block C, aux power
    "PS1": (MOAT_X + 1.2, 18, 0),
    # Block G, switch-node voltage channel (hot): divider, isolated amp, 3V3 regulator
    "R22": (86, 71.5, 90), "R23": (86, 65, 90), "R24": (86, 58.5, 90), "R25": (86, 52, 90),   # VSW end at the bottom, next to U3, so the divider tap is short
    "U4": (MOAT_X, 62, 0), "U5": (66, 15, 0), "C21": (66, 24, 90), "C24": (72, 24, 90),
}

# small parts placed in rows: (refs, x0, y0, dx, dy, rotation)
ROWS = [
    # hot side: aux rails and gate drive decoupling
    (["C23", "R18"], 89, 44.5, 0, 5.5, 90),     # +15 V bulk and min load by PS2
    # gate-driver bypass caps between U1 and Q1, above R2/R3. Their HOT_GND pads go straight down to the B.Cu pour
    # through a via each (hotgnd_vias), so no F.Cu HOT_GND track is needed. 
    (["C6"], 91.8, 102.3, 0, 0, 90),             # C5 is turned 180 deg so the two +15 V pads face each other
    (["C5"], 91.8, 106.5, 0, 0, 270),
    (["C28", "C29"], 86, 99.5, 0, 3.6, 90),
    (["R26"], 80, 37, 0, 0, 90),                # -5 V min load, west of PS2
    (["C20"], 91, 68, 0, 0, 90),
    # cold side near the aux supply and Nucleo 3V3 / 5V
    (["C16", "C8", "C3", "C4", "C22"], MOAT_X + 10, 34, 4.6, 0, 90),
    (["C7"], MOAT_X + 17, 41.5, 0, 0, 0),
    (["F2"], MOAT_X + 11, 46, 0, 0, 90),         # PS2 input fuse, between PS2 pin 1 and C16
    (["R5", "R6"], MOAT_X + 11, 109, 0, 5.0, 90),
    (["C26", "R30"], MOAT_X + 12, 70, 5.0, 0, 90),
    # cold bottom strip: tach, pedal, switch filters
    (["R9", "R10", "R11", "R12", "R13", "R14"], MOAT_X + 14, 104, 4.6, 0, 90),
    (["C11", "C12", "C13"], MOAT_X + 14, 110, 4.6, 0, 90),
    (["R7", "R8", "C10"], MOAT_X + 44, 104, 4.6, 0, 90),
    (["R19", "R20", "R21", "C17", "C18", "C19"], MOAT_X + 62, 104, 4.6, 0, 90),
    (["R16", "R31"], MOAT_X + 94, 104, 4.6, 0, 90),
]
# Side-wall mounting: the bottom edge is next to the box wall. Q1 and D1 (TO-220) and BR1 (GBU) stand upright with
# their flat/tab face toward the wall, legs straight, no dog-leg. The wall plane is WALL_GAP beyond the board edge.
# Footprint origin = pin 1. TO-220: tab face 3.3 mm from the pin row (tab on the -y side, so rotate 180). GBU: broad
# face 2.3 mm from the pin row on the +y side (rotation 0). Pad thickness ~0.5 mm is taken up by WALL_GAP.
WALL_GAP = 0.5
TO220_ROW = H - 3.3 + (WALL_GAP - 0.5) * 0   # pin row y
ORIGIN = {
    "Q1": (82.0, H - 3.3, 180),    # pins 1,2,3 at x = 82, 79.46, 76.92
    "D1": (57.5, H - 3.3, 180),    # pins 1,2 at x = 57.5, 52.42
    "PS2": (MOAT_X + 6.35, 39.0, 180),   # MGJ2 SIP-7: pin 1 here; pins 1,2 (cold) at x = 104.35, 101.81; pins 5,6,7 (hot) at 94.19, 91.65, 89.11
    "BR1": (20.4, H - 3.3, 0),     # pins 1..4 at x = 20.4 .. 35.64; broad face 1 mm further from the wall (use a ~1.5 mm pad)
}
CONNECTORS_COLD = {"J3": (MOAT_X + 55, 116, 0), "J4": (MOAT_X + 24, 116, 0), "J7": (MOAT_X + 82, 116, 0)}
PLACE.update(CONNECTORS_COLD)
# Nucleo sockets: fixed by the Nucleo, top side, pin 1 at the Nucleo's pin 1 seen from above (see main())
NUCLEO = {"CN7": (CN7_X, MORPHO_Y0), "CN10": (CN10_X, MORPHO_Y0)}
DNP = {"CS1", "RS1", "C27"}
HOT_NETS = {"VBUS", "HOT_GND", "/VSW", "/N", "/L_F", "HOT_3V3", "HOT_15V", "HOT_-5V"}


def net_export():
    out = os.path.join(tempfile.gettempdir(), "sewing-rev0.net")
    cli = os.path.join(KICAD, "bin", "kicad-cli.exe")
    subprocess.run([cli, "sch", "export", "netlist", "-o", out, SCH], check=True, capture_output=True)
    t = parse(open(out, encoding="utf8").read())
    comps = {}
    for c in find(find(t, "components")[0], "comp"):
        d = {str(x[0]): x[1] for x in c if isinstance(x, list) and len(x) > 1}
        comps[d["ref"]] = (d.get("value", ""), d.get("footprint", ""))
    padnet = {}
    for n in find(find(t, "nets")[0], "net"):
        name = str([x for x in n if isinstance(x, list) and x[0] == "name"][0][1])
        for nd in find(n, "node"):
            d = {str(x[0]): x[1] for x in nd if isinstance(x, list) and len(x) > 1}
            padnet[(d["ref"], d["pin"])] = name
    return comps, padnet


def dvg_footprint():
    """TI DVG0010A (TMCS1123), HV / isolation land pattern from the datasheet (example board layout, 9.75 mm between
    the pad columns, 8.1 mm clearance/creepage). Pins 1,2 are the two big current pads on the left (IN+ above, IN- below),
    pins 10..3 run down the right side at 1.27 pitch. Body 7.5 x 10.3."""
    fp = pcbnew.FOOTPRINT(pcbnew.BOARD())
    fp.SetReference("U3")
    def pad(num, x, y, w, h):
        p = pcbnew.PAD(fp)
        p.SetNumber(str(num))
        p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
        p.SetRoundRectRadiusRatio(0.1)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        p.SetSize(pcbnew.VECTOR2I(MM(w), MM(h)))
        p.SetLayerSet(pcbnew.PAD.SMDMask())
        p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Add(p)
    pad(1, -4.875, -2.54, 1.65, 4.41)
    pad(2, -4.875, 2.54, 1.65, 4.41)
    for i, n in enumerate(range(10, 2, -1)):
        pad(n, 4.875, -4.445 + 1.27 * i, 1.65, 0.6)
    for layer, x0, y0, x1, y1, w in [(pcbnew.F_SilkS, -3.8, -5.25, 3.8, 5.25, 0.12), (pcbnew.F_CrtYd, -6.2, -5.6, 6.2, 5.6, 0.05)]:
        r = pcbnew.PCB_SHAPE(fp)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
        r.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        r.SetLayer(layer)
        r.SetWidth(MM(w))
        fp.Add(r)
    return fp


def load_fp(libname, ref=""):
    if ref == "U3":
        return dvg_footprint()
    if not libname or libname == "None":
        raise SystemExit("no footprint for %s" % ref)
    lib, name = libname.split(":")
    return pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)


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


def courtyard_bbox(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if cy.GetWidth() == 0:
        cy = fp.GetBoundingBox(False)
    return cy


def place(fp, cx, cy, rot):
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    fp.SetOrientationDegrees(rot)
    bb = courtyard_bbox(fp)
    mx = (bb.GetLeft() + bb.GetRight()) // 2
    my = (bb.GetTop() + bb.GetBottom()) // 2
    fp.SetPosition(pcbnew.VECTOR2I(MM(cx + SHEET_OFFSET[0]) - mx, MM(cy + SHEET_OFFSET[1]) - my))


def line(board, layer, x0, y0, x1, y1, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(x0 + SHEET_OFFSET[0]), MM(y0 + SHEET_OFFSET[1])))
    s.SetEnd(pcbnew.VECTOR2I(MM(x1 + SHEET_OFFSET[0]), MM(y1 + SHEET_OFFSET[1])))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    board.Add(s)


def rect(board, layer, x0, y0, x1, y1, width=0.1):
    line(board, layer, x0, y0, x1, y0, width)
    line(board, layer, x1, y0, x1, y1, width)
    line(board, layer, x1, y1, x0, y1, width)
    line(board, layer, x0, y1, x0, y0, width)


def text(board, layer, s, x, y, size=1.5, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(MM(x + SHEET_OFFSET[0]), MM(y + SHEET_OFFSET[1])))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size / 7))
    t.SetTextAngleDegrees(rot)
    board.Add(t)


_HOLES = [0]


def hole(board, x, y):
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    fp.SetPosition(pcbnew.VECTOR2I(MM(x + SHEET_OFFSET[0]), MM(y + SHEET_OFFSET[1])))
    _HOLES[0] += 1
    fp.SetReference("H%d" % _HOLES[0])
    fp.Reference().SetVisible(False)
    board.Add(fp)
    return fp


def keepout(board, x0, y0, x1, y1):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    o = pcbnew.VECTOR2I(MM(SHEET_OFFSET[0]), MM(SHEET_OFFSET[1]))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(MM(x) + o.x, MM(y) + o.y)
    z.SetZoneName("moat")
    board.Add(z)


def spine(board):
    """Hand-drawn high-current copper, placed before autorouting (the router treats it as fixed).
    VSW band on F.Cu above the Q1/D1 pin row; VBUS link D1 -> BR1 on B.Cu so it crosses under the band, not through it."""
    def track(layer, w, pts, net):
        # cut long runs into pieces of at most 6 mm, so widen_rev0.py can narrow just the piece that hits a neighbour
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 // 6.0) + 1)
            for k in range(n):
                ax, ay = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                bx, by = x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(pcbnew.VECTOR2I(MM(ax + SHEET_OFFSET[0]), MM(ay + SHEET_OFFSET[1])))
                t.SetEnd(pcbnew.VECTOR2I(MM(bx + SHEET_OFFSET[0]), MM(by + SHEET_OFFSET[1])))
                t.SetWidth(MM(w))
                t.SetLayer(layer)
                t.SetNet(board.FindNet(net))
                board.Add(t)

    def pin(ref, num):
        for p in board.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == num:
                return (pcbnew.ToMM(p.GetPosition().x) - SHEET_OFFSET[0], pcbnew.ToMM(p.GetPosition().y) - SHEET_OFFSET[1])
    d_a, q_d, d_k, br1 = pin("D1", "2"), pin("Q1", "2"), pin("D1", "1"), pin("BR1", "1")
    yb = H - 3.3 - 5.2                      # band centre, 5.2 mm above the pin row
    track(pcbnew.F_Cu, 3.0, [d_a, (d_a[0], yb), (q_d[0], yb)], "/VSW")
    track(pcbnew.F_Cu, 2.5, [(q_d[0], yb), q_d], "/VSW")
    # VSW trunk from the band up to U3's VSW pins (the freewheel and switch current both flow here)
    u3a, u3b = pin("U3", "1"), pin("U3", "2")      # TMCS1123 IN+ (upper big pad) and IN- (lower big pad)
    track(pcbnew.F_Cu, 3.0, [(q_d[0], yb), (q_d[0], 92.0), (MOAT_X - 9.0, 92.0), (MOAT_X - 9.0, u3b[1]), u3b], "/VSW")
    # motor current path J2 pin 2 -> U3 pins 1,2: 3 mm band on F.Cu, up the right side of J2 then straight across at y = 75.8
    j2 = pin("J2", "2")
    j2_right = pcbnew.ToMM(courtyard_bbox(board.FindFootprintByReference("J2")).GetRight()) - SHEET_OFFSET[0]
    xv = j2_right + 2.2
    track(pcbnew.F_Cu, 3.0, [j2, (xv, j2[1]), (xv, u3a[1]), u3a], "Net-(J2-Pin_2)")
    # ISENSE (U3 pin 7 -> CN7 pin 28): Freerouting gives up on it once the spine wires are present, so draw it:
    # east along y = U3 pin 7, up to the gap between two Morpho rows, across both pin columns through the 0.84 mm gap,
    # around the right-hand column and back west into pad 28.
    u7, c28 = pin("U3", "6"), pin("CN7", "28")
    gy = c28[1] + 1.27                       # centre of the gap below pad 28's row
    track(pcbnew.F_Cu, 0.25, [u7, (CN7_X - 6.0, u7[1]), (CN7_X - 6.0, gy), (c28[0] + 1.4, gy), (c28[0] + 1.4, c28[1]), c28], "/ISENSE")
    yv = 104.0
    track(pcbnew.B_Cu, 3.0, [d_k, (d_k[0], yv), (br1[0], yv), br1], "VBUS")
    # HOT_GND strip over the VBUS link: BR1 pin 2 (bridge DC-) sits in a B.Cu pour pocket closed off by the VBUS link at y = 104,
    # so a 3 mm F.Cu strip with two rows of two vias at each end joins the pocket to the main HOT_GND pour. Drawn here so the
    # router routes around it (tools/link_bridge_dcminus.py then only removes the router's own long BR1 -> Q1 run).
    jx, y_in, y_out = 44.0, 109.5, 99.0
    track(pcbnew.F_Cu, 3.0, [(jx, y_in), (jx, y_out)], "HOT_GND")
    for y in (y_in, y_in - 2.0, y_out, y_out + 2.0):
        for dx in (-1.0, 1.0):
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(MM(jx + dx + SHEET_OFFSET[0]), MM(y + SHEET_OFFSET[1])))
            v.SetNet(board.FindNet("HOT_GND"))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetWidth(MM(1.2))
            v.SetDrill(MM(0.6))
            board.Add(v)


def hotgnd_vias(board):
    """A 0.8/0.4 via on the outer end of every SMD HOT_GND pad, half on the pad, so each pad reaches the B.Cu HOT_GND pour
    directly. HOT_GND is not autorouted (tools/route_rev0.py): the pour is its only connection. THT pads reach B.Cu by their barrel."""
    net = board.FindNet("HOT_GND")
    n = 0
    for fp in board.GetFootprints():
        c = fp.GetPosition()
        for p in fp.Pads():
            if p.GetNetname() != "HOT_GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            sx, sy = pcbnew.ToMM(p.GetSizeX()), pcbnew.ToMM(p.GetSizeY())
            vertical = sy >= sx
            half = (sy if vertical else sx) / 2.0
            off = pcbnew.ToMM(p.GetY() - c.y if vertical else p.GetX() - c.x)
            sign = 1.0 if off >= 0 else -1.0
            d = max(half - 0.175, 0.0) * sign
            pos = pcbnew.VECTOR2I(p.GetX(), p.GetY() + MM(d)) if vertical else pcbnew.VECTOR2I(p.GetX() + MM(d), p.GetY())
            if pcbnew.ToMM(pos.x) - SHEET_OFFSET[0] > MOAT_X - MOAT_W / 2 - 1.5:
                # a straddler pad (U4) sits at the moat edge, past the end of the hot pour: put the via inside the pour
                # and join it to the pad with a short F.Cu stub
                pos = pcbnew.VECTOR2I(MM(MOAT_X - MOAT_W / 2 - 1.0 + SHEET_OFFSET[0]), p.GetY())
                stub = pcbnew.PCB_TRACK(board)
                stub.SetLayer(pcbnew.F_Cu)
                stub.SetStart(p.GetPosition())
                stub.SetEnd(pos)
                stub.SetWidth(MM(0.25))
                stub.SetNet(net)
                board.Add(stub)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pos)
            v.SetNet(net)
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetWidth(MM(0.8))
            v.SetDrill(MM(0.4))
            board.Add(v)
            n += 1
    print("HOT_GND vias on SMD pads:", n)


def moat_keepouts(board):
    """No tracks, vias or fills across the moat. Straddling parts keep their pad columns; the gap between the pad
    columns (the part's own isolation barrier) stays keepout over the full height."""
    lo, hi = MOAT_X - MOAT_W / 2, MOAT_X + MOAT_W / 2
    keepout(board, MOAT_X - 0.6, 0, MOAT_X + 0.6, H)
    # wall edge: no tracks, vias or fills in the last 1.0 mm below the Q1/D1/BR1 pin rows (the wall is just beyond it)
    keepout(board, 0, H - 1.0, MOAT_X - MOAT_W / 2, H)
    spans = []
    for ref in STRADDLERS:
        fp = board.FindFootprintByReference(ref)
        bb = courtyard_bbox(fp)
        spans.append((pcbnew.ToMM(bb.GetTop()) - SHEET_OFFSET[1] - 1.0, pcbnew.ToMM(bb.GetBottom()) - SHEET_OFFSET[1] + 1.0))
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    y = 0.0
    for a, b in merged:
        if a > y:
            keepout(board, lo, y, hi, a)
        y = b
    if y < H:
        keepout(board, lo, y, hi, H)


STRADDLERS = ["U1", "U3", "U4", "PS2", "C15", "R17"]


def main():
    comps, padnet = net_export()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    tb = board.GetTitleBlock()
    tb.SetTitle("Sewing machine motor controller, Rev 0")
    tb.SetRevision("0")
    tb.SetComment(0, "Generated by tools/gen_rev0_pcb.py: placement only, NOT routed")

    nets = {}
    for name in sorted(set(padnet.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    placed = {}
    missing = []
    for ref, (val, fpname) in sorted(comps.items()):
        fp = load_fp(fpname, ref)
        if ref in NUCLEO:
            mirror_footprint(fp)
        if ref == "U1":   # TI DWV0008A land pattern is 10.9 mm between pad columns; KiCad's generic 7.5 mm SOIC-8 has 10.65
            for p in fp.Pads():
                p.SetX(p.GetX() + MM(0.125 if p.GetX() > 0 else -0.125))
        fp.SetReference(ref)
        fp.SetValue(val)
        if ref in NUCLEO:
            # The Nucleo plugs in from the TOP, face up (2026-12-29): its morpho pins point down, so the sockets go on F.Cu,
            # unrotated and mirrored (mirror_footprint), and its USB, buttons, jumpers and LEDs stay reachable through a lid cutout. The origin
            # is pin 1 as seen from above (ST MB1367 ODB++: CN7 pin 1 at x 3.25, CN10 pin 1 at x 64.21 from the left edge,
            # pin 2 to its right, pin 3 below); KiCad's 2x19 socket is the mirror image (pin 2 on the left). The pads were already in
            # the face-up positions, so a real Nucleo hung under the board (mirrored) would not have fitted.
            board.Add(fp)
            x, y = NUCLEO[ref]
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            fp.SetPosition(pcbnew.VECTOR2I(MM(x + SHEET_OFFSET[0]), MM(y + SHEET_OFFSET[1])))
        elif ref in ORIGIN:
            ox, oy, rot = ORIGIN[ref]
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(pcbnew.VECTOR2I(MM(ox + SHEET_OFFSET[0]), MM(oy + SHEET_OFFSET[1])))
        elif ref in PLACE:
            place(fp, *PLACE[ref])
        else:
            placed[ref] = fp  # row part, positioned below
        if ref in DNP:
            fp.SetDNP(True)
        for pad in fp.Pads():
            n = padnet.get((ref, pad.GetNumber()))
            if n in nets:
                pad.SetNet(nets[n])
        if ref not in NUCLEO:
            board.Add(fp)
        if ref not in placed:
            placed[ref] = fp
    # row parts
    rowed = set()
    for refs, x0, y0, dx, dy, rot in ROWS:
        for i, ref in enumerate(refs):
            if ref not in placed:
                missing.append(ref)
                continue
            place(placed[ref], x0 + i * dx, y0 + i * dy, rot)
            rowed.add(ref)
    for ref in comps:
        if ref not in PLACE and ref not in NUCLEO and ref not in ORIGIN and ref not in rowed:
            print("UNPLACED:", ref)
    if missing:
        print("ROW REFS NOT IN NETLIST:", missing)

    # outline
    rect(board, pcbnew.Edge_Cuts, 0, 0, W, H, 0.1)
    for x, y in BOARD_HOLES + NUC_HOLES:
        hole(board, x, y)
    # moat, Nucleo plate and block labels on the User drawing layer / silkscreen
    rect(board, pcbnew.Dwgs_User, MOAT_X - MOAT_W / 2, 0, MOAT_X + MOAT_W / 2, H, 0.15)
    rect(board, pcbnew.Dwgs_User, NUC_X0, NUC_Y0, NUC_X0 + 70, NUC_Y0 + 82.5, 0.15)
    text(board, pcbnew.Dwgs_User, "Nucleo-64 plate (70 x 82.5), USB end up", NUC_X0 + 3, NUC_Y0 + 3, 1.2)
    text(board, pcbnew.Dwgs_User, "ISOLATION MOAT: only PS1 PS2 U1 U3 U4 C15 cross", MOAT_X, 58, 1.0, 90)
    text(board, pcbnew.F_SilkS, "HOT / MAINS-REFERENCED", 30, 3.5, 1.5)
    text(board, pcbnew.F_SilkS, "COLD / SELV", MOAT_X + 8, 3.5, 1.5)
    text(board, pcbnew.F_SilkS, "WALL (heat sink) v", 50, H - 0.8, 1.0)

    moat_keepouts(board)
    spine(board)
    hotgnd_vias(board)
    board.Save(PCB)
    print("wrote", PCB, "-", len(comps), "parts")

    # sanity: off-board parts and courtyard overlaps
    bx0, by0 = SHEET_OFFSET
    out = pcbnew.BOX2I(pcbnew.VECTOR2I(MM(bx0), MM(by0)), pcbnew.VECTOR2I(MM(W), MM(H)))
    fps = list(board.GetFootprints())
    for fp in fps:
        if fp.GetReference() in ("REF**", "") or fp.GetReference() in NUCLEO or fp.GetReference() in ORIGIN:
            continue
        bb = courtyard_bbox(fp)
        if not out.Contains(bb):
            print("OFF BOARD:", fp.GetReference())
    for i, a in enumerate(fps):
        for b in fps[i + 1:]:
            ra, rb = a.GetReference(), b.GetReference()
            if ra in ("REF**", "") or rb in ("REF**", "") or ra in NUCLEO or rb in NUCLEO:
                continue
            if courtyard_bbox(a).Intersects(courtyard_bbox(b)):
                print("OVERLAP:", ra, rb)


if __name__ == "__main__":
    main()
