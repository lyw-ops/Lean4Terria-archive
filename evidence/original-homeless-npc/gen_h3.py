"""Third family of homeless-spawn worlds, aimed at guards the first two never reached: no prioritized type, a homed list made only of
Old Man / Skeleton Merchant / Travelling Merchant, and a spot exactly at column 11 (left world edge)."""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
rng = random.Random(20261124)
F = ["hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld", "peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee",
     "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord", "shadowOrbSmashed"]
def base(hx, prioritized, ground=None, types=(18,)):
    g = rng.randrange(138, 148)
    w = {f: rng.random() < .3 for f in F}
    w.update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, worldSurface=150.0, maxTilesX=400, maxTilesY=300,
             prioritized=prioritized, timeout=0, houseX=100, houseY=100)
    ground = ground or [g] * 400
    gy = g
    npcs = [[t, True, False, hx + 2 * k, gy, bits(f32((hx + 2 * k) * 16 + 10)), bits(f32(gy * 16 + 20)), -1, -1, True, False] for k, t in enumerate(types)]
    return dict(world=w, players=[], npcs=npcs, window=[0, 399, 0, 175], ground=ground, tiles=[], seed=rng.randrange(1, 2**31 - 1))
cases = []
for _ in range(30): cases.append(base(rng.randrange(60, 340), 0))
for _ in range(60): cases.append(base(rng.randrange(60, 340), rng.choice([18, 19, 20, 22]), types=rng.choice([(37,), (453,), (368,), (37, 453), (37, 368), (453, 368, 37)])))
for hx in (51, 52, 53, 54, 55, 56):
    for _ in range(8):
        g = rng.randrange(138, 148); ground = [g if x <= hx + 30 or abs(x - hx) < 2 else -1 for x in range(400)]
        c = base(hx, rng.choice([18, 19, 20, 22]), ground=ground); c["ground"] = ground
        for n in c["npcs"]: n[4] = g; n[6] = bits(f32(g * 16 + 20))
        cases.append(c)
(ROOT / "hspawn3-scenarios.json").write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases))
