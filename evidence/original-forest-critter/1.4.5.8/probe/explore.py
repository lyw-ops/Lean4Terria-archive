#!/usr/bin/env python3
"""One look at the fixture: statics, the spawned player, NPC slots, and one NPC.SpawnNPC() with a given seed."""
import sys
from forestlib import *
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = CStream()
world = os.path.join(WORK, "explore.wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
setup(s, world, [("Main", "dayTime", "bool", True), ("Main", "time", "f64", 27000.0)])
statics(s, "st."); player_capture(s, "p0."); npcs_capture(s, "n0.")
s.seed(seed); rng_capture(s, "r0.")
s.callm2("spawn", "static", "SpawnNPC", [], static_type="Terraria.NPC")
rng_capture(s, "r1."); npcs_capture(s, "n1."); statics(s, "st1.")
res, log = run_named("explore", s)
os.remove(world)
flat = {}
for t, v in res:
    if isinstance(v, dict) and "ret" in v: v = v["ret"]
    flat[t] = v
json.dump(flat, open(os.path.join(WORK, "explore-%d.json" % seed), "w"), indent=0, default=str)
open(os.path.join(WORK, "explore-%d.log" % seed), "w").write(log)
for k, v in flat.items():
    if k.startswith(("st.", "p0.")): print(k, v)
for i in range(200):
    if flat["n0.npc%d.active" % i] or flat["n1.npc%d.active" % i]:
        print(i, [flat["n%d.npc%d.%s" % (j, i, f)] for j in (0, 1) for f in ("active", "type", "netID", "position")])
from placelib import draws_between
print("draws", draws_between(0, [flat["r0.rng%d" % k] for k in range(56)], [flat["r1.rng%d" % k] for k in range(56)]))
print("safeRange after", flat["st1.safeRangeX"], flat["st1.safeRangeY"])
