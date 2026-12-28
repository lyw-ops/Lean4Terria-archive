# OriginalLiquid（草稿）

Terraria 1.4.5.8 `Liquid.UpdateLiquid` / `Update` / `AddWater` / `DelWater` / `LiquidBuffer` / `LiquidCheck` 的手工 Lean 移植，独立 Lake 包，不依赖仓库主工程。

```bash
cd .lake/original-liquid/draft && lake build
```

- `OriginalLiquid/Liquid.lean`：移植本体，逐段对应 `../native/il/` 的 IL。
- `OriginalLiquid/Tables.lean`：`tileSolid`、`tileSolidTop`、`tileCut` 表，以及 `tilesIgnoreWater` 期间的固体切换。
- `OriginalLiquid/UnifiedRandom.lean`：`Main.rand` 的减法随机数发生器（复制自 `Lean4Terria/UnifiedRandom.lean`）。
- `Replay.lean`（可执行文件 `liquid-replay`）：读取原版采集的 JSON，从 `pre` 状态起播种、逐刻运行，并输出 Lean 轨迹。

对照结果与范围说明见 [`../REPORT.md`](../REPORT.md)。
