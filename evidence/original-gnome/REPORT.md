# OriginalGnome — report (leafkit/1)

## Stage 1 (re-released 2026-11-20 under leafkit/1)
Why: the legacy RELEASE bound `Lean4Terria/OriginalForestSpawn.lean` (the old replay took its `Rng`/`nextN`/`rollLuck`
from that live shared file), which changed later, so `lk verify` said REJECT (replay itself PASS). The legacy controls also
had one surviving mutant (the IL_00a6 day/wall rule in `checkGnomes`) without a leafkit declaration.

What changed:
- `Replay.lean` no longer imports `OriginalForestSpawn`: the `UnifiedRandom` sample / `Next` / `Luck.RollLuck` /
  `RollOnlyBadLuck` stream is a replay-only copy inside the driver (the formal module receives it through `Ops`).
  Formal closure = `OriginalGnome` + `OriginalSurfaceNightSpawn` (for `Ops`/`Birth`), both bound.
- Probe moved to the leafkit host (`Probe.cs` kind "spawn", `Patch.cs` = the same recording-only hooks at IL_74f1 / IL_75e4,
  now calling `Probe.CapturePoint`). Captured on the shipped Mono arm64 and x86_64 (Rosetta): corpora identical.
  Host note: `NewNPC` touches `TownNPCProfiles`, whose static constructor loads head textures unless `Main.dedServ`; the probe
  runs that class constructor once with `dedServ = true` (textures only, no game state).
- Case set: `gen_cases.py` (seed 20261119), the same distribution as the stage-1 GnomeProbe generator.
- Negatives: 18 mutants over 10 categories (2 float), all DETECTED. The legacy survivor (dropping the day/wall rule at IL_00a6)
  is not used: wall 0 is never in the accepted set {2, 63, 196..199}, so the rule cannot change the result (kept in the
  source because the CIL has it).

Coverage (PASS line): 5000 records; 436 return before IL_74f1 (other spawns, nothing of this leaf runs; checked that IL_75e4
is not reached either); 4483 no gnome; 81 gnome births with defaults compared (Classic and Expert); living tree 1475;
living-tree `Next(3)` drawn 44; underground `Next(3)` drawn 102; day 3842 / night 722; luck != 0 3473.

## Stage 2 (released 2026-11-20, same leaf, formal += `Lean4Terria.OriginalGnome.Ai`)
What: one `NPC.UpdateNPC` of an active gnome — the type-624 path of `AI_003_Fighters` (turning to stone included), the UpdateNPC
tail (gravity, slopes, collision, ordinary water transition, CheckActive) and `FindFrame`. Classic, single player.

How the path was isolated: `stage2/ilreach.py` constant-propagates `NPC.type` through the CIL (bools derived from it included) and
diffs the reachable instructions of 624 against 3. The gnome path is the base zombie path without door knocking plus the 624 sites:
stone block IL_0057..024f, line-of-sight block IL_48a5..49f1 (ai[3]=60, >500 px slow-down and `ret`), cap 2.5 (IL_7abd), the -8
wall jump and roof turn (IL_daa3..db1d); `NotDiscouraged(624)` is always true and 624 is exempt from `EncourageDespawn`; no ambient
`Next(1000)`. FindFrame 624 = IL_15714..15856. Shared helpers are restated from `OriginalZombieVariants` (as it restated them from
`OriginalNightEnemies`).

Native side: `Probe.cs` kinds "meta"/"ai" (spawn kind unchanged), 45 records from `gen_cases_ai.py`: one meta record (AllowsWind
walls, frame count 11, NPC_624.xnb 32×462 → frame height 42) and 44 whole scenarios (NewNPC + up to 600 UpdateNPC), each
rebuilding its world: walking both ways, moving player, player above (pillar / 200 px), LOS blocked near/far/far-then-near, step,
half brick, half brick + 2-high block (-5 jump), low wall, 8-high wall (-8), cave roof (624 turn), cliff (gap jump), day underground,
day under a no-wind wall, day on the ground (statue at tick 0, 4 seeds), day in the air (dust per tick, statue on landing),
night→day, day→night, CanPlace failing (torch in the statue cell), bottom slope (CanPlace succeeds), remix night and remix stone,
hit, dead player, a hidden player reappearing 115 px above. Both arches byte-identical (sha 2bf29ead…).

Findings: after the statue the AI returns but UpdateNPC still runs gravity/collision/FindFrame on the now inactive NPC (no
CheckActive); dust outside the screen rectangle is culled (remix stone: no dust, only `Next(5)`); killCount is
`BannerSystem.killCount`; the statue is 1×2 at (cx, by-2..by-1), frameX 28·style.

Coverage (replay AI-COVERAGE line): 32 of 32 coverable branch tags hit (11070 frames, 15 statues). Not coverable, declared in
`OriginalGnome.Ai.uncoverable`: `stone:placeFail` (PlaceTile false right after CanPlace true) and `seek:dir0` (direction 0 only at
tick 0, when the target is 255 and ai[3] ≤ 1). The `height >= 32` jump (IL_d9e5) is dead for the 30-px gnome and is not ported.

Negatives n2: the 18 stage-1 mutants plus 21 on Ai.lean (constants 2.5/0.07/500/0.95/±0.1/60/128/-8/3/350, roof row, sprite
direction on the turn, remix flag, dust count/velocity, statue style range and anchor, wind-wall rule, frame rows, order of
stone vs stuck counter). Results: `negatives/n3/results.json`, 39/39 DETECTED (n2 had two survivors: the
128 px rule had no scenario → `seen-115-above` added; the statue style was not compared → the replay now checks frameX 28·style).

Not covered: Expert/Master AI blocks, contact damage, StrikeNPC/HitEffect, death, NPCLoot, shimmer, statue spawns, wet physics
beyond the ordinary water transition.
