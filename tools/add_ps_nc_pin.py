"""Add an NC pin 5 to the IRM-03-5 and IRM-03-15 symbols (library file and the schematic's embedded copies).

Usage: add_ps_nc_pin.py <sch> <kicad_sym>. KiCad closed. Refuses to run twice.
"""
import re, sys

sch_p, sym_p = sys.argv[1:3]
sch = open(sch_p, encoding="utf-8").read()
sym = open(sym_p, encoding="utf-8").read()
if '(name "NC"' in sym and "IRM-03" in sym and re.search(r'IRM-03-5_1_1.*?"NC"', sym, re.S):
    sys.exit("already applied")

# library file (compact one-line style)
for n in ("IRM-03-5", "IRM-03-15"):
    sym = sym.replace("(symbol \"%s_0_1\"\n\t\t\t(rectangle (start -7.62 3.81) (end 7.62 -3.81)" % n,
                      "(symbol \"%s_0_1\"\n\t\t\t(rectangle (start -7.62 5.08) (end 7.62 -5.08)" % n, 1)
    old = '(number "14" (effects (font (size 1.0 1.0)))))\n\t\t)\n\t)\n'
    i = sym.index('(symbol "%s_1_1"' % n)
    j = sym.index(old, i)
    new = ('(number "14" (effects (font (size 1.0 1.0)))))\n'
           '\t\t\t(pin no_connect line (at 12.7 -3.81 180) (length 5.08) (name "NC" (effects (font (size 1.0 1.0)))) (number "5" (effects (font (size 1.0 1.0)))))\n\t\t)\n\t)\n')
    sym = sym[:j] + new + sym[j + len(old):]
    # keep Reference/Value text clear of the taller box
    k = sym.rindex('(symbol "%s"' % n, 0, i)
    seg_end = i
    seg = sym[k:seg_end].replace('(property "Reference" "PS" (at 0 5.08 0)', '(property "Reference" "PS" (at 0 6.35 0)') \
                        .replace('(at 0 -5.08 0)', '(at 0 -6.35 0)')
    sym = sym[:k] + seg + sym[seg_end:]
open(sym_p, "w", encoding="utf-8", newline="\n").write(sym)

# embedded copies in the schematic (expanded style)
PIN = '''				(pin no_connect line
					(at 12.7 -3.81 180)
					(length 5.08)
					(name "NC"
						(effects
							(font
								(size 1 1)
							)
						)
					)
					(number "5"
						(effects
							(font
								(size 1 1)
							)
						)
					)
				)
'''
for n in ("IRM-03-5", "IRM-03-15"):
    i = sch.index('(symbol "%s_1_1"' % n)
    tail = '\t\t\t)\n\t\t\t(embedded_fonts no)'
    j = sch.index(tail, i)
    sch = sch[:j] + PIN + sch[j:]
    r = sch.rindex('(symbol "%s_0_1"' % n, 0, j)
    k = sch.index("(start -7.62 3.81)", r)
    sch = sch[:k] + "(start -7.62 5.08)" + sch[k + len("(start -7.62 3.81)"):]
    k = sch.index("(end 7.62 -3.81)", r)
    sch = sch[:k] + "(end 7.62 -5.08)" + sch[k + len("(end 7.62 -3.81)"):]
open(sch_p, "w", encoding="utf-8", newline="\n").write(sch)
print("done")
