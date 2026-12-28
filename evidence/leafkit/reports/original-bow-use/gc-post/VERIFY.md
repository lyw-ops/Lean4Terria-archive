# leafkit verify: .lake/original-bow-use — **ACCEPT-WITH-NOTES**

format legacy+adapter, 2026-11-20T22:26:41, 3 s

1. Hashes: 166 checked (dependency/ok 44, evidence/ok 120, formal/ok 1, toolchain/ok 1); 692 unbound values; manifests RELEASE.json, .lake/original-bow-arrow-audio/builds/rel-audio/receipt.json, .lake/original-bow-arrow-audio/builds/rel-bow/receipt.json.
   - gc: 9309 file(s) packed in 20 chunk(s) (.lake/original-bow-use/gc/GC-20261120-221941.json); 0 bound hash(es) matched through that manifest
2. Replay: silent-arm64 PASS (PASS 27 cases, 2674 ItemCheck frames, 78 shots, 4 blocked starts, 2765 raw samples, 144 end-to-end projectile , 1 claimed lines); silent-x86_64 PASS (PASS 27 cases, 2674 ItemCheck frames, 78 shots, 4 blocked starts, 2765 raw samples, 144 end-to-end projectile , 1 claimed lines); audio-arm64 PASS (PASS 14 cases, 999 ItemCheck frames, 18 shots, 15 audible use sounds, 3 silent use sounds, 13 projectile-phase, 1 claimed lines); audio-x86_64 PASS (PASS 14 cases, 999 ItemCheck frames, 18 shots, 15 audible use sounds, 3 silent use sounds, 13 projectile-phase, 1 claimed lines)
3. Controls: 29 mutants {'DETECTED': 29}; re-ran 3: use-sound-not-played DETECTED->DETECTED, archery-ignored DETECTED->DETECTED, ammo-cost-75-as-5 DETECTED->DETECTED
   - tier `float`: met (29 controls, categories {'arith': 4, 'boundary': 5, 'branch': 10, 'callee': 2, 'compare': 4, 'constant': 3, 'flag': 2, 'float': 8, 'order': 3, 'state': 3}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes none; allowlisted 1

## Notes
- replay silent-arm64 reports refusals/skips: skip-empty-ammo-slot: 32 frames
- replay silent-x86_64 reports refusals/skips: skip-empty-ammo-slot: 32 frames
