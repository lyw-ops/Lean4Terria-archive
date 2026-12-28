"""Seeded cases -> cases.ndjson (python3 gen_cases.py). Floats go out as IEEE bits.
Two kinds (see Probe.cs): "traj" = NewNPC + real UpdateNPC loop with a script; "single" = one direct AI_002 call."""
import json, random, struct

MEMBERS = [-43, -42, -41, -40, -39, -38, 190, 191, 192, 193, 317, 318]   # registry members of this leaf
EXTRA = [2, 194]                                                          # same code path, also covered by forest-night-enemies
W, H, SURFACE, ROCK = 200, 150, 60, 90
rnd = random.Random(20261120)


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def fx(scene):
    return {"scene": scene, "w": W, "h": H, "surface": SURFACE, "rock": ROCK, "seed": 42}


def seed():
    return rnd.randrange(1, 2**31 - 1)


cases = []


def traj(t, scene, frames, spawn, script, day=False, grave=False):
    c = {"kind": "traj", "type": t, "seed": seed(), "fixture": fx(scene), "frames": frames, "spawn": spawn, "script": script}
    if day: c["day"] = True
    if grave: c["grave"] = True
    cases.append(c)


def script_for(scene, frames):
    """player teleports every 60-110 frames (turning, wall and ground bumps) plus a few real StrikeNPC hits."""
    ev, f = [], 30
    while f < frames - 20:
        if scene == "cave":     # deep pocket, then back to the surface: the eye dives into the ground (collideY) and turns
            pos = rnd.choice([(0, 16 * 38), (16 * rnd.randrange(-6, 6), 16 * 36), (16 * rnd.randrange(-30, 30), -16 * rnd.randrange(0, 5)), (0, 16 * 24)])
        elif scene == "house":  # inside the room (walls, door gaps) and out on both sides, above and below
            pos = rnd.choice([(16 * 15, -16 * 2), (16 * 14, 16 * 2), (-16 * rnd.randrange(8, 40), -16 * rnd.randrange(0, 8)), (16 * rnd.randrange(20, 40), -16 * rnd.randrange(0, 6)), (16 * 15, 16 * 9)])
        else:
            pos = (16 * rnd.randrange(-40, 40), -16 * rnd.randrange(-6, 12))
        ev.append({"f": f, "op": "player", "dx": pos[0], "dy": pos[1]})
        f += rnd.randrange(60, 110)
    for f in sorted(rnd.sample(range(40, frames - 40), 4)):
        ev.append({"f": f, "op": "hit", "dmg": rnd.choice([1, 3, 9]), "kb": bits(rnd.choice([0.0, 2.0, 4.5, 7.0])), "dir": rnd.choice([-1, 1])})
    return ev


FRAMES = 660
for t in MEMBERS + EXTRA:
    # one independent birth-to-660-frames segment per scene (own seed, own spawn): house, cave, flat, plus a short day despawn and a graveyard-day run
    traj(t, "house", FRAMES, [16 * rnd.randrange(-20, 20), -16 * rnd.randrange(3, 10)], script_for("house", FRAMES))
    traj(t, "cave", FRAMES, [16 * rnd.randrange(-20, 20), -16 * rnd.randrange(2, 8)], script_for("cave", FRAMES))
    traj(t, "flat", FRAMES, [16 * rnd.randrange(-20, 20), -16 * rnd.randrange(3, 10)], script_for("flat", FRAMES))
    traj(t, "flat", 40, [16 * rnd.randrange(-10, 10), -16 * 4], [{"f": 5, "op": "player", "dx": 16 * 3, "dy": 0}], day=True)
    traj(t, "flat", 80, [16 * rnd.randrange(-10, 10), -16 * 4], [{"f": 30, "op": "day", "v": True}, {"f": 60, "op": "grave", "v": True}], day=False)

# single AI_002 calls: branch coverage of the Demon Eye path with arbitrary field combinations (all floats as bits)
SPECIAL = [0.0, -0.0, 0.1, -0.1, 1.5, -1.5, 2.0, -2.0, 2.5, 3.9, -3.9, 4.0, -4.0, 4.1, -4.1, 5.0, -5.0, 0.05, -0.03, 1.0, -1.0, 0.5, -0.5, 7.25]
NAN = 0x7FC00000
INF = 0x7F800000


def fv():
    if rnd.random() < 0.04: return rnd.choice([NAN, INF, INF | 0x80000000])
    return bits(rnd.choice(SPECIAL) if rnd.random() < 0.8 else rnd.uniform(-9, 9))


for t in MEMBERS + EXTRA:
    for i in range(300):
        scene = rnd.choice(["flat", "house", "cave", "pool"])
        st = {"position.X": bits(W // 2 * 16 + rnd.randrange(-800, 800)), "position.Y": bits(SURFACE * 16 + rnd.choice([-400, -100, -48, -16, 0, 40, 200, 700])),
              "velocity.X": fv(), "velocity.Y": fv(), "oldVelocity.X": fv(), "oldVelocity.Y": fv(),
              "direction": rnd.choice([-1, 1, 1, -1, 0]), "directionY": rnd.choice([-1, 1, 1, -1, 0]), "target": rnd.choice([0, 0, 0, 255, 3]),
              "collideX": rnd.random() < 0.3, "collideY": rnd.random() < 0.3, "noTileCollide": rnd.random() < 0.15, "wet": rnd.random() < 0.25,
              "noGravity": rnd.random() < 0.7, "timeLeft": rnd.choice([0, 5, 10, 11, 60, 750, 1000]), "despawnEncouraged": rnd.random() < 0.2, "netUpdate": rnd.random() < 0.3}
        if rnd.random() < 0.25: st["scale"] = bits(rnd.choice([0.8, 0.9, 1.0, 1.1, 1.2, 1.3]))
        if rnd.random() < 0.3: st["netOffset.X"] = bits(rnd.choice([0.5, -3.25, 7.0, 0.1])); st["netOffset.Y"] = bits(rnd.choice([0.0, -1.75, 2.5, 0.3]))
        c = {"kind": "single", "type": t, "seed": seed(), "fixture": fx(scene), "state": st}
        if rnd.random() < 0.4: c["day"] = True
        if rnd.random() < 0.15: c["grave"] = True
        if rnd.random() < 0.5: c["player"] = [16 * rnd.randrange(-30, 30), 16 * rnd.randrange(-8, 20)]
        cases.append(c)

# three capture chunks (a single Mono run over all of them exceeds the 3600 s capture timeout on a loaded machine):
# main = every trajectory + the first 700 single calls, s2 and s3 = the remaining singles
trajs = [c for c in cases if c["kind"] == "traj"]
singles = [c for c in cases if c["kind"] == "single"]
chunks = {"cases.ndjson": trajs + singles[:700], "cases-s2.ndjson": singles[700:2450], "cases-s3.ndjson": singles[2450:]}
for name, cs in chunks.items():
    with open(name, "w") as f:
        for c in cs:
            f.write(json.dumps(c, sort_keys=True) + "\n")
print({k: len(v) for k, v in chunks.items()}, "cases")

# second capture "extra": wall pressing (the eye outside the house wall, the player inside the room: repeated collideX
# bounces) and pool diving (the eye over the water pool, the player under water: wet swimming branch + TargetClosest)
extra = []
rnd2 = random.Random(77)
for t in MEMBERS + EXTRA:
    hits = [{"f": f, "op": "hit", "dmg": rnd2.choice([1, 3, 9]), "kb": bits(rnd2.choice([0.0, 2.0, 4.5])), "dir": rnd2.choice([-1, 1])}
            for f in sorted(rnd2.sample(range(40, 620), 3))]
    extra.append({"kind": "traj", "type": t, "seed": rnd2.randrange(1, 2**31 - 1), "fixture": fx("house"), "frames": 660,
                  "spawn": [16 * rnd2.randrange(3, 7), -16 * 2],
                  "script": [{"f": 0, "op": "player", "dx": 16 * 14, "dy": -16 * 2}, {"f": 330, "op": "player", "dx": 16 * 14, "dy": -16 * 3}] + hits})
    extra.append({"kind": "traj", "type": t, "seed": rnd2.randrange(1, 2**31 - 1), "fixture": fx("pool"), "frames": 660,
                  "spawn": [-16 * rnd2.randrange(26, 34), -16 * 3],
                  "script": [{"f": 0, "op": "player", "dx": -16 * 28, "dy": 16 * 2}, {"f": 330, "op": "player", "dx": -16 * 24, "dy": 16 * 3}] + hits})
with open("cases-extra.ndjson", "w") as f:
    for c in extra:
        f.write(json.dumps(c, sort_keys=True) + "\n")
print(len(extra), "extra cases")
