"""One-shot (2026-12-29): J1 becomes a 2-pin AC inlet (L, N); PE leaves the hot side.
J6 becomes a 1-pin MKDS-style terminal on the cold side tied to GND; R17 and every /PE track go.
Usage (KiCad python, KiCad editors closed): python -I tools/pe_to_cold_terminal.py <sch> <pcb>"""
import re, sys, uuid, pcbnew
sp, pp = sys.argv[1], sys.argv[2]
t = open(sp, encoding="utf8").read()

def blocks(t):
    depth = 0; out = []; s = None
    for k, ch in enumerate(t):
        if ch == '(':
            depth += 1
            if depth == 2: s = k
        elif ch == ')':
            if depth == 2: out.append((s, k + 1))
            depth -= 1
    return out
def uu(b): return re.findall(r'\(uuid "([^"]+)"\)', b)

kill_wires = {"8c5be629-64a7-47f9-8b66-f1415516bed5", "ba2d8e6f-173e-4a35-8543-e6aec576c8b9",
              "05227c61-1b7c-4b98-a5ea-40218569ab03", "d22317c5-2e7c-4b5a-b9b0-2386e74ef966"}
kill_labels = {"8024f25b-b7c4-4ca2-bae3-6ac6f58ff257", "2e05f2da-719b-4337-b4bd-2a1a5276ebb4"}
edits = []; tmpl = None
refs = [int(x) for x in re.findall(r'"#PWR0*(\d+)"', t)]
for s, e in blocks(t):
    b = t[s:e]; k = re.match(r'\((\w+)', b).group(1); u = uu(b)
    if k == "wire" and u[-1] in kill_wires: edits.append((s, e, ""))
    elif k == "label" and u[-1] in kill_labels: edits.append((s, e, ""))
    elif k == "symbol" and '(property "Reference" "R17"' in b: edits.append((s, e, ""))
    elif k == "symbol" and '(property "Reference" "#PWR057"' in b: tmpl = b; edits.append((s, e, "GNDSYM"))
    elif k == "symbol" and '(property "Reference" "J1"' in b:
        n = b.replace('"Connector_Generic:Conn_01x03"', '"Connector_Generic:Conn_01x02"', 1)
        n = n.replace('(at 30.48 55.88 0)', '(at 30.48 53.34 0)', 1)
        n = n.replace('"AC IN: L / N / PE"', '"AC IN: L / N"')
        n = n.replace('MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal', 'MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal')
        n, c = re.subn(r'\t\t\(pin "3"\n\t\t\t\(uuid "[^"]+"\)\n\t\t\)\n', '', n); assert c == 1
        edits.append((s, e, n))
    elif k == "symbol" and '(property "Reference" "J6"' in b:
        n = b.replace('"PE lug"', '"GND lug (PE)"')
        n = n.replace('Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical', 'sewing:TerminalBlock_Phoenix_MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal')
        edits.append((s, e, n))
assert len(edits) == 10, len(edits)
newref = "#PWR%03d" % (max(refs) + 1)
g = tmpl.replace("(at 142.24 265.43 0)", "(at 40.64 93.98 0)").replace("(at 142.24 270.2 0)", "(at 43.18 98.75 0)")
g = g.replace('"#PWR057"', '"%s"' % newref)
for old in uu(g): g = g.replace(old, str(uuid.uuid4()))
# tmpl uuids: the symbol and its pin; the instance path uuid is NOT a (uuid ..) form so it is untouched
for s, e, rep in sorted(edits, reverse=True):
    if rep == "GNDSYM": rep = g
    if rep == "":
        s0 = s
        while t[s0 - 1] == "\t": s0 -= 1
        if t[s0 - 1] == "\n": s0 -= 1
        t = t[:s0] + t[e:]
    else:
        t = t[:s] + rep + t[e:]
open(sp, "w", encoding="utf8", newline="").write(t)

# ---------------- board ----------------
b = pcbnew.LoadBoard(pp); F = pcbnew.FromMM
b.RemoveNative(b.FindFootprintByReference("R17"))
for tr in list(b.GetTracks()):
    if tr.GetNetname() == "/PE": b.RemoveNative(tr)
gnd = b.FindNet("GND")
def place(old_ref, lib, name, pos, rot, nets, value):
    old = b.FindFootprintByReference(old_ref)
    n = pcbnew.FootprintLoad(lib, name)
    n.SetReference(old_ref); n.SetValue(value)
    b.RemoveNative(old); b.Add(n)
    n.SetPosition(pcbnew.VECTOR2I(F(pos[0]), F(pos[1]))); n.SetOrientationDegrees(rot)
    for p in n.Pads():
        p.SetNet(b.FindNet(nets[p.GetNumber()]))
    return n
stock = r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints\TerminalBlock_Phoenix.pretty"
place("J1", stock, "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", (48.8, 53.09), 90, {"1": "/L_F", "2": "/N"}, "AC IN: L / N")
j6 = place("J6", r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\fp\sewing.pretty", "TerminalBlock_Phoenix_MKDS-1,5-1-5.08_1x01_P5.08mm_Horizontal", (190.2, 45.0), 270, {"1": "GND"}, "GND lug (PE)")
for p in j6.Pads(): p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pp, b)
print("done", newref)
