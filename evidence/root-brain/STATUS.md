# STATUS — 全游戏清单摘要（自动生成 2026-11-20 16:10，勿手改）

生成：`python3 scripts/registry/build_registry.py`；清单 `.lake/registry/registry.json`、`entries.tsv`、`families.tsv`。原版导出 Terraria 1.4.5.8，语料 sha256 `e4fd688729d4…`（arm64 与 x86_64 逐字节一致）。
等级：none < data（数据已导出）< transcribed（有 Lean 模块）< verified（RELEASE + root-review ACCEPT*）< wired（共享路线有调用点）< accepted（验收记录）；unknown = 有证据但无法归类。数字全部是条目计数，不是工作量百分比。

## 各类条目（按状态计数）

| 类 | 条目 | M1 | data | transcribed | verified | wired | accepted | unknown |
|---|---|---|---|---|---|---|---|---|
| npc | 761 | 171 | 697 | 62 | 2 | 0 | 0 | 0 |
| proj | 1135 | 5 | 1130 | 4 | 0 | 1 | 0 | 0 |
| item | 6195 | 61 | 6128 | 23 | 1 | 43 | 0 | 0 |
| pass | 106 | 106 | 105 | 1 | 0 | 0 | 0 | 0 |
| method | 4161 | 415 | 3633 | 79 | 52 | 37 | 0 | 360 |

## 家族完成度（只列有进展或 M1 的家族；“≥transcribed”= 成员中达到 transcribed 及以上的个数）

| 家族 | 成员 | M1 成员 | ≥transcribed | ≥verified | wired | 叶 |
|---|---|---|---|---|---|---|
| worldgen-pass | 106 | 106 | 1 | 0 | 0 | world-gen-terrain |
| system:worldgen-runtime | 21 | 21 | 3 | 3 | 0 | town-npc-spawn,world-gen-plan |
| system:main-time | 20 | 20 | 2 | 2 | 0 | eye-of-cthulhu,town-npc-spawn |
| system:main-update | 44 | 44 | 0 | 0 | 0 |  |
| system:player-update | 137 | 137 | 10 | 7 | 7 | angry-bones,cursed-skull,dungeon-spike-ball,healing-potions … |
| system:player-itemcheck | 33 | 33 | 6 | 6 | 6 | bank-projectiles,bow-arrow-audio,bow-use,healing-potions … |
| system:npc-update | 30 | 30 | 8 | 5 | 0 | angry-bones,cavern-enemies,cursed-skull,dark-caster … |
| npc-ai:0 | 14 | 2 | 2 | 0 | 0 | dungeon-mechanic |
| npc-ai:1 | 41 | 13 | 5 | 0 | 0 | dungeon-slime,green-slime,old-slime,rain-npcs |
| npc-ai:10 | 4 | 0 | 2 | 0 | 0 | cursed-skull |
| npc-ai:11 | 3 | 0 | 3 | 0 | 0 | forest-old-man-curse |
| npc-ai:112 | 4 | 4 | 0 | 0 | 0 |  |
| npc-ai:12 | 2 | 0 | 1 | 0 | 0 | forest-old-man-curse |
| npc-ai:13 | 7 | 2 | 0 | 0 | 0 |  |
| npc-ai:14 | 18 | 7 | 2 | 0 | 0 | cavern-enemies |
| npc-ai:15 | 2 | 0 | 2 | 0 | 0 | king-slime |
| npc-ai:17 | 3 | 2 | 0 | 0 | 0 |  |
| npc-ai:2 | 20 | 15 | 2 | 0 | 0 | forest-night-enemies,night-enemies |
| npc-ai:20 | 2 | 0 | 2 | 0 | 0 | dungeon-spike-ball |
| npc-ai:22 | 11 | 2 | 0 | 0 | 0 |  |
| npc-ai:24 | 12 | 0 | 2 | 0 | 0 | forest-bird |
| npc-ai:3 | 219 | 78 | 33 | 0 | 0 | angry-bones,forest-night-enemies,night-enemies,rain-npcs … |
| npc-ai:39 | 6 | 3 | 0 | 0 | 0 |  |
| npc-ai:4 | 2 | 2 | 2 | 2 | 0 | eye-of-cthulhu |
| npc-ai:42 | 2 | 2 | 0 | 0 | 0 |  |
| npc-ai:44 | 5 | 2 | 2 | 0 | 0 | rain-npcs |
| npc-ai:5 | 39 | 26 | 2 | 2 | 0 | eye-of-cthulhu |
| npc-ai:6 | 48 | 3 | 0 | 0 | 0 |  |
| npc-ai:64 | 5 | 4 | 0 | 0 | 0 |  |
| npc-ai:65 | 5 | 2 | 0 | 0 | 0 |  |
| npc-ai:66 | 9 | 3 | 0 | 0 | 0 |  |
| npc-ai:67 | 4 | 3 | 2 | 0 | 0 | forest-snail |
| npc-ai:7 | 83 | 13 | 11 | 0 | 0 | dungeon-mechanic,forest-critter,forest-guide,forest-guide-bow … |
| npc-ai:8 | 14 | 3 | 1 | 0 | 0 | dark-caster |
| npc-ai:9 | 8 | 0 | 1 | 0 | 0 | dark-caster |
| npc-ai:91 | 2 | 2 | 0 | 0 | 0 |  |
| proj-ai:1 | 161 | 3 | 2 | 2 | 2 | forest-guide-arrow,player-arrows |
| proj-ai:14 | 30 | 2 | 0 | 0 | 0 |  |
| proj-ai:154 | 2 | 0 | 2 | 0 | 0 | bank-projectiles |
| proj-ai:161 | 12 | 2 | 1 | 0 | 0 | starter-melee |
| proj-ai:2 | 42 | 2 | 0 | 0 | 0 |  |
| proj-ai:26 | 73 | 0 | 2 | 0 | 0 | bank-projectiles |
| proj-ai:97 | 2 | 0 | 2 | 0 | 0 | bank-projectiles |
| system:proj-update | 13 | 13 | 4 | 3 | 3 | bank-projectiles,player-arrows |
| item:accessory | 506 | 3 | 0 | 0 | 0 |  |
| item:ammo | 64 | 2 | 1 | 1 | 1 | player-arrows |
| item:armor | 256 | 7 | 1 | 0 | 0 | liquid-buckets |
| item:misc | 465 | 3 | 1 | 0 | 0 | dungeon-slime |
| item:placeable-tile | 3109 | 25 | 2 | 0 | 0 | items |
| item:potion | 150 | 6 | 37 | 37 | 37 | healing-potions,potion-buffs |
| item:tool | 105 | 6 | 5 | 4 | 4 | items,mining-tools,tree |
| item:usable-other | 378 | 3 | 17 | 1 | 0 | bank-projectiles,eye-of-cthulhu,king-slime,liquid-buckets |
| item:weapon | 459 | 6 | 3 | 1 | 1 | bow-arrow-audio,bow-use,player-arrows,starter-melee |
| system:ui | 1 | 1 | 0 | 0 | 0 |  |
| system:draw | 49 | 49 | 1 | 0 | 0 | gore,night-enemies |
| system:save | 41 | 41 | 0 | 0 | 0 |  |
| methods:Chest | 47 | 0 | 3 | 3 | 0 | merchant-shop,travel-merchant |
| methods:Collision | 61 | 0 | 3 | 0 | 0 | forest-critter,starter-melee |
| methods:Framing | 8 | 0 | 1 | 0 | 0 | world-gen-terrain |
| methods:GameContent.ShopHelper | 22 | 0 | 1 | 1 | 0 | merchant-shop |
| methods:Gore | 13 | 0 | 3 | 0 | 0 | gore,night-enemies |
| methods:Item | 106 | 0 | 5 | 3 | 3 | item-throw,items,liquid-buckets,weapon-stats |
| methods:Main | 639 | 0 | 8 | 1 | 1 | dungeon-mechanic,dungeon-spike-ball,forest-guide-arrow,forest-night-enemies … |
| methods:NPC | 329 | 0 | 24 | 12 | 2 | angry-bones,cavern-enemies,cursed-skull,dark-caster … |
| methods:Player | 640 | 0 | 31 | 17 | 11 | bow-use,eye-of-cthulhu,forest-guide,healing-potions … |
| methods:Projectile | 234 | 0 | 3 | 2 | 2 | bank-projectiles,forest-guide-arrow,forest-guide-bow,player-arrows … |
| methods:Recipe | 76 | 0 | 1 | 0 | 0 | tree |
| methods:Utilities.UnifiedRandom | 8 | 0 | 3 | 2 | 0 | world-gen-plan,world-gen-terrain |
| methods:WorldBuilding.WorldGenerator | 5 | 0 | 3 | 3 | 0 | world-gen-plan |
| methods:WorldGen | 720 | 0 | 28 | 16 | 1 | homeless-npc,mining-tools,town-npc-ai,town-npc-spawn … |

## M1 路线缺口 Top 20（M1 成员仍在 data/unknown 的家族；首领优先，再按里程碑顺序、缺口数）

| # | 家族 | M1 成员 | 未覆盖 | 正在进行 | 例 |
|---|---|---|---|---|---|
| 1 | worldgen-pass | 106 | 105 | world-gen-terrain | pass:001 Dunes; pass:002 Ocean Sand; pass:003 Sand Patches |
| 2 | system:worldgen-runtime† | 21 | 18 | — | method:WorldGen::GenerateWorld; method:WorldGen::clearWorld; method:WorldGen::Reset |
| 3 | system:main-time† | 20 | 18 | — | method:Main::StopSlimeRain; method:Main::StopRain; method:Main::ChangeRain |
| 4 | system:main-update† | 44 | 44 | — | method:Main::DoUpdate; method:Main::UpdateAudio; method:Main::UpdateCreativeGameModeOverride |
| 5 | system:player-update† | 137 | 127 | — | method:Player::LockGamepadTileInteractions; method:Player::GamepadEnableGrappleCooldown; method:Player::ResizeHitbox |
| 6 | system:player-itemcheck† | 33 | 27 | — | method:Player::Fishing_GetBait; method:Player::ItemCheck_HandleMount; method:Player::ItemCheck_AutoReuseLogic |
| 7 | system:npc-update† | 30 | 22 | cavern-enemies,king-slime,rain-npcs,town-npc-ai,zombie-variants | method:NPC::UpdateAltTexture; method:NPC::UpdateNPC_CastLights; method:NPC::UpdateNPC_TeleportVisuals |
| 8 | npc-ai:3 | 78 | 51 | rain-npcs,zombie-variants | npc:-53 Skeleton [BigPantlessSkeleton]; npc:-52 Skeleton [SmallPantlessSkeleton]; npc:-51 Skeleton [BigMisassembledSkeleton] |
| 9 | npc-ai:5 | 26 | 24 | — | npc:-65 Hornet [BigHornetStingy]; npc:-64 Hornet [LittleHornetStingy]; npc:-63 Hornet [BigHornetSpikey] |
| 10 | npc-ai:2 | 15 | 13 | — | npc:-43 Demon Eye [DemonEye2]; npc:-42 Demon Eye [PurpleEye2]; npc:-41 Demon Eye [GreenEye2] |
| 11 | npc-ai:1 | 13 | 10 | rain-npcs | npc:-9 Yellow Slime; npc:-8 Red Slime; npc:-6 Black Slime |
| 12 | npc-ai:14 | 7 | 5 | cavern-enemies | npc:51 Jungle Bat; npc:60 Hellbat; npc:62 Demon |
| 13 | npc-ai:7 | 13 | 5 | town-npc-ai | npc:300 Mouse; npc:368 Traveling Merchant; npc:369 Angler |
| 14 | npc-ai:112 | 4 | 4 | — | npc:583 Pink Fairy; npc:584 Green Fairy; npc:585 Blue Fairy |
| 15 | npc-ai:64 | 4 | 4 | — | npc:355 Firefly; npc:358 Lightning Bug; npc:654 Lavafly |
| 16 | npc-ai:39 | 3 | 3 | — | npc:496 Giant Shelly; npc:497 Giant Shelly; method:NPC::AI@aiStyle=39 |
| 17 | npc-ai:6 | 3 | 3 | — | npc:10 Giant Worm; npc:39 Bone Serpent; method:NPC::AI_006_Worms |
| 18 | npc-ai:66 | 3 | 3 | — | npc:357 Worm; npc:448 Gold Worm; method:NPC::AI@aiStyle=66 |
| 19 | npc-ai:8 | 3 | 3 | — | npc:24 Fire Imp; npc:45 Tim; method:NPC::AI@aiStyle=8 |
| 20 | npc-ai:13 | 2 | 2 | — | npc:43 Man Eater; method:NPC::AI@aiStyle=13 |

† 系统家族：早期模块（Session/Desktop/Forest*/Movement 等）没有覆盖清单，这里的“未覆盖”包含已实现但未登记的方法；补登记见 scripts/registry/leaf-coverage.json。下一批派工建议见 `.lake/registry/next-batch.md`（`scripts/registry/next_leaves.py`）。

## 正在进行的模块（ASSIGNMENTS 最后一次提及为派出/进行/待复核/补，或叶会话 WIP 笔记）

- **accessory-movement**（verified）— .lake/root-brain/ASSIGNMENTS.md:57: - AccessoryMovement：3 个真实缺口加 23% 的 binade 拒绝，tile-light-sources 补，暂缓接线。
- **cavern-enemies**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:51: - 进行中：WorldGenTerrain（lighting-engine，之后收尾）、CavernEnemies+花岗岩 483（undergrounds）、RainNpcs（player-arrows，之后收尾）、Gnome（healing-potions，之后收尾）。
- **gnome**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:51: - 进行中：WorldGenTerrain（lighting-engine，之后收尾）、CavernEnemies+花岗岩 483（undergrounds）、RainNpcs（player-arrows，之后收尾）、Gnome（healing-potions，之后收尾）。
- **homeless-npc**（verified）— .lake/root-brain/ASSIGNMENTS.md:56: - HomelessNpc：缺口（QuickFindHome 在有效房间内的情形未覆盖），weapon-stats 补，暂缓接线。
- **king-slime**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:52: - 新派：ZombieVariants → mining-tools；TownNpcAI → town-npc-spawn；KingSlime → eye-of-cthulhu。
- **rain-npcs**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:51: - 进行中：WorldGenTerrain（lighting-engine，之后收尾）、CavernEnemies+花岗岩 483（undergrounds）、RainNpcs（player-arrows，之后收尾）、Gnome（healing-potions，之后收尾）。
- **town-npc-ai**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:52: - 新派：ZombieVariants → mining-tools；TownNpcAI → town-npc-spawn；KingSlime → eye-of-cthulhu。
- **world-gen-terrain**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:51: - 进行中：WorldGenTerrain（lighting-engine，之后收尾）、CavernEnemies+花岗岩 483（undergrounds）、RainNpcs（player-arrows，之后收尾）、Gnome（healing-potions，之后收尾）。
- **zombie-variants**（transcribed）— .lake/root-brain/ASSIGNMENTS.md:52: - 新派：ZombieVariants → mining-tools；TownNpcAI → town-npc-spawn；KingSlime → eye-of-cthulhu。

## 叶模块一览（按等级计数）

transcribed 94、verified 11、wired 10、accepted 0、unknown 40；共 155 个 `.lake/original-*` 目录。
- 已接线但没有 RELEASE+Root 复核（wired-unverified，81 个）：angry-bones、banks、candle-buffs、candle-interaction、candle-placement、chests、collision、combat-text、crafting、cursed-skull、cursor-item-icon、dark-caster、dungeon-mechanic、dungeon-slime、dungeon-spike-ball、forest-ambience、forest-bird、forest-chat-layout、forest-clock、forest-critter、forest-guide、forest-guide-arrow、forest-guide-bow、forest-guide-crafting、forest-guide-dialogue、forest-night-sky、forest-old-man-curse、forest-resident-night、forest-sky、forest-sky-lighting、forest-snail、forest-spawn、framing、gore、green-slime、hammer-foreground、held-item-light、item-sorting、item-throw、items、lightmap、lightmap-mono、liquid、liquid-buckets、liquid-render、mana-heat、mana-refill-effects、mining、mouse-cursor、night-enemies、npc-combat-text、old-slime、pickup-sound、placement、platform-framing、player-buff-bar、player-contact-text、player-death、player-equipment、player-hurt-effects、player-liquid-health、player-wet、rain-atmosphere、recipe-catalog、resident-text、scene-water-style、selected-item-state、snow-ice-effects、starter-melee、storage-rename、surface-night-spawn、tile-hit-effects、tile-light-mask、tree、wall-work、water-dust、waterfall-draw、world、world-item-liquid、world-time-phase、world-time-weather
- unknown（找不到对应 Lean 模块，多为审计/宿主目录，40 个）：bank-removal、basic-ground-effects-audit、bow-arrow-audio、candle-client-timelines、candle-hammer-audit、candle-placement-icon、candle-removal、character-save、chest-actions、chest-placement、client-asset-bootstrap-audit、death-dust-api、dungeon-music、forest-dialogue、forest-guide-grid、gravestone-integration、ground-dust-lifecycle、ground-dust-promotion、guide-shared-clock、health-client、health-combat-text、mana-refill-integration-audit、movement、pickup-caller-audit、player、player-death-client、player-equipment-client、player-equipment-rounding、player-hurt-client、player-rng、player-voice-file、snow-ice-client、spawn-luck、storage-restock、tile-hit-integration-audit、tile-npc-precedence、void-overflow、water-dust-api、workbench-hover、world-save

## 覆盖映射的来源与未解析项

覆盖（哪个叶覆盖哪些条目）来自 `.lake/registry/leaf-coverage.auto.json`、`scripts/registry/leaf-coverage.json`；没有列进去的叶不提升任何条目。
未解析的覆盖项 58 条（见 registry.json `coverageUnresolved`）。
