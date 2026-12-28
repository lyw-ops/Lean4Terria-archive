"""Create a private Classic player and reopen untouched/edited desktop fixtures in 1.4.5.8."""
import json
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent / "native"))
from voidlib import CStream, setup_native, run_named, host_base, cells2, WHO

action, world, player = sys.argv[1:4]
world = Path(world).resolve()
player = Path(player).resolve()
s = CStream()
if action == "create":
    setup_native(s, [(0, 93, 12), (1, 2746, 1), (2, 26, 10), (3, 3509, 1)], 2102, 307, str(world))
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("creative", "sfield", "ResetDataForNewPlayer", [("player", None)],
             static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.setstr("player", "name", "Wall Workshop")
    s.callm2("create", "static", "CreateAndSave", [("player",None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("created", "reg", "get_Path", [], ret="str")
    results=dict(run_named("wall_desktop_create", s)[0])
    shutil.copyfile(results["created"]["ret"],player)
    print(player)
elif action == "inspect":
    host_base(s, str(world))
    box=(2103, 304, 2108, 307)
    s.gets("failed","Terraria.WorldGen","loadFailed","bool")
    s.dump2("walls",*box)
    if player.is_file():
        s.callm2("load","static","GetFileData",[("str",str(player)),("bool",False)],ret="reg",static_type="Terraria.Player")
        s.callm2("player","reg","get_Player",[],ret="player")
        s.register(WHO)
        s.getf("loadStatus","player","loadStatus","i32")
        s.dumpinv("inventory")
    out = dict(run_named("wall_desktop_inspect_"+world.stem,s)[0])
    assert not out["failed"] and out.get("loadStatus",0) == 0
    walls = {f"{x},{y}":v["wall"] for (x,y),v in cells2(out["walls"],*box).items()}
    print(json.dumps({"walls":walls,"inventory":out.get("inventory",[])},indent=2))
else:
    raise SystemExit("Expected create or inspect")
