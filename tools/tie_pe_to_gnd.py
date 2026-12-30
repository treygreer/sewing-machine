"""One-shot (2026-12-29): PE is tied to cold GND through R17 as a 0 ohm link; C15 (Y2) removed.
The moat keepouts forbid tracks across the 8 mm gap, so only a part body (R17) can straddle it.
Usage (KiCad python, KiCad closed):  python -I tools/tie_pe_to_gnd.py <sch> <pcb>"""
import re, sys, pcbnew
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

kill = {"303cf073-375a-47c7-a1a8-497b37060730", "7d3133ea-8309-4bc6-a2ad-87eb3989c7fb",
        "436a3dda-bffb-4646-ace4-45e325c4a3dd", "63152bc9-6ce1-46aa-b665-5c951745afa6"}
cut = []
for s, e in blocks(t):
    b = t[s:e]; u = re.findall(r'\(uuid "([^"]+)"\)', b)
    k = re.match(r'\((\w+)', b).group(1)
    if k == "symbol" and '(property "Reference" "#PWR058"' in b: cut.append((s, e))
    elif k == "wire" and u and u[-1] in kill: cut.append((s, e))
    elif k == "symbol" and u and u[0] in kill: cut.append((s, e))
assert len(cut) == 5, len(cut)
for s, e in sorted(cut, reverse=True):
    s0 = s
    while t[s0 - 1] == "\t": s0 -= 1
    if t[s0 - 1] == "\n": s0 -= 1
    t = t[:s0] + t[e:]
assert t.count('(at 146.05 247.65 0)') == 1
t = t.replace('(at 146.05 247.65 0)', '(at 142.24 247.65 0)')   # PE label onto the R17 wire end
assert t.count('"1M GND-PE bleed"') == 1
t = t.replace('"1M GND-PE bleed"', '"0R GND-PE link"')
open(sp, "w", encoding="utf8", newline="").write(t)

b = pcbnew.LoadBoard(pp); mm = pcbnew.FromMM
b.RemoveNative(b.FindFootprintByReference("C15"))
r17 = b.FindFootprintByReference("R17"); r17.SetValue("0R GND-PE link")
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(135.5), mm(77.0)))   # old C15.1: B.Cu PE trunk to F.Cu run to R17
v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4)); v.SetNet(b.FindNet("/PE")); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pp, b)
print("done")
