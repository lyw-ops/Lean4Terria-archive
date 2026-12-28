# SelectedItemState 与 SceneMetricsClock 正式接线（2026-11-18，根会话）

接手自 `../pause-20261118/`。接手时 221 个冻结源码哈希全部一致，现有二进制复跑 180/1200/96/40/4 刻正式会话通过后才开始改动。本轮只改了 5 个源码文件：`OriginalSession.lean`、`OriginalForest.lean`、`OriginalDesktop.lean`、`OriginalDesktopLiquid.lean`、`native/desktop.c`。两个独立模块本体未改。未 commit/push/发布，未动原安装和真实存档。

## 接线依据（本机 Terraria.exe 1.4.5.8 IL）

两份只读 IL 调研（内部子代理，带偏移与引用指令）加根会话自查，确立了下面的调用事实：

- `SelectedItemState.Select` 全程序集只有 5 处调用，玩法相关 3 处都在 `Player.Update` 内、IL_1678 的 `Update` 之前：`changeItem`（IL_1308，由上一次绘制的 `GUIHotbarDrawInner` 在背包关闭、左键按住、`!blockMouse` 时写入）、数字键（IL_1535，`Triggers.Current` 即按住期间每刻调用，聊天/告示/箱名编辑时跳过）、滚轮（IL_164f → `HandleHotbarControls`，仅背包关闭、偏移非 0，基于记住的 hotbar 格）。背包打开时点击格子不调用 Select，只改 `Main.mouseItem`。死亡的本地玩家在 IL_0b61 返回，到不了这一段。
- `dropItemCheck`（IL_1654..166d，仅 `itemAnimation == 0 && ItemTimeIsZero && reuseDelay == 0`）把 `Main.mouseItem` 克隆进 `inventory[58]`；背包关闭时先把光标物品收回背包，所以 58 覆盖只发生在背包打开时。
- `TriggersSet.CopyInto`：`controlUseItem = MouseLeft && !Main.blockMouse && !mouseInterface`，物理松开才清 `blockMouse`；`delayUseItem` 在 CopyInto IL_022b..0244 消费、`Player.Update` IL_1c0c 在光标处于界面上时置位。`mouseInterface` 由绘制重置，更新读到的是上一次绘制的值。
- `ItemCheck` 起手门（IL_0451..0488）要求 `!HasBufferedChange`，`ItemCheck_AutoReuseLogic` 在 HasBufferedChange 时提前返回；`releaseUseItem = !controlUseItem` 在 IL_07a8 每刻写。
- `ItemSlot.LeftClick` 在物品使用中返回（IL_003b..004b，位于 OverrideLeftClick 之后），`ItemSlot.RightClick` 在 `itemAnimation > 0` 时返回（IL_001d..0026）。
- 丢弃不使用 `LastNonOverridenSelection`（该 getter 只有手柄轮盘两处调用）；`DropSelectedItem()` 在光标非空时丢 58，否则丢 `inventory[selectedItem]`。先前 INTERFACE 中的相反说法已按 IL 更正。
- `_playerSceneMetrics` 只有一份：`Player.UpdateBiomes`（IL_0b07，在死亡返回之前）只是把其中 36 个字段拷给玩家；`Main.SceneMetrics` 在没有分离相机时就是它。
- `Main._gameUpdateCount` 只在 `DoUpdateInWorld_Inner` 开头自增，读档钩子置 65536；窗口失焦或 `CanPauseGame()` 为真时不到达，因此**暂停/失焦期间计数不变**，重复绘制的 state-1 扫描全部命中缓存（交接遗留的“暂停时增量待实测”由此结论）。
- 世界 `DoDraw` 在 IL_0eac 之前没有暂停/全屏地图/背包/死亡分支，每次世界绘制必调一次 `Lighting.LightTiles`；`renderNow` 在 IL_0390..03bf 先加两次并前后写 `renderCount = 99`，IL_03cd 清除。`BlackFadeCameraTeleport`：`renderNow = true` → `Lighting.Clear`（不动引擎 `_state`）→ `instantBGTransitionCounter = 10` → 直接 `Main.UpdateSceneMetrics`。调用者是 `Player.Spawn`/`Teleport`（距离 ≥ `BlackFadeDist = 屏幕对角线/2 + 100`）和 `UpdateCameraPan`。`_state` 只在 `Lighting.Initialize` 重置，读档与复活都不重置。
- 入场：`Spawn(1)` 在该刻 `DoUpdate` 之后执行，先有一次世界绘制（`renderNow` 三连，计数 65536），之后才是第一次 `DoUpdateInWorld`（65537）。`WorldGen.clearWorld` 置 `mapDelay = 2`。

## 生产改动

**Session**（`OriginalSession.lean`）

- 新状态：`selection`（真实四字段）、`selectionLive`、`blockMouse`、`lastItemUseAttemptSuccess`、`selectionMenuTick`、`sceneClock`、`renderNow`、`updateCount`、`plainSceneMetrics`、`blackFade`；原 `throwDelayUse` 即原版 `delayUseItem`。
- 新入口 `State.stepClient`（`ClientInput`：真实 Select 事件数组、物理左键、上一次绘制的 `mouseInterface`、相机）。在 `updatePlayer` 存活分支内按原版顺序：CopyInto 鼠标门 → Select 调用 → `dropItemCheck`（原 `checkThrow`，选中格取真实 `selection.selected`）→ `SelectedItemState.update` 并写回 itemTime/Max、releaseUseItem、blockMouse、controlUseItem → IL_1c0c 置 delayUseItem → AFK 判定 → 后续全部 HeldItem 读者（拾取、左轮判定、物品使用、居民/刷怪输入）读同一个 effective 槽。HasBufferedChange 与 Cursed 共用“动画打完、不再起手”的门控。
- `State.equipped`：客户端会话只读 `inventory[selectedItem]`（58 为光标堆），不再鼠标优先。
- 场景缓存：`State.drawLighting`（一次世界绘制的 LightTiles 调用，含 `renderNow` 三连）、`State.lightTiles`、`State.mainUpdateSceneMetrics`（可视区域 + 玩家中心 + PerspectivePlayer 手持物，计数 `65536 + updateCount`）、`State.sceneMetrics`。客户端更新末尾不再扫描。
- 复活：`revive` 在客户端下按 `BlackFadeDist` 判定，达到时置 `renderNow`/`blackFade` 并用离开处的相机直接扫描。
- `State.enterClient`：`selectionLive`、`renderNow`、`mapDelay = 2`，给相机时清缓存并以读档前计数 0 做带手持物的入场扫描。
- **旧入口 `State.step` 签名与行为不变**（调用者逐刻声明选中格与 controlUseItem，更新末尾一次 `Player.UpdateSceneMetrics` 式扫描），约 100 个历史回放驱动不受影响。两个入口共用同一 `stepWith`。AFK 判定移到 `dropItemCheck` 之后对两个入口都生效（只在发生丢弃的那一刻有差别）。

**Forest**：`scanScene` 增加可视区域、skyblock 阈值开关、显式 GameUpdateCount 三个可选参数，默认值即旧行为。

**Desktop**

- 去掉自带的 `selected`/`bufferedSelection`/`nextSelection`；`Scene.selected` 直接读 `state.selection.selected`，高亮、图标、手持绘制、Guide 目录都用它（58 时快捷栏无高亮）。初始选择由原先预览用的 1 号格改为原版构造值 0 号格。
- 输入变成真实 Select 事件：`hotbarClick`（绘制时写 `changeItem`，下一次更新消费）、数字键按住掩码（新增原生函数 `terria_hotbar_held`，原先只有“刚按下”位）、滚轮（背包打开时不再切快捷栏）。同一循环内多次更新时，`changeItem` 与滚轮只给第一刻，按住的数字键每刻都给。
- 背包格左/右键增加原版的使用中拦截。
- 主循环：首帧先绘制后更新；每次绘制调用 `drawLighting`；水色/背景改读共享缓存（`OriginalDesktopLiquid.sharedSceneWater`，旧 `updateSceneWater` 保留给历史驱动）；背景瞬切改由 `blackFade` 触发；Select 的 sound 12 播放 MenuTick。
- `native/desktop.c` 另加验收辅助：仅当环境变量 `LEAN4TERRIA_CAPTURE_DIR` 指向目录且其中出现 `request` 文件时，把当前帧缓冲写成 PNG。不设环境变量时无任何行为。

## 验证

| 项目 | 结果 | 证据 |
|---|---|---|
| 应用构建 | 424 任务通过 | `final-app-build.log` |
| 全量 Lean 回归 | 354 任务通过 | `full-regression.log` |
| headless 正式会话（旧入口，原版逐刻对照） | 6 段 180/1200/96/40/4/160 刻共 1,680 刻全部通过，含四随机流、全 44 Buff、门格 | `declared-session-*.log` |
| 客户端调用链原版对照（新入口） | 零容差 9 组通过：1,962 次真实 `Player.Update`、2,506 次真实 `LightTiles`；另 2 组仅 UpdatePlayers 随机流不同、1 组探针失败（见边界） | `../../client-caller-integration/REPORT.md` |
| 编译负对照 | 20 个变异体全部编译链接成功并被运行期检出；未改动对照通过 | `../../client-caller-integration/mutation-results.json` |
| 源码构建实机键鼠 | 通过，见下 | `gui-source/` |
| 签名包实机键鼠 + 保存/重开 + 原版读回 | 通过，见下 | `gui-package/`、`package-*-native-read.json` |

第一次全量回归命令误带 `LEAN_CC=/usr/bin/clang` 导致测试程序链接找不到 gmp（命令问题，不是代码失败），去掉后通过；该失败不计入结果。

### 实机验收

本环境没有屏幕录制权限，实机验收用 `gui-tools/inject.swift`（CGEvent 在 HID 层注入真实键鼠事件）加上面的帧缓冲截图钩子完成；截图是游戏自己的后缓冲，不含系统光标箭头。夹具：种子 42 原版世界副本 + `Fixture.lean` 用正式编码器写出的角色（铜镐、木剑、水蜡烛 148、泥土 50；背包第 11–13 格为和平蜡烛 3117、暗影蜡烛 5322、木材 30；500 生命）。

源码构建（`gui-source/`）：

- 入场 1 号格高亮（原版构造值）。按 3：高亮移到水蜡烛，出现 Water Candle 图标；按 1：图标消失。
- Esc 开背包，点第 11 格拿起和平蜡烛：快捷栏无高亮（selectedItem = 58）。此刻 F5，原版读回 `loadStatus 0`、`worldLoadFailed false`、Buff 157（Peace Candle）time 1。背包打开时 Buff 栏按原版隐藏，所以用读回确认。
- 放回蜡烛、关背包。按住左键挥镐挖土时按 3：镐的这一挥打完（泥土 50→51），左键仍按住的情况下切到水蜡烛并出现图标；旧实现在按住时永远不切。
- 背包关闭时点击快捷栏 2 号格、滚轮上一格、滚轮下两格、木剑挥动，高亮与图标均按预期。
- 角色期间掉血：无窗口复现（`DamageTrace.lean`）显示是绿史莱姆把静止角色顶进凹槽后每 40 刻碰撞一次，与接线无关。

签名包（`Lean4Terria-v3.33.0-selected-clock-preview-macos-arm64.zip`，SHA256 `1f0ae0fb49cb0a45c7a83fb42d61371c2640c1cdaa84d01e79c6e9b363ae49c8`，ad-hoc 签名，`codesign --verify --strict --deep` 通过；`dist/` 原 v3.33.0 包已逐字节恢复，见 `package.json`）。运行的是解包后的签名二进制（`gui-package/`）：

- 重复上述按 3、开背包拿和平蜡烛（无高亮）、放回、挥镐挖一格、按 3、F5。原版读回 `package-after-native-read.json`：`loadStatus 0`、`worldLoadFailed false`、500/500、Buff 86（Water Candle）time 1、泥土 51、三支蜡烛与木材原位。
- 用同一签名二进制重开 After 存档：泥土 51 与挖掉的那格保留，按 3 再次出现图标；按 1 后 F5，原版读回 `package-reopen-native-read.json`：`loadStatus 0`、500/500、无 Buff、背包一致。
- 所有测试窗口已用 pkill 关闭并确认进程不存在。

## 已实现 / 已验证 / 未覆盖

**已实现并经原版对照**：真实 Select 事件（含同格重按）、effective selected 与 58 覆盖、忙碌门控与缓冲换格、blockMouse 与 delayUseItem、丢弃前后的调用顺序、物品使用/拾取/蜡烛场景统一读 effective 槽、Lighting 四相位时钟按实际 LightTiles 推进、`renderNow` 三连、同计数同中心缓存（含手持结果）、入场 mapDelay 与入场扫描。

**已实现、仅实机或代码审阅、没有原版对照**：

- 复活的 `BlackFadeDist` 判定与随后的直接扫描（原版宿主上没有跑死亡/`Player.Spawn`）。近距离复活原版是相机平滑平移，桌面仍是直接跳到角色。
- `OriginalDesktop.lean` 把按键/滚轮/点击转成 `ClientInput` 的部分（子任务的驱动复制了同一规则，实机验收覆盖了数字键、滚轮、快捷栏点击、背包点击）。
- 背包格使用中拦截；Select 的 MenuTick 声音时机。

**未实现（明确边界）**：

1. 手持发光物 `ItemCheck_EmitHeldItemLight`：手持水蜡烛/和平蜡烛每刻 `Main.rand.Next(10)`（动画中 `Next(7)`），抽到 0 生成尘粒并 `Next(3)`；火把走同一方法的另一分支。Lean 完全不抽，所以**手持这些物品期间 UpdatePlayers 随机流自首刻起与原版分叉**（`b_peace_water`、`f_surface` 实测）。暗影蜡烛不抽。
2. 蜡烛放置：选中蜡烛按左键，原版起 15 帧动画并尝试放置，Lean 无动作。
3. 文本编辑（箱名/告示/搜索）期间原版跳过 CopyInto，`blockMouse` 保持；桌面把左键当作未按下，会清掉 `blockMouse`。
4. 会话只有一份光标堆，没有独立的 `inventory[58]` 镜像；背包格使用中拦截使两者在已实现路径上不分离，其余写入点（如 `PlaceWeapon`、KillMe）未建模。
5. SmartSelect、自动风筝、手柄轮盘、非快捷栏 Select；reuseDelay/channel/pendingItemReuse 物品。
6. 闪电额外的 LightTiles、Legacy 光照模式、截图捕获、跟踪相机；`Teleport` 与 `UpdateCameraPan` 的黑屏路径。
7. 滚轮按每循环 ±1 处理，不累计同帧多格；背包关闭时快捷栏悬停区沿用现有整条矩形。
8. 失焦时窗口仍每帧绘制并推进时钟（平台层在失焦/最小化时是否继续调用 Tick 未能从 IL 确定）。

## 复跑

```sh
cd ~/Documents/ChatGPT/Lean4Terria
bash scripts/build-macos.sh
lake exe lean4terria_test                      # 不要带 LEAN_CC
bash .lake/forest-desktop-integration/mechanic-hurt/build-replay.sh
M=.lake/forest-desktop-integration/mechanic-hurt
$M/session-replay-native $M/session-3246-566-hly2__j6/dungeon.wld $M/session-3246-566-hly2__j6/native.json
# 客户端调用链对照与变异体见 .lake/client-caller-integration/REPORT.md
python3 .lake/forest-desktop-integration/selected-clock/prepare-gui.py .lake/build/bin/lean4terria LABEL   # 私有实机目录
python3 .lake/forest-desktop-integration/selected-clock/readback.py ROOT After OUT.json                    # 原版读回
```

实机工具：`gui-tools/inject.swift`（`swiftc -O` 编译）、`gui.sh`、`seq.sh`；需要“辅助功能”权限，不需要屏幕录制。测试窗口聚焦时游戏实时运行，每段操作后把焦点还给原应用即可让它暂停。

其他记录：`source-sha256.json`（本轮结束时的源码与二进制哈希）、`git-status.txt`（212 行，与暂停快照行数相同）、`session-*.json`（实机命令与输入哈希）。

---

# 第二段（同日晚）：复活对照、手持发光物、蜡烛放置

用户确认继续后做的三件事。第一段“未实现”清单里的第 1、2 项（手持发光随机数、蜡烛放置）和“没有原版对照”的复活路径由此关闭；上文第一段的数字与清单保留为当时状态，**当前结论以本节为准**。

## 改动

- **复活**（根会话）：在 `../../client-caller-integration/` 增加声明“已死亡、respawnTimer = 6”的夹具与两条时间线（`g_respawn_far` 从地牢复活到出生点，`g_respawn_near` 在 `BlackFadeDist` 以内复活），原版运行真实 `Player.UpdateDead → Player.Spawn → StartCameraTransitionForPlayerTeleport`。对照中发现并修正：新玩家的 `releaseUseItem` 初值是 false（`enterClient` 现在如此设置），`Player.Spawn` 不重置它（客户端复活现在保留）。
- **手持发光物**（子代理交付独立模块 `OriginalHeldItemLight.lean`，根会话接入）：`ItemCheck_EmitHeldItemLight` 在物品起手与递减之后、owner-only 代码之前调用，两个入口都生效；火把 24 种、水下火把、蜡烛 105/713、水蜡烛、和平蜡烛、暗影蜡烛、荧光棒精确移植。新增持久字段 `itemLocation`、`spelunkerTimer`；Desktop 读取物品贴图尺寸经 `ClientInput.heldItemFrame` 传入，尘粒阶段与绘制加入这 25 种尘粒（绘制对 172/6 与这些类型改用原版的白光规则和预乘混合，此前 172/6 偏暗）。详见 `../../original-held-item-light/REPORT.md`。
- **蜡烛放置**（子代理交付独立模块 `OriginalCandlePlacement.lean`，根会话接入）：`useSelected` 新分支；并按子代理的发现修正两处既有行为：客户端光标上的空堆保留到每 10 刻的背包清理、镐击只写 `itemTime` 不写 `itemTimeMax`。详见 `../../original-candle-placement/REPORT.md`。

## 验证（最终源码）

| 项目 | 结果 | 证据 |
|---|---|---|
| 应用构建 | 428 任务通过 | `final-app-build.log` |
| 全量 Lean 回归 | 358 任务通过 | `full-regression.log` |
| headless 正式会话（旧入口） | 6 段共 1,680 刻全部通过 | `declared-session-*.log` |
| 客户端调用链原版对照 | 14 组全部零容差通过：2,394 次真实 `Player.Update`、3,063 次真实 `LightTiles`（含两组蜡烛场景、两组复活、`x_candle_use`） | `../../client-caller-integration/final-after-fix/` |
| 持火把整段轨迹 | `h_torch_surface` 527 刻零容差通过；`h_torch_dungeon` 第 345 刻停在既有刷怪边界 `Spawner::SpawnAnNPC IL_43c1: dungeon book check`（与手持发光无关，未截断） | `../../original-held-item-light/session-host/` |
| 手持发光方法级 | 44,587 次真实方法调用逐位一致（客户端真实 `NewDust`/`UpdateDust` 36,997 次、宿主 7,590 次） | `../../original-held-item-light/` |
| 蜡烛放置 | 8 条整段时间线共 860 刻零容差通过（含两条光标持蜡烛）；3,264 次预览与 1,905 次放置切片一致 | `../../original-candle-placement/final/` |
| 编译负对照 | 调用链 24/24、手持发光模块 31/31 加 3 个调用错误、蜡烛放置 26/27，全部先编译链接成功 | 各目录 `mutation-results.json` |

蜡烛放置未检出的那个变异体（`emptied-stack-never-removed`）经会话不可观测：会话自己的背包清理会移除空堆。

## 实机

- 源码构建（`gui-light/`）：手持水蜡烛时角色旁有蓝色火焰粒子上升；手持火把时有亮点粒子。
- 最终签名包 `Lean4Terria-v3.33.0-held-light-candles-preview-macos-arm64.zip`，SHA256 `5e8f4f732d8b44abdd2b9189d6d4db8f95c5e99d634cd26543ecda572eac60ba`，`codesign --verify --strict --deep` 通过，`dist/` 原包逐字节恢复（`package-2.json`）。解包后的签名二进制（`gui-package2/`）：按 5 选中火把并见到粒子；开背包从配方列表做出工作台和木平台（木材 30→18）；F5 保存后原版读回 `package2-after-native-read.json`：`loadStatus 0`、`worldLoadFailed false`、500/500、木材 18、工作台 1、木平台 4；随后在第二次启动中放下了一块木平台。
- **包内“把蜡烛放到平台上”的实机没有完成**。当时用户正在使用这台电脑：测试窗口每次取得焦点的几秒里，用户的键盘输入进入了游戏（角色被移动，点击落到相邻一格，快捷栏被切换），反过来也打断了用户输入。发现后已停止全部抢焦点的注入并关闭窗口。等价的确定性证据是 `PlaceTrace.lean`：同一夹具经生产客户端入口，在 (2101, 307) 放木平台（帧 126）后在 (2101, 306) 放下水蜡烛，地块为 49 帧 (0, 0)，蜡烛被消耗；以及上表的原版整段对照。等机器空闲时补一次包内实机即可。
- 本轮早先一次启动因夹具依赖的临时目录在会话重启后被系统清空而失败，脚本没有中止，把 3、5、1 三个按键注入到了当时的前台应用。`gui-tools/gui.sh`、`seq.sh` 现在在会话目录或测试窗口不存在、或测试窗口不在最前时拒绝注入并中止；角色基底改为本目录的持久副本 `base-character.plain`。

## 仍未覆盖

1. 破坏已放置的蜡烛：镐击（第三击打掉并掉落，击中有随机抽数）、移除支撑后连带清除与掉落；`OriginalMining.itemForGround` 没有 49/372/646 条目。对应探针 `y_pick_candle`、`y_support_removed`。
2. 蜡烛悬停置 `noThrow = 2` 与右键开关（`frameX` 0 ↔ 18，会让蜡烛退出场景计数）。探针 `y_right_click`。
3. 蜡烛放置的两处模块边界：目标格是可切除地块（原版先 `KillTile`）、斜平台上放置后立刻被清除。客户端上的放置声音随机数未做原版运行。
4. 手持发光：物品 3542、4952 未移植；仙灵荧光棒的 `FloodFillTile` 光照扩散未移植；`DrawDust` 只核对了 `GetAlpha`；没有带真实窗口的整段轨迹（客户端证据是方法级）；手持物品的空闲持握贴图桌面仍未绘制；`pulley`、`stealth`、坐骑、倒重力无来源；群系火把的微光/神庙/地下沙漠样式按否处理。
5. 复活：近距离复活的镜头平滑平移画面未做（判定与状态已对上）；`Teleport` 与 `UpdateCameraPan` 的黑屏路径未接。
6. 第一段清单中的第 3–8 项不变（文本编辑期间的 `blockMouse`、独立的 `inventory[58]` 镜像、SmartSelect 等、闪电与 Legacy 光照、滚轮累计、失焦绘制）。
7. `h_torch_dungeon` 暴露的既有刷怪边界（dungeon book check）。

## 补做：包内蜡烛放置实机（同日 19:40，用户让出电脑后）

上文“包内把蜡烛放到平台上的实机没有完成”一项已补上，证据 `gui-package4/`。运行的是从同一候选包（SHA256 `5e8f4f73…60ba`）重新解包、`codesign --verify --strict --deep` 通过的签名二进制，夹具带木平台 10。

- 按 6 选木平台，在出生点左侧地面边缘外的空格点击：平台放下，数量 10→9（`t01`）。
- 按 3 选水蜡烛，点击平台上方一格：蜡烛出现在平台上，3 号格变空（`t02`）。
- 按 1 切到镐：水蜡烛减益图标仍在，来自放置的蜡烛（`t03`）；F5 保存（`t04`）。
- 原版读回 `package4-after-native-read.json`：`loadStatus 0`、`worldLoadFailed false`、500/500、Buff 86 time 1、背包无 148、木平台 9。Lean 解码同一 `After.wld`：(2101, 306) 为地块 49，其下 (2101, 307) 为 19。
- 同一签名二进制重开 After 存档：蜡烛与平台都在，选着镐也有减益图标（`u01`）。重开后的第二次保存没有做（前台被取回，按保护规则中止），窗口随后关闭。

至此本轮没有遗留未做的包内实机项。
