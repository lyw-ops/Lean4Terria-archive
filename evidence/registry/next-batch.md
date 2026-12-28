# 下一批建议模块（next_leaves.py，清单 2026-11-20 16:10；候选 94 个，取前 8 个）

正在进行（不重复派）：accessory-movement、cavern-enemies、gnome、homeless-npc、king-slime、rain-npcs、town-npc-ai、world-gen-terrain、zombie-variants
因进行中的叶正在转写同一 AI 而暂缓的家族：npc-ai:1（rain-npcs，M1 待覆盖 10）；npc-ai:14（cavern-enemies，M1 待覆盖 5）；npc-ai:3（rain-npcs,zombie-variants，M1 待覆盖 51）；npc-ai:7（town-npc-ai，M1 待覆盖 5）

## 1. OriginalAddBuriedChest（methods:WorldGen）

- **模型档位**：Opus（IL 5232 条指令 > 2500）
- **验证档位**：整数为主：单架构（arm64）+ ≥10 个负控（floatOps 30 / 指令 5232（0.006））
- **依赖状态**：依赖已满足

```text
任务：OriginalAddBuriedChest  （叶目录 .lake/original-add-buried-chest/）
共享辅助方法（5232 条 IL 指令），被 3 个待派家族需要
原版方法：WorldGen::AddBuriedChest
被这些模块需要：pass:060, pass:061, pass:062
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalAddBuriedChest.lean（+ 同名子目录）与 .lake/original-add-buried-chest/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 方法的所有分支在语料中至少出现一次；按调用方的真实参数分布生成 case；
  - 负控按验证档位：整数为主：单架构（arm64）+ ≥10 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 2. OriginalNpcAiFloatingEye（npc-ai:2）

- **模型档位**：Sonnet（机械类（IL 1743 条指令））
- **验证档位**：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控（floatOps 439 / 指令 1743（0.252））
- **依赖状态**：依赖已满足

```text
任务：OriginalNpcAiFloatingEye  （叶目录 .lake/original-npc-ai-floating-eye/）
家族：npc-ai:2；M1 待覆盖成员 12 个；家族共 13 个基础类型
原版方法：NPC::AI_002_FloatingEye
覆盖成员：npc:-43 Demon Eye [DemonEye2]；npc:-38 Demon Eye [CataractEye2]；npc:190 Demon Eye；npc:-39 Demon Eye [SleepyEye2]；npc:191 Demon Eye；npc:-40 Demon Eye [DialatedEye2]；npc:192 Demon Eye；npc:-41 Demon Eye [GreenEye2]；npc:193 Demon Eye；npc:-42 Demon Eye [PurpleEye2]；npc:317 Demon Eye；npc:318 Demon Eye
同家族已有叶（复用其接口，不重做）：forest-night-enemies, night-enemies
依赖（IL 调用，已满足）：NPC::TargetClosest（verified）
随本模块一起转写的私有辅助方法：NPC::DespawnEncouragement_AIStyle2_FloatingEye_IsDiscouraged, NPC::EncourageDespawn
写入范围：Lean4Terria/OriginalNpcAiFloatingEye.lean（+ 同名子目录）与 .lake/original-npc-ai-floating-eye/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个成员 netID/type 都有独立语料段（出生 + 连续更新 ≥600 帧，含转向/落地/受击分支）；
  - 负控按验证档位：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 3. OriginalWorldGenDunesOceanSand（worldgen-pass）

- **模型档位**：Sonnet（机械类（IL 491 条指令））
- **验证档位**：整数为主：单架构（arm64）+ ≥10 个负控（floatOps 22 / 指令 491（0.045））
- **依赖状态**：依赖已满足

```text
任务：OriginalWorldGenDunesOceanSand  （叶目录 .lake/original-world-gen-dunes-ocean-sand/）
家族：worldgen-pass；M1 待覆盖成员 2 个
原版方法：WorldGen/<>c.<AddPasses>b__285_1, WorldGen/<>c.<AddPasses>b__285_2
覆盖成员：pass:001 Dunes（IL 205 行）；pass:002 Ocean Sand（IL 286 行）
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalWorldGenDunesOceanSand.lean（+ 同名子目录）与 .lake/original-world-gen-dunes-ocean-sand/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个 pass 用原版跑到上一 pass 的世界快照作输入，≥3 个种子（含小世界）整图 tile/wall/liquid 逐位一致；
  - 负控按验证档位：整数为主：单架构（arm64）+ ≥10 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 4. OriginalProjAiStyle14（proj-ai:14）

- **模型档位**：Sonnet（机械类（IL 2346 条指令））
- **验证档位**：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控（floatOps 416 / 指令 2346（0.177））
- **依赖状态**：依赖已满足

```text
任务：OriginalProjAiStyle14  （叶目录 .lake/original-proj-ai-style14/）
家族：proj-ai:14；M1 待覆盖成员 1 个；家族共 29 个基础类型
原版方法：Projectile::AI@aiStyle=14（Projectile.AI 内联分支：lk il Terraria.Projectile AI 后按 aiStyle 截取）
覆盖成员：proj:50 Glowstick
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalProjAiStyle14.lean（+ 同名子目录）与 .lake/original-proj-ai-style14/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个成员 netID/type 都有独立语料段（出生 + 连续更新 ≥600 帧，含转向/落地/受击分支）；
  - 负控按验证档位：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 5. OriginalNpcAiStyle64（npc-ai:64）

- **模型档位**：Sonnet（机械类（IL 1230 条指令））
- **验证档位**：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控（floatOps 129 / 指令 1230（0.105））
- **依赖状态**：依赖已满足

```text
任务：OriginalNpcAiStyle64  （叶目录 .lake/original-npc-ai-style64/）
家族：npc-ai:64；M1 待覆盖成员 3 个；家族共 4 个基础类型
原版方法：NPC::AI@aiStyle=64（NPC.AI 内联分支：lk il Terraria.NPC AI 后按 aiStyle 截取）
覆盖成员：npc:355 Firefly；npc:358 Lightning Bug；npc:654 Lavafly
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalNpcAiStyle64.lean（+ 同名子目录）与 .lake/original-npc-ai-style64/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个成员 netID/type 都有独立语料段（出生 + 连续更新 ≥600 帧，含转向/落地/受击分支）；
  - 负控按验证档位：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 6. OriginalWorldGenWavyCavesGenerateIceBiome（worldgen-pass）

- **模型档位**：Sonnet（机械类（IL 440 条指令））
- **验证档位**：整数为主：单架构（arm64）+ ≥10 个负控（floatOps 13 / 指令 440（0.030））
- **依赖状态**：依赖已满足

```text
任务：OriginalWorldGenWavyCavesGenerateIceBiome  （叶目录 .lake/original-world-gen-wavy-caves-generate-ice-biome/）
家族：worldgen-pass；M1 待覆盖成员 2 个
原版方法：WorldGen/<>c.<AddPasses>b__285_14, WorldGen/<>c.<AddPasses>b__285_15
覆盖成员：pass:014 Wavy Caves（IL 129 行）；pass:015 Generate Ice Biome（IL 311 行）
依赖（IL 调用，已满足）：无
随本模块一起转写的私有辅助方法：WorldGen::WavyCaverer
写入范围：Lean4Terria/OriginalWorldGenWavyCavesGenerateIceBiome.lean（+ 同名子目录）与 .lake/original-world-gen-wavy-caves-generate-ice-biome/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个 pass 用原版跑到上一 pass 的世界快照作输入，≥3 个种子（含小世界）整图 tile/wall/liquid 逐位一致；
  - 负控按验证档位：整数为主：单架构（arm64）+ ≥10 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 7. OriginalProjAiStyle2（proj-ai:2）

- **模型档位**：Opus（IL 2597 条指令 > 2500）
- **验证档位**：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控（floatOps 375 / 指令 2597（0.144））
- **依赖状态**：依赖已满足

```text
任务：OriginalProjAiStyle2  （叶目录 .lake/original-proj-ai-style2/）
家族：proj-ai:2；M1 待覆盖成员 1 个；家族共 41 个基础类型
原版方法：Projectile::AI@aiStyle=2（Projectile.AI 内联分支：lk il Terraria.Projectile AI 后按 aiStyle 截取）
覆盖成员：proj:3 Shuriken
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalProjAiStyle2.lean（+ 同名子目录）与 .lake/original-proj-ai-style2/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个成员 netID/type 都有独立语料段（出生 + 连续更新 ≥600 帧，含转向/落地/受击分支）；
  - 负控按验证档位：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 8. OriginalNpcAiStyle39（npc-ai:39）

- **模型档位**：Opus（IL 3068 条指令 > 2500）
- **验证档位**：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控（floatOps 395 / 指令 3068（0.129））
- **依赖状态**：依赖已满足

```text
任务：OriginalNpcAiStyle39  （叶目录 .lake/original-npc-ai-style39/）
家族：npc-ai:39；M1 待覆盖成员 2 个；家族共 5 个基础类型
原版方法：NPC::AI@aiStyle=39（NPC.AI 内联分支：lk il Terraria.NPC AI 后按 aiStyle 截取）
覆盖成员：npc:496 Giant Shelly；npc:497 Giant Shelly
依赖（IL 调用，已满足）：无
写入范围：Lean4Terria/OriginalNpcAiStyle39.lean（+ 同名子目录）与 .lake/original-npc-ai-style39/；不改共享文件，不跑共享 Lake。
流程：.lake/root-brain/LEAFKIT.md（lk il → capture → build/replay → negatives → release → verify）。
关闭标准：
  - 每个成员 netID/type 都有独立语料段（出生 + 连续更新 ≥600 帧，含转向/落地/受击分支）；
  - 负控按验证档位：浮点密集：双架构（arm64 + x86_64）+ ≥15 个负控；全部 DETECTED 或在 leaf.json 声明等价/缺口；
  - lk release 写出 RELEASE.json（leafkit/1），lk verify 结论 ACCEPT 或 ACCEPT-WITH-NOTES；
  - INTERFACE.md 写清接线入口与前置条件，REPORT.md 写清范围、限制和原版怪癖。
```

## 其余候选（86 个，按同一规则排序的前 12 个）

- OriginalNpcAiStyle66（npc-ai:66，M1 待覆盖 2，依赖已满足）
- OriginalNpcAiStyle8（npc-ai:8，M1 待覆盖 2，依赖已满足）
- OriginalWorldGenJungleTreesFloatingIslandHouses（worldgen-pass，M1 待覆盖 2，依赖已满足）
- OriginalWorldGenWallVarietyLifeCrystals（worldgen-pass，M1 待覆盖 2，依赖已满足）
- OriginalNpcAiButterflies（npc-ai:65，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle13（npc-ai:13，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle17（npc-ai:17，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle22（npc-ai:22，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle42（npc-ai:42，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle67（npc-ai:67，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiStyle91（npc-ai:91，M1 待覆盖 1，依赖已满足）
- OriginalNpcAiTransformBoundNPC（npc-ai:0，M1 待覆盖 1，依赖已满足）

## 系统家族（不自动派：先补覆盖映射，再拆模块）

这些家族的方法大多已被早期模块（Session/Desktop/Forest*）部分实现，但这些模块没有 RELEASE 覆盖清单，自动派工会重复。先在 scripts/registry/leaf-coverage.json 里补登记，再让派工器拆。
- system:player-update：127/137 个方法仍是 data/unknown
- system:draw：48/49 个方法仍是 data/unknown
- system:main-update：44/44 个方法仍是 data/unknown
- system:save：41/41 个方法仍是 data/unknown
- system:player-itemcheck：27/33 个方法仍是 data/unknown
- system:npc-update：22/30 个方法仍是 data/unknown
- system:worldgen-runtime：18/21 个方法仍是 data/unknown
- system:main-time：18/20 个方法仍是 data/unknown
- system:proj-update：9/13 个方法仍是 data/unknown
- system:ui：1/1 个方法仍是 data/unknown
