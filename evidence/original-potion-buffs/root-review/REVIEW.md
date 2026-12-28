# Root review: original-potion-buffs (Lean4Terria.OriginalPotionBuffs)

Verdict: ACCEPT (minor notes). Reviewer: Root independent acceptance reviewer, 2026-11-20. No source edits, no builds.

## 1. Hashes
- Repo `Lean4Terria/OriginalPotionBuffs.lean` = fe544dcc... = RELEASE moduleSha256 (also the unit in build-r9/receipt.json).
- All 20 pins in RELEASE.json equal the repo files (OriginalCandleBuffs ... OriginalHealingPotions).
- replay (ReplayPotion.lean 13371f3a), probe (c0e7abeb), capture.py, build.py, negatives.py, safeio.py, INTERFACE.md, REPORT.md, negatives.ndjson: match.
- build-r9: receipt f8f1f8ec, executable 14c146fd; build-r8 receipt 2391613c / executable 14c146fd (identical exe). All 22 receipt units: boundSource, repo original, olean, c, o all match their recorded hashes.
- 4 corpus.txt, replay-r9.txt, PotionBuffProbe.cs per corpus dir and runtimeconfig-record.json: all match RELEASE.json.
- Not pinned: source-sha256.json (112 bytes, lists only the module; consistent).

## 2. Replay rerun
build-r9/ReplayPotion on each of the 4 corpora (arm64 and x86_64 Mono captures, seeds 20261120 and 4242): exit 0, header facts 32, "TOTAL failures 0", native errors 0, output byte-identical (cmp) to the recorded replay-r9.txt. Seed 20261120: addbuff 240 / drink 120 / fulldrink 60 / tick 120 cases, 20335 frame comparisons, 603 AddBuff calls, 290 drinks, 100 full-bar evictions, 631 expiry frames. Outputs in root-review/replay-*.txt.

## 3. Negatives
- negatives.ndjson: 40 mutants; for all 40 the mutant source sha and mutant executable sha match files in negatives-run1/.
- Reran all 40 against the two arm64 corpora (seed 20261120 and 4242): 40/40 detected on both (exit 1, failures 2..300; weakest: shine-floor-division 3/2, shine-ignores-pause 4/2, alt-function-reset-dropped 8/3). 0 survivors, so no classification needed. Results: root-review/negatives-rerun.json.

## 4. Fidelity scan
- No sorry/axiom/opaque/unsafe/partial/native_decide/implemented_by; no non-32 Float in the module (all stats are Float32 with explicit bit-pattern constants; 1.2f time scaling uses `(Float32 * 1.2f).toInt32` = IL conv.r4/mul/conv.i4).
- Spot-checked AddBuff_DetermineBuffTimeToAdd (CIL dump-3omuuqog): potion-station x1.2f when table flag set, expert branch (out of scope, Classic), resistCold only for 46/47 (not in scope types): Lean matches.
- Out-of-scope inputs return `Except OutOfScope` (liveBuff, addBuffType, slotCount) rather than silently proceeding; replay counts outOfScope = 0.
- `(default : OriginalPlayerLiquidHealth.Health)` in `addBuff` only seeds fields that `addBuffChain` does not read (it reads buffType/buffTime, which are overridden); `AddContext.buffImmune` default `fun _ => false` is a caller-overridable default, and the replay supplies native values. Not a behaviour provider.
- Scope matches claim: 22 effect buffs, 20 potion items, Classic single-player local player.

## Notes
1. Scope is narrow by design: other buffs, expert scaling, mounts, multiplayer, equipment immunities, sound/dust/Main.rand draws in ItemCheck are not covered (declared).
2. Earlier builds r1..r8 used byte-copied fallback sources for two dataless-evicted pins; r9 was built from formal sources only and is byte-identical in output, which is the evidence build. Fine.
3. Native evidence is the shipped Mono 6.13 runtime on cloned private copies, both arm64 and x86_64 byte-identical.
