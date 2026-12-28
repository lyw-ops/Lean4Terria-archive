import sys
from projlib import *
item = int(sys.argv[1]) if len(sys.argv) > 1 else 4131
f = Session([(0, item, 1)], box=(2050, 288, 2062, 297), name="probe_use2_%d" % item, chests=True, stand=2055, floor=296)
f.proj_update = True
def snap(s, p):
    for i in range(4): proj_reg(s, i); regfield(s, p + "a%d" % i, "active", "bool"); proj_reg(s, i); regfield(s, p + "t%d" % i, "type", "i32")
for _ in range(5): f.tick("settle", after_proj=snap)
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650), after_proj=snap)
for _ in range(40): f.tick("idle", (), ("px", 33000, 4650), after_proj=snap)
box0, ticks = f.run()
for k, t in enumerate(ticks):
    a = t.get("after_proj", {})
    act = [(i, a["t%d" % i]) for i in range(4) if a["a%d" % i]]
    if act or 4 <= k <= 8: print(k, t["phase"], t["player"]["itemAnimation"], t["player"]["itemTime"], act)
