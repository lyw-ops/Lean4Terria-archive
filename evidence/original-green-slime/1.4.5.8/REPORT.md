# 绿史莱姆逐帧 AI 与物理：Lean 与 1.4.5.8 原版对照

对照基准为桌面版 Terraria 1.4.5.8 普通难度（Classic）。对象是绿史莱姆（`type = 1`、`netID = -3`、`aiStyle = 1`）。原版证据来自本机 Steam 安装的 `TerrariaServer.exe`，在私有 Mono 宿主里直接调用 `NPC.UpdateNPC`。Lean 实现在 [`Lean4Terria/OriginalGreenSlime.lean`](../../../Lean4Terria/OriginalGreenSlime.lean)，瓦片碰撞复用 `OriginalCollision`。

## 结果

88 个场景、61,313 帧（含 88 个第 0 帧）、4,843,727 个值与原版逐位一致，差异为 0。其中 87 个场景全程比对；`rock_web_unsupported` 按设计在第 1 帧后停止（体内是蛛网，属于未转译路径），其余 500 帧未比对。

```
TOTAL cases 88, frames 61313 (incl. frame 0), values 4843727, frames with differences 0, differing values 0, frames not compared (unsupported) 500
```

负对照：去掉「受击唤醒」规则（白天判断不再看 `life == lifeMax`）的 Lean 副本被回放拒绝，详见 [negative-control.txt](negative-control.txt)。

```
TOTAL cases 88, frames 61313 (incl. frame 0), values 4843727, frames with differences 3731, differing values 28884, frames not compared (unsupported) 500
differences by field: [(ai0, 3612), (position, 3219), (velocity, 2456), (oldVelocity, 2459), (collideY, 1754), (oldPosition, 3211), (frameCounter, 3115), (frame.Y, 1592), (ai3, 889), (aiAction, 250), (direction, 1236), (oldDirection, 1236), (timeLeft, 712), (targetRect.X, 2117), (targetRect.Y, 951), (collideX, 75)]
```

改动只有一行（`replay.sh --mutant` 用 `sed` 生成，`mutant/mutation.diff`）：

```diff
-  let aggressive := !(world.dayTime && n.life == n.lifeMax &&
+  let aggressive := !(world.dayTime &&
```

## 重跑

```bash
bash .lake/original-green-slime/1.4.5.8/replay.sh
```

```bash
bash .lake/original-green-slime/1.4.5.8/replay.sh --mutant
```

```bash
bash .lake/original-green-slime/1.4.5.8/replay.sh --capture
```

- 第一条：在 `build/` 私有编译模块，回放 `cases/*.txt`，写出 [results.txt](results.txt)、[coverage.txt](coverage.txt) 和 [SHA256SUMS](SHA256SUMS)。只需要 Lean 工具链，不需要原版。
- 第二条：把模块复制到 `mutant/` 并做一处改动，用同一回放比对，必须报告差异。
- 第三条：重新采集原版证据（需要本机 Steam 安装），再执行第一条。采集约 8 分钟。

编译方式与其他私有对照相同：`build.sh` 用 `lean -o` 输出到 `build/lib`，共享构建里的 Lean4Terria `.olean` 以只读符号链接镜像过来。共享构建、Steam 安装和 `~/Library/Application Support/Terraria` 都只读；采集结束时检查真实存档目录里没有比本次采集更新的文件（[probe/work/real-saves-check.txt](probe/work/real-saves-check.txt)）。

## 原版采集方式

- 宿主：`probe/tools/setup_host.sh` 从 Steam 安装复制启动器，`TerrariaServer.exe` 和依赖以符号链接引用，`Probe.exe` 由 `probe/tools/build_host.py` 生成（与 starter-melee、item-sorting 等对照同一套命令流宿主）。
- 世界：每个场景复制一份种子 `42` 小世界（`probe/source/seed42_small.wld`，SHA-256 `910d73d8…75652`），由专服路径加载。所有 `Main.npc` 槽先设为非活动，再用 `Main.tile[x, y] = new Tile()` 清空 `REGION = (1928, 220)–(2072, 296)`，写入竞技场：地板顶面第 `290` 行、6 格厚的地板和左右墙，以及场景自己的石块（`1`）、木平台（`19`，`frameY = 0`）、半砖和斜坡。随后把整块区域读回，作为 Lean 的地形输入。
- 玩家：`Main.player[1]`（`myPlayer = 1`）以非本地方式出生，之后不运行 `Player.Update`。每帧由命令流写入位置、`dead`、`ghost`、`aggro`、`itemAnimation`。
- 随机流：`NPC.NewNPC` 之前把 `Main.rand` 换成 `new UnifiedRandom(seed)`，每帧读出整张 `SeedArray`。
- 每帧顺序：写入玩家输入和受击事件 → `Main.npc[0].UpdateNPC(0)` → 读出字段。第 0 帧是 `NPC.NewNPC(null, x, y, -3, 0, 0, 0, 0, 0, 255)` 之后的状态。
- 采集脚本：[probe/capture.py](probe/capture.py)、[probe/scenarios.py](probe/scenarios.py)、[probe/slimelib.py](probe/slimelib.py)。原始记录在 `probe/work/<场景>.json`，回放输入与期望值在 `cases/<场景>.txt`。

宿主断言了以下前提，任一不成立即中止：`netMode = 0`、`dedServ`、`GameMode = 0`、非困难模式、无特殊种子、只有玩家 1 活动、`NPCID.Sets.SlimeCanContainItems[1]` 为真、`TakesDamageFromHostilesWithoutBeingFriendly[1]` 为假、竞技场内没有液体、玩家 `tankPet = -1`。

## Lean 接口：输入与输出

`OriginalGreenSlime.update world players rng slime : Step` 对应一次 `NPC.UpdateNPC(i)`。

输入：

- `Slime`：当前史莱姆状态（位置、速度、旧位置、旧速度、方向、目标、`ai[0..3]`、`aiAction`、碰撞标志、生命、`timeLeft`、`gfxOffY`、`stepSpeed`、`stairFall`、`immune[]`、`frame.Y`、`frameCounter`、颜色、`targetRect` 等）。
- `World`：碰撞网格（瓦片编号、形状、虚化、`frameY`、漆色）与 `OriginalTileRules.collision`，`Main.dayTime`、`Main.slimeRain`、`Main.worldSurface`、`Main.rockLayer`、`Main.maxTilesX/Y`（网格尺寸）、`NPC.activeRangeX/Y`、`NPC.activeTime`、`NPC.sWidth/sHeight`，以及取帧用的帧高与帧数。
- `Player` 数组：编号、`active`、`dead`、`ghost`、位置、宽高、`aggro`、`itemAnimation`、`npcTypeNoAggro[1]`。
- `Rng`：`Main.rand` 的 56 项表和游标。

输出：下一帧 `Slime`、下一帧 `Rng`、静态字段 `NPC.gravity`、`CheckActive` 写给各玩家的 `nearbyActiveNPCs` 增量，以及 `unsupported`（走到未转译路径时给出原因，不猜测结果）。

`spawn world x y` 对应 `NPC.NewNPC(…, -3, …)`：`SetDefaults(-3)` 的常量（`SetDefaults(1)` 后缩放 `0.9`，宽 21、高 17、生命 14、伤害 6、防御 0、击退抗性 1.2、价值 3、alpha 175、颜色 `(0, 220, 40, 100)`），`Bottom = (x, y)`，`timeLeft = (int)(activeTime × 1.25)`。

### 回放比对的字段

每帧比对 79 项，含整张随机表。浮点数按 `Float32` 位比较，`frameCounter` 按双精度值比较：

`active`、`life`、`lifeMax`、`damage`、`defense`、`defDamage`、`defDefense`、`width`、`height`、`scale`、`knockBackResist`、`value`、`alpha`、`npcSlots`、`position`、`velocity`、`oldPosition`、`oldVelocity`、`direction`、`directionY`、`oldDirection`、`oldDirectionY`、`spriteDirection`、`target`、`oldTarget`、`aiAction`、`collideX`、`collideY`、`wet`、`timeLeft`、`justHit`、`netUpdate`、`gfxOffY`、`stepSpeed`、`stairFall`、`rotation`、`soundDelay`、`ai[0..3]`、`localAI[0..3]`、`immune[255]`、`immune[1]`、`frame.Y`、`frameCounter`、`color`、`targetRect`、`despawnEncouraged`、`NPC.gravity`、`Main.player[1].nearbyActiveNPCs`、`Main.rand.SeedArray[1..55]`，以及在这些路径上应保持不变的 `type`、`netID`、`aiStyle`、`wetCount`、`lavaWet`、`honeyWet`、`shimmerWet`、`noGravity`、`noTileCollide`、`lavaImmune`、`friendly`、`townNPC`、`boss`、`confused`、`extraValue`、`whoAmI`、`netOffset`、`frame.Width/Height`。

### 取帧

`FindFrame` 的史莱姆分支每帧给 `frameCounter` 加 1，跳起或下落再加 1，落地蓄力（`aiAction = 1`）再加 1；满 8 时 `frame.Y` 前进一帧并清零，超过最后一帧回到 0。专服没有贴图，帧高按 `1` 计，所以采集到的 `frame.Y` 就是帧序号。桌面客户端的帧高是 `NPC_1` 贴图高度除以 `Main.npcFrameCount[1]`：贴图 32×52、帧数 2，帧高 26，`frame.Y = 帧序号 × 26`。Lean 的 `World.frameHeight` 是输入；客户端数值是由公式推出的，没有在客户端实测。

## 随机输入

覆盖路径上，`Main.rand` 只在第一次更新时抽取，用于决定体内物品（`AI_001_Slimes` 开头与 `AI_001_Slimes_GenerateItemInsideBody`）：

- `Next(20) == 0`：`GenerateItemInsideBody`，`Next(4)` 选类别，再 `Next(7)`、`Next(4)`、`Next(2)` 加 `Next(11, 15)` 或 `Next(699, 703)`，或 `Next(3)`。
- 否则 `Next(40) == 0`：地表得到云块 `751`；地下（`position.Y / 16 > worldSurface`）非岩石层 `Next(3)` 得到 `2/3/9`，岩石层 `Next(10)`、`Next(4)` 得到 `3609/3/150/3086/3081`。
- 否则中心在地表线以下时 `Next(500) == 0` 得到 `539`。

每帧比对整张随机表，因此抽取次数和顺序都被核对。在受支持的路径上，其余帧原版都没有抽取：87 个场景只有第 1 帧随机表变化；`rock_web_unsupported` 的蛛网史莱姆从第 2 帧起每帧抽 `Next(120)`（放置蛛网），这正是 Lean 报 `unsupported` 的路径，所以 [coverage.txt](coverage.txt) 中该项计数为 586 = 87 + 499。

## 覆盖的场景

| 场景 | 帧数 | 内容 |
|---|---:|---|
| `day_passive_right` | 900 | day, full life, player to the right: one TargetClosest on frame 1, then hops right on the timer |
| `day_passive_left` | 900 | day, full life, player to the left |
| `day_player_crosses` | 900 | day: the player jumps from right to left at frame 300; a passive slime keeps its direction |
| `night_follow` | 1200 | night: the slime retargets before each jump while the player switches sides every 150 frames |
| `hurt_wake_day` | 900 | day: a hit at frame 250 (life 14 -> 9, justHit) makes the slime aggressive; player on the left |
| `hurt_wake_right` | 900 | day: hit at frame 120 while the player is to the right, then the player moves left at 400 |
| `knockback_day` | 700 | day: hit at frame 200 with knockback (-4.5, -3) away from the player on the right: air drag 0.93 |
| `knockback_into_pillar` | 700 | night: knockback into a 12-tile pillar on the left, then steering back towards the player |
| `dead_at_zero` | 260 | life set to 0 at frame 200 deactivates the slime on the next update |
| `wall_turn_day` | 1500 | day: a 12-tile wall at x=2012 between slime and player; the long jump ends where it began -> turn |
| `wall_turn_night` | 1500 | night: same wall, the slime retargets after each turn cool-down |
| `wall_adjacent_day` | 900 | day: slime spawned against a 12-tile wall on its right, player behind the wall |
| `pit_night` | 1200 | night: slime in a 3-tile-wide pit with 12-tile walls, player above to the right |
| `low_wall_hop` | 1200 | night: a 2-tile wall the slime can clear with the long jump |
| `platform_up` | 1200 | night: platform row y=285 x=1990..2030, player on it; the slime jumps through from below |
| `platform_down` | 1200 | night: slime spawned on the platform (y=285), player on the floor below to the right |
| `ceiling_bump` | 900 | night: a stone ceiling 3 tiles above the floor makes the jump hit its head (Collision.up) |
| `half_and_slopes` | 1500 | night: half bricks, slopes 1-4 and a 1-block step on the floor towards the player |
| `stairs_up` | 1500 | night: a staircase of half bricks and blocks up to a ledge where the player stands |
| `sneaking_player` | 900 | night: player aggro -1000 and no item animation -> TargetClosest keeps the old facing |
| `sneaking_attacking` | 900 | night: aggro -1000 but itemAnimation 10 -> facing is updated again |
| `aggro_bonus` | 600 | night: aggro +400 (only the distance score changes with one player) |
| `player_dead` | 700 | night: the player is dead from frame 150 (not tracked; facing stays) |
| `player_ghost` | 500 | night: ghost player from frame 1 (never tracked, target falls back to 0) |
| `despawn_far` | 5 | player beyond NPC.activeRangeX: CheckActive deactivates the slime on frame 1 |
| `offscreen_timeout` | 960 | player 1000 px above: inside the active range, off the screen rectangle; timeLeft 937 runs out |
| `screen_return` | 700 | player off screen (1000 px above) for 300 frames, then back: timeLeft is refreshed to 750 |
| `platform_stairs` | 1500 | night: sloped platform stairs up to a platform on both sides, player on top |
| `platform_stairs_down` | 1200 | night: slime spawned on the platform top, player on the floor beyond the down stair |
| `underground_day` | 900 | day with Main.worldSurface = 250 (arena below it): aggressive even at full life |
| `rock_layer` | 600 | Main.worldSurface = 200, rockLayer = 280: rock-layer item roll branch |
| `item_roll_0` | 400 | seed 14: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `item_roll_1` | 400 | seed 35: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `item_roll_2` | 400 | seed 58: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `item_roll_3` | 400 | seed 81: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `item_roll_4` | 400 | seed 102: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `item_roll_5` | 400 | seed 125: Next(20) == 0 -> GenerateItemInsideBody (surface) |
| `cloud_slime_0` | 700 | seed 45: ai[1] = 751, cloud slime falls slower (gravity * 0.6 less) and tints |
| `cloud_slime_1` | 700 | seed 62: ai[1] = 751, cloud slime falls slower (gravity * 0.6 less) and tints |
| `underground_roll_0` | 500 | seed 137 with worldSurface = 250: underground item roll (dirt/stone/wood) |
| `underground_roll_1` | 500 | seed 154 with worldSurface = 250: underground item roll (dirt/stone/wood) |
| `underground_roll_2` | 500 | seed 146 with worldSurface = 250: underground item roll (dirt/stone/wood) |
| `underground_roll_3` | 500 | seed 148 with worldSurface = 250: underground item roll (dirt/stone/wood) |
| `underground_dirt` | 500 | seed 45: ai[1] = 2 (dirt): +9 on the ground timer |
| `underground_wood` | 500 | seed 212: ai[1] = 9 (wood): defense + 16 |
| `rock_granite` | 500 | seed 488: ai[1] = 3086 (granite): defense + 16, knockBackResist 0 |
| `rock_marble` | 500 | seed 62: ai[1] = 3081 (marble): defense + 16, knockBackResist 0 |
| `rock_web_unsupported` | 500 | seed 154: ai[1] = 150 (cobweb slime places tiles): the port must stop and report it |
| `random_00`–`random_39` | 各 600 | 由 `scenarios.scenario_random(i)`（`random.Random(7001 + i)`）生成：石柱、半砖与斜坡凸起、平台、悬空石檐，昼夜随机，玩家在地面或台上移动并随机潜行、攻击、死亡，约半数在随机帧受击（多数带击退速度），四分之一把 `worldSurface` 设为 250 |

分支计数来自原版数据本身（[coverage.txt](coverage.txt)）和回放对更新前状态的判定（[results.txt](results.txt) 末尾）：

| 分支（原版数据统计） | 帧数 | 场景数 |
|---|---:|---:|
| timeLeft refreshed (player near screen) | 56018 | 87 |
| collideY | 40847 | 87 |
| aggressive timer (+2 per grounded frame) | 29010 | 67 |
| air steering frames (|vx| changing while airborne) | 20083 | 87 |
| frame.Y advanced | 11783 | 87 |
| passive timer (+1 per grounded frame) | 11334 | 27 |
| hit wake (life < lifeMax) | 10497 | 24 |
| frame.Y wrapped to 0 | 5867 | 87 |
| timeLeft running down (player off screen) | 4652 | 33 |
| ground pause frames (vy == 0 before gravity) | 3399 | 87 |
| defense changed by an item | 2100 | 4 |
| collideX | 1518 | 28 |
| turn cool-down frames (1 < ai[2] < 200) | 1186 | 4 |
| Main.rand drawn this frame | 586 | 87 |
| colour changed (item tint) | 534 | 10 |
| direction changed | 225 | 87 |
| jump: short/normal (vy = -6), next stage -1120 | 192 | 87 |
| jump: normal (vy = -6), next stage -2120 | 174 | 86 |
| jump: long (vy = -8) | 141 | 83 |
| directionY changed | 93 | 87 |
| inactive frames | 90 | 3 |
| first frame: ai[2] 0 -> 1, ai[0] = -100 | 87 | 87 |
| head bump (Collision.up -> vy = 0.01) | 19 | 6 |
| turn after long jump (ai[2] = 200) | 6 | 4 |

| 分支（回放对更新前状态的判定） | 次数 |
|---|---:|
| air: steering branch | 3671 |
| air: drag 0.93 (moving against direction) | 206 |
| ground: landed where the long jump began (turn) | 6 |
| ground: embedded after landing, x -= vx + dir | 3 |
| air: wall push-back (collideX, \|vx\| = 0.2) | 0 |
| air: embedded, x -= vx + dir | 0 |

第一次更新后的体内物品 `ai[1]` 分布（场景数）： {-1: 68, 2: 1, 3: 2, 8: 1, 9: 2, 12: 1, 14: 1, 58: 2, 71: 1, 72: 1, 150: 1, 292: 2, 701: 1, 751: 2, 3081: 1, 3086: 1}

## 未覆盖范围

以下路径在 Lean 中返回 `unsupported` 或明确未转译，回放遇到时停止比对该场景：

- 液体：`wet`、熔岩、蜂蜜、微光的碰撞、重力、上浮和溅射。竞技场断言无液体，史莱姆 AI 的水中分支（`wet`）直接报 `unsupported`。
- 漆色：脚下有漆的实心瓦片会改变史莱姆颜色，Lean 只检测并报 `unsupported`。
- 体内物品的行为：已转译 `751` 云块（空中减重力）、`2` 泥土（地面计时 +9）、`3` 石块（下落加速）、`9` 木头、`3086` 花岗岩、`3081` 大理石（防御、击退抗性）。需要投射物、放置瓦片或其他系统的 `539`、`150`、`3609`、困难模式矿石、派对与节日物品等报 `unsupported`；`rock_web_unsupported` 场景验证了这一点。物品颜色表全部从 IL 提取（`probe/tools/tint_table.py`），火把 `8` 只在 `getGoodWorld` 染色。
- `ai[0] = -999` 的特殊生成、`ai[1] = 75` 的混沌种子发光史莱姆。
- 特殊种子（`remixWorld`、`getGoodWorld`、`noTrapsWorld`、`notTheBeesWorld`、`vampireSeed`、skyblock）、史莱姆雨、困难模式、Expert/Master。
- `StrikeNPC` 本身：伤害随机、击退计算、`HitEffect` 的粒子和随机抽取。受击唤醒用 `life`、`justHit` 和可选的击退速度作为输入事件写入，这些是 `StrikeNPC` 会留下的字段。
- 多名玩家同时在场时的目标竞争、`tankPet`。采集只有一名玩家；`TargetClosest` 的多人循环已转译但未实测。
- 增益和减益、传送带（`Sets.ConveyorBeltCollision[1]` 为真，竞技场没有传送带，原版 `StepConveyorBelt` 未改变任何字段）、压力板（`SwitchTiles`）、多人同步与 `netOffset` 平滑、光照和不消耗随机数的粒子。
- `stairFall`：史莱姆的 `fall` 恒为假，平台斜坡上不会进入下落穿透，采集中始终为 `0`。
- 未在原版数据中观察到、但已转译的分支：空中撞墙回推（`collideX` 且 `|velocity.X| = 0.2`）、空中嵌入修正，计数见上表。
- 正式会话接入、刷怪、玩家接触受伤与死亡掉落留给后续任务。

## 文件

- [`Lean4Terria/OriginalGreenSlime.lean`](../../../Lean4Terria/OriginalGreenSlime.lean)：实现。
- [replay/Replay.lean](replay/Replay.lean)：逐帧回放与比对；[replay/coverage.py](replay/coverage.py)：从原版数据统计分支。
- [cases/](cases/)：每个场景的输入与期望值；[results.txt](results.txt)、[coverage.txt](coverage.txt)、[negative-control.txt](negative-control.txt)、[SHA256SUMS](SHA256SUMS)。
- [probe/](probe/)：原版采集脚本、私有宿主工具和反汇编辅助（`probe/tools/prune_il.py` 只用于阅读 IL，`probe/il/` 是读过的方法）。
