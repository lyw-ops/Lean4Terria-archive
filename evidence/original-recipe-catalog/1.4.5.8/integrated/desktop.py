"""Prepare an original test character and reload the Mac desktop's crafted inventory in vanilla."""
from pathlib import Path
import json
import shutil
import sys
from sortlib import CStream, setup_native, run_named, load_plr_as_local
from sort_cases import put_slot, dump, parse

trial = Path(sys.argv[1])
s = CStream()
old = [(2503,2),(23,7),(9,20),(704,6),(3,12)]
if sys.argv[2] == "create":
    setup_native(s, [], world=str(trial / "recipes-input.wld"))
    s.setstr("player", "name", "Catalog Preview")
    s.setf("player", "difficulty", "u8", 0)
    s.setf("player", "unlockedBiomeTorches", "bool", True)
    s.setf("player", "ateArtisanBread", "bool", True)
    for slot,(item,count) in enumerate(old):
        put_slot(s, "inventory", slot, item, count, 0, False)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("path", "reg", "get_Path", [], ret="str")
    result, _ = run_named("root_catalog_preview_create", s)
    shutil.copyfile(dict(result)["path"]["ret"], trial / "recipes-input.plr")
else:
    load_plr_as_local(s, str(trial / "recipes-played.wld"), str(trial / "recipes-played.plr"))
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    s.getf("unlockedBiomeTorches", "player", "unlockedBiomeTorches", "bool")
    s.getf("ateArtisanBread", "player", "ateArtisanBread", "bool")
    dump(s, "carried", "inventory", 58)
    result, _ = run_named("root_catalog_preview_readback", s)
    r = dict(result)
    assert not r["loadFailed"]
    inventory = parse(r, "carried", 58)
    expected = [(2503,1),(23,6),(9,12),(704,4),(3,12),(8,3),(48,1)]
    assert inventory == [[slot,id,n,0,0] for slot,(id,n) in enumerate(expected)], inventory
    assert r["unlockedBiomeTorches"] and r["ateArtisanBread"]
    (Path(__file__).parent / "desktop-readback.json").write_text(json.dumps(dict(inventory=inventory,
        unlockedBiomeTorches=r["unlockedBiomeTorches"],ateArtisanBread=r["ateArtisanBread"]),indent=2)+"\n")
    print("Original loaded the exported world and all 58 inventory slots, including three torches and a chest.")
