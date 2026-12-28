# 主会话 B 进度（一行一阶段）

- 2026-11-20 00:50 阶段1 光照：新建 OriginalLightingRuntime(+Tables)，组装 Engine/TileLightSources/Mask/LightMap；真实 seed42 世界联合原版对照（真 Lighting.LightTiles/GetColor，Mono arm64+x86_64）v1 28 次调用 29189 格 0 mismatch，夹具 v2 11514 格 0 mismatch；负控见 lighting/negatives。挂接点 S01 OPEN（Session/Desktop 由 A 改）。MapExploration 未接（缺 GetTileBaseOption），导出请求原样返回。
- 2026-11-20 01:30 阶段2 物品动作：新建 OriginalPlayerActions（镐分发 + QuickHeal/QuickMana 键门）；叶语料经适配层重跑：镐 4544/4544、680/680，药水 467 场景全过；适配层负控 5/6 检出（1 个语料缺口）。挂接点 S02 OPEN（需先统一 HitTile 表）。
- 2026-11-20 01:50 暂停：磁盘写满期间 macOS 把 ~/Documents 下文件逐出到 iCloud（dataless）。读取这些文件会阻塞到 iCloud 重新下载，所以构建和采集都卡住了。受影响的有 Lean4Terria/ 下 8 个源文件（OriginalPlayerHurtEffects/HurtText、PlayerArmorDraw/Tables、StorageRename/Keyboard 等），.lake 前 3 层约 2097 项。我和另一会话（original-potion-buffs）的 capture 都卡在 Probe.runtimeconfig.json 上。需要用户处理：在 Finder 对仓库目录选「立即下载」或「保持下载」，或者关闭「优化 Mac 存储空间」。B 没有改系统设置。光照 v3 夹具采集和 build-a1 事后收据仍在后台等待，完成后结果会写在各自目录。
- 2026-11-20 02:05 S01 按 Root 转达补充：drawGuideDust 的 packedLight 与 drawRain 的 packed 一并切换；runtime 新增 packedValue（PackedValue 字节序），源码 hash 变为 7deffb87…，build-j4 重跑 v1/v2 对原版录制仍 0 mismatch。
- 2026-11-20 03:20 阶段3 投射物：新建 OriginalProjectiles（1000 槽池/slotGenerations/升序更新，κ 承载 A 的其他投射物）+ useBow；BowUse 语料 27 例与 PlayerArrows 语料 39 例经池全过（两架构）；新增原版多箭语料 3 例 10 箭 60 刻全过；负控 3 检出、2 存活（CombatText 通道未覆盖、满池活箭不可达）、1 无效。S03 OPEN。
- 2026-11-20 03:50 阶段4 武器数值：PlayerActions 加 weaponItem/bowFor/weaponNumbers；BowUse 语料改由 bowFor 生成前缀弓（17、65）并逐项比原版，27 例两架构全过；负控 3/3 检出；阶段2 镐/药水语料在新源码下重跑仍全过。S04 OPEN。
- 2026-11-20 04:30 阶段5 角色绘制：新建 OriginalPlayerDrawRuntime(+Tables，原版表生成，剔除探针替身 eyelid)；六份 ArmorDraw 原版语料经运行时 context/drawArmor 全过（642/167/1024 与叶一致，表与语料头一致）；负控 3/4 检出（未知物品守卫不可达）。S05 OPEN。
- 2026-11-20 04:45 TestsPlayer.lean 交付（12 项原版期望回归，build-t2 通过），S00 待 A 加 lakefile。阶段1–5 均完成到「B 自有文件 + 叶语料经 B 入口重跑 + 跨模块原版对照」；正式入口（State.step/stepClient/drawLighting）级回放要等 A 处理 S01–S05 后才能做。
- 交接：B 新文件（未提交）= OriginalLightingRuntime(+Tables)、OriginalPlayerActions、OriginalProjectiles、OriginalPlayerDrawRuntime(+Tables)、TestsPlayer.lean；证据与脚本在 .lake/main-b/<lighting|actions|projectiles|playerdraw|tests>，各有 INTERFACE.md；冻结哈希 FROZEN-SHA256.txt。已知缺口：minimap 写入（GetTileBaseOption 未转译）、工作线程 Main.rand 为声明策略、CombatText 通道下线程化与满池活箭无原版语料、快捷键交错按键、weaponNumbers 无会话级对照、ArmorDraw immuneAlpha shadow>0 未覆盖。
- 2026-11-20 05:30 S01 producer：新建 OriginalLightingRuntime/Statics（demonTorch/shimmerDarken/timeForVisualEffects），原版 StaticsProbe 1421 记录两架构 0 mismatch，负控 3/3；jellyfishCageMode 需 AnimateTiles_CritterCages 整段 owner（218 处 Main.rand），已记入 S01。
- 2026-11-20 06:20 PotionBuffs：PlayerActions 加 buffUpdate/useBuffPotion/.buffPotion；叶语料 20335 帧两架构 0 失败（与叶 replay-r9 一致）；负控 2/2（一次驱动未计数的无效结果保留）；旧语料重链全过。S06 OPEN。
- 2026-11-20 06:40 光照 v3 夹具重新采集（旧的卡在 iCloud 读取，已停并留 STALE-NOTE）0 mismatch；wall-paint 负控检出；光照负控合计 12/13（唯一存活为原版不可观测的 sceneMetrics 标志）。AccessoryMovement 尚未发布，未接。
- 2026-11-20 06:50 Root 复核 PotionBuffs：直接接受（无说明，40/40 负控）；B 的接线（S06）不变，INTERFACE 已更新复核状态。
- 2026-11-20 07:10 .lake→.lake.nosync 符号链接后：B 的两份 safeio.py 的 checked() 会拒绝 ROOT（abspath 不解析链接）；已改为 resolve() 真实路径（防别名检查保留），statics 采集复测与之前原版输出逐字节一致。其他叶目录的 safeio 副本应有同样问题，已报告 Root。
- 2026-11-20 08:00 AccessoryMovement：PlayerActions 加 accessoryFrame/accessoryMovementCovers；叶 6 份语料经 B 入口与叶 replay-r10 逐字节一致（99,696 帧）；负控 gate-rejects-air 存活（语料无空槽）。S07 OPEN。A 已完成 S00/S01/S02/S05（B-ZONE 已开），S03 进行中。
- 2026-11-20 08:40 克眼召唤物品：PlayerActions .bossSpawner 43 + 子文件 BossSpawners.useSuspiciousEye；克眼叶 4 份语料经 B 入口全过（召唤 6+33 例/架构），负控 2/2。S08 OPEN。
- 2026-11-20 09:00 Root 复核：MiningTools v2 接受（源码未变，已接的即此版）；EoC 物品召唤可接（S08 不变）；AccessoryMovement 暂不接 → B 已从 OriginalPlayerActions 撤出 accessoryFrame（代码存 accessories/WITHDRAWN-…），S07 改 ON HOLD；撤出后重建并重跑各动作语料（见 recheck/）。
- 2026-11-20 09:15 撤出后复查（recheck/build-r1）：tests-player 12/12；镐 4544/4544、680/680；回血/回蓝 467；弓 27 例；增益药水 0 失败；克眼 main+terrain 全过。

## 检查点 2026-11-20T03:15:25Z（用户指示暂停；无进行中的构建/采集）
B 源码哈希（均未提交）：
  7deffb879a1f70b34100a126b5cc8929a0b3419c60c2c72aff701f523e2dccf2  Lean4Terria/OriginalLightingRuntime.lean
  a2497a262eed3cfcceb29cdb0bf4e734122dc26436e3456bb3b5ac3ed7da5505  Lean4Terria/OriginalLightingRuntime/Tables.lean
  4bb81e001a2c92acf7c108442b8e509d91b6cf90e8f09243a2821553af01d19e  Lean4Terria/OriginalLightingRuntime/Statics.lean
  f4a3c7d49e0c5e3182255128e6d27df41f355e4155798f3e1cef3a0925b89ed7  Lean4Terria/OriginalPlayerActions.lean
  ec13e72371996eeea7ea79fa7a8e62b1f1d911bf6e14b4e93118fc626fafd624  Lean4Terria/OriginalPlayerActions/BossSpawners.lean
  e0a7296b9f6ffe52c51997440f0884097be40973f0ad04218494ca456be73278  Lean4Terria/OriginalProjectiles.lean
  52d3b6a1188f3d5951bf22c1ffb093d4f5db408bf15697d2fe8c481e0a8c9ab6  Lean4Terria/OriginalPlayerDrawRuntime.lean
  cf7498ba0f6f1932bf4a6859cd6894f5aecc5668bb8758ac452c54e5da63b704  Lean4Terria/OriginalPlayerDrawRuntime/Tables.lean
  dfd0a7aa3ec9e889c372c66eaf6c189b2e1f09803cac5d66f8244bcbe141030b  TestsPlayer.lean
已完成：阶段1 光照（+Statics producer）、阶段2 镐/快捷回血回蓝、阶段3 投射物池+弓、阶段4 武器数值、阶段5 盔甲绘制、增益药水、克眼召唤物品；各自叶语料经 B 入口重跑全过，跨模块原版对照见各 INTERFACE。A 已落 S00/S01/S02/S05。
待做：S03（A 进行中）、S04、S06、S08 等 A 开 B-ZONE；S07 AccessoryMovement ON HOLD（等 Root 重新接受，代码在 accessories/WITHDRAWN-…）；jellyfishCageMode 需 AnimateTiles_CritterCages 整段 owner；S06 落地后可把光照 nightVision 接到增益药水；已知覆盖缺口见各 INTERFACE「Limits」与负控存活项。

## B 第 2 代检查点 2026-11-20（上下文到 40% 收尾）
- 已在 B-ZONE 内接线（未提交）：S03 弓音分割点（useBowAudible = BowUse v2 itemCheckM + playUseSound）、PlayerArrows v2 命中/死亡/Dig 音；S06 药水（potionEffects 在会话唯一的 buff 槽上、免疫循环、Regeneration→lifeRegen、Shine→AddLight、Night Owl→光照 nightVision、Mining→镐、Archery→弓、useBuffPotionItem + Item_3 音、未消费效果进 equipmentBoundaries 报告）；S08 克眼物品（门控 + 通用计时 + 白天分支；夜间停在 boundary 等 A 的 State.placeEyeOfCthulhu）。细节见 SOCKET-REQUESTS.md 末尾“B2 自改记录”与 S03/S06/S08 状态行。
- OriginalPlayerActions.lean 新哈希 cb56c537…（加 useBowAudible、potionEffects、potionEffectBoundaries）。
- 构建：build-2 中 Session/Combat/PlayerActions 带 B2 改动编译通过，只剩 Desktop 一处 try/catch，已改；build-3 卡在 A2 正在编辑的区外代码（Session 929 `let scoped`、3034 `bossChats`），Desktop 修复未复验。日志 .lake/main-b2/。
- 未做（交接给下一代 B）：① A2 修好后复跑 `lockf -k .lake/root-brain/build.lock lake build Lean4Terria.OriginalDesktop`；② 正式入口级重跑叶语料：药水语料改写 .lake/main-b/potionbuffs/ActionsPotionBuffReplay.lean 去驱动 State.step（持有 288–305 于槽，held+target，比 health 槽/potionStats/itemUse），弓（PoolBowReplay、bow-arrow-audio audible 语料经 useBowAudible）、克眼（BossReplay 白天/门控例）；③ dev 回归（g02-runtime/captures-2.txt，EXE=DeathReplay，约 13 分钟）+ full test + tests-player；④ S04 只需正式入口复跑（A 已 DONE）；⑤ A2 落 Item_5 voice 与 placeEyeOfCthulhu 后补接；⑥ S07 仍 ON HOLD。

## B 第 3 代（main-b3）2026-11-20 晚
- ① Session/Desktop 用锁构建通过（.lake/main-b3/build-*.log）。
- ⑤ placeEyeOfCthulhu 已接：B-ZONE projectiles-bow `useSuspiciousEyeItem` 夜间分支 → A 的 `combat.eyeEnv`/`eyeSpawnTiles` + 叶 `useSuspiciousEye` + `State.placeEyeOfCthulhu`；边界：可闻 roar（无后端）、NPC 槽满。Item_5 native voice 仍待 A。
- ② 正式入口回放（驱动 State.step / stepClient，真实世界 start，源码 .lake/main-b3/entry/*.lean，日志 entry/final-*.log，两架构一致）：
  - 药水 EntryPotionReplay：12,362 帧 0 失败（drinks 183、consumptions 202、lights 2294、Cursed 按下 361）；非入口可达：addbuff 240、fulldrink 60、paused 11、非 20×42 身体、初始 reuseDelay/altFunctionUse≠0（探针模糊态）；已计数的限制：pendingItemReuse 无会话字段（31 帧）、原版喝完最后一瓶后保持 type+stack 0 到动画结束而会话立即清空（1147 帧，可能影响手持物绘制，待查）。
  - 克眼 EntryBossReplay：白天/门控 2 例通过（不消耗、不放眼、不比空手多抽）；夜间 4+33 例在真实世界上为 sanity（放眼、itemTime 45、消耗 1），非原版对照。
  - 弓 EntryBowReplay：BowUse 835 帧 18 发、bow-arrow-audio 873 帧 14 发、11 次 Item_5 音量/声像全过；流抽样计数 0 不符（需 A 的 S09，已落）。不在入口：弹药节省/箭袋/archery 标志、反重力、Flaming Arrow（文档边界）。
- 入口回放发现并修复（B-ZONE）：Cursed 时药水按下未传给叶（S06）；S06/S08 文档“非弓不抽 Next(3)”错误，已更正。发现 A 侧：弓帧 Next(3) 双抽 → S09（A2 已修）。
- ③ captures-2：84/85（仅 death_lava_coins），在含 B3 改动与 S09 的 23:16 构建上。full test 被 A2 区外未完成代码（Session 2398 `state.tileHitContext`）挡住，见 .lake/main-b3/retry.log / full-test-b3.log。

### B3 补充（Root 23:5x 来信后）
- 末瓶药水 stack-0 限制已查（未改代码）：`PlayerDrawLayers.DrawPlayer_27_HeldItem`（.lake/original-starter-melee/1.4.5.8/integrated/DrawPlayer_27_HeldItem.il）不读 `Item.stack`，门控只有 JustDroppedAnItem、IsAllowedToHoldItems、`heldItem.type`、`itemAnimation > 0 && useStyle != 0`（IL_0128..0142）等。所以原版喝掉最后一瓶后，余下动画帧（potions useAnimation 17）仍在嘴边画出药瓶；会话 `useBuffPotionItem` 把槽写成 `none`，这些帧不画。用例：EntryPotionReplay 的“native stack-0 held potion”计数（12,362 帧中 1147 帧）即这些帧。修法待定（B-ZONE projectiles-bow 内可保留 `some {stack with count := 0}` 到 itemAnimation 归零再清，但要先查会话里假设 count > 0 的读者：mouseItem 过滤、背包 UI、存档、拾取合并等），建议作为单独任务带 Desktop 截帧验收。
- S07（AccessoryMovement，Root 23:1x 已解除 HOLD，正式源 ecdb1819…）交下一代 B，步骤：
  1. 读 .lake/original-accessory-movement/INTERFACE.md（新版：StepConveyorBelt、ResizeHitbox 浮点往返已精确建模）与 RELEASE.json，核对正式源 sha256。
  2. 以 .lake/main-b/accessories/WITHDRAWN-accessoryFrame-snippet.lean 为底，按新 INTERFACE 改写后放回 Lean4Terria/OriginalPlayerActions.lean（accessoryFrame / accessoryMovementCovers），私有构建 + ActionsAccessoryReplay 经 B 入口重跑叶全部语料（叶现为 10 组），与叶 replay 逐字节一致，两架构。
  3. 会话挂接：玩家移动在 A 的 OriginalSession（无 B-ZONE）。先在 SOCKET-REQUESTS 的 S07 条下请 A 开区（位置与签名见 S07 原申请：饰品槽 3..7 全在 covers 内时本帧移动切片走 accessoryFrame，否则旧路线 + boundary；fallDamage → 现有 Player.Hurt；doubleTapDash 取 DashControl；注意 finishOnFootWith 的 ±16 钳制只属坐骑 49）。
  4. 正式入口回放：仿 .lake/main-b3/entry/EntryPotionReplay（State.step，真实世界 start，每帧比对）写 EntryAccessoryReplay；注意入口处 Player.Update 其他抽样（见 main-b3 的“空手同帧”计数法）。
  5. captures-2（A3 建议用仓库路径副本 captures-3.txt）、full test、tests-player；SOCKET-REQUESTS 写 S07 DONE；按 LEAFKIT 6.5 清理并回报。
