# 交接：背景墙的放置与木锤拆除（原版 1.4.5.8 Classic，单机）

本轮在仓库里新增了三个文件，共享源码一律只读：

- [Lean4Terria/OriginalWallWork.lean](../../../Lean4Terria/OriginalWallWork.lean)：放置和锤击
- [OriginalWallWork/Frames.lean](../../../Lean4Terria/OriginalWallWork/Frames.lean)：墙帧
- [OriginalWallWork/Tables.lean](../../../Lean4Terria/OriginalWallWork/Tables.lean)：由 `native/gen_lean_tables.py` 从原版运行时导出生成

原版采集只在私有副本上进行：每个场景单独的 `Program.SavePath`，`TMPDIR=native/home`，世界文件是 `native/work/` 下的副本。Steam 安装和真实存档只读，两次完整采集后，真实存档目录里都没有新文件。放置部分先单独存了里程碑（`PLACEMENT-MILESTONE.md`），然后才做锤击。

## 1. 验收结果

| 项目 | 结果 |
|---|---|
| 放置 | 11 个原生 `Player.Update` 场景，**291/291 帧**一致（`placement-results.txt`） |
| 锤击 | 10 个场景，**498/498 帧**一致（`hammer-results.txt`） |
| 逐帧核对内容 | 盒内每格的墙类型；每格墙的 `wallFrameX/Y` 和 `wallFrameNumber`；使用中的物品（背包格或光标）；`itemAnimation`/`itemTime`；墙击打缓存（`HitTile` 中 type 2 的条目按 `order` 顺序比较，含存活时间衰减）；掉落物的槽位、物品、`Float32` 位置和速度；抽样次数（模块抽样数加固定基线，必须等于原版） |
| 反例对照 | 把锤击重定向里的银行家舍入改成普通四舍五入，4 个场景共 84 帧立即报错 |
| F5 等价读写 | 原版存档后新进程重开，盒内 23 面墙不变；Lean 用 `decodeArchive` 读同一份存档，结果相同。Lean 再用 `place` 和 `hammer` 修改后，经 `Archive.encode` 写出，原版新进程读回的 24 面墙与 Lean 的预期一致（`save-results.txt`、`native/work/lean_walls_verify.json`） |
| 可重跑 | `native/run.sh` 连跑两遍，23 个输出文件的 sha256 逐个相同（`native/work/determinism.txt`） |

## 2. 原版行为

**放置**（`Player.PlaceThing_Walls`，木墙物品 93 对应墙 4，`useTime` 7，`useAnimation` 15）

- 前提条件：
  - 范围是 `IsInTileInteractionRange(Simple, tileBoost + blockRange)`，即玩家碰撞盒外横 5 格、纵 3 格。超出范围不放，也不扣物品。
  - `itemTime` 为 0，`itemAnimation` 大于 0，使用键按住。长按时**每 7 帧放一块**。
  - 支撑：上下左右四邻中有活动地块或任意墙。开阔空地没有支撑时失败，不扣物品。
  - 目标格已是同种墙时不动。
  - 地块后方可以放墙。
- 方块替换（`TileReplacementEnabled`，默认开启）：
  - 条件是目标墙不为 0、不是 350，并且 `WorldGen.NearFriendlyWall` 成立，即目标格或其四邻**无墙或是玩家墙**。
  - 满足时 `ReplaceWall` 掉落旧墙的物品（天然土墙 2 不掉），清除墙漆，然后 `SquareWallFrame(x, y, true)`。
  - 所以土墙块的外缘一圈可以直接被换成木墙；完全被同种天然墙包围的内部格不能换。
- 普通放置：
  - `PlaceWall` 只填空墙格，世界四周各留 2 格边距，然后 `SquareWallFrame(x, y, true)`。
  - 成功后 `ApplyItemTime` 并扣 1 件物品；用掉最后一件时，`itemTime` 设为 `itemAnimation`。
- `FillEmptySpace`：只在物品数大于 1 时运行。四邻里没有墙、且它自己的四邻都是这种墙的格子会被自动填上，每填一格再扣 1 件。
- 抽样：每块新放或替换的墙，中心格框架都抽一次 `genRand.Next(0,3)` 作为变体；墙 21 再多抽一次。

**锤击**（`ItemCheck_UseMiningTools`，木锤 2746 的 hammer 是 35，`useTime` 23，`useAnimation` 33）

- `TryFindingWallToHammer` 决定实际击打的格子：
  - 玩家墙，或者 3×3 内有不同墙的天然墙（边缘），直接打目标格。
  - 目标格为空，或者是 3×3 内全是同种天然墙的格子，并且格上没有地块时，朝鼠标所在的半格方向搜索 2×2。方向由 `mouse/16` 与 `Math.Round`（**向偶数舍入**）比较决定，按列扫描，取第一个玩家墙或天然边缘格。
- `CanPlayerSmashWall`：墙 350 不行；玩家墙都可以；天然墙要求 3×3 中有无墙或玩家墙的格子。所以 5×5 土墙的中心打不动，边缘可以打。
- 每击伤害 `(int)(35 × 1.5)` = 52，两击拆一面。击中后 `itemTime = useTime/2` = 11，所以每 11 帧打一下。
- `PickWall` 先由 `AddDamage` 抽 1 次样：
  - 不足 100 时调用 `KillWall(fail)`，其中 `SquareWallFrame(true)` 会**重新抽取这面墙的帧变体**，所以每次未拆掉的击打共抽 2 次。
  - 达到 100 时清除这条记录，调用 `KillWall`：掉落墙物品（16×16 落在该格）、墙设为 0、清漆、刷新邻格帧。木墙掉落 93，天然土墙不掉。
- 地牢墙在击败骷髅王之前、神庙墙 87 在击败石巨人之前，都按失败处理：伤害满 100 时清零，墙保留。
- 墙前有地块（土块）时，木锤照样能打到后面的墙。墙拆掉后，对这一格继续挥锤只会产生一条 type 1、伤害为 0 的地块记录，土块不变。
- 墙击打缓存的衰减与地块相同：存活时间 60，每次 `Prune` 减 1，低于 48/36/24/12 时依次扣 2/5/7/10 伤害；墙没了，这条记录就清除。

## 3. 墙帧：精确帧号与数据来源

- **算法**：`Framing.WallFrame`（`native/il/F.WallFrame.il`）。
  - 邻格掩码：上 1、左 2、右 4、下 8。只要邻格有**任意墙**，或者是活动的 `TruncatesWalls` 地块（54/328/459/748），就算相连；不同墙之间不区分类型。
  - 掩码等于 15 时，加上 `centerWallFrameLookup[x%3][y%3]`（`[[2,0,0],[0,1,4],[0,3,0]]`）。
  - 帧号：`wallFrameLookup[掩码][变体]`，像素网格 36×36（`wallFrameSize`）。
  - 大帧墙（22 种）的变体来自 `phlebas`/`lazure` 查找表，不抽样。
- **数据来源**：全部由原版运行时读出（`native/wall_tables.py` → `native/work/wall_tables.json` → `Tables.lean`）。内容包括 `wallFrameLookup` 20×3、`centerWallFrameLookup`、两张大帧查找表、`wallLargeFrames`、`wallHouse`（279 种）、`wallDungeon`、`TruncatesWalls`、`FramesOnKillWall`、`tileHammer`，以及逐墙调用 `KillWall_GetItemDrops` 得到的掉落表（367 种）。
- **存储**：`OriginalWorld.Tile` 只存 `wall` 和 `wallPaint`；原版也不存墙帧，读档时用 `resetFrame` 随机重排。帧号和变体放在 `OriginalWallWork.WallFrames`（以坐标为键）。

**FramePatch 与动态墙帧的接入位置**（`OriginalDesktop.drawWalls` 现在用 `patch.wall x y tile`，取不到时为 (36,36)）：

1. Scene 或 Session 增加 `wallFrames : WallFrames`。本模块每次编辑后，都会把被重排的格子（编辑格及其 3×3 邻格）写进去。
2. `drawWalls` 的优先级：`wallFrames` 中有这一格就用它；否则用 FramePatch（与现有 `dirtyFrames` 的处理方式一样）；都没有时，按 `wallMask` 和变体 0 取帧，用 `wallFrameLookup` 计算。
3. 编辑时需要知道未编辑邻格的现有变体。传给模块的 `stored` 参数应为 `fun x y => (patch.wall x y tile).bind fun (fx, fy) => numberOfFrame fx fy`，因为每个掩码下 3 个变体的帧互不相同，可以从帧反推变体。没有 FramePatch 时变体按 0 处理，原版读档时则是随机的。
4. 注意：`FramePatch.wall` 只比较墙类型。邻格墙类型不变而掩码变了时，它会返回过期的帧，所以 `wallFrames` 必须优先。

## 4. 最小调用顺序（接进 Session 和 Placement，共享源码由主 Codex 合并）

在 `State` 中新增 `wallFrames : OriginalWallWork.WallFrames := {}` 和 `wallHits : OriginalWallWork.WallHits := {}`。

在 `useSelected` 里，放在镐和斧的分支之后、`placementTile` 查找之前：

1. 手持墙物品（`OriginalWallWork.Tables.wallItem stack.item` 不为 `none`）：
   - 调用 `OriginalWallWork.place w stored body state.itemUse stack held target`，其中 `w = { terrain := trackTerrain, frames := wallFrames, random := itemRandom, items := worldItems }`。
   - 写回 `adoptTerrain w.terrain`、`wallFrames`、`itemRandom`、`worldItems`、`itemUse := timing`，以及背包格或 `mouseItem` 中的 `stack`。
2. 手持木锤：
   - 调用 `OriginalWallWork.hammer w stored state.wallHits body state.itemUse 2746 held target mouse`，写回内容同上，另加 `wallHits`。
   - `mouse` 是鼠标的世界像素。现在 `State.step` 只传入目标格，需要额外传入像素坐标。传格子中心 `(x·16+8, y·16+8)` 时，原版的舍入会按奇偶列决定搜索方向（本次采集就是这样输入的）。
3. `OriginalPlacement` 不需要修改。按 F5 时 `Archive.encode` 已经写出 `wall` 和 `wallPaint`，墙帧不保存，这一点与原版相同。`Work.changed` 列出本帧墙类型变化的格子，可用于重绘和脏区标记。

## 5. 剩余边界

- 锤子对地块本身的作用（敲成斜坡或半砖、`tileHammer` 物件）没有覆盖；目标格是 `tileHammer` 地块时，模块不走墙路径。
- `FramesOnKillWall` 的附着物（火把、画等）在墙被拆后会由 `TileFrame` 掉落，没有接入。
- 原版的 `HitTile` 把地块和墙的条目放在同一个 500 格表里，`Prune` 一起老化。这里墙用单独的 `WallHits`，交替使用镐和锤时，存活时间的互相影响没有模拟。
- 只映射了 93/30/26 三种墙物品；其他墙物品要扩充 `wallItem`（`createWall` 可从原版物品表读取）。大帧墙、墙 21 的额外抽样、墙漆清除都按 IL 实现，但没有原生场景覆盖。
- 方块替换开关、`wallSpeed` 加成、`autoPaint`、多人同步都没有覆盖。桌面端音效和屏幕内粉尘的额外抽样同前几轮，没有模拟。

## 6. 重跑

```bash
.lake/original-wall-work/1.4.5.8/replay.sh            # 用已保存的采集：放置 + 锤击重放，Lean 读写，原版读回核对
.lake/original-wall-work/1.4.5.8/replay.sh --native   # 先重跑原版采集（约 2 分钟）
```

`replay.sh` 用仓库现有的 `.lake/build` oleans 编译三个模块和 harness，只读使用，不执行仓库的 lake build。

## 7. 文件

| 路径 | 内容 |
|---|---|
| `native/wall_tables.py`、`gen_lean_tables.py` | 原版表导出，以及生成 `Tables.lean` |
| `native/wall_place.py`、`wall_hammer.py`、`wall_save.py` | 放置、锤击、存档重开和 Lean 存档读回 |
| `native/il/` | `P.PlaceThing_Walls*`、`P.PlaceThing_TryReplacingWalls`、`W.PlaceWall`、`W.ReplaceWall`、`W.NearFriendlyWall`、`W.KillWall*`、`W.SquareWallFrame`、`F.WallFrame`、`P.TryFindingWallToHammer`、`P.TryHittingWall`、`P.CanPlayerSmashWall`、`P.PickWall`、`P.ItemCheck_UseMiningTools` |
| `lean/WallReplay.lean`、`SaveCheck.lean` | 两个 harness |
| `placement-results.txt`、`hammer-results.txt`、`save-results.txt` | 结果 |
