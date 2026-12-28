# leafkit verify: .lake/original-bow-arrow-audio — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T23:33:22, 6 s

1. Hashes: 83 checked (dependency/ok 44, evidence/ok 37, formal/ok 1, toolchain/ok 1); 870 unbound values; manifests RELEASE.json, .lake/original-bow-arrow-audio/builds/rel-arrows/receipt.json, .lake/original-bow-arrow-audio/builds/rel-audio/receipt.json, .lake/original-bow-arrow-audio/builds/rel-bow/receipt.json.
   - gc: 7515 file(s) packed in 14 chunk(s) (.lake/original-bow-arrow-audio/gc/GC-20261120-232827.json); 0 bound hash(es) matched through that manifest
2. Replay: silent-arm64 PASS (PASS 39 cases, 39 launches, 1648 projectile ticks, 14 NPC hits, 7 loot items, 1183 dust, 7265 raw samples, 115, 1 claimed lines); silent-x86_64 PASS (PASS 39 cases, 39 launches, 1648 projectile ticks, 14 NPC hits, 7 loot items, 1183 dust, 7265 raw samples, 115, 1 claimed lines); audio-arm64 PASS (PASS 14 cases, 999 ItemCheck frames, 18 shots, 15 audible use sounds, 3 silent use sounds, 13 projectile-phase, 1 claimed lines); audio-x86_64 PASS (PASS 14 cases, 999 ItemCheck frames, 18 shots, 15 audible use sounds, 3 silent use sounds, 13 projectile-phase, 1 claimed lines)
3. Controls: 31 mutants {'DETECTED': 31}; re-ran 3: hit-sound-missing DETECTED->DETECTED (from gc archive), penetrate-not-spent DETECTED->DETECTED (from gc archive), world-edge-inclusive DETECTED->DETECTED (from gc archive)
   - tier `float`: met (31 controls, categories {'arith': 1, 'boundary': 7, 'branch': 4, 'callee': 9, 'compare': 4, 'constant': 7, 'flag': 4, 'float': 4, 'order': 6, 'state': 3}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 2, empty-def 2

## Notes
- scan comment-marker: 2 (e.g. Lean4Terria/OriginalPlayerArrows.lean:19: player.luck)`, strikes with `fromPlayer = owner`, and still ignores `npc.immun)
- scan empty-def: 2 (e.g. Lean4Terria/OriginalPlayerArrows.lean:139: def flags : Flags := {})
