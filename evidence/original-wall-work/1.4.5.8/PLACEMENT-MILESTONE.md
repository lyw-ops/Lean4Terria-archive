# 里程碑 1：木墙放置（原版 1.4.5.8 Classic）

保存时间：锤击部分开始之前。

- **Lean**：`Lean4Terria/OriginalWallWork.lean`（`place`、`placeWall`、`replaceWall`、`nearFriendlyWall`）、`OriginalWallWork/Frames.lean`（`Framing.WallFrame`、`SquareWallFrame`）、`OriginalWallWork/Tables.lean`（由 `native/gen_lean_tables.py` 从原版运行时导出生成）。
- **原版**：`native/wall_place.py`，11 个场景，原生 `Player.Update` 帧。`native/run.sh` 连跑两遍，12 个输出逐字节相同（`native/work/determinism-placement.txt`）。真实存档目录没有新文件。
- **对照**：`placement-results.txt`，**291/291 帧**一致。每帧核对：墙类型、`wallFrameX/Y`、`wallFrameNumber`、使用的物品格或光标、`itemAnimation`/`itemTime`、抽样次数。
- **场景**：开阔空地无支撑（失败，不扣物品）、地块旁、长按横排加竖列（每 7 帧放一块）、土墙洞口与替换、与石墙交界、地块后方、超出范围、填补空洞、只剩最后一件、同种墙不重复放、光标放置。
