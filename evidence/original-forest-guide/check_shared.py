#!/usr/bin/env python3
"""Cross-check the instrumented recording against the prior uninstrumented run."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
current = json.loads((here / "guide.json").read_text())
previous = json.loads((here.parent / "original-forest-spawn/1.4.5.8/probe/work/fw_desktop.json").read_text())["flat"]

assert current["spawnInitial"] == [previous[f"stream0.rng{i}"] for i in range(56)]
assert len(current["frames"]) == 534
for index, row in enumerate(current["frames"], 1):
    prefix = f"f{index}"
    assert int(row["player"]["town"]) == int(previous[f"{prefix}.P.pl.townNPCs"]), (index, "town")
    for field in ("position", "nearbyActiveNPCs", "afkCounter"):
        assert row["player"][field] == previous[f"{prefix}.P.pl.{field}"], (index, field)
    for slot, actor in enumerate(row["S"]):
        for field in ("active", "netID", "townNPC", "width", "height"):
            assert actor[field] == previous[f"{prefix}.S.n{slot}.{field}"], (index, slot, field)
        assert actor["position"] == previous[f"{prefix}.S.n{slot}.position"], (index, slot, "position")
        for field in ("active", "netID"):
            after = row["Npresence"][slot][field]
            assert after == previous[f"{prefix}.N.n{slot}.{field}"], (index, slot, field, "after NPCs")
    unobserved_slots = [slot for slot in range(6, 40) if previous[f"{prefix}.S.n{slot}.active"]]
    assert not unobserved_slots, (index, unobserved_slots)
    assert row["spawn"]["rng"] == [previous[f"{prefix}.r1.rng{i}"] for i in range(56)], (index, "spawn RNG")

print("534/534 frames matched the prior uninstrumented capture")
print("Player position, town count, nearbyActiveNPCs, AFK counter, spawn slot states and all 56 spawn RNG entries")
print("NPC-phase activity and identity also matched for slots 0–5")
