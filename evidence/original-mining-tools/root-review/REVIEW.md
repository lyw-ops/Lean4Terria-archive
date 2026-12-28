# Root review (v2, re-release): OriginalMiningTools — verdict ACCEPT-WITH-NOTES

Scope: re-released leaf (RELEASE.json sha d5d84733…, SHA256SUMS-release-v2.txt).

1. Tooling: `leafkit verify` = INCOMPLETE (legacy leaf, no adapter; hashes 18/18 ok, scan 0 hard hits). Manual checks below.
2. Hashes: RELEASE/REPORT/INTERFACE, both formal sources, replay exe 4499fd79… match SHA256SUMS-release-v2.txt and RELEASE.json. All 31 hashes in evidence-sha256.json + source-sha256.json recomputed: 31/31 ok.
3. Replay (recorded captures, native Mono not re-run): `build/miningreplay replay-input.json` 4544/4544, `replay-input-goodworld.json` 680/680, rc 0.
4. Negatives, rebuilt from the kept mirror sources in a scratch dir (build_replay.py, SHARE=build, dataless modules rebuilt from build-rerun-mirror):
   - no-transform-guard: main 4544/4544, goodworld 344/680 -> DETECTED, only by the For-the-Worthy capture (as claimed).
   - sort-no-buffer-clear: 4544/4544 and 680/680 -> SURVIVES (as claimed).
5. Survivor judgement:
   - single-hitobject: truly equivalent (two consecutive identical idempotent HitObject calls; the first only matters on paths this module reports unsupported).
   - sort-no-buffer-clear: NOT equivalent; real coverage hole, but reachability is practically nil (needs 501 live HitTile slots inside the 60-frame TTL; a pickaxe touches ~1 cell per swing). The relabel to "untestable" is honest. Cure if wanted: a direct HitTile.SortSlots native probe with 501 filled slots.
6. CIL spot check: HitTile.SortSlots (IL_0000..IL_00b2) vs Lean `sortSlots`: buffer branch (order[500] -> buffer, clear if slot != buffer, shift 500..1, order[0]=buffer) and non-buffer bubble to order[1] match instruction for instruction.
7. Scan: no sorry/axiom/opaque/unsafe/native_decide/partial. Float64 only for worldSurface/maxTilesX (original doubles). `default` only for out-of-range tile read. No stub providers.
Notes: (a) one real, declared, practically unreachable hole (buffer-wrap); (b) survivor executables are deleted, so reruns need a rebuild (done here, ~1 min each); (c) leaf has no leafkit adapter, so `leafkit verify` cannot re-run it.

---
## Previous review (v1), kept for the record
# Root review: OriginalMiningTools — verdict ACCEPT-WITH-NOTES

1. Hashes: both repo sources equal RELEASE.json (9d63d03b..., c9fdd8c2...). All 30 entries of evidence-sha256.json and source-sha256.json recomputed with 0 mismatches. replay binary 4499fd79... matches. build-receipt per-module hashes use a different schema and were not rechecked individually.
2. Replay re-run on recorded captures (native Mono not re-run): build/miningreplay replay-input.json -> total 4544/4544, rc=0; replay-input-goodworld.json -> 680/680, rc=0. Logs: out-*.log here.
3. Controls: all 15 mutant hashes match results.json and equal source with the single anchor replaced. Re-ran no-transform-guard: main 4544/4544 rc0, goodworld 344/680 rc1 (DETECTED, only by the goodworld capture, as claimed). single-hitobject main run was 4544/4544 (survives) but the survivor executables were deleted from controls/*/build (rc127 afterwards), so the other survivor runs could not be reproduced; the recorded logs in controls/ show 4544/680 full.
   - single-hitobject: truly semantics-preserving in scope (consecutive identical HitObject calls, idempotent). Genuinely equivalent.
   - sort-no-buffer-clear: NOT equivalent; relabel "unreachable/untestable" (needs 501 live HitTile slots). Coverage hole is acknowledged; IL for SortSlots (IL_001b..IL_0035) matches the Lean translation exactly (checked against il/HitTile.SortSlots).
4. Source scan: no sorry/axiom/opaque/unsafe. Float only for worldSurface/maxTilesX (original doubles) and Float32 for pickSpeed/positions; `default` only for out-of-range tile read. No stub providers found (gamepadDisableCursorItemIcon is a rules field with a covered mutant).
Notes: label sort-no-buffer-clear as untestable; survivor binaries removed so rerun needs controls.py rebuild.
