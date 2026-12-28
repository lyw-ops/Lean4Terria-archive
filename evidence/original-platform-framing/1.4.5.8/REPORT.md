# 平台图集取帧：报告（原版 1.4.5.8）

补齐前景锤击交接里“平台 `frameX` 不更新”的缺口。只新增了以下内容，其他仓库文件一律只读，未提交：

- [Lean4Terria/OriginalPlatformFraming.lean](../../../Lean4Terria/OriginalPlatformFraming.lean)：单文件，内含从运行时导出的小表；
- 本目录 `.lake/original-platform-framing/1.4.5.8/`。

原版采集用的是私有宿主，拷贝自锤击目录：
- 每次运行有单独的 `Program.SavePath`，`TMPDIR=native/home`，世界文件是 `native/work/` 下的副本；
- Steam 安装只读，三次完整采集前后源世界 sha256 都是 `910d73d8…75652`；
- 真实存档目录中没有新文件（`native/work/real-saves-check.txt`）。

## 1. 验收结果

| 项目 | 结果 |
|---|---|
| 运行时表 | `Platforms`、`tileStone`、`BlocksStairs`、`FrameImportantEchoCulling`、`tileSolid` 与模块内表一致 |
| 全排列：中心为平或半平台 | **11858/11858**：左 × 右（11 种）× 左上 × 右上（7 种） |
| 全排列：中心为斜坡 1 | **11858/11858**：右 × 右下 × 左 × 左上 × 上方（空 / 箱子） |
| 全排列：中心为斜坡 2 | **11858/11858**：左 × 左下 × 右 × 右上 × 上方 |
| 5×5 随机 + `SquareTileFrame` | **3000/3000** 个构型，共 29988 个平台格。覆盖样式 0–35、平台 427、回声涂料、各形状的土/石、蛛网、顶行箱子；九宫格外的平台保持哨兵值 1998 |
| 原生锤击帧 | **4822/4822** 帧中 6636 个平台格的 `frameX`/`frameY` 一致。来源：锤击目录的 20 份 `fg_*.json` 副本，加本轮新采的 `row_diagonals`、`row_styles` |
| 改形状后的九宫格刷新 | **117/117** 次过渡一致：上一帧的帧号加本帧的新形状，对每个改动格做 `squarePlatformFrame`，得到本帧整盒平台的帧，九宫格外不变 |
| 改坏对照 | 12 个单分支变异中 9 个立即报错，3 个为已解释的等价变异（第 4 节） |
| 可重跑 | `native/run.sh` 连跑两次，7 个输出的 sha256 逐个相同（`native/work/determinism.txt`） |

全排列中的左右邻状态共 11 种：
- 空格；
- 平台 19 的平、斜坡 1、斜坡 2、半；
- 平台 427 的平；
- 石 1、土 0、半土、蛛网 51、紫晶 63（`tileStone`）。

斜邻状态共 7 种：
- 空格；
- 平台 19 的平、斜坡 1、斜坡 2、半；
- 平台 427 的斜坡 1、斜坡 2。

## 2. 原版行为（`WorldGen.TileFrameImportant` 的 `Sets.Platforms` 分支，IL_0b62–IL_1130）

- **只写 `frameX`**。`frameY` 即样式行（style × 18），保持不变；混合样式不影响 `frameX` 的判定（`row_styles`，样式行 0/90/216/558）。
- **输入**：中心格和 8 个邻格的类型、半砖、斜坡、回声涂料，以及上方格是否 `ForbidsSloping`。`ForbidsSloping` 只看类型：箱子、祭坛、地狱熔炉、梳妆台等。
- 不读邻格的帧。任一邻格越界时，原版读到空引用后直接返回，帧保持不变。
- **左右值**：
  - 空格为 −1；`tileStone`（宝石块）为 1；任何平台类型都记为中心的类型；其他地块记为自身类型。
  - 被裁剪（`GetTileMergeCulling`：回声涂料与中心不同，且没有开启“显示隐形方块”）或不实心的，改为 −1。
  - 平台邻格与中心的半砖状态不同时为 −1；半平台旁的其他实心也为 −1。
  - 左侧为空时，左上若是同类型的斜坡 1 平台，则左值记为中心类型（右侧对称：右上斜坡 2）。
  - 左侧平台是斜坡 2 时，非本类型的右值被丢弃；右侧平台是斜坡 1 时，非本类型的左值被丢弃。
- **斜坡 1**：
  - 右格是平的整块平台，或上方 `ForbidsSloping`：468。
  - 否则，右下为空、被裁剪或是斜坡 2 平台时，取 360 或 432；其余情况取 180 或 396。
  - 前一个值的条件：左格有未被裁剪的地块，或左上是未被裁剪的斜坡 1 平台。
- **斜坡 2**：与斜坡 1 左右镜像，468 → 450，360/432 → 342/414，180/396 → 144/378。
- **平和半平台**：
  - 两侧都是平台：按左侧是否斜坡 2、右侧是否斜坡 1，取 252 / 216 / 234 / 0。
  - 只有左侧是平台：270（左侧斜坡 2）或 18。
  - 只有右侧是平台：288（右侧斜坡 1）或 36。
  - 左其他实心、右平台：54；左平台、右其他实心：72。
  - 左其他实心、右空：108；左空、右其他实心：126。
  - 其余：90。
  - 24 种 `frameX` 在采集中全部出现。
- **九宫格刷新**：`SquareTileFrame(x, y)` 按列刷新：x−1、x、x+1，每列 y−1 … y+1。平台帧只看邻格的形状，所以刷新次序不影响结果。九宫格外的平台不重算，这对锤击已足够，因为改动只影响它周围 8 格的帧。
- **原生锤击实例**（`row_diagonals`）：
  - 锤中心时，左邻依次变为 36 → 288 → 36 → 90 → 36 → 288，右邻依次变为 18 → 270 → 90 → 18。
  - 锤左格时，左下斜邻 (2058,295) 变为 90 → 36 → 90。
  - 锤右格时，中心由 468 变为 360，右下斜邻 (2062,295) 变为 18 → 90。
- **空格的类型**：`KillTile` 最后把 `type` 置 0，读档时空格也是 0，所以“读空格类型”的几处判断按 0 处理（模块里 `cellOf`）。

## 3. 绘制：`TileDrawing` 不对平台用通用斜坡裁切

`DrawBasicTile` 的 IL_006e 起：带斜坡的平台进入单独分支。它整格绘制图集里已经画好的斜坡帧（如 432、414），不进入 IL_032f 起的 `HasSlopeFrames` / 切片路径，然后 `ret`。

**台阶脚**：在下一格的位置（`Layer_BehindTiles`）补画一块，源矩形为 (X, frameY, 16, 16)：
- 斜坡 1 看右下格：用 198；右下是平的平台时用 324。
- 斜坡 2 看左下格：用 162；左下是平的平台时用 306。

以下任一情况不补：
- 该格为空，或隐形且没有开启显示；
- 该格不实心、是半砖，或斜坡方向相反；
- 正下方是可见的 `BlocksStairs` 地块（54/328/386/387/459/541），且是整块，或是斜坡 4（斜坡 1 时）/ 斜坡 3（斜坡 2 时）。

发光贴图层（`DrawSingleTile` IL_1779 起）重复同一套台阶脚规则。

**半平台**：
- 不走 `DrawBasicTile` 中普通半砖的邻格调整（IL_0534 跳过）。
- 按通用半砖绘制：`GetTileDrawData` 设 `halfBrickHeight` = 8，`DrawSingleTile` 取帧的上 8 行，绘制位置下移 8 像素。

模块的 `stairFoot` 按以上 IL 翻译，只返回源矩形的 X。这一部分只有 IL 证据，宿主无图形设备，没有原生对照。

## 4. 失败对照（`lean/mutate.py`）

| 变异 | 改动 | 结果 | 首个差异 |
|---|---|---|---|
| `ignore-cull` | 不看回声涂料 | 报错 | `square`：(0,−1) Lean 180，原版 432 |
| `exact-side-type` | 平台 427 不再算作同类型 | 报错 | `flat`：右邻 427 |
| `half-keeps-solids` | 半平台保留旁边的其他实心 | 报错 | `flat`：半平台左邻石块 |
| `no-upleft-fill` | 去掉左上斜坡 1 补左侧的规则 | 报错 | `flat`：左上斜坡 1 |
| `slope2-left-half` | 左侧半平台也给 450 | 报错 | `s2` |
| `no-forbids` | 忽略上方 `ForbidsSloping` | 报错 | `s1`：上方箱子 |
| `swap-54-72` | 54 与 72 互换 | 报错 | `flat` |
| `style-reset` | `frameY` 置 0 | 报错 | `square`：样式行丢失 |
| `centre-only-refresh` | 只重算改动格本身 | 报错 | `square`：邻格仍是 1998 |
| `reverse-order` | 刷新次序反转 | 未报错（等价） | 平台帧只读邻格形状，与次序无关 |
| `stone-own-type` | 宝石块保留自身类型，不映射为 1 | 未报错（等价） | 1 和宝石类型都属于“其他实心” |
| `slope1-below-swap` | 斜坡 1 的右下判断改看斜坡 1 | 未报错（等价） | 原版这一子句不可达：进入该分支时右下格要么是空格（类型 0，不会是平台），要么已被裁剪，子句必为假。模块按 IL 保留了这一句 |

## 5. 接口

`namespace Lean4Terria.OriginalPlatformFraming`，只依赖 `OriginalWorld`。

| 名称 | 作用 |
|---|---|
| `platformFrame terrain x y (showInvisible := false) : Option (Nat × Int)` | 新的 (`frameX`, `frameY`)；不是活动平台或邻格越界时为 `none` |
| `framePlatform terrain x y` | 平台格的 `WorldGen.TileFrame`：把新帧写入 `Tile.frame` |
| `squarePlatformFrame terrain x y` | `SquareTileFrame` 的平台部分：按列刷新 3×3 |
| `stairFoot terrain x y (showInvisible := false) : Option Nat` | 斜坡平台在 (x, y+1) 补画的源 X，`frameY` 用本格的 |
| `frameX (c : Cell) (n : Around) showInvisible`、`cellOf`、`around`、`cull` | 纯函数层，回放直接用它对照全排列 |
| `isPlatform`、`isSolid`、`forbidsSloping` 及表 | 运行时导出的集合 |

对接时序：凡是原版会调 `SquareTileFrame(x, y, …)` 的地方，在地形改完之后调 `squarePlatformFrame terrain x y`，包括锤子改形状（`PoundTile`/`SlopeTile`）、放置、挖掉，以及涂/去回声涂料。原版的 `paintCoatTile` 也会刷新九宫格。

`showInvisible` 对应 `Main.ShouldShowInvisibleBlocksAndWalls()`：附近有回声石碑，或玩家能看见隐形方块时为真。默认假，与宿主一致。

目前仓库里 `OriginalHammerForeground`、`OriginalPlacement`、`OriginalDesktop` 已经按上表调用这些函数（由 Codex 接入，本轮未改动它们）。桌面绘制半平台时下移 8 像素、取上 8 行，与第 3 节的原版做法一致。

## 6. 剩余边界

- `stairFoot` 与半平台的绘制偏移只有 IL 证据，没有原生绘制对照。
- 回声涂料只在 5×5 随机组里覆盖（约 15% 的格子）。“显示隐形方块”为真的情况只按 IL 翻译，没有原生采集。
- 宝石块只采了紫晶 63；其余 `tileStone` 类型由同一条 IL 分支处理。
- 平台下方挂绳的处理（`HandleRopeEndFraming`）没有翻译：平台本身的帧不受影响，只涉及绳子。
- 采集里没有越界邻格（世界边缘 5 格内）。模块按原版遇到空引用就返回的方式保持原帧。

## 7. 复现命令

```bash
.lake/original-platform-framing/1.4.5.8/replay.sh                 # 私有编译后回放已存采集（约 25 秒）
.lake/original-platform-framing/1.4.5.8/replay.sh --native        # 先重跑原版采集（约 1 分钟）
.lake/original-platform-framing/1.4.5.8/replay.sh --mutations     # 另跑失败对照（约 3 分钟）
```

- `native/run.sh` 依次运行 `pf_tables.py`、`plat_grid.py`、`pf_hammer.py`、`pf_digest.py`，并检查真实存档目录。
- `pf_square.json` 里非平台中心格的取帧变体来自宿主中未播种的 `WorldGen.genRand`，每次都不同。确定性对照因此改用 `pf_square.platforms.json`，只保留平台帧和全部形状。

## 8. 文件

| 路径 | 内容 |
|---|---|
| `native/plat_grid.py` | 全排列三组和 5×5 随机组的原版采集，直接调用 `TileFrame` / `SquareTileFrame` |
| `native/pf_hammer.py` | 两个平台排的原生 `Player.Update` 锤击场景，拷自 `fg_hammer.py`，增加了样式参数 |
| `native/pf_tables.py`、`pf_digest.py`、`run.sh` | 表导出、确定性摘要、全部采集 |
| `native/il/` | `W.TileFrameImportant`（平台分支在 IL_0b62–IL_1130）、`W.GetTileMergeCulling`、`W.paintCoatTile`、`M.ShouldShow`、`W.KillTile`、`TD.DrawBasicTile`、`TD.DrawSingleTile`、`TD.GetTileDrawData` |
| `native/work/pf_*.json`、`work/hammer/`、`work/from-hammer/` | 原版数据；`from-hammer/` 是锤击目录采集的只读副本 |
| `lean/PlatformReplay.lean`、`lean/build.sh`、`lean/mutate.py` | 回放、私有构建、失败对照 |
| `platform-results.txt`、`mutation-results.txt`、`native/work/determinism.txt`、`native/work/real-saves-check.txt` | 结果 |
| `SHA256SUMS` | 以上文件的哈希 |
