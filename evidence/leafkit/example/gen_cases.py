"""Deterministic cases for the example leaf: python3 -I gen_cases.py > cases.ndjson"""
import json, random, struct
rng = random.Random(1458)
bits = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]
SPECIAL = [0, 0x80000000, bits(1.0), bits(-1.0), bits(0.5), 0x7FC00000, 0xFFC00000, 0x7F800000, 0xFF800000, 1, 0x80000001,
           0x7F7FFFFF, 0xFF7FFFFF, 0x00800000, bits(16.0), bits(0.1), bits(3.0)]
def fl():
    r = rng.random()
    if r < 0.3: return rng.choice(SPECIAL)
    if r < 0.6: return bits(rng.uniform(-100, 100))
    if r < 0.8: return bits(float(rng.randint(-20, 20)))
    return rng.getrandbits(32)
INTS = [0, 1, -1, 2**31 - 1, -2**31, 10, -10]
def it(): return rng.choice(INTS) if rng.random() < 0.3 else rng.randint(-50, 50)
for _ in range(1500):
    print(json.dumps({"m": "clampInt", "v": it(), "lo": it(), "hi": it()}))
for _ in range(1500):
    print(json.dumps({"m": "clampSingle", "v": fl(), "lo": fl(), "hi": fl()}))
for _ in range(3000):
    f, t = fl(), fl()
    x = rng.random()
    tt = f if x < 0.1 else t if x < 0.2 else fl()
    print(json.dumps({"m": "lerp", "from": f, "to": t if rng.random() > 0.1 else f, "t": tt, "c": rng.random() < 0.6}))
