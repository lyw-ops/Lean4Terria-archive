"""Seeded cases -> cases*.ndjson (python3 gen_cases.py). Floats go out as IEEE bits.
Two kinds (see Probe.cs): "traj" = NewNPC + real UpdateNPC loop with a script; "single" = one direct NPC.AI() call.
Members: Firefly 355, Lightning Bug 358, Lavafly 654, Faeling 677 (all aiStyle 64; 677 additionally runs the map-edge and avoidance code)."""
import json, random, struct, sys

MEMBERS = [355, 358, 654, 677]
W, H, SURFACE, ROCK = 200, 150, 60, 90
rnd = random.Random(20261121)


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def fx(scene):
    return {"scene": scene, "w": W, "h": H, "surface": SURFACE, "rock": ROCK, "seed": 42}


def seed():
    return rnd.randrange(1, 2**31 - 1)


FRAMES = 660
trajs = []


def traj(t, scene, frames, spawn, script, day=False):
    c = {"kind": "traj", "type": t, "seed": seed(), "fixture": fx(scene), "frames": frames, "spawn": spawn, "script": script}
    if day: c["day"] = True
    trajs.append(c)


def hits(frames, k=2):
    return [{"f": f, "op": "hit", "dmg": 1, "kb": bits(rnd.choice([0.0, 2.0, 4.5])), "dir": rnd.choice([-1, 1])}
            for f in sorted(rnd.sample(range(60, frames - 60), k))]


def script_for(scene, frames, extras=True):
    """player teleports every 70-120 frames (near and far, above and below), a few real hits, day flips."""
    ev, f = [], 40
    while f < frames - 20:
        if scene == "cave":
            pos = rnd.choice([(0, 16 * 38), (16 * rnd.randrange(-6, 6), 16 * 36), (16 * rnd.randrange(-60, 60), -16 * rnd.randrange(0, 5)), (0, 16 * 20)])
        elif scene == "house":
            pos = rnd.choice([(16 * 15, -16 * 2), (16 * 14, 16 * 2), (-16 * rnd.randrange(8, 40), -16 * rnd.randrange(0, 8)), (16 * rnd.randrange(20, 40), -16 * rnd.randrange(0, 6))])
        else:
            pos = (16 * rnd.randrange(-60, 60), -16 * rnd.randrange(-6, 14))
        ev.append({"f": f, "op": "player", "dx": pos[0], "dy": pos[1]})
        f += rnd.randrange(70, 120)
    if extras:
        ev += hits(frames, 2)
        ev.append({"f": rnd.randrange(100, 250), "op": "day", "v": rnd.choice([True, False])})
        ev.append({"f": rnd.randrange(300, 500), "op": "day", "v": rnd.choice([True, False])})
    return ev


for t in MEMBERS:
    sp = lambda lo, hi: [16 * rnd.randrange(lo, hi), -16 * rnd.randrange(3, 10)]
    traj(t, "flat", FRAMES, sp(-20, 20), script_for("flat", FRAMES))
    traj(t, "flat", FRAMES, sp(-20, 20), script_for("flat", FRAMES), day=True)
    traj(t, "house", FRAMES, sp(-20, 20), script_for("house", FRAMES))
    traj(t, "cave", FRAMES, [16 * rnd.randrange(-6, 6), 16 * rnd.randrange(34, 38)], script_for("cave", FRAMES), day=True)   # inside the cave pocket, deep underground by day
    traj(t, "cave", FRAMES, sp(-20, 20), script_for("cave", FRAMES))
    traj(t, "pool", FRAMES, [-16 * rnd.randrange(22, 30), -16 * 2], [{"f": 0, "op": "player", "dx": -16 * 26, "dy": 0}, {"f": 330, "op": "player", "dx": -16 * 24, "dy": -16 * 3}] + hits(FRAMES, 1) + [{"f": 200, "op": "day", "v": True}])
    # wall pressing: critter outside the house wall, player inside the room (repeated collideX bounces)
    traj(t, "house", FRAMES, [16 * rnd.randrange(3, 7), -16 * 2], [{"f": 0, "op": "player", "dx": 16 * 14, "dy": -16 * 2}, {"f": 330, "op": "player", "dx": 16 * 14, "dy": -16 * 3}] + hits(FRAMES, 1))
    # far start: the first TargetClosest sees the player more than 700 / 850 / 1000 px away (the long-range first move)
    for dx in (-16 * 46, 16 * 55, -16 * 66):
        traj(t, "flat", FRAMES, [dx, -16 * rnd.randrange(3, 12)], script_for("flat", FRAMES, extras=False) + hits(FRAMES, 1))
    # a second player and a hostile NPC close to the critter, then gone (the avoidance code of the Faeling)
    ox = 16 * rnd.randrange(-12, 12)
    traj(t, "flat", FRAMES, [ox, -16 * 6],
         [{"f": 0, "op": "hostile", "dx": ox + 16 * 2, "dy": -16 * 6, "type": 1}, {"f": 1, "op": "player2", "dx": ox - 16 * 4, "dy": -16 * 5},
          {"f": 120, "op": "hostile", "dx": ox, "dy": -16 * 4, "type": 1}, {"f": 300, "op": "player2", "dx": 16 * 40, "dy": 0},
          {"f": 420, "op": "player2off"}, {"f": 450, "op": "player", "dx": ox, "dy": -16 * 5}] + hits(FRAMES, 1))
    traj(t, "flat", 300, [0, -16 * 3], [{"f": 0, "op": "player", "dx": 0, "dy": -16 * 2}, {"f": 80, "op": "hostile", "dx": 16, "dy": -16 * 3, "type": 1}])
    # world edges (map-edge push of the Faeling): X < 40, X > maxTilesX-40, Y < 40 (tile rows), Y > maxTilesY-40
    for sx in (-16 * 65, 16 * 62):
        traj(t, "flat", FRAMES, [sx, -16 * 8], [{"f": 0, "op": "player", "dx": sx, "dy": -16 * 3}, {"f": 330, "op": "player", "dx": sx + 16 * rnd.randrange(-20, 20), "dy": 0}])
    traj(t, "flat", FRAMES, [16 * rnd.randrange(-20, 20), -16 * 30], [{"f": 0, "op": "player", "dx": 0, "dy": -16 * 28}])
    traj(t, "cave", FRAMES, [16 * rnd.randrange(-6, 6), 16 * 52], [{"f": 0, "op": "player", "dx": 0, "dy": 16 * 50}], day=True)

for t in MEMBERS:
    c = {"kind": "traj", "type": t, "seed": seed(), "fixture": fx("house"), "frames": FRAMES, "spawn": [16 * rnd.randrange(3, 7), -16 * 2],
         "script": [{"f": 0, "op": "player", "dx": 16 * 14, "dy": -16 * 2}, {"f": 330, "op": "player", "dx": 16 * 14, "dy": -16 * 3}] + hits(FRAMES, 1), "solid": [0, 1, 2]}
    trajs.append(c)

# ---- single NPC.AI() calls: branch coverage with arbitrary field combinations (all floats as bits) ----
SPECIAL = [0.0, -0.0, 0.1, -0.1, 0.5, -0.5, 1.0, -1.0, 1.5, 2.0, -2.0, 2.99, 3.0, 3.01, -3.0, -2.99, -3.01, 4.0, -4.5, 0.75, 7.25]
NAN, INF = 0x7FC00000, 0x7F800000
TX = [5, 30, 39, 40, 41, 80, 100, 120, 159, 160, 161, 170, 195]
TY = [10, 25, 39, 40, 41, 55, 58, 59, 60, 61, 70, 71, 80, 100, 109, 110, 111, 130]


def fv(nan=0.05):
    r = rnd.random()
    if r < nan: return rnd.choice([NAN, INF, INF | 0x80000000])
    return bits(rnd.choice(SPECIAL) if rnd.random() < 0.8 else rnd.uniform(-9, 9))


def pick(opts): return bits(rnd.choice(opts))


singles = []
for t in MEMBERS:
    for i in range(260):
        scene = rnd.choice(["flat", "house", "cave", "pool"])
        st = {"position.X": bits(16.0 * rnd.choice(TX) + rnd.choice([0, 3, 8, 15.5])), "position.Y": bits(16.0 * rnd.choice(TY) + rnd.choice([0, 4, 9, 15.5])),
              "velocity.X": fv(), "velocity.Y": fv(),
              "ai[0]": fv(), "ai[1]": fv(),
              "ai[3]": rnd.choice([0, 0, bits(0.75), bits(1.1), bits(1.0), NAN]),
              "localAI[0]": pick([-5.0, -1.0, 0.0, 0.5, 1.0, 2.0, 60.0, 180.0]) if rnd.random() < 0.97 else NAN,
              "localAI[1]": pick([-1.0, 0.0, 0.5, 1.0, 5.0, 14.0, 15.0, 29.0]) if rnd.random() < 0.97 else NAN,
              "localAI[2]": pick([-1.0, 0.0, 0.5, 1.0, 2.0, 3.0, 3.5, 4.0, 5.0, 10.0, 29.0]) if rnd.random() < 0.97 else NAN,
              "localAI[3]": rnd.choice([0, 0, bits(1.0), bits(0.5)]),
              "direction": rnd.choice([-1, 1, 1, -1, 0]), "directionY": rnd.choice([-1, 1, 0]), "target": rnd.choice([0, 0, 0, 255, 3]),
              "collideX": rnd.random() < 0.25, "netUpdate": rnd.random() < 0.3, "scale": pick([0.0, 0.75, 1.0, 1.2]), "rotation": pick([0.0, 0.7, -1.3])}
        c = {"kind": "single", "type": t, "seed": seed(), "fixture": fx(scene), "state": st}
        if rnd.random() < 0.4: c["day"] = True
        if rnd.random() < 0.7: c["player"] = [16 * rnd.randrange(-80, 80), 16 * rnd.randrange(-60, 70)]
        if rnd.random() < 0.15: c["netMode"] = 1
        if t == 677 or rnd.random() < 0.1:
            # near the player and/or a hostile NPC (the Faeling's avoidance scan; the others ignore it)
            st["position.X"] = bits(W // 2 * 16.0 + 16.0 * rnd.randrange(-14, 14) + rnd.choice([0, 3, 8]))
            st["position.Y"] = bits(SURFACE * 16.0 - 16.0 * rnd.randrange(1, 10) + rnd.choice([0, 3, 8]))
            st["localAI[1]"] = pick([0.0, -1.0, 0.0])      # the scan only runs when the cooldown is over
            st["localAI[0]"] = pick([5.0, 30.0, 5.0, 0.0])
            if rnd.random() < 0.5: c["player"] = [16 * rnd.randrange(-14, 14), -16 * rnd.randrange(0, 8)]
            if rnd.random() < 0.6: c["player2"] = [16 * rnd.randrange(-14, 14), -16 * rnd.randrange(0, 8)]
            if rnd.random() < 0.6: c["hostile"] = [16 * rnd.randrange(-14, 14), -16 * rnd.randrange(1, 10), rnd.choice([1, 1, 1, 1, 355])]   # 355 is friendly with damage 0: ignored
        singles.append(c)

# ---- extra singles (capture "x"): exact boundaries, the last player / NPC slots, a friendly NPC with damage, corner distances ----
WIDTH = {355: 10, 358: 12, 654: 10, 677: 10}
STD_X, STD_Y = 1598.0, 918.0           # StandardPlayer position at spawn (spawn tile 100,60; 20x42 player)
def bits_i(x): return bits(x)
xs = []
def xc(t, st, **kw):
    base = {"position.X": 0, "velocity.X": 0, "velocity.Y": 0, "ai[0]": 0, "ai[1]": 0, "ai[3]": bits(1.0), "localAI[0]": bits(0.0), "localAI[1]": bits(0.0),
            "localAI[2]": bits(0.0), "localAI[3]": 0, "direction": 1, "directionY": 1, "target": 0, "collideX": False, "netUpdate": False,
            "scale": bits(1.0), "rotation": 0}
    base.update(st)
    c = {"kind": "single", "type": t, "seed": seed(), "fixture": fx("flat"), "state": base}
    c.update(kw); xs.append(c)
for t in MEMBERS:
    w = WIDTH[t]
    for dist in (700.0, 850.0, 1000.0, 700.5, 699.5, 850.5, 849.5, 1000.5, 999.5):
        for sgn in (1, -1):
            for py in (STD_Y - 100.0, STD_Y - 99.0, STD_Y - 101.0, STD_Y - 300.0):
                cx = 1608.0 + sgn * dist                       # critter centre X: exactly `dist` from the player's centre
                xc(t, {"position.X": bits(cx - w / 2.0), "position.Y": bits(py), "direction": rnd.choice([-1, 1])}, day=rnd.random() < 0.3)
    # glow timer boundaries: localAI[2] exactly 3 / 4 (AddLight on > 3) and the re-arm
    for l2 in (0.0, 1.0, 3.0, 3.5, 4.0, 5.0):
        for l1 in (0.0, 1.0):
            xc(t, {"position.X": bits(1700.0), "position.Y": bits(700.0), "localAI[2]": bits(l2), "localAI[1]": bits(l1), "localAI[0]": bits(rnd.choice([5.0, 50.0]))},
               day=rnd.random() < 0.5)
    # ai[3] = 0 re-roll, scale
    for a3 in (0.0, -0.0, 0.75):
        xc(t, {"position.X": bits(1700.0), "position.Y": bits(700.0), "ai[3]": bits(a3), "localAI[0]": bits(5.0)})
# the Faeling edge pushes at the exact tile limits (centre tile 39/40/41, 159/160/161 ...), with velocity above/below the caps
for tx in (39, 40, 41, 159, 160, 161):
    for ty in (39, 40, 41, 109, 110, 111):
        for a0, a1 in ((2.9, 2.9), (3.0, 3.0), (-2.9, -2.9), (-3.0, -3.0), (2.6, -2.6), (0.0, 0.0)):
            xc(677, {"position.X": bits(tx * 16.0 + 4.0), "position.Y": bits(ty * 16.0 + 4.0), "ai[0]": bits(a0), "ai[1]": bits(a1), "localAI[0]": bits(30.0)})
# scan: player in the last slot, hostile NPC in the last slot, friendly NPC with damage (Guide), diagonal (corner) placements
for i in range(60):
    ox = 16 * rnd.randrange(-8, 8)
    st = {"position.X": bits(1600.0 + ox), "position.Y": bits(800.0), "localAI[0]": bits(30.0), "localAI[1]": bits(0.0)}
    kind = i % 6
    ang = [(rnd.choice([-1, 1]) * 16 * rnd.randrange(3, 8), -16 * rnd.randrange(0, 5)) for _ in range(3)]
    if kind == 0: xc(677, st, player2=[ox + ang[0][0], 800 - 918 + ang[0][1]], player2slot=254, player=[16 * 60, 0])
    elif kind == 1: xc(677, st, hostile=[ox + ang[0][0], 800 - 918 + ang[0][1] + 18, 1], hostileslot=199, player=[16 * 60, 0])
    elif kind == 2: xc(677, st, hostile=[ox + ang[0][0], 800 - 918 + ang[0][1] + 40, 22], player=[16 * 60, 0])          # Guide: friendly, damage 10
    elif kind == 3: xc(677, st, hostile=[ox + ang[0][0], 800 - 918 + ang[0][1] + 18, 1], player2=[ox + ang[1][0], 800 - 918 + ang[1][1]], player=[16 * 60, 0])
    elif kind == 4: xc(677, st, player=[ox + ang[0][0] // 2 * 3, 800 - 918 + 16 * rnd.randrange(3, 9)])
    else: xc(677, st, hostile=[ox + 16 * rnd.randrange(-6, 7), 800 - 918 + 16 * rnd.randrange(-5, 6) + 18, 1], hostileslot=rnd.choice([199, 150, 5]), player=[16 * 60, 0])
# exact scan boundaries (677 centre (1705, 805); hostile type 1 = 24x18, player 20x42; NewNPC puts the hitbox at (X - w/2, Y - h)):
FAR = [16 * 60, 0]
scan_st = {"position.X": bits(1700.0), "position.Y": bits(800.0), "localAI[0]": bits(30.0), "localAI[1]": bits(0.0)}
for D in (99, 100, 101):          # hostile NPC edge exactly D px from the centre: counted for D <= 100
    for hx, hy in ((95 - D, -104), (119 + D, -104), (107, -113 - D), (107, D - 95)):
        xc(677, dict(scan_st), hostile=[hx, hy, 1], player=FAR)
for D in (149, 150, 151):         # player edge exactly D px from the centre: counted for D <= 150
    for px, py in ((87 - D, -128), (107 + D, -128), (102, -155 - D), (102, D - 113)):
        xc(677, dict(scan_st), player=[px, py])
# dead (inactive) NPC slot with damage and an inactive player right next to the critter: both are ignored
for i in range(8):
    xc(677, dict(scan_st), hostile=[95 - 60, -104, 1], hostiledead=True, player=FAR)
    xc(677, dict(scan_st), player=FAR, player2=[102 + rnd.choice([-30, 0, 30]), -128], player2inactive=True)
# InWorld(x, y, 2): critter centre tile at the very edge (the tile loops must not read outside), velocity.Y > 0
for t in MEMBERS:
    for tx, ty in ((1, 57), (2, 57), (197, 57), (198, 57), (100, 144), (100, 145), (100, 146), (100, 147), (100, 148)):
        for vy in (1.0, 2.5):
            xc(t, {"position.X": bits(tx * 16.0 + 2.0), "position.Y": bits(ty * 16.0 + 2.0), "velocity.Y": bits(vy), "ai[1]": bits(1.0), "localAI[0]": bits(30.0), "localAI[1]": bits(20.0), "localAI[2]": bits(20.0)})
# Main.tileSolid without wood: the house roof (wood, tile row 54) does not stop the critter although the tile is active
for t in MEMBERS:
    for tx in (111, 114, 118):
        for vy in (1.0, 3.0):
            xc(t, {"position.X": bits(tx * 16.0 + 2.0), "position.Y": bits(52 * 16.0 + 2.0), "velocity.Y": bits(vy), "ai[1]": bits(1.0), "localAI[0]": bits(30.0), "localAI[1]": bits(20.0), "localAI[2]": bits(20.0)},
               **{"solid": [0, 1, 2]})
            xs[-1]["fixture"] = fx("house")
            xc(t, {"position.X": bits(tx * 16.0 + 2.0), "position.Y": bits(52 * 16.0 + 2.0), "velocity.Y": bits(vy), "ai[1]": bits(1.0), "localAI[0]": bits(30.0), "localAI[1]": bits(20.0), "localAI[2]": bits(20.0)})
            xs[-1]["fixture"] = fx("house")
singles.sort(key=lambda c: c["fixture"]["scene"])          # same fixture back to back: the probe reuses the built world
chunks = {"cases.ndjson": trajs, "cases-s1.ndjson": singles[:520], "cases-s2.ndjson": singles[520:], "cases-x.ndjson": xs}
if len(sys.argv) > 1 and sys.argv[1] == "dbg":
    i677 = [i for i, c in enumerate(trajs) if c["type"] == 677][0]
    s677 = [c for c in singles if c["type"] == 677][:2]
    chunks = {"cases-dbg.ndjson": [trajs[0], trajs[i677], trajs[i677 + 9], singles[0]] + s677}
for name, cs in chunks.items():
    with open(name, "w") as f:
        for c in cs:
            f.write(json.dumps(c, sort_keys=True) + "\n")
print({k: len(v) for k, v in chunks.items()}, "cases")
