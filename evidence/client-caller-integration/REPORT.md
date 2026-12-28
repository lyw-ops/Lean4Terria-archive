# 客户端调用链原版对照（SelectedItemState + 场景时钟正式接线）

2026-11-18。子任务由根会话的内部代理在本目录内完成（不改共享源码），根会话据其报告修正生产代码后复跑。本文件前半为子任务交付结论，后半为根会话修正后的最终结果；两者冲突时以“根会话修正后”为准。

## 原版侧运行了什么

- 宿主：安装版 `TerrariaServer.exe` 1.4.5.8 的物理私有副本（SHA256 `513d8295…1eaa`），与 `mechanic-hurt` 正式会话同一宿主（`myPlayer = 1`、`netMode 0`、`dedServ = true`、写入受限、真实存档不可读）。`il/desktop-vs-server.txt` 记录受测的 42 个方法在 `Terraria.exe` 与服务器程序集中 IL 相同（仅元数据 token 不同），包括 `Player.Update`、`TriggersSet.CopyInto`、`SelectedItemState.*`、`dropItemCheck`、`DropSelectedItem`、`ItemCheck`、`Lighting.LightTiles`、`LightingEngine.ProcessArea`、`Main.UpdateSceneMetrics`、`SceneMetrics.Scan/ScanTiles/AddPlayerEffects`、`BlackFadeCameraTeleport`、`clearWorld`；`DoDraw` 的 IL_0390..03d2 与 IL_0eac..0eb6 两段相同。
- 每刻完整原方法体：`NPC.UpdateProtectedSpawnSlots`、整个 `Main.player[1].Update(1)`（含本地控制块，不是切片）、`UpdateWorld_SpawnNPCs/_NPCs/_Gores/_Projectiles/_Items/_Time`。
- 每次绘制：真实 `Lighting.LightTiles(GetAreaToLight())` → `ProcessArea` → `ExportToMiniMap` / `Main.UpdateSceneMetrics` → `Scan` → `ScanTiles` + `AddPlayerEffects` / `ProcessScan` / `ProcessBlur` + `Present`。
- 私有副本上的补丁：`Main.ProbeDrawLighting`（克隆原 `DoDraw` 的 IL_0390..03be、IL_03cc..03d1、IL_0eac..0eb5，代表一次世界绘制，`DoDraw` 其余部分不运行）；16 个只记录的入口计数器；沿用会话宿主的 RNG 游标读取、NPC/刷怪观察器、Gore 资源桩、`CombatText` 字体桩（未到达）。
- 直接写入的声明输入（不是原版代码产生）：输入轮询和绘制界面不运行，其结果在每次更新前写入——触发键 `KeyStatus`、`ScrollWheelDelta`、`mouseX/Y`、`screenPosition`、`mouseInterface`、`changeItem`、`playerInventory`、`mouseRight/mouseRightRelease`、`Main.mouseItem` 与背包格；`_gameUpdateCount = 65536 + tick`（真实读档后的 65536 已读回断言）；入场 `Lighting.Initialize()` 为真实调用，`renderNow = true` 为写入，真实 `BlackFadeCameraTeleport` 只在 `y_entry_blackfade` 运行。
- 专服宿主限制：没有尘粒、声音、液体、天气、网络阶段。Lean 以 `projectileViewport := none`、无风哈希运行。
- Lean 侧（`Replay.lean`）：同一世界文件与夹具 → `enterClient` → 每刻 `stepClient`、每次绘制 `drawLighting`，只用声明的时间线；原版逐刻输出不进入 Lean 状态。Desktop 私有的 `selectEvents` 规则和目标/鼠标推导被复制进驱动，因此 `OriginalDesktop.lean` 本身不在此对照内。

## 比较字段

每刻：`SelectedItemState` 四字段；itemAnimation/Max、itemTime/Max；releaseUseItem；`Main.blockMouse`；delayUseItem；lastItemUseAttemptSuccess；releaseThrow/noThrow；`Main.mouseItem`；背包 0..57；`HeldItem.type`；44 格 Buff 类型与时间；UpdateBiomes 后三种蜡烛区与 ZoneDungeon；afkCounter；位置、速度（位）、朝向；免疫、生命、法力、死亡；`Select` 调用数与 `PlaySound(12)`；地上物品；60 个 NPC 槽；四条完整 RNG 表与游标（UpdatePlayers、SpawnNPC、UpdateNPCs、UpdateTime）。
每次绘制：LightingEngine `_state`、`renderCount`、`mapDelay`、`renderNow`、`LastScanTime`、`Center`、蜡烛区、`DungeonTileCount`。

## 场景

世界 `post-skeletron.wld`（SHA256 `9e1c29f8…b2b4`）。除 `f_surface` 留在出生点外均在地牢格 (3246, 566)，该处范围内有三支已放置的水蜡烛。

| 场景 | 刻 | 绘制 / LightTiles | 覆盖 |
|---|---:|---:|---|
| `a_hotbar` | 584 | 729 / 731 | 空闲换格、同格重按、刺击与挥镐途中换格（缓冲、被替换、按住或松开时生效）、滚轮、点击快捷栏、空格、双键、AFK 超过 300 |
| `b_shadow` | 257 | 321 / 323 | 暗影蜡烛在光标：空闲/刺击中/点按后、清空、交换、按键与滚轮选中 |
| `c_draws` | 97 | 161 / 163 | 入场三连前先 5 次更新、每刻 0–10 次绘制、7 次缓存命中、同一计数两次扫描之间 UI 换光标、行走与跳跃 |
| `d_mouse` | 320 | 400 / 402 | 按住跨越覆盖切换、阻塞期间清空光标、按下始于界面上、刺击中拖到界面上、按住时换键 |
| `e_drop` | 511 | 639 / 641 | 背包关闭时的光标物品（空闲与刺击中）、Q 丢选中堆、Q 丢光标物品、挥动中按住 Q |
| `e2_drop_held` | 68 | 84 / 86 | 左键按下时 Q、同一次按压下换键 |
| `e3_right_click_drop` | 108 | 136 / 138 | 左键按下时右键丢光标物品（`DropSelectedItem` 的 delayUseItem 分支） |
| `y_entry_order` | 9 | 10 / 12 | 首次更新之前先绘制 |
| `b_peace_water` | 187 | 235 / 237 | 和平与水蜡烛（Buff 157/86） |
| `f_surface` | 94 | 119 / 121 | 手持水蜡烛是区域与 Buff 86 的唯一来源 |
| `x_candle_use`（探针） | 29 | 37 | 选中蜡烛时新按下左键 |
| `y_entry_blackfade`（探针） | 8 | 8 / 10 | 真实 `BlackFadeCameraTeleport` 入场，0 号槽为蜡烛 |

非探针十段的原版入口计数：2,235 次 `Player.Update`/`ItemCheck`、2,854 次 `ProcessArea`、715 次 `Main.UpdateSceneMetrics`、707 次实际 `ScanTiles`+`AddPlayerEffects`（8 次缓存）、55 次 `Select`、75 次 `OnSelectionChanged`、1,836 次 `dropItemCheck`、5 次 `DropSelectedItem`。

原版上确认且 Lean 一致的要点：换格请求在动画和剩余 itemTime 期间保持缓冲，鼠标按住时新物品在同一更新起手；光标物品只有在 `Update` 把选择移到 58 之后才算手持，刺击期间等待；区域标志在下一次 state-1 扫描出现，Buff 在随后一次更新出现，离开同理；背包关闭时 `dropItemCheck` 先把光标物品收回，选择不会变成 58；blockMouse 粘到物理松开；delayUseItem 遵循 CopyInto 与 IL_1c0c，普通 Q 不置位，只有 `DropSelectedItem` 的光标替换分支（IL_0058..0085）置位；只有引擎 state 1 扫描，同 GameUpdateCount 同中心命中缓存（即使 UI 已换光标）；`renderNow` 为三次调用。

## 子任务报出的 6 处差异（生产代码当时未改）

1. 入场 `Main.mapDelay`：`WorldGen.clearWorld` IL_0057 每次读档置 2，`enterClient` 留 0。
2. 手持水/和平蜡烛每刻消耗 UpdatePlayers 随机数：`ItemCheck` IL_0852 → `ItemCheck_EmitHeldItemLight`，148（IL_0819）与 3117（IL_0b0a）每刻 `Main.rand.Next(10)`（动画中 `Next(7)`），抽到 0 时生成尘粒并 `Next(3)`；暗影蜡烛（IL_0dfa）不抽。
3. 丢弃当刻的 AFK 计数：`DropSelectedItem` IL_016e 在 `dropItemCheck` 内 `SetItemAnimation(10)`，AFK 判定（IL_202f..20ae）在其后读取；Lean 用的是 `updatePlayer` 之前的 itemAnimation。
4. `lastItemUseAttemptSuccess`：`ItemCheck` IL_04b3..04d4 保存 `ItemCheck_TryStartUse` 的结果，Lean 只在选择变化时写。单人下读者只有非本地分支与网络同步。
5. 蜡烛放置未实现：选中蜡烛时新按下通过起手门（IL_0451..0488），原版起 15 帧动画；`useSelected` 没有 148/3117/5322 分支。
6. 入场扫描无 PerspectivePlayer：`Player.Spawn` IL_0392 → `BlackFadeCameraTeleport` IL_003a 的 `Main.UpdateSceneMetrics` 带 `AddPlayerEffects`，`enterClient` 持有的是不带手持物的扫描。

## 根会话修正后（最终）

根会话修正了 1、3、4、6：`enterClient` 携带 `mapDelay = 2` 并可用入场相机做带手持物的扫描（计数取读档前的 0）；AFK 判定移到 `dropItemCheck` 与 Select 之后；每次起手成功写 `lastItemUseAttemptSuccess := true`。`Replay.lean` 只为入场探针增加了“`entry == blackFade` 时把首刻相机传给 `enterClient`”，旧驱动存 `superseded/Replay-before-root-entry-camera.lean`。`baseline.py` 的声明容差相应收紧（不再注入 mapDelay，移除 afk/last-use-attempt 类）。

零容差（strict）结果，`final-after-fix/`：

| 场景 | strict |
|---|---|
| a_hotbar、b_shadow、c_draws、d_mouse、e_drop、e2_drop_held、e3_right_click_drop、y_entry_order、y_entry_blackfade | 通过，共 1,962 刻、2,506 次 LightTiles |
| b_peace_water、f_surface | 仅 UpdatePlayers 随机流不同（差异 2，自第 8 / 第 27 刻起每刻），其余字段全程一致 |
| x_candle_use | 第 4 刻 itemAnimation (0,0) vs (14,15)（差异 5） |

差异 2 与 5 是同一块未移植功能（手持发光物的 `ItemCheck_EmitHeldItemLight` 与蜡烛放置），未修；火把走同一方法的另一分支，同样未移植。

## 编译负对照

`mutations.py`：每个变异体是生产源码的私有副本加一处调用错误，用根构建的 `*.setup.json` 重新 elaborate、编译、链接后运行；编译失败不计。修正后的源码上共 20 个（原 18 个 + 根会话为差异 1、3 的修正各补 1 个），**全部编译链接成功并在运行期被检出**；不做修改的同一私有流水线（`control-unmodified`）通过全部场景。结果 `mutation-results.json`、`mutations-after-fix.out`；修正前的结果与脚本存 `superseded/mutations-before-root-fixes/`。

| 变异体 | 首次检出（Lean vs 原版） |
|---|---|
| cursor-priority-held-item | `b_shadow` 75 刻 HeldItem.type 5322 vs 3507 |
| scan-at-every-update-end | `a_hotbar` 2 刻 draw 0 LastScanTime 2 vs 65537 |
| scan-cache-key-dropped | `c_draws` 22 刻 draw 5 蜡烛区 |
| scan-cache-ignores-update-count | `a_hotbar` 132 刻 draw 1 蜡烛区 |
| buffered-change-does-not-gate-start | `a_hotbar` 56 刻 itemAnimation (22,23) vs (0,23) |
| block-mouse-not-persisted | `d_mouse` 19 刻 blockMouse false vs true |
| clock-by-update-count-mod-4 | `a_hotbar` 4 刻 draw 1 LastScanTime 65537 vs 65540 |
| selection-update-before-drop-item-check | `a_hotbar` 147 刻 delayUseItem |
| render-now-single-pass | `a_hotbar` 1 刻 draw 0 `_state` |
| select-keeps-afk-counter | `a_hotbar` 4 刻 afkCounter 4 vs 1 |
| interface-does-not-arm-delay-use | `a_hotbar` 147 刻 delayUseItem |
| update-count-incremented-after-scan-base | `a_hotbar` 1 刻 draw 0 LastScanTime 65536 vs 65537 |
| selection-change-keeps-item-time | `a_hotbar` 34 刻 itemTime/Max (0,13) vs (0,0) |
| release-use-item-not-written-back | `a_hotbar` 57 刻 itemAnimation (0,0) vs (12,13) |
| buff-refresh-reads-live-held-item | `a_hotbar` 132 刻 Buff 350 早一次扫描 |
| scan-without-perspective-player | `a_hotbar` 132 刻 draw 1 蜡烛区 |
| scan-reads-remembered-hotbar | `b_shadow` 11 刻 draw 1 蜡烛区 |
| dropped-item-does-not-delay-use | `e3_right_click_drop` 10 刻 delayUseItem |
| entry-map-delay-zero | `a_hotbar` 1 刻 draw 0 mapDelay 0 vs 1 |
| afk-counted-before-drop-item-check | `e_drop` 49 刻 afkCounter 5 vs 0 |

## 未覆盖

- 死亡玩家与复活：提前返回、`revive → cameraTeleport`、`BlackFadeDist` 阈值没有原版对照（未在该宿主上尝试原版死亡或 `Player.Spawn`）。`renderNow` 只覆盖入场三连。
- 真实输入轮询与绘制界面，以及 `OriginalDesktop.lean` 自己推导 `ClientInput` 的部分（由根会话实机键鼠验收覆盖，见 `../forest-desktop-integration/selected-clock/REPORT.md`）。
- 其他选择来源：非快捷栏 `Select`、SmartSelect、自动风筝、手柄轮盘、聊天/告示/箱名输入、全屏地图；带 reuseDelay、channel、pendingItemReuse 的物品。
- 58 号槽为忙碌中的选择时光标变化：没有场景区分原版 `inventory[58]` 镜像与会话的单一光标堆。
- 光照变体：闪电额外的 `LightTiles`、Legacy 模式、截图、跟踪相机。
- 挥动计时之外的物品使用：镐斧只在目标超距下挥动，没有放置泥土。

## 文件与复跑

- `capture.py`、`scenarios.py`（声明时间线）、`Patch.cs`、`Replay.lean`、`build-replay.sh`、`baseline.py`、`mutations.py`、`show.py`、`prune.py`
- `run-<scenario>-*/native.json`，附 `scenario.json`、`world.wld`、`commands.bin`、`result.bin`、`trace.txt`、`input-integrity.json`（安装版 `Terraria.exe`、`TerrariaServer.exe`、`FNA.dll` 前后哈希相同）、`private-binaries-sha256.json`
- `final/`（子任务当时的 strict/declared 日志）、`final-after-fix/`（根会话修正后的日志与 `baseline-results.json`）
- `mutation-results.json`、`mutants/<name>/`、`il/`、`superseded/`、`evidence-sha256.json`

```sh
cd ~/Documents/ChatGPT/Lean4Terria
bash .lake/client-caller-integration/build-replay.sh .lake/client-caller-integration/build-after-fix
python3 .lake/client-caller-integration/baseline.py .lake/client-caller-integration/build-after-fix/client-replay .lake/client-caller-integration/final-after-fix
python3 .lake/client-caller-integration/mutations.py          # 约 10 分钟
python3 .lake/client-caller-integration/capture.py a_hotbar   # 新的原版采集（新 run 目录）
```

`baseline.py` 要求每个场景恰好一个 `run-<scenario>-*` 目录；保留新采集前先把旧目录移到 `superseded/`。复跑脚本只用 `lake env lean/leanc` 链接现有 `.lake/build`，不执行 `lake build`。

---

## 最新结果（第二段，2026-11-18 晚）

第二段里根会话新增了复活时间线、接入了手持发光物与蜡烛放置。**当前结论以本节为准**，上文“根会话修正后”的 9/12 组与 20 个变异体是第一段结束时的状态。

- 新增夹具字段 `death`（声明已死亡与 `respawnTimer`）和时间线 `g_respawn_far`、`g_respawn_near`：原版运行真实 `Player.UpdateDead → Player.Spawn`；远距复活多 2 次 `LightTiles`（`renderNow`）并带手持暗影蜡烛直接扫描，近距不黑屏。`Replay.lean` 相应读取 `death`，并把死亡刻的 Select 计数记为 0（原版死亡玩家不进入控制块）。改动前的脚本存 `superseded/before-respawn/`。
- 零容差（`final-after-fix/`）：**14 组全部通过，共 2,394 刻、3,063 次 LightTiles**：a_hotbar、b_shadow、c_draws、d_mouse、e_drop、e2_drop_held、e3_right_click_drop、y_entry_order、y_entry_blackfade、g_respawn_far、g_respawn_near、b_peace_water、f_surface、x_candle_use。`baseline.py` 不再有任何容差类。
- 持火把轨迹 `../original-held-item-light/session-host/run-h_torch_surface-*` 用同一回放二进制 527 刻通过（`final-after-fix/replay-strict-h_torch_surface.log`）。
- 变异体（`mutations-final.out`、`mutation-results.json`）：24 个全部编译链接成功并被运行期检出，未改动对照通过。相对第一段新增四个：`respawn-always-black-fade`（`g_respawn_near` 第 6 刻引擎相位）、`respawn-never-black-fade`（`g_respawn_far` 第 6 刻蜡烛区）、`respawn-resets-release-use-item`、`entry-release-use-item-true`。
- “未覆盖”中的“死亡玩家与复活”一项已有对照；其余不变。
