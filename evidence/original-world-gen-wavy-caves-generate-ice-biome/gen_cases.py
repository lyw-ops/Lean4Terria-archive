"""Seeded cases -> cases.ndjson (python3 gen_cases.py). One case = one native world: real passes 000..013 -> Wavy Caves -> Generate Ice Biome.
Pass 014 only does anything for the dontStarve seed; pass 015 runs everywhere except skyblock (denyAllGeneration).
The first case must have no flags (the registered pass list is cached per process)."""
import json
S = {"w": 4200, "h": 1200}   # small world (smallest vanilla size)
M = {"w": 6400, "h": 1800}   # medium
cases = [
    dict(seed=42, flags={}, **S),
    *[dict(seed=k, flags={}, **S) for k in (123456, -777, 2024, 90210)],
    *[dict(seed=k, flags={"dontStarve": True}, **S) for k in (7, 9, 10, 21)],        # Wavy Caves live (small worlds)
    dict(seed=11, flags={"dontStarve": True}, **M),                                    # scaled number of caves
    dict(seed=12, flags={"dontStarve": True, "remix": True}, **S),                     # remixWorld: caves / 3
    *[dict(seed=k, flags={"remix": True}, **S) for k in (13, 14)],                     # pass 015 remix branch
    dict(seed=15, flags={"drunk": True}, **S),
    *[dict(seed=k, flags={"dualDungeons": True}, **S) for k in (16, 17)],
    dict(seed=18, flags={"noSurface": True}, **S),
    dict(seed=19, flags={"skyblock": True}, **S),                                      # denyAllGeneration: both passes return
    *[dict(seed=k, flags={}, **S) for k in range(100, 112)],                          # more dungeon sides (pass 015 branch on DungeonSide)
    dict(seed=31337, flags={}, **M),
]
with open("cases.ndjson", "w") as f:
    for c in cases:
        f.write(json.dumps(c, sort_keys=True) + "\n")
print(len(cases), "cases")
