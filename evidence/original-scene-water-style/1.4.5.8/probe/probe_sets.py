import json
from craftlib import *
s = CStream(); setup_native(s, [(0, 3506, 1)])
s.dump_arr("noinv", "Terraria.ID.ItemID+Sets", "ItemsThatShouldNotBeInInventory", "bool")
s.dump_arr("container", "Terraria.Main", "tileContainer", "bool")
s.dump_arr("dresser", "Terraria.ID.TileID+Sets", "BasicDresser", "bool")
s.dump_arr("bchest", "Terraria.ID.TileID+Sets", "BasicChest", "bool")
j = json.load(open("work/seed42_chests.json"))
for c in j["chests"]: s.dump2("c%d" % c["file_index"], c["x"], c["y"], c["x"] + 1, c["y"] + 1)
res, _ = run_named("probe_sets", s)
import collections
types = collections.Counter(); bad = []
for t, v in res:
    if t in ("noinv", "container", "dresser", "bchest"): print(t, v)
    elif t.startswith("c") and t[1:].isdigit():
        c = j["chests"][int(t[1:])]; cells = cells2(v, c["x"], c["y"], c["x"] + 1, c["y"] + 1)
        tl = cells[(c["x"], c["y"])]; types[(tl["type"], tl["frameX"] // 36, tl["frameY"])] += 1
print(types)
