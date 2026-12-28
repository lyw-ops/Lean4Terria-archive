"""Fixed-seed case generator for the OriginalGnome leaf. `python3 gen_cases.py` writes cases.ndjson.
kind "spawn" (stage 1): the same distribution as the stage-1 GnomeProbe generator (floats as Single bits)."""
import json, random, struct
from pathlib import Path

def bits(f): return struct.unpack("<I", struct.pack("<f", f))[0]

def spawn_cases(n=5000):
    fx = random.Random(20261119)
    tiles = [2, 2, 2, 2, 0, 1, 53, 147, 161]; walls = [0, 0, 0, 2, 63, 196, 197, 199, 5, 1, 244, 86]
    lucks = [0.0, 0.0, 0.05, -0.05, 0.5, -0.5, -1.0, 1.0]
    for k in range(n):
        st = {"moonPhase": fx.randrange(8), "raining": fx.randrange(4) == 0,
              "windSpeedTarget": bits(0.5 if fx.randrange(4) == 0 else fx.random() * 0.6 - 0.3),
              "expert": fx.randrange(2) == 0, "fireFlyChance": fx.randrange(30, 400), "fireFlyMultiple": fx.randrange(30, 400),
              "bloodMoon": fx.randrange(12) == 0, "fairyLog": fx.randrange(8) == 0}
        tile = fx.choice(tiles); wall = fx.choice(walls)
        x = fx.randrange(300, 380) if fx.randrange(3) == 0 else fx.randrange(100, 160) if fx.randrange(4) == 0 else fx.randrange(60, 300)
        day = fx.randrange(6) != 0
        yield {"kind": "spawn", "id": k, "seed": fx.randrange(1, 1000000), "burn": fx.randrange(0, 60), "statics": st,
               "luck": bits(fx.choice(lucks)), "x": x, "tileType": tile, "wallAtTile": wall,
               "playerWall": 244 if fx.randrange(3) == 0 else 0, "gnomes": fx.randrange(1, 4) if fx.randrange(5) == 0 else 0,
               "day": day, "zone": 1 if fx.randrange(8) == 0 else 2 if fx.randrange(8) == 0 else 0}

if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "cases.ndjson"
    with out.open("w") as f:
        for c in spawn_cases():
            f.write(json.dumps(c, separators=(",", ":")) + "\n")
    print(out)
