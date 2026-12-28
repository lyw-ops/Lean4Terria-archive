"""Targeted cases for OriginalTownNpcAI (fixed seed), written for the n2/n3 survivors. usage: gen_extra.py OUT.ndjson

Each block names the mutant(s) it is meant to reach. Tile entries are [x, y, type (-1 none), frameX, frameY, wall(, shape)]
where the optional shape is 1..4 (slope id) or 5 (half brick); NPC entries may set `breath`."""
import json, random, struct, sys

R = random.Random(20261121)
W, H, GROUND = 200, 160, 100


def f32(v): return struct.unpack("<I", struct.pack("<f", v))[0]
def f64(v): return struct.unpack("<Q", struct.pack("<d", v))[0]


def house(tiles, x0, floor, wd=10, ht=6, door="left", chair=True, table=True, torch=True, wall=4, door2=False, chair_x=None):
    """Interior x0..x0+wd-1, rows floor-ht..floor-1; returns the door tiles to watch (same layout as gen_cases.py)."""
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
        cx = x0 + 1 if chair_x is None else chair_x
        tiles.append([cx, floor - 2, 15, 0, 0, wall]); tiles.append([cx, floor - 1, 15, 0, 18, wall])
    if table:
        for k in range(3):
            tiles.append([x0 + 3 + k, floor - 2, 14, 18 * k, 0, wall]); tiles.append([x0 + 3 + k, floor - 1, 14, 18 * k, 18, wall])
    return watch


def world(**kw):
    w = dict(W=W, H=H, worldSurface=f64(130.0), dayTime=True, time=27000)
    w.update(kw); return w


def npc(slot, type, tx, home=None, homeless=False, direction=1, ty=GROUND, ai=None, life=None, breath=None):
    e = dict(slot=slot, type=type, x=f32(tx * 16.0 + 1), y=f32(ty * 16.0 - 40), direction=direction, homeless=homeless)
    if home: e["homeX"], e["homeY"] = home
    if ai: e["ai"] = [f32(a) for a in ai]
    if life is not None: e["life"] = life
    if breath is not None: e["breath"] = breath
    return e


def player(px, py=GROUND, **kw):
    p = dict(slot=0, x=f32(px), y=f32(py * 16.0 - 42)); p.update(kw); return p


def frames(name, w, ground, tiles, watch, npcs, players, n, seed=None):
    return dict(kind="frames", name=name, world=w, ground=ground, tiles=tiles, watch=watch, npcs=npcs, players=players,
                update=sorted(e["slot"] for e in npcs if e["type"] in (17, 18, 19, 20, 22, 38, 207)), frames=n,
                seed=seed if seed is not None else R.randrange(1, 2**31 - 1), genSeed=R.randrange(1, 2**31 - 1))


cases = [dict(kind="survey", name="survey")]
flat = [GROUND] * W
far = player(20 * 16.0)

# gohome-direction: night, the resident stands on its own roof exactly above the home column (tx == rx, ty != ry)
for t, d in ((17, 1), (18, -1), (19, -1)):
    tiles = []; watch = house(tiles, 90, GROUND, chair=False)
    cases.append(frames(f"x-roof-home-{t}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, 92, home=(92, GROUND), direction=d, ty=GROUND - 7)], [player(80 * 16.0)], 600))

# rest-spot-range: night, the only chair is exactly 7 tiles west (east) of the home tile
for t, chair_x, home_x, start in ((17, 81, 88, 86), (18, 81, 88, 90), (20, 95, 88, 85)):
    tiles = []; watch = house(tiles, 80, GROUND, wd=16, chair_x=chair_x, table=False)
    cases.append(frames(f"x-seat7-{t}-{chair_x}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, start, home=(home_x, GROUND))], [player(70 * 16.0)], 1500))

# door-close-ignores-occupant: night, the player stands in the doorway the resident walks through
for t, start, door, px in ((17, 60, "left", 88 * 16.0 + 8), (18, 130, "right", 100 * 16.0 - 4), (22, 66, "left", 89 * 16.0)):
    tiles = []; watch = house(tiles, 90, GROUND, door=door)
    cases.append(frames(f"x-door-occupied-{t}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, start, home=(92, GROUND), direction=1 if start < 90 else -1)], [player(px)], 1500))

# walk-stuck-30: a one-tile step with a ceiling over it (StepUp refused, no jump, no turn) on both sides of a corridor
for t, start, d in ((17, 84, 1), (22, 85, -1), (38, 83, 1)):
    tiles = [[80, 99, 30, 0, 0, 0], [80, 96, 30, 0, 0, 0], [88, 99, 30, 0, 0, 0], [88, 96, 30, 0, 0, 0]]
    cases.append(frames(f"x-stuck-{t}", world(), flat, tiles, [], [npc(0, t, start, home=(84, GROUND), direction=d, ai=[1, 400, 0, 0])],
                        [far], 1500))

# jump-6 / hit-above-001: a three-tile wall (vy = -6); a ceiling in row ay-6 is outside the jump test and is hit
for t, ceiling in ((17, True), (18, True), (22, True), (17, False), (20, True)):
    tiles = []
    for x in range(66, 77):
        for y in (97, 98, 99): tiles.append([x, y, 30, 0, 0, 0])
    if ceiling:
        for x in range(60, 72): tiles.append([x, 93, 30, 0, 0, 0])
    cases.append(frames(f"x-wall3-{t}-{'ceil' if ceiling else 'open'}", world(), flat, tiles, [],
                        [npc(0, t, 61, home=(60, GROUND), direction=1, ai=[1, 500, 0, 0])], [far], 900))

# gravity-floor-quarter: a town high above the surface (gravity factor below 0.25)
g62 = [62] * W
for t in (17, 19):
    tiles = []; watch = house(tiles, 90, 62)
    cases.append(frames(f"x-sky-{t}", world(), g62, tiles, watch, [npc(0, t, 94, home=(92, 62), ty=62)], [player(20 * 16.0, 62)], 900))

# breath-regain: a resident that has just come out of the water
for t, b in ((17, 50), (18, 199), (22, 120)):
    tiles = []; watch = house(tiles, 90, GROUND)
    cases.append(frames(f"x-breath-{t}-{b}", world(), flat, tiles, watch, [npc(0, t, 94, home=(92, GROUND), breath=b)], [far], 300))

# platform-fall-16: day, a resident standing 15 / 16 / 17 tiles above its home floor
for t, top in ((17, 84), (18, 85), (19, 83), (20, 84)):
    g = list(flat)
    for x in range(40, 71): g[x] = top
    tiles = []; watch = house(tiles, 90, GROUND)
    cases.append(frames(f"x-mesa-{t}-{GROUND - top}", world(), g, tiles, watch, [npc(0, t, 55, home=(92, GROUND), ty=top)], [far], 600))

# stairfall-night: night, a resident at home-floor level walks into sloped platform stairs on its way home
for t, sid, start in ((17, 2, 60), (18, 1, 125), (19, 2, 62), (17, 1, 124)):
    tiles = []; watch = house(tiles, 90, GROUND, door="both" if False else ("left" if start < 90 else "right"))
    if start < 90:   # stairs rising eastwards at x 70..72, landing 73..75, falling 76..78
        for k in range(3): tiles.append([70 + k, 99 - k, 19, 0, 0, 0, sid])
        for x in range(73, 76): tiles.append([x, 97, 19, 0, 0, 0])
        for k in range(3): tiles.append([76 + k, 97 + k, 19, 0, 0, 0, 3 - sid])
    else:
        for k in range(3): tiles.append([116 - k, 99 - k, 19, 0, 0, 0, sid])
        for x in range(111, 114): tiles.append([x, 97, 19, 0, 0, 0])
        for k in range(3): tiles.append([110 - k, 97 + k, 19, 0, 0, 0, 3 - sid])
    cases.append(frames(f"x-stairs-night-{t}-{sid}-{start}", world(dayTime=False, time=3000), flat, tiles, watch,
                        [npc(0, t, start, home=(92, GROUND), direction=1 if start < 90 else -1)], [player(92 * 16.0)], 1500))

# jump-step-20: walking up a one-tile slope into a two-tile wall (the step-jump test sees fractional feet)
for t, sid, east in ((17, 2, True), (17, 1, True), (18, 1, False), (18, 2, False), (22, 2, True), (19, 1, False)):
    tiles = []
    if east:
        tiles += [[70, 99, 0, 0, 0, 0, sid], [71, 99, 0, 0, 0, 0], [71, 98, 0, 0, 0, 0]]
        start, d, home = 64, 1, (64, GROUND)
    else:
        tiles += [[70, 99, 0, 0, 0, 0, sid], [69, 99, 0, 0, 0, 0], [69, 98, 0, 0, 0, 0]]
        start, d, home = 76, -1, (76, GROUND)
    cases.append(frames(f"x-slope-step-{t}-{sid}-{'e' if east else 'w'}", world(), flat, tiles, [],
                        [npc(0, t, start, home=home, direction=d, ai=[1, 600, 0, 0])], [far], 1200))

# stepup-ignored-table-unused: work benches (IgnoredByNpcStepUp) on the path of a resident below its home (StepUp may climb)
for t in (17, 18, 22):
    tiles = [[84, 99, 18, 0, 0, 0], [85, 99, 18, 18, 0, 0], [99, 99, 18, 0, 0, 0], [100, 99, 18, 18, 0, 0]]
    cases.append(frames(f"x-workbench-{t}", world(), flat, tiles, [], [npc(0, t, 92, home=(92, GROUND - 6), ai=[1, 300, 0, 0])], [far], 2400))

# tail-talk-1200: a closed room with four residents and the player inside (talk-to-player draws every idle frame)
for k in range(3):
    tiles = []
    for x in range(85, 96): tiles.append([x, 93, 30, 0, 0, 0])
    for y in range(94, 100): tiles.append([85, y, 30, 0, 0, 0]); tiles.append([95, y, 30, 0, 0, 0])
    for x in range(86, 95):
        for y in range(94, 100): tiles.append([x, y, -1, 0, 0, 4])
    ns = [npc(s, t, x, home=(90, GROUND), direction=R.choice([-1, 1])) for s, (t, x) in enumerate(((17, 87), (18, 89), (19, 91), (20, 93)))]
    cases.append(frames(f"x-talk-room-{k}", world(), flat, tiles, [], ns, [player(90 * 16.0)], 6000))

# tail-talk-1200 (more draws): eight closed rooms, one resident and one player in each (no NPC chats through the walls)
# Each case is one race: the first talk-to-player start ends the replay at its emote boundary, so the mutant is seen only
# when its draw lands in [1/1200, 1/1100) before any draw lands below 1/1200 (about 1 in 12 per case).
for k in range(48):
    tiles = []; ns = []; ps = []
    for r, t in enumerate((17, 18, 19, 20, 22, 38, 207, 17)):
        x0 = 8 + 23 * r
        for x in range(x0, x0 + 11): tiles.append([x, 93, 30, 0, 0, 0])
        for y in range(94, 100): tiles.append([x0, y, 30, 0, 0, 0]); tiles.append([x0 + 10, y, 30, 0, 0, 0])
        ns.append(npc(r * 2, t, x0 + 3, home=(x0 + 5, GROUND), direction=R.choice([-1, 1])))
        ps.append(player((x0 + 5) * 16.0, slot=r))
    cases.append(frames(f"x-talk-rooms-{k}", world(), flat, tiles, [], ns, ps, 600))

# jump-step-20 (fractional feet): a hurt Demolitionist / Merchant (the Nurse would heal herself) flees a zombie up a one-tile slope into a two-tile wall; the flight speed
# (1.5 + 0.9 x hurt) overshoots the first step-jump frame by more than a pixel, so the feet land in (20, 21] below row ay
for k, (life, back) in enumerate(((250, 4), (150, 4), (60, 3), (30, 5), (100, 4), (200, 3), (80, 5), (40, 4), (120, 3), (20, 4))):
    east = k % 2 == 0
    if east:
        tiles = [[70, 99, 0, 0, 0, 0, 2], [71, 99, 0, 0, 0, 0], [71, 98, 0, 0, 0, 0]]
        start, zx = 70 - back, 70 - back - 6
    else:
        tiles = [[70, 99, 0, 0, 0, 0, 1], [69, 99, 0, 0, 0, 0], [69, 98, 0, 0, 0, 0]]
        start, zx = 70 + back, 70 + back + 6
    cases.append(frames(f"x-flee-slope-{k}", world(), flat, tiles, [],
                        [npc(0, (38, 38, 17, 17)[k % 4], start, home=(start, GROUND), direction=1 if east else -1, life=life),
                         dict(slot=5, type=3, x=f32(zx * 16.0), y=f32(GROUND * 16.0 - 46), direction=1)],
                        [far], 240))

# tail-attack-chance: the Dye Trader (AttackAverageChance 1, k = 2) next to a zombie; every case ends at the first attack
for k in range(14):
    side = R.choice([-1, 1])
    cases.append(frames(f"x-dye-danger-{k}", world(), flat, [], [],
                        [npc(0, 207, 90, home=(90, GROUND), direction=R.choice([-1, 1])),
                         dict(slot=5, type=3, x=f32((90 + 3 * side) * 16.0), y=f32(GROUND * 16.0 - 46), direction=1)],
                        [far], 300))

# nurse heal boundaries
for k, (life, mx, buffs, inv, bank, flags) in enumerate([
        (50, 100, [[20, 60]], [[0, 73, 1]], [], {}), (50, 100, [[20, 60], [24, 59]], [[0, 73, 1]], [], {"downedBoss1": True}),
        (50, 100, [], [[0, 73, 1]], [], {"downedBoss2": True, "downedBoss3": True}),
        (50, 100, [], [[0, 73, 1]], [], {"downedBoss2": True, "downedQueenBee": True}),
        (25, 100, [], [[0, 73, 1]], [], {}), (100, 400, [], [[0, 73, 1]], [], {}), (50, 200, [], [[0, 73, 1]], [], {})]):
    cases.append(dict(kind="heal", name=f"x-heal-{k}", life=life, lifeMax=mx, buffs=buffs, inv=inv, bank=bank, world=flags,
                      seed=R.randrange(1, 2**31 - 1)))

with open(sys.argv[1], "w") as out:
    for c in cases: out.write(json.dumps(c, separators=(",", ":")) + "\n")
print(len(cases), "cases")
