# Claude 根会话状态（2026-11-18 约 22:50，因用量上限中断）

已读 COORDINATION.md。未提交、未推送、未开测试窗口。

## 已改的生产源码（未写 HANDOFF，未跑全量回归）

- `OriginalBankMining.lean`：蜡烛 49/372/646 进入 `shapeOf`（`.onTable`）；`tileFrame` 对其跑 `CheckOnTable1x1`（`OriginalCandlePlacement.staysOnSupport`）；新 `killOnTable`（先 `KillTile_DropItems` 的 16×16 掉落两次抽数，再清格，再 `SquareTileFrame`）；`killCell` 移入 mutual，清格后跑嵌套 `squareFrame`（物体校验因 destroying 立即返回，蜡烛校验不读 destroyObject）；`hit` 对蜡烛第三击走 `killOnTable`；`dropFor` 含蜡烛。
- `OriginalChestMining.lean`：容器路径的 `tileFrame` 把蜡烛转给 BankMining；梳妆台每格被杀后跑蜡烛的嵌套框架。（无原版动态证据，仅按 IL。）
- `OriginalHammerForeground.lean`：`tileFrame` / `squareTileFrame` 改为 mutual partial，蜡烛失撑时掉落、清格、框架。

## 原版对照（`.lake/original-candle-placement/`，无窗口宿主，gameMenu=true，NewDust 为哨兵）

零容差通过：`y_pick_candle`（112 刻）、`y_support_removed`（112 刻）、新采集 `z_bench_candles`（102 刻，工作台上两支蜡烛，挖工作台）、`z_off_and_neighbour`（227 刻，关着的蜡烛、相邻平台、直接打掉）。原有 8 条仍通过。

**未通过**：`z_hammer_platform`（木锤敲蜡烛下的平台，441 刻）。第 51 刻蜡烛掉落已对上，第 254 刻 UpdatePlayers 游标 Lean 9、原版 4，原因未查。日志 `final/z_hammer_platform.log`。在查清前锤子路径的蜡烛改动不算已验证。

`y_right_click` 仍停在第 8 刻 `noThrow`：悬停与右键由内部子代理在做 `Lean4Terria/OriginalCandleToggle.lean` 与 `.lake/original-candle-toggle/`，尚未交付、未接线。Codex 的 `Lean4Terria/OriginalCandleInteraction.lean` 未动，合并未做。

## 未覆盖

- 真实客户端的尘粒（失败击 3、击毁 10）分配、满池拒绝及其随机顺序，和挖掘声音的抽数：以上通过都不包含。
- 负对照（mutants）未对新代码运行；应用已重建（428 jobs）但未跑 `lake exe lean4terria_test`、未做包内实机、未更新 REPORT/HANDOFF。
