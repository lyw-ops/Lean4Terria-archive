#!/usr/bin/env python3
"""ContentSamples.ItemsByType[type].maxStack for every 1.4.5.8 item type (EmergencyStacking reads WorldItem.maxStack,
which is the inner Item.maxStack after SetDefaults). -> ../data/max_stack.json"""
import json
from sortlib import *
from projlib import regfield
N = 6196
s = base()
for t in range(N):
    sf2reg(s, "Terraria.ID.ContentSamples", "ItemsByType"); s.callm2("_g", "reg", "get_Item", [("i32", t)], ret="reg")
    regfield(s, "m.%d" % t, "maxStack", "i32")
res, _ = run("export_maxstack", s); r = dict(res)
out = [r["m.%d" % t] for t in range(N)]
json.dump(out, open(os.path.join(HERE, "..", "data", "max_stack.json"), "w"))
import collections; print(collections.Counter(out).most_common(12))
print({t: out[t] for t in (2, 4, 58, 71, 72, 73, 74, 75, 184, 267, 3822, 1922)})
