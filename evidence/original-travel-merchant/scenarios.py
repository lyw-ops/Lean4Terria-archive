"""Declared inputs for the TravelMerchant captures. usage: scenarios.py"""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
rng = random.Random(20261120)
MAIN = ["hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld"]
NPC = ["peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee", "downedMechBoss1", "downedMechBoss2",
       "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord"]
FLAGS = MAIN + NPC + ["shadowOrbSmashed"]
cases = []
def flags(p):
    d = {f: rng.random() < p for f in FLAGS}
    if d["downedMechBoss1"] and d["downedMechBoss2"] and d["downedMechBoss3"]: d["downedMechBossAny"] = True
    return d
LUCKS = [0.0, 0.0, 0.0, 0.1, 0.25, 0.5, 0.9, -0.1, -0.5, -0.9]
for k in range(8000):
    p = rng.choice([0.0, 0.2, 0.5, 0.9, 1.0])
    players = [[rng.randrange(0, 8), bits(f32(rng.choice(LUCKS)))] for _ in range(rng.choice([1, 1, 2, 3]))]
    players = list({a: [a, b] for a, b in players}.values())
    cases.append(dict(flags=flags(p), expert=rng.random() < .4, players=players, seed=rng.randrange(1, 2**31 - 1)))
(ROOT / "shop-scenarios.json").write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases), "shop cases")
