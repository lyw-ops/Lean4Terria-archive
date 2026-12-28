"""Reopen the actual macOS practice save in native Terraria 1.4.5.8."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "native"))
from voidlib import CStream, WHO, cells2, host_base, run_named


def read(world, player, label):
    stream = CStream()
    host_base(stream, str(root / world))
    stream.gets("worldFailed", "Terraria.WorldGen", "loadFailed", "bool")
    box = (2092, 299, 2112, 307)
    stream.dump2("tiles", *box)
    stream.callm2("load", "static", "GetFileData", [("str", str(root / player)), ("bool", False)],
                  ret="reg", static_type="Terraria.Player")
    stream.callm2("player", "reg", "get_Player", [], ret="player")
    stream.register(WHO)
    for field in ("loadStatus", "statLife", "statLifeMax", "numberOfDeathsPVE"):
        stream.getf(field, "player", field, "i32")
    stream.getstr("name", "player", "name")
    stream.dumpinv("inventory")
    result = dict(run_named("integration_combat_" + label, stream)[0])
    assert not result["worldFailed"] and result["loadStatus"] == 0, result
    result["tiles"] = [dict(x=x, y=y, type=cell["type"], active=cell["active"], wall=cell["wall"])
                       for (x, y), cell in cells2(result["tiles"], *box).items()]
    return result


before = read("combat-arena.wld", "combat-preview.plr", "before")
after = read("combat-played.wld", "combat-played.plr", "after")
assert before["tiles"] == after["tiles"]
assert before["name"] == after["name"] == "Forest Practice"
assert before["inventory"] == after["inventory"]
assert after["numberOfDeathsPVE"] > before["numberOfDeathsPVE"]
print(json.dumps({"before": before, "after": after}, indent=2))
