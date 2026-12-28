# Night enemies, natural night births, luck consumers — caller integration

Claude session, 2026-11-19. **STATUS: FROZEN CANDIDATE** — final replay 66 / 72 (the six non-passes are
declared boundaries or known findings), nine earlier cases 9 / 9, caller negatives 16 / 18 + 1 / 2 in a second
run (one survivor open), full test passed. No commit, nothing deleted; superseded and failed captures are kept.
Design notes and dev history: `NOTES.md` (this directory), `../luck-runtime/NOTES.md`.

## Frozen candidate

| item | value |
|---|---|
| bound build | `../pickup-dust-client/night-luck-frozen-build/receipt.json` `4b97e12ddc13686f4f7d7616854e339268b4ad7742bc8e993bf0661805a2c2de` — 240 modules, 1203 frozen files, source drift during the build: none, unlinked workspace changes: none |
| tested application executable | `bc9a37e9de4672c1…` (receipt `executableSha256`) |
| replay driver | `replay/Replay.lean` (copy of `../death-runtime/DeathReplay.lean` as built) `ea060e6464f3f86e…`; executable `replay/client-replay` `ff2f4c4fea14e202…`; binding `replay/binding.json` `0ee1144c…`; workspace drift at the replay build: none |
| released inputs (unchanged) | `OriginalNightEnemies.lean` `c5c893a6…`, `OriginalSurfaceNightSpawn.lean` `e84a84eb…`, `OriginalLuck.lean` `f3afb287…` |
| released file changed by its integration owner | `OriginalForestSpawn.lean` released `55676f1a…` → `8faf4cfc…` (night branch at IL_4635, `World.night`) |
| my sources in this closure | `OriginalCombat` `9201e7ac…`, `OriginalCombat/Loot` `792a91e8…`, `OriginalSession` `7adf74eb…`, `OriginalForest` `1216c68e…`, `OriginalStarterMelee` `1b05d7aa…`, `OriginalForestGuideArrow` `f4ed54aa…`, `OriginalAngryBones` `bd232e6e…`, `OriginalWorld` `7a220ebc…`, `OriginalDesktop` `11980cb4…` (all bindings: the receipt) |

## What the package does

1. **Night enemies as actors** (`Actor.nightEnemy`): NPC-phase update with the client's sound sites,
   strikes with `HitEffect` dust and Gore, the death path (loot with the Eye condition, banners 3 / 2,
   strike sounds), contact through the ordinary Hurt / death pipeline, drawing (`npcSprite`, Gore 1..5).
   Gore of every type lives in the one 600-slot pool (`StrikeEffects.gore`, `State.absorbGore`,
   `advanceGorePool`, `goreSprite`).
2. **Natural night births**: `OriginalForestSpawn` runs the released surface-night selection at IL_4635 with
   its own stream and luck (`World.night`: moon phase, `fireFlyChance`, `Main.halloween` / `xMas`, base
   `statLifeMax`); seasons from the local date and the world's force flags (`OriginalForest.seasonAt`,
   recomputed at dawn); the header now reads the lantern-night and season-force bytes it used to skip.
3. **Luck consumers**: `Main.DamageVar` with `+luck` for the player's melee and stab, `−luck` for NPC contact;
   `Loot.rollLuck` for the slime rules, the two-roll coin value and the heart / star rolls.
4. **Found on the way**: a player's strike on a Green / Blue Slime never ran the slime's `HitEffect`.

## Evidence

### Final replay — `client-replay-20261119-185310-58595/` (`replays-frozen-1.log`): 66 of 72 pass

All 65 captures of the death / luck / slime candidate plus 7 new ones (`.lake/original-player-death-client/`,
desktop `d52c7ea7…`):

| new capture | result |
|---|---|
| night_zombie_melee (Zombie, declared life 5: three strikes, the kill in the stab's projectile phase, NPC_Killed_2, five Gore, coins) | pass, 150 updates (end-of-update NPC slots and every active Gore slot compared each update) |
| night_eye_melee (Demon Eye, declared life 3) | pass, 150 |
| night_zombie_contact_left | pass, 72 (contact Hurt and sound) |
| luck_melee_slime (luck 0.25: Lucky Horseshoe + Garden Gnome; Blue Slime killed at 89) | pass, 150 |
| luck_contact_bones (luck 0.25, two contact Hurts) | pass, 72 |
| night_zombie_contact (Zombie from the right) | equal through 37; update 38 stops on the spawner's declared boundary `SetSpawnFlagsForChosenTile IL_0319: spawn tile below the rock layer` |
| night_surface_spawn (night, surface box at x 1950, 1500 updates) | equal through 48 — including the **natural base Zombie born at update 38** and its updates; update 49 stops on the declared boundary `IL_462b: tile below the surface` (the original births a slime on an underground tile at night; that path is not transcribed) |

The four earlier non-passes are unchanged: `death_lava_coins` (gravestone-leaving-liquid boundary) and
the three surface luck captures (`MISMATCH tick 1 SpawnNPC cursor`, the open finding
`../luck-runtime/FINDING-surface-first-update-spawn-draw.md`).

### Nine earlier cases on this freeze — `regression-nine-cases.log`: **9 of 9 pass**

### Caller negatives — `negatives.py` (18 cases, strict rule as in the death package)

- Run 1 — `negatives-run-1.log`, `caller-negatives/results.json`: **16 of 18 detected**, no build failure.
  Survived (kept as recorded):
  - `contact-luck-sign-flipped` (`DamageVar(damage, +luck)` for contact): `luck_contact_bones` has two contacts
    and neither drew a luck float below 0.25, so both signs give the same damage there.
  - `money-rolled-once-with-luck`: the one kill of `luck_melee_slime` drew its coin float ≥ 0.25.
- Run 2 — `negatives-run-2.log`, `caller-negatives-run-2/results.json` (`ONLY=` subset; the same two mutations
  against two new captures, frozen-replayed in `client-replay-20261119-190900-63661/`, `replays-frozen-2.log`):
  - `contact-luck-sign-flipped-long` on `luck_contact_bones_long` (luck 0.25, life 119, six contacts, the sixth
    lethal): **detected** — `MISMATCH tick 170 text slot 0`, damage text 28 against 23.
  - `money-rolled-once-many-slimes` on `luck_melee_slimes` (four slime kills): **not detected** — none of the four
    coin floats fell below 0.25, so the two-roll coin branch (`NPCLoot_DropMoney` IL_000f..001f) is still not
    exercised by a native capture. Open.

New captures of run 2, frozen replay: `luck_melee_slimes` pass 400 updates; `luck_contact_bones_long` equal
through update 263 (all six luck contacts and the death at 210); update 264: `UpdateNPCs cursor: Lean 52,
original 55` — the Angry Bones' AI 54 updates after the player's death draws three more samples in the
original. A finding for the Angry Bones AI with a dead target, not a luck difference; open.

### Full test — `full-test.log`

`lake build lean4terria_test` + `lake exe lean4terria_test` without `LEAN_CC`, on the live workspace after a
check that it equals the frozen bindings (`full-test-source-check.txt`: drift none): **422 jobs, passed,
exit 0**.

## Boundaries (explicit; each stops the session rather than guessing)

- Loot with `Player.luck ≠ 0` for every NPC except the slimes and the ghost (their NPC-specific rules roll at
  luck 0); Cursed Skull contact with luck ≠ 0.
- Demon Eye loot once the Eye of Cthulhu is down (`Skyblock.noAltars` scan not tracked).
- A night enemy's water Splash on a client (`Splash_0` playing state not tracked).
- Gore pool full during a hit effect.
- Night births the session has no actor for (every variant but base 3 / 2), the night path below the surface,
  `NPC.AnyHelpfulFairies`; night inputs missing (no window date) keep the old IL_4635 boundary.

## Not covered / next

Scene buffs of `Player.Update` IL_2155..2255 other than the three candles (Sunflower's Happy! changes
movement and the spawner; Cozy Fire, Heart Lantern, Star in Bottle, Bast, Banner, Sandstorm), night variants,
the night cavern spawn path, the surface first-update spawn draw, the Zombie groan / door knock / water entry
in a capture, drawing order by slot.
