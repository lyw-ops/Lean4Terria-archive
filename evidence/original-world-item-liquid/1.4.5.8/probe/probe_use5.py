import sys
from projlib import *
item = int(sys.argv[1]) if len(sys.argv) > 1 else 4131
f = Session([(0, item, 1)], box=(2050, 288, 2062, 297), name="probe_use5_%d" % item, chests=True, stand=2055, floor=296)
f.proj_update = True
for _ in range(5): f.tick("settle")
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650), extra=lambda s, p: proj_snap(s, p + "q", 0))
box0, ticks = f.run()
o = parse_proj(ticks[-1]["extra"], "q"); print({k: v for k, v in o.items() if not k.endswith("_bits")})
