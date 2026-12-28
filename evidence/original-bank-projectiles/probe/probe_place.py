from dungeon import *
s = CStream(); setup_native(s, [(0, 3506, 1)], **STAND)
s.dump2("before", 3220, 602, 3226, 605)
for i, (x, y) in enumerate([(3223, 603), (3224, 603), (3213, 603), (2060, 295)]):
    place_object(s, x, y, 29, "po%d" % i); place_tile(s, x, y, 29, "pt%d" % i)
    s.dump2("after%d" % i, x - 1, y, x + 2, y)
res, _ = run_named("probe_place", s); r = dict(res)
c = cells2(r["before"], 3220, 602, 3226, 605)
for y in range(602, 606): print(y, [(x, c[(x, y)]["type"] if c[(x, y)]["active"] else None, c[(x, y)]["slope"], c[(x, y)]["half"], c[(x, y)]["wall"], c[(x, y)]["liquid"]) for x in range(3220, 3227)])
for i, (x, y) in enumerate([(3223, 603), (3224, 603), (3213, 603), (2060, 295)]):
    cc = cells2(r["after%d" % i], x - 1, y, x + 2, y)
    print((x, y), r["po%d" % i]["ret"], r["pt%d" % i]["ret"], {k: (v["type"], v["frameX"]) for k, v in cc.items() if v["active"]})
