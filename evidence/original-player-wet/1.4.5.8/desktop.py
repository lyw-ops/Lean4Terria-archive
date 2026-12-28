"""Create a minimal original test character, then read back the exported ore and inventory."""
from pathlib import Path
import json
import shutil
import sys
from struct import unpack
from sortlib import CStream, setup_native, run_named, load_plr_as_local
from sort_cases import put_slot, dump, parse

trial = Path(sys.argv[1])
s = CStream()
if sys.argv[2] == "create":
    setup_native(s, [], stand=2055, floor=296, world=str(trial / "wet-input.wld"))
    s.setstr("player", "name", "Liquid Motion")
    s.setf("player", "difficulty", "u8", 0)
    put_slot(s, "inventory", 0, 3509, 1, 0, False)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("path", "reg", "get_Path", [], ret="str")
    result, _ = run_named("root_wet_preview_create", s)
    shutil.copyfile(dict(result)["path"]["ret"], trial / "wet-input.plr")
else:
    x, y = map(int, sys.argv[3:5])
    load_plr_as_local(s, str(trial / "wet-played.wld"), str(trial / "wet-played.plr"))
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    s.dump_tiles("ore", x, y, x, y)
    dump(s, "carried", "inventory", 58)
    result, _ = run_named("root_wet_preview_reload", s)
    result = dict(result)
    assert not result["loadFailed"]
    tile, flags, slope, amount, kind, fx, fy, wall = unpack("<HBBBBhhH", result["ore"])
    carried = parse(result, "carried", 58)
    assert not flags & 1 and 0 < amount <= 255 and kind == 0, (tile, flags, amount, kind)
    assert carried == [[0, 3509, 1, 0, 0], [1, 12, 1, 0, 0]], carried
    receipt = dict(ore=dict(x=x,y=y,active=bool(flags&1),amount=amount,kind=kind), carried=carried)
    (Path(__file__).parent / "desktop-readback.json").write_text(json.dumps(receipt,indent=2) + "\n")
    print("Original world and character reloaded: copper ore collected and water present in the mined cell.")
