"""Declared worlds for SpawnHomelessNPC / UnspawnHomelessNPC. Terrain families are those of the TravelMerchant captures
(../original-travel-merchant/gen_spawn2.py and gen_spawn.py), with the homeless-specific world and NPC fields added."""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
T = ROOT.parent / "original-travel-merchant"
def load(name, stop):
    src = (T / name).read_text()
    src = src[:src.index(stop)]
    ns = {"__file__": str(T / name)}
    exec(compile(src, name, "exec"), ns)
    return ns
g2 = load("gen_spawn2.py", "cases = []")
g1 = load("gen_spawn.py", "spawn = [case")
f32, bits = g1["f32"], g1["bits"]
rng = random.Random(20261123)
TYPES = [18, 19, 20, 22, 38, 54, 107, 108, 124, 17, 160, 178, 207, 208, 209, 227, 228, 229, 353, 369, 441, 550, 588, 633, 663]
def dress(c):
    w = c["world"]
    w.update(prioritized=rng.choice([t for t in TYPES if t != 160]), timeout=rng.choice([0, 0, 0, 0, 0, 0, 0, 100]), houseX=rng.choice([100, 100, 300, 180]), houseY=rng.choice([100, 100, 120]))
    w["getGoodWorld"] = rng.random() < .25
    # NPC list: homed town NPCs from the family; sometimes the prioritized type already lives here, sometimes a homeless NPC does, sometimes none are homed
    npcs = [n + [False] for n in c["npcs"]]
    r = rng.random()
    if r < .07: npcs.append([w["prioritized"], True, False, 100, 140, bits(f32(1600)), bits(f32(2240)), -1, -1, True, False])
    elif r < .14: npcs.append([rng.choice([18, 22, 160, 37, 368]), True, True, 120, 141, bits(f32(1920)), bits(f32(2256)), -1, -1, True, False])
    elif r < .2: npcs = [n for n in npcs if n[2]]
    for n in npcs:
        if n[0] == w["prioritized"] and rng.random() < .5: n[0] = 20 if w["prioritized"] != 20 else 19
    c["npcs"] = npcs
    return c
spawn = [dress(g1["case"]("spawn")) for _ in range(1500)]
for c in spawn[:300]:    # forced first hit: a day, no invasion, no timeout, a homed NPC, no prioritized NPC yet, no homeless NPC
    c["world"].update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, timeout=0)
    c["npcs"] = [n for n in c["npcs"] if not n[2] and n[0] != c["world"]["prioritized"]]
    if not any(n[1] and n[9] and n[0] not in (37, 453, 368) for n in c["npcs"]):
        x = 200; c["npcs"].append([18 if c["world"]["prioritized"] != 18 else 19, True, False, x, c["ground"][x] - 1, bits(f32(x * 16 + 10)), bits(f32((c["ground"][x] - 1) * 16 + 20)), -1, -1, True, False])
spawn2 = []
for fam, n in (("flat", 80), ("narrow", 140), ("platform", 60), ("shape", 100), ("null", 50), ("dense", 120), ("wide", 15), ("deep", 30), ("wide2", 20)):
    for _ in range(n):
        c = dress(g2["case"](fam))
        c["world"].update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, timeout=0)
        c["npcs"] = [n_ for n_ in c["npcs"] if not n_[2] and n_[0] != c["world"]["prioritized"]]
        if not any(n_[9] and n_[0] not in (37, 453, 368) for n_ in c["npcs"]):
            c["npcs"].append([19 if c["world"]["prioritized"] != 19 else 20, True, False, 200, c["ground"][200] if c["ground"][200] >= 0 else 145, bits(f32(3210)), bits(f32(2300)), -1, -1, True, False])
        spawn2.append(c)
unspawn = []
for _ in range(900):
    c = g1["case"]("unspawn"); c["ground"] = []; c["tiles"] = []
    npcs = []
    for _k in range(rng.choice([0, 1, 2, 3, 5])):
        t = rng.choice(TYPES); x = rng.randrange(20, 380); y = rng.randrange(120, 150)
        npcs.append([t, rng.random() < .9, rng.random() < .6, x, y, bits(f32(x * 16 + rng.choice([0, 8, 10]))), bits(f32(y * 16 + rng.choice([0, 6, 20]))), -1, -1, rng.random() < .85, rng.random() < .7])
    c["npcs"] = npcs
    c["world"].update(prioritized=18, timeout=0, houseX=100, houseY=100)
    unspawn.append(c)
(ROOT / "hspawn-scenarios.json").write_text(json.dumps(dict(cases=spawn), separators=(",", ":")))
(ROOT / "hspawn2-scenarios.json").write_text(json.dumps(dict(cases=spawn2), separators=(",", ":")))
(ROOT / "hunspawn-scenarios.json").write_text(json.dumps(dict(cases=unspawn), separators=(",", ":")))
print(len(spawn), len(spawn2), len(unspawn))
