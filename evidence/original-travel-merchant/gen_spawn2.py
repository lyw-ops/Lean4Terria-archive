"""Second family of declared worlds for SpawnTravelNPC: terrain shapes that the random worlds rarely hit (homes on solid ground, narrow
walkable extents, platforms, half bricks, slopes, null holes, dense obstacles, a wide world, a deep world)."""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
rng = random.Random(20261122)
F = ["hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld", "peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee",
     "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord", "shadowOrbSmashed"]
def world(W=400, H=300, ws=150.0):
    w = {f: rng.random() < 0.3 for f in F}
    w.update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, worldSurface=ws, maxTilesX=W, maxTilesY=H); return w
def players(hx, gy):
    out = []
    for k in range(rng.choice([0, 1, 1, 2])):
        px = rng.choice([hx * 16 + rng.uniform(-2500, 2500), rng.uniform(0, 380 * 16)]); py = rng.choice([gy * 16 - 60, gy * 16 - 900, 100 * 16])
        out.append([k, bits(f32(px)), bits(f32(py)), 20, 42, bits(f32(rng.choice([0.0, 0.0, 0.25, -0.25])))])
    return out
def npc(t, x, y, homeless=False, room=(-1, -1)):
    return [t, True, homeless, x, y, bits(f32(x * 16 + 10)), bits(f32(y * 16 + 20)), room[0], room[1], True]
def case(fam, W=400, H=300, ws=150.0, g=None, window_y=175):
    g = g or rng.randrange(138, 148)
    hx = rng.randrange(60, W - 60)
    ground = [g] * W
    tiles, nulls = [], []
    w = world(W, H, ws)
    homes = []
    if fam == "flat":
        pass
    elif fam == "narrow":
        k, m = rng.choice([1, 2, 3, 5, 11]), rng.choice([1, 2, 3, 5, 11])
        tiles += [[hx - k, g - 1, 0, True, False, 0, False, 0], [hx + m, g - 1, 0, True, False, 0, False, 0]]
    elif fam == "platform":
        for x in range(hx - 4, hx + 5): tiles.append([x, g, 19, True, False, 0, False, 0])
        if rng.random() < .5: tiles.append([hx + rng.randint(-8, 8), g - 3, 19, True, False, 0, False, 0])
    elif fam == "shape":
        for x in range(hx - 8, hx + 9):
            r = rng.random()
            if r < .2: tiles.append([x, g, 0, True, False, 0, True, 0])
            elif r < .4: tiles.append([x, g, 0, True, False, 0, False, rng.randint(1, 4)])
            elif r < .5: tiles.append([x, g, 0, True, True, 0, False, 0])
    elif fam == "null":
        for x in rng.sample(range(hx - 9, hx + 10), 4): nulls.append([x, g, -1, False, False, 0, False, 0])
    elif fam == "dense":
        for _ in range(rng.choice([30, 80, 160])):
            x = hx + rng.randint(-12, 12); y = g - rng.randint(1, 9)
            kind = rng.choice(["block", "platform", "liquid", "half", "slope", "inactive"])
            t = {"block": (0, True, False, 0, False, 0), "platform": (19, True, False, 0, False, 0), "liquid": (0, False, False, rng.randint(1, 255), False, 0),
                 "half": (0, True, False, 0, True, 0), "slope": (0, True, False, 0, False, rng.randint(1, 4)), "inactive": (0, True, True, 0, False, 0)}[kind]
            tiles.append([x, y, *t])
    elif fam == "wide":
        W = 1200; w["maxTilesX"] = W; hx = rng.randrange(480, 720)
        ground = [(-1 if 14 < abs(x - hx) < 250 else g) for x in range(W)]
        for x in range(0, W): 
            if ground[x] >= 0 and abs(x - hx) >= 250 and rng.random() < .9: tiles.append([x, 9, 0, True, False, 0, False, 0])
    elif fam == "wide2":
        # no ground within 275 columns of the home: the search rings run past the top clamp (ring > bestY - 10);
        # a ceiling of solid tiles in row 9 beyond 262 columns is only seen when the scan starts at row 9
        W = 1200; w["maxTilesX"] = W; hx = rng.randrange(560, 640)
        ground = [(-1 if 14 < abs(x - hx) < 275 else g) for x in range(W)]
        for x in range(W):
            if abs(x - hx) >= 262 and rng.random() < .95: tiles.append([x, 9, 0, True, False, 0, False, 0])
    elif fam == "deep":
        ws = rng.choice([270.5, 262.0]); w["worldSurface"] = ws; g = rng.randrange(255, 266); ground = [g] * W
        if rng.random() < .5:
            for k in range(30): tiles.append([hx + rng.randint(-60, 60), rng.randint(g - 8, g - 1), 0, True, False, rng.choice([0, 0, 40]), False, 0])
    gy = ground[hx] if ground[hx] >= 0 else g
    npcs = [npc(rng.choice([18, 17, 19, 22, 108, 124]), hx, gy)]
    for _ in range(rng.choice([0, 1, 2])):
        x = hx + rng.randint(-15, 15); npcs.append(npc(rng.choice([18, 19, 20, 22, 54]), x, ground[x] if 0 <= x < W and ground[x] >= 0 else gy))
    if rng.random() < .15: npcs = [npc(18, hx, gy, True, (hx + rng.randint(-5, 5), gy))] + npcs[1:]
    return dict(world=w, players=players(hx, gy), npcs=npcs, window=[0, W - 1, 0, window_y if fam != "deep" else 299], ground=ground, tiles=tiles + nulls, seed=rng.randrange(1, 2**31 - 1))
cases = []
for fam, n in (("flat", 120), ("narrow", 200), ("platform", 100), ("shape", 150), ("null", 80), ("dense", 200), ("wide", 25), ("deep", 40), ("wide2", 20)):
    for _ in range(n): cases.append(case(fam))
(ROOT / "spawn2-scenarios.json").write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases), "spawn2 cases")
