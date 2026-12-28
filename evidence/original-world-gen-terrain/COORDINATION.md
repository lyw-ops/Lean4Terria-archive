# OriginalWorldGenTerrain — coordination / handoff (Claude side session, 2026-11-20)

Status: RELEASED leaf, not integrated. Session closing per Root's instruction; awaiting Root review.

- Formal source: `Lean4Terria/OriginalWorldGenTerrain.lean`, sha256 `16659416f2b8690ded05cdbbf9fba77a2630e99f4a02844965904f66d4d27360`.
  It imports only the pinned `OriginalWorldGenPlan` `53131eff…`.
- Package: `RELEASE.json` `21b6de19…`, `INTERFACE.md`, `REPORT.md`, `source-sha256.json` (494 files).
- Evidence:
  - Final corpora `harness/mono-arm64-gqfstrqv` and `harness/mono-x86_64-yrgh1w8e` are
    byte-identical. Replay `build-r13/replay` gives 58,087/58,087 on both. The corpora contain:
    - 18 TileRunner/WallFrame sessions, 2,800 calls;
    - 13 Terrain runs on 4200×1200 with the whole tile array compared;
    - 480 surface-offset calls.
  - Supplement `mono-arm64-qfj5c8r4` / `mono-x86_64-yygj1s_4` (tenth-anniversary band): 201/201.
  - Negatives: 40/40 detected. 39 in `negatives-run3`, plus the run3 survivor caught on the
    supplement corpus. Runs 1 and 2 are kept; their survivors and build failures are explained in
    REPORT.
- Facts for Main:
  - `WorldGen.beachDistance` is static readonly 380, so never vary it.
  - `Reset` sets the beach bounds and clears the seed flags.
  - `SaveSlopes` comes from `Sets.PostSetupContent`.
  - Keep `World` values unique, so writes are in place.
- Environment incidents, all recorded in REPORT:
  - iCloud dataless eviction caused hung reads and `cp -c` hangs (Root diagnosis: run `brctl download`).
  - `.lake` became a symlink to `.lake.nosync` at 02:56. At release time the `.lake` symlink was
    absent and only `.lake.nosync` existed.
  - The builder and release binder now use resolved real paths. Run the scripts through `.lake.nosync/...`.
- Not done (out of scope): `WorldGen.Reset`/`clearWorld`, other passes, `DungeonUtils`
  (dual dungeons), `Framing.Initialize` (its lookup tables are an input).
- Nothing shared, committed, or written to memory. No workers were started.
