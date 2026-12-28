# Root review: original-world-grass-growth — verdict ACCEPT-WITH-NOTES

1. Hashes: repo Lean4Terria/OriginalWorldGrassGrowth.lean, UnifiedRandom.lean, Replay.lean, GrassProbe.cs, GrassPatch.cs, gen_scenarios.py, native.json, scenarios.json, replay binary, build .c/.o of both modules all equal RELEASE.json. 0 mismatches.
   Not verifiable: build/lib/Lean4Terria/UnifiedRandom.olean is an iCloud "dataless" file (read hangs); its .c and .o hashes match.
2. Replay re-run on grass-ijmqch6p/native.json: "PASS 386 scenarios: 4258 ordered requests and 1363 tile-cell changes" (matches claim, 0 mismatches). Native not re-run.
3. Controls: 27 mutants, all 27 replay binaries + mutant source hashes match results.json. Re-ran Mutant00 (detected, diverges) and Mutant15 (survives).
   Survivor scan-includes-centre (`!(x==i && y==j)` -> true): EQUIVALENT within scope. The scan acts only on n.type == 0 (dirt); the leaf rejects everything except centre type 2 (grass), so the centre can never be dirt. Unreachable in scope (relabel as "unreachable-untestable in scope"), not a coverage hole.
4. Fidelity: no sorry/axiom/opaque/unsafe. Float only for worldSurface (original double) — OK. `Inhabited State` default and `noPlace` PlaceTile adapter are declared adapters (native stubs the same way, requests recorded); out-of-scope types (non-2 grass group, halloween, underground branches, Convert paths, tree-above) return explicit `fail`, not silent. Spot check: surface plant roll Next(12)==0 -> tile 3 on row minJ guarded by !active && liquid==0 (IL_083b..IL_0875) and CopyPaintAndCoating after placement (IL_0983) match the Lean.
Notes: scope is narrow (type-2 grass, netMode 0); integrators must treat `error` as a hard boundary.
