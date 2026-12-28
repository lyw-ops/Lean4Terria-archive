# OriginalZombieVariants — interface (stage A + B)

Module `Lean4Terria.OriginalZombieVariants`, plus the generated table `Lean4Terria.OriginalZombieVariants.Tables`.
It imports the released `OriginalNightEnemies` (for `Enemy`, `Step`, `Sound`, `Effect`) and `OriginalForestCritter`
(for `canHit`).

## Entry points

| Name | Original | Notes |
|---|---|---|
| `defaults? net : Option Defaults` | `NPC.SetDefaults(net)` / `SetDefaultsFromNetId` | 23 net IDs: 3, −26, −27, 186–189 with their small/big IDs (−30…−37), 190, 430–436. Floats are native bits. |
| `kind? type : Option Kind` | — | `.walker` = 3 and 186–189; `.armed` = 430–436; `none` otherwise (190 included). |
| `frameSize type : Nat × Nat` | `TextureAssets.Npc[type]` width, `Height / npcFrameCount` | 48 px rows for walkers, 68 px for armed zombies. |
| `spawn grid net x y : Option Enemy` | `NPC.NewNPC(src, x, y, net)` | `Entity.Bottom = (x, y)`, so an odd width gives a .5 position. No `Main.rand` draw. Returns `none` for non-aiStyle-3 nets (190). The caller allocates the slot. |
| `speedFactor type` | `AI_003` walk branch | 186 → 1.1, 187 → 0.9, 188 → 1.2, 189 → 0.8, otherwise 1. |
| `findFrame type n` | `NPC.FindFrame`, zombie branches | `frameY` in pixels. |
| `update world players rng enemy (pool) (graveyard) (eclipse) : Except String Step` | one `NPC.UpdateNPC(i)` for an active family member | Same `Step` shape as `OriginalNightEnemies.update`. |

## `update`: covered behaviour and caller's responsibilities

- **Sounds are requests (`Step.sounds`).** They cover:
  - the groan (14, style 1), drawn only by 3 and 186–189;
  - failed door-hit sounds;
  - the water splash.

  The caller plays them through its sound owner. The probe had audio off, so playing never drew `Main.rand`.
- **Armed zombies (430–436):**
  - Lunge: `ai[2]` counts frames 1…19; `damage` is `(int)(defDamage·1.5)` while lunging and `defDamage` otherwise;
    `ai[3]` is set to 1.
  - They never knock on doors (a closed door is just a wall), and never reset `ai[1]`/`ai[2]` after a failed jump or
    while airborne.
- **Refused (`.error`), the caller must not continue:**
  - types outside the family (including 190);
  - `noGravity` / `noTileCollide`;
  - honey, shimmer or lava contact;
  - a graveyard door;
  - tall gates (388).
- **Assumed environment, not checked:**
  - Classic difficulty;
  - not a remix world;
  - no Blood Moon;
  - not a statue spawn;
  - `shimmerTransparency` is 0;
  - a single player.

## Natural birth of net 189 (A's G02 case)

`Spawner.SpawnAnNPC` itself belongs to `OriginalSurfaceNightSpawn` (family 5 → 189). For the NPC it chose:
- the birth state equals `spawn grid 189 (x·16 + 8) (y·16)`;
- from then on `update` reproduces the original frame by frame.

The probe's natural case is seed 13: grass at (200, 150), player at x 3840, night. It is followed by 900 continuous
frames.

## Stage B: strike, HitEffect, death, loot (native-verified)

| Name | Original | Notes |
|---|---|---|
| `hitEffects grid pool goreOccupied enemy dir dealt rng (goreBlocked)` | `NPC.HitEffect`, zombie block | Dust and gores, in the original allocation order, one RNG stream through every `NewDust`/`NewGore`. Alive: `ceil(dealt/lifeMax·100)` blood dust (type 5); 186 rolls `Next(5)` for a loose gore 242; 187 adds `ceil(dealt/lifeMax·200)` blue slime dust (type 4, alpha 125, colour (0,80,255,100), height 24). Dead: 50 dust, 433/187 add 25 slime dust, then head, arm pair (+20), leg pair (+34) gores of `goreSet?` (188/434 243-245, 189/435 246, 186/432 241, 431 191-193, 436 262-264, 3/430 3-5, 187/433 none for the head) and for 186/432 one loose 242 plus a second on `Next(2) = 0`. 190 is supported too (249 + gore 2). `NPC.scale` scales 188/434/431/436 fragments, all others use 1. |
| `strike grid pool goreOccupied env enemy dmg knockBack dir crit rng : Strike` | `StrikeNPC_Inner` + `HitEffect` + `checkDead` + `NPCLoot` | Composes `OriginalStarterMelee.strikeNpc` (type independent), `Enemy.applyHit`, `hitEffects` and, when life ≤ 0, `dropLoot`; a killed enemy becomes inactive. The weapon's own immunity write and combat text are the caller's, as for `OriginalNightEnemies`. |
| `dropLoot env enemy rng (eyeDefeatedNoAltars)` | `NPCLoot` for the family | Rule order of the native `ItemDropDatabase`: 186/432 arrows (1..9, always), 187/433 gel (1..2) then Slime Staff 1/10000, 431 one of 803/804/805 at 1/10, then for every walker Zombie Arm 1/50, Shackle 1/250, 5332 at 1/1500; coins and hearts/stars as in `OriginalCombat.Loot`. 190: Black Lens 1/100, else Lens 1/3, Eye-progress item 43 at 1/50. Seasonal, Hardmode, Skyblock, Expert and remix rules are inactive in Classic. |
| `hitSound`, `deathSound`, `bannerInfo` | `HitSound`/`DeathSound` of `SetDefaults`, `BannerID`, `BannerToItem` | Table reads (styles from `Tables.defaults`, banner items from `Tables.bannerItems`). |

Not covered: contact damage (`Player.Update_NPCCollision`) is type independent and owned by `OriginalAngryBones`/`OriginalPlayerCollision`
(`OriginalNightEnemies.contact` works on any `Enemy`; the source name for the death text is the NPC's `GivenOrTypeName`); no native contact probe was
run for the variants. 190 has no `update`. Kill counts and the banner claim state are the shared `BannerSystem` caller's.
