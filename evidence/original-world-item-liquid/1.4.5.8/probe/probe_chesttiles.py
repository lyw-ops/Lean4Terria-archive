import json
from craftlib import *
j = json.load(open("work/seed42_chests.json"))
s = CStream(); setup_native(s, [(0, 3506, 1)])
for c in j["chests"]: s.dump2("c%d" % c["file_index"], c["x"], c["y"], c["x"] + 1, c["y"] + 1)
for c in j["chests"]: s.callm2("lk%d" % c["file_index"], "static", "IsLocked", [("i32", c["x"]), ("i32", c["y"])], ret="bool", static_type="Terraria.Chest")
res, _ = run_named("probe_chesttiles", s)
out = []
for t, v in res:
    if t.startswith("c") and t[1:].isdigit():
        c = j["chests"][int(t[1:])]; tl = cells2(v, c["x"], c["y"], c["x"] + 1, c["y"] + 1)[(c["x"], c["y"])]
        c["tile"] = tl["type"]; c["frameX"] = tl["frameX"]; c["frameY"] = tl["frameY"]
    if t.startswith("lk"): j["chests"][int(t[2:])]["locked"] = v["ret"]
json.dump([{k: c[k] for k in ("file_index", "x", "y", "tile", "frameX", "frameY", "locked")} | {"n_items": len(c["items"])} for c in j["chests"]], open("work/seed42_chest_tiles.json", "w"), indent=0)
import math
pts = [(c["x"] * 16 + 16, c["y"] * 16 + 16, c) for c in j["chests"]]
best = []
for a in pts:
    near = [b for b in pts if math.hypot(a[0] - b[0], a[1] - b[1]) <= 1100 and b is not a]
    best.append((len(near), a[2]["file_index"], [(b[2]["file_index"], b[2]["tile"], b[2]["locked"]) for b in near]))
best.sort(reverse=True)
for b in best[:8]: print(b, j["chests"][b[1]]["x"], j["chests"][b[1]]["y"], j["chests"][b[1]]["tile"], j["chests"][b[1]]["locked"])
print("locked:", [(c["file_index"], c["x"], c["y"], c["tile"], c["frameX"]) for c in j["chests"] if c["locked"]])
print("dressers:", [(c["file_index"], c["x"], c["y"], c["frameX"]) for c in j["chests"] if c["tile"] == 88])
