"""Deterministic cases for the Eye of Cthulhu leaf: python3 -I gen_cases.py > all.ndjson, then cases with a
"terrain" key go to cases-terrain.ndjson (capture "terrain"), the rest to cases.ndjson (capture "main").
Player paths are integer pixel positions (declared inputs); floats only as IEEE bits."""
import json, math, struct, random
from pathlib import Path
META = str(Path(__file__).resolve().parent / "texture-metadata.json")
f32 = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
f64 = lambda x: struct.unpack("<Q", struct.pack("<d", x))[0]
FLOOR_Y = 250 * 16 - 42
def emit(c):
    c["metadata"] = META
    print(json.dumps(c, separators=(",", ":")))
for name, seed, day, present in [("day", 1001, True, False), ("present", 1002, False, True), ("night", 1003, False, False),
                                 ("night2", 1004, False, False), ("night3", 1005, False, False), ("night4", 1006, False, False)]:
    emit({"kind": "summon", "name": name, "seed": seed, "day": day, "present": present})
for seed, t in [(2001, 5000.0), (2002, 4861.0), (2003, 9000.0), (2004, 30000.0), (2005, 6000.5)]:
    emit({"kind": "natural", "seed": seed, "time": f64(t), "entryTime": f64(t - 1.0)})
for i in range(30):
    emit({"kind": "summon", "name": f"shaft{i}", "seed": 3000 + i, "day": False, "present": False, "terrain": "shaft"})
for i in range(10):
    emit({"kind": "natural", "seed": 3100 + i, "time": f64(7000.0 + i), "entryTime": f64(6999.0 + i), "terrain": "shaft"})
for i in range(3):
    emit({"kind": "summon", "name": f"sealed{i}", "seed": 3200 + i, "day": False, "present": False, "terrain": "sealed"})
for i in range(2):
    emit({"kind": "natural", "seed": 3300 + i, "time": f64(8000.0 + i), "entryTime": f64(7999.0 + i), "terrain": "sealed"})
def path(n, amp=260, lift=60, period=97.0, still=False):
    out = []
    for t in range(n):
        if still: out.append([8000, FLOOR_Y]); continue
        ph = t / period
        out.append([8000 + round(amp * math.sin(ph)), FLOOR_Y + round(-lift * abs(math.sin(ph * 0.7)))])
    return out
emit({"kind": "fight", "name": "fight", "seed": 4242, "pos": path(3000), "events": {"700": "life1399", "1500": "kill"}})
emit({"kind": "fight", "name": "still", "seed": 777, "pos": path(900, still=True), "events": {}})
emit({"kind": "fight", "name": "dawn", "seed": 9090, "pos": path(1000), "events": {"400": "dawn"}})
emit({"kind": "fight", "name": "dead", "seed": 3131, "pos": path(450), "events": {"300": "playerDead"}})
emit({"kind": "fight", "name": "servants", "seed": 5151, "pos": path(1000), "events": {"900": "servantKill"}})
emit({"kind": "fight", "name": "fight2", "seed": 8888, "pos": path(2800, amp=420, lift=140, period=61.0),
      "events": {"420": "life1399", "1300": "servantKill", "2600": "kill"}})
rng = random.Random(4)
lucks = [0.0, 0.25, -0.25, 0.7, -0.6]
for i in range(240):
    emit({"kind": "loot", "seed": 50000 + i, "type": 4, "crimson": i % 2 == 1, "downed": i % 7 == 3, "luck": f32(lucks[i % 5]),
          "statLife": 400 if i % 3 else 250, "statMana": 20 if i % 4 else 5, "x": 8100 + rng.randint(-300, 300), "y": 3990 - rng.randint(0, 600),
          "px": 8000, "py": FLOOR_Y})
for i in range(60):
    emit({"kind": "loot", "seed": 60000 + i, "type": 5, "crimson": False, "downed": False, "luck": f32(lucks[i % 5]),
          "statLife": 400 if i % 2 else 100, "statMana": 20 if i % 3 else 0, "x": 8050 + rng.randint(-200, 200), "y": 3900 - rng.randint(0, 300),
          "px": 8000, "py": FLOOR_Y})
