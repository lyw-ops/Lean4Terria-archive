# leafkit verify: .lake/original-world-gen-dunes-ocean-sand — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-20T22:51:00, 151 s

1. Hashes: 163 checked (dependency/ok 2, evidence/archived 16, evidence/ok 139, formal/ok 1, toolchain/ok 5); 18 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-world-gen-dunes-ocean-sand/builds/b3/receipt.json.
   - gc: 83 file(s) packed in 1 chunk(s) (.lake/original-world-gen-dunes-ocean-sand/gc/GC-20261120-225059.json); 16 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS cases 60 lerp 24000, 1 claimed lines); x86_64 PASS (PASS cases 60 lerp 24000, 1 claimed lines)
3. Controls: 21 mutants {'DETECTED': 18, 'HOLE': 1, 'SURVIVED': 2}; re-ran 6: surface-margin HOLE->SURVIVED (from gc archive), ocean-scale-const SURVIVED->SURVIVED (from gc archive), ocean-width-bound SURVIVED->SURVIVED (from gc archive), dunes-height-bound DETECTED->DETECTED (from gc archive), lerp-form DETECTED->DETECTED (from gc archive), ocean-order-skip DETECTED->DETECTED (from gc archive)
   - equivalent `ocean-scale-const`: in Ocean Sand pass i == 1 the extended width V2 (the only user of maxTilesX/4200) is overwritten by the second Next(35,90) draw and the pass then continues to t — CHECK rc 0: 
   - equivalent `ocean-width-bound`: the first Next(35,90) of each Ocean Sand iteration only feeds V3 = V1 - V2, which is overwritten in every reachable branch (i == 0: 0, i == 2: rightBeachStart,  — CHECK rc 0: 
   - tier `float`: met (21 controls, categories {'arith': 1, 'boundary': 2, 'branch': 3, 'callee': 1, 'compare': 3, 'constant': 6, 'flag': 2, 'float': 5, 'order': 1, 'state': 1}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes Float64 25; allowlisted 8

## Declared coverage holes (survive; not equivalent)
- `surface-margin`: SurfaceMap width 40 vs 41: the extra column is never indexed by any native run (hills reach at most 14 tiles outside the dune rectangle); an index beyond the map would be an IndexOutOfRange natively a

## Defects
- negatives claim SURVIVED=3 but results have 2

## Notes
- scan Float64: 25 (e.g. Lean4Terria/OriginalWorldGenDunesOceanSand.lean:67: chanceOfPyramid : Float)
