# OriginalEyeOfCthulhu — 报告

里程碑 M1 的克苏鲁之眼叶模块。正式源 `Lean4Terria/OriginalEyeOfCthulhu.lean`（只新建这一个文件），私有目录
`.lake/original-eye-of-cthulhu/`。接口见 `INTERFACE.md`，绑定见 `RELEASE.json` / `source-sha256.json`。

## 覆盖与证据

参照：已安装 desktop Terraria 1.4.5.8（`Terraria.exe` sha256 `d52c7ea7…3e0`），leafkit 私有宿主：Steam 自带 macOS
Mono 6.13，arm64 原生与 x86_64（Rosetta）各采集一次，沙箱禁网、禁读存档与 Steam 目录，采集前后核对安装文件哈希。
原版方法体全部原样执行；资源只做投影（未初始化的 Main、按真实 XNB 尺寸登记的贴图元数据 `texture-metadata.json`、
无音频设备、无 GPU、聊天用等宽字体夹具）。`Patch.cs` 只**新增**一个方法 `Main.ProbeWorldTimePhase`（`Main.UpdateTime`
IL0758 起到结尾的逐条复制，与 `.lake/original-world-time-phase` 的 PhaseSlice 同一手法），没有改动任何原方法。

每个 case 是一个声明好的场景（种子、逐 tick 玩家位置、脚本事件），探针输出文本轨迹；`Replay.lean` 用正式模块从同一
种子独立推进，逐行比较。比较的内容：每个 NPC 槽位的全部建模字段（位置、速度、旧位置/旧速度、方向、目标、ai/localAI、
旋转、生命、伤害、防御、timeLeft、帧、frameCounter（Float64 位）、netUpdate/netSpam、justHit、despawnEncouraged、
targetRect、拖影 oldPos/oldRot、targetSetFrame）、`Main.rand` 全部 56 项表与游标（每帧及每次死亡后）、本帧新尘埃
（槽位、类型、位置、速度、缩放、帧、旋转）、碎块、物品（类型、数量、前缀、中心、速度）、聊天文本、
`Player.nearbyActiveNPCs`、`downedBoss1` / `EoCKilledToday`、`WorldGen.spawnEye`。浮点一律按位。

| 场景 | 内容 |
|---|---|
| summon ×6 | 白天被拒（不设 itemTime、不刷怪、spawnEye 保持）、已有克眼被拒（`SummonItemCheck` false）、夜里成功 ×4（不同种子、不同落点） |
| natural ×5 | 经真实 `UpdateTime` 切片：时间 4861 / 5000 / 6000.5 / 9000 / 30000；Lean 侧由 `OriginalWorldTimePhase.advance` 挂起 → 本模块 `spawnOnPlayer` → `resume` |
| fight（3000 tick） | 玩家正弦移动；第一阶段悬停、放仆从、三连冲；第 700 tick 生命 1399 → 变身 100 帧（音效、碎块 8/7/6 ×2、20 尘埃）→ 第二阶段悬停与冲刺；第 1500 tick 击杀（掉落、downedBoss1、公告）；之后仆从继续追击 |
| fight2（2800 tick） | 大幅度移动；第 420 tick 转阶段、第 1300 tick 击杀一只仆从、第 2600 tick 击杀克眼 |
| still（900 tick） | 玩家静止 |
| dawn（1000 tick） | 第 400 tick 天亮：克眼与仆从上升撤退、timeLeft 倒数、失活 |
| dead（450 tick） | 第 300 tick 玩家死亡：克眼撤退 |
| servants（1000 tick） | 第 900 tick 击杀仆从 |
| loot ×300 | 克眼 240 例（腐化/猩红、幸运 0/±0.25/0.7/-0.6、需要回血/回蓝、已击败过）、仆从 60 例 |
| terrain ×45（单独采集 `terrain`） | 竖井地形：召唤 30、自然 10（安全区内选点、落到安全区外井底，覆盖 `SpawnOnPlayer` 用选中 y 判安全区的怪癖）；封闭洞穴：召唤 3、自然 2（整轮搜索耗尽、最后一轮放宽条件，有刷出也有刷不出） |

结果：见文末“运行结果”。

## 发现的原版细节（已按原版转写）

- `ItemCheck_UseBossSpawners` 白天直接返回，不 `ApplyItemTime`，所以通用 `ItemCheck` 不消耗物品；已有克眼时由
  `SummonItemCheck` 在 CanUse 阶段拦下。
- `SpawnOnPlayer` 的安全矩形判断用的是**随机选中的 y**，不是向下扫描到的地面行；找到的位置若在屏幕安全区内，外层循环
  继续但 `flag` 不清零（之后可能沿用旧坐标）。`HasTileSpawnSpace` 只在非最后一轮检查。
- `SpawnBoss` 把 `timeLeft` 乘 20（937 → 18740）；`NewNPC` 中 `Bottom` 用浮点 `width / 2f`。
- 仆从 AI 每帧都 `TargetClosest`（条件 `target <= 255` 恒真）；`GetTargetData` 在目标无效时返回默认结构，仆从会瞄准 (0,0)；
  “目标已死”分支对玩家目标不可达。仆从自身不会在黎明前撤退，天亮后才上升并 `EncourageDespawn(10)`。
- 仆从瞄准点按 8 像素网格量化（自身中心也量化）。
- 克眼角度：`Math.Atan2` 双精度后转 float，上界回绕用双精度 6.283 比较、下界用 float；第二阶段伤害为
  `GetAttackDamage_LerpBetweenFinalValues(23, 18)` → Classic 23。
- 首领 `CheckActive`：只要有活跃玩家就保持，但 `timeLeft` 仍每帧递减，屏幕框（1920×1200 加两倍尺寸）内才重置为 750；
  黎明 `EncourageDespawn(10)` 后飞出屏幕框 10 帧即失活。
- `UpdateNPC_UpdateTrails`：克眼 TrailingMode 3，每帧移位 oldPos/oldRot；仆从无拖影。
- 掉落：19 条全局规则在前（困难模式前、非节日不抽随机数），克眼专属规则以奖杯 1/10 开头；`DropBossPotionsAndHearts`
  用 `NewItem(..., pfix 0)`（不抽前缀），专属规则的物品走 `DropItemFromNPC`（`pfix -1`）。

## 限制（没有转写，调用到会返回错误或由调用方处理）

- Expert / Master / For the worthy / remix / skyblock lowTiles：未转写（Classic 不可达，或报错）。
- 音频设备关闭：声音只作为类型化请求输出，原版侧没有录到音频；可听时 NPCHit/吼叫的音高抽取由调用方 `playSound` 在原地完成。
- `HitEffect` / `StrikeNPC` 属于战斗模块；本叶的击杀用“生命置 0 + `checkDead`”，与 `StrikeNPC` 之后的调用一致。
- 全局掉落规则只支持安静状态；`WoFKilledToday`（獾帽）报错。
- 首领血条与音乐是由 Actor 推出的类型化请求（索引与判定按 IL），未做原版运行时对照。

## 运行结果

- 采集 `main`：317 例，arm64 1092 s、x86_64 1486 s，两份语料逐字节相同（sha256 `dfe9ee51…`）。
- 采集 `terrain`：45 例，两份语料逐字节相同（sha256 `19f183d8…`）。主采集早于 Probe.cs 加入地形参数；地形参数默认平地，
  对主用例行为不变，每次采集各自保存并绑定了当时的 Probe.cs。
- 回放（四份语料各一次，见 RELEASE.json）：
  `PASS fight 6 cases/55128 lines, loot 300 cases/4992 lines, natural 5 cases/20 lines, summon 6 cases/21 lines`，
  `PASS natural 12 cases/46 lines, summon 33 cases/126 lines`。逐 tick 的每一行（NPC 全字段、RNG 全表、尘埃、碎块、物品、
  聊天、nearby）都相同。
- 自检：把语料里一个 NPC 字段改 1 位，回放在该行报 FIRST MISMATCH。
- 负控：28 个变异，见 `negatives/n2/results.json`。两个声明等价（理由写在 leaf.json `equivalent`）：
  `rotation-wrap-float32`（float32 在 (6.2829999924, 6.283] 没有可表示值）、`netspam-no-limit`（单人模式 netSpam 不会大于 0）。
  其余全部检出；`spawn-inner-49` 与 `spawn-safe-uses-scan-y` 在 n1 时存活，补了 terrain 用例后检出。
- 预研阶段另有一套 .NET 8 宿主（`EyeProbe.cs`/`capture.py`/`expect.py`/`compare.py`，产物 `*-xxxxxxxx/`、`cases/`）
  得到同样结论；作为历史证据保留，不作为发布依据（原版运行时是 Mono）。
