# 雨天 NPC：与原版 1.4.5.8 的逐位对照

新叶模块：[`Lean4Terria/OriginalRainNpcs.lean`](../../Lean4Terria/OriginalRainNpcs.lean)。其他文档：
- 接口：[INTERFACE.md](INTERFACE.md)；
- 失败与诊断：[FAILURES.md](FAILURES.md)；
- 哈希绑定：RELEASE.json。

## 原版路径怎样确定

1. **出生。** IL 中三个类型都有专门分支：
   - `SetDefaults` IL_7137..7274；
   - −54/−55 来自 `SetDefaultsFromNetId` IL_1e44 / IL_1ee1。
2. **AI。** 用常量折叠工具 [tools/reach.py](tools/reach.py) 对 `AI_003_Fighters` 分别以 type 3 和 223 折叠，两者可达的调用与未决分支相同，唯一的 223 专属差别是 IL_7b42 的速度 1.05。所以本叶照 3 号路径（已发布 `OriginalNightEnemies`）的结构重写。
   - 飞鱼：`NPC.AI` IL_25aaa..IL_26867（aiStyle 44）。
   - 雨伞史莱姆：`AI_001_Slimes` 以 type 225 折叠。
3. **HitEffect。** 共 57600 行，按类型常量定位到僵尸族块（IL_17e…、碎片 IL_18f71）、224 共享块（IL_13434、碎片 IL_13b4a）和 225 块（IL_f99b）。
4. **掉落。** 起点是 `ItemDropDatabase` 的注册 IL：
   - 225 的规则是 `Common(1243, 45).OnFailedRoll(Gel(1, 2, 6))`；
   - `Gel` 是 `DropBasedOnExtraGel`，Classic 下取第一条规则。
   
   反射转储没有读到自动属性 `<ChainedRules>k__BackingField`，所以凝胶最初看不到来源。
5. **飞鱼追击计时。** 原先一度翻译反了，用一次仅诊断的运行（mono-arm64-qq_dx46n，逐帧记录 `CanHit`）确认：IL_25ed4 之后是 `brfalse` 跳到递减分支，即视线畅通时重置为 90。

## 原版宿主

- **宿主构成**：与 BowUse、PlayerArrows 相同：
  - Mono 6.13 的 `Terraria.bin.osx`（APFS 克隆），加上**未修改**的 `Terraria.exe` 克隆；
  - 只用反射，在沙箱中运行；
  - 运行前后核对安装二进制和真实存档的哈希。
- **探针 [RainProbe.cs](RainProbe.cs)**：先调用 `Initialize_TileAndNPCData1/2`，再填充掉落与图鉴数据库。只为 `FindFrame` 提供带 xnb 实际尺寸的 NPC 贴图资源。
- **每个场景先 Reset**：
  - 清空 NPC、尘、碎片、物品、文字数组；
  - 清 `NPC.spawnSlotProtected`、`BannerSystem.killCount`、`NPC.noSpawnCycle`（游戏循环会推进这三项，探针不跑游戏循环）。
- **逐帧用例**：在 `SwapRandom("UpdateNPCs")` 下调用真实的 `NPC.UpdateNPC(i)`。
- **受击**：在 `SwapRandom("UpdatePlayers")` 下调用真实的 `NPC.StrikeNPC`。
- **接触**：调用真实的 `Player.Update_NPCCollision`。
- **自然出生**：在 `SwapRandom("SpawnNPCs")` 下调用真实的 `Main.UpdateWorld_SpawnNPCs`。NPC.SpawnNPC 内部切换到 "SpawnNPC" 流，探针逐帧记录它的全部原始样本。
- **自然世界**：1400×600 平地，第 150 行是草皮，`worldSurface` 为 200，玩家在中央，下雨，夜间与白天各一组。
  - 雨天 NPC 出生后暂停生成，跟踪 240 次真实更新，然后移除；
  - 其他出生立即移除。

## 结果

正式语料：arm64 是 `mono-arm64-m2turv9v`，x86_64（Rosetta）是 `mono-x86_64-tcc7vjok`，两份逐字节相同（c45ce98f…）。绑定构建 b13 的回放汇总在 `runs/`：

| 类别 | 覆盖 | 原版结论（Lean 逐位一致） |
|---|---|---|
| 出生 | 5 个 net ID | 尺寸、生命、伤害、防御、价值、击退抗性按 scale 取整；`timeLeft` 937；`Bottom = (x, y)` |
| 逐帧 | 14 个用例 2705 帧，121840 项字段检查 | 雨中僵尸：夜走撞 3 格墙后跳过、小号与大号、白天游荡与消失计时、嵌入地面出生后第一帧上台阶；飞鱼：追击、两条同时、追击计时；雨伞史莱姆：跳跃与空中下落。随机流、帧、`gfxOffY`、`timeLeft` 全部一致 |
| 受击与死亡 | 213 次（逐帧中 13 次，加上 5 个 net ID 各 40 个种子的击杀），203 次死亡 | 8768 个尘、728 个碎片的槽位、位置、速度、尺寸全部一致；受击随机流一致 |
| 掉落 | 630 件 | 282 ×162、铜/银币 417、凝胶 ×37、雨帽/雨衣 6、216 ×3、4021 ×1、1243 ×4；数量、前缀、位置、速度一致 |
| 接触 | 3 种 × 2 个位置 | 玩家生命、无敌、击退速度、血尘、随机流一致 |
| 自然出生 | 9019 帧 SpawnNPC，10814 个原始样本，24 次出生 | 由已发布 `OriginalForestSpawn.attempt` 逐帧重放（雨夜经 `resumeRainyNight` 接上已发布的 `OriginalSurfaceNightSpawn`）：<br>• 夜间 223 ×5、−55 ×1；<br>• 白天 224 ×2、225 ×4；<br>• 另有 −39、191、590、186、189、194、−37、−28、299 等其他出生，选型和锚点一致。<br>12 个雨天 NPC 出生后跟踪 2880 次更新，115680 项字段检查全部一致 |

## 负控

单点变异覆盖出生、三种 AI、帧、受击效果、碎片、掉落和接触。每个变异都用私有构建产出真实的可执行文件，再对正式语料回放。

**r1：26/26 检出**，没有构建失败，也没有存活（`controls/r1/results.json`）。每个变异的首个失败点记在 `controls-r1.log`，例如：
- 去掉 timeLeft 的 1.25 倍：出生时即检出；
- 飞鱼追击计时条件取反：在 fish-chase 第 2 帧检出；
- 凝胶不再依赖 1243 掷失败：在 225 种子 503 的掉落数上检出。

## 已知限制

见 INTERFACE.md 的“边界”和“集成缺口”。−54（小号）在自然出生中没有出现；它的出生、逐帧、击杀和接触有专门用例覆盖。

## leafkit/1 重新发布（2026-11-20 晚）

旧发布（`builds/b13`、`mono-arm64-m2turv9v` 等）是自建脚本的旧结构，`lk verify` 判为 INCOMPLETE（427 个值未绑定，回放不运行）。
本次按 leafkit/1 重新走了一遍，正式源 `Lean4Terria/OriginalRainNpcs.lean` 一字未改：

- **探针**：`Probe.cs` 把旧 `RainProbe.cs` 原样包进 `Probe.Legacy`（逻辑不变，只去掉 Main、把文档在内存里交出）。旧文档的每个 run / extras 条目成为一条记录（33 条）：
  `in = {p, sec, n}`，`out` = 文档片段。`lk capture` 在 arm64 与 x86_64（Rosetta）各采一次，两份语料逐字节相同（sha256 `48a52ae5…`）。
- **回放**：`Replay.lean` 由旧 `ReplayRainNpcs.lean` 改来，只改了入口：读 `.gz` 语料、把记录拼回旧文档、其余比较逻辑不变；
  stdout 只有一行 `PASS all: {…计数…}`，其余进度输出走 stderr。新语料的计数与旧发布完全一致：
  14 个逐帧用例 2705 帧、213 次受击（203 死亡）、8768 尘、728 碎片、630 掉落、6 次接触、自然出生 9019 帧 / 24 次出生 / 12 个后续跟踪 2880 次更新。
- **负控**：旧 26 个 `ctl-r1-*` 原样转成 `negatives.json`（old/new），由 `lk negatives` 重新构建并在两个架构上回放：**26/26 检出**。
- **tier**：`float`（Float32 密集，arm64 + x86_64，≥ 15 个负控，涵盖 8 个类别）。
- 旧的 `builds/b01..b13`、`mono-*` 目录和 `controls/r1` 属于旧发布的证据或可重建产物，处置见 `DATA-ASSESSMENT.md`。

## 已知问题

- 重新发布过程中，第一批后台采集进程（`nohup` 启动的 5 个：Terrain main/tenth × 2 个架构和 Rain x86_64）在没有写出 `capture.json` 之前就消失了，原因不明
  （进程在、语料文件为空，随后全部不在；没有崩溃日志）。它们的残留目录没有语料，已按 `deleted-manifest.json` 清单删除；
  之后用受管的后台任务重新采集，所有采集的 `capture.json` 都是 exitCode 0、`input-integrity.json` 前后一致。
