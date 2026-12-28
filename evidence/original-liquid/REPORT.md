# 原版液体更新：第一段 Lean 移植与逐帧对照（1.4.5.8 Classic）

## 结论

- `.lake/original-liquid/draft` 是独立的 Lake 包。它手工移植了原版 `Liquid.UpdateLiquid`、`Liquid.Update`、`AddWater`、`DelWater`、`LiquidBuffer`，液体接触的 `LiquidCheck`、`GetLiquidMergeTypes` 和融合方块放置，`TileFrame` 中与液体队列相关的部分，以及睡莲 `CheckLilyPad`。
- 原版采集共 23 个场景，其中 21 个是受控小地形，2 个是种子 42 的真实地形。从相同初始状态起，Lean 与原版在 3,123 帧（含第 0 刻）中全部一致，没有分歧。核对内容包括：
  - 队列每个槽的 `x/y/kill/delay`；
  - `LiquidBuffer`；
  - 440,685 个格状态，每格核对方块编号、active/half/inActive、坡度、液体量、液体类型、`skipLiquid` 和 `checkingLiquid`；
  - `numLiquid`、`wetCounter`、`stuck*`、`panicCounter`、`quickFall`；
  - `UpdateLiquid` 随机流的抽取次数。
- 首要目标是正常水流和可验证的队列，已端到端完成。下落、侧流、平台、斜坡和半砖、促动块、少量液体、饱和水池、两种液体接触、处理队列分片、`LiquidBuffer` 溢出、`quickSettle`、地狱蒸发和微光均已覆盖。
- 3 组阴性对照都被比较器检出，说明一致的结果来自逐项核对，比较器并非放过了差异。

## 测试条件与隔离

- 原版：本机 Steam 版 `TerrariaServer.exe` 1.4.5.8，sha256 `513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa`。宿主是游戏自带 Mono 启动器的私有副本（`native/host/Probe.app`），从 `.lake/original-crafting/1.4.5.8/native-probe.txt` 记录的探针复制工具后，加了 4 个液体操作码（80 设液体、81 导出队列与缓冲、82 导出 skip/checking、83 单条 `Update`）。
- 隔离：`HOME` 和 `TMPDIR` 指向 `native/work/home`，`Program.SavePath` 指向各场景的 `native/work/<场景>.save`。不开端口，不联网。
- 世界：`seed42_small.wld` 的只读私有副本 `native/work/seed42_liquid.wld`。每轮前后的 sha256 都是 `910d73d8…75652`，没有变化。Steam 安装、真实存档和仓库源码只读取，没有写入。
- 运行方式：专服程序集，`dedServ`，`Main.netMode = 0`，以 `serverLoadWorldCallBack` 完整加载世界。每个场景单独起一个宿主进程，约 2.5 秒；真实地形大框约 17 秒。

## 原版帧序（IL 证据，`native/il/`）

1. `Main.UpdateWorld_WorldGenAndInvasion` 调用 `WorldGen.UpdateWorld`。后者执行 `Liquid.skipCount++`，`skipCount > 1` 时在 `Main.SwapRandom("UpdateLiquid")` 下调用 `Liquid.UpdateLiquid()`，然后清零。所以**液体每 2 个游戏帧更新一次**。报告里的“刻”指一次 `UpdateLiquid`。
2. 客户端的 `Main.DoUpdate` 每帧改写 `Liquid.cycles = (int)(17 − 10·gfxQuality)` 和 `curMaxLiquid = (int)(25000·(0.25 + 0.75·gfxQuality))`。`quickSettle` 时改为 `curMaxLiquid = maxLiquid`、`cycles = 1`。专服（`netMode 2`）则是 `cycles = 10 + 玩家数/3`、`curMaxLiquid = 25000 − 250·玩家数`。探针固定 `gfxQuality = 1`，即 `cycles = 7`、`curMaxLiquid = 25000`，每刻按 `DoUpdate` 的方式写入。
3. `UpdateLiquid` 先调用 `tilesIgnoreWater(true)`：格栅 546 和巨石类 138/484/664/711–716 暂时视为非固体。接着 `wetCounter++`，按 `curMaxLiquid / cycles` 切出本刻要处理的队列片。队列项若带 `skipLiquid` 就只清除标记；否则调用 `Update`。`wetCounter` 回绕时，倒序扫描队列：`kill ≥ 8` 的项先把液体量 254 补成 255，再 `DelWater`。之后把 `LiquidBuffer` 搬回队列，并更新 stuck 计数。
4. 随机数：`WorldGen.genRand` 就是 `Main.rand`。在 `SwapRandom("UpdateLiquid")` 下，它是一条按世界种子初始化的独立流。实测第 0 刻的状态等于 `UnifiedRandom(42)`（每个场景都校验）。只有两处会抽取：三格平均四舍五入到 254 时的 `Next(30)`，以及融合方块放置。
5. 关键方法：`Liquid.Update.il`（流动，1,983 行）、`Liquid.UpdateLiquid.il`、`Liquid.AddWater.il`、`Liquid.DelWater.il`、`LiquidBuffer.*.il`、`Liquid.LiquidCheck.il`、`Liquid.GetLiquidMergeTypes.il`、`Liquid.CreateLiquidMergeTile.il`、`WorldGen.TileFrame.il`、`WorldGen.SquareTileFrame` 的调用序、`WorldGen.CheckLilyPad.il`、`Main.DoUpdate.il`、`WorldGen.UpdateWorld.il`。另有便于阅读的精简版 `.short`。

## 对照方法

- 原版侧（`native/liquidlib.py`）的流程：
  1. 加载世界，调用 `Liquid.ReInit()`，并把 `numLiquidBuffer` 置 0；
  2. 合成场景先用新 `Tile` 填满场景框（含 4 格边距），再按 ASCII 地图放置方块和液体；真实场景保留原地形；
  3. 记录播种前的 `pre` 状态，其中包括世界加载后残留的 skip/checking 标记；
  4. 用原版 `Liquid.AddWater` 按记录的顺序播种，或者像水桶、挖掘那样调用 `WorldGen.SquareTileFrame`；
  5. 每刻写入 `cycles` 和 `curMaxLiquid`，执行 `SwapRandom("UpdateLiquid")` 和 `Liquid.UpdateLiquid()`，然后导出队列、缓冲、框内全部格、标记、静态量和随机流状态。
- Lean 侧（`draft/Replay.lean`）从同一个 `pre` 状态开始，用移植的 `addWater` / `squareTileFrameLiquid` 按同样的顺序播种，再逐刻调用移植的 `updateLiquid`。
- `native/compare.py` 逐刻比较，第一处不同即报告首次分歧（刻、字段和细节）。第 0 刻列出全部非空格；之后各刻列出有液体、有队列标记或地形相对第 0 刻变化的格。两侧使用同一过滤规则。

## 结果

| 场景 | 说明 | 液体刻 | 结果 | 逐帧一致 | 核对格 | 队列槽 | 随机抽取 | 液体总量 |
|---|---|---:|---|---:|---:|---:|---:|---|
| `fall_shaft` | 一格满水下落 6 格，落地后在 5 格宽的地面上摊开 | 60 | 一致 | 61/61 | 295 | 66 | 0 | 255 → 255 |
| `spread_flat` | 一格满水在 25 格宽的地面上摊开（2/3/4/5/7 格平均、少于 3 的偏置、蒸发） | 150 | 一致 | 151/151 | 3,675 | 313 | 0 | 255 → 350 |
| `small_amounts` | 地面上孤立的 1、2、12、40 份（DelWater 的 <2、<20 分支） | 80 | 一致 | 81/81 | 1,583 | 183 | 0 | 55 → 80 |
| `pool_rest` | 静止的 6×3 饱和水池：kill 计数与移出队列 | 30 | 一致 | 31/31 | 580 | 144 | 0 | 4590 → 4590 |
| `dam_break` | 3×4 满水柱放入 12 格宽的空腔 | 200 | 一致 | 201/201 | 2,973 | 453 | 0 | 3060 → 3024 |
| `dam_break_reverse` | 同上地形，按行优先的逆序播种（帧序与队列顺序） | 200 | 一致 | 201/201 | 2,976 | 508 | 0 | 3060 → 3066 |
| `platform` | 水穿过一排木平台，落在石头上 | 60 | 一致 | 61/61 | 418 | 78 | 0 | 255 → 252 |
| `slopes_halfbricks` | 水池在石斜坡和半砖间摊开（Liquid 视为实心） | 150 | 一致 | 151/151 | 1,022 | 211 | 31 | 1530 → 1529 |
| `actuated` | 一排被促动的石块对液体不算实心 | 40 | 一致 | 41/41 | 210 | 53 | 0 | 255 → 255 |
| `create_on_254` | 满水格下方是 254：下落量 1 时源格不减（凭空多 1） | 20 | 一致 | 21/21 | 52 | 18 | 0 | 509 → 510 |
| `random_254` | 三格平均取整到 254 时抽取 Next(30) | 60 | 一致 | 61/61 | 195 | 24 | 8 | 762 → 765 |
| `lava_spread` | 13 格宽地面上的岩浆：两次更新之间等待 5 次，LavaCheck | 120 | 一致 | 121/121 | 1,353 | 756 | 0 | 255 → 273 |
| `honey_spread` | 13 格宽地面上的蜂蜜：两次更新之间等待 10 次，HoneyCheck | 150 | 一致 | 151/151 | 1,533 | 1,346 | 0 | 255 → 273 |
| `water_lava_contact` | 水与岩浆接触：LiquidCheck 生成黑曜石 56 | 150 | 一致 | 151/151 | 2,370 | 1,053 | 8 | 2040 → 1044 |
| `water_honey_contact` | 水与蜂蜜接触：LiquidCheck 生成蜂蜜块 229 | 150 | 一致 | 151/151 | 2,237 | 959 | 10 | 2040 → 793 |
| `queue_slices` | curMaxLiquid 35、cycles 7：每次处理 5 项（队列分片；峰值 27，未达缓冲门槛） | 200 | 一致 | 201/201 | 3,428 | 1,830 | 0 | 3060 → 3080 |
| `buffer_overflow` | curMaxLiquid 14、cycles 7：每次处理 2 项，超出 curMaxLiquid − 1 的 AddWater 转入 LiquidBuffer | 300 | 一致 | 301/301 | 5,276 | 3,911 | 8 | 3060 → 3071 |
| `quick_settle` | quickSettle（cycles 1、curMaxLiquid = maxLiquid，同 Main.DoUpdate） | 80 | 一致 | 81/81 | 1,257 | 390 | 1 | 3060 → 3094 |
| `bucket_seed` | 用 WorldGen.SquareTileFrame 播种（同水桶），而非直接 AddWater | 60 | 一致 | 61/61 | 1,041 | 587 | 0 | 3060 → 3080 |
| `underworld_evap` | 地狱分界线以下的水每次更新少 2 | 60 | 一致 | 61/61 | 443 | 412 | 0 | 1020 → 196 |
| `shimmer_spread` | 微光：无等待，ShimmerCheck | 80 | 一致 | 81/81 | 1,043 | 126 | 0 | 255 → 273 |
| `real_pond_shaft` | 种子 42 真实地形：在地表水池（x 2013–2033, y 308–317）底下挖出 3×4 的空腔 | 300 | 一致 | 301/301 | 53,101 | 4,411 | 96 | 39175 → 39243 |
| `real_pond_channel` | 种子 42 真实地形：在 y 315 挖 12 格水渠，把水池引入东侧洞穴 | 400 | 一致 | 401/401 | 353,624 | 86,016 | 2 | 181708 → 183865 |

合计：23 个场景，3,123 帧（含第 0 刻），440,685 个格状态，103,848 个队列槽。

“随机抽取”是原版 `UpdateLiquid` 流全程抽取的总次数，Lean 逐刻相等。液体总量会变，这是原版的取整行为，不是误差，详见下节。

## 原版行为要点（供接入正式版）

- **队列**
  - `AddWater` 拒绝以下格：`checkingLiquid` 已置位、离世界边 5 格以内、液体为 0、或是实心非平台块。队列满（`numLiquid ≥ curMaxLiquid − 1`）时转入 `LiquidBuffer`。
  - `DelWater(l)` 把末项的 `x/y/kill` 搬到槽 `l`，但**不搬 `delay`**，槽 `l` 保留旧的 delay。
  - 有液体落入的格和源格都会置 `skipLiquid`，下一次轮到时只清除标记。
- **下落**：一次下落 `min(255 − 下方液体, 本格液体)`。若算出的量是 1 且本格是 255，本格不扣减而下方 +1，凭空多出 1 份液体（`create_on_254`：509 → 510）。
- **侧流**：
  - 按两侧的通行情况，取 2、3、4、5 或 7 格的整数和求平均，再按 `Math.Round` 的银行家舍入取整。
  - 本格少于 3 时，和减 1，因此少量液体会慢慢蒸发。
  - 本格大于 250 时，不看隔一格的邻格。
  - 七格、五格分支中，如果邻格都没变且上方有液体，本格不写回。
  - 三格平均为 254 时，`Next(30) == 0` 则取 255（`random_254`：762 → 765）。
  - 扫描时 `kill ≥ 8` 的 254 格会被补成 255。所以一格满水在 25 格宽的地面上会摊成每格 14，总量 255 → 350；岩浆在 13 格上摊成每格 21。
- **地形**
  - 平台（`tileSolidTop`）和被促动的方块不挡液体。
  - 斜坡和半砖在 `Liquid` 里按整块实心处理，挡住液体（`slopes_halfbricks`）。
  - 格栅 546 和巨石类只在 `UpdateLiquid` 期间视为非固体。
- **岩浆与蜂蜜**：岩浆每 6 次轮到才流动一次（`delay < 5` 时只计数），蜂蜜每 11 次一次，微光不等待。`quickFall`（`quickSettle` 时为真）跳过等待。
- **接触**
  - `LiquidCheck` 会把左、右、上三侧的异种液体全部清零并累计量（即使不足 24 也会清零）。累计不少于 24 才放置融合方块：水 + 岩浆为黑曜石 56，水 + 蜂蜜为蜂蜜块 229，岩浆 + 蜂蜜为 230，涉及微光为 659。
  - 异种液体在下方时，本格少于 24 就直接蒸发。
  - 每次放置融合方块都从 `UpdateLiquid` 流抽 2 次（`PlaceTile` 和 `TileFrame` 取帧）。这个次数是实测得出的，见“未移植与近似”。
- **地狱**：`y > maxTilesY − 200` 的水每次 `Update` 少 2。
- **世界加载残留**：加载期 `LiquidBuffer` 里的格保持 `checkingLiquid = true`。探针丢弃了这份缓冲，所以这些格之后不会被 `AddWater` 重新加入。真实地形场景从 `pre` 状态复现了这一点。
- **睡莲**：`DelWater` 和 `TileFrame` 经 `CheckLilyPad` 让睡莲跟随水面上下移动。下方地面不是草（2/477）、神圣草（109/116）或丛林草（60）时，睡莲被 `KillTile` 移除，没有从 `UpdateLiquid` 流抽取随机数。

## 开发中出现过的首次分歧（均已修正）

| 场景 | 首次分歧 | 原因与处理 |
|---|---|---|
| `water_lava_contact`、`water_honey_contact` | 第 7 刻和第 9 刻，随机抽取：原版 2，Lean 0（格与队列一致） | 融合方块放置要抽 2 次 `UpdateLiquid` 流。按实测补入 `createMergeTile` |
| `real_pond_shaft` | 第 0 刻：队列槽 2，原版是 `(2026,319)`，Lean 是 `(2027,317)` | 被挖的 12 格中含一个水洞 `(2026,319)`。原版先挖的格经 `TileFrame` 把它加入队列，随后它自己才被挖空。从挖完后的状态起播会丢掉这一项。改为从 `pre` 状态起播，并按顺序逐格挖掘 |
| `real_pond_channel` | 第 0 刻：`(2069,304)` 的 checking 标记，原版置位，Lean 未置位 | 世界加载残留的 checking 标记。`pre` 快照带上 skip/checking 标记 |
| `real_pond_shaft`、`real_pond_channel` | 第 12 刻和第 14 刻：`(2025,308)` 等睡莲（518）去留不同 | `CheckLilyPad` 未移植。按 `WorldGen.CheckLilyPad.il` 移植移动与移除 |

## 阴性对照（`native/negative_controls.log`）

- 检出： contact_no_merge_draws     vs water_lava_contact   (merge tile placed without the 2 UpdateLiquid-stream draws vanilla takes): tick 7 [rng] draws: vanilla 2 lean 0
- 检出： real_channel_flags_cleared vs real_pond_channel    (load-time checkingLiquid / skipLiquid flags dropped from the initial state): tick 0 [cell] (2069,304) skip|chk<<1: vanilla [0, 0, 0, 128, 0, 2] lean [0, 0, 0, 128, 0, 0]
- 检出： dam_break_reverse_order    vs dam_break            (dam_break replayed with the reverse AddWater seeding order): tick 0 [queue] slot 0: vanilla [1001, 101, 0, 0] lean [1003, 104, 0, 0] (len 12 vs 12)

## 裁剪范围与特殊模式

- **场景框**：Lean 只保存一个矩形框。框外读取视为空格，写入丢弃。合成场景外围有一圈石墙和 4 格新建空格；真实场景的框是 `real_pond_shaft` (1995..2050, 296..330) 和 `real_pond_channel` (1990..2200, 285..430)。两个真实场景框边上的液体都是静止的原有水体，没有进入队列，对照全程一致。
- **单人、非生成期**：`netMode 0`，世界生成标志为假。网络同步（`NetSendLiquid`、`SendData`、`_netChangeSet`）不涉及。
- **固定参数**：画质固定（`cycles = 7`、`curMaxLiquid = 25000`）。另有 3 个场景覆盖小队列上限、缓冲溢出和 `quickSettle`。`Setting_UseReducedMaxLiquids` 为假（默认）。
- **探针人为设置**：丢弃世界加载时的 `LiquidBuffer`，以免框外条目进入队列。真实游戏会逐步处理这批条目。
- **挖掘的模拟**：真实地形场景把被挖格换成新的空 `Tile`，再调用原版 `SquareTileFrame`。没有走 `KillTile` 的掉落和粒子；液体只受 `TileFrame` 的 `AddWater` 影响。

## 未移植与近似（Lean 侧会记录到 `State.unsupported`）

- 恐慌模式（`StartPanic` / `QuickWater` / `WaterCheck`），以及 `stuck` 清空（10,000 次回绕后）。后者的逻辑已移植，但未经实测。
- `AddWater` 中带物块数据的方块的 `CheckWaterDeath` / `CheckLavaDeath` 及随后的 `KillTile`。真实场景里的碎石 185 和藤蔓 52 会触发提示，原版中它们没有被移除，对照一致。
- `LiquidCheck` 中的 `tileObsidianKill`、容器判定、可砍方块的 `KillTile`；融合方块放在非空格时的 `ReplaceTile`。融合方块放置的随机抽取次数（2）是实测值，没有从 `PlaceTile` / `TileFrame` 推导。
- 岩浆烧草（`DelWater` 把 2/23/109/199/477/492 改为 0，把 60/70/661/662 改为 59，并 `SquareTileFrame`）、`CheckAlch`，以及 `TileFrame` 对睡莲以外方块的取帧。
- 世界生成专用分支：`LavaCheck` 的沙漠段、`SettleWaterAt`、`AttemptToMove*`、`LiquidOverwriteStrip`。

## 文件

- IL 与调用证据：`native/il/*.il`（另有 `.short` 精简版）、`native/tools/callers.py`、`native/tools/stsfld_sites.py`。
- 原版轨迹：`native/out/<场景>.json`，含参数、地图、`pre`、每刻队列、缓冲、格、静态量和随机流。另有 `native/out/<场景>.csv`（逐刻格）、`native/out/<场景>.queue.csv`（逐刻队列与缓冲）和 `native/out/SHA256SUMS`。
- Lean 轨迹：`native/out/<场景>.lean.json`；对照结果：`native/compare.log`、`native/compare.json`。
- 探针：`native/liquidlib.py`、`native/scenarios.py`、`native/run_vanilla.py`、`native/tools/build_host.py`（液体操作码 80–83）、`native/tools/hostio.py`。
- Lean 草稿：`draft/OriginalLiquid/Liquid.lean`（移植本体）、`draft/OriginalLiquid/Tables.lean`、`draft/OriginalLiquid/UnifiedRandom.lean`、`draft/Replay.lean`。

## 重跑

```bash
.lake/original-liquid/native/run.sh                 # 全部场景：原版采集 → lake build → 对照
.lake/original-liquid/native/run.sh dam_break       # 只跑指定场景
python3 .lake/original-liquid/native/negative_controls.py
cd .lake/original-liquid/draft && lake build        # 单独编译 Lean 草稿
```

确定性：完整流程跑了两遍（第 2、3 遍），22 个共有场景的原版 JSON 的 sha256 逐个相同，见 `native/out/SHA256SUMS` 与 `SHA256SUMS.run2`。`buffer_overflow` 是第 3 遍前加入的场景。第 3 遍后只改了 `queue_slices` 的说明文字（JSON 的 `note` 字段）并重新采集，所以这一个文件的哈希与第 2 遍不同，其余内容和对照结果不变。Lean 草稿清空 `.lake/build` 后重新 `lake build` 成功。

## 下一步

1. 把 `OriginalLiquid` 接到 `OriginalWorld.Terrain` / `OriginalSession`：用 `.wld` 读入的整图代替框，按 `WorldGen.UpdateWorld` 的 `skipCount` 每 2 帧调用一次，并把挖掘、放置和水桶接到 `squareTileFrameLiquid`。
2. 补齐 `CheckWaterDeath` / `CheckLavaDeath`、岩浆烧草和 `ReplaceTile`，从 `PlaceTile` / `TileFrame` 推导出融合方块的随机抽取次数。
3. 用原版加载后的 `LiquidBuffer` 原样起步，覆盖加载后的沉降过程；评估恐慌模式。
