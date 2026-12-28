#!/usr/bin/env python3
"""Isolated vanilla updates for the bird activation and chirp edges."""
import json
import shutil

from capture_bird import (
    ROOT, SEED_42, CStream, WHO, OSX, UnifiedRandom, actor, base, npc_reg,
    player_reg, regidx, regval, rng_capture, run_host, sf2reg, snapshot,
)
from craftlib import regsetf, sets


def zero_seeds():
    seeds = {}
    for seed in range(10000):
        random = UnifiedRandom(seed)
        if random.next(400) == 0:
            seeds.setdefault(random.next(3) == 0, seed)
        if len(seeds) == 2:
            return seeds
    raise RuntimeError("missing chirp seeds")

def drop_seed(wanted):
    for seed in range(50):
        random = UnifiedRandom(seed)
        random.sample()
        if (random.next(5) == 0) == wanted:
            return seed
    raise RuntimeError("missing overhead drop seed")


def capture():
    world = ROOT / "edges.wld"
    shutil.copyfile(SEED_42, world)
    s = CStream()
    base(s, world)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    s.gets("time", "Terraria.Main", "time", "f64")
    s.gets("worldSurface", "Terraria.Main", "worldSurface", "f64")
    (ROOT / "edges.save/Players").mkdir(parents=True, exist_ok=True)
    zero = zero_seeds()
    tests = [
        ("screen-outside", 74, 31414, 4722, 937, True, 123),
        ("screen-inside", 74, 31415, 4722, 937, True, 123),
        ("active-outside-x", 74, 28356, 4722, 937, True, 123),
        ("active-inside-x", 74, 28357, 4722, 937, True, 123),
        ("active-outside-y", 74, 32401, 2167, 937, True, 123),
        ("active-inside-y", 74, 32401, 2168, 937, True, 123),
        ("time-expiry", 74, 30000, 4722, 1, True, 123),
        ("bird-chirp-18", 74, 33630, 4870, 937, True, zero[True]),
        ("bird-chirp-14", 74, 33630, 4870, 937, True, zero[False]),
        ("jay-chirp-16", 297, 33630, 4870, 937, True, zero[True]),
        ("jay-night-no-chirp", 297, 33630, 4870, 937, False, zero[True]),
        ("bird-overhead-bad-luck-success", 74, 32398, 4680, 937, False, drop_seed(True)),
        ("jay-overhead-bad-luck-failure", 297, 32398, 4680, 937, False, drop_seed(False)),
        ("bird-overhead-no-bad-luck", 74, 32398, 4680, 937, False, 123),
        ("bird-overhead-cenx", 74, 32398, 4680, 937, False, 123),
    ]
    for slot, (name, kind, x, y, t, day, seed) in enumerate(tests, 2):
        sf2reg(s, "Terraria.ID.NPCID+Sets", "BirdThatCanPoop")
        regidx(s, kind)
        regval(s, f"{name}.poop", "bool")
        sets(s, "Terraria.Main", "dayTime", "bool", day)
        sets(s, "Terraria.NPC", "noSpawnCycle", "bool", False)
        s.setf("player", "position", "vec2", (float(x), float(y)))
        player_reg(s)
        regsetf(s, "luck", "f32", -1.0 if "bad-luck-" in name else 0.0)
        regsetf(s, "name", "str", "Cenx" if name.endswith("cenx") else "BirdProbe")
        player_reg(s)
        regsetf(s, "nearbyActiveNPCs", "f32", 0)
        overhead = "overhead" in name
        s.callm2(f"{name}.slot", "static", "NewNPC", [
            ("null", None), ("i32", 32408), ("i32", 4640 if overhead else 4736), ("i32", kind), ("i32", slot),
            ("f32", 1. if overhead else 0.), ("f32", 0.), ("f32", 0.), ("f32", 0.), ("i32", 1 if overhead else 255)
        ], ret="i32", static_type="Terraria.NPC")
        npc_reg(s, slot)
        regsetf(s, "timeLeft", "i32", t)
        s.seed(seed)
        npc_reg(s, slot)
        s.callm2(name + ".update", "reg", "UpdateNPC", [("i32", slot)])
        actor(s, f"{name}.after", slot)
        rng_capture(s, f"{name}.after.")
        snapshot(s, name + ".player", player_reg, {"nearbyActiveNPCs": "f32"})
        s.gets(name + ".noSpawnCycle", "Terraria.NPC", "noSpawnCycle", "bool")
        npc_reg(s, slot)
        regsetf(s, "active", "bool", False)
    binary, log, ok = run_host(ROOT / "host", OSX, ROOT, "edges", s.end(), check=False)
    (ROOT / "edges.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-6000:])
    flat = dict(s.decode(binary))
    rows = []
    for slot, (name, kind, x, y, t, day, seed) in enumerate(tests, 2):
        assert flat[name + ".slot"]["ret"] == slot, (name, flat[name + ".slot"])
        f = lambda suffix: flat[f"{name}.{suffix}"]
        row = dict(name=name, kind=kind, x=x, y=y, timeLeft=t, day=day, seed=seed,
                   poop=f("poop"), afterActive=f("after.active"), afterTimeLeft=f("after.timeLeft"),
                   nearby=f("player.nearbyActiveNPCs"), noSpawnCycle=f("noSpawnCycle"),
                   overhead=f("after.localAI3") != 0,
                   rng=[f(f"after.rng{i}") for i in range(56)])
        rows.append(row)
        print(name, "poop:", row["poop"], "active:", row["afterActive"], "timeLeft:", row["afterTimeLeft"],
              "nearby bits:", row["nearby"], "noSpawnCycle:", row["noSpawnCycle"], "overhead:", row["overhead"])
    (ROOT / "edges.json").write_text(json.dumps(dict(time=flat["time"], rows=rows)))


if __name__ == "__main__":
    capture()
