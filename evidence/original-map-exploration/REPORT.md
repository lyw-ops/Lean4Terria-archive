# OriginalMapExploration — report (Claude session, 2026-11-19)

Assigned by Root (leaf queue §2 row 12). The paths were vacant. Only these new paths were written:
`Lean4Terria/OriginalMapExploration.lean` and `.lake/original-map-exploration/`.

## Transcription

The CIL comes from physical private copies of `Terraria.exe` `d52c7ea7…`, in `harness/dumpsel-*/il`
(sandboxed, with installed-binary and real-save hashes unchanged). Covered: `MapTile` (all bit
accessors, `Create`, `WithLight`, `Equals`, `Clear`), `WorldMap` (`.ctor`, indexer, `SetTile`,
`Update`, `UpdateLighting`, `IsRevealed`, `QueueUpdate` ×2, `UpdateType` ×2, `ConsumeUpdate`, `Clear`),
`MapHelper.CreateMapTile`, `GetTileType`, `GetWallType`, `GetBackgroundType`, `CalcSkyGradient`,
`IsBackground`, `GetMapTileXnaColor`, `MapColor`, `WorldGen.paintColor`, `WorldSections.TileLoaded`/
`SectionLoaded`, `Netplay.GetSectionX/Y`, `Utils.Clamp<float>`, `Main.UnderworldLayer` and the `Tile`
bit accessors.

`GetTileBaseOption` (1,915 IL lines) is a typed callee. Its dispatch was parsed and gives 62 special
tile types; every other type takes `IL_0ecf` (option 0). `MapHelper.Initialize` (12,154 IL lines of
colour constants) is a typed `Lookups` input that Main must supply. The native values are in the
corpus.

## Native validation (shipped Mono 6.13, unmodified methods)

`harness/MapProbe.cs` runs inside a physical copy of `Terraria.bin.osx` (both slices) via
`harness/capture_mono.py`, using the sandbox and integrity guards copied from the lighting leaves.
It uses reflection on an unmodified `Terraria.exe`, with the real `MapHelper.Initialize` and real
`WorldMap`/`MapHelper` methods. Fixtures are declared in the corpus (`P`/`E`/`K` lines). The 120×260
world has sky, dirt, rock and underworld rows plus these regions: air, dirt with a grass top, stone,
dirt walls, wall 27/21/90/168/241/366/367 cells, water/lava/honey/shimmer at several amounts
(including the 32/33 threshold), painted tiles and walls (paint 3/5/7/29/30), fullbright and
invisible tiles and walls, platform 19 (frameY 864 and 0), cobweb 51/697 parity, torch 4, chests 21,
tile 184 → 627, tile 160, wall 350 under the debug flag, snow blocks, and null tiles.

Phases, with one map carried throughout:

* A: reveal 2,400 cells with `UpdateLighting`, then colours.
* B: revisit with other, zero and the same light; `IsRevealed`.
* C: double queueing, world edits (dig, repaint, fill a null), `UpdateType` with a section unloaded
  and then loaded, and `ConsumeUpdate`.
* D: unconditional `Update`, plus `CreateMapTile` with background options.
* E: remix, generating world, snow scan versus `sceneArea`, snowiness 0/1/2/−1/NaN/0.333,
  fractional worldSurface/rockLayer, the debug unbreakable wall, and **two native
  IndexOutOfRange faults** (the snow scan reading `Main.Map[−6, …]` / `[−16, …]`).
* F, G, H: added after negatives exposed coverage gaps. They cover same-light rewrites against the
  changed and queued bits, `SetTile` of a crafted queued-but-unrevealed tile, kept background types
  across an env change, torch and chest frames, painted grass and fullbright paint-29/30 colours,
  zero-light `UpdateLighting` after a world edit, and fullbright tiles or walls that fall through to
  an underground background.

The tables, the `paintColor(0..40)` values and a `GetTileBaseOption` sweep (3 frames × 754 types)
are recorded too.

Final captures: `harness/mono-arm64-b60skg2u` and `harness/mono-x86_64-1drrmi23`, byte-identical.
Replay (`build-r5/replay`, frozen closure): **11,520 ops, 0 mismatches**. Each comparison is exact:
the op result, the touched map tile (`Type`, `Light`, raw `_extraData` including the queued and
changed bits), 5,280 `GetMapTileXnaColor` values and 8 whole-map FNV digests. Also: 2/2 native
faults matched, all 41 `paintColor` values matched, the default-option sweep is 2,076/2,076 zero for
every non-special type, and 26 native base-option samples were consumed through the provider.
Earlier captures (`mono-arm64-4lrh27u8`, `m32ny0i5`, `5ew27s3m`, x86 `2mlmxd9r`, `t1e78z7_`,
`ib9r0cyr`) also replay with 0 mismatches. Their logs are kept as `harness/*.replay-*.log`.

Preserved first failures:
* `mono-arm64-bg4qv_d7`: the probe used the wrong `GetMapTileXnaColor` signature (MissingMethod).
* `mono-arm64-mupgn6n9`: still the wrong signature (it is `(MapTile, int, int)`).
* The first `Sections(true)` crash (array of 2): an aborted probe run with no capture directory
  kept beyond its log.
* `build-r1/r2/r3`: driver syntax and name errors.

## Negative controls (compiled mutants of the formal source)

* `negatives-run1`: 40 mutants on the phase A–E corpus. 29 detected, 11 SURVIVED.
* `negatives-run2`: the same binaries on the corpus with F. 31/40.
* `negatives-run3`: all 40 rebuilt against the driver with `SetTile`, on the corpus with G. 36/40.
* `negatives-run4`: the run3 binaries on the final corpus with H. **37/40 detected, 0 build
  failures.**

The 3 final survivors, relabelled after Root review (`root-review/REVIEW.md` §3). The released
wording, which called all three equivalent, is kept in `versions/REPORT.md.release`.

* `tile-torch-default-option`: **provider-dependent, not semantics-preserving.** The mutant removes
  tile 4 from `specialBaseOptionTypes`, so torches take the built-in option 0 instead of calling
  the `tileBaseOption` provider. Native GetTileBaseOption case 4 stores 1 when `frameX < 66` and
  then unconditionally stores 0 (`IL_04da`/`IL_04de`), so output is unchanged **only if** the
  provider faithfully returns 0 for torches. A provider that returned the dead-store value 1 would
  diverge.
* `wall-21-color-kept`: **unreachable under the shipped tables, not semantics-preserving.** The
  shipped `wallLookup[21]` (and 88‥93) is 0. Those walls fall through to the background, which
  resets colour, so the forced colour 0 is unobservable. With a table where `wallLookup[21] ≠ 0`,
  the mutant would keep paint colour that the original drops. Walls 168 and 241 do exercise this
  branch.
* `color-light-255-shortcut-removed`: truly equivalent. `x * (255f/255f)` = `x * 1f` is exact,
  followed by `conv.u1`.

## Not covered / boundaries

* The `GetTileBaseOption` bodies and `WorldGen.GetTreeType` (tile 5) are callees. Main still needs
  their providers.
* `MapHelper.Initialize` tables are data input. Main must load or ship them; the native values are
  in the corpus.
* Partial native state after a fault (`UpdateType` clears the queued bit before a later fault) is
  not representable in `Except`. The 2 natively exercised faults come from
  `Update`/`UpdateLighting`, which have no prior writes.
* Map rendering, file load/save, `UnlockMapSection`/`ClearEdges`, the frame drivers that walk the
  queue, `Main.updateMap` from the lighting engine, and multiplayer.

## Post-release wording change (2026-11-19, Root review "accept with notes")
Only REPORT.md and INTERFACE.md text changed: the survivors were relabelled, and INTERFACE now
states the providers and tables Main must supply. The source (`76525134…`), builds, RELEASE.json
and source-sha256.json are unchanged. source-sha256.json still lists the released REPORT/INTERFACE
hashes; those texts are kept verbatim in `versions/REPORT.md.release` and
`versions/INTERFACE.md.release`.
Also changed after binding: `harness/release.py`, a one-line fix to the negatives `total` count (it
had taken `len()` of the results dict; RELEASE.json carries the corrected 40 and a note). The
original script is not kept verbatim; the change touches only that expression.
