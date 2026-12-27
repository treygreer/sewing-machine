"""Autoroute hw/rev0/sewing-rev0.kicad_pcb with Freerouting (needs Java 17+ and a Freerouting jar).

    "<KiCad>/bin/python.exe" -I tools/route_rev0.py <freerouting.jar> [passes]

Steps: export Specctra DSN, give the power and aux nets their own widths/clearances, run Freerouting headless,
import the session back, save. Run it on the board written by tools/gen_rev0_pcb.py. Needs the unrouted board from gen_rev0_pcb.py (it refuses to run on a routed one).
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kisexp import parse, find  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
# name -> (track width um, clearance um)
POWER = {"VBUS", "/VSW", "Net-(J2-Pin_2)"}
MAINS = {"/L_F", "/N", "Net-(BR1-Pad3)"}      # AC side of the bridge: routed at its final 1.5 mm width so the gaps are laid out for it
AUX = {"+15V_ISO", "+3V3", "+5V", "GND", "HOT_3V3", "HOT_GND"}
RULES = {"Power": (1000, 600), "Mains": (1500, 600), "Aux": (500, 250)}
DEFAULT = (250, 250)


def find_java():
    c = glob.glob(r"C:\Program Files\Eclipse Adoptium\jre-*\bin\java.exe") + glob.glob(r"C:\Program Files\Eclipse Adoptium\jdk-*\bin\java.exe")
    return c[0] if c else "java"


def patch_classes(text):
    m = re.search(r"\(class kicad_default(.*?)\(circuit", text, re.S)
    toks = re.findall(r'"[^"]*"|\S+', m.group(1))
    unq = lambda t: t.strip('"')
    groups = {"Power": [], "Mains": [], "Aux": [], "kicad_default": []}
    for t in toks:
        groups["Power" if unq(t) in POWER else "Mains" if unq(t) in MAINS else "Aux" if unq(t) in AUX else "kicad_default"].append(t)
    via = re.search(r'\(use_via ("?[^)]*"?)\)', text[m.start():]).group(1)
    out = []
    for name, nets in groups.items():
        w, c = RULES.get(name, DEFAULT)
        out.append("    (class %s %s\n      (circuit\n        (use_via %s)\n      )\n      (rule\n        (width %d)\n        (clearance %d)\n      )\n    )\n" % (name, " ".join(nets), via, w, c))
    end = text.index("(wiring")
    # replace everything from the first class to the end of the network section
    start = m.start()
    tail = text[end:]
    return text[:start] + "".join(out).lstrip() + "  )\n  " + tail


def import_ses(b, ses):
    """Add the session's wires and vias to the board. (pcbnew.ImportSpecctraSES returns False here without saying why.)"""
    t = parse(open(ses, encoding="utf8").read())
    res = find(find(t, "routes")[0], "resolution")[0]
    per_mm = float(res[2]) * 1000.0           # session units per mm
    mm = lambda v: pcbnew.FromMM(float(v) / per_mm)
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    nwire = nvia = 0
    have = set()
    for t0 in b.Tracks():
        if t0.Type() != pcbnew.PCB_VIA_T:
            have.add((t0.GetLayer(), frozenset(((t0.GetStart().x, t0.GetStart().y), (t0.GetEnd().x, t0.GetEnd().y)))))
    have_via = {(t0.GetPosition().x, t0.GetPosition().y) for t0 in b.Tracks() if t0.Type() == pcbnew.PCB_VIA_T}   # pre-drawn vias come back in the session
    for net in find(find(find(t, "routes")[0], "network_out")[0], "net"):
        ni = b.FindNet(str(net[1]))
        for w in find(net, "wire"):
            path = find(w, "path")[0]
            width = mm(path[2])
            pts = [(mm(path[i]), -mm(path[i + 1])) for i in range(3, len(path) - 1, 2)]
            for a, c in zip(pts, pts[1:]):
                key = (layers[str(path[1])], frozenset(((a[0] + 0, a[1] + 0), (c[0] + 0, c[1] + 0))))
                if key in have or a == c:
                    continue
                tr = pcbnew.PCB_TRACK(b)
                tr.SetStart(pcbnew.VECTOR2I(*a))
                tr.SetEnd(pcbnew.VECTOR2I(*c))
                tr.SetWidth(width)
                tr.SetLayer(layers[str(path[1])])
                tr.SetNet(ni)
                b.Add(tr)
                nwire += 1
        for v in find(net, "via"):
            m = re.search(r"_(\d+):(\d+)_um", str(v[1]))
            if any(abs(mm(v[2]) - x) < 1000 and abs(-mm(v[3]) - y) < 1000 for x, y in have_via):   # within 1 um
                continue
            via = pcbnew.PCB_VIA(b)
            via.SetPosition(pcbnew.VECTOR2I(mm(v[2]), -mm(v[3])))
            via.SetWidth(pcbnew.FromMM(int(m.group(1)) / 1000.0))
            via.SetDrill(pcbnew.FromMM(int(m.group(2)) / 1000.0))
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNet(ni)
            b.Add(via)
            nvia += 1
    print("imported", nwire, "track segments,", nvia, "vias")


def add_pours(b):
    """B.Cu pours: HOT_GND on the hot side, GND on the cold side, 8 mm apart (the moat). They carry the return currents."""
    from gen_rev0_pcb import SHEET_OFFSET, W, H, MOAT_X, MOAT_W  # noqa: E402
    o = pcbnew.VECTOR2I(pcbnew.FromMM(SHEET_OFFSET[0]), pcbnew.FromMM(SHEET_OFFSET[1]))
    zones = []
    for net, x0, x1 in (("HOT_GND", 1.0, MOAT_X - MOAT_W / 2), ("GND", MOAT_X + MOAT_W / 2, W - 1.0)):
        z = pcbnew.ZONE(b)
        z.SetLayer(pcbnew.B_Cu)
        z.SetNet(b.FindNet(net))
        z.SetLocalClearance(pcbnew.FromMM(0.5))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        ol = z.Outline()
        ol.NewOutline()
        yb = H - 3.0 if net == "HOT_GND" else H - 1.0   # keep the hot pour back from the wall edge
        for x, y in ((x0, 1.0), (x1, 1.0), (x1, yb), (x0, yb)):
            ol.Append(pcbnew.FromMM(x) + o.x, pcbnew.FromMM(y) + o.y)
        b.Add(z)
        zones.append(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def unconnected(path):
    """Number of unconnected items kicad-cli finds in a board file."""
    import json
    out = path + ".drc.json"
    subprocess.run([os.path.join(os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0"), "bin", "kicad-cli.exe"),
                    "pcb", "drc", "--format", "json", "-o", out, path], capture_output=True)
    d = json.load(open(out))
    os.remove(out)
    return len(d["unconnected_items"])


def main():
    """Freerouting is not deterministic: retry until a fully connected result comes out (up to 6 tries)."""
    jar = sys.argv[1]
    passes = sys.argv[2] if len(sys.argv) > 2 else "40"
    tmp = tempfile.mkdtemp()
    dsn, ses = os.path.join(tmp, "b.dsn"), os.path.join(tmp, "b.ses")
    b = pcbnew.LoadBoard(PCB)
    if any(t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() != "HOT_GND" for t in b.Tracks()):   # the pre-drawn vias are all HOT_GND
        sys.exit("The board is already routed (it has vias): run tools/gen_rev0_pcb.py first to start from a clean placement.")
    pcbnew.ExportSpecctraDSN(b, dsn)
    text = open(dsn, encoding="utf8").read()
    text = patch_classes(text).replace("(type route)", "(type protect)")   # hand-drawn spine tracks stay put
    # HOT_GND is not routed: the B.Cu pour (and the vias gen_rev0_pcb.py put on every SMD pad) is its only connection.
    # Leave one pin in its net so the router sees it as connected, and hand the pre-drawn HOT_GND strip and vias to the router
    # as net-less fixed obstacles (as items of the net it would try to join them with tracks, even in a net with no pins).
    w0 = text.index("(wiring")
    text = re.sub(r'(\(net "?HOT_GND"?\s*\(pins\s+)(\S+)([^)]*)\)', lambda m: m.group(1) + m.group(2) + ")", text[:w0], count=1) \
        + text[w0:].replace("(net HOT_GND)(type protect)", "(type protect)")
    open(dsn, "w", encoding="utf8").write(text)
    best = None
    for attempt in range(1, 13):
        if os.path.exists(ses):
            os.remove(ses)
        r = subprocess.run([find_java(), "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes, "-l", "en", "-dct", "0", "-da"], capture_output=True, text=True)
        if not os.path.exists(ses):
            print(r.stdout[-800:], r.stderr[-400:])
            sys.exit("Freerouting produced no session file")
        bb = pcbnew.LoadBoard(PCB)
        import_ses(bb, ses)
        add_pours(bb)
        cand = os.path.join(tmp, "cand%d.kicad_pcb" % attempt)
        bb.Save(cand)
        n = unconnected(cand)
        print("attempt", attempt, "unconnected:", n)
        if best is None or n < best[0]:
            best = (n, cand)
        if n == 0:
            break
    import shutil
    shutil.copyfile(best[1], PCB)
    print("saved", PCB, "- unconnected:", best[0])


if __name__ == "__main__":
    main()
