# Registry spot check (2026-11-20, manual, against the evidence files)

| entry | registry says | evidence checked | ok |
|---|---|---|---|
| npc:4 Eye of Cthulhu | M1, verified, leaf eye-of-cthulhu | `.lake/original-eye-of-cthulhu/RELEASE.json` (leafkit/1) + `root-review/REVIEW.md` "verdict ACCEPT-WITH-NOTES"; `import Lean4Terria.OriginalEyeOfCthulhu` appears only in `OriginalKingSlime.lean`, which is outside the Main/Lean4Terria closure -> not wired | yes |
| npc:-3 Green Slime | M1, transcribed, wired-unverified | `Lean4Terria/OriginalGreenSlime.lean` exists, imported and called by AngryBones/CavernEnemies/…; no RELEASE.json / root-review in `.lake/original-green-slime` | yes |
| proj:1 Wooden Arrow | M1, wired | player-arrows RELEASE + REVIEW ACCEPT-WITH-NOTES; `OriginalPlayerArrows` called from `OriginalBowUse.lean` / `OriginalProjectiles.lean` (closure) | yes |
| item:28 Lesser Healing Potion | M1, wired | item table `Lean4Terria/OriginalHealingPotions.lean:64` (manual coverage); RELEASE + REVIEW ACCEPT-WITH-NOTES; called from `OriginalPlayerActions.lean` | yes |
| pass:000 Terrain | M1, transcribed, active | `.lake/original-world-gen-terrain/RELEASE.json` exists, no `root-review/`; ASSIGNMENTS.md:51 "进行中：WorldGenTerrain" | yes |
| npc:49 Cave Bat | M1, transcribed, active | cavern-enemies stage-1 RELEASE, no root-review; ASSIGNMENTS.md:51 进行中 | yes |
| npc:624 Gnome | M1, data | gnome stage 1 = spawn selection only (`npcsSpawnOnly`), AI not started (coverage partialNote) | yes |
| item:3509 Copper Pickaxe | M1, wired | mining-tools RELEASE + REVIEW (v2) ACCEPT-WITH-NOTES; `OriginalPlayerActions.usePickaxe` called from `OriginalSession.lean:1222` | yes |
| npc:22 Guide | M1, transcribed | forest-guide* modules wired, none has RELEASE+review; town-npc-ai active (WIP) | yes |
| npc:2 Demon Eye | M1, transcribed, wired-unverified | night-enemies RELEASE.json present, no root-review; module wired | yes |
| method:WorldGen::PlaceTile | unknown | no coverage record; named in docs of placement/chests/candle-placement/… -> "mentioned-only" (not guessed) | yes |

Count cross-check: 21 leaves have `root-review/REVIEW.md` with ACCEPT*; registry leaf levels verified 11 + wired 10 = 21.
Active list (9) = ASSIGNMENTS.md lines 51/52/56/57 (进行中 / 新派 / 补); weapon-stats "覆盖缺口已补" is not active.
