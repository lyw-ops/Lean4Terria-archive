"""Houses for SpawnHomelessNPC: homed NPCs whose home lies in a (valid or broken) room, so QuickFindHome and SpawnTownNPC run for real.
House builder as in ../original-town-npc-spawn/gen.py."""
import json, random, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
rng = random.Random(20261125)
F = ["hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld", "peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee",
     "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord", "shadowOrbSmashed"]
def house(t, x0, floor, wd=10, ht=6, wall=4, door="left", torch=True, chair=True, table=True, roof=30, gap=None, doorType=10):
    top = floor - ht
    for x in range(x0 - 1, x0 + wd + 1):
        t.append([x, top - 1, roof, 0, 0, 0, False]); t.append([x, floor, 30, 0, 0, 0, False])
    for y in range(top, floor):
        for x in range(x0, x0 + wd): t.append([x, y, -1, 0, 0, wall, False])
    for side, xw in (("left", x0 - 1), ("right", x0 + wd)):
        for y in range(top, floor):
            if door == side and y >= floor - 3: t.append([xw, y, doorType, 0 if doorType == 10 else 18 * ((y - (floor - 3)) % 3) * 0, (y - (floor - 3)) * 18, 0, False])
            else: t.append([xw, y, 30, 0, 0, 0, False])
    if gap: t.append([gap[0], gap[1], -1, 0, 0, 0, False])
    if torch: t.append([x0 + wd - 2, top + 1, 4, 0, 0, wall, False])
    if chair: t.append([x0 + 1, floor - 2, 15, 0, 0, wall, False]); t.append([x0 + 1, floor - 1, 15, 0, 18, wall, False])
    if table:
        for k in range(3): t.append([x0 + 3 + k, floor - 2, 14, 18 * k, 0, wall, False]); t.append([x0 + 3 + k, floor - 1, 14, 18 * k, 18, wall, False])
    return (x0 + wd // 2, floor - 3)
def npc(t, x, y, homeless=False, active=True):
    return [t, active, homeless, x, y, bits(f32(x * 16 + 10)), bits(f32(y * 16 + 20)), -1, -1, True, False]
def case(kind):
    g = rng.randrange(145, 152)
    w = {f: rng.random() < .3 for f in F}
    w.update(eclipse=False, dayTime=True, invasionType=0, invasionDelay=0, invasionSize=0, worldSurface=160.0, maxTilesX=400, maxTilesY=300,
             prioritized=rng.choice([18, 19, 20, 22, 38, 54, 107, 108, 124, 17, 178, 207, 208, 209]), timeout=0, houseX=100, houseY=100)
    house_tiles = []
    wd = rng.choice([8, 10, 12]); ht = rng.choice([5, 6, 7])
    x0 = rng.randrange(100, 260)
    flags = dict(torch=True, chair=True, table=True)
    layout = kind
    if kind in ("bystander-homeless", "bystander-homed"): layout = "open"
    if kind == "prioPet": layout = "open" if rng.random() < .75 else "valid"
    if kind.startswith("gated"): layout = "spawned"
    if kind == "broken":
        for k in rng.sample(list(flags), rng.choice([1, 1, 2])): flags[k] = False
    donorType = rng.choice([17, 18, 19, 20]) if w["prioritized"] not in (17, 18, 19, 20) else 22
    side = rng.choice(["left", "right"])
    dt = 11 if layout in ("open", "openbroken") else 10
    inside = house(house_tiles, x0, g, wd=wd, ht=ht, door=side, wall=rng.choice([4, 6, 7]), gap=((x0 + 2, g - 4) if layout == "gap" else None), doorType=dt, **flags)
    if kind == "pet":        # a town pet (category 1) lives in the valid room: the newcomer may share it
        donorType = rng.choice([637, 638, 656])
    if layout in ("open", "closed", "openbroken"):    # donor stands outside the door, on the ground: QuickFindHome may be sent into the empty house
        ox = x0 - 4 if side == "left" else x0 + wd + 3
        hx, hy = ox, g
    else:
        hx, hy = inside[0], rng.choice([g - 3, g - 1, g])
    npcs = [npc(donorType, hx, hy)]
    c = dict(world=w, players=[], npcs=npcs, window=[0, 399, 0, 299], ground=[g] * 400, thick=300, tiles=[], house=house_tiles, canSpawn=[w["prioritized"]],
             seed=rng.randrange(1, 2**31 - 1))
    if layout == "spawned":     # LastFoundHouse in a valid empty room: SpawnTownNPC itself brings the prioritized NPC in
        x1 = x0 + wd + 30 if x0 + wd + 30 < 360 else x0 - wd - 30
        inside2 = house(house_tiles, x1, g, wd=wd, ht=ht)
        w["houseX"], w["houseY"] = inside2
        w["prioritized"] = 22; c["canSpawn"] = [22]; npcs[0][0] = 17
    if kind == "prioPet":     # the newcomer is a town pet (category 1, three NewNPC draws)
        w["prioritized"] = rng.choice([637, 638, 656]); c["canSpawn"] = [w["prioritized"]]
    if kind.startswith("bystander"):   # an NPC that is no donor and no 'homeless' candidate stands in the empty room
        npcs.append(npc(rng.choice([37, 368]), inside[0], inside[1], homeless=(kind == "bystander-homeless")))
    if kind.startswith("gated"):       # the valid empty room is there, but one gate of SpawnHomelessNPC is shut
        why = kind[6:]
        if why == "night": w["dayTime"] = False
        elif why == "eclipse": w["eclipse"] = True
        elif why == "invasion": w.update(invasionType=1, invasionDelay=0, invasionSize=100)
        elif why == "timeout": w["timeout"] = rng.randrange(1, 50000)
        elif why == "priority0": w["prioritized"] = 0
        elif why == "homeless": npcs.append(npc(18, 60, g - 1, homeless=True))
        elif why == "present": npcs.append(npc(22, 70, g - 1))
        else: raise SystemExit(why)
    return c
cases = []
kinds = []
for kind, n in (("valid", 60), ("broken", 60), ("gap", 40), ("open", 120), ("openbroken", 40), ("closed", 40), ("spawned", 80), ("pet", 40), ("prioPet", 40), ("bystander-homeless", 20), ("bystander-homed", 20), ("gated-night", 12), ("gated-eclipse", 12), ("gated-invasion", 12), ("gated-timeout", 12), ("gated-priority0", 12), ("gated-homeless", 12), ("gated-present", 12)):
    for _ in range(n): cases.append(case(kind)); kinds.append(kind)
(ROOT / "hspawn4-scenarios.json").write_text(json.dumps(dict(cases=cases, kinds=kinds), separators=(",", ":")))
print(len(cases))
