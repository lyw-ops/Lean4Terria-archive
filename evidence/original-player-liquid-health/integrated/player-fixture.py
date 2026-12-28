"""Create and reopen a private Classic .plr through the original 1.4.5.8 loader."""
import json
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "original-item-sorting" / "1.4.5.8" / "harness"))
from sortlib import CStream, setup_native, run_named

world = here.parents[1] / "original-liquid-render" / "1.4.5.8" / "integrated" / "four-basins.wld"

action, path = sys.argv[1:3]
path = Path(path).resolve()
s = CStream()
setup_native(s, [], stand=2102, floor=307, world=str(world))
if action == "create":
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("creative", "sfield", "ResetDataForNewPlayer", [("player", None)],
             static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.setstr("player", "name", "Liquid Health")
    s.setinv(0, 3507, 1)
    s.setinv(50, 71, 21)
    s.setinv(51, 72, 3)
    s.setf("player", "statLife", "i32", int(sys.argv[3]))
    s.setf("player", "statLifeMax", "i32", 220)
    s.setf("player", "numberOfDeathsPVE", "i32", 7)
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("created", "reg", "get_Path", [], ret="str")
    result = dict(run_named("integrated_health_create_" + path.stem, s)[0])
    shutil.copyfile(result["created"]["ret"], path)
    print(path)
elif action == "inspect":
    s.callm2("load", "static", "GetFileData", [("str", str(path)), ("bool", False)],
             ret="reg", static_type="Terraria.Player")
    s.callm2("player", "reg", "get_Player", [], ret="player")
    for field, kind in (("loadStatus", "i32"), ("statLife", "i32"), ("statLifeMax", "i32"),
                        ("numberOfDeathsPVE", "i32"), ("dead", "bool"), ("respawnTimer", "i32")):
        s.getf(field, "player", field, kind)
    s.dumpinv("inventory")
    result = dict(run_named("integrated_health_inspect_" + path.stem, s)[0])
    result = {k:result[k] for k in ("loadStatus", "statLife", "statLifeMax", "numberOfDeathsPVE", "dead",
                                    "respawnTimer", "inventory")}
    assert result["loadStatus"] == 0, result
    print(json.dumps(result, indent=2))
else:
    raise SystemExit("Expected create or inspect")
