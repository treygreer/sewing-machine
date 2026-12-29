"""One-shot: take the Nucleo (CN7, CN10) out of the hand-drawn root schematic and put an MCU sheet symbol in its place.

Edits hw/rev0/sewing-rev0.kicad_sch as TEXT, so everything else in your hand-drawn schematic is byte-for-byte unchanged.
It removes only: the CN7 and CN10 symbols, the wires / labels / power symbols / junctions hanging off their pins, the Nucleo
jumper notes, and the embedded CN7/CN10 library symbols. It adds the hierarchical sheet symbol "MCU" (file mcu.kicad_sch).

    "<KiCad>\\bin\\python.exe" -I tools\\add_mcu_sheet.py            # dry run: lists what would go
    "<KiCad>\\bin\\python.exe" -I tools\\add_mcu_sheet.py --apply    # writes the file

Close KiCad first. Re-running on an already-converted file does nothing.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_rev0_sch as g  # noqa: E402
from kisexp import parse, find, walk  # noqa: E402

SCH = os.path.normpath(os.path.join(HERE, "..", "hw", "rev0", "sewing-rev0.kicad_sch"))
ROOT_UUID = "da5a1e6a-2605-436b-a30c-1027586d5c0a"
SHEET_UUID = "a7eb39c8-e1b3-4b06-a674-a75d94701e00"

LEFT = [("PWM", "output"), ("ISENSE", "input"), ("VSW_SENSE", "input"), ("PEDAL", "input"), ("TACH_A", "input"), ("TACH_B", "input")]
RIGHT = [("INDEX", "input"), ("MODE_UP", "input"), ("MODE_DOWN", "input"), ("SET", "input"), ("STATUS_LED", "output"), ("FAULT_LED", "output")]
SX, SY, SW = 365.76, 58.42, 30.48
NOTE_DELETE = ("NUCLEO-G491RE (morpho", "Jumpers: JP5", "JP8 (VREF+)", "Power the 5 V rail before", "Reserved for Rev 0a field stage")


def spans(text, start, end):
    """(start, end) of each top-level child list in text[start:end] (string-aware paren matching)."""
    out, depth, i, in_str = [], 0, start, False
    s = None
    while i < end:
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "(":
            if depth == 0:
                s = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                out.append((s, i + 1))
        i += 1
    return out


def prop(n, k):
    for x in n:
        if isinstance(x, list) and x[0] == "property" and x[1] == k:
            return x[2]


def xy(n, key="at"):
    a = find(n, key)[0]
    return (round(float(a[1]), 3), round(float(a[2]), 3))


def main():
    apply = "--apply" in sys.argv
    text = open(SCH, encoding="utf-8").read()
    if 'sheet' in text and '(property "Sheetfile" "mcu.kicad_sch"' in text:
        print("already converted: nothing to do")
        return
    top = spans(text, text.index("(", 1), len(text) - 1)          # children of (kicad_sch ...
    nodes = [(s, e, parse(text[s:e])) for s, e in top]

    # lib symbols (to get CN7 / CN10 pin positions)
    libsyms = {}
    for s, e, n in nodes:
        if n[0] == "lib_symbols":
            for c in n[1:]:
                libsyms[str(c[1])] = c
    cn = {}
    for s, e, n in nodes:
        if n[0] == "symbol" and prop(n, "Reference") in ("CN7", "CN10"):
            lib = find(n, "lib_id")[0][1]
            at = find(n, "at")[0]
            sym = g.Sym(lib, libsyms[str(lib)])
            x, y, rot = float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0
            for num, (name, pt, px, py, ang) in sym.pins.items():
                rx, ry = g.rotate(px, py, rot, False)
                cn[(round(x + rx, 3), round(y - ry, 3))] = (prop(n, "Reference"), num)
    if not cn:
        print("no CN7/CN10 found")
        return
    print("CN7/CN10 pin ends found:", len(cn))

    # flood outward from the pin ends through wires
    wires = [(i, [tuple(round(float(v), 3) for v in p[1:3]) for p in find(n, "pts")[0][1:]]) for i, (s, e, n) in enumerate(nodes) if n[0] == "wire"]
    def on_seg(p, a, b):
        if a[0] == b[0] == p[0]:
            return min(a[1], b[1]) - 1e-3 <= p[1] <= max(a[1], b[1]) + 1e-3
        if a[1] == b[1] == p[1]:
            return min(a[0], b[0]) - 1e-3 <= p[0] <= max(a[0], b[0]) + 1e-3
        return False

    reach, changed = set(cn), True
    del_idx = set()
    dsegs = []                                       # segments of deleted wires, for T-junction tracing
    while changed:
        changed = False
        for i, pts in wires:
            if i in del_idx:
                continue
            a, b = pts[0], pts[-1]
            hit = (a in reach or b in reach
                   or any(on_seg(a, s0, s1) or on_seg(b, s0, s1) for s0, s1 in dsegs)
                   or any(on_seg(q, a, b) for q in reach))
            if hit:
                del_idx.add(i)
                dsegs.append((a, b))
                for q in (a, b):
                    if q not in reach:
                        reach.add(q)
                changed = True
    # symbols / labels / junctions sitting on reached points
    for i, (s, e, n) in enumerate(nodes):
        if n[0] == "symbol":
            ref = prop(n, "Reference") or ""
            if ref in ("CN7", "CN10"):
                del_idx.add(i)
            elif ref.startswith("#PWR") and xy(n) in reach:
                del_idx.add(i)
            elif xy(n) in reach and not ref.startswith("#"):
                print("WARNING: part %s sits on a deleted net point %s" % (ref, xy(n)))
        elif n[0] in ("label", "junction") and (xy(n) in reach or any(on_seg(xy(n), s0, s1) for s0, s1 in dsegs)):
            del_idx.add(i)
        elif n[0] == "text" and any(k in str(n[1]) for k in NOTE_DELETE):
            del_idx.add(i)
        elif n[0] == "no_connect" and xy(n) in reach:
            del_idx.add(i)
    # check that no deleted wire reaches a pin of a remaining part
    keep_pins = set()
    for i, (s, e, n) in enumerate(nodes):
        if n[0] == "symbol" and i not in del_idx and find(n, "lib_id"):
            lib = str(find(n, "lib_id")[0][1])
            if lib in libsyms:
                at = find(n, "at")[0]
                x, y, rot = float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0
                mir = bool(find(n, "mirror"))
                for num, (name, pt, px, py, ang) in g.Sym(lib, libsyms[lib]).pins.items():
                    rx, ry = g.rotate(px, py, rot, mir)
                    keep_pins.add((round(x + rx, 3), round(y - ry, 3)))
    clash = reach & keep_pins
    if clash:
        print("ABORT: deleted wiring touches pins of remaining parts at", sorted(clash))
        return
    print("removing: %d wires, %d labels, %d power symbols, %d junctions, %d notes, 2 symbols" % (
        sum(1 for i in del_idx if nodes[i][2][0] == "wire"), sum(1 for i in del_idx if nodes[i][2][0] == "label"),
        sum(1 for i in del_idx if nodes[i][2][0] == "symbol") - 2, sum(1 for i in del_idx if nodes[i][2][0] == "junction"),
        sum(1 for i in del_idx if nodes[i][2][0] == "text")))
    for i in sorted(del_idx):
        n = nodes[i][2]
        if n[0] in ("label", "text"):
            print("   ", n[0], n[1])

    # new items
    def sheet_block():
        L = ['\t(sheet', '\t\t(at %s %s)' % (SX, SY), '\t\t(size %s %s)' % (SW, 25.4),
             '\t\t(exclude_from_sim no)', '\t\t(in_bom yes)', '\t\t(on_board yes)', '\t\t(dnp no)', '\t\t(fields_autoplaced yes)',
             '\t\t(stroke (width 0.1524) (type solid))', '\t\t(fill (color 0 0 0 0.0))', '\t\t(uuid "%s")' % SHEET_UUID,
             '\t\t(property "Sheetname" "MCU" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left bottom)))' % (SX, SY - 0.7),
             '\t\t(property "Sheetfile" "mcu.kicad_sch" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left top)))' % (SX, SY + 25.4 + 0.7)]
        for k, (net, shape) in enumerate(LEFT):
            L.append('\t\t(pin "%s" %s (at %s %s 180) (uuid "%s") (effects (font (size 1.27 1.27)) (justify left)))'
                     % (net, shape, SX, round(SY + 5.08 + 2.54 * k, 2), g.uid()))
        for k, (net, shape) in enumerate(RIGHT):
            L.append('\t\t(pin "%s" %s (at %s %s 0) (uuid "%s") (effects (font (size 1.27 1.27)) (justify right)))'
                     % (net, shape, round(SX + SW, 2), round(SY + 5.08 + 2.54 * k, 2), g.uid()))
        L.append('\t\t(instances (project "sewing-rev0" (path "/%s" (page "2"))))' % ROOT_UUID)
        L.append('\t)')
        return "\n".join(L)

    extra = [sheet_block()]
    for k, (net, shape) in enumerate(LEFT):
        y = round(SY + 5.08 + 2.54 * k, 2)
        extra.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))' % (SX, y, SX - 5.08, y, g.uid()))
        extra.append('\t(label "%s" (at %s %s 180) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid "%s"))' % (net, round(SX - 5.08, 2), y, g.uid()))
    for k, (net, shape) in enumerate(RIGHT):
        y = round(SY + 5.08 + 2.54 * k, 2)
        x2 = round(SX + SW, 2)
        extra.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))' % (x2, y, round(x2 + 5.08, 2), y, g.uid()))
        extra.append('\t(label "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "%s"))' % (net, round(x2 + 5.08, 2), y, g.uid()))
    for txt, x, y, size in (("E. MCU: STM32G431CBT6 (sheet MCU, mcu.kicad_sch)", 351, 28, 2),
                            ("Bare STM32G431 on the MCU sheet; 3V3 comes from U7 there. SWD header J8, UART header J9.", 351, 220, 1.27),
                            ("Reserved for Rev 0a field stage: PA6 field PWM, PA7 field current (spare, see PINMAP.md).", 351, 228, 1.27)):
        extra.append('\t(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid "%s"))'
                     % (txt, x, y, size, size, g.uid()))

    # assemble: drop deleted spans, drop CN7/CN10 from lib_symbols, add new items before sheet_instances
    cuts = []
    for i in del_idx:
        s, e, n = nodes[i]
        cuts.append((s, e))
    for s, e, n in nodes:
        if n[0] == "lib_symbols":
            for cs, ce in spans(text, s + len("(lib_symbols"), e - 1):
                if text[cs:ce].startswith('(symbol "sewing-rev0:Nucleo64_CN'):
                    cuts.append((cs, ce))
    ins_at = next(s for s, e, n in nodes if n[0] == "sheet_instances")
    out, pos = [], 0
    for s, e in sorted(cuts):
        while s > pos and text[s - 1] in "\t ":              # take the span's indent with it
            s -= 1
        out.append(text[pos:s])
        pos = e
        while pos < len(text) and text[pos] in "\r\n":    # swallow the line break after the span
            pos += 1
            break
    out.append(text[pos:])
    new = "".join(out)
    marker = "\t(sheet_instances"
    assert new.count(marker) == 1
    new = new.replace(marker, "\n".join(extra) + "\n" + marker)
    new = new.replace('"Nucleo-G491RE logic board, 120 V single-quadrant chopper"', '"STM32G431 on sheet MCU, 120 V single-quadrant chopper"')
    new = new.replace('"Generated by tools/gen_rev0_sch.py. Edit the script, not this file."', '"Hand-maintained in KiCad; MCU sheet inserted by tools/add_mcu_sheet.py."')
    print("old %d bytes, new %d bytes" % (len(text), len(new)))
    if apply:
        open(SCH, "w", encoding="utf-8", newline="\n").write(new)
        print("written", SCH)
    else:
        print("dry run; pass --apply to write")


if __name__ == "__main__":
    main()
