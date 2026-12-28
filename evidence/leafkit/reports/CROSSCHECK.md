# leafkit verify vs. manual Root review (2026-11-20)

| leaf | REVIEW.md (subagent, manual) | leafkit verify | runtime |
|---|---|---|---|
| merchant-shop | ACCEPT-WITH-NOTES; replay 9 sections all equal; 43/43 controls re-run detected; Float only worldSurface/rockLayer; heapsort depth-0 silent fallback; 2 dataless + wrong buy capture in manifest | ACCEPT-WITH-NOTES; 107 hashes ok (manifest now binds buy-2_rmwvdj: the provenance defect was fixed after the review); replay 9 sections equal; `--all-negatives` 45/45 re-run still DETECTED (2 heap-sort mutants added after the fix); Float64 4 (worldSurface/rockLayer), partial 2 (introSort/heapSort, where the reviewer's depth-0 note was) | 24 s |
| bow-use | ACCEPT-WITH-NOTES; 0 hash mismatches, ReplayBowUse.lean/safeio.py dataless; replay PASS both arches 55826 checks; 23/23 controls; Float only atan2 | ACCEPT-WITH-NOTES; 85 hashes ok (the two dataless files were materialised by brctl; first run reported them as dataless notes); both replays print the identical PASS line; 3 sampled controls DETECTED with matching exe hashes; Float64 1 (the atan2 line) | 1 s (42 s with dataless waits) |
| healing-potions | ACCEPT-WITH-NOTES; hashes match; replay PASS 467 scenarios; 25/26 detected, Mutant19 equivalent (re-run passes); no Float | ACCEPT-WITH-NOTES; 32 hashes ok (adapter binds replay/probe/patch/scenarios hashes); replay PASS same lines; Mutant19 re-run SURVIVED (declared equivalent), 3 sampled DETECTED; scan 0 hard, no Float | 3 s |

Same verdicts and same substantive findings. What verify does NOT do (still for a human/subagent, now only on the
flagged lines): judge whether a survivor is truly equivalent, read IL against the Lean, and decide whether a scan
note (Float, partial, catch-all) is a fidelity bug. Reports: `reports/<leaf>/VERIFY.md` + `verify.json`.
`original-potion-buffs` (no REVIEW.md, no adapter yet) reports INCOMPLETE: hashes/scan only until
`legacy/original-potion-buffs.json` names its replay and controls.

## Round 2 (2026-11-20 11:00): the five legacy leaves, with adapters (`legacy/*.json`)

| leaf | REVIEW.md | leafkit verify now | time |
|---|---|---|---|
| town-npc-spawn | AWN; 390295 equal; 64/65, survivor equivalent re-run survives; SHA256SUMS `replay.log` vs `replay 2.log` | AWN; same replay line; 64/65, survivor SURVIVED + 3 DETECTED re-run; SUMS entry flagged as missing file; `homeless-lookup-ignores-timeout` listed as timeout-only detection | 45 s |
| homeless-npc | AWN; 4 families equal; 41/43, equivalent announcement-range, hole boundary-town-spawn-timeout | AWN; same; early mutants run with the 6-arg driver, later with 8 (argsList alternatives); **plus** HomelessProbe.cs no longer matches source-sha256.json (edited 10:59 today: the leaf is being extended, new hspawn4 captures) | 5 s |
| wiring-switches | AWN; 17/17 presses; 15/15 (rebuilt in scratch); no-dedup-counts timeout only | AWN; identical; 3 mutants rebuilt in scratch from controls-r4 mirrors, DETECTED; no-dedup-counts listed under "detected only by timeout" | 35 s |
| mining-tools | AWN; 4544 + 680 equal; single-hitobject equivalent, sort-no-buffer-clear untestable hole | AWN; identical; both survivors rebuilt from mirrors and still survive; hole listed separately | 87 s |
| accessory-movement | AWN; 3 corpora 0 failures; 33/38, 2 equivalent (wallslide exhaustive), 3 holes | **REJECT** only because `Lean4Terria/OriginalAccessoryMovement.lean` (and ReplayTraj.lean) changed at 10:58 today, after the review (refreshDoubleJumps now ORs flags; StepConveyorBelt round trip). Everything else matches: replays 0 failures, 33 DETECTED, wallslide-epsilon proved by the adapter's exhaustive check (33554432 values, 0 differences), 3 holes, OutOfScope refusals surfaced (50/44/... per corpus) | 27 s |

AWN = ACCEPT-WITH-NOTES. The accessory REJECT is correct behaviour: the released leaf no longer describes the
working tree; it needs a re-release (rebuild, replay, negatives) by whoever owns the edit.

## Round 3 (2026-11-20 15:4x, after gc / evidence rule fix: `x/y` counts only when x != y)
| leaf | verdict now | earlier | why |
|---|---|---|---|
| wiring-switches (--all-negatives) | AWN | AWN | 15/15 reruns SAME after gc |
| merchant-shop | AWN | AWN | 3 sampled DETECTED unrebuildable: executables deleted by the 12:44 cleanup |
| town-npc-spawn | AWN | AWN | unchanged (replay.log name defect) |
| mining-tools | AWN | AWN | unchanged |
| healing-potions | AWN | AWN | Mutant19 (survivor) executable gone; adapter has no driver to rebuild |
| homeless-npc | REJECT | AWN | formal source edited since its release (leaf being extended: 66 results vs 43 claimed) |
| accessory-movement | REJECT | REJECT | formal source edited 10:58, as before |
| bow-use | REJECT | AWN | re-released 11:22 in a new RELEASE layout, and the formal source changed again after that; adapter keys stale |
