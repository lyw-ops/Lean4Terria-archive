"""Build a private vanilla player and read back the copy after the macOS chest trial."""
from pathlib import Path
import json, shutil, sys
from sortlib import CStream, setup_native, run_named, load_plr_as_local
from sort_cases import put_slot, dump, parse
from craftlib import chest_dump, parse_chest

trial = Path(sys.argv[1])
here = Path(__file__).parent
source = str(trial / "chest-input.wld")
char = str(trial / "chest-input.plr")
if sys.argv[2] == "create":
    s = CStream()
    setup_native(s, [], stand=2055, floor=296, world=source)
    s.setstr("player", "name", "Chest Preview")
    s.setf("player", "difficulty", "u8", 0)
    for row in [(0, 48, 2, 0, False), (1, 6121, 1, 0, False), (2, 3509, 1, 0, False),
                (3, 3884, 1, 0, False), (10, 9, 12, 0, False), (11, 3506, 1, 38, False)]:
        put_slot(s, "inventory", *row)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("path", "reg", "get_Path", [], ret="str")
    result, _ = run_named("root_chest_preview_create", s)
    shutil.copyfile(dict(result)["path"]["ret"], char)
else:
    from chestcodec import decode_file
    from struct import iter_unpack
    world = str(trial / "chest-played.wld")
    player = str(trial / "chest-played.plr")
    records, _ = decode_file(world)
    s = CStream()
    load_plr_as_local(s, world, player)
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    fixture = {"dresser": (2052, 88, 64, 3), "crystal": (2056, 467, 0, 2), "wooden": (2059, 21, 0, 2)}
    for label, (x, tile, style, width) in fixture.items():
        found = [c["file_index"] for c in records["chests"] if (c["x"], c["y"]) == (x, 294)]
        assert len(found) == 1, (label, found)
        s.callm2(label + "_index", "static", "FindChest", [("i32", x), ("i32", 294)], ret="i32", static_type="Terraria.Chest")
        chest_dump(s, label, found[0])
        s.dump_tiles(label + "_tiles", x, 294, x + width - 1, 296)
    dump(s, "carried", "inventory", 58)
    res, _ = run_named("root_chest_preview_readback", s)
    r = dict(res)
    assert not r["loadFailed"]
    out = {}
    for label, (x, tile, style, width) in fixture.items():
        slots = parse_chest(res, label)["items"]
        rows = list(iter_unpack("<HBBBBhhH", r[label + "_tiles"]))
        expected = [(tile, (style * width + dx) * 18, dy * 18) if dy < 2 else (0, -1, -1)
                    for dx in range(width) for dy in range(3)]
        assert all(row[1] & 1 for row in rows)
        got = [(typ, fx if y % 3 < 2 else -1, fy if y % 3 < 2 else -1)
               for y, (typ, flags, slope, liquid, kind, fx, fy, wall) in enumerate(rows)]
        assert got == expected, (label, got, expected)
        assert all(row[3] == 0 for row in rows)
        index = r[label + "_index"]["ret"]
        assert index >= 0
        out[label] = dict(index=index, coordinates=[x,294], tiles=got, items=slots)
    assert out["wooden"]["items"] == [
        dict(slot=0, type=9, stack=12, prefix=0, favorited=False),
        dict(slot=1, type=3506, stack=1, prefix=38, favorited=False)]
    assert out["dresser"]["items"] == out["crystal"]["items"] == []
    carried = parse(r, "carried", 58)
    assert carried == [[0, 48, 1, 0, 0], [2, 3509, 1, 0, 0], [4, 306, 1, 0, 0]], carried
    out["carried"] = carried
    (here / "desktop-readback.json").write_text(json.dumps(out, indent=2) + "\n")
    print("Native readback passed: 14 container parts, 7 supports, 120 storage slots, 58 carried slots.")
