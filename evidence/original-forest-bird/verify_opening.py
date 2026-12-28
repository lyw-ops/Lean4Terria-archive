#!/usr/bin/env python3
"""Check that the captured opening reproduces the existing stage fixture."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
capture = json.loads((root / "opening.json").read_text())
production = json.loads((root.parent / "forest-desktop-integration/seed43-first-green.json").read_text())
by_frame = {row["frame"]: row for row in production}

slot = capture["npcSlot"]
assert slot == 3
first = capture["frames"][0]
assert first["frame"] == 136
assert by_frame[136]["added"][0][0] == slot
assert by_frame[136]["added"][0][1]["netID"] == 74
assert first["before"]["position"] == by_frame[136]["added"][0][1]["position"]
count = 0
for row in capture["frames"]:
    same = by_frame.get(row["frame"])
    if same is None:
        continue
    original = same["actors"][slot]
    bird = row["after"] | {f"ai{i}": value for i, value in enumerate(row["after"]["ai"])}
    assert {key: bird[key] for key in original} == original, row["frame"]
    assert row["npcRng"] == same["npcRng"] and row["npcCursor"] == same["npcCursor"], row["frame"]
    assert row["spawnRng"] == same["rng"], row["frame"]
    count += 1
assert count == 75
print("Seed 43 frame 136, Bird 74 slot 3. All 75 overlapping frames match NPC fields and both RNG tables.")
