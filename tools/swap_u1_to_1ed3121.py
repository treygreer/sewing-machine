"""One-shot (2026-12-30): U1 UCC5320SCDWVR -> Infineon 1ED3121MC12HXUMA1 (reinforced, split outputs, PG-DSO-8 300 mil).
Pinout differs: 5 VEE2, 6 OUT-, 7 OUT+, 8 VCC2 (UCC5320SC: 5 VCC2, 6 OUTH, 7 OUTL, 8 VEE2).
The symbol keeps its pin positions, so the schematic wires stay; pin 6 is now the sink side, so R2 (was 10R turn-on) becomes
4R7 turn-off and R3 becomes 10R turn-on. Board: pad 5/8 nets swap, tracks on those pads are removed for re-routing.
Usage (KiCad python, editors closed): python -I tools/swap_u1_to_1ed3121.py <sch> <sym> <pcb>"""
import re, sys, pcbnew
sp, ysp, pp = sys.argv[1:4]
DS = "https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8409/1ED3120MC12HXUMA1.pdf"
DESC = "Reinforced-isolation (VDE 0884-11, over 8 mm creepage, 5.7 kVrms UL) single-channel gate driver, split outputs, UVLO 10.5/12.5 V, PG-DSO-8 300 mil"

def fix_symbol_text(t, embedded):
    pre = "sewing-rev0:" if embedded else ""
    t = t.replace('(symbol "%sUCC5320SC"' % pre, '(symbol "%s1ED3121MC12H"' % pre)
    t = t.replace('(symbol "UCC5320SC_0_1"', '(symbol "1ED3121MC12H_0_1"').replace('(symbol "UCC5320SC_1_1"', '(symbol "1ED3121MC12H_1_1"')
    t = t.replace('"UCC5320SCDWVR"', '"1ED3121MC12HXUMA1"')
    t = t.replace("https://www.ti.com/lit/ds/symlink/ucc5320.pdf", DS)
    t = t.replace("Reinforced-isolation (5 kVrms, 8.5 mm DWV) single-channel gate driver, split outputs, 12 V UVLO, 8-SOIC wide", DESC)
    return t

def pin_edit(t, old_name, new_name, old_num, new_num):
    # find the pin block that contains (name "old_name" ... (number "old_num"
    pat = re.compile(r'(\(pin [^\n]*(?:\n[^\n]*?)*?\(name\s*"%s"(?:.|\n)*?\(number\s*")%s(")' % (re.escape(old_name), old_num))
    m = pat.search(t)
    assert m, old_name
    seg = t[m.start():m.end()]
    seg = seg.replace('"%s"' % old_name, '"%s"' % new_name, 1)
    seg = seg[: seg.rindex('"%s"' % old_num)] + '"%s"' % new_num if False else seg
    new = m.group(1).replace('"%s"' % old_name, '"%s"' % new_name, 1) + new_num + m.group(2)
    return t[:m.start()] + new + t[m.end():]

def swap_pins(t):
    t = pin_edit(t, "VCC2", "VCC2", "5", "8")
    t = pin_edit(t, "VEE2", "VEE2", "8", "5")
    t = pin_edit(t, "OUTH", "OUT-", "6", "6")
    t = pin_edit(t, "OUTL", "OUT+", "7", "7")
    return t

# ---- schematic ----
t = open(sp, encoding="utf8").read()
i = t.index('(symbol "sewing-rev0:UCC5320SC"'); j = t.index('(symbol "sewing-rev0:', i + 10) if '(symbol "sewing-rev0:' in t[i + 10:] else None
# embedded symbol block ends where its own parens close
depth = 0; k = i
while True:
    ch = t[k]
    depth += ch == '('; depth -= ch == ')'
    k += 1
    if depth == 0: break
blk = swap_pins(fix_symbol_text(t[i:k], True))
t = t[:i] + blk + t[k:]
t = t.replace('(lib_id "sewing-rev0:UCC5320SC")', '(lib_id "sewing-rev0:1ED3121MC12H")')
t = t.replace('(property "Value" "UCC5320SCDWVR"', '(property "Value" "1ED3121MC12HXUMA1"')
assert t.count('"10R turn-on"') == 1 and t.count('"4R7 turn-off"') == 1
t = t.replace('"10R turn-on"', '"@TMP@"').replace('"4R7 turn-off"', '"10R turn-on"').replace('"@TMP@"', '"4R7 turn-off"')
assert "UCC5320" not in t, [m.start() for m in re.finditer("UCC5320", t)][:3]
open(sp, "w", encoding="utf8", newline="").write(t)

# ---- symbol library ----
y = open(ysp, encoding="utf8").read()
i = y.index('(symbol "UCC5320SC"'); depth = 0; k = i
while True:
    ch = y[k]
    depth += ch == '('; depth -= ch == ')'
    k += 1
    if depth == 0: break
y = y[:i] + swap_pins(fix_symbol_text(y[i:k], False)) + y[k:]
open(ysp, "w", encoding="utf8", newline="").write(y)

# ---- board ----
b = pcbnew.LoadBoard(pp); mm = pcbnew.ToMM
u1 = b.FindFootprintByReference("U1")
u1.SetValue("1ED3121MC12HXUMA1")
pads = {p.GetNumber(): p for p in u1.Pads()}
n5, n8 = pads["5"].GetNet(), pads["8"].GetNet()
print("pad5", pads["5"].GetNetname(), "pad8", pads["8"].GetNetname())
pads["5"].SetNet(n8); pads["8"].SetNet(n5)
removed = 0
for tr in list(b.GetTracks()):
    for pn in ("5", "8"):
        p = pads[pn]
        pts = [tr.GetPosition()] if tr.GetClass() == "PCB_VIA" else [tr.GetStart(), tr.GetEnd()]
        if any(p.HitTest(pt) for pt in pts):
            print("remove", tr.GetClass(), tr.GetLayerName(), tr.GetNetname(), [(round(mm(q.x), 2), round(mm(q.y), 2)) for q in pts]); b.RemoveNative(tr); removed += 1; break
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pp, b)
print("done; tracks removed", removed)
