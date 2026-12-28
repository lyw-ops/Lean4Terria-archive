# OriginalBowUse v2 — revision 2 (re-publication, 2026-11-20)

**Same formal source, same evidence, new spelling.** `Lean4Terria/OriginalBowUse.lean` is still
`9df165227fef216119286db185254ba2ed3d65e68ba274e3be265ab92c33d489` (v2.0 release, 11:22); no unit of the two bound builds
(`rel-bow` 37 units, `rel-audio` 46 units) has changed.

## Why

`leafkit verify` answered REJECT for v2.0. Reading it against the files showed adapter / layout faults, not a changed source:

1. The legacy adapter was still the v1 one: it replayed `builds/b07` (the **v1** executable, linked from the v1 sources
   `OriginalBowUse a8cad825…` / `OriginalPlayerArrows 81105bb4…`) and read its receipt, so the unit hashes of v1 mismatched
   the v2 source ("formal source changed"). That replay passed, but proved nothing about v2.
2. RELEASE v2.0 keyed hashes by bare file names (`safeio.py`, `REPORT.md`, `controls.py`, `private_build.py`, …). Those names
   exist in both `original-bow-use/` and `original-bow-arrow-audio/` with different content, so the verifier compared the wrong
   copy (5 "mismatches", 10 "missing"), and the build receipts were spelled relative to a directory that does not exist.
3. The claimed replay lines were under `runs.<arch>.stdoutTail`, which the v1 adapter did not know (`runs` is now keyed
   `silent-/audio-<arch>`).

## What this revision does

- `release_v2_rev2.py` re-reads the evidence and writes RELEASE.json (v2, `revision` 2): every bound file is an unambiguous
  `.lake/...` path; the replay executable of each claim is listed (`runs.*.executable`); builds list receipt, executable and
  link response; the 29 controls are bound through `controls/v2/results.json` (index built by `v2_controls_index.py`). It
  re-runs all four replays (silent arm64/x86_64 with `rel-bow`, audible arm64/x86_64 with `rel-audio`) and refuses unless
  they print the v2.0 lines again. RELEASE v2.0 is kept as `RELEASE.v2.0.json`, v1 as `RELEASE.v1.json`.
- `.lake/leafkit/legacy/original-bow-use.json` (the adapter; the file leafkit loads for this leaf) is rewritten for this
  structure: four replays on the v2 builds, the 29-control index, tier `float` with both architectures.

## What the 29 controls are

6 use-sound mutants (run `r1`: sound missing / after the shot / at the feet / pan unclamped / volume unscaled / pitch range) and
the 23 v1 mutants re-run on the v2 source (run `g1`). All DETECTED on source `9df16522…`. The 8 arrow-sound mutants of `r1` and
the 23 arrow mutants of `g1` belong to OriginalPlayerArrows and are not claimed here. The v1 run (`controls/r2`, 23/23 on the
v1 source) stays as evidence of RELEASE.v1.json.

## Not changed

`itemCheck` is bit-identical to v1; v1 corpora (silent) replay PASS on the v2 source with both drivers. Native corpora are
unchanged (arm64 == x86_64 byte for byte, silent `4b59b4e8…`, audible `446d14f6…`). The audible corpora come from a
recording-hooked FNA clone and an unmodified Terraria.exe (see `nativeHost`).

## Shared evidence

The builds, audible corpora and 29 control executables are kept in `original-bow-arrow-audio/`, which is also the evidence
directory of OriginalPlayerArrows v2. Nothing in that directory was moved or deleted by this re-publication.
