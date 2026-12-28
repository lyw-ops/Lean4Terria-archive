"""Create a vanilla character and verify the desktop bucket workflow in the vanilla loader."""
from pathlib import Path
import json, shutil, sys
from struct import iter_unpack
from sortlib import CStream, setup_native, run_named, load_plr_as_local
from sort_cases import put_slot, dump, parse

trial = Path(sys.argv[1])
here = Path(__file__).parent
inventory = [205, 5364, 5304, 4820, 5302, 3031]
stack = len(sys.argv) > 3 and sys.argv[3] == "stack"
if sys.argv[2] == "create":
    s = CStream()
    setup_native(s, [], stand=2055, floor=296, world=str(trial / "bucket-input.wld"))
    s.setstr("player", "name", "Bucket Preview")
    s.setf("player", "difficulty", "u8", 0)
    for slot, item in enumerate(inventory):
        put_slot(s, "inventory", slot, item, 2 if stack and slot == 0 else 1, 0, False)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("path", "reg", "get_Path", [], ret="str")
    result, _ = run_named("root_bucket_preview_create", s)
    shutil.copyfile(dict(result)["path"]["ret"], trial / "bucket-input.plr")
else:
    world = str(trial / "bucket-played.wld")
    player = str(trial / "bucket-played.plr")
    s = CStream()
    load_plr_as_local(s, world, player)
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    s.dump_tiles("basins", 2050, 294, 2062, 297)
    dump(s, "carried", "inventory", 58)
    res, _ = run_named("root_bucket_preview_readback", s)
    r = dict(res)
    assert not r["loadFailed"]
    basins = []
    final = {(2051, 295): (255, 2), (2058, 295): (255, 1), (2060, 295): (255, 3)}
    if stack:
        final = {}
    cells = ((x, y) for x in range(2050, 2063) for y in range(294, 298))
    for (x, y), (tile, flags, slope, amount, kind, fx, fy, wall) in zip(cells, iter_unpack("<HBBBBhhH", r["basins"]), strict=True):
        rock = y >= 296 or (y == 295 and x in {2050, 2052, 2057, 2059, 2061})
        assert bool(flags & 1) == rock, (x, y, flags)
        assert slope == 0 and (not rock or tile == 1)
        expected_amount, expected_kind = final.get((x, y), (0, 0))
        assert amount == expected_amount and (not amount or kind == expected_kind), (x, y, amount, kind)
        if amount:
            basins.append(dict(x=x, y=y, amount=amount, kind=kind))
    carried = parse(r, "carried", 58)

    if stack:
        inventory[0] = 206
        inventory.append(205)
    assert carried == [[slot, item, 1, 0, 0] for slot, item in enumerate(inventory)], carried
    receipt = "desktop-cursor-readback.json" if stack else "desktop-readback.json"
    (here / receipt).write_text(json.dumps(dict(basins=basins, carried=carried, cells_checked=52), indent=2) + "\n")

    if stack:
        print("Native readback matched the cursor scoop: water bucket in slot 0, one empty bucket in slot 6, and the basin empty.")
    else:
        print("Native loaded final basins and 58 inventory slots. Honey, lava, and shimmer each have 255 units.")
