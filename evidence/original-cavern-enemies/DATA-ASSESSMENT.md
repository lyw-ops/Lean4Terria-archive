# DATA-ASSESSMENT — original-cavern-enemies (stage 2 task, 2026-11-20 22:12 → 23:14)

## Numbers (LEAFKIT 6.5)
| | before (22:12) | after (23:14) |
|---|---|---|
| `df -k /System/Volumes/Data` avail | 519,062,700 KB | 522,579,864 KB |
| `du -sk` this leaf | 5,369,560 KB (5.12 GiB) | 4,344,156 KB (4.14 GiB) |

- **Actually freed by the cleanup step (df, taken right before / after `cleanup.py --apply`, 22:56 → 22:57)**: avail
  521,178,804 → 523,027,872 KB = **+1,849,068 KB (≈ 1.76 GiB)**; manifest apparent size 1,890,116,271 bytes (852 files), so almost nothing
  was an APFS clone. The 23:14 figure above is larger because other sessions were deleting at the same time (load average 300+);
  it is not attributable to this task.
- The leaf also **gained** this task: `negatives/n1` 290,392 KB (83 shared-link mutant programs, 3.4 MB each + sources/logs),
  `builds/b1` 73,420 KB (`lib/ir/src` rebuildable, `replay` 3.4 MB kept), `capture-gtegmpz8` (focus corpus native.json) 158,788 KB, `natural-input/` 3.6 MB.
  So the net leaf change is smaller than the freed amount.
- Remaining: 4,344,156 KB in the leaf; 1,178,340 KB of it is `controls/bat-first/*/build-products.tar.zst` (35 archives made earlier,
  already packed), `capture-*` corpora (`native.json`, 9 referenced ones are the evidence), `dump*/` IL dumps (~160 MB).

## Kept (evidence)
RELEASE.json (leafkit/1, sha256 2e313b9a…), source-sha256.json, INTERFACE.md, REPORT.md, leaf.json, negatives.json, `release-history/`
(stage-1 legacy RELEASE + source hashes), the 9 referenced corpora `capture-{2x5zce8o,g0w7cfdn,iqmethh0,0xwqjwxz,6s24x0bx,s1mhfl0u,
m8idl6dd,z2_bf7sh,gtegmpz8}/native.json` + `input-integrity.json` + `capture.json` + `source/` probe copies, `natural-input/` (Main A's
world and recording, copied from `original-player-death-client/run-night_zombie_contact-5uufioe9`, same sha256), all logs, receipts,
`link.rsp`, `build.log`, IL dumps and reach files, probes, scripts, `controls/*` results/mutant sources/archives,
`negatives/n1/*/{mutant,*.log,build/replay,build/receipt.json}`, `builds/b1/{replay,receipt.json,link.rsp,linkcheck.json}`.

## Deleted (rebuildable) — `deleted-manifest.json` (path, bytes, sha256, rule for every file), written before deleting
- old-builder products of `build-g1/g2/g3`, `build-r2`, `build-release` (exe, ir, lib, src; receipts/logs kept): rebuild `build.py` + `frozen-src`;
- legacy negative-control build products `controls/*/*/build/**` except receipts/logs (rebuild `negatives.py` or `lk rebuild-control`);
- duplicate host copies in `capture-*/` (Terraria.exe, FNA.dll and the other install DLLs, `UndergroundProbe.dll`, `*.runtimeconfig.json`): byte
  copies of install files whose hashes are in `input-integrity.json`, and the probe dll is compiled from the kept `source/`;
- my two trial focus captures `capture-_rchq0cy` (12 cases) and `capture-yiwg5kpy` (16 cases): superseded by `capture-gtegmpz8`.

## Not done / for Root
- **`lk gc` was refused** (`gc refused: verify says INCOMPLETE`): it only runs after ACCEPT*. When the tier question is settled, run
  `lk gc .lake/original-cavern-enemies --dry-run && lk gc .lake/original-cavern-enemies` (candidates: `negatives/n1/*/build` programs 290 MB,
  `builds/b1/{src,ir,lib}` 70 MB).
- 17 unreferenced earlier `capture-*` directories (early probe iterations, ≈ 14 MB in total) are kept: not produced by this task, evidence of the
  failure history in REPORT.md.
- `build-*.log`, `cap-*-try*.log` and the other failure-history logs are kept on purpose.
- `controls/bat-first/*/build-products.tar.zst` (1.1 GB) was packed earlier by someone else; unrelated to this task's output, left alone.

---

# DATA-ASSESSMENT — arm64 evidence task (2026-11-20 23:17 → 2026-11-21 01:35)

Task: port the two probes to leafkit's Mono 6.13 host, capture on arm64 and x86_64, replay, re-release, verify, gc.
Result: `lk verify` = **ACCEPT-WITH-NOTES** (tier float met: 83 controls, arches arm64 + x86_64; only note = scan Float64 ×6); `lk gc` ran, verify after gc still ACCEPT-WITH-NOTES.

## 1. Numbers
| | before (23:17) | after (01:35) |
|---|---|---|
| `df -k /System/Volumes/Data` avail | 522,067,400 KB | 523,593,404 KB |
| `du -sk` this leaf | 4,344,156 KB (4.14 GiB) | ≈ 9,175,000 KB (8.75 GiB) |

- The leaf **grew by ≈ 4.8 GiB**: `captures/` holds 18 new Mono corpora (`native.json`, 5,116,380 KB, 9 corpora × 2 architectures, 5.0 GB apparent). They are new evidence (the arm64 capture is the whole point), not cache.
- df avail still rose (+1.5 GB) because other sessions were deleting at the same time (load 100–230): not attributable to this task. Both numbers above are df/du as measured, not derived.
- **Actually freed by this task's cleanup** (`lk gc`, its manifest `gc/GC-20261121-012749.json`): `privateBytesFreed` 289,513,472 B (≈ 276 MiB, lower bound, APFS-private bytes); `freedBytesStatvfs` 180,547,584 B (≈ 172 MiB, net of the 96 MiB archive it wrote, volume-wide so noisy); `sharedOrLinkedBytesNotFreed` 70,706,107 B (hardlinked build intermediates). df before/after gc: 523,370,968 → 523,555,368 KB (+184,400 KB). The 33 MB duplicate trial capture deleted afterwards freed +32 MB (df 523,561,220 → 523,593,404 KB).
- The gc candidate size was 360,219,579 B (as predicted ≈ 360 MB); about 72 MB of it is hardlinked and does not return.

## 2. Kept (evidence)
- RELEASE.json (re-written 01:16, 27 replays, 83/83), source-sha256.json, leaf.json (pins to the 18 Mono captures + 9 legacy replays), INTERFACE/REPORT (unchanged).
- `captures/{bat,granite}-*-{arm64,x86_64}-*/`: `native.json`, `capture.json`, `input-integrity.json`, `native.log`, `Probe.cs`, `MonoCompat.cs`, sandbox profile, compile log (the cloned host is removed by the harness).
- The 9 legacy `capture-*/native.json` (.NET 8 x86_64): kept as extra replays and as the byte-for-byte reference.
- `mono/{EnemyProbeMono,GraniteProbeMono,MonoCompat}.cs`, `port_probe.py`, `capture_mono.py`, `compare_corpora.py`, `compare_all.sh`, `run_all_captures.sh`, `update_leaf_json.py`, `runs-arm/*.log` (capture, comparison, replay, linkcheck, release, verify, gc logs), `gc/GC-20261121-012749.{json,tar chunk}`.

## 3. Deleted (rebuildable) — manifests `gc/GC-20261121-012749.json` and `deleted-manifest-arm64-task.json`
- `lk gc`: 83 mutant executables (`negatives/n1/*/build/replay`, 288,822,896 B) and the build intermediates of `builds/b1` (`src/ir/lib`, 125 files, 71,396,683 B), packed into one archive and read back first; `lk restore` / `lk rebuild-control` bring them back.
- `captures/bat-mixed-x86_64-20261120-232434` (duplicate successful trial, same corpus sha256 as the pinned one, 9 files, 32,949,920 B) and three failed trial dirs of the port debugging (host not found / raw double / unflushed writer buffer, no usable corpus). Rebuild: `python3 -I capture_mono.py bat-mixed x86_64`.

## 4. Not done / for Root (decision needed, nothing was touched)
- **≈ 4.4 GB of byte-identical duplicate corpora.** Seven legacy `.NET 8` corpora (≈ 2.44 GB) equal the Mono x86_64 ones byte for byte, and seven Mono x86_64 corpora (≈ 2.0 GB) equal their arm64 twins byte for byte (only granite mixed/flight differ, 7 NaN-sign values each). Replacing the duplicates by APFS clones (`cp -c`, content and sha256 unchanged) would free ≈ 4.4 GB without deleting any evidence, but it rewrites bound files, so it is left to Root. (Compressing them is not an option as long as the Lean drivers read plain `native.json`.)
- `controls/bat-first/*/build-products.tar.zst` (1.1 GB) and the 17 early `capture-*` dirs (≈ 14 MB): not this task's, left alone (see the section above).
- Negatives were **not** re-run on the new corpora (`lk negatives . n2` ≈ 55 min under load, and the new x86_64 corpora are byte-identical to the ones n1 ran on). `g-detour-800` was run directly against the new focus corpora: **22 mismatches on arm64 and 22 on x86_64**, i.e. still detected on both.
- `lk linkcheck` was not re-run on the 18 new corpora (release accepts the existing 9-run linkcheck: same object files, shared vs static link, `identical`); the shared and static programs differ only in linkage.

## 5. Dedupe by APFS clone (Root's go-ahead 2026-11-21 01:40)
`dedupe_corpora.py --apply`: 9 sha256 groups, 14 duplicate `native.json` files (capture-* legacy and captures/*-x86_64 copies) replaced by `cp -c` clones of the keeper (arm64 corpus, or the legacy one where arm64 differs); sha256 and size checked on every tmp before the atomic `mv`; list in `dedupe-manifest.json` (path, bytes, sha256, cloneOf). No file content changed.
- df avail 524,270,372 → 528,833,832 KB = **+4,563,460 KB (≈ 4.35 GiB) actually freed** (taken immediately before/after; `runs-arm/df-{before,after}-dedupe.txt`). `du` of the leaf is unchanged (9,174,876 KB) because du counts clones in full.
- `lk verify --read-only` afterwards: ACCEPT-WITH-NOTES, tier float met, 906 hashes ok (`runs-arm/lk-verify-6.log`).
- Caveat: these files now share blocks; deleting one copy later frees nothing until all clones of that corpus are gone.
