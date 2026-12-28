"""Declared inputs for the native captures (stock, add, price). usage: scenarios.py SURVEY_NATIVE_JSON"""
import json, random, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
survey = json.loads(Path(sys.argv[1]).read_text())
ids = [r[0] for r in survey["items"]]
rng = random.Random(20261119)
FLAGS = ["hardMode", "bloodMoon", "dayTime", "notTheBeesWorld", "remixWorld", "tenth", "windy", "party", "downedBoss2", "downedBoss3"]
ZONES = ["ZoneCorrupt", "ZoneCrimson", "ZoneSnow", "ZoneDesert", "ZoneBeach", "ZoneJungle", "ZoneHallow", "ZoneGlowshroom", "ZoneUnderworldHeight"]
def world(**kw):
    w = {k: False for k in FLAGS}; w["dayTime"] = True
    w.update(worldSurface=350.0, rockLayer=450.0, maxTilesX=4200, maxTilesY=1200); w.update(kw); return w
def case(w, zones=(), inv=(), x=2100 * 16.0, y=300 * 16.0, npcs=0, name=""):
    return dict(name=name, world=w, zones={z: (z in zones) for z in ZONES}, inventory=[list(i) for i in inv], x=bits(f32(x)), y=bits(f32(y)),
                npcs=npcs, homeX=int(x // 16), homeY=int(y // 16))
cases = [case(world(), name="ordinary-day-forest-classic"),
         case(world(dayTime=False), name="ordinary-night-forest-classic"),
         case(world(hardMode=True, downedBoss2=True, downedBoss3=True), name="hardmode-day"),
         case(world(), npcs=2, y=500 * 16.0, name="pylon-underground-classic")]
for k in range(4000):
    w = world(**{f: rng.random() < 0.4 for f in FLAGS})
    w["worldSurface"] = rng.choice([350.0, 300.5, 410.25]); w["rockLayer"] = rng.choice([450.0, 500.75, 380.0])
    zones = [z for z in ZONES if rng.random() < 0.25]
    inv = []
    if rng.random() < 0.3: inv.append((rng.randrange(0, 59), 930))
    if rng.random() < 0.3: inv.append((rng.randrange(0, 59), 3107))
    if rng.random() < 0.15: inv.append((rng.randrange(0, 59), rng.choice([71, 5, 88])))
    cases.append(case(w, zones, [(a, b) for a, b in inv], x=rng.uniform(0, 4200 * 16), y=rng.uniform(0, 1200 * 16), npcs=rng.choice([0, 1, 2, 2, 2]), name=f"random-{k}"))
(ROOT / "stock-scenarios.json").write_text(json.dumps(dict(cases=cases)))
# AddItemToShop sequences
adds = []
stock = [88, 87, 35, 8, 28, 110, 40, 42]
for k in range(400):
    initial = [[i, rng.choice(stock + [3509, 4]), rng.randint(1, 20), rng.random() < 0.7, False] for i in rng.sample(range(0, 39), rng.randint(0, 12))]
    ops = [[rng.choice(stock + [3509, 4, 71, 74, 1991]), rng.choice([1, 1, 3, 10, 50, 99, 100, 250, 9999]), rng.random() < 0.3] for _ in range(rng.randint(1, 8))]
    adds.append(dict(initial=initial, ops=ops))
# full chest and near-max stacks
adds.append(dict(initial=[[i, 8, 1, True, False] for i in range(39)], ops=[[28, 5, False], [8, 5, False]]))
adds.append(dict(initial=[[0, 71, 99, True, False]], ops=[[71, 1, False], [71, 99, False], [71, 1, True]]))
(ROOT / "add-scenarios.json").write_text(json.dumps(dict(cases=adds)))
# prices
prices = []
adjustments = [0.5, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.5, 2.0, 1 / 3, 2 / 3, 0.67, 1.33]
values = list(range(0, 60)) + [rng.randint(60, 50000) for _ in range(120)] + [5, 15, 25, 35, 45, 55, 75, 125, 175, 225, 275]
for v in values:
    for adj in adjustments:
        for flags in range(8):
            prices.append([rng.choice(ids), v, bool(flags & 1), bool(flags & 2), -1, bool(flags & 4), bits(f32(adj))])
for _ in range(3000):
    prices.append([rng.choice(ids), rng.randint(0, 100000), rng.random() < .5, rng.random() < .5, rng.randint(0, 500000) if rng.random() < .5 else -1, rng.random() < .5, bits(f32(rng.choice(adjustments)))])
(ROOT / "price-scenarios.json").write_text(json.dumps(dict(cases=prices), separators=(",", ":")))
# wallets for BuyItem: [bank, slot, type, stack, prefix, favorited]; bank 0 = inventory (59 slots), 1..4 banks (40 slots)
buys = []
def wallet(kind):
    slots = {}
    def put(b, j, t, st, fav=False):
        slots[(b, j)] = [b, j, t, st, 0, fav]
    n = rng.choice([1, 2, 3, 5, 8, 12, 20, 30, 50])
    for _ in range(n):
        b = rng.choice([0, 0, 0, 1, 2, 3, 4])
        j = rng.choice(range(50, 54)) if (b == 0 and rng.random() < .5) else rng.randrange(0, 59 if b == 0 else 40)
        t = rng.choice([71, 72, 73, 74])
        put(b, j, t, rng.randint(1, 100 if t != 74 else 30), rng.random() < .1)
    for _ in range(rng.choice([0, 0, 3, 10, 30])):   # clutter: non-coin items fill slots
        b = rng.choice([0, 0, 1, 2]); j = rng.randrange(0, 59 if b == 0 else 40)
        if (b, j) not in slots: put(b, j, rng.choice([1, 8, 28, 88]), rng.randint(1, 99))
    if kind == "full":
        for b, size in ((0, 59), (1, 40), (2, 40)):
            for j in range(size):
                if (b, j) not in slots: put(b, j, rng.choice([1, 8, 28]), 1)
    for _ in range(rng.choice([0, 0, 2])):   # coins in the ignored ammo/mouse slots
        put(0, rng.choice([54, 55, 56, 57, 58]), rng.choice([71, 72, 73, 74]), rng.randint(1, 50))
    return list(slots.values())
for k in range(6000):
    w = wallet("full" if k % 7 == 0 else "any")
    total = sum(s[3] * {71: 1, 72: 100, 73: 10000, 74: 1000000}.get(s[2], 0) for s in w if not (s[0] == 0 and s[1] >= 54))
    price = rng.choice([1, 5, 99, 100, 101, 5000, 10000, 12345, 1000000, 1000001, 3500000, 99999]) if rng.random() < .5 else rng.randint(1, max(1, total + total // 10))
    buys.append(dict(slots=w, price=price))
(ROOT / "buy-scenarios.json").write_text(json.dumps(dict(cases=buys), separators=(",", ":")))
sells = []
COIN = {71: 1, 72: 100, 73: 10000, 74: 1000000}
for k in range(6000):
    slots = {}
    n = rng.choice([0, 1, 3, 6, 10, 20, 40, 54])
    for _ in range(n):
        j = rng.randrange(0, 59)
        if rng.random() < .55:
            t = rng.choice([71, 72, 73, 74]); slots[j] = [j, t, rng.choice([99, 99, 100, 50, 1, rng.randint(1, 100)]) if t != 74 else rng.choice([1, 5, 9999, 100, 30]), 0, rng.random() < .1]
        else:
            slots[j] = [j, rng.choice([1, 8, 28, 88]), rng.randint(1, 99), rng.choice([0, 0, 5]), rng.random() < .1]
    if k % 6 == 0:
        for j in range(0, 54):
            if j not in slots: slots[j] = [j, rng.choice([1, 8, 28]), 1, 0, False]
    itype = rng.choice([1, 8, 28, 88, 3509, 4, 5, 71, 74, 2339])
    memos = [[itype, 0, rng.randint(1, 5)]] if rng.random() < .25 else []
    if rng.random() < .1: memos.append([rng.choice([1, 8]), 0, 3])
    sells.append(dict(slots=list(slots.values()), memos=memos, item=[itype, rng.choice([1, 1, 2, 5, 20, 99]), rng.choice([0, 0, 0, 5]), rng.choice([0, 1, 7, 100, 5000, 123456, 99999999, 2000, 50])],
                      stack=rng.choice([-1, -1, 1, 3]), discount=rng.random() < .3, adj=bits(f32(rng.choice(adjustments))), airMax=rng.choice([0, 9999])))
(ROOT / "sell-scenarios.json").write_text(json.dumps(dict(cases=sells), separators=(",", ":")))
# mood: the shopkeeper is Merchant (17) at index 0; neighbours from the town list
moods = []
TOWN = [18, 19, 20, 22, 38, 54, 107, 108, 124, 160, 178, 207, 208, 209, 227, 228, 229, 353, 369, 441, 550, 588, 633, 663, 17, 37, 368, 453, 142]
for k in range(5000):
    keeperHome = (rng.randrange(100, 4000), rng.randrange(100, 1000))
    homeless = rng.random() < .1
    cxk, cyk = keeperHome[0] * 16 + rng.choice([0, 0, 40, 400, 2000, 3000]) * rng.choice([-1, 1]), keeperHome[1] * 16 + rng.choice([0, 20, 300]) * rng.choice([-1, 1])
    npcs = [[17, True, homeless, keeperHome[0], keeperHome[1], bits(f32(cxk)), bits(f32(cyk)), rng.random() < .1]]
    for _ in range(rng.choice([0, 1, 2, 3, 4, 5, 7, 9, 12])):
        t = rng.choice(TOWN)
        hl = rng.random() < .15
        d = rng.choice([3, 10, 24, 25, 26, 60, 119, 120, 121, 200])
        hx, hy = keeperHome[0] + rng.randint(-d, d), keeperHome[1] + rng.randint(-d, d)
        ex, ey = hx * 16 + rng.randint(-100, 100), hy * 16 + rng.randint(-100, 100)
        npcs.append([t, rng.random() < .9, hl, hx, hy, bits(f32(ex)), bits(f32(ey)), False])
    zones = {z: rng.random() < .2 for z in ["ZoneDungeon", "ZoneCorrupt", "ZoneCrimson", "ZoneGlowshroom", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneBeach", "ZoneDesert"]}
    if rng.random() < .5: zones = {z: False for z in zones}
    ws = rng.choice([350.0, 410.25])
    moods.append(dict(world=dict(remix=rng.random() < .05, worldSurface=ws), zones=zones, px=bits(f32(rng.uniform(0, 60000))), py=bits(f32(rng.choice([ws * 16 - 400, ws * 16 + 400, rng.uniform(0, 19000)]))), npcs=npcs))
# appended without touching rng: distance edges around 120 tiles for the keeper, and town pets (housing category differs)
rng2 = random.Random(99)
PETS = [637, 638, 656]
for k in range(600):
    keeperHome = (rng2.randrange(300, 3000), rng2.randrange(300, 900))
    d = rng2.choice([99.0, 100.0, 110.0, 119.0, 119.99, 120.0, 120.01, 121.0, 125.0])
    cxk, cyk = keeperHome[0] * 16 + d * 16, keeperHome[1] * 16
    npcs = [[17, True, False, keeperHome[0], keeperHome[1], bits(f32(cxk)), bits(f32(cyk)), False]]
    for _ in range(rng2.choice([0, 1, 2, 4])):
        t = rng2.choice(PETS + [18, 19, 20])
        hx, hy = keeperHome[0] + rng2.randint(-20, 20), keeperHome[1] + rng2.randint(-20, 20)
        npcs.append([t, True, rng2.random() < .1, hx, hy, bits(f32(hx * 16)), bits(f32(hy * 16)), False])
    moods.append(dict(world=dict(remix=False, worldSurface=350.0), zones={z: False for z in ["ZoneDungeon", "ZoneCorrupt", "ZoneCrimson", "ZoneGlowshroom", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneBeach", "ZoneDesert"]},
                      px=bits(f32(rng2.uniform(0, 60000))), py=bits(f32(350 * 16 - 400)), npcs=npcs))
(ROOT / "mood-scenarios.json").write_text(json.dumps(dict(types=sorted(set(TOWN) | set(PETS)), cases=moods), separators=(",", ":")))
coinsC = []
for k in range(3000):
    slots = [[rng.choice([71, 72, 73, 74, 1, 8]), rng.choice([1, 50, 99, 100, 9999, 3000000])] for _ in range(rng.randint(0, 12))]
    skip = [rng.randrange(0, 12) for _ in range(rng.choice([0, 0, 2, 5]))]
    counts = [rng.choice([0, 5, 9999999990, 4000000000, 5000000000, 10**10, 123456, 9999999999, 9999999998]) for _ in range(rng.randint(1, 5))]
    coinsC.append(dict(slots=slots, skip=skip, counts=counts))
(ROOT / "coins-scenarios.json").write_text(json.dumps(dict(cases=coinsC)))
print(len(cases), "stock cases,", len(adds), "add cases,", len(prices), "price cases")
