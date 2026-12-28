# OriginalZombieVariants — report (tier float)

Original: desktop Terraria 1.4.5.8 (shipped Mono 6.13, `Terraria.exe` d52c7e…), private APFS-clone host, arm64 and x86_64 (Rosetta).
Formal: `Lean4Terria/OriginalZombieVariants.lean` and `OriginalZombieVariants/Tables.lean` (generated from the native `SetDefaults` records).

## What is verified (every record bit-exact: floats by bits, the full 56-entry `Main.rand` table or its checksum)
| Area | Native method | Records |
|---|---|---|
| Defaults | `NPC.SetDefaults(net)` / `SetDefaultsFromNetId`, 23 nets (3, -26, -27, 186-189 + FromNetId sizes, 190, 430-436), banner id and `BannerToItem`, hit/death sound styles | 23 |
| Birth | `NPC.NewNPC` anchor and RNG; one natural birth of net 189 through `Spawner.SpawnAnNPC` (seed 13) | 100 + 1 |
| Update | `NPC.UpdateNPC` frames (AI_003, FindFrame, water, doors, lunge): 101 scenarios, 24240 continuous frames incl. 900 frames after the natural birth, armed zombie lunge start/end/air/day/dead-target/wall/hit cases, door knocking, `430-airlunge` | 24 320 frames |
| HitEffect | `NPC.HitEffect` alive and dead for all 23 nets, 12 dir/dealt/life combinations each | 276 |
| Strike | `StrikeNPC_Inner` + HitEffect + checkDead + NPCLoot, 8 damages/directions/crits each | 184 |
| Loot | `NPCLoot`: 384 seeds per walker net, 16 per FromNetId net, native-scanned seeds for the 1/1500 (every walker) and 1/10000 (187/433) drops, 1168 seeds for 190 | 4837 + 1152 |

Both architectures produce the same corpora (main `f3ce5428…`, extra `cc4cfded…`) and both replays PASS.

## Findings from the original (IL and native runs)
- Armed zombies 430-436 never knock on doors and keep `ai[1]`/`ai[2]` through failed jumps and air time (the extra `430-airlunge` control exercises the airborne case at `velocity.y == 0`).
- HitEffect: 186/432 have a loose gore 242, always on death and a second one on `Next(2) == 0`; only 186 rolls `Next(5)` for a live gore; only 187 has live slime dust (433 has the death splash only); slime dust uses the literal height 24, alpha 125, colour (0,80,255,100); 188/434/431/436 fragments use `NPC.scale`, the others the literal 1; 187/433 have no head gore.
- NPCLoot: only 186/432 (arrows 1..9), 187/433 (gel 1..2, Slime Staff 1/10000), 431 (one of 803/804/805 at 1/10) differ from the base Zombie Arm / Shackle / 1/1500 list; 190 follows the Demon Eye chain (Black Lens 1/100, else Lens 1/3).
- `NPC.NewNPC` halves the width through `Entity.Bottom`, so odd widths give a .5 position; `NPC.fireFlyChance` must be declared in the probe.

## Controls (47 mutants, 47 DETECTED, none survived)
Categories: constant, flag, boundary, float (rounding), branch, order, state, callee. Two controls needed extra native cases after the first run
(`armed-air-resets-ai` needed `430-airlunge`; `loot-lens-always` needed many 190 seeds; `loot-rare-1000` was too close to 1/1500 and was replaced by `loot-rare-500`).

## Limits
- 190 (Cataract Eye, aiStyle 2) has defaults, HitEffect and loot, but `update` refuses it.
- Contact damage (`Player.Update_NPCCollision`) has no native probe for the variants; it is type independent and owned by the caller.
- HitSound/DeathSound styles and banner items are table reads; audio playback and banner kill counts belong to their owners.
- Gore physics (`Gore.Update`) for the new gore types (191-193, 241-246, 249, 262-264) is not ported.
- Classic, non-remix, no Blood Moon, no statues, zero luck, no seasonal events, pre-Hardmode, single player.
