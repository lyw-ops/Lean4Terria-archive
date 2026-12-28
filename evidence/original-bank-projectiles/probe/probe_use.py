import sys
from projlib import *
item = int(sys.argv[1]) if len(sys.argv) > 1 else 4131
f = Session([(0, item, 1)], box=(2050, 288, 2062, 297), name="probe_use_%d" % item, chests=True, stand=2055, floor=296)
f.proj_update = True
snap = lambda s, p: proj_snap(s, p + "p0", 0)
for _ in range(5): f.tick("settle", after_proj=snap)
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650), after_proj=snap)
for _ in range(60): f.tick("idle", (), ("px", 33000, 4650), after_proj=snap)
box0, ticks = f.run()
for t in ticks[4:40]:
    a = t.get("after_proj", {}); r = {k[3:]: v for k, v in a.items() if k.startswith("p0.")}
    if r and r["active"]: 
        print(t["phase"], {k: (round(v[0], 3), round(v[1], 3)) if isinstance(v, tuple) else v for k, v in r.items() if k in ("type", "position", "velocity", "alpha", "timeLeft", "frame", "frameCounter", "ai0", "ai1", "localAI0", "aiStyle", "width", "height", "tileCollide", "direction", "rotation")})
