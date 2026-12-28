# Root review: OriginalPlayerArrows (leaf G03)  -- verdict: ACCEPT-WITH-NOTES

## 1. Hashes (hashcheck.txt)
- 83 + 105 checks, 0 mismatches: receipt, executable b6a704a7..., link.rsp 3e19d388..., repo Lean4Terria/OriginalPlayerArrows.lean == 81105bb4... (also == build-src copy), all 34 units' source/original/olean/c/object, formal olean/c/object, lean toolchain, INTERFACE/REPORT/FAILURES, 7 evidence files.

## 2. Replay (not re-running Mono)
`HOME=root-review/home builds/b09/replay mono-<arch>/native.json root-review/<cap>/summary.json`
- arm64 (6y__ycee) and x86_64 (c9n8x8sf): native.json both sha d1500d90... (identical corpora). Both: PASS 39 cases, 39 launches, 1648 ticks, 14 NPC hits, 7 loot, 1183 dust, 7265 samples, 115006 field checks. Summaries identical. 0 mismatches.

## 3. Negative controls (controls/r2, mutants.txt, mutant-rerun.txt)
- 23/23 DETECTED, 0 survived, 0 build-failed; moduleSha == released source; all 23 mutant source and exe hashes match results.json and differ from base.
- Reran 4 mutants against the corpus: expiry-before-hit, crit-strict-less, world-edge-inclusive, oldest-takes-last-tie -> all rc=1 with divergence (e.g. outside-left tick 4 position, slot-full-tie slot 871 vs 412).
- No survivors to judge. r1 had 1 survivor (expiry-before-hit); fixed by adding case expiry-on-hit-tick and recapturing (documented in FAILURES.md); r2 detects it. No "equivalent" relabels claimed. Spot-diffed mutants (world-edge, slime-dust-floor ceil->floor, recovery-wooden-arrow): real semantic changes.

## 4. Source scan (345 lines)
- No sorry/axiom/opaque/unsafe/partial/extern/implemented_by/native_decide/default providers. Float32 used for float32 fields (knockback, rotation, luck, inverseSpeed); positions via truncF32/single.
- Notes:
  a) Slime hit-dust count uses double `Float` (ceil(damage/lifeMax*100)) -- original NPC.HitEffect arithmetic is double, and the corpus pins ceil (slime-dust-floor mutant detected), but the NPC.HitEffect IL is not in il/ (il/ only has Projectile/NPCLoot dumps), so that branch is evidenced by native only, for green/blue slime only. Cannot be spot-checked against IL in the leaf dir.
  b) Spot-checked the tricky "hit and expiry same tick" order: step does Damage (hit), then timeLeft-1==0 kill, then penetrate==0 kill; mutant swapping order is detected by expiry-on-hit-tick. Consistent with Projectile.Update ordering claim.
  c) Scope is honest: notCovered lists liquids, slopes/half, accessories, MP, non-slime NPC loot. "No arrow recovery in 1.4.5.8" rests on IL (Kill/Kill_ExplodeTiles dumps) + 0 native items; recoveryRequests is a constant empty array (justified, mutant recovery-wooden-arrow detected).
  d) Replay-only OriginalCombat.Loot is a driver dependency, not part of module; fine.
