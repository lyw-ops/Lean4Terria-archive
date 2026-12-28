"""Create a private Classic player and reopen untouched/edited desktop fixtures in 1.4.5.8."""
import json
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent / "harness"))
from banklib import CStream, setup_native, run_named, host_base, WHO, player_reg, regf, regidx, regsetf
from projlib import regfield

action, world, player = sys.argv[1:4]
world = Path(world).resolve()
player = Path(player).resolve()
s = CStream()
if action == "create":
    setup_native(s, [(0, 2, 37), (1, 3509, 1), (2, 8, 7), (3, 3, 3)], 2102, 307, str(world))
    s.invprefix("prefix", 1, 38)
    player_reg(s); regf(s, "inventory"); regidx(s, 1); regsetf(s, "favorited", "bool", True)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("creative", "sfield", "ResetDataForNewPlayer", [("player", None)],
             static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.setstr("player", "name", "Throw Workshop")
    s.callm2("create", "static", "CreateAndSave", [("player",None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("created", "reg", "get_Path", [], ret="str")
    results=dict(run_named("throw_desktop_create", s)[0])
    shutil.copyfile(results["created"]["ret"],player)
    print(player)
elif action == "inspect":
    host_base(s, str(world))
    s.gets("failed","Terraria.WorldGen","loadFailed","bool")
    if player.is_file():
        s.callm2("load","static","GetFileData",[("str",str(player)),("bool",False)],ret="reg",static_type="Terraria.Player")
        s.callm2("player","reg","get_Player",[],ret="player")
        s.register(WHO)
        s.getf("loadStatus","player","loadStatus","i32")
        s.dumpinv("inventory")
        player_reg(s); regf(s, "inventory"); regidx(s, 1)
        regfield(s, "favoritePickaxe", "favorited", "bool")
    out = dict(run_named("throw_desktop_inspect_"+world.stem,s)[0])
    assert not out["failed"] and out.get("loadStatus",0) == 0
    print(json.dumps({"worldLoadFailed":out["failed"], "loadStatus":out.get("loadStatus"),
                      "inventory":out.get("inventory",[]), "favoritePickaxe":out.get("favoritePickaxe")},indent=2))
else:
    raise SystemExit("Expected create or inspect")
