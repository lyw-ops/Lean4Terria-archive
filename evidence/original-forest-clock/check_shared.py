#!/usr/bin/env python3
"""Check that the clock probe preserved the prior opening spawn trajectory."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
clock = json.loads((root / "clock.json").read_text())
guide = json.loads((root.parent / "original-forest-guide/guide.json").read_text())
forest = json.loads((root.parent / "original-forest-spawn/1.4.5.8/probe/work/fw_desktop.json").read_text())["flat"]
assert len(clock["frames"]) == len(guide["frames"]) == 534
for tick, (row, resident) in enumerate(zip(clock["frames"], guide["frames"]), 1):
    assert row["spawn"]["time"] == forest[f"f{tick}.P.st.time"], tick
    assert row["spawn"]["day"] == forest[f"f{tick}.P.st.dayTime"], tick
    assert row["spawnRng"]["table"] == resident["spawn"]["rng"], tick
    assert row["spawnRng"]["index"] == resident["spawn"]["index"], tick
    assert row["slots"] == [[actor["active"], actor["netID"]] for actor in resident["S"][2:4]], tick
print("534/534 prior native frames matched for spawn-stage time, day/night, shared slots 2–3 and the full SpawnNPC RNG state.")
