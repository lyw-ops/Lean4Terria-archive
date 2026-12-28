import json, sys
from voidlib import *
s = new_session()
inv = {0: (OPEN_BAG, 1)}
inv.update({k: (3507, 1) for k in range(1, 50)})   # 49 copper shortswords: main inventory full
reset(s, inv, {})
spawn_item(s, "spawn", 2, 7, (PX + 4, PY + 20))
for t in range(3): tick(s, "t%d" % t)
r, log = run_session("smoke", s)
print("spawn ->", r["spawn"])
for t in range(3):
    o = parse_tick(r, "t%d" % t)
    print(json.dumps(o)[:1500])
