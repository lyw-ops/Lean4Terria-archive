from blib import *
from arena import *
sc = dict(name="smoke", stand=STAND, floor=FLOOR, inv=[(0, 205, 3)],
          arena=dict(origin=ORIGIN, map=shelf(features=basin(11, 13, 10, 11))),
          frames=[(40, ("MouseLeft",), (1012, 110))])
out = run_scenario(sc)
for f in out["frames"][18:45]:
    p = f["player"]
    print(f["t"], f["keys"], "anim", p["itemAnimation"], "time", p["itemTime"], "tgt", p["tileTargetX"], p["tileTargetY"], "sel", f["selected"],
          "inv", f["inv"], "mouse", f["mouse"], "pdraw", f["player_draws"], "cells", [c for c in f["cells"] if 1009 <= c[0] <= 1015][:6])
print(out["host_seconds"], "s")
