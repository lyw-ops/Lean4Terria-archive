# 森林绿史莱姆自然生成：Lean 与 1.4.5.8 原版对照

范围：桌面版 Terraria 1.4.5.8，单人（`netMode = 0`）、Classic（`GameMode = 0`）、普通种子、白天、出生瓦片在地表（`y ≤ worldSurface`）的森林、只有一名活动玩家时，一帧中的一次自然生成判定（`NPC.SpawnNPC()`）。原版证据全部来自本机 Steam 安装的 `TerrariaServer.exe`（只读），SHA-256 `513d8295…1d1eaa`（[probe/il/inputs.sha256](probe/il/inputs.sha256)）。Lean 实现是独立文件 [`Lean4Terria/OriginalForestSpawn.lean`](../../../Lean4Terria/OriginalForestSpawn.lean)（只导入 `Std`）。

## 结果

**单次尝试**：四组原版采集共 226 次尝试。Lean 对其中 219 次给出结论，全部与原版逐项一致：随机抽取次数、最终 56 项 `SeedArray`、原版生成的 NPC（netID 与 `Bottom`）或「未生成」。另外 7 次是水中/地下水分支，Lean 报 `unsupported` 并给出 IL 偏移。

```
TOTAL attempts 226, compared 219, identical 219, different 0, not compared 7 (of which inconsistent with the original's NPC: 0)
```

**完整世界连续推进**（§3.6）：种子 42 完整小世界，保留向导与老人，SpawnNPC 流从 `new UnifiedRandom(42)` 起连续推进 6000 帧（正午前的清晨 13500 → 19500）。Lean 用自己上一帧的输出流驱动下一帧，两种夹具都**逐帧一致，从未重新同步**：

```
cases/fw_desktop.frames.txt: 6000 frames, identical 6000, different 0, not covered 0; first green slime (original): frame 534
cases/fw_noscan.frames.txt:  6000 frames, identical 6000, different 0, not covered 0; first green slime (original): frame 1066
```

单次尝试比对到的结论（[results.txt](results.txt)）包括 141 只绿史莱姆、粉史莱姆、臭虫群、兔子、松鼠、鸟、地下小动物与红/黄/蓝史莱姆，以及屏幕检查、`Next(spawnRate)`、已有 NPC 上限、50 次选点失败和水面不生成等拒绝；连续推进的每帧事件见 [continuous-events.txt](continuous-events.txt)。样本的完整 Lean 轨迹（出生矩形、安全区、每次选点、屏幕检查矩形、地面、每次抽取）见 [samples.txt](samples.txt)。

负对照：让 `FindSpawnTile` 不再拒绝安全区内的选点（一行改动，`replay.sh --mutant` 用 `sed` 生成），单次尝试回放报告 175 次不同（[negative-control.txt](negative-control.txt)）。

```diff
-    if a.safe.contains x y then
+    if false && a.safe.contains x y then
```

## 重跑

```bash
bash .lake/original-forest-spawn/1.4.5.8/replay.sh
```

```bash
bash .lake/original-forest-spawn/1.4.5.8/replay.sh --mutant
```

```bash
bash .lake/original-forest-spawn/1.4.5.8/replay.sh --capture
```

```bash
bash .lake/original-forest-spawn/1.4.5.8/disasm.sh
```

- 第一条：`build.sh` 把模块私有编译到 `build/`（用 `lean -o`，不写共享构建），回放单次尝试 `cases/*.txt` 与连续推进 `cases/*.frames.txt`，写出 [results.txt](results.txt)、[continuous.txt](continuous.txt)、[continuous-events.txt](continuous-events.txt)、[samples.txt](samples.txt) 和 [SHA256SUMS](SHA256SUMS)。只需要 Lean 工具链。
- 第二条：负对照，必须报告差异。
- 第三条：先运行 `capture.sh` 重新采集原版（需要本机 Steam 安装，约 5 分钟，其中两次 6000 帧连续推进各约 2 分钟），重建 CIL 解释器证据，再执行第一条。`capture.sh --replay` 只从已存的 `probe/work/*.json` 重建解释器证据。
- 第四条：重新反汇编本节引用的方法（只读 `TerrariaServer.exe`，不需要宿主），更新 [il.SHA256SUMS](il.SHA256SUMS)。

共享构建、Steam 安装和 `~/Library/Application Support/Terraria` 都只读；采集结束时检查真实存档目录里没有比本次采集更新的文件（[probe/work/real-saves-check.txt](probe/work/real-saves-check.txt)：0）。

## 1. 自然生成调用点（第一手：`probe/il/callers.txt`）

在整个程序集里扫描 `call/callvirt/ldftn`，`NPC.SpawnNPC()` 只有一个调用者，链条唯一：

```
Terraria.Main::DoUpdateInWorld_Inner IL_0073 Terraria.Main::UpdateWorld_SpawnNPCs()
Terraria.Main::UpdateWorld_SpawnNPCs IL_0019 Terraria.NPC::SpawnNPC()
Terraria.NPC::SpawnNPC IL_001d Spawner::SpawnNPC()
Spawner::SpawnNPC IL_0023 Spawner::TrySpawnAnNPC(Player)
Spawner::TrySpawnAnNPC IL_00a1 Spawner::SpawnAnNPC(int,int,int,int,bool,int)
Spawner::SpawnAnNPC IL_aa04 Spawner::GetBasicSlimeToSpawn(bool,int,int)     <- 地表白天分支
Spawner::SpawnAnNPC IL_b50e Spawner::GetBasicSlimeToSpawn(bool,int,int)
Spawner::SpawnAnNPC IL_bb1a Spawner::GetBasicSlimeToSpawn(bool,int,int)
```

1.4.5 把旧版 `NPC.SpawnNPC` 的大函数拆进了嵌套类 `Spawner`；`SpawnAnNPC` 有 697 处 `Spawner.SpawnNPC(int,…)` 调用（[callers_SpawnNPC_int.txt](probe/il/callers_SpawnNPC_int.txt)），每处都是一个具体 NPC 的出生点。

### 1.1 `Main.UpdateWorld_SpawnNPCs`（[M.UpdateWorld_SpawnNPCs.il](probe/il/M.UpdateWorld_SpawnNPCs.il)）

- `netMode == 1`（多人客户端）直接返回；单人和服务器继续。
- `Main.SwapRandom("SpawnNPC")` 后调用 `NPC.SpawnNPC()`。[M.SwapRandom.il](probe/il/M.SwapRandom.il)：`_rngs` 字典里没有该名字时，新建 `new UnifiedRandom(ActiveWorldFileData.Seed)`。所以自然生成用的是独立的「SpawnNPC」随机流，第一次使用时以世界种子初始化，之后跨帧延续；它与 NPC 更新、玩家更新的流互不影响。

### 1.2 `NPC.SpawnNPC`（[N.SpawnNPC.il](probe/il/N.SpawnNPC.il)）

`noSpawnCycle` 为真时清零并返回（本帧不生成）；否则 `RevengeManager.CheckRespawns()`，再 `new Spawner().SpawnNPC()`。

### 1.3 `Spawner..ctor`（[S..ctor.il](probe/il/S..ctor.il)）

`defaultTarget = 255`；`numberOfActivePlayers = CurrentFrameFlags.ActivePlayersCount`；只统计入侵 Boss（315、325、327、328、344–346）的 `npcSlots`，与 `defaultMaxSpawns × (2 + 0.3 × 玩家数)` 比较得到 `reachedInvasionBossCap`。森林白天不涉及。

### 1.4 `Spawner.SpawnNPC()`（[S.SpawnNPC.il](probe/il/S.SpawnNPC.il)）

依次遍历 `Main.player[0..254]`：`CanSpawnEnemiesNear(player)` 为真时（史莱姆雨时先 `SlimeRainSpawns`）调用 `TrySpawnAnNPC(player)`；**一旦某名玩家附近成功生成就结束本帧**，后面的玩家不再尝试。

`CanSpawnEnemiesNear`：`active && !dead`；旅行模式的生成率滑块可禁用；附近有月总（398，`MoonLordFightingDistance`）时为假。

### 1.5 `Spawner.TrySpawnAnNPC(player)`（[S.TrySpawnAnNPC.il](probe/il/S.TrySpawnAnNPC.il)）——一次判定的顺序

1. `SetSpawnFlags(player)`：读取玩家所在环境（地带、事件、增益）。
2. `GetSpawnRate(player, out spawnRate, out maxSpawns)`。
3. `player.nearbyActiveNPCs >= (float)maxSpawns` → 返回假（**已有 NPC 检查**，不抽随机数）。
4. `Main.rand.Next(spawnRate) != 0` → 返回假（**第一个随机抽取**）。
5. `FindSpawnTile(player, out x, out y, out inSafeX)` 失败 → 假。
6. `CheckNotSpawningOnScreen(x, y)` 失败 → 假。
7. `FindGroundTile(x, y, out groundY)`；`tileType = Main.tile[x, groundY].type`；`wallType = GetSpawnWallType(x, y)`。
8. `PostCheckChosenSpawnTile(x, y, tileType, wallType)` 失败 → 假。
9. `SetSpawnFlagsForChosenTile(x, y, groundY, tileType, wallType)`。
10. `SpawnAnNPC(x, y, tileType, wallType, inSafeX, player.whoAmI)`；多人服务器再同步；返回真。

### 1.6 出生矩形与安全区：`GetSpawnArea`（[S.GetSpawnArea.il](probe/il/S.GetSpawnArea.il)）

```
spawnRangeX = (int)(sWidth  / 16 * 0.7)     safeRangeX = (int)(sWidth  / 16 * 0.52)
spawnRangeY = (int)(sHeight / 16 * 0.7)     safeRangeY = (int)(sHeight / 16 * 0.52)
```

（`sWidth / 16` 是整数除法后再转双精度。）手持 1254 狙击步枪、1299 望远镜或 `player.scope` 时还会按 1.25/1.5/2 放大，森林样本不持有这些物品。

- 出生矩形 `spawnRect = ClampToWorld(CenteredRectangle(player.position.ToTileCoordinates(), (2·spawnRangeX, 2·spawnRangeY)), 0)`。
- 安全区 `safeRect = CenteredRectangle(player.position.ToTileCoordinates(), (2·safeRangeX, 2·safeRangeY))`。
- 注意中心用的是 `player.position`（左上角）而不是 `Center`。
- `NPC.safeRangeX/Y` 是静态字段，在这里被改写。

### 1.7 选点：`FindSpawnTile`（[S.FindSpawnTile.il](probe/il/S.FindSpawnTile.il)）

最多 50 次：

1. `x = rand.Next(spawnRect.Left, spawnRect.Right)`，`y = rand.Next(spawnRect.Top, spawnRect.Bottom)`（每次 2 个随机数）。
2. `(x, y)` 是实心激活瓦片 → 重试；未设 `ignoreSafeWalls` 且墙在 `Main.wallHouse` 里 → 重试。
3. 高空：`y < worldSurface × 0.35` 且非友好生成，且（`x` 不在世界中间 45%–55% 或困难模式）→ `skyMob`，直接用这个点；困难模式下 `y < worldSurface × 0.45` 再抽 `Next(10) == 0`。
4. 否则从 `y` 向下扫描，直到实心激活瓦片，或到达 `maxTilesY` / `spawnRect.Bottom`；到达底边 → 重试。此时 `y` 是**地面瓦片**的行。
5. `safeRect.Contains(x, y)` → 重试（**安全区检查**）。
6. `HasTileSpawnSpace(x, y)`：矩形 `(x − spawnSpaceX/2, y − spawnSpaceY, spawnSpaceX, spawnSpaceY)` 在世界内，且其中没有实心激活瓦片、没有熔岩 → 否则重试。
7. 成功：输出 `(x, y)` 与 `inSafeX = safeRect.Left ≤ x < safeRect.Right`。

### 1.8 屏幕检查：`CheckNotSpawningOnScreen`（[S.CheckNotSpawningOnScreen.il](probe/il/S.CheckNotSpawningOnScreen.il)）

对每名活动玩家（双地牢种子下跳过 `insideUnbreakableWalls`），矩形
`((int)(Center.X − sWidth/2 − safeRangeX), (int)(Center.Y − sHeight/2 − safeRangeY), sWidth + 2·safeRangeX, sHeight + 2·safeRangeY)`
与瓦片矩形 `(16x, 16y, 16, 16)` 相交即拒绝。注意这里把 `safeRangeX/Y`（瓦片数）当像素用，这是原版写法。

### 1.9 地面与墙：`FindGroundTile`、`GetSpawnWallType`、`PostCheckChosenSpawnTile`

- `FindGroundTile`：`groundY = y`；若 `Sets.InheritTypeOfTileBelowForNPCSpawning[type(x, y)]` 且 `SolidTile3(x, y+1)` 则 `groundY = y+1`；若 `SolidTile3(x, y)` 为假，则在 `y+1 … y+29` 里找第一个 `SolidTile3`。
- `GetSpawnWallType`：`Main.tile[x, y−1].wall`，若 `(x, y−2)` 或 `(x, y)` 的墙是 244 则取 244。
- `PostCheckChosenSpawnTile`：地牢地带要求地牢砖加墙；双地牢种子拒绝 48；`(x, y−1)` 和 `(x, y−2)` 都有液体且不是熔岩时，微光或蜂蜜 → 拒绝；地面是 477/492（割过的草）且没有任何事件时 `rand.Next(100) < 10` → 拒绝（森林草 2 不走这一步，不抽随机数）。

### 1.10 生成率与已有 NPC：`GetSpawnRate`（[S.GetSpawnRate.il](probe/il/S.GetSpawnRate.il)）

从 `NPC.defaultSpawnRate = 600`、`defaultMaxSpawns = 5` 开始，按顺序：

1. 深度：`position.Y > UnderworldLayer·16` → `maxSpawns ×2f`；否则 `Y > rockLayer·16 + sHeight` → `spawnRate ×0.4`、`maxSpawns ×1.9f`；否则 `Y > worldSurface·16 + sHeight` → `×0.5`、`×1.7f`；否则（地表）白天无变化。
2. **已有 NPC 档位**（IL_069b）：`nearbyActiveNPCs < maxSpawns × 0.2` → `spawnRate = (int)((float)spawnRate × 0.6f)`；`< 0.4` → `0.7f`；`< 0.6` → `0.8f`；`< 0.8` → `0.9f`。也就是附近 NPC 越少，生成越快。玩家中心低于地表与岩石层中点时还有第二组档位（`0.7f` / `0.9f`）。
3. 增益（隐身、镇静、向日葵、垂钓套装、战斗药水、水蜡烛、和平蜡烛、附近的仙灵）、下限 `defaultSpawnRate × 0.1`、上限 `maxSpawns ≤ defaultMaxSpawns × 3`。
4. 城镇 NPC：`townNPCs` 为 1、2、≥3 时会再抽随机数并可能设 `spawnFriendly`；0 时不抽。
5. `RollOnlyBadLuckExtreme(50)`：运气 `luck ≥ 0` 时直接返回 −1，不抽随机数（`Luck.RollOnlyBadLuckExtreme` 的 IL 见 [il-coverage/](il-coverage/Terraria.GameContent.Luck.RollOnlyBadLuckExtreme.txt)）。

本夹具（白天地表、无增益、`townNPCs = 0`、`luck = 0`）：`nearbyActiveNPCs = 0` → `spawnRate = 360`、`maxSpawns = 5`；`= 1` → `420`；`= 5` → 不满足任何档位，`600`，但 `5 ≥ 5`，在抽随机数前就被拒绝。

### 1.11 选定瓦片之后：`SetSpawnFlagsForChosenTile` 与 `SpawnAnNPC` 的地表白天路径

这两段决定了一次成功生成要抽多少个随机数，读法来自 IL 全文和 [il-coverage-surface/](il-coverage-surface/)（只统计出生瓦片在地表的尝试）。

`SetSpawnFlagsForChosenTile(x, y, groundY, tileType, wallType)`（[S.SetSpawnFlagsForChosenTile.il](probe/il/S.SetSpawnFlagsForChosenTile.il)）：

- `waterTile = (x, y−1)` 与 `(x, y−2)` 都有液体且 `(x, y−1)` 是水。
- 大理石 367 / 花岗岩 368：出生瓦片或玩家所在瓦片就是这两种时不抽随机数；否则做两次跨步扫描——以出生瓦片为中心 `r = Next(20, 31)`、列步长 `Next(1, 4)`、每列一个 `Next(1, 4)` 行步长；再以玩家为中心 `r = Next(30, 61)`、列步长 `Next(3, 7)`、每列一个 `Next(3, 7)`。所以抽取次数随列数变化（种子 1796：1 + 1 + 22 + 1 + 1 + 21）。
- 地下沙漠墙：只要 `200 < y < rockLayer`（**地表也满足**）就抽 `Next(3)`；为 0 时再抽 `Next(5, 15)` 并扫描方形区域的墙。
- 蜘蛛墙检查只在岩石层以下；`isOcean` / `isBeach` 看离世界边缘的距离和沙子。

`SpawnAnNPC` 在地表白天、陆地瓦片上的抽取顺序：

| 位置 | 抽取 | 作用 |
|---|---|---|
| `GetZombieSettings IL_0016` | `Next(7)` | 总是抽（夜晚僵尸用） |
| `CheckToSpawnUndergroundFairy IL_0036` | `RollLuck(500)` | `Spawner.fairyLog` 为真时总是抽；地表高度时随后返回假 |
| `CheckToSpawnUndergroundGnomes IL_0018` | `RollLuck(10)` | 不在腐化/猩红/水面时抽；为 0 且 `0.8·ws ≤ y ≤ 1.1·ws` 时再抽 `Next(3)`（`IL_008b`），白天无墙仍返回假 |
| `SpawnAnNPC IL_98f9` | `Next(15)` | 为 0 → 草地小动物分支（臭虫、蝴蝶、金色小动物、兔子、松鼠），不再生成史莱姆 |
| `SpawnAnNPC IL_9f78` | `Next(12)` | 离海滩足够远时抽；为 0 且是沙子 → 海滩分支 |
| `SpawnAnNPC IL_9ffa` | `Next(3)` | 草 2 / 477 / 沙 53、不大风时抽；非 0 → `FindCattailTop` 找香蒲（519），没有就继续 |
| `SpawnAnNPC IL_a2ba` | `Next(15)` | 离出生点 < `maxTilesX/3` 时抽；为 0 → 鸟分支 |
| `GetBasicSlimeToSpawn IL_0075` | `Next(3)`（必要时 `IL_0097 Next(10)`） | 选史莱姆，见 §2 |
| `Spawner.SpawnNPC IL_000f` | `RollLuck(180)` | 为 0 → 粉史莱姆 |

水面瓦片（`waterTile`）跳过所有陆地小动物抽取，改抽 `IL_1fce Next(4)`（为 0 → 水中小动物），最后在 `IL_a9fb` 返回，不生成史莱姆。

## 2. 绿史莱姆的选择（第一手：[S.GetBasicSlimeToSpawn.il](probe/il/S.GetBasicSlimeToSpawn.il)、[S.SpawnNPC.il](probe/il/S.SpawnNPC.il)）

地表白天分支的最后一步（`SpawnAnNPC` IL_a9f5–IL_aa38）：

```
IL_a9f5 ldarg.0; ldfld Spawner::waterTile; brtrue IL_d046          // 水面不生成史莱姆
IL_aa00 ldc.i4 1; ldarg.3 (tileType); ldloc.s 88
IL_aa04 call Spawner::GetBasicSlimeToSpawn(bool,int,int)
IL_aa0b SpawnNPC(x*16+8, y*16, type, 0, 0,0,0,0, 255)
```

`GetBasicSlimeToSpawn(surface = true, tileType, distFromSpawn)`：

| 条件 | 结果 |
|---|---|
| `tileType == 60`（丛林草） | `-10` 丛林史莱姆 |
| `tileType == 161 or 147` | `147` 冰雪史莱姆 |
| 万圣节且节日抽中 | `302` |
| 圣诞且节日抽中 | `Next(333, 337)` |
| `Next(3) == 0`，或 `dist < 200` 且非专家 | **`-3` 绿史莱姆** |
| 否则 `Next(10) == 0` 且（`dist > 400` 或专家） | `-7` 紫史莱姆 |
| 否则 | `1` 蓝史莱姆 |

（非节日不调用节日抽取，不抽随机数。）

`Spawner.SpawnNPC(int x, int y, int type, …)`：若 `NPCID.FromNetId(type) == 1`——绿 `-3`、紫 `-7`、蓝 `1` 都满足——先 `RollLuck(180)`，为 0 时换成 `-4` 粉史莱姆；十周年种子再抽一次换成 667。然后 `NPC.NewNPC(GetSpawnSourceForNaturalSpawn(), x, y, type, …, target = defaultTarget)`。

因此在 Classic、非节日、普通种子下，出生点离世界出生点 200 格以内时，只要走到这里且 `RollLuck(180) != 0`，就一定是绿史莱姆；200 格以外是 1/3 的绿史莱姆。

## 3. 探针样本

采集与派生文件由 `capture.sh` 生成（见「重跑」第三条）。

### 3.1 宿主与夹具

- 私有 Mono 宿主：`probe/tools/setup_host.sh` 复制 Steam 安装的启动器，`TerrariaServer.exe` 和依赖以符号链接引用，命令流宿主 `Probe.exe` 由 `probe/tools/build_host.py` 生成（与 green-slime 对照同一套，脚本是只读复制过来的）。
- 世界：种子 42 小世界的私有副本（`probe/source/seed42_small.wld`，SHA-256 `910d73d8…75652`），走专服加载路径。`maxTilesX = 4200`、`maxTilesY = 1200`、`worldSurface = 323`、`rockLayer = 419`、世界出生点 `(2102, 307)`。加载后没有任何活动 NPC。
- 玩家：`Main.player[1]`（`myPlayer = 1`）新建后 `Player.Spawn(1)`，落在 `position = (33630, 4870)`（瓦片 `(2101, 304)`），宽 20 高 42；从不运行 `Player.Update`。`luck = 0`、`nearbyActiveNPCs = 0`、`townNPCs = 0`、`statLifeMax = 100`、手持空物品、盔甲和三套装备方案均为空、所有地带标志为假。其他 254 个玩家槽都不活动（采集逐一读出）。
- 时间：`Main.dayTime = true`、`Main.time = 27000`（正午）。读回 `GameMode = 0`、`netMode = 0`、`dedServ`、无事件、无特殊种子、`IsItAHappyWindyDay = false`、`windSpeedTarget = −0.183`。
- `NPC.sWidth × sHeight = 1920 × 1200`：这两个属性在 IL 里就是常量（`get_sWidth`：`ldc.i4 1920; ret`，`get_sHeight`：`ldc.i4 1200; ret`，[N.get_sWidth.il](probe/il/N.get_sWidth.il)、[N.get_sHeight.il](probe/il/N.get_sHeight.il)），与窗口大小无关。所以 `spawnRangeX/Y = 84/52`、`safeRangeX/Y = 62/39`。
- 小动物概率 `NPC.butterflyChance`、`stinkBugChance`、`fireFlyChance` 是每天的世界状态：`NPC.setFireFlyChance` 在 `WorldFile.LoadWorld IL_03d8` 和 `Main.UpdateTime_StartNight` 中从 `Main.rand` 抽取（[il/writers_chances.txt](probe/il/writers_chances.txt)）。专服加载时 `Main.rand` 以时间为种子，所以每次采集的这几个值不同；采集把它们作为输入记录下来，回放用记录值。它们只影响小动物分支，不影响史莱姆分支的抽取次数。
- 每次尝试：`Main.rand = new UnifiedRandom(seed)` → `NPC.SpawnNPC()` → 读出 `SeedArray`、`NPC.safeRangeX/Y` 和全部 200 个 NPC 槽，再把所有槽设为非活动。真实帧中这一步发生在 `SwapRandom("SpawnNPC")` 之下（见 §1.1），探针直接替换 `Main.rand`，效果等同于给 SpawnNPC 流设定状态。

### 3.2 CIL 解释器：用原版 IL 逐条复现

本机启动器忽略 `MONO_ENV_OPTIONS`，无法用 Mono 的 `--trace` 记录调用。因此另写了一个只读的 CIL 解释器（[probe/tools/spawninterp.py](probe/tools/spawninterp.py)）：直接从本机 `TerrariaServer.exe` 读出 `Spawner.*` 等方法的 IL 逐条执行，输入是宿主同一次运行导出的静态字段、集合数组、玩家字段和玩家周围 281×201 格瓦片（[probe/needs.json](probe/needs.json) 列出全部输入，都是解释器运行时报缺后逐项加入的，没有手填数值）。每次 `UnifiedRandom` 调用都记录方法名和 IL 偏移。遇到未导出的数据或未实现的外部方法直接报错，不猜。

与宿主对照（抽取次数、最终 56 项 `SeedArray`、`NewNPC` 的类型与坐标）：

```
interp-spawnpoint.txt        attempts matching the host: 18 / 18
interp-spawnpoint_wide.txt   attempts matching the host: 143 / 151   (other 8: stink bug 669, first NewNPC matches)
interp-nearby_1.txt          attempts matching the host: 53 / 53
interp-nearby_5.txt          attempts matching the host: 4 / 4
```

四组采集：

- `spawnpoint`：最初搜索到的 15 个通过首个抽取的种子，加 3 个不通过的。
- `spawnpoint_wide`：6001–60000 中所有首个 `Next(360) == 0` 的种子（用 [probe/uni.py](probe/uni.py) 离线挑选，它的初始表与宿主逐项一致）。
- `nearby_1`：同一夹具但写入 `player.nearbyActiveNPCs = 1`（真实游戏中由 `NPC.CheckActive` 每帧累加）；种子是 1–20000 中首个 `Next(420) == 0` 的，加上 3 个 `Next(360) == 0` 但 `Next(420) ≠ 0` 的，以及 2 个都不通过的。
- `nearby_5`：`nearbyActiveNPCs = 5`，4 个种子。

解释器在 `NPC.NewNPC` 处停止（它不解释 `NewNPC`/`SetDefaults`）。史莱姆的 `NewNPC` 不抽随机数，所以史莱姆的比对是完整的。`spawnpoint_wide` 里没有完全一致的 8 次都是臭虫 669：第一个 `NewNPC` 的类型和坐标一致，之后原版的 `NewNPC` 和成群生成又抽了 2 个随机数（这次采集的 `stinkBugChance = 2`，所以臭虫特别多）。

路径证据：

- [traces/](traces/)：样本种子的完整路径（每次抽取、每个 `Spawner` 调用的参数与 out 结果、按执行顺序的 IL）。
- [il-coverage/](il-coverage/)：`spawnpoint` 与 `spawnpoint_wide` 的 169 次尝试里每个方法实际执行到的 IL，条件分支标注走向次数（`T=` 跳转，`F=` 顺序执行）；[il-coverage-surface/](il-coverage-surface/) 只统计出生瓦片在地表的 144 次。

### 3.3 成功样本：种子 1796（绿史莱姆）

[traces/spawnpoint-1796.txt](traces/spawnpoint-1796.txt)：宿主与解释器都是 61 次抽取，最终随机表一致。

| 步骤 | 内容 |
|---|---|
| 已有 NPC 检查 | `nearbyActiveNPCs = 0 < maxSpawns = 5`；因为 `0 < 0.2 × 5`，`spawnRate = (int)(600 × 0.6f) = 360` |
| 抽取 1 | `TrySpawnAnNPC IL_0024 Next(360) = 0` → 继续 |
| 出生矩形 | `spawnRect = (2017, 252, 168, 104)`，即 x 2017–2184、y 252–355 |
| 安全区 | `safeRect = (2039, 265, 124, 78)`，即 x 2039–2162、y 265–342 |
| 抽取 2–3 | 第 1 次选点 `(2150, 267)`：向下扫描到的地面在安全区内 → 重试 |
| 抽取 4–5 | 第 2 次选点 `(2168, 259)` → 向下扫描到 `(2168, 297)` 的草（2）；不在安全区；`HasTileSpawnSpace`：`(2167..2168, 294..296)` 无实心、无熔岩（`(2168, 296)` 是非实心的装饰 187）；`inSafeX = false` |
| 屏幕检查 | 玩家中心 `(33640, 4891)` → 矩形 `(32618, 4252, 2044, 1278)`（右边界 34662），与 `(34688, 4752, 16, 16)` 不相交 → 通过 |
| 地面与墙 | `FindGroundTile`：`SolidTile3(2168, 297)` → `groundY = 297`；地面类型 2；`GetSpawnWallType = 0`；`PostCheckChosenSpawnTile` 通过 |
| 抽取 6–52 | `SetSpawnFlagsForChosenTile`：大理石/花岗岩墙扫描（`Next(20,31) = 20` 后 `Next(1,4)` 共 22 次，`Next(30,61) = 49` 后 `Next(3,7)` 共 21 次；次数取决于步进与范围，见 §1.11），以及地下沙漠墙检查 `Next(3) = 0`、`Next(5,15) = 6`；结果都没有命中 |
| 抽取 53 | `GetZombieSettings Next(7)` |
| 抽取 54–55 | `CheckToSpawnUndergroundFairy` 的 `RollLuck(500)`、`CheckToSpawnUndergroundGnomes` 的 `RollLuck(10)`（地表也会抽） |
| 抽取 56–59 | 白天地表分支：`IL_98f9 Next(15)`、`IL_9f78 Next(12)`、`IL_9ffa Next(3)`、`IL_a2ba Next(15)`，都没有选中小动物 |
| 抽取 60 | `GetBasicSlimeToSpawn(true, 2, |2168 − 2102| = 66)`：`Next(3) = 1` ≠ 0，但距离 66 < 200 且非专家 → `-3` |
| 抽取 61 | `Spawner.SpawnNPC`：`FromNetId(-3) = 1` → `RollLuck(180) = 1` ≠ 0 → 不变成粉史莱姆 |
| 结果 | `NPC.NewNPC(x = 2168·16 + 8 = 34696, y = 297·16 = 4752, type = -3, target = 255)`；宿主：`netID −3`，`position = (34685.5, 4735)`，宽 21 高 17（即 `Bottom = (34696, 4752)`） |

### 3.4 拒绝样本

| 种子 | 抽取 | 拒绝位置 | 说明 |
|---|---:|---|---|
| 1 | 1 | `TrySpawnAnNPC` | `Next(360) = 89` ≠ 0（绝大多数帧的结果） |
| 4204 | 5 | `CheckNotSpawningOnScreen` | 第 2 次选点得到 `(2163, 297)`：`x = 2163` 恰好在安全区右边界外（`safeRect` 的 `Right = 2163` 不含），通过 `FindSpawnTile`；但屏幕检查矩形 `(32618, 4252, 2044, 1278)` 的右边界是 34662，瓦片 `(34608, 4752, 16, 16)` 与之相交 → 拒绝；`TrySpawnAnNPC` 返回假，循环继续检查其余玩家槽（都不活动）（[traces/spawnpoint-4204.txt](traces/spawnpoint-4204.txt)） |
| 3758 | 25 | `CheckNotSpawningOnScreen` | 12 次选点；其中 `(2177, 311)` 的 `HasTileSpawnSpace` 失败；第 12 次又落在 `(2163, 297)` 被屏幕检查拒绝 |
| 2554 | 60 | `SpawnAnNPC` 内部 | 选中 `(2026, 318)`，草上有水（`(2026, 317)` 液体 255）。走水面分支（`IL_1fce Next(4)`、`IL_9ffa Next(3) = 0`）后没有调用 `NewNPC`；`TrySpawnAnNPC` 仍返回真，本帧结束且没有生成（[traces/spawnpoint-2554.txt](traces/spawnpoint-2554.txt)） |

第三种情况说明：「判定通过」不等于「生成了 NPC」。`TrySpawnAnNPC` 在调用 `SpawnAnNPC` 后无条件返回真。

### 3.5 已有 NPC 样本

| 采集 / 种子 | `nearbyActiveNPCs` | 结果 |
|---|---:|---|
| `nearby_5` / 146 | 5 | `spawnRate = 600`（5 不小于任何档位），`5 ≥ maxSpawns = 5` → 拒绝，0 次抽取；同一种子在 `nearbyActiveNPCs = 0` 时生成绿史莱姆 |
| `nearby_1` / 6612 | 1 | `1 < 0.4 × 5` → `spawnRate = 420`，`Next(420) = 1` → 拒绝；`nearbyActiveNPCs = 0` 时 `Next(360) = 0`，会继续选点 |
| `nearby_1` / 146 | 1 | `Next(420) = 0`，12 次选点（4 次落在实心瓦片、7 次地面在安全区内）后选中 `(2023, 296)`，生成绿史莱姆 |

完整 Lean 轨迹见 [samples.txt](samples.txt)。

### 3.6 完整世界、同一 SpawnNPC 流连续推进（种子 42，保留向导）

[probe/fullworld.py](probe/fullworld.py) 加载完整的种子 42 小世界，**不清除 NPC**：载入后 0 号槽是老人（37），1 号槽是向导（22），向导中心与出生点玩家相距约 34 px。每帧按 `Main.DoUpdateInWorld_Inner` 的顺序（[M.DoUpdateInWorld_Inner.il](probe/il/M.DoUpdateInWorld_Inner.il)）运行与生成有关的阶段：

```
_gameUpdateCount++ (IL_0007)
SwapRandom("UpdatePlayers"); Player.Update(1)          ← townNPCs、afkCounter、地带在这里更新
SwapRandom("SpawnNPCs");     Main.UpdateWorld_SpawnNPCs()  ← 内部 SwapRandom("SpawnNPC")，即本对照的随机流
SwapRandom("UpdateNPCs");    Main.UpdateWorld_NPCs()       ← 新生成的 NPC 在同一帧第一次 UpdateNPC
SwapRandom("UpdateTime");    Main.UpdateWorld_Time()
```

跳过 Gore、投射物、物品、粒子、WorldGen 随机更新（不改瓦片）和网络。SpawnNPC 流不由探针设种：宿主第一次 `SwapRandom("SpawnNPC")` 时自己建出 `new UnifiedRandom(42)`（读回与 `UnifiedRandom(42)` 逐项一致），之后 6000 帧连续使用。世界载入前把 `Main.rand` 设为固定种子，只是为了让载入时抽的每日小动物概率可重现。

**向导何时计入 `townNPCs`。** `Player.townNPCs` 是 `int`，只在 `Player.UpdateBiomes` 里由 `SceneMetrics.TownNPCCount` 复制（[writers_townNPCs.txt](probe/il/writers_townNPCs.txt)）；`TownNPCCount` 只由 `SceneMetrics.ScanNPCPositions` 计算：以玩家中心为中心、`TownNPCRectSize = 2 × (1920, 1200)` 的矩形里活动的 `townNPC` 个数（[SM.ScanNPCPositions.il](probe/il/SM.ScanNPCPositions.il)）。场景扫描由三处触发：
- `Player.Spawn` → `UpdateBiomesIfMovedEnoughForBlackFade`（移动超过镜头一半对角线时扫描并 `UpdateBiomes`）——**出生那一刻向导就被计入**；
- 桌面客户端的光照引擎每帧 `Main.UpdateSceneMetrics`（`LightingEngine.ProcessArea`）；
- `SceneMetrics.Scan` 在 `LastScanTime == GameUpdateCount` 且中心不变时跳过（[SM.Scan.il](probe/il/SM.Scan.il)），所以必须随帧推进 `Main._gameUpdateCount`。

专服没有光照，`Player.Spawn` 的镜头部分在宿主里会崩（`Lighting.Clear` 是客户端代码），因此两种夹具：

- `fw_desktop`（桌面近似）：出生后补做 `UpdateSceneMetrics` + `UpdateBiomes`（即 `Player.Spawn` 在桌面上做的事），每帧末再扫描一次代替光照引擎，并推进 `_gameUpdateCount`（宿主新增一个写 `uint` 静态字段的命令，`probe/tools/build_host.py` op 84）。
- `fw_noscan`（专服近似）：从不扫描，`townNPCs` 始终是 0。

**向导对抽取和首只绿史莱姆的影响。** `townNPCs = 1` 时 `GetSpawnRate` 每帧多抽一个 `Next(3)`（IL_0ce5）：等于 1 时 `spawnFriendly`、`maxSpawns = (int)((double)5f × 0.6) = 2`（`5 × 0.6` 在双精度下是 2.9999999999999996），否则 `spawnRate = (int)(360f × 2f) = 720`；同时设 `noWorms`。友好生成走 `SpawnAnNPC IL_25ad` 的小动物分支，从不产生史莱姆。

**结果。** 两种夹具每帧的 SpawnNPC 抽取、最终随机表和生成的 NPC 都由 Lean 连续复现（上表）。事件（[continuous-events.txt](continuous-events.txt)，每行给出原版抽取数与生成结果、Lean 的抽取数与结论）：

| 帧 | `fw_desktop`（向导计入，`townNPCs = 1`） | 帧 | `fw_noscan`（`townNPCs = 0`） |
|---:|---|---:|---|
| 148 | 114 次抽取，**兔子 46**：友好分支，出生瓦片在地表线以下（y 337），清晨鸟、臭虫、蝴蝶、鸟的掷骰都抽了但不能生成，最后 `Next(3) ≠ 0` → 兔子 | 296 | 115 次抽取，**红史莱姆 −8**：地表线以下，地下小动物三掷（`Next(8)`、`Next(13)`、`Next(13)`）落空，巨型蠕虫 `Next(50) = 39`，`GetBasicSlimeToSpawn(false)`：`Next(5) = 4`、`Next(2) = 1` → 红，`RollLuck(180)` |
| 451 | 4 次，屏幕检查拒绝 (2163, 297) | 900 | 3 次，屏幕检查拒绝 |
| **534** | 101 次，**首只绿史莱姆** (34936, 4960) | **1066** | 100 次，**首只绿史莱姆**（同一位置） |
| 1069 | 69 次，清晨/鸟分支生成鸟 74 | 1259 | 73 次，鸟 298 |
| 1095 … 5661 | 绿史莱姆 ×4、鸟 297 ×3、鸟 74、地下小动物 359（3832）、兔子（4064） | 1510 … 4901 | 绿史莱姆 ×6、鸟 297 ×2 |
| 9 帧 | `noSpawnCycle`：上一帧有 NPC 消失/死亡，本帧 0 次抽取 | 6 帧 | 同左 |
| 326 帧 | 友好帧 `maxSpawns = 2` 被已有 NPC 挡住（1 次抽取） | 661 帧 | 已有 NPC 达上限（0 次抽取） |

**首次未覆盖分支是否早于首只绿史莱姆？** 按本轮之前的转译（只有地表白天陆地史莱姆路径，城镇 NPC 为 `unsupported`）：

- `fw_desktop`：**第 1 帧**就离开——向导使 `GetSpawnRate` 抽 `Next(3)`；第一次真正生成是第 148 帧的兔子（友好分支），都早于第 534 帧的首只绿史莱姆。
- `fw_noscan`：第 296 帧的红史莱姆（地表线以下的地下分支）早于第 1066 帧的首只绿史莱姆。

两处都已补上转译（§4），现在 12000 帧全部覆盖。早期还发现并修正：玩家 300 帧不动即 AFK，`noWorms` 从此跳过蠕虫的 `Next(50)`；`noSpawnCycle` 让整帧不抽随机数；红、黄史莱姆也做粉史莱姆判定。

**向导的影响。** 向导在出生瞬间就计入（`Player.Spawn` 的场景扫描），此后每帧 `townNPCs = 1`（向导中心离玩家最远 170 × 73 px，始终在 3840 × 2400 内），直到第 5825 帧的 NPC 更新中向导被附近的史莱姆杀死、从 1 号槽消失；那一帧末的扫描得到 0，第 5826 帧起 `townNPCs = 0`，每帧基线抽取从 2 次回到 1 次（[probe/fw_guide.py](probe/fw_guide.py)）。`fw_noscan` 里向导在第 3458 帧消失。向导让每帧多一次 `Next(3)`、三分之一的通过帧变成友好小动物生成且 `maxSpawns` 降为 2、另外三分之二 `spawnRate` 翻倍为 720，并关闭蠕虫；同一条流因此在两种夹具里走出完全不同的序列：首个生成从第 296 帧的红史莱姆变为第 148 帧的兔子，首只绿史莱姆从第 1066 帧提前到第 534 帧（落在同一瓦片，是巧合）。

**同帧阶段：新 NPC 何时首次 `UpdateNPC`。** 生成阶段（`UpdateWorld_SpawnNPCs`）在 `UpdateWorld_NPCs` 之前，所以在同一帧。实测：13 次自然生成里，生成后读到的 `ai` 全为 0，同一帧 `UpdateWorld_NPCs` 之后绿史莱姆已是 `ai[2] = 1`、`ai[0] = −99`，兔子与 359 是 `ai[0] = 1`。与 green-slime 对照衔接时，自然生成的史莱姆在出生帧就要跑一次 `UpdateNPC`。

**与单次夹具的区别。** 单次尝试（§3.1）清空 NPC、不跑 `Player.Update`、`townNPCs = 0`、`afkCounter = 0`、每次重新设种；完整世界保留向导与老人、每帧跑 `Player.Update`（`townNPCs`、`afkCounter` 由游戏算出）、`UpdateWorld_NPCs`（`nearbyActiveNPCs` 由 `NPC.CheckActive` 累加，`noSpawnCycle` 由消失/死亡设置）、`UpdateWorld_Time`（时间推进），并保持同一条流。仍然的夹具差别见 §5。

## 4. Lean 模型

`OriginalForestSpawn.attempt world player rng : Except Stop Outcome × Trace` 对应一次 `NPC.SpawnNPC()`（只有 `player` 一名活动玩家）。连续推进时把上一帧返回的 `Trace.rng` 作为下一帧的 `rng`，即保留 `SwapRandom("SpawnNPC")` 的同一条流（[replay/Continuous.lean](replay/Continuous.lean)）。

输入：

- `World`：
  - `tile : Int → Int → Option Tile`——**按坐标查询**，与游戏读 `Main.tile[x, y]` 一样，一次尝试最多读几千格（玩家周围约 ±140 × ±100）；调用方从自己的世界存储回答，不需要每帧构建快照。`none` 表示调用方答不出，结果为 `unsupported`。对照用的 `boxLookup` 只是把采集的方框包装成这个函数。
  - `maxTilesX/Y`、`worldSurface`、`rockLayer`、`UnderworldLayer`、`spawnTileX`、`NPC.sWidth/sHeight`、`dayTime`、`time`、`windSpeedTarget`、`defaultSpawnRate/MaxSpawns`、`Spawner.spawnSpaceX/Y`、`oceanDistance/beachDistance`、三个小动物概率、`fairyLog`、`savedAngler`、`ReadyToFindBartender`、`isThereAWorldSurface`、`expertMode`、`noSpawnCycle`、`Player.AFKTimeNeededForNoWormSpawns`（300）、活动 NPC 类型列表（`AnyNPCs` / `CountNPCS`）；五张表 `tileSolid`、`tileSolidTop`、`wallHouse`、`InheritTypeOfTileBelowForNPCSpawning`、`AllowsUndergroundDesertEnemiesToSpawn`；`offFlags`：本范围要求为假的世界标志（由 `probe/tolean.py` 按解释器实际读过的静态字段生成；连续对照里雨、史莱姆雨、血月、日食、入侵、大风天按帧给出）。
- `Player`：`active`、`dead`、`position`、宽高、`luck`、`nearbyActiveNPCs`、`townNPCs`（`int`）、`afkCounter`、手持物品、`offFlags`（地带、蜡烛、增益、`scope`）。
- `Rng`：SpawnNPC 流的 56 项表与游标。

输出：

- `Outcome`：`noSpawnCycle`（本帧只清标志，不抽随机数）、`notEligible`、`tooManyNPCs`、`rateRoll v`、`noSpawnTile`、`onScreen x y`、`postCheck why`、`spawned [(type, x, y)…]`（按顺序的每次 `NPC.NewNPC(…, x, y, type, …, 255)`，`Bottom = (x, y)`；小动物成群时有多个）、`nothing site`。
- `Stop`：`unsupported why`（离开本范围，给出标志名或 IL 偏移）。
- `Trace`：最终 `Rng`、每次抽取（IL 位置、调用、结果）、`spawnRate`、`maxSpawns`、出生矩形、安全区、每次选点、选中瓦片与 `inSafeX`、屏幕检查矩形、`groundY`、地面类型、墙类型、`waterTile`、史莱姆选择。

转译的路径（白天、单人、Classic、普通种子、无事件）：`GetSpawnRate`（深度档位、已有 NPC 档位、城镇 NPC 1/2/≥3 的抽取与 `spawnFriendly`）、选点与屏幕检查、`SetSpawnFlagsForChosenTile`、`SpawnAnNPC` 的：

- 友好小动物分支 `IL_25ad`（草地，以及地表线以下、岩石层以上的任意瓦片：清晨鸟、臭虫群、蝴蝶群、鸟、金兔、金松鼠、兔子、松鼠）；
- 水面 `IL_1fce`（`Next(4) ≠ 0` 时最后不生成）；
- 精灵 `RollLuck(500)`、侏儒（含在泥土墙上真的生成侏儒 624）；
- 地下小动物 `IL_7f67` / `IL_8035` / `IL_80f5`（448/357、447/300、359）；
- 地表白天分支：小动物 `IL_98fe`（含臭虫/蝴蝶成群与金色小动物）、`IL_9f78`、香蒲 `IL_9ffa`、清晨鸟 `IL_a17d`、鸟 `IL_a2ba`、绿/紫/蓝史莱姆；
- 岩石层以上的地下敌怪分支开头 `IL_b8a0`：巨型蠕虫 `Next(50)`（`noWorms` 时跳过）、冰雪史莱姆、`GetBasicSlimeToSpawn(false)` 的黄/蓝/红史莱姆；
- `Spawner.SpawnNPC` 对 `NPCID.FromNetId(type) == 1` 的所有史莱姆（蓝、绿、紫、红、黄、丛林）做 `RollLuck(180)` 粉史莱姆判定（映射表从宿主读出：[NPCID.NetIdMap.json](probe/il/NPCID.NetIdMap.json)）。

`noWorms` 按 IL 由三者合成：玩家所在瓦片是房屋墙、附近有城镇 NPC、`afkCounter ≥ 300`（站着不动约 5 秒后就成立）。

与原版对照的内容：每次尝试（或每帧）比较抽取次数、整张 `SeedArray`、原版生成的全部 NPC（netID 与 `Bottom`）或「未生成」。

## 5. 不适用的条件

以下情况 Lean 报 `unsupported`，不给结论；采集中实际遇到的次数见 [results.txt](results.txt) 与 [continuous.txt](continuous.txt)。

- **离开已转译的路径**：水中小动物（`IL_1fd3`，`Next(4) == 0`）、地下水（`IL_1f3d`）、友好生成的水面与雪地/丛林/沙子小动物、岩石层以下（洞穴敌怪 `IL_b8a6`、友好洞穴小动物 `IL_3afb`）、海洋/海滩、空中选点（`skyMob`）、世界中心以外三分之一、离出生点超过 `maxTilesX/8`、附近有香蒲 519、大理石/花岗岩附近、站在活树墙上的侏儒判定、有自己分支的地面类型（蘑菇 70、丛林 60、腐化与猩红各砖等）、大风天的蝴蝶群。
- **世界与玩家状态**：夜晚、困难模式、特殊种子、血月/日食/南瓜月/霜月、入侵与旧日军团、沙尘暴、下雨与史莱姆雨、大风天、节日与派对、旅行模式、专家与大师、`downedBoss3`、`downedGoblins`、`NPC.downedBoss2` 且未救酒馆老板；玩家所在生物群系地带、蜡烛、隐身/镇静/向日葵/垂钓套装/战斗药水、`scope` 或手持狙击步枪/望远镜、地狱高度的城镇 NPC、`luck ≠ 0`（`RollLuck` 先抽 `NextFloat`，未转译）、附近有仙灵。
- **多人**：只转译一名活动玩家。
- **`NPC.NewNPC` 与之后**：槽位选择、`SetDefaults`、同步。所有对照都验证了对已遇到的类型 `NewNPC` 不从该流抽随机数（史莱姆、兔子、松鼠、鸟、臭虫、蝴蝶、蠕虫、地下小动物、侏儒未出现）。
- **夹具本身**：单次尝试的采集里玩家不运行 `Player.Update`；连续采集里玩家从不输入，所以 300 帧后成为 AFK；为避免 `Player.Hurt` 调用需要客户端字体的 `CombatText`，每帧把玩家设为无敌（没有接触伤害和击退）；`fw_desktop` 用每帧扫描代替桌面光照引擎驱动的场景扫描，频率是否与客户端一致没有在客户端实测；`Main.CurrentFrameFlags.ActivePlayersCount` 在宿主中为 0（只影响入侵 Boss 上限）；不运行 WorldGen 随机更新，瓦片不变。`sWidth × sHeight` 在服务器 IL 里是常量 1920 × 1200；只反汇编了服务器程序集。
