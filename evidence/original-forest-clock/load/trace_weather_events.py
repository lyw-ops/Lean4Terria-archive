#!/usr/bin/env python3
"""Locate vanilla draws around the first reset in each dry replay."""
import json
from pathlib import Path
import struct
import sys

fixture = Path(__file__).resolve().parent
sys.path.insert(0, str(fixture.parent.parent / "original-forest-spawn/1.4.5.8/probe"))
from uni import UnifiedRandom

root = fixture / "extended"
def load(route):
    return json.loads((root / f"weather-{route}.json").read_text())

def f32(bits):
    return struct.unpack("<f", struct.pack("<I", bits))[0]

def trace(before, after, native_rng, fast):
    random = UnifiedRandom(0)
    random.seed = native_rng["table"].copy()
    random.inext = native_rng["index"]
    random.inextp = (random.inext + 20) % 55 + 1
    events = []

    def roll(stage, lower, upper=None):
        value = random.next(lower, upper)
        args = str(lower) if upper is None else f"{lower},{upper}"
        events.append(f"Main.rand {stage}.Next({args})={value}")
        return value

    timer = f32(before["cloudBGActive"])
    if timer <= 0 and timer + 1 >= 0:
        if roll("cloudBackground", 43200) == 0:
            roll("cloudBackground", 10800, 172800)

    if fast:
        if roll("wind", 4) == 0:
            roll("wind", -25, 26)
        elif roll("wind", 2) == 0:
            roll("wind", -50, 51)
        else:
            roll("wind", -100, 101)
        calls = "Next(900,2701)"
        if fast["extreme"]:
            calls += ", Next(10,31)"
        events.append(f"FastRandom({fast['hash']}) {calls}")
        if fast["extreme"]:
            if roll("extreme wind", 30) < 13:
                if roll("extreme wind", 2) == 0:
                    roll("calm interval", 7200, 28801)
                else:
                    roll("extreme wind", -200, 201)
            elif roll("extreme wind", 20) < 13:
                roll("extreme wind", -400, 401)
            else:
                roll("extreme wind", -850, 851)
            # Classic probe player has 100 life, so the target is capped at 0.35.
            if abs(f32(after["windSpeedTarget"])) > 0.3:
                roll("extreme wind extension", 5, 11)
        roll("wind sign", 3)

    pending = before["numCloudsTemp"]
    if roll("cloud drift", 60) == 0:
        pending += roll("cloud drift", -1, 2)
    alpha = f32(before["cloudBGAlpha"])
    if roll("cloud increase", 1000) < 50 * alpha:
        pending += 1
    if roll("cloud decrease", 1300) < 25 * (1 - alpha):
        pending -= 1
    roll("rain cloud", 1000)
    roll("rain cloud", 1000)
    if pending > 66 and roll("cloud count over 66", 100) == 0:
        pending -= roll("cloud count over 66", 1, 3)
    if pending < 50 and roll("cloud count under 50", 100) == 0:
        roll("cloud count under 50", 1, 3)
    if before["weatherCounter"] <= 1:
        if roll("weather expiry", 2) == 0:
            large = roll("weather expiry", 2) == 0
            roll("weather cloud burst", 250 if large else 100)
        roll("weather interval", 3600, 10800)
    return random, events


for route in ("long", "loaded-rng", "expiry", "simultaneous"):
    data = load(route)
    before, random = data["initial"], data["initialOuter"]
    for tick, row in enumerate(data["frames"], 1):
        after = row["afterWeather"]
        if row["fastReset"] or before["weatherCounter"] <= 1:
            state, events = trace(before, after, random, row["fastReset"])
            assert state.seed == row["outerRng"]["table"] and state.inext == row["outerRng"]["index"]
            print(f"{route} tick {tick}")
            for n, event in enumerate(events, 1):
                print(f"  {n}. {event}")
            break
        before, random = after, row["outerRng"]

a, b = load("long")["frames"], load("loaded-rng")["frames"]
assert len(a) == len(b)
for i, (first, second) in enumerate(zip(a, b), 1):
    assert first["spawnRng"] == second["spawnRng"], i
    assert first["timeRng"] == second["timeRng"], i
    assert first["outerRng"] != second["outerRng"], i
print(f"{len(a)} frames with different outer weather streams and identical SpawnNPC/UpdateTime tables.")
