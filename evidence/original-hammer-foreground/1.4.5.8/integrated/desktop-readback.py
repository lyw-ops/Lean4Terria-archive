"""Use original Terraria 1.4.5.8 to check both macOS preview save files."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "native"))
from voidlib import CStream, WHO, cells2, host_base, run_named

points = {"tap stone": (2105, 306), "held stone": (2107, 306), "platform": (2099, 304)}
properties = ("type", "active", "half", "slope", "wall", "frameX", "frameY")


def read(stem):
    stream = CStream()
    host_base(stream, str(here / f"{stem}.wld"))
    stream.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
    for label, (x, y) in points.items():
        stream.dump2(label, x, y, x, y)
    stream.callm2("load", "static", "GetFileData", [("str", str(here / f"{stem}.plr")), ("bool", False)],
                  ret="reg", static_type="Terraria.Player")
    stream.callm2("player", "reg", "get_Player", [], ret="player")
    stream.register(WHO)
    stream.getf("playerStatus", "player", "loadStatus", "i32")
    stream.getstr("name", "player", "name")
    stream.dumpinv("inventory")
    result = dict(run_named(f"desktop_readback_{stem}", stream)[0])
    assert not result["failed"] and result["playerStatus"] == 0, result
    tiles = {}
    for label, (x, y) in points.items():
        cell = cells2(result[label], x, y, x, y)[(x, y)]
        tiles[label] = {key: cell[key] for key in properties}
    return {"tiles": tiles, "player": result["name"], "inventory": result["inventory"]}


before = read("hammer-preview")
after = read("hammer-played")
print(json.dumps({"before": before, "after": after}, indent=2), flush=True)
assert before["player"] == after["player"] == "Wall Workshop"
assert tuple(after["inventory"][1]) == (2746, 1, 0), after["inventory"][1]
expected_inventory = before["inventory"].copy()
wall_id, wall_stack, wall_prefix = expected_inventory[0]
expected_inventory[0] = (wall_id, wall_stack + 1, wall_prefix)
assert after["inventory"] == expected_inventory
expected = {"tap stone": (1, False, 1, 4), "held stone": (1, True, 0, 0), "platform": (19, False, 1, 4)}
for label, state in expected.items():
    tile = after["tiles"][label]
    assert tile["active"] and tuple(tile[key] for key in ("type", "half", "slope", "wall")) == state, (label, tile)
platform = after["tiles"]["platform"]
assert (platform["frameX"], platform["frameY"]) == (432, 0), platform
