# OriginalPlayerArrows v2 — revision 2 (re-publication in this evidence directory, 2026-11-20)

**Same formal source, same evidence, new spelling.** `Lean4Terria/OriginalPlayerArrows.lean` is still
`9b5e869c208e9c2c395af3a0417c1a197b81c4c51bfb230216a30f58db8333e4` (v2.0 release, 11:22). The two bound builds
(`rel-arrows`, `rel-audio`) are the ones of v2.0.

## Why

The v2.0 RELEASE.json was written to `original-player-arrows/` by `release_v2.py`, while the v2 audio evidence (builds, audible corpora,
controls) is in this directory, which had no RELEASE.json — so `lk gc` could not run here. Like the BowUse v2.0 release, v2.0 keyed hashes by bare
file names (`safeio.py`, `REPORT.md`, `controls.py`, `private_build.py`) that exist in several leaf directories with different content, and its
builds were spelled relative to a directory that does not exist (see `.lake/original-bow-use/REPUBLISH-v2.md`).

## What this revision does

- `release_arrows_v2_rev2.py` writes RELEASE.json here (v2, `revision` 2): every bound file is an unambiguous `.lake/…` path; the replay
  executable of each claim is listed (`runs.*.executable`); builds list receipt, executable and link response; the 31 controls are bound through
  `controls/arrows/results.json`. It re-runs the four replays (silent arm64/x86_64 with `rel-arrows`, audible arm64/x86_64 with `rel-audio`) and
  refuses unless they print the v2.0 lines again, and it re-runs every control executable on its own corpus.
- `rel-bow` (the OriginalBowUse v2 replay build that also lives here) is named under `sharedBuilds`, so `lk gc` keeps its replay executable.
- `.lake/leafkit/legacy/original-bow-arrow-audio.json` is the adapter (tier `float`, both architectures).
- `original-player-arrows/RELEASE.json` (v2.0) is **not** rewritten; its v2.0 text is referenced as `previousRelease`.

## The 31 controls

8 sound mutants of run `r1` (target OriginalPlayerArrows; built with `ReplayAudio.lean`, fail on the audible arm64 corpus) and the 23 v1 mutants
re-run on the v2 source in run `g1` (built with `ReplayPlayerArrows.lean`, fail on the silent arm64 corpus). The 6 + 23 BowUse mutants of the same
runs belong to `.lake/original-bow-use` and are not claimed here.
