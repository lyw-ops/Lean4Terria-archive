# Lean4Terria leaf queue

The queue covers 12 new leaves for desktop Terraria 1.4.5.8 Classic, save format 326. This was a read-only inspection. I checked the proposed method names against metadata from the cached desktop executable. The validation criteria below are for the workers’ private Mono replays. [Completeness audit](~/Documents/ChatGPT/Lean4Terria/.lake/completeness-audit/20261119/REPORT.md) · [Requirements](~/Documents/ChatGPT/Lean4Terria/.lake/completeness-audit/20261119/REQUIREMENTS.json) · [Handoff](~/Documents/ChatGPT/Lean4Terria/HANDOFF.md:539)

## 1. Existing modules

All 140 top-level `Original*.lean` files are listed. Names omit `Original`; same-name child modules are grouped with their parent. † marks the four main shared callers. **RELEASED** means a scoped release or documented stable handoff. **WIP** includes frozen candidates. **no release** means I found no standalone leaf release, even where there are earlier caller or gameplay checks. Release status applies to the evidenced source revision.

The import column uses live `rg` results. `D` = `OriginalDesktop`, `S` = `OriginalSession`, `C` = `OriginalCombat`, `M` = `Main`, and `A` = `Lean4Terria.lean`. `Forest…` names are direct `OriginalForest*` importers. `via` means reachable indirectly from `Main.lean` or `Tests.lean`. `—` means outside both import closures. A source import establishes reachability only.

| Module | Status | Shared import |
|---|---|---|
| AngryBones | no release | C |
| BankMining | RELEASED | S |
| BankProjectiles | no release | — |
| Banks | no release | via |
| BasicDustDraw | RELEASED | D |
| BloodDust | RELEASED | S |
| CandleBuffs | no release | ForestSpawn |
| CandleInteraction | RELEASED | S |
| CandlePlacement | RELEASED | S |
| CandleToggle | no release | — |
| ChestMining | RELEASED | S |
| Chests | no release | S |
| Collision | no release | ForestCritter, ForestGuide.Resident, ForestSky |
| Combat † | WIP | Forest, S |
| CombatText | RELEASED | via |
| CombatTextChannel | RELEASED | C |
| Crafting | no release | D, ForestGuideCrafting, S |
| CursedSkull | no release | C |
| CursorItemIcon | RELEASED | D |
| DarkCaster | no release | C |
| DarkCasterEffects | no release | S |
| Desktop † | WIP | M |
| DesktopDialogue | no release | D |
| DesktopGuideGrid | no release | D |
| DesktopLiquid | no release | D |
| DesktopRename | no release | D |
| DesktopSign | no release | D |
| DesktopWaterfall | no release | D |
| Door | no release | via |
| DungeonMechanic | no release | C |
| DungeonSlime | no release | C |
| DungeonSpikeBall | RELEASED | C |
| Forest † | WIP | S |
| ForestAmbience | no release | Forest, ForestSky |
| ForestBird | RELEASED | C |
| ForestChatLayout | no release | ForestGuideCraftGridLayout |
| ForestClock | RELEASED | Forest, ForestAmbience |
| ForestCritter | no release | C, ForestGuide, ForestGuideBow, ForestSnail |
| ForestGuide | no release | C |
| ForestGuideArrow | RELEASED | C |
| ForestGuideBow | no release | ForestGuide, ForestGuideArrow |
| ForestGuideCraftGridCatalog | no release | D |
| ForestGuideCraftGridLayout | no release | ForestGuideCraftGridCatalog |
| ForestGuideCrafting | no release | D |
| ForestGuideDialogue | no release | ForestGuideCrafting, ForestOldManCurse |
| ForestNightEnemies | no release | — |
| ForestNightSky | no release | D |
| ForestNightSpawn | no release | — |
| ForestOldManCurse | no release | via |
| ForestResidentNight | no release | ForestGuide |
| ForestSky | no release | D, ForestSkyLighting |
| ForestSkyLighting | no release | D, ForestNightSky |
| ForestSnail | no release | C |
| ForestSpawn | RELEASED | Forest |
| Framing | no release | D |
| GhostSpawn | no release | C |
| Gore | no release | via |
| GreenSlime | no release | ForestBird, ForestCritter, ForestGuideDialogue, ForestNightEnemies |
| GroundAtlas | no release | via |
| HammerForeground | RELEASED | S |
| HeldItemLight | RELEASED | S |
| Housing | WIP | S |
| HousingTables | WIP | S |
| InventoryItemDrawing | no release | D |
| ItemIcon | no release | ForestGuideCraftGridLayout |
| ItemSorting | no release | via |
| ItemStats | no release | via |
| ItemThrow | no release | S |
| ItemUse | no release | via |
| ItemUseSound | no release | S |
| Items | no release | via |
| LightMap | RELEASED | — |
| LightingEngine | WIP | — |
| Liquid | no release | S |
| LiquidBuckets | no release | S |
| LiquidRender | no release | via |
| Luck | RELEASED | S |
| ManaHeat | RELEASED | C, S |
| ManaRefillEffects | RELEASED | C |
| Mining | no release | via |
| MouseCursor | RELEASED | D |
| NightEnemies | RELEASED | C |
| NpcCombatText | RELEASED | via |
| NpcSound | WIP | C |
| NpcSoundTable | WIP | via |
| OldSlime | no release | C |
| OuterWeather | RELEASED | — |
| PickupSound | RELEASED | S |
| Placement | no release | S |
| PlatformFraming | no release | via |
| PlayerBuffBar | RELEASED | D |
| PlayerCollision | no release | C, ForestGuide |
| PlayerDeath | WIP | C, S |
| PlayerEquipment | RELEASED | S |
| PlayerFall | RELEASED | S |
| PlayerFile | RELEASED | D, S |
| PlayerHurt | RELEASED | via |
| PlayerHurtEffects | RELEASED | via |
| PlayerHurtText | RELEASED | via |
| PlayerLiquidHealth | RELEASED | C, ForestNightEnemies, S |
| PlayerMovement | no release | via |
| PlayerRandom | no release | S |
| PlayerWet | no release | ForestBird, S |
| RainAtmosphere | RELEASED | — |
| RainWeatherFrame | RELEASED | — |
| RecipeCatalog | no release | ForestGuideCraftGridCatalog, ForestGuideCrafting |
| RecipeCraft | no release | S |
| ResidentText | no release | D, ForestGuideCraftGridCatalog |
| SaveCopy | no release | via |
| SceneMetricsClock | RELEASED | S |
| SceneWaterStyle | no release | Forest |
| SelectedItemState | RELEASED | S |
| Session † | WIP | A, D |
| Skeletron | no release | C |
| SkeletronPresentation | no release | D |
| SlimeRain | RELEASED | via |
| SnowIceDust | RELEASED | via |
| SnowIceEffects | RELEASED | via |
| Spawn | no release | S |
| StarterMelee | RELEASED | C, ForestBird, ForestGuide, ForestGuideArrow |
| Storage | no release | ForestGuideCrafting, S |
| StorageRename | no release | ForestGuideCraftGridLayout |
| SurfaceNightSpawn | RELEASED | ForestSpawn |
| TileHitEffects | RELEASED | via |
| TileHitRuntime | RELEASED | via |
| TileLightMask | RELEASED | — |
| TileLightSources | WIP | — |
| TileRules | no release | Forest, S |
| TimeCaller | WIP | Forest |
| TorchLuck | WIP | S |
| TownCombat | RELEASED | ForestGuide |
| Tree | no release | S |
| WallWork | no release | S |
| WaterDust | RELEASED | — |
| WaterfallDraw | no release | via |
| World | no release | ForestClock |
| WorldExport | no release | D |
| WorldItemLiquid | no release | S |
| WorldTimePhase | RELEASED | via |
| WorldWeather | RELEASED | ForestClock |

`OriginalPlayerEquipment` already covers a scoped `Player.UpdateEquips` path. `OriginalHousing` already owns `WorldGen.StartRoomCheck`, `CheckRoom`, and `QuickFindHome`, with a live Session import. Both lighting assignments remain WIP. `OriginalLightingEngine/RELEASE.json` records compile-only status. [Equipment release](~/Documents/ChatGPT/Lean4Terria/.lake/original-player-equipment/RELEASE.md) · [Housing caller](~/Documents/ChatGPT/Lean4Terria/Lean4Terria/OriginalSession.lean:2117) · [Engine checkpoint](~/Documents/ChatGPT/Lean4Terria/.lake/original-lighting-engine/RELEASE.json) · [Tile-source checkpoint](~/Documents/ChatGPT/Lean4Terria/.lake/original-tile-light-sources/COORDINATION.md)

## 2. New leaves in dispatch order

Each row owns `Lean4Terria/<Module>.lean`, its optional same-name subdirectory, and `.lake/original-<slug>/`. All 12 path sets were vacant at inspection. Workers hand back a typed API, native method identities, and a replay receipt binding the actual sources and dependency closure. Replay from declared private fixtures, carry state and RNG across calls, and include a negative control for a meaningful branch or ordering error. Shared callers and build files stay with their current owner.

| # / gap | New module / private slug | Exact original methods and scope | Released dependencies | Minimum private closing criterion | Size / worker |
|---|---|---|---|---|---|
| 1 · G04 | `OriginalWeaponStats` / `weapon-stats` | `Item.Prefix(int)` for explicit positive weapon prefixes, `Item.TryGetPrefixStatMultipliersForItem`, `Player.GetWeaponDamage`, `Player.GetWeaponCrit`, `Player.GetWeaponKnockback` | `OriginalPlayerEquipment`, `OriginalPlayerFile` | On fresh base items, compare no prefix, valid and rejected prefixes, and equipped/unequipped modifiers. Match item fields, final damage/crit/knockback, and rounding boundaries. Natural prefix rolling stays with the existing craft and loot owners. | M · Mechanical |
| 2 · G03 | `OriginalMiningTools` / `mining-tools` | Pickaxe branches of `Player.ItemCheck_UseMiningTools`, `Player.ItemCheck_UseMiningTools_ActuallyUseMiningTool`, `Player.PickTile`, `Player.PickTile_DetermineDamage`, `Player.GetPickaxeDamage` | `OriginalTileHitRuntime`; existing mining and object handlers through read-only adapters | Replay copper as a baseline and iron/gold/Nightmare picks across legal reach, insufficient power, accumulated hits, and successful ore breaks. Match timing, hit-cache writes, and ordered tile/drop/effect requests. | L · Strong |
| 3 · G03 | `OriginalBowUse` / `bow-use` | Wooden Bow branch of `Player.ItemCheck_Shoot`, `Player.PickAmmo`, `Player.PickAmmo_PickAmmoItem`, `Player.PickAmmo_IterateRange`, `Player.PickAmmo_TryFindingSpecificMatches` | `OriginalSelectedItemState`, `OriginalPlayerEquipment`; accepts evaluated weapon stats so #1 can run in parallel | Compare empty ammo, ammo-slot versus inventory priority, final-stack consumption, blocked use, and launch position/velocity. Match item timing, conservation RNG, and the typed spawn request consumed by #4. | M · Strong |
| 4 · G03 | `OriginalPlayerArrows` / `player-arrows` | Local-player Wooden Arrow branches of `Projectile.NewProjectile`, `Projectile.NewProjectileSetup`, `Projectile.Update`, `Projectile.AI_001`, `Projectile.HandleMovement`, `Projectile.Damage`, `Projectile.Kill` | `OriginalForestGuideArrow` for the existing type-1 reference, `OriginalStarterMelee`, `OriginalNpcCombatText`, `OriginalLuck` | Replay the first free slot and a full pool, then carry one arrow through flight, tile collision, NPC hit, or expiry. Match owner flags, penetration, strike/drop and recovery requests, and RNG. Use a private launch fixture so #3 can proceed independently. | L · Strong |
| 5 · G03/G04 | `OriginalHealingPotions` / `healing-potions` | `Player.QuickHeal`, `Player.QuickHeal_GetItemToUse`, `Player.QuickHeal_GetItemToUse_TryChoosingItem`, `Player.QuickMana`, `Player.QuickMana_GetItemToUse`, `Player.ApplyPotionDelay`, `Player.ApplyManaPotionManaHeat` | `OriginalPlayerLiquidHealth`, `OriginalManaHeat`, `OriginalCombatTextChannel` | For ordinary health and mana potions, match selection order, blocked use at cap or under sickness where applicable, actual recovery, stack deletion, cooldown/heat, and ordered effect requests. Exercise a repeated press with carried state. | M · Mechanical |
| 6 · G07 | `OriginalMerchantShop` / `merchant-shop` | Merchant branch of `Chest.SetupShop(int)`, `Chest.AddItemToShop`, `ShopHelper.GetShoppingSettings`, `Player.GetItemExpectedPrice`, `Player.BuyItem`, `Player.SellItem` | `OriginalPlayerFile` for character inventory records; housing, biome and neighbor facts through a typed input | Match Merchant stock/order under two ordinary contexts, price rounding, a purchase requiring coin change, an insufficient-funds attempt, and a sale. Match resulting inventory and coin slots. | L · Strong |
| 7 · G06 | `OriginalEyeOfCthulhu` / `eye-of-cthulhu` | Eye branch of `Player.ItemCheck_UseBossSpawners`, `NPC.SpawnOnPlayer`, `NPC.AI` (`aiStyle == 4` inline), `NPC.FindFrame`, `NPC.checkDead`, `NPC.DoDeathEvents`, `ItemDropDatabase.RegisterBoss_EOC` | `OriginalWorldTimePhase`, `OriginalNpcCombatText`, `OriginalLuck`; shared actor slots supplied through a typed interface | Check rejected and successful item summons, a time-caller spawn request, stage transition, Servant births, dawn retreat, and defeat. Match slot requests, per-tick AI/frames, scoped loot and `downedBoss1`. Root owns natural scheduling and the save writer. | L · Strong |
| 8 · G05 | `OriginalWorldGrassGrowth` / `world-grass-growth` | `WorldGen.UpdateWorld_GrassGrowth`, `WorldGen.SpreadGrass`, `WorldGen.SpreadGrassWalls` for ordinary surface grass conversion | None required. Read-only tile and framing adapters. | Feed declared tile visits into both implementations. Carry the edited neighborhood and RNG across calls. Match ordered edits/framing and RNG on exposed, blocked, already-converted, and world-edge cases. | M · Strong |
| 9 · G05 | `OriginalWiringSwitches` / `wiring-switches` | `Wiring.HitSwitch`, `Wiring.TripWire`, `Wiring.HitWire`, `Wiring.HitWireSingle`, `Wiring.Actuate`, `Wiring.ActuateForced` for switches, levers and actuated blocks | None required. Read-only tile and framing adapters. | Use single-color, intersecting-color, and looped circuits. Match visit/activation order, skip and deduplication behavior, frame changes, and actuator toggles over two presses. | L · Strong |
| 10 · G05 | `OriginalWorldGenPlan` / `world-gen-plan` | `WorldGen.AddPasses`, `WorldGen.AddGenerationPass` overloads, `WorldGenerator.Append`, `WorldGenerator.GenerateWorld`, `WorldGenerator.RunPass` | None required. Read-only `UnifiedRandom`. | Match the registered pass order and weights for an ordinary small Classic world. Exercise pass dispatch, skip and RNG behavior over a short privately executed sequence. Terrain pass implementations remain separate work. | L · Strong |
| 11 · G09 | `OriginalPlayerArmorDraw` / `player-armor-draw` | Ordinary unmounted branches of `PlayerDrawSet.BoringSetup`, `PlayerDrawLayers.DrawPlayer_13_Leggings`, `DrawPlayer_17_Torso`, `DrawPlayer_17_TorsoComposite`, `DrawPlayer_21_Head` | `OriginalPlayerEquipment`; pose, textures and sampled colors as typed inputs | Compare ordered draw commands for bare and armored characters, facing both ways with idle and moving frames. Match source rectangles, offsets, flips, tint, and armor/vanity selection within scope. | L · Strong |
| 12 · G09 | `OriginalMapExploration` / `map-exploration` | `WorldMap.Update`, `UpdateLighting`, `IsRevealed`, `QueueUpdate`, `ConsumeUpdate`; `MapHelper.CreateMapTile`, `GetMapTileXnaColor` for common terrain | None required. Accept light bytes through a typed input; this can run while lighting is WIP. | Reveal and revisit a small explored region containing open space, solid tile, wall and water. Match map tile/type/color/light and dirty-state transitions through queue consumption. | M · Strong |

