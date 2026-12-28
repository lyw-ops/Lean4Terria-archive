# leafkit verify: .lake/original-world-gen-wavy-caves-generate-ice-biome — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T02:52:22, 264 s

1. Hashes: 238 checked (dependency/ok 2, evidence/archived 16, evidence/ok 214, formal/ok 1, toolchain/ok 5); 19 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-world-gen-wavy-caves-generate-ice-biome/builds/b1/receipt.json.
   - gc: 56 file(s) packed in 1 chunk(s) (.lake/original-world-gen-wavy-caves-generate-ice-biome/gc/GC-20261121-025221.json); 16 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS cases 31, 1 claimed lines); x86_64 PASS (PASS cases 31, 1 claimed lines)
3. Controls: 36 mutants {'DETECTED': 34, 'HOLE': 2}; re-ran 5: wavy-kill-draws HOLE->SURVIVED (from gc archive), ice-type-set HOLE->SURVIVED (from gc archive), wavy-dontstarve-gate DETECTED->DETECTED (from gc archive), wavy-inworld-fluff DETECTED->DETECTED (from gc archive), ice-snowtop-float DETECTED->DETECTED (from gc archive)
   - tier `float`: met (36 controls, categories {'arith': 3, 'boundary': 7, 'branch': 2, 'callee': 1, 'compare': 5, 'constant': 14, 'flag': 1, 'float': 7, 'order': 1, 'state': 1}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 1, Float64 14; allowlisted 5

## Declared coverage holes (survive; not equivalent)
- `wavy-kill-draws`: KillTile consumed no genRand samples in any generated world (killDraws empty in all 31 worlds x 2 architectures): the `advance rng draws` path is only structurally exercised.
- `ice-type-set`: Type 23 (corrupt grass) never exists in a world after passes 000..013 (the evil biome is placed later), so dropping it from the 0/2/23/40/53 -> 147 set is not observable.

## Notes
- scan comment-marker: 1 (e.g. Lean4Terria/OriginalWorldGenWavyCavesGenerateIceBiome.lean:22: unsupported tiles and draw from `genRand`) is **not** tra)
- scan Float64: 14 (e.g. Lean4Terria/OriginalWorldGenWavyCavesGenerateIceBiome.lean:44: def conv (nanToInt : Int32) (v : Float) : Except Fault In)
