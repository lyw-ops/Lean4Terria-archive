# 蜡烛放置（水蜡烛 148 / 和平蜡烛 3117 / 暗影蜡烛 5322）

2026-11-18。独立模块由根会话的内部子代理交付（只写 `Lean4Terria/OriginalCandlePlacement.lean` 与本目录）；子代理的工具不能写本文件，由根会话据其最终报告整理。文末“根会话接入”是之后的生产接线结果。调用合同见 `INTERFACE.md`。

## 结果

- 整段更新：6 条时间线共 721 次更新、721 次世界绘制、29 次动画起手、19 支蜡烛放置，零容差一致，其中包括根会话的探针 `x_candle_use`。
- 切片（不是整段更新）：3,264 次 `TileObject.CanPlace` 预览与 1,905 次 `Player.PlaceThing_Tiles` 调用一致，全部 754 个地块 id 分别作为支撑和占位各测一遍；另有 5,295 项手写表与物品默认值对运行时数组的核对。
- 负对照：27 个编译链接，26 个被运行期检出，1 个未检出（`emptied-stack-never-removed`：会话自己的背包清理会移除空堆，模块在动画结束时返回的 `none` 经会话不可观测，切片又是单步）。

## 原版侧

宿主是 `TerrariaServer.exe` 1.4.5.8 的私有副本（`513d8295…1eaa`），与 client-caller 同一无窗口宿主；世界 `post-skeletron.wld`（`9e1c29f8…b2b4`），玩家在格 (3246, 566)。每次运行前后安装与世界哈希不变。`il/desktop-vs-server.txt`：读过的 134 个方法在 `Terraria.exe` 与服务器程序集 IL 相同。宿主特性：`Main.gameMenu` 为真所以 `Dust.NewDust` 不抽数；`dedServ` 使 `PlaySound` 返回 null；尘粒、液体、`WorldGen.UpdateWorld` 阶段不运行。

整段更新（`timeline.py`）：每刻运行完整 `Player.Update` 与世界阶段，每次绘制经真实 `LightTiles` 到 `SceneMetrics.Scan`。声明夹具（Lean 在 `startArchive` 之前同样施加）：(3238..3244, 566) 的地砖、一张桌子 14、一张工作台 18、两块木平台 19。

| 场景 | 更新 | 起手 | 放置 | 覆盖 |
|---|---:|---:|---:|---|
| `shadow_surfaces` | 276 | 13 | 6 | 工作台、桌子、平台；裸地、空中、工作台自身格、超距一列、已有蜡烛格的失败；两个朝向 |
| `water_hold` | 97 | 4 | 5 | 全程按住、自动连用、第五支用完整堆、`(148, 0)` 保留到动画结束 |
| `peace_last_scan` | 143 | 2 | 2 | 最后一支，然后切走；区域与 Buff 157 由地块维持 |
| `switch_while_held` | 127 | 6 | 4 | 缓冲换格、按住进入蜡烛、按下始于界面上 |
| `tap_then_move` | 49 | 2 | 2 | 在可放格上松开且 `itemTime == 0`：不放置 |
| `x_candle_use` | 29 | 2 | 0 | 根会话探针，未改 |

每刻比较：物品动画与计时、`releaseUseItem`、`Main.blockMouse`、`delayUseItem`；58 个背包格与光标的原始 `(type, stack)` 及手持类型；44 格 Buff、蜡烛区、位置、速度、朝向；玩家周围 209 个地块（类型、激活、形状、帧、墙、液体）；四条随机流的完整表与游标。

切片（`sweep.py`）：预览覆盖每个地块 id 作为支撑（82 个被接受：81 个 `tileTable` id 与金属锭 239）和作为占位（49 个被接受）、92 个 id 的支撑形状与致动、7 种平台 × 帧序号 −1..36 × 四种形状、四种液体 × 四个量 × 三种蜡烛、墙、两个朝向；放置覆盖四个身体位置下的触达矩形及其外两格（875）、目标格每个地块 id（754）、液体 × 三种蜡烛（36）、20 种实体表面 × 三种蜡烛 × 两个朝向 × 堆叠 5 与 1（240）。721 次放置中，没有清除任何东西的 625 次都没有移动 `Main.rand` 游标。

## 确立的规则

- 物品：useStyle 1、useAnimation 15、useTime 10、autoReuse、consumable、placeStyle 0、tileBoost 0、无 UseSound。
- 起手：无论能否放置都起动画，起手那一刻为 `(14, 15)`。
- 触达：`tileRangeX/Y` 为 5/3，即 13×9 格；玩家碰撞盒内的格允许。
- 下方锚点必须未致动，且是下列之一：不是半砖、帧序号为 0–7、12–16、25 或 26 的平台；其他 `tileSolid && tileSolidTop` 地块（239）；整格形状的 `Main.tileTable` 地块。炼金桌 355 与普通实心块被拒绝。
- 目标格：空或放置时可切除，且没有岩浆。水、蜂蜜、微光对三种蜡烛都允许。不读墙；不触发地块替换。
- 写入：`frameX = 0, frameY = 0`，3×3 内平台帧重算，`itemTime = itemTimeMax = 10`，堆叠减一；最后一支置 `itemTime = itemAnimation`。
- `Main.blockMouse` 不写（本二进制里只有手柄分支写）；`advance` 不抽随机数。

## 模块给出的边界（判定精确，后果未移植）

- 目标格是可切除地块（48 个 id）：原版先 `KillTile`，有掉落与 0–10 次随机抽数。
- 支撑是低侧没有平直邻居的斜平台：原版先放置，`CheckOnTable1x1` 立刻把蜡烛清除。

## 子代理在既有代码中的发现与根会话处置

1. **光标上的空堆**。`cursor_candle` 第 30 刻原版 `Main.mouseItem = (5322, 0)`，Lean 为 `(0, 0)`；原版在第 40 刻清除，且换一个放置时刻（`cursor_candle_shift3`）仍在第 40 刻清除。**已修**：客户端下 `replaceUsedStack` 对 58 号槽保留空堆，`refreshInventory` 每 10 刻的清理同时清光标；两段时间线（68 与 71 刻）现零容差通过。
2. **镐击后的 `itemTimeMax`**。`ItemCheck_UseMiningTools_ActuallyUseMiningTool` IL_0413..0423 直接写 `itemTime`，原版为 `(15, 0)`，Lean 为 `(15, 15)`。**已修**（会话的两处镐击路径保留原 `itemTimeMax`）；`y_pick_candle` 越过该差异后停在下一处未移植行为（见 4）。
3. **悬停与右键**（未做）。`TileInteractionsMouseOver` 在蜡烛上置 `noThrow = 2` 与光标图标；右键每次按下把 `frameX` 在 0 ↔ 18 间切换，使蜡烛退出场景计数。
4. **破坏已放置的蜡烛**（未做）。铜镐第三击打掉蜡烛并掉落对应物品，击中时有随机抽数；移除支撑平台会在同一刻移除两者、重算相邻平台帧并掉落 94 与蜡烛。`OriginalMining.itemForGround` 没有 49/372/646 条目。

## 已知缺口

- 客户端上的放置声音随机数：桌面 IL（`LegacySoundPlayer.PlaySound` IL_018e..0200）对可听见的 type-0 声音抽 `Next(3)` 与 `Next(-10, 11)`，未做原版运行；对其他放置的挖掘声同样适用。
- 液体只有切片证据；`tileWaterDeath` 对 372、646 为真、对 49 为假，和平/暗影蜡烛放进水里之后的结果未知。
- 未建模：`noBuilding`、`tileSpeed`/`blockRange` 增益、智能光标、手柄、自动刷漆与自动致动、坐骑、带陈旧类型的非激活岩浆格。
- 整段更新的表面只有夹具里的工作台、桌子和木平台；其他桌类 id、金属锭与平台帧只有切片证据。

## 根会话接入（生产）

- `OriginalSession.State.useSelected` 加入合同给出的分支（`import` + 九行）；手持发光在其后同一刻读到放置起手并递减后的 `itemAnimation`。
- 接入后用本目录 `build.py production`（`SESSION_EDITS` 置空；链接时把应用里的模块对象换成私有对象，原脚本存 `superseded/`）重建并运行 `baseline.py`：切片与 6 条必须通过的时间线全部通过，`cursor_candle`、`cursor_candle_shift3` 也通过；三条探针停在上面第 3、4 项：`y_pick_candle` 第 33 刻随机流、`y_support_removed` 第 63 刻蜡烛仍在、`y_right_click` 第 8 刻 `noThrow`。日志 `final/`，修正前的日志 `superseded/final-before-root-wiring/`。
- 无窗口经生产客户端入口复现（`../forest-desktop-integration/selected-clock/PlaceTrace.lean`，种子 42 世界）：在 (2101, 307) 放木平台（帧 126），再在其上 (2101, 306) 放水蜡烛，地块写为 49 帧 (0, 0)，蜡烛堆被消耗。
- 实机：签名包内看到平台被放下；蜡烛放置的包内实机没有完成（当时用户正在使用电脑，测试窗口抢焦点与用户输入互相干扰，已中止），见接线报告。

## 复跑

```sh
cd ~/Documents/ChatGPT/Lean4Terria
python3 .lake/original-candle-placement/build.py production   # 约 30 秒
python3 .lake/original-candle-placement/baseline.py           # 日志在 final/
python3 .lake/original-candle-placement/mutants.py            # 约 5 分钟
python3 .lake/original-candle-placement/timeline.py water_hold  # 新的原版采集
python3 .lake/original-candle-placement/sweep.py
```

模块 SHA256 `1f2d19017e06376a16bde37ee793bdd576d4242fddcf1277d9f765f05e8c048a`；证据清单 `evidence-sha256.json`（623 个文件）。
