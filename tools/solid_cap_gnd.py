"""One-shot (2026-12-29): solid zone connection (no thermal-relief spokes) on the GND pad of every 0805 capacitor and resistor.
Hand soldering does not need reliefs, and decoupling wants the shortest path into the pour. Close KiCad first.
Run: "<KiCad>\\bin\\python.exe" -I tools\\solid_cap_gnd.py"""
import pcbnew
P = r"C:\Users\tgreer\projects\sewing-machine\hw\rev0\sewing-rev0.kicad_pcb"
b = pcbnew.LoadBoard(P); done = []
for f in b.GetFootprints():
    r = f.GetReference()
    if not r.startswith(("C", "R")) or "0805" not in str(f.GetFPID().GetLibItemName()): continue
    for p in f.Pads():
        if p.GetNetname() in ("GND", "HOT_GND"):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL); done.append(r)
print(len(done), "pads:", " ".join(sorted(done, key=lambda s: (s[0], int(s[1:])))))
skipped = [f.GetReference() for f in b.GetFootprints() if f.GetReference().startswith("R") and "0805" not in str(f.GetFPID().GetLibItemName()) and any(p.GetNetname() in ("GND", "HOT_GND") for p in f.Pads())]
print("resistors on GND left alone (not 0805):", skipped)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
