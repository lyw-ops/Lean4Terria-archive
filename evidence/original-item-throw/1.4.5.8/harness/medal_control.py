#!/usr/bin/env python3
"""Control: one Player.Update with no input deletes item 3822 (Defender Medal) from the inventory; it is not moved
to a bank. This is why replay frames that hold a 3822 are excluded (gen_cases.py). -> ../results/medal_control.json"""
import json
from throwlib import *
s = base(); s.clear_items()
s.setinv(10, 3822, 30); s.setinv(11, 2, 5)
s.dumpinv("a")
for b in ("bank", "bank2", "bank3", "bank4"):
    for k in range(40): player_reg(s); regf(s, b); regf(s, "item"); regidx(s, k); regfield(s, "b.%s.%d" % (b, k), "type", "i32")
s.swap("UpdatePlayers"); s.keys(set()); s.calli("Update", WHO)
s.dumpinv("b")
for b in ("bank", "bank2", "bank3", "bank4"):
    for k in range(40): player_reg(s); regf(s, b); regf(s, "item"); regidx(s, k); regfield(s, "a.%s.%d" % (b, k), "type", "i32")
res, _ = run("medal_control", s); r = dict(res)
out = dict(before=[[k, *v] for k, v in enumerate(r["a"]) if v[0]], after=[[k, *v] for k, v in enumerate(r["b"]) if v[0]],
           banks_with_3822=[k for k, v in r.items() if ".bank" in k and v == 3822])
json.dump(out, open(os.path.join(HERE, "..", "results", "medal_control.json"), "w")); print(out)
