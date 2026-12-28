# OriginalWorldGenTerrain — report (Claude session, 2026-11-20)

Assigned by Root. The paths were vacant. Only these new paths were written:
`Lean4Terria/OriginalWorldGenTerrain.lean` and `.lake/original-world-gen-terrain/`, which is now
physically `.lake.nosync/…` (Root turned `.lake` into a symlink at 02:56). The module depends on the
pinned `OriginalWorldGenPlan` `53131eff…`.

## Transcription

The CIL comes from private copies (`harness/dumpsel-*`). The probes' own large-file copies use
`cp -c -p` clones, per Root's disk directive. Small files get byte copies, because `cp -c` hung for
20 minutes on a 99-byte config during Root's deduplication; the harness carries its own copy of that
`runtimeconfig.json`, hash `e901732d…`.

Transcribed in full, in CIL order:
* `WorldGen.TileRunner`, every branch (see the module header);
* `PlaceWall`, `SquareWallFrame`, and `Framing.WallFrame` (lookups as input);
* `CanBeClearedDuringGeneration`, `oceanDepths`/`oceanLevel`, `GetWorldSize`, and the Tile setters
  used;
* `TerrainPass.ApplyPass`, `GenerateWorldSurfaceOffset`, `FillColumn`, `RetargetColumn`,
  `RetargetSurfaceHistory`, and `SurfaceHistory`;
* `UnifiedRandom.Next(max)`, `Next(min, max)`, and `GetSampleForLargeRange`.

Facts established along the way, natively or from the CIL/metadata:
* **`WorldGen.beachDistance` is `static readonly` (InitOnly), value 380.** The Mono JIT folds it, so
  my early runner sessions that wrote it by reflection were invalid. The header recorded the written
  value while TileRunner kept using the value from its first JIT. Corpora
  `mono-arm64-zi1wsld8`/`z7brlzt5`/`quctl850`/`v614g1c6` are therefore superseded for the
  beach-band rule. They matched only because the liquid kind (`num3`) was rarely non-zero there. The
  final probe never writes it and records the constant.
* `WorldGen.Reset` stores `leftBeachEnd = rightBeachStart = 0`, then computes the real bounds
  (374/3853 for 4200 wide). It also clears the world-seed flags. Variant Terrain runs re-apply their
  flags after `Reset`, as a declared injection.
* `TileID.Sets.SaveSlopes` is filled only by `Sets.PostSetupContent` (Cecil field scan). Before it,
  the table is null.
* `TerrainPass.ApplyPass` reads `Lang.gen[0]` first, so the host fills `Lang.gen` with real
  `LocalizedText` objects; the text affects nothing.

## Native validation (shipped Mono 6.13, unmodified methods)

`harness/TerrainProbe.cs` runs inside a clone of `Terraria.bin.osx` via `capture_mono.py`, with
`sandbox-exec`, a private HOME, and installed-binary/real-save hashes unchanged. It uses the real
`Main.Initialize_TileAndNPCData1/2`, `Sets.PostSetupContent`, `Framing.Initialize` and
`WorldGen.Reset`. Contents of the final corpus (`harness/mono-arm64-gqfstrqv`; the x86_64 capture
`harness/mono-x86_64-yrgh1w8e`, byte-identical):

* **Tables** (`SET`/`WF`): the six tile-property tables and the WallFrame data.
* **480 direct `GenerateWorldSurfaceOffset` calls** under normal, drunk, remix and getGood flags,
  features 0‥6, comparing the result bits and the RNG state.
* **18 TileRunner sessions, 2,800 calls** with random parameters. Each call is drawn from type
  −2/−1/0‥717 (including frame-important cuttable tiles and stone types), random
  `addTile`/`speedX`/`speedY`/`noYChange`/`overRide`/`ignoreTileType`, and strengths up to 400 (the
  speed-up chain). The flag sets are plain, drunk, remix, getGood, notTheBees+dontStarve,
  drunk+tenth+remix and getGood+tenth. The worlds are 240×160 up to 1200×240 (liquid kinds 1/2/3
  outside the 380-tile beach band), with mud walls in both bands (`mudWall`) and walls 367/368.
  There is also a 300×700 jungle-biased world for the vertical rules, and 400 direct
  `Framing.WallFrame` calls with walls 21, the two large-frame kinds, and an out-of-range id. Every
  call compares its outcome, a whole-world FNV digest over all 9 Tile fields, and the RNG state.
  Initial worlds are regenerated from `UnifiedRandom(seed*31+5)` (digest checked), so they need no
  dump.
* **13 TerrainPass runs on 4200×1200**:
  * 3 ordinary seeds (42, 123456, −777);
  * drunk, remix, getGood, noSurface and surfaceIsInSpace;
  * two runs with declared beach bounds 380/3820, which exercise the non-beach clamp and the
    `RetargetSurfaceHistory` branch;
  * one noSurface seed with an integral rock line, and two seeds where the gap-20 rule fires. These
    seeds were chosen with `harness/SearchSeeds.lean` using the replay-verified module; the original
    recomputes everything.

  Each run compares the **whole tile array** (per-column RLE of all 9 fields, 4,200 columns), every
  `Main`/`GenVars` output, the progress value and the final RNG state.

Replay `build-r13/replay`: **58,087 checks, 0 mismatches on both arches** (about 40 s each).

A supplement (`harness/mono-arm64-qfj5c8r4` and `mono-x86_64-yygj1s_4`, byte-identical; probe part
`tenth`) adds 200 type −2 calls in the tenth-anniversary reset band on a 1200-wide getGood+tenth
world: **201/201** on both arches.

Preserved failures and their diagnoses:
* `oceanDepths` was inverted (`y > oceanLevel` returns false); fixed after `remix` call 150.
* A replay-driver index bug (`beachDistance` read from the wrong field) caused 7 panics.
* The `Lang.gen` / `Manifest` NREs.
* The `cp -c` hang.
* Driver edits that silently failed to apply (`build-r9`).
* The initial-world draw `walls[Next(7)]`.
* The readonly `beachDistance` above (diagnosed with a native world dump, `harness/mono-arm64-b4l3j5hm`,
  plus a traced build in `debug/`).
* A copy-on-write performance defect: the nested `while` loops copied the whole world on each write.
  The cell loops were restructured into ownership-passing recursion (`runnerCell`/`runnerRows`/
  `runnerColumns`). Same semantics, re-verified; replay time went from about 10 min to about 13 s.

## Negative controls

* `negatives-run1`, on the v2 corpus: 40 mutants, 30 detected, 10 survived. All 10 were coverage
  gaps, closed by the v3–v5 probe additions above.
* `negatives-run2`: 13 detected, 1 survived (`tr-tenth-reset-removed`; a 1200-wide getGood+tenth
  session was then added), and 26 builds failed. Those 26 failures were my builder rejecting outputs
  after `.lake` became a symlink, not real mutant build failures; the builder now resolves the task
  path.
* `negatives-run3`, on the final corpus: **39/40 detected, 0 build failures**. The one survivor,
  `tr-tenth-reset-removed`, never reached its band (getGood+tenth, liquid kind 1, centre columns
  above the surface, then a type −2 fill). The unchanged run3 binary for that mutant is **detected**
  on the supplement corpus at call 4 (`negatives-run3-tenth-supplement.log`).
* Final result: **40/40 mutants detected**. They cover every TileRunner branch group, `PlaceWall`,
  `WallFrame` and the Terrain pass. There are no equivalent or unreachable survivors.

## Not covered / boundaries

* `WorldGen.Reset`/`clearWorld` and every pass other than Terrain.
* `DungeonUtils` (dual-dungeon seeds): typed callees, not provided.
* `Framing.Initialize` itself: its lookups are an input with native values in the corpus.
* The localized progress message.
* Faults from out-of-range world indices are representable but were not exercised natively, because
  TileRunner clamps to `[1, max−1)`.

## leafkit/1 重新发布（2026-11-20 晚）

旧发布的 `lk verify` 判为 REJECT：`negatives-run3/*/replay` 等 107 个证据文件缺失（11-20 12:44 的清理删除了负控可执行文件，
清单见各目录的 `build-products.deleted-manifest.json`），重建控制组后 INCONCLUSIVE。本次按 leafkit/1 重新发布，正式源
`Lean4Terria/OriginalWorldGenTerrain.lean`（sha256 `16659416…`）与 `OriginalWorldGenPlan`（`53131eff…`）一字未改：

- **探针**：`Probe.cs` 把旧 `TerrainProbe.cs`（含 tenth 补充）原样包进 `Probe.Legacy`，每个 case 一次会话：
  `cases-main.ndjson`（`{"part":"all"}`）和 `cases-tenth.ndjson`（`{"part":"tenth"}`）。记录的 `out.lines` 就是旧文本语料逐行。
  `lk capture` 在 arm64 与 x86_64（Rosetta）各采 main 和 tenth，两个架构的语料逐字节相同。
- **回放**：`Replay.lean` 由旧 `harness/ReplayTerrain.lean` 改来：读 `.gz` 语料，逐行比较的逻辑不变；
  stdout 只有 `PASS records N, checks M`，进度与不一致走 stderr，首个不一致打印 `FIRST MISMATCH`。
  main 语料 **58,087 / 58,087**，tenth 补充 **201 / 201**，和旧发布的计数完全一致。
- **负控**：旧 40 个 `negatives.py` 变异原样转成 `negatives.json`（old/new），由 `lk negatives` 在新构建上重跑，
  每个变异在 main 和 tenth 两份语料上回放（任何一份不一致即检出）。旧发布里唯一的幸存者 `tr-tenth-reset-removed`
  现在由 tenth 语料检出，不再需要口头解释。
- **tier**：`float`（arm64 + x86_64，≥ 15 个负控，≥ 5 个类别，其中 float 类 ≥ 2）。
- `harness/` 里旧的 `mono-*` 主机副本、`dumpsel-*`、旧 `build-*`、`negatives-run1/2` 等为旧发布的证据或可重建产物，
  处置见 `DATA-ASSESSMENT.md`。

## 已知问题

- 重新发布过程中，第一批后台采集进程（`nohup` 启动的 5 个：Terrain main/tenth × 2 个架构和 Rain x86_64）在没有写出 `capture.json` 之前就消失了，原因不明
  （进程在、语料文件为空，随后全部不在；没有崩溃日志）。它们的残留目录没有语料，已按 `deleted-manifest.json` 清单删除；
  之后用受管的后台任务重新采集，所有采集的 `capture.json` 都是 exitCode 0、`input-integrity.json` 前后一致。
