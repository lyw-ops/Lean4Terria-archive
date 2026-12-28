"""Create an original character, record native sort results, and reload desktop saves."""
from pathlib import Path
import json
import shutil
import sys

from sortlib import CStream, run_named, setup_native, load_plr_as_local, sf2reg, regidx
from sort_cases import put_slot, dump, parse

here = Path(__file__).parent
trial = Path(sys.argv[1])
fixture = json.loads((here / "fixture.json").read_text())
world, char = (str(trial / name) for name in ("sort-input.wld", "sort-input.plr"))
chest = int((trial / "chest-index").read_text())
holders = ("inventory", chest, "bank4")
names = ("inventory", "chest", "bank4")
sizes = (58, 40, 40)

def dump_glow(s, label, count, storage=False):
    for suffix, shape, method_args in (("Time", "time", []), ("Hue", "hue", [])):
        field = "inventoryGlow" + suffix + ("Chest" if storage else "")
        for slot in range(count):
            sf2reg(s, "Terraria.UI.ItemSlot", field)
            regidx(s, slot)
            s.callm2(f"{label}.{shape}.{slot}", "reg", "ToString", method_args, ret="str")

def read_glow(r, label, count):
    return [[i, int(r[f"{label}.time.{i}"]["ret"]), float(r[f"{label}.hue.{i}"]["ret"])]
            for i in range(count) if int(r[f"{label}.time.{i}"]["ret"]) > 0]

def load(world, char):
    s = CStream()
    load_plr_as_local(s, world, char)
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    return s

if sys.argv[2] == "reference":
    s = CStream()
    setup_native(s, [], stand=2055, floor=296, world=world)
    s.setstr("player", "name", "Sorting Preview")
    s.setf("player", "difficulty", "u8", 0)
    for holder, name in zip(holders, names):
        for row in fixture[name]:
            put_slot(s, holder, *row)
    s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
    s.callm2("reset", "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
    s.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
    s.callm2("path", "reg", "get_Path", [], ret="str")
    result, _ = run_named("root_sort_create", s)
    shutil.copyfile(dict(result)["path"]["ret"], char)

    receipt = {}
    for holder, name, size in zip(holders, names, sizes):
        s = load(world, char)
        dump(s, "before", holder, size)
        s.setf("player", "chest", "i32", -1 if name == "inventory" else -5 if name == "bank4" else chest)
        s.callm2("sort", "static", "SortInventory" if name == "inventory" else "SortChest", [], static_type="Terraria.UI.ItemSorting")
        dump(s, "after", holder, size)
        dump_glow(s, "initial", size, name != "inventory")
        s.callm2("tick", "static", "UpdateInterface", [], static_type="Terraria.UI.ItemSlot")
        dump_glow(s, "next", size, name != "inventory")
        result, _ = run_named(f"root_sort_native_{name}", s)
        r = dict(result)
        assert not r["loadFailed"]
        before = parse(r, "before", size)
        assert before == [row[:4] + [int(row[4])] for row in fixture[name]], (name, before)
        receipt[name] = dict(before=before, after=parse(r, "after", size), initial=read_glow(r, "initial", size),
                             next=read_glow(r, "next", size))
    (here / "desktop-reference.json").write_text(json.dumps(receipt, indent=2) + "\n")
elif sys.argv[2] == "overflow":
    inputs = json.loads((here.parent / "results" / "inventory.json").read_text())
    original = next(case["before"] for case in inputs if case["name"] == "coins_no_free_slot_spawns")
    receipt = {}
    for enabled in (False, True):
        s = CStream()
        setup_native(s, [], stand=2055, floor=296, world=world)
        s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
        for slot, typ, count, prefix, fav in original:
            put_slot(s, "inventory", slot, 4131 if enabled and slot == 0 else typ, count, prefix, fav)
        s.callm2("enable", "player", "set_IsVoidVaultEnabled", [("bool", enabled)])
        dump(s, "before", "inventory", 58)
        s.clear_items()
        s.setf("player", "chest", "i32", -1)
        s.callm2("sort", "static", "SortInventory", [], static_type="Terraria.UI.ItemSorting")
        dump(s, "after", "inventory", 58)
        dump(s, "vault", "bank4", 40)
        s.items("drops")
        result, _ = run_named(f"root_sort_overflow_{enabled}", s)
        r = dict(result)
        receipt[str(enabled).lower()] = dict(
            before=parse(r, "before", 58), after=parse(r, "after", 58), vault=parse(r, "vault", 40),
            drops=[[entry["type"], entry["stack"]] for entry in r["drops"]])
    (here / "overflow-reference.json").write_text(json.dumps(receipt, indent=2) + "\n")
else:
    s = load(str(trial / "sort-played.wld"), str(trial / "sort-played.plr"))
    for holder, name, size in zip(holders, names, sizes):
        dump(s, name, holder, size)
    result, _ = run_named("root_sort_reload", s)
    r = dict(result)
    assert not r["loadFailed"]
    reference = json.loads((here / "desktop-reference.json").read_text())
    saved = {name: parse(r, name, size) for name, size in zip(names, sizes)}
    for name in names:
        assert saved[name] == reference[name]["after"], (name, saved[name], reference[name]["after"])
    (here / "desktop-readback.json").write_text(json.dumps(saved, indent=2) + "\n")
    print("Native load: all 138 desktop-sorted slots agree (58 carried, 40 Gold Chest, 40 Void Vault).")
