from banklib import *
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for i, (x, y, st) in enumerate([(2060, 295, 25), (2062, 295, 36)]):
    place_tile(s, x, y, 21, "pt%d" % i, style=st)
s.dump2("b", 2059, 293, 2064, 295)
for x, y in ((2060, 294), (2060, 295), (2059, 294), (2062, 294), (2061, 294)):
    s.callm2("f%d_%d" % (x, y), "static", "FindChest", [("i32", x), ("i32", y)], ret="i32", static_type="Terraria.Chest")
res, _ = run_named("probe_place_chest", s); r = dict(res)
print({k: v["ret"] for k, v in r.items() if k.startswith(("pt", "f"))})
c = cells2(r["b"], 2059, 293, 2064, 295); print({k: "%d@%d,%d" % (v["type"], v["frameX"], v["frameY"]) for k, v in c.items() if v["active"] and v["type"] in (21,)})
