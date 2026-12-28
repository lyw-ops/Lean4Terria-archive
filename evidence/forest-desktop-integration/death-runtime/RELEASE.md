# Local death, gravestone, respawn; shared sound style stream; luck at run time; slime variants — stage 1b

Claude session, 2026-11-19. **STATUS: FROZEN CANDIDATE, results below.** No commit, nothing deleted,
superseded and failed captures and first runs kept. The earlier work-in-progress status is kept at the end
of this file ("History").

## Frozen candidate (the evidence)

| item | value |
|---|---|
| bound build receipt | `../pickup-dust-client/death-frozen-build/receipt.json` `025117112bfb55aa36bb92c5bdce7b53be1387e681080929b85fe71ce8ce40a5` — 239 modules, 1198 frozen files, source drift during the build: none |
| tested application executable of that build | `ab568e7a07cc5fb23089dbea6fcb5c2177fb6a989bae84e78b4e81042a7f2cd5` |
| replay driver | `replay/Replay.lean` (copy of `DeathReplay.lean` as built) `68a99ea1bec68163b3945c5300e973ec53f25b6248131e91d1725387805ba5bb`; executable `replay/client-replay` `879560cfb0fdc769a18032131f607696e70b34d41b2eda53dd3de9d8deafe4ad`; binding `replay/binding.json` `74b9cf69…` (frozen verification before and after, workspace drift at build: none) |
| released inputs inside the closure | `OriginalForestSpawn.lean` `55676f1a…`, `OriginalLuck.lean` `f3afb287…` (`.lake/original-spawn-luck/RELEASE.json` `93ec5eab…`) |
| source hashes of my files | `source-sha256.json` |

`DeathReplay.lean` in this directory has been extended since (night-enemy supplement: Gore and end-of-update
NPC records, declared NPC life); that newer driver is **not** part of this candidate.

### Final replay — `client-replay-20261119-173717-19948/` (`replays-frozen-1.log`): 61 of 65 pass

The four that do not pass, unchanged from the dev results:

- `death_lava_coins`: stops at update 15 on my declared boundary "gravestone leaving a liquid: splash dust and sound".
- `luck_bone_torch`, `luck_bone_torch_horseshoe`, `luck_ice_torch`: `MISMATCH tick 1 SpawnNPC cursor: Lean 1, original 2` —
  one extra natural-spawner draw in the first surface update, independent of luck (luck and torch luck equal on
  every update of the survey run). Reported to the spawner owner: `../luck-runtime/FINDING-surface-first-update-spawn-draw.md`.

### Caller negatives (strict rule: built, linked into the frozen replay, and failed at run time with a MISMATCH or boundary different from the unedited build's result on the same capture)

- Run 1 — `negatives-run-1.log`, `caller-negatives/results.json`: **43 of 45 detected.**
  - `dust-burst-legacy-skip-on-a-client`: BUILD-FAILED — my mutation text did not elaborate (`#[]` without a type). Kept as is.
  - `equipment-kept-from-the-old-life` (statLifeMax2 + 20 at `Player.Spawn`): built, **not detected** under the rule:
    the mutant run ended at update 623 with `UpdateTime: OpeningTimeBoundary.weather`, an exception the unedited build
    does not throw on `death_respawn_equipped`, but neither a MISMATCH nor a declared boundary. Not counted.
- Run 2 — `negatives-run-2.log`, `caller-negatives-run-2/results.json` (`ONLY=` subset added to `negatives.py`; run 1 untouched):
  the build-failed case with its mutation text given the array type: **1 of 1 detected** (`MISMATCH tick 23 tile (3246, 564) frame`).

### Regression

- Nine earlier cases on the frozen candidate (`regression-nine-cases.log`, `../pickup-dust-client/death-frozen-build/client-replay-20261119-182115-49126/`): **9 of 9 pass.**
- `lake exe lean4terria_test` (no `LEAN_CC`): `full-regression-frozen-sources.log` exit 0 on the frozen sources;
  `full-regression.log` exit 0 at 18:26 — **on the live workspace of 18:21, which already contains the next package's
  night-enemy caller edits**, so it is a regression check of the workspace, not of this candidate.


## What changed (sources as received in `before/`)

- `OriginalSession.lean`
  - `registerDeath`: the complete `KillMe` in its own order for every death reason of a window
    client — PlayDeathSound → corpse velocities → the 100-particle dust explosion in the real
    shared pool → death text rolls (generic category roll for every reason, then the reason's own:
    fell 9, drowned 7, lava 5, burned 4) → chat message MenuTick → DropCoins → cursor item →
    DropTombstone. NPC deaths use the hit direction Hurt was given (it was derived from the
    knockback velocity before). Headless callers keep their earlier contract.
  - A death inside the update no longer skips the rest of it: ItemCheck still runs (the original
    does not test `dead` there), mana keeps regenerating; a second death registration in the liquid
    step is gone (it was wrong for a fall death).
  - The projectile phase gets the client's sound gates: a gravestone's placement Dig is resolved
    there with its draws from the projectile stream.
  - Weapons: `ItemCheck_StartActualUse`'s use sound (type 2 style 1) with its two draws when the
    use starts; one `SoundStyle._random` sample per `PlaySound(LegacySoundStyle, …)` of the item
    phase and of the player's strikes.
  - Respawn: `accRunSpeed` as the respawning update's start leaves it.
  - `corpseParts`: head / body / legs offsets, rotations, velocities and `immuneAlpha`, advanced by
    every dead update (`Player.UpdateDead` IL_0318..0450).
- `OriginalPlayerDeath.lean`: `dustExplosion`, `playDeathSound`, `otherDeathTextKey`,
  `CorpseParts`; the gravestone's liquid state (`wet` at creation, `Projectile.Update`
  IL_0616..119c) and wet movement (half / quarter of the collided velocity, `HandleMovement`
  IL_053f..06fc), with an explicit boundary where it crosses a liquid surface.
- `OriginalStarterMelee.lean`: `NpcSound`, `OnSound` — called after the hit effect (HitSound) and
  before the loot on a kill (DeathSound); `MeleeHit.sounds` / `styleCalls`.
- New `OriginalNpcSound.lean` (`LegacySoundPlayer` NPCHit / NPCKilled rules from the IL) and
  generated `OriginalNpcSoundTable.lean` (710 NPC ids with plain styles, 51 special; native survey
  `npc-sounds.json`, generator `gen_npc_sounds.py`, reproduces the file byte for byte).
- `OriginalCombat.lean`: strike sounds of the player's melee and stab; the Angry Bones' ambient
  groan through the NPC-phase sound channel (audible: variation draw from UpdateNPCs).
- `OriginalAngryBones.lean`, `OriginalTownCombat.lean` (type alias), `OriginalPlayerLiquidHealth.lean`
  (`advanceMana … evenWhenDead`), `OriginalDesktop.lean`, `native/desktop.c` (death sound, groan,
  NPC_Hit_N / NPC_Killed_N loaded on first use; the fixed enemy hit sounds are gone).

## Root's disposition of the API death review (`../api-work/gpt-death-runtime-review/ROOT-DISPOSITION.txt`)

- Finding 3, confirmed and done: `KillMe` IL_00c8..0107 commits `numberOfDeathsPVE`,
  `lastDeathPostion` (the Center), `lastDeathTime` (`DateTime.Now`) and `showLastDeath` before the
  death sound. `registerDeath` now does the same first. The position and the marker are compared
  every update against the recorder; the time comes from the window's clock
  (`ClientInput.clockTicks`), not compared (wall clock), and not written to the character file (no
  native evidence for such a record).
- Finding 4, narrowed: the original's `Main.persistentBuff` (capture `npc_sound_survey`,
  `persistent-buffs.json`, 401 entries) is true for exactly 71 and 73..79 — the list
  `Health.deadFrame` already keeps. No change. `noItems` / `cursed` / `lavaWet` are not touched.
- Findings 1 and 2 rejected by Root; not applied.
- The second survey showed 31 NPC ids whose `SetDefaults` picks a random trackable sound; all of
  them are outside the plain table, which is identical in both surveys.

## Native captures (`.lake/original-player-death-client/`)

Recorder additions: projectiles and sign records in every snapshot, the caller of every sound
request, the original's localized death texts, player name and date (inputs of the inscription),
`SoundStyle._random` at init, the local player's death fields (respawn timer, body parts, fade);
a second tile dump after every world stage and the projectile phase's stream.

| capture | updates | dev result |
|---|---|---|
| death_contact (audio on / off) | 90 | pass |
| death_contact_crowded (maxDustToDraw 120) | 90 | pass |
| death_contact_coins | 90 | pass |
| death_contact_female | 90 | pass |
| death_contact_swing (death during a sword use) | 90 | pass |
| death_lava (on / off): gravestone moving in lava | 90 | pass |
| death_fall (on / off) | 90 | pass |
| **death_respawn**: hit at 23, 600 updates dead, Spawn at 623, walk / jump / walk to 720 | 720 | pass |
| **death_respawn_equipped** (Wood set, Band of Regeneration, Cobalt Shield) | 720 | pass |
| style_swing_air, style_melee_bones | 36, 72 | pass |
| death_lava_coins | 90 | **stops at update 15**: my boundary "gravestone leaving a liquid" (the lava splash is not ported) |

The two respawn runs are unbroken: the production timer is not shortened and nothing of the
original's state is written into the session at the respawn; position, life 100, mana, immunity 180
and the equipment statistics after `Player.Spawn` are compared like every other update.

## Not done — stays open

1. ~~Frozen build, final replay, caller negatives — waiting for the spawner's release.~~ Done after the
   release: see "Frozen candidate" at the top (45 cases in the end).
2. **The dead player's drawing is approximate.** The window now draws the dead player (`drawCorpse`):
   head, body and legs at `corpseParts` offsets and rotations about the original pivots, faded by
   `(255 − immuneAlpha) / 255`, with the same simplified layers as the living sprite. No native draw
   recording compares it; the death text / fade screen is still the earlier hand-written layout, and
   the respawn camera is not observed. Earlier text kept below for the record:
   **The dead player is not drawn.** `corpseParts` is exact state, compared every dead update
   (velocities, head offset, fade; the captures do not record body / leg offsets and rotations yet);
   `drawPlayer` still returns for a dead player, the death text and fade are the earlier
   hand-written layout, and the original's camera at respawn is not observed (the captures set the
   camera every update). This is the next visual package; a 720-update numeric replay is not a
   verified death screen.
3. Gravestone entering or leaving a liquid (lava / water / honey splash dust and sound): explicit
   boundary; `death_lava_coins` shows the lava exit (10 × dust 35, Splash style 1).
4. `SoundStyle._random`: measured per call site over every capture (the request records the stream
   after `GetRandomPitch`): one sample for the item use sound, KillTile's snow / ice Item48..50,
   NPCHit / NPCKilled of strikes and the default hurt voice; none for Dig, Tink, MenuTick, Grab,
   hurt voices 1 / 2, Player_Killed, the zombie groan and Splash (int overload). All of those are
   now advanced. Sites not in any capture yet (door sounds, Guide arrows hitting NPCs, other
   KillTile styles) are unaudited.
5. Hit styles 57 and death style 10, and the 51 ids outside the plain table: boundary on a client.
6. Second death after a respawn (PlayDeathSound replacing its previous instance) is not captured.


## History — the status line before the freeze

> **STATUS: WORK IN PROGRESS — dev-build results only.** The frozen candidate is not built yet:
> `OriginalForestSpawn.lean` (another session's file, in this application's import closure) changed at 16:25 and is
> unreleased; Root's rule is to freeze only after its release or on an explicitly pinned consistent closure.
> Everything below marked "dev" was run by `dev-replay.sh` against the live build and is **not evidence**.
