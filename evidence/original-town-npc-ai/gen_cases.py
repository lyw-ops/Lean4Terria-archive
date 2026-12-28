"""Declared cases for OriginalTownNpcAI (fixed seed). usage: gen_cases.py OUT.ndjson [random-count]"""
import json, random, struct, sys

R = random.Random(20261120)
W, H, GROUND = 200, 160, 100


def f32(v): return struct.unpack("<I", struct.pack("<f", v))[0]
def f64(v): return struct.unpack("<Q", struct.pack("<d", v))[0]


def house(tiles, x0, floor, wd=10, ht=6, door="left", chair=True, table=True, torch=True, wall=4, door2=False):
    """Interior x0..x0+wd-1, rows floor-ht..floor-1; returns (inside tile, door tiles to watch)."""
    top = floor - ht
    for x in range(x0 - 1, x0 + wd + 1):
        tiles.append([x, top - 1, 30, 0, 0, 0]); tiles.append([x, floor, 30, 0, 0, 0])
    for y in range(top, floor):
        for x in range(x0, x0 + wd):
            tiles.append([x, y, -1, 0, 0, wall])
    watch = []
    for side, xw in (("left", x0 - 1), ("right", x0 + wd)):
        for y in range(top, floor):
            if (door == side or door2) and y >= floor - 3:
                tiles.append([xw, y, 10, 0, (y - (floor - 3)) * 18, 0])
                for dx in (-1, 0, 1): watch.append([xw + dx, y])
            else:
                tiles.append([xw, y, 30, 0, 0, 0])
    if torch: tiles.append([x0 + wd - 2, top + 1, 4, 0, 0, wall])
    if chair:
        tiles.append([x0 + 1, floor - 2, 15, 0, 0, wall]); tiles.append([x0 + 1, floor - 1, 15, 0, 18, wall])
    if table:
        for k in range(3):
            tiles.append([x0 + 3 + k, floor - 2, 14, 18 * k, 0, wall]); tiles.append([x0 + 3 + k, floor - 1, 14, 18 * k, 18, wall])
    return watch


def world(**kw):
    w = dict(W=W, H=H, worldSurface=f64(130.0), dayTime=True, time=27000)
    w.update(kw); return w


def npc(slot, type, tx, home=None, homeless=False, direction=1, ty=GROUND, ai=None, life=None):
    e = dict(slot=slot, type=type, x=f32(tx * 16.0 + 1), y=f32(ty * 16.0 - 40), direction=direction, homeless=homeless)
    if home: e["homeX"], e["homeY"] = home
    if ai: e["ai"] = [f32(a) for a in ai]
    if life is not None: e["life"] = life
    return e


def frames(name, w, ground, tiles, watch, npcs, players, n, seed=None):
    return dict(kind="frames", name=name, world=w, ground=ground, tiles=tiles, watch=watch, npcs=npcs, players=players,
                update=sorted(e["slot"] for e in npcs if e["type"] in (17, 18, 19, 20, 22, 38, 207)), frames=n,
                seed=seed if seed is not None else R.randrange(1, 2**31 - 1), genSeed=R.randrange(1, 2**31 - 1))


cases = [dict(kind="survey", name="survey")]
flat = [GROUND] * W

# day wandering inside / around a house, player far away
for t in (17, 18, 19, 20, 38, 207, 22):
    tiles = []; watch = house(tiles, 90, GROUND)
    cases.append(frames(f"day-wander-{t}", world(), flat, tiles, watch, [npc(0, t, 94, home=(92, GROUND))],
                        [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 1800))
# night: walk home from outside, through the door, sit down
for t, start, door in ((17, 60, "left"), (18, 130, "right"), (19, 40, "left"), (20, 140, "right"), (38, 75, "left"), (207, 120, "right")):
    tiles = []; watch = house(tiles, 90, GROUND, door=door)
    cases.append(frames(f"night-home-{t}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, start, home=(92, GROUND), direction=1 if start < 90 else -1)],
                        [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 2400))
# night with the player watching the house: no teleport, the resident walks in through the door and closes it
for t, start, door, px in ((17, 60, "left", 92), (18, 130, "right", 95), (19, 45, "left", 100), (20, 145, "right", 96), (38, 70, "left", 80),
                           (207, 115, "right", 120), (22, 66, "left", 70), (17, 125, "both", 110)):
    tiles = []; watch = house(tiles, 90, GROUND, door="left" if door == "both" else door, door2=door == "both")
    cases.append(frames(f"night-walk-{t}-{start}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, start, home=(92, GROUND), direction=1 if start < 90 else -1)],
                        [dict(slot=0, x=f32(px * 16.0), y=f32(GROUND * 16.0 - 42))], 2400))
# day: a resident inside a house with doors on both sides, the player near (door rolls Next(10))
for t in (17, 18, 19, 20):
    tiles = []; watch = house(tiles, 90, GROUND, wd=8, door2=True)
    cases.append(frames(f"day-doors-{t}", world(), flat, tiles, watch, [npc(0, t, 93, home=(92, GROUND))],
                        [dict(slot=0, x=f32(70 * 16.0), y=f32(GROUND * 16.0 - 42))], 3600))
# rain sends them home too; a player near the house keeps the teleport off
for t in (17, 18):
    tiles = []; watch = house(tiles, 90, GROUND, door2=True)
    cases.append(frames(f"rain-home-{t}", world(raining=True), flat, tiles, watch, [npc(0, t, 70, home=(92, GROUND))],
                        [dict(slot=0, x=f32(95 * 16.0), y=f32(GROUND * 16.0 - 42))], 1500))
# talked to by the player
for t in (17, 18):
    tiles = []; watch = house(tiles, 90, GROUND)
    cases.append(frames(f"talked-{t}", world(), flat, tiles, watch, [npc(0, t, 94, home=(92, GROUND))],
                        [dict(slot=0, x=f32(97 * 16.0), y=f32(GROUND * 16.0 - 42), talkNPC=0)], 600))
# a hostile NPC nearby (danger, flight)
for t, hx in ((17, 70), (18, 120), (38, 60)):
    tiles = []; watch = house(tiles, 90, GROUND)
    cases.append(frames(f"danger-{t}", world(), flat, tiles, watch,
                        [npc(0, t, 80, home=(92, GROUND)), dict(slot=5, type=3, x=f32(hx * 16.0), y=f32(GROUND * 16.0 - 46), direction=1)],
                        [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 1200))
# several residents in one town (chats start; emote frames are boundaries)
tiles = []; watch = house(tiles, 60, GROUND, door="right") + house(tiles, 90, GROUND) + house(tiles, 120, GROUND, door="left")
cases.append(frames("town-three", world(), flat, tiles, watch,
                    [npc(0, 22, 63, home=(62, GROUND)), npc(1, 17, 93, home=(92, GROUND)), npc(2, 18, 123, home=(122, GROUND))],
                    [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 3000))
# steps and walls to jump
steps = list(flat)
for x in range(40, 200): steps[x] = GROUND - (1 if x >= 110 else 0) - (2 if x >= 115 else 0) - (3 if x >= 140 else 0)
tiles = []; watch = house(tiles, 60, GROUND)
cases.append(frames("steps-17", world(), steps, tiles, watch, [npc(0, 17, 100, home=(62, GROUND), ty=GROUND)],
                    [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 2400))
# homeless resident (no home tile yet)
tiles = []; watch = house(tiles, 90, GROUND)
cases.append(frames("homeless-17", world(), flat, tiles, watch, [npc(0, 17, 50, homeless=True)],
                    [dict(slot=0, x=f32(20 * 16.0), y=f32(GROUND * 16.0 - 42))], 900))

# random worlds
n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for k in range(n):
    tiles = []; watch = []
    houses = R.sample(range(25, 170, 18), R.randint(1, 3))
    for x0 in houses: watch += house(tiles, x0, GROUND, door=R.choice(["left", "right"]), door2=R.random() < .3, chair=R.random() < .8)
    g = list(flat)
    if R.random() < .4:
        for x in range(R.randrange(10, 190), W): g[x] = GROUND - R.choice([1, 2, 3])
        if any(g[x] != GROUND for x0 in houses for x in range(x0 - 2, x0 + 12)): g = list(flat)
    ns, slot = [], 0
    for t in R.sample([17, 18, 19, 20, 22, 38, 207], R.randint(1, 3)):
        hx = R.choice(houses)
        ns.append(npc(slot, t, R.randrange(15, 185), home=(hx + 2, GROUND), direction=R.choice([-1, 1])))
        slot += R.choice([1, 2])
    if R.random() < .3: ns.append(dict(slot=50, type=R.choice([3, 1]), x=f32(R.randrange(20, 180) * 16.0), y=f32(GROUND * 16.0 - 46), direction=1))
    pl = [dict(slot=0, x=f32(R.choice([10, 190, R.randrange(20, 180)]) * 16.0), y=f32(GROUND * 16.0 - 42))]
    if R.random() < .15: pl[0]["talkNPC"] = ns[0]["slot"]
    w = world(dayTime=R.random() < .6, time=R.choice([3000, 27000, 40000]), raining=R.random() < .15)
    cases.append(frames(f"random-{k}", w, g, tiles, watch, ns, pl, R.choice([600, 1200, 2000])))

# nurse heal
for k, (life, mx, buffs, inv, bank, flags) in enumerate([
        (100, 100, [], [[0, 73, 1]], [], {}), (50, 100, [], [[0, 73, 1]], [], {}), (50, 100, [], [[0, 71, 10]], [], {}),
        (10, 400, [], [[5, 72, 50]], [], {"downedBoss1": True}), (10, 400, [[20, 600], [21, 3600]], [[5, 73, 3]], [], {}),
        (120, 140, [[24, 40], [30, 900]], [[0, 71, 99], [1, 72, 2]], [[3, 73, 1]], {"downedBoss3": True}),
        (1, 500, [], [], [[0, 74, 1]], {"hardMode": True}), (60, 100, [[20, 61]], [[50, 73, 1]], [], {"downedBoss2": True}),
        (99, 100, [], [], [], {}), (24, 100, [[20, 100], [44, 100], [21, 100]], [[0, 72, 99]], [], {}),
        (74, 100, [], [[0, 72, 1]], [], {}), (75, 100, [], [[0, 72, 1]], [], {})]):
    cases.append(dict(kind="heal", name=f"heal-{k}", life=life, lifeMax=mx, buffs=buffs, inv=inv, bank=bank, world=flags,
                      seed=R.randrange(1, 2**31 - 1)))

with open(sys.argv[1], "w") as out:
    for c in cases: out.write(json.dumps(c, separators=(",", ":")) + "\n")
print(len(cases), "cases")
