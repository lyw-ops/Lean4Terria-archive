"""Deterministic cases for the King Slime leaf: python3 -I gen_cases.py > cases.ndjson
Player paths are integer pixel positions (declared inputs); floats only as IEEE bits."""
import json, math, struct, random
META = "~/Documents/ChatGPT/Lean4Terria/.lake.nosync/original-king-slime/texture-metadata.json"
f32 = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
FLOOR_Y = 250 * 16 - 42
def emit(c):
    c["metadata"] = META
    print(json.dumps(c, separators=(",", ":")))
for name, seed, day, present in [("day", 1001, True, False), ("present", 1002, True, True), ("night", 1003, False, False),
                                 ("day2", 1004, True, False), ("day3", 1005, True, False)]:
    emit({"kind": "summon", "name": name, "seed": seed, "day": day, "present": present})
for i, (kills, downed, rain, victim, present) in enumerate([(149, False, True, 1, False), (148, False, True, 1, False), (74, True, True, 1, False),
        (149, False, False, 1, False), (149, False, True, 3, False), (149, False, True, 1, True), (500, True, True, 1, False), (-75, False, True, 1, False)]):
    emit({"kind": "rain", "name": f"rain{i}", "seed": 2000 + i, "day": True, "kills": kills, "downed": downed, "slimeRain": rain, "victim": victim, "present": present})
for i in range(10):
    emit({"kind": "surface", "name": f"surface{i}", "seed": 2100 + i})
for i in range(5):
    emit({"kind": "surface", "name": f"roofed{i}", "seed": 2200 + i, "terrain": "roofed"})
for i in range(5):
    emit({"kind": "surface", "name": f"pillar{i}", "seed": 2300 + i, "terrain": "pillar"})
def path(n, amp=200, period=90.0, lifts=(), far=None):
    out = []
    for t in range(n):
        x = 8000 + round(amp * math.sin(t / period)); y = FLOOR_Y
        for a, b, h in lifts:
            if a <= t < b: y = FLOOR_Y - h
        if far is not None and t >= far: x = 8000 + 3600
        out.append([x, y])
    return out
emit({"kind": "fight", "name": "fight", "seed": 4242, "day": True, "pos": path(2400, lifts=[(600, 1000, 260)]),
      "events": {"300": "life1800", "700": "life1500", "1100": "life1200", "1400": "life800", "1700": "life500", "1800": "slimeKill",
                 "2000": "life150", "2200": "kill"}})
emit({"kind": "fight", "name": "night", "seed": 777, "day": False, "pos": path(1500, amp=320, period=60.0, lifts=[(200, 700, 400)]),
      "events": {"150": "life1700", "500": "life1300", "900": "life600", "1300": "kill"}})
emit({"kind": "fight", "name": "far", "seed": 9090, "day": True, "pos": path(900, far=500), "events": {"100": "life1850"}})
emit({"kind": "fight", "name": "dead", "seed": 3131, "day": True, "pos": path(600), "events": {"200": "playerDead"}})
rng = random.Random(5)
lucks = [0.0, 0.25, -0.25, 0.7, -0.6]
for i in range(200):
    emit({"kind": "loot", "seed": 50000 + i, "type": 50, "downed": i % 5 == 2, "unlocked": i % 3 == 1, "slimeRain": i % 11 == 4, "luck": f32(lucks[i % 5]),
          "statLife": 400 if i % 3 else 250, "statMana": 20 if i % 4 else 5, "x": 8100 + rng.randint(-300, 300), "y": 3990 - rng.randint(0, 400),
          "px": 8000, "py": FLOOR_Y})
