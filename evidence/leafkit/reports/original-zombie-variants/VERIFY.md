# leafkit verify: .lake/original-zombie-variants — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T00:20:00, 44 s

1. Hashes: 516 checked (dependency/ok 43, evidence/archived 184, evidence/ok 282, formal/ok 2, toolchain/ok 5); 69 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-zombie-variants/builds/b4/receipt.json.
   - gc: 786 file(s) packed in 2 chunk(s) (.lake/original-zombie-variants/gc/GC-20261121-001829.json); 184 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS NewNPC births 1, frames 80, loot records 1152, scenarios 1, textures 1, 1 claimed lines); x86_64 PASS (PASS NewNPC births 1, frames 80, loot records 1152, scenarios 1, textures 1, 1 claimed lines)
3. Controls: 47 mutants {'DETECTED': 47}; re-ran 3: speed-186-unscaled DETECTED->DETECTED (from gc archive), armed-frame-rows-shift DETECTED->DETECTED (from gc archive), strike-loot-alive DETECTED->DETECTED (from gc archive)
   - tier `float`: met (47 controls, categories {'boundary': 4, 'branch': 4, 'callee': 1, 'constant': 18, 'flag': 13, 'float': 3, 'order': 2, 'state': 2}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 1, Float64 5, catch-all-constant 1

## Notes
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalZombieVariants.lean:17: restated here unchanged. The differences come from the original IL:)
- scan Float64: 5 (e.g. Lean4Terria/OriginalZombieVariants.lean:236: let damage := (Float.ofInt n.defDamage * 1.5).toInt64.toInt)
- scan catch-all-constant: 1 (e.g. Lean4Terria/OriginalZombieVariants.lean:460: | _ => none)
