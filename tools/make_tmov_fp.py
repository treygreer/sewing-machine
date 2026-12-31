"""Derive RV_Disc_D17mm_W9mm_P7.5mm (Littelfuse TMOV14RP150E: 17.0 mm max disc, 9.0 mm max thickness,
7.5 mm lead pitch, 0.76-0.86 mm leads) from the stock D15.5 W5.4 footprint into fp/sewing.pretty.
Pad positions are unchanged (pad 1 at 0,0 and pad 2 at 7.5,2.4); drills go to 1.1 mm for 0.86 mm leads."""
import re
src = r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints\Varistor.pretty\RV_Disc_D15.5mm_W5.4mm_P7.5mm.kicad_mod"
dst = r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\fp\sewing.pretty\RV_Disc_D17mm_W9mm_P7.5mm.kicad_mod"
t = open(src, encoding="utf8").read()
t = t.replace("RV_Disc_D15.5mm_W5.4mm_P7.5mm", "RV_Disc_D17mm_W9mm_P7.5mm")
t = t.replace("diameter 15.5mm, width 5.4mm", "diameter 17mm, width 9mm")
m = {"-4.25": "-5", "11.75": "12.5", "-4": "-4.75", "11.5": "12.25", "-1.75": "-3.55", "4.15": "5.95", "-1.5": "-3.3", "3.9": "5.7"}
def fix(mo):
    k, v = mo.group(1), mo.group(2)
    return "(%s %s %s)" % (k, m[v.split()[0]] if v.split()[0] in m else v.split()[0], m[v.split()[1]] if v.split()[1] in m else v.split()[1])
t = re.sub(r"\((start|end) (\S+) (\S+)\)", lambda mo: "(%s %s %s)" % (mo.group(1), m.get(mo.group(2), mo.group(2)), m.get(mo.group(3), mo.group(3))), t)
t = t.replace("(at 3.75 4.9 0)", "(at 3.75 7.2 0)").replace("(at 3.75 -2.5 0)", "(at 3.75 -4.3 0)")
t = t.replace("(drill 0.8)", "(drill 1.1)").replace("(size 1.8 1.8)", "(size 2.4 2.4)")
t = re.sub(r"\n\t\(model .*?\n\t\)", "", t, flags=re.S)
open(dst, "w", encoding="utf8", newline="\n").write(t)
print("written", dst)
