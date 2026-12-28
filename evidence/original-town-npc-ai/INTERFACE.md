# OriginalTownNpcAI — caller contract (desktop 1.4.5.8, Classic, single player)

File: `Lean4Terria/OriginalTownNpcAI.lean` (one file). Imports (read only): `OriginalCollision`, `OriginalForestCritter`
(collision primitives), `OriginalMerchantShop` (`buyItem`), `OriginalPlayerCollision` (`Body.stepDown`),
`OriginalStarterMelee.LineOfSight` (`canHitLine`), `UnifiedRandom`.

## Where the original calls it

| Original | Lean | Notes |
|---|---|---|
| `Main.UpdateWorld_NPCs` → `NPC.UpdateNPC(i)` for every active slot, ascending, one shared `Main.rand` | `update w i` / `updateTownSlots w slots` | ordinary town NPCs only (see `unsupportedType`); other slots are run by their own ports in the same loop, on the same `Sim.rng` |
| NPC chat window button "Shop" → `OpenShop.Interact()` → `Main.OpenShop(shopIndex)` | `shopButtons type`, `pressShop type index` | returns the `OpenShopRequest`; the caller sets `playerInventory`, `npcChatText = ""`, `SetNPCShopIndex`, runs that shop's `SetupShop` (`OriginalMerchantShop` for shop 1) and plays sound 12 |
| Nurse button "Heal" → `NurseHeal.Interact()` → `Main.NPCChatText_DoNurseHeal(Main.GetNurseHealCost())` | `nurseHealCost`, `pressNurseHeal` | `NurseResult`: cost, paid, the patient after (life, buffs, coins in inventory and banks), `HealEffect` amount, `Lang.dialog` index, `Main.rand` |

## State

```lean
structure Sim { npcs : Array Npc (Main.npc[0..199]), players : Array Player, rng : UnifiedRandom (Main.rand),
                tiles : HashMap (Int × Int) Tile (door writes since the World was built), gravity : Float32 (NPC.gravity),
                effects : Array Effect }
abbrev S := StateT Sim (Except Stop)
inductive Stop | boundary (kind : Boundary) (detail : String) | error (msg : String)
```

* `World` carries the tile grid as it was before the phase (`grid`), the static tables (`Tables`, all read natively by
  the probe's survey), the weather / time flags the AI reads (`dayTime`, `raining`, `eclipse`, `slimeRain`, `storming`,
  `invasionType`), progression flags for the defense block, `sWidth/sHeight/safeRange`, `bottomWorld` and
  `frameHeight type` (`FindFrame`'s `V_0`: `Utils.Height(texture) / npcFrameCount` on the desktop client).
* Door changes go to `Sim.tiles`; read tiles with `tileNow w sim x y`. A closed door's frame column is drawn from
  `Main.rand` (`WorldGen.genRand` is `Main.rand` in 1.4.5.8). `Effect.tileFrame` lists the `WorldGen.TileFrame`
  rectangle the original reframes after a door change (block frames are not modelled here).
* `Npc` is one `Main.npc` slot: every field the town AI, collision and frame code read or write. The other slots
  (hostile NPCs, chat partners) are read; a chat partner's `ai[]`, `direction`, `localAI` are written.
* `Effect`: `openDoor`, `closeDoor`, `tileFrame`, `sitting` (`Main.sittingManager.AddNPC`), `teleportHome`, `sound`.

## Boundaries (`Stop.boundary`): run the original for this slot and frame

`attack s` (an attack or the Nurse's NPC heal would start or is running: `ai[0]` 10 / 12 / 13 / 14 / 15, also 24),
`emote` (`FindFrame` would pick an emote via `PickNPCEmote` or a game emote via `Utils.SelectRandom`: talking frames 16 /
160, chat frames 70 / 216 / 320, game frames 40 / 100 / 160), `hurt` (a hostile NPC hits it), `liquid`, `wiredTile`
(pressure plate, mine or conveyor belt next to it), `teleportFailed` (→ `QuickFindHome`), `doorCut` (`OpenDoor` cuts
a plant), `bottomOfWorld`, `shimmer`, `unsupported`. `Stop.error` is a precondition violation (unsupported type, buffs,
`ai[3] = 1`, …).

## Preconditions

Single player (`netMode 0`), Classic, no buffs on the NPC, `extraValue = 0`, even `width` (town NPCs are 18 wide),
no NPC carries Dryad's Blessing (buff 165), no tall gates (388 / 389), tiles inside `Main.tile` (no null elements).
