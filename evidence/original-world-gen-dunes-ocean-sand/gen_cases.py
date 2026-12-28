"""Seeded cases -> cases.ndjson. One case = one native world (Terrain -> Dunes -> Ocean Sand); python3 gen_cases.py"""
import json
S = {"w": 4200, "h": 1200}   # small world (the smallest vanilla size)
cases = [
    dict(seed=42, flags={}, **S),
    dict(seed=123456, flags={}, **S),
    dict(seed=-777, flags={}, **S),
    dict(seed=2024, flags={}, **S),
    dict(seed=90210, flags={}, **S),
    dict(seed=5, flags={}, **S),
    dict(seed=9, flags={"drunk": True}, **S),                 # chance of pyramid forced to 1
    dict(seed=11, flags={"surfaceIsDesert": True}, **S),      # same, other secret seed
    *[dict(seed=k, flags={"surfaceIsDesert": True}, **S) for k in (21, 22, 23, 24, 26, 27, *range(100, 140))],   # more draws that land in (chance, 1]
    *[dict(seed=k, flags={"drunk": True}, **S) for k in (25, 28)],
    dict(seed=13, flags={"noSurface": True}, **S),            # both passes return early
    dict(seed=17, flags={"dualDungeons": True}, **S),         # SetupDungeonGenVarVariables called twice
    dict(seed=19, flags={"skyblock": True}, **S),             # Skyblock.denyAllGeneration
    dict(seed=31337, flags={}, w=6400, h=1800),               # medium world: scaled ranges
]
with open("cases.ndjson", "w") as f:
    for c in cases:
        f.write(json.dumps(c, sort_keys=True) + "\n")
print(len(cases), "cases")
