from pathlib import Path
import json
import sys

from banklib import CStream, dump_all, load_plr_as_local, parse_all, run_named
from chestcodec import decode_file
from craftlib import chest_dump, parse_chest

folder = Path(sys.argv[1])
receipt = Path(sys.argv[2])
world_path = str(folder / "restock-played.wld")
character_path = str(folder / "restock-played.plr")
start_world, start_data = decode_file(str(folder / "restock-input.wld"))
saved_world, saved_data = decode_file(world_path)
before = start_world["chests"]
after = saved_world["chests"]
(chest,) = [c for c in after if (c["x"], c["y"]) == (2060, 294)]
index = chest["file_index"]
assert [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b] == [index]
assert start_data[start_world["section_end"]:] == saved_data[saved_world["section_end"]:]

stream = CStream()
load_plr_as_local(stream, world_path, character_path)
stream.gets("worldLoadFailed", "Terraria.WorldGen", "loadFailed", "bool")
stream.callm2("validWorld", "static", "IsValidWorld",
              [("str", world_path), ("bool", False)], ret="bool",
              static_type="Terraria.IO.WorldFile")
dump_all(stream, "carried")
chest_dump(stream, "gold", index)
results, _ = run_named("root_restock_desktop_reload", stream)
values = dict(results)
carried = parse_all(results, "carried")
gold_chest = parse_chest(results, "gold")
assert values["validWorld"]["ret"] and not values["worldLoadFailed"], values
assert len(gold_chest["items"]) == 1, gold_chest
remaining = gold_chest["items"][0]["stack"]
split = 50 - remaining
assert 1 < split < 50 and gold_chest["items"] == [
    dict(slot=2, type=97, stack=remaining, prefix=0, favorited=False)], gold_chest
assert carried["inventory"] == [
    dict(slot=i, type=t, stack=n, prefix=0, favorited=False) for i, t, n in
    [(2, 8, 56), (12, 40, 9999), (13, 97, split), (30, 8, 9999), (57, 40, 100)]
], carried
assert carried["bank4"] == [dict(slot=1, type=23, stack=5, prefix=0, favorited=False)]
assert all(carried[b] == [] for b in ("bank", "bank2", "bank3"))
receipt.write_text(json.dumps(dict(validWorld=True, accepted=True, chestCoordinates=[2060, 294],
    chestIndex=index, splitCount=split, goldChest=gold_chest, **carried), indent=2) + "\n")
print(f"Original world and player loaded. Gold Chest held {remaining} musket balls and the carried stack had {split}.")
