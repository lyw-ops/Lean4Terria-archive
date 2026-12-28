#!/usr/bin/env python3
"""Seed search (one host run): for seed in range: SEEDRAND(seed); NPC.SpawnNPC(); record the number of draws and any new
NPC (slot, netID, position); a new NPC is deactivated again before the next seed.  -> work/search.json"""
import sys
from forestlib import *
from placelib import draws_between
lo, hi = int(sys.argv[1]), int(sys.argv[2])
SLOTS = range(0, 24)
s = CStream()
world = os.path.join(WORK, "search.wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
setup(s, world, [("Main", "dayTime", "bool", True), ("Main", "time", "f64", 27000.0)])
for i in range(200): npc_reg(s, i); regf(s, "active"); regval(s, "base%d" % i, "bool")
for seed in range(lo, hi):
    s.seed(seed)
    s.callm2("sp%d" % seed, "static", "SpawnNPC", [], static_type="Terraria.NPC")
    rng_capture(s, "r%d." % seed)
    for i in SLOTS:
        for f, k in (("active", "bool"), ("netID", "i32"), ("position", "vec2")):
            npc_reg(s, i); regf(s, f); regval(s, "s%d.%d.%s" % (seed, i, f), k)
    for i in SLOTS: npc_reg(s, i); regsetf(s, "active", "bool", False)   # base slots 0..23 are all inactive in this fixture
res, log = run_named("search", s)
os.remove(world)
flat = {t: v for t, v in res}
base = [flat["base%d" % i] for i in range(200)]
assert not any(base[:24]), base[:24]
out = []
def fresh(seed):
    a = [0] * 56; # UnifiedRandom(seed) initial table (same as .NET Random)
    return None
import uni
for seed in range(lo, hi):
    after = [flat["r%d.rng%d" % (seed, k)] for k in range(56)]
    n, _ = draws_between(0, uni.UnifiedRandom(seed).seed, after)
    new = [(i, flat["s%d.%d.netID" % (seed, i)], flat["s%d.%d.position" % (seed, i)]) for i in SLOTS
           if flat["s%d.%d.active" % (seed, i)] and not base[i]]
    out.append(dict(seed=seed, draws=n, new=new))
json.dump(dict(base=base, rows=out), open(os.path.join(WORK, "search-%d-%d.json" % (lo, hi)), "w"))
from collections import Counter
print(Counter(r["draws"] for r in out).most_common(30))
print([r for r in out if r["new"]][:20])
