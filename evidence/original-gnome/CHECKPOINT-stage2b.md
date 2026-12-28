# OriginalGnome stage 2 — checkpoint 2026-11-20 (session 2, Opus)

## Done
- IL analysis: `stage2/ilreach.py IL TYPE [TYPE2] [--ranges]` constant-propagates NPC.type through a dumped method and
  diffs the reachable instructions. `ilreach.py AI_003 624 3`: the gnome path = zombie (type 3) path without door knocking
  plus the 624 sites (documented in the module docstring of `Lean4Terria/OriginalGnome/Ai.lean`). FindFrame 624 =
  IL_0000..00b8 + IL_15714..15856 + tail. `stage2/show.py IL FROM TO` prints an offset range. Extra IL dumped in
  `stage2/il/` (InAPlaceWithWind, DoesWindBlowAtThisHeight, SolidTile, InWorld, NotDiscouraged (624 → always true),
  CanBeBusyWithAction, Dust.NewDust (43 is generic), Utils.ToTileCoordinates).
- `Lean4Terria/OriginalGnome/Ai.lean` (namespace `Lean4Terria.OriginalGnome.Ai`): `update callees env players rng enemy pool`
  → `Step` (enemy, rng, dust, statue, killCredit, trace of branch tags), `findFrame`, `shouldTurnToStone`, `inAPlaceWithWind`,
  `allBranches` (35 tags), `Callees` (CanPlace / PlaceTile of tile 567). Compiles (builds/b2). PLACEHOLDERS to fill from the
  corpus meta record: `allowsWindWalls` (currently []), `defaultFrameHeight` (36 guessed).
- `Replay.lean`: kinds "meta" and "ai" (namespace `GnomeAiReplay`, before `GnomeReplay`); stage-1 "spawn" untouched
  (b2 on the spawn-arm64 corpus prints the identical PASS line). Coverage: every `allBranches` tag must be hit, else
  FIRST MISMATCH; an `AI-COVERAGE ...` line is printed before PASS. Replay instantiation of the callees: 1x2 statue model
  (`callees` in Replay.lean) — adjust to what the native `tl` tiles show.
- `leaf.json` formal += `Lean4Terria.OriginalGnome.Ai`.
- Corpus contract: `stage2/AI-CORPUS.md`. A forked helper writes Probe.cs kinds meta/ai, `gen_cases_ai.py`,
  `cases-ai.ndjson`, captures `ai` both arches and `stage2/PROBE-NOTES.md` (it may have left a dev capture `aidev`).

## Next
1. Read `stage2/PROBE-NOTES.md`; fill `allowsWindWalls`/`defaultFrameHeight`; fix what the native shows after the stone tick
   (Lean `update` returns right after the statue without the UpdateNPC tail — check), statue footprint (`callees`).
2. `lk build . bN`, run `builds/bN/replay <ai corpus>` until PASS on both arches; add `replay` entries `ai-arm64`/`ai-x86_64`
   (`{corpus:ai-arm64}` …) to leaf.json; remove the dev capture entry `aidev` from leaf.json captures if present.
3. negatives `n2` (≥15, ≥5 categories, ≥2 float, mostly on Ai.lean; keep stage-1 coverage: reuse n1's spawn mutants is not
   needed — new file negatives.json may list both old and new mutants), `lk negatives . n2 -j 3`.
4. REPORT.md / INTERFACE.md / STATUS.md stage-2 sections, `lk release . --build bN --negatives n2`, `lk verify .`
   (must stay ACCEPT*), DATA-ASSESSMENT (task start df avail 503221660 KiB, leaf du 80088 KiB), `lk gc`, notes
   `gnome-stage2-RELEASED.md`, SendMessage Root (ROOT-CURRENT.json).
