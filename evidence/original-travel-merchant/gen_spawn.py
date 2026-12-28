"""Declared worlds for the SpawnTravelNPC / UnspawnTravelNPC captures: small 400x300 world, flat-ish ground with obstacles, town NPCs, players."""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
rng = random.Random(20261121)
F = ["hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld", "peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee",
     "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord", "shadowOrbSmashed"]
TOWN = [17, 18, 19, 20, 22, 37, 38, 54, 107, 108, 124, 160, 178, 207, 208, 209, 227, 228, 229, 353, 369, 441, 550, 588, 633, 663]
W, H = 400, 300
def world(**kw):
    w = {f: rng.random() < 0.3 for f in F}
    w.update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, worldSurface=rng.choice([150.0, 150.0, 160.5, 146.25]), maxTilesX=W, maxTilesY=H)
    w.update(kw); return w
def terrain():
    ground, g = [], rng.randrange(138, 148)
    for x in range(W):
        g = max(135, min(149, g + rng.choice([-1, 0, 0, 0, 1])))
        ground.append(g)
    extras = []
    for _ in range(rng.choice([0, 5, 20, 60])):
        x = rng.randrange(20, W - 20); y = ground[x] - rng.randrange(1, 6)
        kind = rng.choice(["block", "platform", "liquid", "half", "slope", "inactive", "plant"])
        t = {"block": (0, True, False, 0, False, 0), "platform": (19, True, False, 0, False, 0), "liquid": (0, False, False, rng.randint(1, 255), False, 0),
             "half": (0, True, False, 0, True, 0), "slope": (0, True, False, 0, False, rng.randint(1, 4)), "inactive": (0, True, True, 0, False, 0),
             "plant": (3, True, False, 0, False, 0)}[kind]
        extras.append([x, y, t[0], t[1], t[2], t[3], t[4], t[5]])
    return ground, extras
def case(kind):
    ground, extras = terrain()
    w = world(eclipse=rng.random() < .03, dayTime=rng.random() > .08, invasionType=rng.choice([0, 0, 0, 1]), invasionDelay=rng.choice([0, 0, 5]), invasionSize=rng.choice([0, 100]))
    npcs = []
    hx = rng.randrange(60, 340)
    for _ in range(rng.choice([0, 1, 2, 2, 3, 5, 7])):
        t = rng.choice(TOWN); hl = rng.random() < .25
        x = max(5, min(W - 5, hx + rng.randint(-40, 40))); y = ground[x] - 1
        room = [rng.randint(-1, 0) if False else -1, -1]
        if hl and rng.random() < .6:
            rx = max(12, min(W - 12, hx + rng.randint(-25, 25))); room = [rx, ground[rx] - 1]
        npcs.append([t, rng.random() < .93, hl, x, y, bits(f32(x * 16 + 10)), bits(f32(y * 16 + 20)), room[0], room[1], True])
    if rng.random() < .05: npcs.append([1, True, False, hx, ground[hx] - 1, bits(f32(hx * 16)), bits(f32(ground[hx] * 16)), -1, -1, False])
    if kind == "unspawn" or rng.random() < .06:
        x = rng.randrange(20, W - 20)
        npcs.append([368, rng.random() < .9, False, x, ground[x] - 1, bits(f32(x * 16 + rng.choice([0, 2, 8]))), bits(f32((ground[x] - 1) * 16 + rng.choice([0, 6]))), -1, -1, True])
    players = []
    for k in range(rng.choice([1, 1, 2, 3])):
        px = rng.choice([rng.uniform(0, 400 * 16), hx * 16 + rng.uniform(-3000, 3000)]); py = rng.choice([100 * 16, ground[min(W - 1, max(0, int(px / 16)))] * 16 - 42, rng.uniform(0, 290 * 16)])
        players.append([k, bits(f32(px)), bits(f32(py)), 20, 42, bits(f32(rng.choice([0.0, 0.0, 0.3, -0.4])))])
    return dict(world=w, players=players, npcs=npcs, window=[0, W - 1, 0, 175] if kind == "spawn" else [0, 0, 0, 0], ground=ground, tiles=extras, seed=rng.randrange(1, 2**31 - 1))
spawn = [case("spawn") for _ in range(1500)]
# forced first hit: day, no invasion, no 368, a homed town NPC and open ground
for c in spawn[:300]:
    c["world"].update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0)
    c["npcs"] = [n for n in c["npcs"] if n[0] != 368]
    if not any(n[1] and n[9] and n[0] != 37 and not n[2] for n in c["npcs"]):
        x = 200; c["npcs"].append([18, True, False, x, c["ground"][x] - 1, bits(f32(x * 16 + 10)), bits(f32((c["ground"][x] - 1) * 16 + 20)), -1, -1, True])
unspawn = [case("unspawn") for _ in range(800)]
for c in unspawn: c["ground"] = []; c["tiles"] = []
(ROOT / "spawn-scenarios.json").write_text(json.dumps(dict(cases=spawn), separators=(",", ":")))
(ROOT / "unspawn-scenarios.json").write_text(json.dumps(dict(cases=unspawn), separators=(",", ":")))
print(len(spawn), "spawn,", len(unspawn), "unspawn")
