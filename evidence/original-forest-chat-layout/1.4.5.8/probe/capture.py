#!/usr/bin/env python3
"""Capture vanilla 1.4.5.8 natural-spawn attempts (NPC.SpawnNPC) for the forest-day fixture.

usage: capture.py [scenario ...]        (default: every scenario in SCENARIOS)
One host run per scenario: load a private copy of seed42_small.wld (dedicated-server path), spawn player 1 at the
world spawn (Player.Spawn(1), never updated), write the scenario's statics / player fields, dump the inputs the
spawn code reads (statics, bool sets, a tile box around the player), then for every seed:
  SEEDRAND(seed); NPC.SpawnNPC(); read Main.rand.SeedArray, the NPC slots, NPC.safeRangeX/Y; deactivate new NPCs.
Writes work/<scenario>.json (raw) and ../cases/<scenario>.json (replay input + expected values)."""
import sys
from forestlib import *
from placelib import draws_between
import uni

CASES = os.path.join(os.path.dirname(HERE), "cases"); os.makedirs(CASES, exist_ok=True)
NEEDS = json.load(open(os.path.join(HERE, "needs.json")))     # statics / arrays the interpreter asked for
SLOTS = range(0, 200)          # NPC.NewNPC does not always take the lowest free slot: read and clear all of them

def player_reg_i(s, i): sf2reg(s, "Terraria.Main", "player"); regidx(s, i)
def f32bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]

SCENARIOS = {
    # player standing at the world spawn point (forest surface), noon, nothing nearby
    "spawnpoint": dict(seeds=[146, 592, 971, 1350, 1796, 2175, 2554, 3000, 3379, 3758, 4204, 4583, 4962, 5408, 5787, 1, 2, 3]),
    # same fixture, every seed in 6001..60000 whose first draw passes Next(360) == 0 (picked offline with uni.py)
    "spawnpoint_wide": dict(seeds="pass360:6001:60000"),
    # the "existing NPC" check: Player.nearbyActiveNPCs (normally summed by NPC.CheckActive each frame) written directly.
    # 1.0 < 0.4 * maxSpawns -> spawnRate (int)(600 * 0.7f) = 420; seeds whose first Next(420) is 0, plus two that are not
    # extra seeds 6612, 7816, 9020: Next(360) == 0 but Next(420) != 0
    "nearby_1": dict(seeds="pass:420:1:20000", extra_seeds=[1, 2, 6612, 7816, 9020], player=[("nearbyActiveNPCs", "f32", 1.0)]),
    # 5.0 >= maxSpawns 5: rejected before any draw
    "nearby_5": dict(seeds=[146, 1796, 1, 2], player=[("nearbyActiveNPCs", "f32", 5.0)]),
}

def seeds_of(sc):
    v = sc["seeds"]
    if isinstance(v, str) and v.startswith("pass360:"):
        _, lo, hi = v.split(":")
        return [x for x in map(int, open(os.path.join(WORK, "pass360.txt")).read().split()) if int(lo) <= x <= int(hi)]
    if isinstance(v, str):
        _, n, lo, hi = v.split(":")
        return [x for x in range(int(lo), int(hi) + 1) if uni.UnifiedRandom(x).next(int(n)) == 0] + sc.get("extra_seeds", [])
    return v

def build(name, sc):
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    statics = [("Main", "dayTime", "bool", True), ("Main", "time", "f64", sc.get("time", 27000.0))] + sc.get("statics", [])
    setup(s, world, statics)
    for f, k, v in sc.get("player", []): player_set(s, f, k, v)
    for t, f, k in NEEDS["statics"]:
        if k in ("u16", "i16"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))        # short / ushort: boxed ToString
        else: s.gets("st:%s:%s" % (t, f), t, f, k)
    for t, m, k in NEEDS["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=k, static_type=t)
    for t, f, k in NEEDS["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, k)
    player_capture(s, "p0.")
    for i in range(200): npc_reg(s, i); regf(s, "active"); regval(s, "base%d" % i, "bool")
    for i in range(255):
        for f in ("active", "dead"): player_reg_i(s, i); regf(s, f); regval(s, "pact%d.%s" % (i, f), "bool")
    s.dump2("tiles", *sc["box"])
    for seed in seeds_of(sc):
        s.seed(seed)
        s.callm2("sp%d" % seed, "static", "SpawnNPC", [], static_type="Terraria.NPC")
        rng_capture(s, "r%d." % seed)
        s.gets("safe%d.x" % seed, "Terraria.NPC", "safeRangeX", "i32"); s.gets("safe%d.y" % seed, "Terraria.NPC", "safeRangeY", "i32")
        for i in SLOTS:
            for f, k in (("active", "bool"), ("netID", "i32"), ("position", "vec2"), ("width", "i32"), ("height", "i32")):
                npc_reg(s, i); regf(s, f); regval(s, "s%d.%d.%s" % (seed, i, f), k)
        for i in SLOTS: npc_reg(s, i); regsetf(s, "active", "bool", False)
    return s, world

def run(name, sc):
    s, world = build(name, sc)
    before = sha(SOURCE)
    res, log = run_named(name, s)
    assert sha(SOURCE) == before
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        if t.startswith("st:") and isinstance(v, str): v = int(v)
        flat[t] = v
    tiles = flat.pop("tiles")
    x0, y0, x1, y1 = sc["box"]
    cells = cells2(tiles, x0, y0, x1, y1)
    base = [flat["base%d" % i] for i in range(200)]
    assert not any(base[i] for i in SLOTS)
    rows = []
    for seed in seeds_of(sc):
        after = [flat["r%d.rng%d" % (seed, k)] for k in range(56)]
        n, inext = draws_between(0, uni.UnifiedRandom(seed).seed, after)
        new = [dict(slot=i, **{f: flat["s%d.%d.%s" % (seed, i, f)] for f in ("netID", "position", "width", "height")})
               for i in SLOTS if flat["s%d.%d.active" % (seed, i)]]
        rows.append(dict(seed=seed, draws=n, rng_after=after, safeRange=[flat["safe%d.x" % seed], flat["safe%d.y" % seed]], spawned=new))
    out = dict(format="lean4terria-forest-spawn-v1", scenario=name, box=list(sc["box"]),
               source="Terraria 1.4.5.8 TerrariaServer.exe, private Mono host; world seed42_small.wld copy (sha256 %s)" % sha(SOURCE),
               player={k[6:]: v for k, v in flat.items() if k.startswith("p0.pl.")},
               statics={k[3:]: v for k, v in flat.items() if k.startswith("st:")},
               getters={k[4:]: v for k, v in flat.items() if k.startswith("get:")},
               arrays={k[4:]: v for k, v in flat.items() if k.startswith("arr:")},
               active_npcs_before=[i for i, b in enumerate(base) if b],
               players_active=[i for i in range(255) if flat["pact%d.active" % i]], players_dead=[i for i in range(255) if flat["pact%d.dead" % i]],
               tiles={"%d,%d" % k: [c["type"], int(c["active"]), int(c["half"]), int(c["inActive"]), c["slope"], c["liquid"], c["liquidType"], c["wall"]]
                      for k, c in cells.items() if c["active"] or c["wall"] or c["liquid"]},
               attempts=rows)
    json.dump(out, open(os.path.join(WORK, name + ".json"), "w"))
    return out

if __name__ == "__main__":
    names = sys.argv[1:] or list(SCENARIOS)
    for n in names:
        sc = dict(SCENARIOS[n]); sc.setdefault("box", (2100 - 140, 220, 2100 + 140, 420))
        o = run(n, sc)
        print(n, "player", o["player"]["position"], [(r["seed"], r["draws"], [(z["netID"], z["position"]) for z in r["spawned"]]) for r in o["attempts"]])
