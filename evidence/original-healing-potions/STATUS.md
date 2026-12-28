# OriginalHealingPotions — final status: RELEASED (Root review: accepted with notes)

Replay passes all 467 native scenarios (2308 full state comparisons, 1879 ordered requests, 484 tick snapshots); see formal-replay.log.
Negative controls: 25/26 detected, survivor `addbuff-search-from-zero` is an equivalent mutation; round 1 (24/26) kept in controls-round1*.
RELEASE.json lists source/olean/c/object hashes for the whole closure, the replay binary, and the patched/vanilla exe + probe dlls.
The earlier WIP failures (tick cleanup, buff 94 additive cap, mana heat in tick, inert-buff fixtures) are fixed and described in INTERFACE.md/README history.
Open notes: AddBuff additive-cap branch re-checked against IL below; audible sound pitch draws, mounts, multiplayer not covered.

AddBuff cap IL check (AddBuff_TryUpdatingExistingBuffTime IL_000f..0040): cap = Sets.AddBuffTimeAdditivelyToCap[type]; if cap > 0: buffTime[i] += time, then if buffTime[i] > cap it is set to cap
(IL_0034 `ble.s` skips the store otherwise); cap <= 0: buffTime[i] = max(buffTime[i], time) (IL_0042..0055). This is exactly Lean `addBuffChain`; caps are 94→600, 383→43200 (native table in RELEASE evidence).
