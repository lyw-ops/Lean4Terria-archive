# Natural spawn: marble/granite precedence and real luck — report

2026-11-19, Claude session, Root assignment `forest-desktop-integration/claude-spawn-luck-next.txt`.
Edited: `Lean4Terria/OriginalForestSpawn.lean` (baseline `before/`, sha `6ed5a7ba…`; stable
`55676f1a…`). New: `Lean4Terria/OriginalLuck.lean` (stable `f3afb287…`), this directory. No other
shared file, Lake build, install or save touched; no commits; no memory writes. Interface: `INTERFACE.md`.

## Original source identity
Current desktop `Terraria.exe` sha `d52c7ea7…3e0` dumped from a physical private copy (sandbox,
hash guard): `dump-9vsft6_v/il` (all `NPC/Spawner` methods, `GameContent.Luck`, the Player luck
producers, `UpdateEquips`, `ResetEffects`, `Player.Update`, `NPC.SpawnNPC`, `Utils.NextFloat`).
Per-method hashes are in RELEASE.json. The probes run the byte-identical, unpatched exe.

## Findings from the CIL
1. `SetSpawnFlagsForChosenTile` IL_006f‥02d1 sets TWO fields, `nearMarble` / `nearGranite`; the old
   module merged them, with the same draws. `SpawnAnNPC` reads them only at IL_c568 / IL_c605.
   `tools/required_edges.py` proves that every CFG path to IL_c567 needs `spawnFriendly`,
   `ZoneDungeon`, `surfaceSpawn` and `underGround` all false, plus tower / sky / invader flags
   false. That is the cavern branch, which the module still stops at IL_b8a6. The old
   top-of-method stop was misplaced. The two-NPC capture's update 46 is a dungeon spawn (Dark Caster 32).
2. `Luck.RollLuck` / `RollBadLuck` / `RollBadLuckExtreme` / `RollOnlyBadLuck` /
   `RollOnlyBadLuckExtreme`: `NextFloat = (float)NextDouble()` is drawn first when the sign
   matches; then come the nested `Next(Next(a,b))` forms. `RollOnlyBadLuckExtreme` returns −1 with no
   further draw. The consumers on the transcribed path are GetSpawnRate IL_0e61 (×0.85f / ×1.15f when the
   roll is 0, only reachable with luck < 0), 17 `RollLuck` sites and IL_34e4 `RollBadLuckExtreme`.
3. Producer: `ResetEffects` IL_0f33 clears `equipmentBasedLuckBonus`. `UpdateEquips` IL_04f2‥05a3 adds
   clover +0.03, wilted −0.1, raven −0.1, horseshoe +0.05, lucky coin +0.05 (local player only).
   `UpdateLuck` IL_24cb then runs `RecalculateLuck`, which has no clamp. `NPC.ladyBugBadLuckTime` is
   −10800 (native static). Horseshoe-only luck = 0.05f exactly, which explains the old cursor drift 49 → 54.

## Native evidence (zero tolerance; inputs declared, outputs only compared)
**Unit corpus `capture-fnkz44dq`** (real unmodified methods, `LuckProbe.cs`):
- 3,790 `Luck.Roll*` rows: 5 methods × 14 lucks (including ±0, NaN, ±1e-7, ±2) × 13 ranges × 4 seeds/prefixes, plus 150 rows with luck exactly equal to the next float.
- 146 `RecalculateLuck` rows, with `GetLadyBugLuck` and `CalculateCoinLuck`.
- 66 `UpdateEquips` luck-bonus rows: 32 flag masks × local/remote, plus real items 158 and 855.
- 34 `SetSpawnFlagsForChosenTile` rows, covering all four marble/granite combinations.
- 192 `SetSpawnFlags`+`GetSpawnRate` rows. The bad-luck ×0.85/×1.15 branch is hit 32 times.

The independent Lean replay (`ReplayUnits.lean`) gives **8,764 checks, 0 mismatches**, comparing results, flags and the 56-entry table plus cursor.

**Full-session private mirror** (`hurt_mirror.py`): a copy of Main's frozen accepted closure
(`hurt-frozen-build-r4/source`), the byte-identical bound driver, and Main's frozen native link
inputs (hashed). The whole closure was rebuilt privately with an own LEAN_PATH and RSP. Run on all 41 captures of Main's last strict sweep, where Main's result was 38 pass / 3 fail:
- **A**: this module only, callers unchanged. **39/41** pass. `hurt2_contact_twice` now completes all 72 updates. The two horseshoe captures still stop at update 43 (cursor 49 vs 54) because the caller passes luck 0.
- **B**: A plus a PREVIEW wiring in mirror copies of Forest/Session (`OriginalLuck.recalculate { equipmentBasedLuckBonus }`). **41/41** pass, including both horseshoe captures.

## Failure / survival history (all kept; `negative-attempts.ndjson`)
- `capture-first.log`: the first probe run broke its own capture script and was rewritten. The second run was a `Spawner` ctor NRE (`Main.npc` null in the bare host, now a declared fixture). The third run was `Main.GameMode` set as a field instead of a property. None of these are model failures.
- `units-first.log`: 288 GetSpawnRate mismatches. This was my fixture error: a 300-row world puts UnderworldLayer at 100, so the player stood "in the underworld" and the module correctly refused. Fixed with a 600-row world (`units-second.log`, 0 mismatches).
- Unit negatives, first run (corpus `capture-_vksaewe`): 30 compiled and linked mutants, 0 build failures. 25 detected, 5 survived:
  - `rollLuck-le` survived because no draw equalled luck; exact-equality rows were added and it is now detected.
  - `coin-threshold-single` is equivalent. The proof is in negatives.py: no Single lies between 24.9f and 24.9.
  - `early-marble-guard` and `luck-rejected` are outside the unit corpus.
  - `nocturnal-plain-next` is uncovered.
- Unit negatives, final run (corpus `capture-fnkz44dq`): 30 mutants. **26 detected, 1 equivalent, 3 survived** (`early-marble-guard`, `luck-rejected`, `nocturnal-plain-next`).
- Session negatives (B mirror, full closure rebuild per mutant, all 41 captures):
  - `early-marble-guard` is **detected** by `hurt2_contact_twice`.
  - `luck-rejected` is **detected** by both horseshoe captures.
  - `nocturnal-plain-next` **SURVIVED**. The friendly nocturnal critter roll (IL_34e4) is not reached by any corpus; it is an uncovered site, not proven.
- The first session run deleted its declared traces after each use. They are regenerated in `controls/session-first/POSTHOC-declared-traces/`, labelled post hoc, with input and trace hashes; they are not the original files. `session_negatives.py` now keeps traces and their hashes.

## Not covered / owner gaps
- The cavern marble/granite branch (IL_c568‥c697) is not transcribed; it stays behind the IL_b8a6 stop.
- The IL_34e4 luck site is unproven natively, as is every other luck consumer the transcription does not reach.
- Luck factors other than equipment are Main's: torch luck (`nearbyTorch` scan + `UpdateTorchLuck_ConsumeCountersAndCalculate`), ladybug timer, coin decay, potion/kite/pearl, lantern night, garden gnome, stinky, broken mirror. Lucky Coin (855) sets its flag natively, but Main's equipment model only adds the horseshoe bonus. RefreshInfoAccsFromTeamPlayers (team info accessories) is not ported.
- The B wiring is a preview in private mirror copies only. Main owns the real Forest/Session caller and shared app validation; this is not Root runtime acceptance and not full-game completion.
