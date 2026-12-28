"""What Item.netDefaults(t) makes of the 34 types no sorting whitelist holds. -> ../data/unlisted.json"""
import json
from sortlib import *
T = json.load(open(os.path.join(HERE, "..", "data", "sort_tables_0_6196.json")))
held = {t for v in T["whitelists"].values() for t in v}
UN = [t for t in range(6196) if t not in held]
s = base()
for t in UN:
    s.setinv(20, t, 1); item_field(s, "inventory", 20, "type", "u.%d" % t)
res, _ = run("probe_unlisted", s); r = dict(res)
out = {t: int(r["u.%d" % t]["ret"]) for t in UN}
json.dump(out, open(os.path.join(HERE, "..", "data", "unlisted.json"), "w"))
print(out)
