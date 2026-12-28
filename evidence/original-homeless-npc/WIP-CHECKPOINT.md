# OriginalHomelessNpc — leafkit/1 conversion checkpoint (2026-11-20 ~23:00, Sonnet session town-ai-homeless)

Goal: re-publish as leafkit/1 (legacy captures ran on .NET 8 + DispatchProxy, verified under the legacy adapter, REJECT after the iCloud move).
Decision: recapture on the leafkit Mono host (a legacy-adapter fix needs the shared adapter file, which this task may not edit).

## Done (files in this dir)
- `gen_cases.py` → `cases.ndjson` (3843 scenarios from the six legacy scenario files; `family` tag; worldSurface as f64 bits).
- `Probe.cs` (ported from HomelessProbe.cs modes hspawn/hunspawn; `dbg` field = exception text, optional, Lean ignores it) and
  `Patch.cs` (Cecil: skips the 3 town-NPC profile ctors that call Assets.Request, and RemadeChatMonitor.NewTextMultiline; UI/asset only;
  must be listed in REPORT as the replaced side effects). Smoke test: 30/30 spawn rows equal to the legacy native.json incl. rng, room, birth.
- `compare_legacy.py CORPUS` — new corpus vs legacy rows per family (all fields; `failure` prefix-compared; `dbg` ignored). RUN IT on the full arm64 corpus.
- `Replay.lean` (leafkit driver; reads corpus + `town-survey.json`; PASS line counts only), `leaf.json` (tier float, replay args corpus + survey),
  `negatives.json` (68 mutants: 66 legacy controls + float-surface-strict + float-bottom-le; all `old` texts occur once in the formal source;
  legacy survivors announcement-range, housed-new-npc-not-homeless = equivalent; housed-new-npc-category-zero, housed-event-ignored = holes — copy their
  reasons from make_release.py EQUIV into leaf.json equivalent/holes once results are known).
- `make_negatives.py` regenerates negatives.json.

## Running / pending
- `lk capture . main --arch both` was started 22:17 (arm64 first, ~40 min under load because other sessions share the CPU; x86_64 under Rosetta follows).
  If capture.json is missing in captures/main-*: the run did not finish; rerun `../leafkit/leafkit capture . main --arch both` (nohup, in background).
  Delete captures/smoke-arm64-* (4 smoke runs, my scratch) after the real captures exist — list them in deleted-manifest.json.
- Then: `python3 compare_legacy.py captures/main-arm64-*/corpus.ndjson.gz` (expect all equal) →
  `lk build . b1` → `lk replay . b1` (fix Replay.lean compile errors if any; I have NOT compiled it yet) → `lk negatives . n1 -j 2` →
  declare survivors → write REPORT.md (include the Patch.cs side-effect replacements, and that Mono replaced .NET 8) → `lk release . --build b1 --negatives n1` → `lk verify .` (ACCEPT*).
- Legacy artefacts (controls*, build-replay*, hspawn-*, failed-captures, superseded) are evidence of the old release: keep until Root OKs deletion; they are the bulk of the 4.7 GB.
- Then 6.5: DATA-ASSESSMENT.md, deleted-manifest.json, `lk gc`, report four items. Baseline at task start: df used 428399916 KiB, free 518281924 KiB; du: homeless 4789440 KiB, town-npc-ai 851732 KiB.

## DONE 2026-11-21 00:15 (session session-redacted…, takeover)
Released leafkit/1; lk verify ACCEPT-WITH-NOTES. See REPORT.md, DATA-ASSESSMENT.md, notes homeless-npc-RELEASED.md.
