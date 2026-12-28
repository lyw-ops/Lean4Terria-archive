"""Capture native local-player Fallen Star throws under three world settings."""
from pathlib import Path
import sys
from shutil import copyfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "harness"))
from throwlib import CStream, setup_native, world_item, WHO, sets, run_named, save_world

for name, day, remix, expected in (("day", True, False, False),
                                  ("night", False, False, True),
                                  ("remix", True, True, True)):
    world = here / f"stars-{name}.wld"
    copyfile(here / "throw-input.wld", world)
    s = CStream()
    setup_native(s, [(0, 75, 1)], 2102, 307, str(world))
    sets(s, "Terraria.Main", "dayTime", "bool", day)
    sets(s, "Terraria.Main", "remixWorld", "bool", remix)
    s.clear_items()
    s.setf("player", "releaseThrow", "bool", True)
    save_world(s)
    s.gets("dayAfterSave", "Terraria.Main", "dayTime", "bool")
    sets(s, "Terraria.Main", "dayTime", "bool", day)
    sets(s, "Terraria.Main", "remixWorld", "bool", remix)
    s.swap("UpdatePlayers")
    s.keys({"Throw"})
    s.calli("Update", WHO)
    world_item(s, "player", 0)
    s.gets("dayAfterPlayer", "Terraria.Main", "dayTime", "bool")
    s.callstatic("Terraria.Lighting", "Initialize")
    s.swap("UpdateItems")
    s.setf("Main", "ignoreErrors", "bool", False)
    s.callm("update", "maininst", "UpdateWorld_Items", [])
    world_item(s, "item", 0)
    s.gets("dayAfterItem", "Terraria.Main", "dayTime", "bool")
    result = dict(run_named(f"stars_{name}", s)[0])
    print(name, {k: result[k] for k in ("dayAfterSave","dayAfterPlayer","dayAfterItem",
        "player.0.type","player.0.position","player.0.grabDelayTime", "item.0.type","item.0.position",
        "item.0.grabDelayTime")}, flush=True)
    assert result["player.0.active"]["ret"], (name, result["player.0.active"])
    assert result["item.0.active"]["ret"] == expected, (name, result["item.0.active"])
    print(f"{name}: native active after player phase=True, after item phase={expected}")
