# leafkit verify: .lake/original-town-npc-spawn — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T22:07:10, 39 s

1. Hashes: 97 checked (dependency/ok 15, evidence/missing 1, evidence/ok 80, formal/ok 1); 17 unbound values; manifests RELEASE.json, SHA256SUMS, .lake/original-town-npc-spawn/build-replay/build-receipt.json.
   - missing [evidence] .lake/original-town-npc-spawn/replay.log (SHA256SUMS:13)
2. Replay: all PASS (390295 comparisons, all equal; births 419; SpawnTownNPC results seen [0:432 1:29 2:23 5:197], 1 claimed lines)
3. Controls: 65 mutants {'DETECTED': 64, 'SURVIVED': 1}; re-ran 4: spawn-occupied-check-dropped SURVIVED->SURVIVED (rebuilt), try-period-inclusive DETECTED->DETECTED (rebuilt), newnpc-no-protect-mark DETECTED->DETECTED (rebuilt), town-party-roll-missing DETECTED->UNREBUILDABLE
   - equivalent `spawn-occupied-check-dropped`: SpawnTownNPC IL_01ab IsRoomConsideredAlreadyOccupied(bestX, bestY, prioritized) can only be true for an incompatible active homed NPC whose home is exactly (bes
4. Scan: 0 hard hits; notes comment-marker 2, Float64 2; allowlisted 1

## Detected only by timeout (weak evidence)
- `homeless-lookup-ignores-timeout`

## Defects
- bound file missing: .lake/original-town-npc-spawn/replay.log (SHA256SUMS:13)

## Notes
- mutant town-party-roll-missing not re-run: no stored mutant source and no unique old/new
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalTownNpcSpawn.lean:31: Typed boundaries (declared, not modelled):)
- scan Float64: 2 (e.g. Lean4Terria/OriginalTownNpcSpawn.lean:376: let mut bottom : Float := Float.ofInt (bestY + k))
