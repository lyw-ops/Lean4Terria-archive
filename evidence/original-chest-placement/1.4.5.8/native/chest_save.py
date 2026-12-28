#!/usr/bin/env python3
"""Minimal vanilla modify -> SaveWorld -> reload case for chest 126 at (2054,323) of the seed42 copy.
Process 1 (vanilla, fresh copy work/chest_case.wld):
  a. native crafting: local player at x 2055 / floor 296 with 9 Wood, CraftFromNearbyChests on (default); open the
     inventory and craft a Work Bench in the UI -> the 10th wood comes out of chest 126 slot 7 (79 -> 78)
  b. vanilla API edits on the same chest (no raw bytes): name = "Lean测试"; slot 8 = Item.netDefaults(3509) then
     Item.Prefix(PREFIX); slot 9 = netDefaults(58) (Heart, ItemID.Sets.ItemsThatShouldNotBeInInventory);
     slot 0 favorited = true
  c. WorldFile.SaveWorld(false, false, false)  (dedicated-server `save`)
Process 2 (fresh vanilla process): load the saved file, dump chest 126; WorldFile.IsValidWorld.
Independent check: chestcodec.py decodes source and saved file; only chest 126 may differ.
-> work/chest_case.result.json, work/chest_case.chests.json"""
import sys, json, shutil, os, hashlib
from flowlib import *
import chestcodec
BASELINE = "--baseline" in sys.argv          # same process shape, no crafting clicks and no API edits
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PREFIX = int(args[0]) if args else 15
CASE = "chest_baseline" if BASELINE else "chest_case"
SRC = os.path.join(HERE, "source", "seed42_small.wld")
DST = os.path.join(HERE, "work", CASE + ".wld")
for ext in ("", ".bak", ".bak2"):
    if os.path.exists(DST + ext): os.remove(DST + ext)
shutil.copyfile(SRC, DST); os.chmod(DST, 0o644)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
src_sha = sha(SRC)

BOX = (2048, 286, 2062, 297)
f = Session([(0, 3506, 1), (2, 9, 9)], stand=2055, floor=296, box=BOX, name=CASE + "_save", chests=True, world=DST)
s = f.s
for _ in range(10): f.tick("settle")
f.tick("open_inventory", {"Inventory"}, inventory_ui=True)
for _ in range(3): f.tick("inventory_open", inventory_ui=True)
for _ in range(2): f.tick("hover", (), craft_hover=2, inventory_ui=True)
f.tick("click_focus_bench", set() if BASELINE else {"MouseLeft"}, craft_hover=2, inventory_ui=True)
for _ in range(3): f.tick("release", (), craft_hover=2, inventory_ui=True)
f.tick("click_craft_bench", set() if BASELINE else {"MouseLeft"}, craft_hover=2, inventory_ui=True)
for _ in range(3): f.tick("release", (), craft_hover=2, inventory_ui=True)
f.tick("close_inventory", {"Inventory"})
for _ in range(3): f.tick("inventory_closed")
chest_dump(s, "after_craft", 126, range(12))
if not BASELINE:
    chest_reg(s, 126); regsetf(s, "name", "str", "Lean测试")
    chest_item_reg(s, 126, 8); s.callm2("sd8", "reg", "netDefaults", [("i32", 3509)])
    chest_item_reg(s, 126, 8); s.callm2("pre8", "reg", "Prefix", [("i32", PREFIX)], ret="bool")
    chest_item_reg(s, 126, 9); s.callm2("sd9", "reg", "netDefaults", [("i32", 58)])
    chest_item_reg(s, 126, 0); regsetf(s, "favorited", "bool", True)
chest_dump(s, "before_save", 126, range(12))
s.callm2("save", "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.IO.WorldFile")
chest_dump(s, "after_save", 126, range(12))
box0, ticks = f.run(); res1 = f.res
saved_sha = sha(DST)

s2 = CStream(); host_base(s2, DST)
s2.gets("ver", "Terraria.IO.WorldFile", "_versionNumber", "i32"); s2.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
s2.callm2("valid", "static", "IsValidWorld", [("str", DST), ("bool", False)], ret="bool", static_type="Terraria.IO.WorldFile")
chest_dump(s2, "reloaded", 126, range(40))
s2.callm2("find", "static", "FindChest", [("i32", 2054), ("i32", 323)], ret="i32", static_type="Terraria.Chest")
res2, _ = run_named(CASE + "_reload", s2)
r2 = dict(res2)

src_j, _ = chestcodec.decode_file(SRC); out_j, _ = chestcodec.decode_file(DST)
strip = lambda c: {k: v for k, v in c.items() if k != "file_index"}
diff = [(a["file_index"], strip(a), strip(b)) for a, b in zip(src_j["chests"], out_j["chests"]) if strip(a) != strip(b)]
json.dump(out_j, open(os.path.join(HERE, "work", CASE + ".chests.json"), "w"), indent=1, ensure_ascii=False)
result = dict(format="lean4terria-chest-case-v1", note=__doc__, prefix_requested=PREFIX, source_sha256=src_sha,
              source_sha256_after=sha(SRC), saved_sha256=saved_sha, bak_equals_source=sha(DST + ".bak") == src_sha if os.path.exists(DST + ".bak") else None,
              inventory_after=[x[:3] for x in ticks[-1]["inv"]],
              chest126_after_craft=parse_chest(res1, "after_craft"), chest126_before_save=parse_chest(res1, "before_save"),
              chest126_after_save_in_memory=parse_chest(res1, "after_save"), prefix_call=dict(res1)["pre8"]["ret"] if not BASELINE else None,
              reload=dict(version=r2["ver"], loadFailed=r2["failed"], IsValidWorld=r2["valid"]["ret"], FindChest_2054_323=r2["find"]["ret"],
                          chest126=parse_chest(res2, "reloaded")),
              codec=dict(source_count=src_j["count"], saved_count=out_j["count"], saved_section=[out_j["section_offset"], out_j["section_end"]],
                         changed_chests=[dict(file_index=i, source=a, saved=b) for i, a, b in diff]))
json.dump(result, open(os.path.join(HERE, "work", CASE + ".result.json"), "w"), indent=1, ensure_ascii=False)
print("inventory", result["inventory_after"]); print("prefix call", result["prefix_call"])
for k in ("chest126_after_craft", "chest126_before_save", "chest126_after_save_in_memory"): print(k, result[k])
print("reload", {k: v for k, v in result["reload"].items() if k != "chest126"}); print("reloaded", result["reload"]["chest126"])
print("codec changed:", [(d["file_index"], d["saved"]) for d in result["codec"]["changed_chests"]], "counts", src_j["count"], out_j["count"])
print("source unchanged", result["source_sha256"] == result["source_sha256_after"], "bak==source", result["bak_equals_source"])
