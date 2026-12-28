# leafkit verify: .lake/original-bow-use — **REJECT**

format legacy+adapter, 2026-11-20T16:14:57, 1 s

1. Hashes: 106 checked (dependency/MISMATCH 1, dependency/ok 44, evidence/MISMATCH 5, evidence/missing 10, evidence/ok 43, formal/MISMATCH 1, formal/ok 1, toolchain/ok 1); 485 unbound values; manifests RELEASE.json, .lake/original-bow-use/builds/b07/receipt.json.
   - missing [evidence] .lake/original-bow-use/original-bow-arrow-audio/builds/rel-bow/receipt.json (RELEASE.json.boundBuilds.rel-bow.receiptSha256)
   - missing [evidence] .lake/original-bow-use/original-bow-arrow-audio/builds/rel-audio/receipt.json (RELEASE.json.boundBuilds.rel-audio.receiptSha256)
   - MISMATCH [evidence] .lake/original-bow-use/REPORT.md (RELEASE.json.audioDocuments.REPORT.md)
   - MISMATCH [evidence] .lake/original-bow-use/FAILURES.md (RELEASE.json.audioDocuments.FAILURES.md)
   - missing [evidence] .lake/original-bow-use/COORDINATION.md (RELEASE.json.audioDocuments.COORDINATION.md)
   - missing [evidence] .lake/original-bow-use/AudioProbe.cs (RELEASE.json.evidenceFiles.AudioProbe.cs)
   - missing [evidence] .lake/original-bow-use/AudioPatch.cs (RELEASE.json.evidenceFiles.AudioPatch.cs)
   - missing [evidence] .lake/original-bow-use/capture_audio.py (RELEASE.json.evidenceFiles.capture_audio.py)
2. Replay: arm64 PASS (PASS 27 cases, 2674 ItemCheck frames, 78 shots, 4 blocked starts, 2765 raw samples, 144 end-to-end projectile ); x86_64 PASS (PASS 27 cases, 2674 ItemCheck frames, 78 shots, 4 blocked starts, 2765 raw samples, 144 end-to-end projectile )
3. Controls: 23 mutants {'DETECTED': 23}; re-ran 3: per-frame-roll-missing DETECTED->DETECTED, release-not-required DETECTED->DETECTED, ammo-cost-75-as-5 DETECTED->DETECTED
4. Scan: 0 hard hits; notes none; allowlisted 1

## Reject
- formal source changed: Lean4Terria/OriginalBowUse.lean

## Defects
- evidence hash mismatch: .lake/original-bow-use/REPORT.md (RELEASE.json.audioDocuments.REPORT.md)
- evidence hash mismatch: .lake/original-bow-use/FAILURES.md (RELEASE.json.audioDocuments.FAILURES.md)
- evidence hash mismatch: .lake/original-bow-use/safeio.py (RELEASE.json.evidenceFiles.safeio.py)
- evidence hash mismatch: .lake/original-bow-use/private_build.py (RELEASE.json.evidenceFiles.private_build.py)
- evidence hash mismatch: .lake/original-bow-use/controls.py (RELEASE.json.evidenceFiles.controls.py)
- adapter replay arm64: expectRelease `runs.arm64.stdoutTail` is not in RELEASE.json (re-released in a new layout? update leafkit/legacy/<leaf>.json or rerun `leafkit adapt --force`)
- adapter replay x86_64: expectRelease `runs.x86_64.stdoutTail` is not in RELEASE.json (re-released in a new layout? update leafkit/legacy/<leaf>.json or rerun `leafkit adapt --force`)

## Notes
- 10 legacy hash key(s) not mappable to a file (add 'bind' to the adapter): RELEASE.json.boundBuilds.rel-bow.receiptSha256, RELEASE.json.boundBuilds.rel-audio.receiptSha256, RELEASE.json.audioDocuments.COORDINATION.md, RELEASE.json.evidenceFiles.AudioProbe.cs
- 1 dependency file(s) changed since release (re-verify on integration): Lean4Terria/OriginalPlayerArrows.lean
- replay arm64: no claimed output to compare with (rc only)
- replay arm64 reports refusals/skips: skip-empty-ammo-slot: 32 frames
- replay x86_64: no claimed output to compare with (rc only)
- replay x86_64 reports refusals/skips: skip-empty-ammo-slot: 32 frames
