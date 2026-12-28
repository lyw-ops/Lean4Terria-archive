"""Declared scenarios for OriginalTownNpcSpawn: worlds, houses, NPCs, players (inventory, coins, life), statics and an
operation sequence. usage: gen.py OUT.json [count-per-random-family]"""
import json, random, struct, sys
from pathlib import Path

W, H = 320, 300
rng = random.Random(20261120)


def bits(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]


def base(name, seed=None, ws=160.0, ground=150):
    return dict(name=name, seed=seed if seed is not None else rng.randrange(1, 2**31 - 1),
                world=dict(W=W, H=H, worldSurface=ws, dungeonX=-1, dungeonY=-1, invasionType=0, updateRate=1, npcSpawnPeriod=20,
                           flags={}, unlocked={}),
                ground=[ground] * W, tiles=[], nulls=[], npcs=[], protected=[], rooms=[], players=[],
                statics=dict(checkForSpawns=7199, npcSpawnDelay=19, prioritized=0, canSpawn=[]), ops=[])


def house(c, x0, floor, wd=10, ht=6, wall=4, door="left", torch=True, chair=True, table=True, roof=30, gap=None):
    """Interior x0..x0+wd-1, rows floor-ht..floor-1; floor row is solid ground (type 0) or wood."""
    t = c["tiles"]
    top = floor - ht
    for x in range(x0 - 1, x0 + wd + 1):
        t.append([x, top - 1, roof, 0, 0, 0, False])          # ceiling
        t.append([x, floor, 30, 0, 0, 0, False])              # wooden floor
    for y in range(top, floor):
        for x in range(x0, x0 + wd):
            t.append([x, y, -1, 0, 0, wall, False])           # air with background wall
    for side, xw in (("left", x0 - 1), ("right", x0 + wd)):
        for y in range(top, floor):
            if door == side and y >= floor - 3:
                t.append([xw, y, 10, 0, (y - (floor - 3)) * 18, 0, False])
            else:
                t.append([xw, y, 30, 0, 0, 0, False])
    if gap:                                                     # a hole in the background wall
        t.append([gap[0], gap[1], -1, 0, 0, 0, False])
    if torch:
        t.append([x0 + wd - 2, top + 1, 4, 0, 0, wall, False])
    if chair:
        t.append([x0 + 1, floor - 2, 15, 0, 0, wall, False]); t.append([x0 + 1, floor - 1, 15, 0, 18, wall, False])
    if table:
        for k in range(3):
            t.append([x0 + 3 + k, floor - 2, 14, 18 * k, 0, wall, False]); t.append([x0 + 3 + k, floor - 1, 14, 18 * k, 18, wall, False])
    return (x0 + wd // 2, floor - 3)    # a tile inside the room


def player(c, slot=0, tx=40, ty=145, life=100, inv=(), misc=()):
    c["players"].append(dict(slot=slot, x=bits(tx * 16.0), y=bits(ty * 16.0 - 42 + 16), lifeMax=life, inv=[list(i) for i in inv], dyes=[], misc=[list(m) for m in misc]))


def npc(c, slot, type, homeless=False, home=(0, 0), timeout=0, at=(30, 149), active=True):
    c["npcs"].append([slot, type, active, homeless, home[0], home[1], timeout, at[0], at[1]])


def far(c, slot=0, **kw):        # a player far away from every house (never sees them)
    player(c, slot, tx=rng.choice([20, 300]) if not kw.get("tx") else kw.pop("tx"), **kw)


MONEY_SILVER_50 = [(0, 72, 50)]
cases = []

# --- handpicked: merchant arrival, nurse arrival, conditions not met, existing NPC, multiple rooms -------------------------
c = base("merchant-full"); h = house(c, 150, 150); npc(c, 0, 22, home=(140, 149)); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("merchant-49s99c"); h = house(c, 150, 150); npc(c, 0, 22, home=(140, 149)); player(c, tx=20, inv=[(0, 72, 49), (1, 71, 99)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("merchant-gold"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=[(5, 73, 1)])
c["ops"] = [["census"], ["try", *h], ["census"], ["try", *h]]; cases.append(c)
c = base("merchant-two-players-sum"); h = house(c, 150, 150); npc(c, 0, 22); player(c, 0, tx=20, inv=[(0, 72, 30)]); player(c, 3, tx=300, inv=[(9, 72, 20)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("nurse-full"); h = house(c, 150, 150); h2 = house(c, 180, 150); npc(c, 0, 22, home=(140, 149)); npc(c, 1, 17, home=(185, 149)); player(c, tx=20, life=120)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("nurse-life-119"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(100, 149)); player(c, tx=20, life=119)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("nurse-no-merchant"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, life=400)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("merchant-then-nurse"); h = house(c, 150, 150); h2 = house(c, 175, 150); npc(c, 0, 22, home=(120, 149)); player(c, tx=20, life=140, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h], ["census"], ["try", *h], ["try", *h2], ["setDelay", 19], ["try", *h2]]; cases.append(c)
c = base("merchant-exists"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(100, 149)); player(c, tx=20, inv=MONEY_SILVER_50)
c["statics"]["prioritized"] = 17; c["ops"] = [["try", *h], ["census"], ["try", *h]]; cases.append(c)
c = base("no-house-wall"); house(c, 150, 150, wall=0); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", 155, 147]]; cases.append(c)
c = base("room-missing-chair"); h = house(c, 150, 150, chair=False); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("room-occupied"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)   # the Guide's home is decided by the census QuickFindHome
c = base("guide-homed-here"); h = house(c, 150, 150); npc(c, 0, 22, home=(152, 149)); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("alternate-room"); h = house(c, 150, 150); h2 = house(c, 200, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["rooms"] = [[17, 205, 149]]; c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("alternate-room-bad"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["rooms"] = [[17, 60, 140]]; c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("homeless-merchant-moves-in"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, homeless=True, at=(100, 149)); player(c, tx=20)
c["ops"] = [["prio"], ["try", *h]]; cases.append(c)
c = base("homeless-via-houses"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 18, homeless=True, at=(100, 149)); npc(c, 2, 17, home=(60, 149)); player(c, tx=155, ty=148)
c["ops"] = [["prio"]] + [["houses", g, 1] for g in range(6)]; cases.append(c)
c = base("homeless-timeout"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, homeless=True, timeout=50, at=(100, 149)); player(c, tx=20)
c["statics"]["prioritized"] = 17; c["ops"] = [["prio"], ["try", *h]]; cases.append(c)
c = base("visible-search"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=152, ty=149, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("visible-everywhere"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=152, ty=149, inv=MONEY_SILVER_50)
for k, x in enumerate(range(30, 300, 100)): player(c, k + 1, tx=x, ty=149)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("underground-visible", ws=140.0); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=152, ty=149, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("cadence"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50); c["statics"]["npcSpawnDelay"] = 0
c["ops"] = [["census"]] + [["try", *h]] * 21; cases.append(c)
c = base("census-cadence"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50); c["statics"]["checkForSpawns"] = 7197
c["ops"] = [["census"], ["try", *h], ["census"], ["census"], ["setDelay", 19], ["try", *h]]; cases.append(c)
c = base("update-rate-3"); c["world"]["updateRate"] = 3; c["world"]["npcSpawnPeriod"] = 60; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["statics"]["checkForSpawns"] = 2398; c["statics"]["npcSpawnDelay"] = 58; c["ops"] = [["census"], ["census"], ["try", *h], ["try", *h]]; cases.append(c)
c = base("wall34"); h = house(c, 150, 150, wall=34); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"]] + sum([[["setDelay", 19], ["try", *h]] for _ in range(8)], []); cases.append(c)
c = base("invasion"); c["world"]["invasionType"] = 1; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("eclipse"); c["world"]["flags"]["eclipse"] = True; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("slots-full"); h = house(c, 150, 150); player(c, tx=20, inv=MONEY_SILVER_50)
for k in range(200): npc(c, k, 22 if k == 0 else 1, home=(30, 149), at=(30, 149))
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("slots-protected"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["protected"] = [[k, 1] for k in range(1, 7)]; c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("old-man"); c["world"]["dungeonX"] = 250; c["world"]["dungeonY"] = 140; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("old-man-good"); c["world"]["dungeonX"] = 250; c["world"]["dungeonY"] = 140; c["world"]["flags"]["getGoodWorld"] = True; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("guide-missing"); h = house(c, 150, 150); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h], ["census"], ["setDelay", 19], ["try", *h]]; cases.append(c)
c = base("arms-dealer"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); player(c, tx=20, inv=[(7, 97, 10)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("arms-dealer-gun"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=[(3, 96, 1)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("demolitionist"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); player(c, tx=20, inv=[(2, 166, 5)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("demolitionist-no-merchant"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, life=100, inv=[(2, 166, 5)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("dryad"); c["world"]["flags"]["downedBoss1"] = True; h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); npc(c, 3, 19, home=(80, 149)); player(c, tx=20)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("dye-trader"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); npc(c, 3, 19, home=(80, 149)); player(c, tx=20, inv=[(4, 1107, 1)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("dye-trader-dye"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); npc(c, 3, 20, home=(80, 149)); player(c, tx=20, inv=[(4, 1007, 1, 3)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("dye-trader-misc"); h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); npc(c, 3, 20, home=(80, 149)); player(c, tx=20, misc=[(2, 1007, 5)])
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("unlocked-merchant"); c["world"]["unlocked"]["unlockedMerchantSpawn"] = True; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("truffle-hardmode"); c["world"]["flags"]["hardMode"] = True; h = house(c, 150, 150); npc(c, 0, 22); npc(c, 1, 17, home=(60, 149)); npc(c, 2, 18, home=(70, 149)); npc(c, 3, 19, home=(80, 149)); npc(c, 4, 20, home=(90, 149)); player(c, tx=20)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("spawn-direct-false"); h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["spawn", *h, False], ["spawn", *h, True]]; cases.append(c)
for nm, life, inv, extra in (("merchant-arrives", 100, MONEY_SILVER_50, []), ("nurse-arrives", 120, [], [(1, 17, (30, 149))]), ("nurse-arrives-400", 400, MONEY_SILVER_50, [(5, 17, (40, 149))])):
    c = base(nm); h = house(c, 150, 150); npc(c, 0, 22, home=(25, 149))
    for sl, t, hm in extra: npc(c, sl, t, home=hm)
    player(c, tx=20, life=life, inv=inv); c["ops"] = [["census"], ["try", *h]]; cases.append(c)
c = base("good-world-merchant"); c["world"]["flags"]["getGoodWorld"] = True; h = house(c, 150, 150); npc(c, 0, 22); player(c, tx=20, inv=MONEY_SILVER_50)
c["ops"] = [["census"], ["try", *h]]; cases.append(c)

# --- random families ---------------------------------------------------------------------------------------------------
TYPES_HOME = [22, 17, 18, 19, 20, 38, 207, 37]


def random_case(i, family):
    ws = rng.choice([160.0, 160.0, 160.0, 145.0, 151.5])
    c = base(f"{family}-{i}", ws=ws)
    w = c["world"]
    w["updateRate"] = rng.choice([1, 1, 1, 2, 5, 24, 30]); w["npcSpawnPeriod"] = 20 * min(w["updateRate"], 24)
    fl = w["flags"]
    for f, p in (("downedBoss1", .2), ("downedBoss2", .1), ("getGoodWorld", .15), ("hardMode", .05), ("xMas", .1), ("tenthAnniversaryWorld", .05), ("genuineParty", .1)):
        if rng.random() < p: fl[f] = True
    for f in ("unlockedMerchantSpawn", "unlockedNurseSpawn", "unlockedArmsDealerSpawn"):
        if rng.random() < .1: w["unlocked"][f] = True
    if rng.random() < .1: w["dungeonX"], w["dungeonY"] = rng.randrange(20, 300), rng.randrange(100, 200)
    if rng.random() < .05: w["invasionType"] = 1
    if rng.random() < .03: fl["eclipse"] = True
    # houses
    spots = []
    xs = rng.sample(range(30, 280, 22), rng.randint(1, 4))
    for x in xs:
        floor = rng.choice([150, 150, 150, 148])
        wd, ht = rng.choice([(10, 6), (10, 6), (12, 7), (8, 6), (20, 5)])
        kind = rng.random()
        spots.append(house(c, x, floor, wd=wd, ht=ht, wall=rng.choice([4, 4, 4, 4, 34, 21]),
                           door=rng.choice(["left", "right"]), torch=kind > .05, chair=kind > .1 or kind < .05, table=kind > .15 or kind < .1,
                           gap=(x + 2, floor - 3) if rng.random() < .05 else None))
        if floor == 148:
            for xx in range(x - 1, x + wd + 1):
                c["tiles"].append([xx, 149, 30, 0, 0, 0, False])
    # NPCs
    slot = 0
    present = rng.sample(TYPES_HOME, rng.randint(0, 5))
    if rng.random() < .8 and 22 not in present: present.append(22)
    for t in present:
        if rng.random() < .6 and spots:
            sx, sy = rng.choice(spots); home = (sx + rng.choice([-2, 0, 2]), sy + 2)
        else:
            home = (rng.randrange(20, 300), 149)
        npc(c, slot, t, homeless=rng.random() < .15, home=home, timeout=rng.choice([0, 0, 0, 30]), at=(rng.randrange(20, 300), 149))
        slot += rng.choice([1, 1, 1, 3])
    if rng.random() < .2:
        c["rooms"] = [[rng.choice([17, 18, 19, 20, 22]), *rng.choice(spots)[:1], rng.choice(spots)[1] + 2] for _ in range(rng.randint(1, 2))]
        c["rooms"] = [[r[0], r[1], r[2]] for r in c["rooms"]]
        seen = set(); c["rooms"] = [r for r in c["rooms"] if not (r[0] in seen or seen.add(r[0]))]
    # players
    for k in range(rng.choice([1, 1, 1, 2, 3])):
        sx = rng.choice([20, 300, rng.randrange(20, 300)] + [s[0] for s in spots])
        inv = []
        r = rng.random()
        if r < .35: inv.append((rng.randrange(0, 58), 72, rng.choice([49, 50, 51, 100])))
        elif r < .45: inv.append((rng.randrange(0, 58), 71, rng.choice([4999, 5000, 9999])))
        elif r < .5: inv.append((rng.randrange(0, 58), 73, 1))
        if rng.random() < .15: inv.append((rng.randrange(0, 58), rng.choice([97, 96, 95, 164]), 1))
        if rng.random() < .1: inv.append((rng.randrange(0, 58), rng.choice([166, 167, 235]), 3))
        if rng.random() < .05: inv.append((rng.randrange(0, 58), rng.choice([1107, 1120, 3385, 3388]), 1))
        seen = set(); inv = [i for i in inv if not (i[0] in seen or seen.add(i[0]))]
        player(c, k * rng.choice([1, 2]), tx=sx, ty=rng.choice([149, 149, 140, 120]), life=rng.choice([100, 100, 119, 120, 140, 400]), inv=inv)
    st = c["statics"]
    st["checkForSpawns"] = rng.choice([7200 // min(w["updateRate"], 24) - 1] * 4 + [0])
    st["npcSpawnDelay"] = rng.choice([w["npcSpawnPeriod"] - 1] * 4 + [0])
    ops = [["census"]]
    for _ in range(rng.randint(1, 6)):
        r = rng.random()
        sx, sy = rng.choice(spots)
        if r < .55: ops.append(["try", sx + rng.choice([-2, 0, 1, 3]), sy + rng.choice([-1, 0, 1])])
        elif r < .65: ops.append(["setDelay", w["npcSpawnPeriod"] - 1])
        elif r < .75: ops.append(["prio"])
        elif r < .85: ops.append(["houses", rng.randrange(0, 10**6), rng.randint(0, 3)])
        elif r < .92: ops.append(["spawn", sx, sy, rng.random() < .5])
        else: ops.append(["census"])
    c["ops"] = ops
    return c


n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for i in range(n):
    cases.append(random_case(i, "random"))
Path(sys.argv[1]).write_text(json.dumps(dict(cases=cases), separators=(",", ":")))
print(len(cases), "cases")
