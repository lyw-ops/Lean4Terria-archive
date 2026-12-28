# Root review: OriginalTileLightSources — verdict ACCEPT-WITH-NOTES

## 1. Hashes
- Repo sources (OriginalTileLightSources.lean, /Basic.lean, /Arms.lean) and pinned deps (OriginalLightMap, OriginalTileLightMask): all 5 match RELEASE.json. No mismatches.
- build-r4/receipt.json (07dc037d...), link.rsp (475c7ad4...), ReplaySources exe (29560047...) match RELEASE.json.
- All 6 units in receipt: boundSource sha == recorded source sha; olean/ilean/c/object sha recomputed from build-r4/lib and ir: 24/24 equal. ReplaySources.lean (driver) sha ef266a2e... == source-sha256.json.
- The 5 corpus.txt hashes == RELEASE corpusSha256 == capture.json; replay-r4-*.txt hashes == RELEASE replaySha256.

## 2. "Root's builder still can't link a driver"
Means Root's private_build.py (claude-b3, compile-only closure receipt) emits a link response file without `-L <toolchain>/lib`, so `ld: library 'gmp' not found` (claude-b2/build.log). Not a provenance problem: the executable was linked by the leaf's own claude/build.py (link.rsp has `-L .../lib`), and it is linked from exactly the .o files whose hashes match the released source (c/object hashes above; build time 21:37, all inputs mtime 21:37, sources unchanged since; later dir mtimes 22:04-22:50 are only dir entries, file hashes verified). So replay evidence is from an executable built from the released source. Caveat: Root's own pipeline has not independently produced a linked driver; b3 compile-only receipt exists (not hash-compared to r4 here beyond source sha; receipt schema differs).

## 3. Replay rerun (build-r4/ReplaySources CORPUS, HOME=root-review)
Byte-identical output (cmp) to replay-r4-*.txt for all five:
uzixoocd 25694/0 fail/33 NaN; qfscu513 59112/0/88; l7a9h3vw 63432/0/80; x86_64 6nxq3gru 59112/0/88; gdj21j6b 63432/0/80. Sum 270,782 calls, 0 failures, matches claims. Native captures not re-run. Outputs: rerun-*.txt.

## 4. Negative controls
- 31 mutants in negatives.ndjson; mutant source hashes (spot: hsl, raise-le) and mutant exe hashes (63ddd1ac, 2dc3e46d) match ndjson.
- Reran raise-le: arm64 seed-777 1855 failures (detected); note x86_64 seed-4242 corpus gives 0 failures for it, so detection depends on the arm64 corpus (ndjson status detected is by union; fine).
- Reran hsl-round-away-from-zero (the only survivor): 0 failures on both corpora, confirmed.
- Survivor judgement: NOT proven equivalent, and not label-able "equivalent". Used only in hslToRgb (tiles 620 with s=1,l=0.5; demonHsl with s=1,l=0.75; saturation==0 branch never reached with s!=0). A tie differs only when double x*255 is exactly k+0.5 with k even. I enumerated dyadic hues (denominators up to 4096) for both lightness values with doubles: 0 even-floor ties (only 127.5, which rounds to 128 under both rules). So: practically unreachable/untested, not provably so -> relabel "untested-unreachable-unproven"; low-risk minor coverage hole. Math.Round half-even is the documented Mono ToEven behaviour and Lean impl is half-even.

## 5. Fidelity scan
- grep for sorry/axiom/opaque/unsafe/implemented_by/extern/partial: none in the three sources.
- Float (double) used only where IL uses r8 (Math.Cos, hslToRgb, Round, timeForVisualEffects); Float32 elsewhere. No stub providers observed; context `c` is an explicit input record.
- Spot-check tile 350 (IL_410f..IL_415f in dump-o1523ieb/il/TileLightScanner.ApplyTileLight-100672134.il): conv.i4 of v/6.283, rem 3 ==1 selects v else 0, Cos, neg, *0.1+0.1, conv.r4, stored to r/g/b; Lean (lines ~574-580) matches exactly, including the runtimeDependentConversion fault boundary for out-of-range conv.i4.
- Scope: GetTileLight/Apply{Surface,Hell,Wall,Tile,Liquid}Light/Update only; pending list honestly excludes ExportTo/scan loop, AddLight etc.

## Notes
1. Root-side linking not demonstrated (see 2). 2. hsl survivor is an unproven hole (see 4). 3. Declared boundaries (NaN/out-of-range conv, Main.rand==null, NaN payload) are excluded from comparison and returned as faults, not widened.
