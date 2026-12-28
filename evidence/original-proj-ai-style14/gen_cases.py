"""Seeded cases -> cases.ndjson (python3 gen_cases.py). Floats go out as IEEE bits, never as decimals.
Two kinds (see Probe.cs): "traj" = Projectile.NewProjectile + real Projectile.Update loop with a script;
"single" = one direct Projectile.AI() call on an entity whose state is set from the case.
Member: proj:50 Glowstick (aiStyle 14 default path: ai[0] counter, rolling friction, gravity 0.2, spin, fall-speed cap 16)."""
import json, random, struct, sys

TYPE = 50
W, H, SURFACE, ROCK = 200, 150, 60, 90
rnd = random.Random(20261121)


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def unbits(b):
    return struct.unpack("<f", struct.pack("<I", b))[0]


def f32(x):
    return unbits(bits(x))


def fx(scene):
    return {"scene": scene, "w": W, "h": H, "surface": SURFACE, "rock": ROCK, "seed": 42}


def seed():
    return rnd.randrange(1, 2**31 - 1)


NAN, INF, NINF = 0x7FC00000, 0x7F800000, 0xFF800000

# float32 neighbours of the double-constant boundaries (+-0.01) and of the 5.0 / 16.0 / 0.0 thresholds
def ulp(b, k):
    return b + k

B001 = bits(0.01)                       # nearest float32 of 0.01 (slightly below the double 0.01)
HOLD = [ulp(B001, k) for k in (-2, -1, 0, 1, 2)]


def preimages(target_bits):
    """float32 values x with f32(x * 0.97f) == target (found by scanning the neighbourhood of target/0.97f)."""
    c = f32(unbits(target_bits) / f32(0.97))
    b0 = bits(c)
    out = []
    for d in range(-6, 7):
        x = unbits(b0 + d)
        if bits(f32(x * f32(0.97))) == target_bits:
            out.append(b0 + d)
    return out


VX_EDGE = []
for tb in HOLD:
    for pb in preimages(tb):
        VX_EDGE.append(pb)
        VX_EDGE.append(pb | 0x80000000)          # mirror: the -0.01 side
VX_EDGE = sorted(set(VX_EDGE))

VX_SPECIAL = [0.0, -0.0, 0.5, -0.5, 1.0, -1.0, 2.25, -2.25, 3.0, -3.0, 8.0, -8.0, 0.0102, -0.0102, 0.0103, 0.0098, -0.0098, 0.0099, 0.0101, 0.0105, 0.001, -0.001, 0.02, -0.02, 20.0, -20.0]
VY_SPECIAL = [0.0, -0.0, 0.2, -0.2, 1e-30, -1e-30, 1.5, -4.0, 6.0, 9.8, 15.0, 15.8, 15.99, 16.0, 16.01, 16.2, 17.0, 24.0, 100.0, -100.0, 15.800001]
AI0_SPECIAL = [0.0, 1.0, 2.0, 3.0, 4.0, 4.5, 4.9999995, 5.0, 5.0000005, 5.5, 6.0, 7.0, 10.0, 100.0, 1e9, -1.0, -0.5, -1e9, 0.5]


def pick(special, nan=0.05, rare=0.15, lo=-12.0, hi=12.0):
    r = rnd.random()
    if r < nan:
        return rnd.choice([NAN, INF, NINF])
    if r < nan + rare:
        return bits(rnd.uniform(lo, hi))
    return bits(rnd.choice(special))


cases = []


def traj(scene, frames, spawn, vel, script):
    cases.append({"kind": "traj", "type": TYPE, "seed": seed(), "fixture": fx(scene), "frames": frames, "spawn": spawn,
                  "vel": [bits(vel[0]), bits(vel[1])], "script": script})


def script_for(scene, frames):
    """velocity kicks (landing / wall / bounce / rest and resume), ai[0] re-arming and short teleports; floats as bits."""
    ev = []
    f = 25
    while f < frames - 30:
        r = rnd.random()
        if r < 0.45:
            ev.append({"f": f, "op": "vel", "vx": rnd.choice([bits(rnd.choice([0.0, -0.0, 0.0102, -0.0102, 0.4, -0.4, 3.0, -4.5, 7.0, 11.0, -11.0])),
                                                           bits(rnd.uniform(-9, 9))]),
                       "vy": bits(rnd.choice([0.0, -3.0, -6.5, 2.0, 9.0, 16.5, 22.0, 0.0, 0.0]))})
        elif r < 0.65:
            ev.append({"f": f, "op": "ai0", "v": bits(rnd.choice([0.0, 1.0, 4.0, 5.0, 3.0, 2.0]))})
        else:
            # teleport near the player: above ground, inside pools, near walls (fixture-relative pixel offsets)
            ev.append({"f": f, "op": "pos", "x": bits((W // 2 + rnd.randrange(-40, 40)) * 16 + rnd.choice([0, 8, 4, 12])),
                       "y": bits(SURFACE * 16 - rnd.choice([40, 120, 300, 560, 20]))})
        f += rnd.randrange(35, 95)
    return ev


FRAMES = 660
SCENES = ["flat", "house", "pool", "cave"]
for scene in SCENES:
    for k in range(4):
        spawn = [16 * rnd.randrange(-24, 24), -16 * rnd.randrange(1, 9)]
        vel = (rnd.choice([-1, 1]) * rnd.choice([0.0, 1.5, 3.0, 6.5, 9.0, 12.0]), rnd.choice([0.0, -2.0, -7.0, -9.0, 4.0]))
        traj(scene, FRAMES, spawn, vel, script_for(scene, FRAMES))
# pure natural throws (no script): arc, landing, rolling friction to a stop
for scene in SCENES:
    for vel in [(7.5, -6.0), (-5.0, -8.0), (2.0, -3.0)]:
        traj(scene, FRAMES, [16 * rnd.randrange(-20, 20), -16 * 2], vel, [])

NSINGLE = 2800
for i in range(NSINGLE):
    scene = rnd.choice(["flat", "house", "cave", "pool"])
    st = {"position.X": bits(W // 2 * 16 + rnd.randrange(-800, 800)), "position.Y": bits(SURFACE * 16 + rnd.choice([-400, -100, -48, -16, 0, 40, 200])),
          "ai[0]": pick(AI0_SPECIAL, nan=0.03, rare=0.12, lo=-3, hi=12), "velocity.Y": pick(VY_SPECIAL, nan=0.04, rare=0.15, lo=-20, hi=30),
          "rotation": bits(rnd.choice([0.0, 0.3, -1.2, 3.1, 6.2, 100.0])), "netUpdate": rnd.random() < 0.3,
          "timeLeft": rnd.choice([0, 5, 60, 1800, 3600]), "wet": rnd.random() < 0.2, "direction": rnd.choice([-1, 1])}
    r = rnd.random()
    if r < 0.18 and VX_EDGE:
        st["velocity.X"] = rnd.choice(VX_EDGE)          # lands exactly on the +-0.01 double/float32 seam after the *0.97 friction
    else:
        st["velocity.X"] = pick(VX_SPECIAL, nan=0.04, rare=0.15, lo=-6, hi=6)
    # make the rolling branch (ai[0] > 5 and velocity.Y == 0, velocity.X != 0) frequent
    if rnd.random() < 0.4:
        st["ai[0]"] = bits(rnd.choice([5.0, 6.0, 7.0, 12.0]))
        st["velocity.Y"] = bits(rnd.choice([0.0, 0.0, -0.0]))
    cases.append({"kind": "single", "type": TYPE, "seed": seed(), "fixture": fx(scene), "state": st})

# refusal records (no original call): other aiStyle-14 types and other aiStyles; `step` must answer `none` for all of them
OTHER_TYPES = [24, 183, 185, 515, 928, 1089, 53, 261, 538, 870, 1107]
for t in OTHER_TYPES:
    cases.append({"kind": "refuse", "type": t, "seed": seed(), "fixture": fx("flat"),
                  "state": {"velocity.X": bits(3.0), "velocity.Y": 0, "ai[0]": bits(7.0)}})
for st in [0, 1, 2, 13, 15, 170]:
    cases.append({"kind": "refuse", "type": TYPE, "seed": seed(), "fixture": fx("flat"),
                  "state": {"aiStyle": st, "velocity.X": bits(3.0), "velocity.Y": 0, "ai[0]": bits(7.0)}})

trajs = [c for c in cases if c["kind"] == "traj"]
singles = sorted([c for c in cases if c["kind"] == "single"], key=lambda c: c["fixture"]["scene"])   # group by scene (world reuse)
refuse = [c for c in cases if c["kind"] == "refuse"]
# capture chunks (one Mono run over everything is too slow on a loaded machine): main = trajectories + refusals + the first singles
NS = len(singles)
chunks = {"cases.ndjson": trajs + refuse + singles[:NS // 4]}
rest = singles[NS // 4:]
k = (len(rest) + 2) // 3
for n, name in enumerate(["cases-s2.ndjson", "cases-s3.ndjson", "cases-s4.ndjson"]):
    chunks[name] = rest[n * k:(n + 1) * k]
for name, cs in chunks.items():
    with open(name, "w") as f:
        for c in cs:
            f.write(json.dumps(c, sort_keys=True) + "\n")
print({k: len(v) for k, v in chunks.items()}, len(trajs), "trajectories,", len(refuse), "refusals,", len(singles), "single calls,", len(VX_EDGE), "seam velocities")
