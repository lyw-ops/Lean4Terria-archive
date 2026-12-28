# leafkit verify: .lake/original-homeless-npc — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T00:14:17, 102 s

1. Hashes: 493 checked (dependency/ok 17, evidence/archived 76, evidence/ok 394, formal/ok 1, toolchain/ok 5); 35 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-homeless-npc/builds/b1/receipt.json.
   - gc: 165 file(s) packed in 1 chunk(s) (.lake/original-homeless-npc/gc/GC-20261121-001411.json); 76 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS spawn cases 1500 comparisons 40706 births 568 homed 0 arrivals 0 bothRefuse 0, spawn2 cases 615 compariso, 1 claimed lines); x86_64 PASS (PASS spawn cases 1500 comparisons 40706 births 568 homed 0 arrivals 0 bothRefuse 0, spawn2 cases 615 compariso, 1 claimed lines)
3. Controls: 70 mutants {'DETECTED': 68, 'HOLE': 2}; re-ran 5: housed-new-npc-category-zero HOLE->SURVIVED (from gc archive), housed-new-npc-not-homeless HOLE->SURVIVED (from gc archive), unspawn-ignores-sight DETECTED->DETECTED (from gc archive), search-ignores-players DETECTED->DETECTED (from gc archive), unspawn-key-misc34 DETECTED->DETECTED (from gc archive)
   - tier `float`: met (70 controls, categories {'arith': 4, 'boundary': 12, 'branch': 18, 'compare': 2, 'constant': 8, 'flag': 11, 'float': 3, 'order': 2, 'state': 13}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes Float64 2, comment-marker 1; allowlisted 2

## Declared coverage holes (survive; not equivalent)
- `housed-new-npc-category-zero`: UNCOVERED: the newcomer's own housing category is read only by IsRoomConsideredOccupiedForNPCIndex when another housed NPC's home equals bestX/bestY; ScoreRoom gives every spot within 3 columns of a s
- `housed-new-npc-not-homeless`: UNCOVERED path: SpawnHomelessNPC always hands QuickFindHome a homeless newcomer, and QuickFindHome overwrites `homeless` on every path past its entry guard (IL_01f1 / IL_0219 / IL_0228); the input val

## Detected only by timeout (weak evidence)
- `boundary-town-spawn-timeout`
- `boundary-spawned-ignores-timeout`
- `boundary-spawned-continues`

## Notes
- scan Float64: 2 (e.g. Lean4Terria/OriginalHomelessNpc.lean:230: let mut bottom : Float := Float.ofInt (bestY + (ring : Int)))
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalHomelessNpc.lean:279: - `SpawnHomelessNPC` with `QuickFindHome` assumed to leave the new NPC's home )
