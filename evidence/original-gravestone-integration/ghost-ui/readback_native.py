import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "original-starter-melee/1.4.5.8/native"))
from voidlib import CStream, cells2, host_base
from meleelib import regf, regidx, regstr, sf2reg
from plrlib import HOST, OSX, run_host

s = CStream()
host_base(s, str(root / "desktop-mined.wld"))
s.gets("worldFailed", "Terraria.WorldGen", "loadFailed", "bool")
for i in range(20):
    for name in ("x", "y", "text"):
        sf2reg(s, "Terraria.Main", "sign")
        regidx(s, i)
        regf(s, name)
        regstr(s, f"sign.{i}.{name}")
s.dump2("cells", 2068, 303, 2141, 307)
tag = "desktop-native-readback"
(root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
data, log, ok = run_host(HOST, OSX, str(root), tag, s.end(), check=False)
(root / f"{tag}.host.log").write_text(log)
if not ok:
    raise RuntimeError(log[-4000:])
raw = dict(s.decode(data))
assert not raw["worldFailed"]
cells = cells2(raw["cells"], 2068, 303, 2141, 307)
signs = [{name: raw[f"sign.{i}.{name}"]["ret"] for name in ("x", "y", "text")} for i in range(20)]
ghosts = [s for s in signs if "by Ghost." in s["text"]]
assert len(ghosts) == 3, ghosts
for sign in ghosts:
    x, y = map(int, (sign["x"], sign["y"]))
    for dx in (0, 1):
        for dy in (0, 1):
            tile = cells[x + dx, y + dy]
            assert tile["active"] and tile["type"] == 85, tile
for x in range(2097, 2108, 2):
    assert all(not cells[x + dx, 305 + dy]["active"] for dx in (0, 1) for dy in (0, 1))
(root / f"{tag}.json").write_text(json.dumps({"ghosts": ghosts, "signs": signs}, indent=2) + "\n")
print("Native Terraria loaded the F5 copy and read 6 removed tombstones and 3 new Ghost inscriptions.")
