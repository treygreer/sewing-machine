"""Add the MCU-sheet parts (U6, U7, J8, J9, C32-C40, R32, R33) to the saved layout and place them on the cold side.

One-shot, for branch rev0-bare-g431. It LOADS hw/rev0/sewing-rev0.kicad_pcb as it stands (your hand edits included), adds the new
footprints with their nets and schematic links, places them, and saves. It never regenerates the board. Placement only:
no tracks, no vias; route it yourself (the B.Cu GND pour under the MCU should stay unbroken).

    "<KiCad>\\bin\\python.exe" tools\\place_mcu_parts.py            # dry run on an in-memory board, prints the plan
    "<KiCad>\\bin\\python.exe" tools\\place_mcu_parts.py --apply    # writes the board (close KiCad first)

Needs the netlist export of the current schematic: kicad-cli sch export netlist --format kicadxml -o <file> sewing-rev0.kicad_sch
(the script runs it itself).
"""
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.normpath(os.path.join(HERE, "..", "hw", "rev0"))
PCB = os.path.join(HW, "sewing-rev0.kicad_pcb")
SCH = os.path.join(HW, "sewing-rev0.kicad_sch")
MCU_SCH = os.path.join(HW, "mcu.kicad_sch")
KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
FPDIR = os.path.join(KICAD, "share", "kicad", "footprints")
SHEET_UUID = "a7eb39c8-e1b3-4b06-a674-a75d94701e00"
mm, MM = pcbnew.ToMM, pcbnew.FromMM

PARTS = {   # ref: (library dir, nickname, footprint name)
    "U6": (os.path.join(HW, "fp", "sewing.pretty"), "sewing", "LQFP-48_7x7mm_P0.5mm_HandSolder"),
    "U7": (os.path.join(FPDIR, "Package_TO_SOT_SMD.pretty"), "Package_TO_SOT_SMD", "SOT-23-5"),
    "J8": (os.path.join(FPDIR, "Connector_PinHeader_2.54mm.pretty"), "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical"),
    "J9": (os.path.join(FPDIR, "Connector_PinHeader_2.54mm.pretty"), "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"),
}
for r in ("C32", "C33", "C34", "C35", "C36", "C37", "C38", "C39", "C40"):
    PARTS[r] = (os.path.join(FPDIR, "Capacitor_SMD.pretty"), "Capacitor_SMD", "C_0805_2012Metric")
for r in ("R32", "R33"):
    PARTS[r] = (os.path.join(FPDIR, "Resistor_SMD.pretty"), "Resistor_SMD", "R_0805_2012Metric")

U6_XY, U6_ROT = (184.0, 108.0), 270       # chosen by a rat's-nest length search over position and rotation


def netlist():
    xml = os.path.join(tempfile.gettempdir(), "mcu_place_netlist.xml")
    kc = os.path.join(KICAD, "bin", "kicad-cli.exe")
    subprocess.run([kc, "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, SCH], check=True, capture_output=True)
    r = ET.parse(xml).getroot()
    comps = {c.get("ref"): c for c in r.find("components")}
    nets = {}
    for n in r.find("nets"):
        for x in n:
            nets.setdefault(x.get("ref"), {})[x.get("pin")] = n.get("name")
    return comps, nets


def symbol_uuids():
    """ref -> symbol uuid, read from the MCU sub-sheet file."""
    sys.path.insert(0, HERE)
    from kisexp import parse
    t = parse(open(MCU_SCH, encoding="utf-8").read())
    out = {}
    for n in t:
        if isinstance(n, list) and n[0] == "symbol":
            ref = next((p[2] for p in n if isinstance(p, list) and p[0] == "property" and p[1] == "Reference"), None)
            uid = next((p[1] for p in n if isinstance(p, list) and p[0] == "uuid"), None)
            if ref and not ref.startswith("#"):
                out[ref] = uid
    return out


def v(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def pad_xy(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == str(num):
            return (mm(p.GetPosition().x), mm(p.GetPosition().y))
    raise KeyError(num)


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def put(fp, x, y, rot):
    fp.SetPosition(v(x, y))
    fp.SetOrientationDegrees(rot)


def put_two_pin(fp, x, y, a_target, b_target, back=False):
    """Place a 2-pad part at (x, y) with the rotation (of 4) that puts pad 1 nearest a_target and pad 2 nearest b_target.
    back=True puts it on B.Cu (flipped before the rotation search so the pad geometry is the mirrored one)."""
    if back and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    best = None
    for rot in (0, 90, 180, 270):
        put(fp, x, y, rot)
        c = dist(pad_xy(fp, 1), a_target) + dist(pad_xy(fp, 2), b_target)
        if best is None or c < best[0]:
            best = (c, rot)
    put(fp, x, y, best[1])


def edge_frame(u6, pin_a, pin_b=None):
    """Outward unit vector (away from the chip) and along-edge unit vector at a pin, plus the pin's midpoint with pin_b."""
    cx, cy = U6_XY
    a = pad_xy(u6, pin_a)
    b = pad_xy(u6, pin_b) if pin_b else a
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    dx, dy = mid[0] - cx, mid[1] - cy
    if abs(dx) > abs(dy):
        out = (1 if dx > 0 else -1, 0)
    else:
        out = (0, 1 if dy > 0 else -1)
    along = (-out[1], out[0])
    return out, along, mid


def main():
    apply = "--apply" in sys.argv
    board = pcbnew.LoadBoard(PCB)
    comps, nets = netlist()
    uuids = symbol_uuids()
    existing = {f.GetReference() for f in board.GetFootprints()}
    if existing & set(PARTS):
        print("already placed:", sorted(existing & set(PARTS)))
        return

    fps = {}
    for ref, (libdir, nick, name) in PARTS.items():
        fp = pcbnew.FootprintLoad(libdir, name)
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        fp.SetReference(ref)
        fp.SetValue(comps[ref].find("value").text)
        fp.SetPath(pcbnew.KIID_PATH("/%s/%s" % (SHEET_UUID, uuids[ref])))
        try:
            fp.SetSheetname("MCU")
            fp.SetSheetfile("mcu.kicad_sch")
        except Exception:
            pass
        for pad in fp.Pads():
            netname = nets.get(ref, {}).get(pad.GetNumber())
            if netname:
                item = board.FindNet(netname)
                if item is None:
                    item = pcbnew.NETINFO_ITEM(board, netname)
                    board.Add(item)
                pad.SetNet(item)
        board.Add(fp)                                 # Flip() needs the footprint to belong to a board
        fps[ref] = fp

    u6 = fps["U6"]
    put(u6, U6_XY[0], U6_XY[1], U6_ROT)

    u6.Reference().SetPosition(v(U6_XY[0], U6_XY[1] - 7.5))       # keep the reference off the pads
    u6.Value().SetVisible(False)

    # decoupling: a 100n for each VDD / VSS pin pair, on the BACK directly under the chip (there is no exposed pad), axis
    # radial. The back copper is the GND pour, so each cap's VSS pad lands in the plane and only the VDD pad needs a via
    # up to the pin: the shortest loop a 2-layer board can give. 0.5 mm of clearance to the pour is the router's job.
    for ref, vdd, vss in (("C32", 24, 23), ("C33", 36, 35), ("C34", 48, 47)):
        out, along, mid = edge_frame(u6, vdd, vss)
        put_two_pin(fps[ref], mid[0] - out[0] * 2.3, mid[1] - out[1] * 2.3, (mid[0] + out[0], mid[1] + out[1]),
                    (mid[0] - out[0] * 3, mid[1] - out[1] * 3), back=True)
    out, along, mid = edge_frame(u6, 48, 47)                       # 4u7 bulk behind C34
    put_two_pin(fps["C35"], mid[0] + out[0] * 11.6, mid[1] + out[1] * 11.6, pad_xy(u6, 48), pad_xy(u6, 47))

    # VDDA filter: the 100n goes on the back under pin 20 like the VDD caps; the 1u and the 10R sit one tier out on top
    out, along, mid = edge_frame(u6, 19, 21)
    c32 = fps["C32"].GetPosition()
    cands = [(mid[0] - out[0] * 2.3 + along[0] * s, mid[1] - out[1] * 2.3 + along[1] * s) for s in (-1.0, 1.0)]
    cx37, cy37 = max(cands, key=lambda c: abs(MM(c[0]) - c32.x) + abs(MM(c[1]) - c32.y))   # keep clear of C32's courtyard
    put_two_pin(fps["C37"], cx37, cy37, (mid[0] + out[0], mid[1] + out[1]), (mid[0] - out[0] * 3, mid[1] - out[1] * 3), back=True)
    fps["C37"].Reference().SetPosition(v(cx37 - 3.6, cy37))          # keep its label off C32
    for ref, s, a, b in (("C36", 2.0, pad_xy(u6, 21), pad_xy(u6, 19)), ("R32", -3.0, pad_xy(u6, 21), pad_xy(u6, 21))):
        put_two_pin(fps[ref], mid[0] + out[0] * 11.6 + along[0] * s, mid[1] + out[1] * 11.6 + along[1] * s, a, b)

    # NRST cap beside pin 7, BOOT0 pull-down beside pin 45
    out, along, mid = edge_frame(u6, 7)
    put_two_pin(fps["C38"], mid[0] + out[0] * 7.8, mid[1] + out[1] * 7.8, pad_xy(u6, 7), (mid[0] + out[0] * 12, mid[1] + out[1] * 12))
    out, along, mid = edge_frame(u6, 45)
    put_two_pin(fps["R33"], mid[0] + out[0] * 7.8, mid[1] + out[1] * 7.8, pad_xy(u6, 45), (mid[0] + out[0] * 12, mid[1] + out[1] * 12))

    # SWD and UART headers east of the MCU, vertical, pin 1 at the top
    put(fps["J8"], 208.0, 101.65, 0)
    put(fps["J9"], 216.0, 104.19, 0)

    # 3V3 regulator near the +5V parts (C7, C8, F2), cold side top
    put(fps["U7"], 172.0, 74.0, 0)
    u7 = fps["U7"]
    put_two_pin(fps["C39"], 166.0, 71.0, pad_xy(u7, 1), pad_xy(u7, 2))
    put_two_pin(fps["C40"], 178.0, 71.0, pad_xy(u7, 5), pad_xy(u7, 2))

    for ref, fp in fps.items():
        p = fp.GetPosition()
        print("%-4s %-34s %7.2f %7.2f rot %5.1f" % (ref, PARTS[ref][2][:34], mm(p.x), mm(p.y), fp.GetOrientationDegrees()))
    # the cold GND pour on B.Cu has to be refilled around the new back-side pads (the other zones are left as you saved them)
    gz = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetFirstLayer() == pcbnew.B_Cu]
    pcbnew.ZONE_FILLER(board).Fill(gz)
    print("refilled", len(gz), "GND zone(s)")
    outpath = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--out=")), None)
    if outpath:
        pcbnew.SaveBoard(outpath, board)
        print("saved a copy to", outpath)
    elif apply:
        pcbnew.SaveBoard(PCB, board)
        print("saved", PCB)
    else:
        print("dry run; pass --apply to save")


if __name__ == "__main__":
    main()
