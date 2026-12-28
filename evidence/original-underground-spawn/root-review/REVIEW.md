# Root review: original-underground-spawn (Lean4Terria.OriginalUndergroundSpawn)

Verdict: ACCEPT-WITH-NOTES. Reviewer: Root independent acceptance reviewer, 2026-11-20. No source edits, no builds.

## 1. Hashes
- All 59 entries of `source-sha256.json` recomputed (repo source, frozen deps, original IL dumps, probe/drivers, logs, native.json, controls results, receipts, link.rsp): 59/59 OK, 0 missing.
- Repo `Lean4Terria/OriginalUndergroundSpawn.lean` = e117bd32... = RELEASE formalSource.
- build-release: executable d66ec64d..., receipt a5103ba2..., link.rsp 26a82859..., build-release-natural receipt/Update49 71398250..., INTERFACE.md, REPORT.md: match RELEASE.json.
- All 5 closure modules (source/olean/c/o) in receipt.json match.
- native.json sha fd695b55... matches.

## 2. Replay rerun
`build-release/ReplayUnderground capture-pqyjnmem/native.json`: TOTAL 47000 SpawnAnNPC calls, 343364 checks, 0 mismatches; output identical to recorded replay-fourth.log (root-review/replay-rerun.log). Coverage lines (dirt/cavern x day/night, luck != 0 = 30827, spiderScan found true 824 / false 6815) as claimed.
Not rerun: the two natural Main A cases (Update49 needs run dirs/probe args from original-player-death-client); their logs are hash-verified only (TOTAL 3 checks, 0 mismatches each).

## 3. Negatives
- 50 controls: for all 50 mutant sources and mutant executables the sha256 in controls/final/results.json matches the files on disk.
- Final: 49 detected, 1 equivalent, 0 survivors. Earlier-run survivors (fairy-band-rock, nymph-next70, spider-scan-inclusive, gnome-no-daywall) are all handled: three now detected, one equivalent.
- Reran: gnome-no-daywall (0 mismatches, as recorded), spider-scan-inclusive (68 mismatches, detected), nymph-next70 (22 mismatches, detected). See root-review/negatives-rerun.log.
- Classification of the one survivor gnome-no-daywall: TRULY EQUIVALENT. I checked the CIL (CheckToSpawnUndergroundGnomes IL_00a6..IL_00d5): the removed test returns false for wall <= 0 (ushort, so wall == 0); the following test accepts only 2, 63, 196..199 and also returns false for 0. Diff of mutant vs source is exactly the one deleted line (143).
- Weakly covered detections (small mismatch counts 10-22: merchant-count-ignored, stylist-saved-ignored, nymph-next70, granite-any-ignored) are still detected; no hole.

## 4. Fidelity scan
- No sorry/axiom/opaque/unsafe/partial/native_decide/implemented_by in the module.
- `Float` is used only for C# `double` (Main.worldSurface, rockLayer; ldsfld System.Double confirmed in IL); 0.800000011920929 / 1.100000023841858 are the CIL ldc.r8 constants; NaN-aware `!(y <= high)` mirrors `ble.un`. No float32 field modelled as Float.
- Providers: Ops are supplied by the caller; the replay builds them from the released OriginalForestSpawn stream/luck and native-recorded tables (isOne/FromNetId, pre-existing NPC types). countNPCs/anyNPCs are real (pre-existing + births), not constants. NewNPC is modelled as no draw, tested indirectly by the final stream state compared on every case.
- Scope matches claim (typed boundaries are explicit `Stop.boundary`, offFlags). 
- Tricky branch spot-checked against CIL: expert armed skeletons IL_ca32..IL_cb29 (Next(3)==0, then one Next(4) value tested thrice; 449 on 0, 450 unreachable, 452 otherwise, Next(3)!=0 falls to skeleton families). Lean matches, including the documented unreachable 450/451.

## Notes (why not plain ACCEPT)
1. Boundary cases (6 kinds, 914) are only checked for "condition holds + model draws are a prefix of the original's within 400 steps", not exact behaviour; this is a typed stop, acceptable.
2. spiderScan is compared against native only for marble-tile cases below the rock layer (7639 checks of 47000); other cases exercise spiderBranch via the declared spawnSpider flag. Scan edge cases (5000) are in that set.
3. The fixture declares the off-flags (hardMode, remix, bloodMoon, eclipse, etc.) rather than the replay checking all; only the zone/invader subset is passed through offFlags. Caller must guarantee the rest.
4. Natural cases not re-executed by me (hash only).
5. The replay driver uses a frozen copy of OriginalForestSpawn (55676f1a); the repo's current OriginalForestSpawn.lean is a8ec105a (moved). The module under review itself imports only OriginalSurfaceNightSpawn (repo copy equals the frozen one), so the release is unaffected, but the Ops wrappers the caller will use must be rechecked against the moved ForestSpawn.
