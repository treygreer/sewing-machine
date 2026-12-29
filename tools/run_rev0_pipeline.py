"""Run the whole Rev 0 board pipeline: gen_rev0_pcb -> route_rev0 -> widen_rev0 -> fix_vbus_neck -> fix_vsw_tap -> link_bridge_dcminus -> finish_routes -> finish_pour, then a DRC summary.
Usage (KiCad's Python): python -I tools/run_rev0_pipeline.py [path to freerouting-1.9.0.jar]
Overwrites hw/rev0/sewing-rev0.kicad_pcb. The jar defaults to %TEMP%\\fr\\freerouting-1.9.0.jar."""
import collections
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
KICAD = os.environ.get("KICAD_DIR", r"C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0")
PCB = os.path.join(ROOT, "hw", "rev0", "sewing-rev0.kicad_pcb")
jar = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "fr", "freerouting-1.9.0.jar")


def step(script, *args):
    print("==", script, flush=True)
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, script), *args], cwd=ROOT, capture_output=True, text=True)
    out = [l for l in (r.stdout + r.stderr).splitlines() if "duplicate image" not in l and "swig" not in l]
    print("\n".join(out[-8:]), flush=True)
    if r.returncode:
        raise SystemExit("%s failed" % script)


step("check_sources.py")   # the hand-drawn schematic must still match the reference netlist, and the project must still hold the Power net class
step("gen_rev0_pcb.py")
step("route_rev0.py", jar, "200")
shutil.rmtree(os.path.join(ROOT, "logs"), ignore_errors=True)
step("set_netclasses.py")   # after the router: the router applies its own class rules, KiCad only needs this for DRC and the pours
step("widen_rev0.py")
step("fix_vbus_neck.py")
step("fix_vsw_tap.py")
step("link_bridge_dcminus.py")
step("finish_routes.py")   # last: joins a leftover unconnected net with a short track if DRC stays clean
step("finish_pour.py")   # then bridges any B.Cu HOT_GND pour regions the router walled apart (HOT_GND itself is not routed)
step("add_3d_models.py")   # last: block 3D models for PS1, PS2, F2, U3 (the library has none), linked from hw/rev0/3d
out = os.path.join(tempfile.gettempdir(), "pipeline_drc.json")
subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "pcb", "drc", "--format", "json", "-o", out, PCB], capture_output=True)
d = json.load(open(out))
print("DRC:", dict(collections.Counter(v["type"] for v in d["violations"])), "unconnected", len(d["unconnected_items"]))
for v in d["violations"]:
    if "silk" not in v["type"]:
        print(" ", v["type"], [i["description"][:70] for i in v["items"]])
