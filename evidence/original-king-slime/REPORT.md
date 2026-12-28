# OriginalKingSlime — 报告

里程碑 M1 的史莱姆王叶模块。正式源 `Lean4Terria/OriginalKingSlime.lean`（只新建这一个文件），私有目录
`.lake.nosync/original-king-slime/`。接口见 `INTERFACE.md`，绑定见 `RELEASE.json` / `source-sha256.json`。

## 覆盖与证据

参照：已安装 desktop Terraria 1.4.5.8（`Terraria.exe` `d52c7ea7…3e0`），leafkit 私有宿主（Steam 自带 macOS Mono，
arm64 原生与 x86_64/Rosetta 各一次，沙箱禁网、禁读存档与 Steam 目录，采集前后核对安装文件哈希）。原版方法体全部原样
执行，不打补丁；资源只做投影（未初始化的 Main、按真实 XNB 尺寸登记的贴图元数据、无音频设备、无 GPU、等宽字体夹具）。

每个 case 是一个声明好的场景（种子、地形、逐 tick 玩家位置、脚本事件），探针输出文本轨迹；`Replay.lean` 用正式模块
从同一种子独立推进并逐行比较：每个槽位的 NPC 字段（含缩放、宽高、hide/dontTakeDamage、aiAction、碰撞标志、
stairFall、localAI 等）、`Main.rand` 全部 56 项与游标、本帧新尘埃（含颜色）、碎块、物品、聊天、`nearbyActiveNPCs`、
`downedSlimeKing` / `unlockedSlimeBlueSpawn` / `slimeRain`。浮点一律按位。

| 场景 | 内容 |
|---|---|
| summon ×5 | 白天、夜里都能召唤；已有史莱姆王时 `SummonItemCheck` 拒绝 |
| rain ×8 | 史莱姆雨计数：149→刷出（-75）、148→未满、已击败过 74→刷出（-37）、无雨、非雨怪（僵尸）、场上已有、超额 500、负计数 |
| surface ×20 | `SpawnOnPlayer(0, 50)`：平地 10、有顶棚地形 5（天空视线检查）、柱子地形 5 |
| fight（2400 tick） | 玩家来回移动、被抬高 260 px 一段时间（够不着 → 传送）；脚本生命 1800/1500/1200/800/500/150 触发缩小与蓝史莱姆波次；击杀一只蓝史莱姆；第 2200 tick 击杀史莱姆王 |
| night（1500 tick） | 夜里、更大幅度移动、被抬高 400 px；第 1300 tick 击杀 |
| far（900 tick） | 第 500 tick 玩家走到 3600 px 外：传送到世界外并失活 |
| dead（600 tick） | 第 200 tick 玩家死亡：传送离场 |
| loot ×200 | 不同种子、幸运 0/±0.25/0.7/-0.6、需要回血/回蓝、已击败过、已解锁城镇史莱姆与否（首次生成城镇史莱姆）、史莱姆雨中击杀（停止史莱姆雨） |

## 发现的原版细节（已按原版转写）

- 皇冠召唤不检查昼夜；公告 "King Slime has awoken!" 由 `NewNPC` 对 type 50 发出（`SpawnBoss` 对 50 跳过公告）。
- `SpawnOnPlayer(…, 50)` 的墙检查读的是 `Main.tile[y, y]`（x 位置写成了 y）。
- 蓝史莱姆：`NewNPC(…, 1)` 之后又 `SetDefaults(1)`，`timeLeft` 从 937 回到 750；`ai[0] = -1000 * Next(3)`、`ai[1] = -1`。
- `Collision_DecideFallThroughPlatforms` 对 type 50 在目标玩家低于其底边时为真（穿平台、`stairFall`）。
- `Entity.Center/Top/Bottom` 用浮点除法；史莱姆王的宽高随生命缩放会是奇数，整数除法会差 0.5 px（王冠碎块位置就是这样暴露的）。
- `UpdateNPC` 在重力前检查 `WorldGen.IsTileLoaded(中心格)`：世界外时把静态 `NPC.gravity` 和速度清零（离场传送后就是这种状态）。
- 掉落链：钩爪 1/3 用 `Next(3)`（不吃幸运），只有钩爪抽空时才走史莱姆枪；忍者装先 `RollLuck(1)` 再 `Next(3)`。
- 首次击败：`ViolentlySpawnNerdySlime` 生成城镇史莱姆 670（水平速度 `NextFloatDirection() * 3`，垂直 -10）。

## 限制

- Expert / Master / For the worthy：未转写（报错或 Classic 不可达）。
- 音频设备关闭：声音只作为类型化请求输出，原版侧没有录音。
- `HitEffect` / `StrikeNPC`、城镇史莱姆 670 的 AI 不在本叶；战斗场景预设“已解锁城镇史莱姆”，首次生成的路径由 loot 用例覆盖。
- 全局掉落规则只支持安静状态。
- 地表外侧三分之一的判定（`surfaceRoll`）只按 IL 转写，原版运行时对照的是它调用的 `SpawnOnPlayer(…, 50)`。
- 首领血条与音乐是类型化请求，未做运行时对照。
- 随机数接缝：蓝史莱姆用 `OriginalGreenSlime.Rng`，回放按状态逐步同步 `UnifiedRandom`（见 INTERFACE）。

## 运行结果

（由 leafkit replay / negatives / release 产出，见下）
