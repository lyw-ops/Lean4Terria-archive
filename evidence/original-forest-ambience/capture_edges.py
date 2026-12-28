#!/usr/bin/env python3
"""Isolated vanilla ambience updates on the same seed-42 extract."""
import json
import shutil
import struct
import sys

sys.dont_write_bytecode = True
from capture import (
    ROOT, PROBE, OSX, GUC0, CStream, bstr, run_host, setup, before_frame,
    snapshot_player, ambience_reg, countdown, capture_rng, parse_marks, rng, BASIC_ENV, ZONES,
)
from craftlib import sets, regsetf
from forestlib import player_reg
from uni import UnifiedRandom


def desert_seed(preferred):
    for seed in range(200):
        r = UnifiedRandom(seed)
        r.next(600, 7200)
        r.next(1)
        first = r.next(5) < 3
        if first == preferred and (preferred or r.next(3) == 2):
            return seed
    raise RuntimeError("No desert seed")


def capture():
    world = ROOT / "edges.wld"
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = CStream()
    setup(s, world, 20261117)
    cases = [
        dict(name="one-to-zero", counter=1),
        dict(name="fast-rate-overshoots-zero", counter=3, rate=5),
        dict(name="sky-last-pixel", y=6768.0),
        dict(name="sky-outside", y=6768.5),
        dict(name="hell-first-pixel", y=14400.0),
        dict(name="hell-outside", y=14399.5),
        dict(name="inactive", active=False),
        dict(name="dead-still-visible", dead=True),
        dict(name="rainy-sky-empty-pool", alpha=0.2),
        dict(name="desert-preferred", desert=True, seed=desert_seed(True)),
        dict(name="desert-fallback-still-eligible", desert=True, seed=desert_seed(False)),
        dict(name="windy-morning", wind=0.45),
    ]
    for i, case in enumerate(cases):
        tag = f"test{i}"
        s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<I", GUC0 + i)
        sets(s, "Terraria.Main", "dayRate", "i32", case.get("rate", 1))
        s.setf("Main", "cloudAlpha", "f32", case.get("alpha", 0.0))
        s.setf("Main", "windSpeedTarget", "f32", case.get("wind", 0.0))
        s.setf("player", "position", "vec2", (33630.0, case.get("y", 4870.0)))
        s.setf("player", "active", "bool", case.get("active", True))
        s.setf("player", "dead", "bool", case.get("dead", False))
        player_reg(s)
        s.callm2("setDesert", "reg", "set_ZoneDesert", [("bool", case.get("desert", False))])
        ambience_reg(s)
        regsetf(s, "_updatesUntilNextAttempt", "i32", case.get("counter", 0))
        s.callm2("windy", "maininst", "UpdateWindyDayState", [])
        s.seed(case.get("seed", 42))
        before_frame(s, tag + ".inputs")
        snapshot_player(s, tag + ".player")
        capture_rng(s, tag + ".before")
        ambience_reg(s)
        s.callm2("ambience", "reg", "Update", [])
        countdown(s, tag + ".counter")
        capture_rng(s, tag + ".after")
    (ROOT / "edges.save/Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(ROOT / "host", OSX, ROOT, "edges", s.end(), check=False)
    (ROOT / "edges.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-6500:])
    flat = {k: v["ret"] if isinstance(v, dict) else v for k, v in s.decode(data)}
    _, spawns = parse_marks(log)
    rows = []
    for i, case in enumerate(cases):
        tag = f"test{i}"
        f = lambda key: flat[tag + "." + key]
        row = dict(
            name=case["name"], seed=case.get("seed", 42), counter=case.get("counter", 0),
            inputs={k: f("inputs." + k) for k in (*BASIC_ENV, "IsItRaining", "IsItAHappyWindyDay",
                                                  "butterflyChance", "TooWindyForButterflies")},
            player={k: f("player." + k) for k in ("active", "position", "dead", "whoAmI", *ZONES)},
            before=rng(flat, tag + ".before"), after=rng(flat, tag + ".after"),
            resultCounter=f("counter"), packets=spawns.get(i+1, []),
        )
        rows.append(row)
        print(case["name"], row["after"]["index"], row["resultCounter"], row["packets"])
    (ROOT / "edges.json").write_text(json.dumps(dict(underworldLayer=flat["underworldLayer"], rows=rows)))


if __name__ == "__main__":
    capture()
