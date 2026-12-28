# 本地玩家水色来源（原版 1.4.5.8 `SceneMetrics` → `bgStyle` → `CalculateWaterStyle`）

## 结论

* **模块。** `Lean4Terria/OriginalSceneWaterStyle.lean`，只依赖 `OriginalWorld`。
* **对照结果。** 与运行中的原版逐帧、逐字段比对：
  * 128 个场景、1038 帧，**43 596 / 43 596 个字段全部一致**；
  * 首轮比对就全部一致，没有需要修正的地方；
  * 两项失败对照都按预期出现差异。
* **可重跑。**
  * `./run.sh`：全量流程，约 70 s，含原版采集、确定性比对、Lean 回放和比较；
  * `./run.sh replay`：只跑回放与比较，约 40 s。
* **未改动的部分。**
  * 只新增了这个模块，私有文件都放在本目录。
  * Desktop、Session、LiquidRenderer、共享 lakefile、`.lake/build`、README、HANDOFF 都没有改动，也没有提交。
  * Steam 安装和个人存档只读；世界用 seed42 的私有副本。

## 交付

| 路径 | 内容 |
|---|---|
| `Lean4Terria/OriginalSceneWaterStyle.lean` | 本模块，接口见文末 |
| `build.sh` | 私有构建到 `build/lib/lean`；共享 olean 以符号链接引用。`build.sh run FILE` 用私有路径运行 Lean 文件 |
| `run.sh` | 依次执行：<br>1. 核对世界哈希；<br>2. client/server IL 对照；<br>3. 原版采集；<br>4. 与上一次采集逐字节比较；<br>5. 生成回放输入；<br>6. Lean 回放；<br>7. 比较；<br>8. 生成覆盖表 |
| `probe/capture.py`、`probe/scenarios.py` | 原版采集与场景夹具（4 组） |
| `probe/il_client_server.sh` | 18 个相关方法在 `Terraria.exe` 与 `TerrariaServer.exe` 中的反汇编对照（元数据 token 置空） |
| `probe/il/` | 同版 IL 反汇编；`probe/tools/xref.py` 用于查调用者，`terse.py` 用于紧凑显示 |
| `probe/experiments/` | 早期试验（exp1–5），不参与 `run.sh` |
| `traces/` | 每组原版 JSON：<br>• 夹具与每帧输入；<br>• 原版每帧全部输出；<br>• 扫描区内全部非空格子（按原版 `DUMPTILES` 导出）。<br>另有 `capture.log`、`determinism.txt`、`client_server_il.txt` |
| `replay/` | `gen_replay.py` → `input.txt`；`Replay.lean` → `lean_out.txt`；`compare.py` → `compare.out` / `coverage.json`；`gen_coverage.py` → `COVERAGE.md`（逐场景覆盖表） |
| `evidence/final/` | 本次全部输出，带 `SHA256SUMS`（57 个文件，含本报告） |

## 原版调用链（实测顺序）

每帧按 `Main.DoDraw` 的顺序执行三步：

1. **光照扫描。**
   * 调用路径：`Lighting.LightTiles`（IL_03a3）→ `LightingEngine.ProcessArea` → `Main.UpdateSceneMetrics` → `SceneMetrics.Scan`。
   * 扫描中心是 `LocalPlayer.Center`；可见区是 `GetAreaToLight().Inflate(28, 28)`。
   * 若 `LastScanTime == GameUpdateCount` 且中心不变，直接返回，不重扫。
2. **背景。** `Main.DrawBG`（IL_0d3f）调用 `GetPreferredBGStyleForPlayer`，再经 `bgDelay` / `DrawBG_HandleBackgroundTransition` 推进 `Main.bgStyle`。
3. **水色。** `Main.DrawWaters(false)`（IL_10ac）执行 `Main.waterStyle = CalculateWaterStyle(false)`。

`ScanAndExportToMain` 是 1.4.4 的名字。1.4.5.8 中它拆成了 `Scan`、`ScanTiles`、`ScanOnScreenTiles`、`AggregateTileCounts` 和 `CalculateZones`。

### 关键真值

以下全部由原版样本证实。

* **区域。**
  * 群系框为 169×124，以 `TileCenter` 为中心。
  * 喷泉只在可见区内找。默认 1920×1080 时可见区比群系框宽：群系框外、可见区内的喷泉仍生效（场景 `fountain_outside_zone_inside_visual`）。
  * 800×600 时可见区更小：群系框内、可见区外的喷泉无效。
* **阈值。** 各群系在阈值减 1 时不成立，达到阈值时成立：

  | 群系 | 阈值 |
  |---|---|
  | 腐化 | 300 |
  | 猩红 | 300 |
  | 神圣 | 125 |
  | 丛林 | 140 |
  | 雪原 | 1500（空岛 `WorldGen+Skyblock.lowTiles` 时为 300） |
  | 沙漠 | 1500（同上） |
  | 发光蘑菇 | 100 |

  补充规则：
  * 丛林在地狱高度（`Y > maxTilesY − 200`）无效。
  * 每株向日葵让腐化/猩红计数减 10；感染种子（`infectedSeed`）时减 30。
  * 神圣与腐化、猩红互相抵消：`holy −= evil + blood`，`evil −= holy₀`，`blood −= holy₀`，结果夹到 ≥ 0。
  * 海洋区（`y ≤ oceanLevel = 411`，且 `x < 380` 或 `x > maxTilesX − 380`）的沙漠沙（{53, 396, 397, 400, 401, 403}）不计入沙漠。黑檀沙（112）等不在该集合里的沙照常计入。
* **喷泉。**
  * 207 号格、`frameY ≥ 72` 时按 `frameX / 36` 映射：0→0、1→12、2→3、3→5、4→2、5→10、6→4、7→9、8→8、9→6。右半格（`+18`）和下方格同样有效。
  * `frameX / 36 ≥ 10` 时写入 −1，会盖掉此前找到的喷泉。
  * 按列优先扫描，最后扫到的一个生效。
  * 优先级：喷泉高于血月和群系；`CalculateWaterStyle(true)` 忽略喷泉。
* **背景优先级**（`GetPreferredBGStyleForPlayer`）：
  1. 海洋：神圣 6；腐化 1（血 > 腐时为 8）；猩红 8；蜂蜜块 > 400 时为 3；否则 4。
  2. 发光蘑菇：9。
  3. 沙漠：腐化且 evil 大于 blood 和 holy 时为 5；猩红且 blood > holy 时为 14；神圣 13；否则 2。
  4. 其余依次为：神圣 6、腐化 1 或 8、猩红 8、丛林 3、雪 7。
  5. 森林按屏幕中心格对 `treeX` 分区：0 / 10 / 11 / 12。
* **水色表**（`CalculateWaterStyle`）：
  * bgStyle 1、5 → 2；2 → 12（地下）或 6（地表，或 remix 世界）；3 → 3；4 → 13；6、13 → 4；7 → 5；8、14 → 10；
  * 其余 bgStyle：
    * 地表 0；
    * 地表以下 7；
    * `Y > rockLayer + 40` 时为 8（发光蘑菇则 7）；
    * remix 时：`Y > rockLayer` 为 7，地表以下为 8。
  * 血月夜（`bloodMoon && !dayTime`）为 9，高于背景，低于喷泉。
* **深度边界**（`TileCenter.Y`）：323 → 0、324 → 7、459 → 7、460 → 8。remix 世界：419 → 8、420 → 7。
* **背景切换（逐帧实测）：**

  | 场景 | 结果 |
  |---|---|
  | 森林 0 → 雪原 | 第 31 帧切换（`bgDelay` 1..30），随后 `bgDelay = −60`，冷却 60 帧，期间不响应任何变化 |
  | 雪原 → 森林 | 第 61 帧切换，`bgDelay` 置 0 |
  | 森林 0 → 森林 10，树背景不同 | 同样 61 帧 |
  | 森林 0 → 森林 10，`treeBG1 == treeBG2` | 当帧切换（`instantBGTransitionCounter`） |
  | 在两种群系间往返 | 偏好等于当前背景时 `bgDelay` 每帧减 1 |

  水色随 `bgStyle` 而不是随偏好变化：例如走进雪原后，前 30 帧水色仍为 0。

### 新发现与订正

* **`Utils.ClampedInWorld` 的原版缺陷。** 它把 Y 也按 `maxTilesX − 1` 夹取，模块照此实现。正常坐标下不可见。
* **共享表已修正。** 上一轮报告的 `OriginalLiquidRender.waterStyle` 中 bgStyle 14 → 5 已改为 `8 | 14 => 10`。本轮把共享表接上本模块算出的 metrics 和 bgStyle 逐帧交叉核对，1038 帧全部与原版一致。旧映射保留为失败对照之一，见下。

## 失败对照

`compare.py` 要求两项对照都出现差异，否则 `run.sh` 失败。共享表交叉核对则必须为零差异。

| 列 | 内容 | 结果 |
|---|---|---|
| `noDelayWater` | 去掉 `DrawBG` 过渡（`bgStyle := preferred`） | 6 个过渡场景、334 帧与原版不同 |
| `bg14As5Water` | 旧表，把猩红沙漠（bgStyle 14）画成 5 | 3 个场景、6 帧不同：`desert_crimson`、`desert_corrupt_crimson_tie`、`style10_desert_crimson` |
| `oldWater`（交叉核对） | 共享的 `OriginalLiquidRender.waterStyle` | 0 帧不同 |

## 覆盖表

逐场景明细见 `replay/COVERAGE.md`。下表统计的都是原版实测、Lean 逐帧相等的样本。

| 组 | 场景数 | 帧数 | 内容 |
|---|---|---|---|
| thresholds | 38 | 76 | 7 个群系阈值两侧；冰雪混合；神庙砖 226 计入丛林；黑檀沙同时计入邪恶与沙；向日葵 ×1/×2（含感染种子）；三种抵消组合；腐化与猩红平局及血多 1；丛林压雪；神圣压雪；腐化/猩红与丛林；蘑菇压沙漠；沙漠 + 腐化/猩红/神圣/平局；`treeX` 2758 与 2759 两侧 |
| fountains | 33 | 66 | 10 种样式 × 左上帧与右下帧；关闭态（`frameY` 54）；非法 `frameX` 360；两列先后两种顺序；同列上下；有效后非法、非法后有效；雪原中的喷泉；血月夜的喷泉；小屏可见区内外；群系框外但可见区内；超出可见区 |
| transitions | 8 | 798 | 森林→雪原；雪原→冷却中回森林；往返振荡；森林 0→10（树背景不同 / 相同）；雪原→森林 10；4 px/帧走进雪原（雪数 1488→1612 时偏好翻转，30 帧后切换）；亚像素斜走加非整数镜头（逐帧重扫） |
| extras | 49 | 98 | 血月（夜 / 昼 / 无 / 雪原 / 地下）；深度 323/324/419/420/459/460；地下发光蘑菇 459/460；地下沙漠 → 12；地下雪；地狱丛林失效；remix（地表、330/419/420/460、226 不计入、474 计入邪恶、195 计入猩红、对照组的非 remix、地下沙漠 → 6）；空岛 lowTiles（雪 / 沙漠 299/300）；水色 10 的五种来源（猩红、腐化与猩红血多、猩红沙漠、海洋猩红、喷泉 5）；海洋（普通、神圣、腐化、蜂蜜块 400/401、x = 379/380、y = 411/412、右侧海洋）；海洋沙扣除；黑檀沙不算沙漠沙 |
| **合计** | **128** | **1038** | **43 596 个字段全部相等** |

* **每帧比较的字段（46 个）：**
  * `TileCenter`；`Center` 的位模式；
  * 14 个计数和喷泉：Holy、Evil、Blood、Snow、Jungle、Sand、OceanSand、DesertSand、Mushroom、HoneyBlock、Meteor、Dungeon、Shimmer、ActiveFountainColor；
  * 14 个区域布尔：Sky、Overworld、BelowSurface、Dirt、Rock、Underworld、Corrupt、Crimson、Hallow、Jungle、Snow、Desert、Glowshroom、Beach；
  * `GetAreaToLight` 的四个值；
  * 偏好背景；`bgStyle`、`bgDelay`、`instantBGTransitionCounter`；
  * `CalculateWaterStyle(false)` 和 `CalculateWaterStyle(true)`。
* **取值覆盖：**
  * 水色：`CalculateWaterStyle` 可能返回的全部 12 个值 {0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13} 都出现过；
  * bgStyle：0–10、13、14 都出现过；
  * 喷泉：−1 和全部 10 种样式都出现过。

## 实测与推导的边界

| 类别 | 内容 |
|---|---|
| **实测**（原版执行、逐字段相等） | 上表全部字段。上面列出的阈值、优先级、喷泉、深度和切换帧数都来自这些样本 |
| **实测，但在服务器构建上** | 宿主运行 `TerrariaServer.exe`。`il_client_server.sh` 证实：这 18 个方法在客户端 `Terraria.exe` 中的反汇编与服务器构建逐条相同（token 编号除外）：`CalculateWaterStyle`、`GetPreferredBGStyleForPlayer`、`DrawBG`、`DrawBG_HandleBackgroundTransition`、`DrawWaters`、`UpdateSceneMetrics`、`GetAreaToLight`、`Scan`、`ScanTiles`、`ScanOnScreenTiles`、`AggregateTileCounts`、`CalculateZones`、`Reset`、`.cctor`、`oceanDepths`、`GetCurrentBackgroundOfStyle`、`ClampedInWorld`、`ClampToWorld` |
| **实测条件** | 新光照（`Lighting.Mode` 3），缩放 1。全部 1038 帧中，`Camera.ScaledPosition` / `ScaledSize` 都等于 `screenPosition` / 屏幕尺寸。`GameUpdateCount` 在宿主中不前进，因此同中心帧走缓存路径（与 Lean 一致）；中心变化的帧都重扫 |
| **按 IL 转译，未实测** | • bgStyle 11、12：seed42 的 `treeX` = [2759, 4200, 4200]，取不到；<br>• 缩放 ≠ 1 时的 `GameViewMatrix.Translation`：由调用方以 `View` 给出；<br>• `SceneTile.ofTile`、`World.ofTerrain`、`View.ofScreen`、`State.teleported` 四个接入辅助（只编译通过）；<br>• `GameUpdateCount` 前进且中心不变时的重扫：规则按 IL 实现；<br>• Meteor、Dungeon、Shimmer 三个计数每帧都比较过，但夹具没有放这些格子，实测值始终为 0；它们不影响水色。<br>• `CalculateZones` 的其余区域（地牢、神庙、花岗岩、大理石、蜂巢、宝石洞、雨、沙尘暴、微光等）不在 `Metrics` 中，未转译，也不影响水色 |
| **夹具简化** | 喷泉只放单格 207，带指定帧，没有放完整的 2×4 物件。扫描只读单格，因此结果与完整物件相同 |
| **不覆盖**（调用方需保持关闭） | 主菜单 `DrawBG` 分支（`gameMenu`）；观战、无人机、高尔夫的分离相机（`_usingSeparateCameraSceneMetrics`）；`dualDungeonsSeed` 的区域覆盖；截图模式（`CaptureManager.IsCapturing`）；`DrawTile_LiquidBehindTile` 对 `Main.waterStyle` 的覆盖（属于渲染路径，已在 `OriginalLiquidRender` 中） |

## 接入接口（供 Codex 接入 Desktop / Session）

```lean
open Lean4Terria.OriginalSceneWaterStyle
-- 进入世界或传送时，等同 Main.BlackFadeCameraTeleport：
let st0 := State.teleported
-- 每帧，在画液体前：
let world := World.ofTerrain terrain (infectedSeed := …) (skyblockLowTiles := …)
let view  := View.ofScreen playerPosition screenPosition screenWidth screenHeight  -- 缩放 1
let st    := frame world backgrounds treeX st gameUpdateCount view bloodMoon dayTime
-- st.waterStyle 交给 OriginalLiquidRender（fadeLiquidAlpha / liquidPasses / sprites）
-- st.bg.bgStyle 也是原版 Main.bgStyle，可供背景绘制使用
```

* **`backgrounds : Backgrounds` 与 `treeX`。** 对应原版的 `WorldGen.treeBG1..mushroomBG` 和 `Main.treeX`。它们在 .wld 头里，但 `OriginalWorld.Header` 目前没有解析，需要接入方补上。
  * seed42 的值：`treeBG` = 9, 2, 71, 4；`corruptBG` 3、`crimsonBG` 5、`hallowBG` 3、`desertBG` 4、`jungleBG` 5、`oceanBG` 3、`snowBG` 0、`mushroomBG` 0；`treeX` = [2759, 4200, 4200]。
* **`gameUpdateCount`。** 传原版 `Main.GameUpdateCount`。没有这个计数时，每帧传递增的数即可：中心不变时重扫与否，结果相同。
* **`View`。** 缩放 ≠ 1 时应直接填 `Camera.ScaledPosition` / `ScaledSize`（非新光照模式时填 Unscaled 版）。
* **单步使用。** 各步也可单独调用：`scan`、`preferredBGStyle`、`drawBG`、`calculateWaterStyle`、`visualScanArea`。

## 重跑

```
cd .lake/original-scene-water-style/1.4.5.8 && ./run.sh           # 全量，约 70 s
cd .lake/original-scene-water-style/1.4.5.8 && ./run.sh replay    # 只跑回放
```

* **成功判据：** `compare.out` 最后一行为 `TOTAL 43596/43596 fields, 128 scenarios, 1038 frames`；两项 CONTROL 都非零；CROSSCHECK 为 0。
* **确定性：** 两次全量采集的 JSON 逐字节相同（`traces/determinism.txt`）。
* **私有宿主：** 位于 `probe/host`，缺失时会从 Steam 安装只读重建。
