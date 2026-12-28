"""Check the actual exported desktop .wld and viewport in Terraria 1.4.5.8."""
import os
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
probe = here.parent / "probe"
ordinary = Path(".lake/original-liquid-render/1.4.5.8/integrated/four-basins.wld").resolve()
sys.path.insert(0, str(probe / "tools"))
from wld_probe import R, parse_file_header, parse_world_header
fountain = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else here / "fountain-preview.wld"
r = R(ordinary.read_bytes())
parse_file_header(r)
h, _ = parse_world_header(r)
os.chdir(probe)
sys.path.insert(0, str(probe))
from swlib import CStream, setup_native, sm_reg, smget, scall, run_work
center = (h["spawnTileX"] * 16, h["spawnTileY"] * 16 - 21)
camera = (center[0] - 560, center[1] - 352)
rows = []
for archive, modes in [
    (ordinary, [("water", False, False)]),
    (fountain,
     [("fountain", False, False), ("blood-moon-fountain", True, False),
      ("blood-moon-no-fountain", True, True)])]:
    s = CStream()
    setup_native(s, [], world=str(archive))
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    s.setf("Main", "screenWidth", "i32", 1120)
    s.setf("Main", "screenHeight", "i32", 704)
    s.setf("Main", "bgStyle", "i32", 0)
    s.setf("player", "position", "vec2", (center[0]-10, center[1]-21))
    for name, blood, far in modes:
        s.setf("Main", "dayTime", "bool", not blood)
        s.setf("Main", "bloodMoon", "bool", blood)
        s.setf("Main", "screenPosition", "vec2", (camera[0] + (4096 if far else 0), camera[1]))
        sm_reg(s)
        s.callm2(name + ".reset", "reg", "Reset", [])
        scall(s, name + ".scan", "Terraria.Main", "UpdateSceneMetrics")
        smget(s, name + ".color", "ActiveFountainColor")
        scall(s, name + ".style", "Terraria.Main", "CalculateWaterStyle", [("bool", False)], ret="i32")
    actual, _ = run_work("desktop_world_" + archive.stem, s)
    assert not actual["loadFailed"], actual
    for name, _, _ in modes:
        row = f"{name} {actual[name + '.style']['ret']} {actual[name + '.color']['ret']}"
        rows.append(row)
        print(row)
lean = (here / "desktop-water.log").read_text().splitlines()[:4]
assert lean == rows, (lean, rows)
print("Terraria 1.4.5.8 matched all eight fields from the desktop fixtures.")
