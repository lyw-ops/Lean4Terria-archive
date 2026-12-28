"""Read the world and character copies produced by the desktop victory fixture."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "original-forest-spawn/1.4.5.8/probe"))
from forestlib import CStream
from plrlib import HOST, OSX, run_host
from voidlib import WHO, host_base

world, player = map(lambda path: Path(path).resolve(strict=True), sys.argv[1:])
stream = CStream()
host_base(stream, str(world))
stream.gets("worldLoadFailed", "Terraria.WorldGen", "loadFailed", "bool")
stream.gets("downedBoss3", "Terraria.NPC", "downedBoss3", "bool")
stream.callm2("load", "static", "GetFileData", [("str", str(player)), ("bool", False)],
              ret="reg", static_type="Terraria.Player")
stream.callm2("player", "reg", "get_Player", [], ret="player")
stream.register(WHO)
for field in ("loadStatus", "statLife", "statLifeMax"):
    stream.getf(field, "player", field, "i32")
stream.dumpinv("inventory")
tag = "skeletron-loot-native-read"
(root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
result, log, ok = run_host(HOST, OSX, str(root), tag, stream.end(), check=False)
(root / f"{tag}.host.log").write_text(log)
if not ok:
    raise RuntimeError(log[-4000:])
record = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in stream.decode(result)}
assert not record["worldLoadFailed"] and record["loadStatus"] == 0 and record["downedBoss3"]
assert record["statLife"] == 100
assert any(tuple(slot) == (188, 15, 0) for slot in record["inventory"]), record["inventory"][:10]
assert any(item == 1313 and count == 1 for item, count, _ in record["inventory"])
(root / "skeletron-loot-native-readback.json").write_text(json.dumps(record, indent=2) + "\n")
print("Original readback passed: downedBoss3, 100 life, 15 Healing Potions and 1 Book of Skulls.")
