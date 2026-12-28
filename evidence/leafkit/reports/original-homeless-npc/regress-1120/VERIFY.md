# leafkit verify: .lake/original-homeless-npc — **REJECT**

format legacy+adapter, 2026-11-20T15:52:11, 1 s

1. Hashes: 77 checked (dependency/ok 17, evidence/MISMATCH 1, evidence/ok 57, formal/MISMATCH 1, formal/ok 1); 1 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-homeless-npc/build-replay/build-receipt.json.
   - MISMATCH [formal] Lean4Terria/OriginalHomelessNpc.lean (.lake/original-homeless-npc/build-replay/build-receipt.json.modules[5].sha256)
   - MISMATCH [evidence] .lake/original-homeless-npc/HomelessReplay.lean (.lake/original-homeless-npc/build-replay/build-receipt.json.replay.sha256)
2. Replay: all FAIL (, 4 claimed lines)
3. Controls: 66 mutants {'DETECTED': 62, 'SURVIVED': 4}; re-ran 7: announcement-range SURVIVED->INCONCLUSIVE, housed-new-npc-category-zero SURVIVED->INCONCLUSIVE, housed-new-npc-not-homeless SURVIVED->INCONCLUSIVE, housed-event-ignored SURVIVED->INCONCLUSIVE, unspawn-ignores-sight DETECTED->INCONCLUSIVE, search-bottom-clamp-missing DETECTED->INCONCLUSIVE, birth-slot-zero DETECTED->INCONCLUSIVE
4. Scan: 0 hard hits; notes Float64 2, comment-marker 1; allowlisted 2

## Detected only by timeout (weak evidence)
- `boundary-town-spawn-timeout`
- `boundary-spawned-ignores-timeout`
- `boundary-spawned-continues`

## Reject
- formal source changed: Lean4Terria/OriginalHomelessNpc.lean
- replay all rc=1 missing=['spawn: 6569 comparisons, all equal', 'spawn2: 3076 comparisons, all equal'] first=uncaught exception: no such file or directory (error code: 2)
- undeclared surviving mutant announcement-range
- undeclared surviving mutant housed-new-npc-category-zero
- undeclared surviving mutant housed-new-npc-not-homeless
- undeclared surviving mutant housed-event-ignored

## Defects
- evidence hash mismatch: .lake/original-homeless-npc/HomelessReplay.lean (.lake/original-homeless-npc/build-replay/build-receipt.json.replay.sha256)
- negatives claim total=43 but results have 66
- negatives claim DETECTED=41 but results have 62
- mutant announcement-range: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant housed-new-npc-category-zero: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant housed-new-npc-not-homeless: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant housed-event-ignored: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant unspawn-ignores-sight: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant search-bottom-clamp-missing: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)
- mutant birth-slot-zero: no argument set gave a conclusive run (inconclusive rc=2: usage: homelessreplay SURVEY SPAWN SPAWN_N SPAWN2 SPAWN2_N UNSPAWN UNSPAWN_N SPAW)

## Notes
- scan Float64: 2 (e.g. Lean4Terria/OriginalHomelessNpc.lean:230: let mut bottom : Float := Float.ofInt (bestY + (ring : Int)))
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalHomelessNpc.lean:270: - `SpawnHomelessNPC` with `QuickFindHome` assumed to leave the new NPC's home )
