# OriginalGnome — data assessment (LEAFKIT 6.5), 2026-11-20 22:22

## Usage
| when | `df -k /System/Volumes/Data` used / avail (KiB) | `du -sk .lake/original-gnome` |
|---|---|---|
| task start 22:12 | 426426688 / 520255152 | 853156 |
| before cleanup 22:21 | 430142320 / 516539524 | ~930000 (+2 captures, b1, n1, stage2/il) |
| after deletions | 429648856 / 517032988 | |
| after `lk gc` 22:22 | 429481332 / 517200512 | 80080 |

Freed by this cleanup (df avail, before cleanup -> after gc): 660988 KiB (~645 MiB). The volume is shared with other sessions
writing concurrently, so df is the upper-level truth but noisy: the manifests give the lower bounds
`deleted-manifest.json` apfsPrivateBytes 510279680 + gc privateBytesFreed 123375616 - gc archive 36121695.
(task start -> end: avail fell 3.05 GiB overall because other sessions wrote more than this leaf freed.)

## Kept (evidence)
RELEASE.json, source-sha256.json, leaf.json, INTERFACE.md, REPORT.md, COORDINATION.md, STATUS.md, Probe.cs, Patch.cs, Replay.lean,
gen_cases.py, cases.ndjson, negatives.json; captures/spawn-{arm64,x86_64}-*/ (corpus.ndjson.gz, capture.json, input-integrity.json,
logs, sources); builds/b1/{replay, receipt.json, link.rsp, linkcheck.json, build.log}; negatives/n1 (results.json, mutant sources,
logs, receipts); runs/; legacy/ (stage-1 legacy RELEASE/Replay/INTERFACE); legacy run dirs gnome-*/ and ai-*/ minus host copies
(native.json, scenarios.json, input-integrity.json, private.sb, IL listing); controls*/ results, mutant sources, logs, manifests;
all scripts (capture*.py, build_replay.py, run_controls.py, safeio.py, GnomeProbe.cs, GnomePatch.cs, GnomeAiProbe.cs);
ai-smoke*.json; stage2/il/ (AI_003_Fighters, FindFrame, ShouldTurnToStone IL).

## Deleted (rebuildable), listed with sha256 in deleted-manifest.json (128 files, 775277184 bytes nominal, 510279680 APFS-private)
- legacy .NET-host run dirs gnome-*/ ai-*/: *.dll / *.exe (APFS clones of the install, compiled probes, Cecil-patched Terraria.exe)
- captures/*/vanilla-Terraria.exe, Mono.Cecil.dll, Patch.dll (clones / compiled patch; hashes in capture.json)
- controls/Mutant*/build-products.tar.zst (legacy stage-1 mutant build products, superseded by negatives/n1)

## Archived (`lk gc`, gc/GC-20261120-222204.json + 1 chunk 36121695 bytes)
legacy build/ (static replay 101689024 bytes, lib/ir), builds/b1 src/ir/lib intermediates, negatives/n1 mutant executables.
Restore: `lk restore original-gnome`.

## Not touched
Shared Lake / .lake/build, other leaves, Steam install, real saves, leafkit/cache.
Question for Root: none.

# Stage 2 (session 2), 2026-11-20 23:55

## Usage
| when | `df -k /System/Volumes/Data` used / avail (KiB) | `du -sk .lake/original-gnome` |
|---|---|---|
| task start ~22:30 | 429828660 / 503221660 | 80088 |
| before cleanup 23:53 (after release + verify) | 420987368 / 521500108 | 675780 |
| after deletions | 421077308 / 521410168 | 438692 |
| after `lk gc` | 421064740 / 521422736 | 191012 |
| after the post-gc verify | 421112104 / 521375372 | 191012 |

Freed by this cleanup: df shows no net gain (avail 521500108 → 521422736 KiB, −77 MiB). Other sessions write to the same volume,
and the biggest deletions were APFS clones, which share their blocks. Lower bounds from the manifests:
- `lk gc`: privateBytesFreed 225132544 B, minus a new archive of 96808356 B, ≈ 122 MiB net (`gc/GC-20261120-235352.json`);
- `deleted-manifest.json` key `stage2-2026-11-20`: 39 files, 243117917 B nominal. Most of that is 9 `vanilla-Terraria.exe`
  APFS clones of the install, which free ≈ 0; the rest are compiled Patch.dll / Mono.Cecil.dll copies and scratch dev corpora.

Over the whole task, avail rose by 18.2 GiB because other sessions freed space; this leaf grew by 108 MiB (80088 → 191012 KiB).

## Kept (evidence)
- RELEASE.json, source-sha256.json, leaf.json (with pins), INTERFACE/REPORT/STATUS/COORDINATION, CHECKPOINT-stage2*.md.
- Probe.cs, Patch.cs, Replay.lean, gen_cases*.py, cases*.ndjson, negatives.json.
- `captures/ai-{arm64,x86_64}-2026112023{3615,4144}` (pinned).
- Superseded ai/aidev captures: corpus, logs and sources only.
- `builds/b3/replay` with its receipt and linkcheck.
- `negatives/n2` (2 survivors, superseded) and `negatives/n3` (39/39): results, mutant sources and logs.
- `stage2/`: IL, ilreach.py, show.py, AI-CORPUS.md, PROBE-NOTES.md, xnb tool and npc-624.json, the n2 draft.
- verify logs, capture logs.

## Deleted (rebuildable, listed with sha256 in `deleted-manifest.json` → `stage2-2026-11-20`)
- From every stage-2 capture dir: vanilla-Terraria.exe (APFS clone), Mono.Cecil.dll, Patch.dll, Patch.runtimeconfig.json,
  dotnet-home, mono-home.
- Scratch: the dev corpora `dev*.ndjson` and the `ai_replay.lean` draft.

## Archived (`lk gc`, `gc/GC-20261120-235352.json` + 1 chunk 96808356 B)
- b3 intermediates (src/ir/lib).
- n2/n3 mutant executables and build products.
- Restore: `lk restore original-gnome`.

## Not touched
Shared Lake, `.lake/build`, other leaves, the Steam install, real saves.
