"""One-shot: replace J8 (2.54 mm SWD header) and J9 (UART header) on the saved layout with a single STDC14 header J8
(Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical), and re-link every MCU-sheet footprint to the regenerated mcu.kicad_sch
(gen_mcu_sheet.py gives its symbols new UUIDs each run, and the footprint <-> symbol link is by UUID path).

Run after tools/gen_mcu_sheet.py, with KiCad's Python and KiCad closed:  python tools\\swap_stdc14.py [--apply] [--out=<file>]
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import place_mcu_parts as pm  # noqa: E402

LINKED = ["U6", "U7", "J8", "C32", "C33", "C34", "C35", "C36", "C37", "C38", "C39", "C40", "R32", "R33"]


def main():
    board = pcbnew.LoadBoard(pm.PCB)
    comps, nets = pm.netlist()
    uuids = pm.symbol_uuids()
    old = {f.GetReference(): f for f in board.GetFootprints()}
    if "J9" not in old:
        print("J9 not on the board: already swapped?")
        return
    for ref in ("J8", "J9"):
        board.Remove(old[ref])
    libdir = os.path.join(pm.FPDIR, "Connector_PinHeader_1.27mm.pretty")
    name = "PinHeader_2x07_P1.27mm_Vertical"
    fp = pcbnew.FootprintLoad(libdir, name)
    fp.SetFPID(pcbnew.LIB_ID("Connector_PinHeader_1.27mm", name))
    fp.SetReference("J8")
    fp.SetValue(comps["J8"].find("value").text)
    for pad in fp.Pads():
        netname = nets["J8"].get(pad.GetNumber())
        if netname:
            item = board.FindNet(netname) or pcbnew.NETINFO_ITEM(board, netname)
            if board.FindNet(netname) is None:
                board.Add(item)
            pad.SetNet(item)
            if netname == "GND":
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # 1.27 mm pitch leaves no room for thermal spokes
    fp.SetPosition(pm.v(208.0, 100.5))
    board.Add(fp)
    for f in board.GetFootprints():
        if f.GetReference() in LINKED:
            f.SetPath(pcbnew.KIID_PATH("/%s/%s" % (pm.SHEET_UUID, uuids[f.GetReference()])))
            try:
                f.SetSheetname("MCU")
                f.SetSheetfile("mcu.kicad_sch")
            except Exception:
                pass
    gz = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetFirstLayer() == pcbnew.B_Cu]
    pcbnew.ZONE_FILLER(board).Fill(gz)
    out = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--out=")), None)
    if out:
        pcbnew.SaveBoard(out, board)
        print("saved a copy to", out)
    elif "--apply" in sys.argv:
        pcbnew.SaveBoard(pm.PCB, board)
        print("saved", pm.PCB)
    else:
        print("dry run")


if __name__ == "__main__":
    main()
