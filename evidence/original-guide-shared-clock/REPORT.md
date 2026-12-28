# 向导制作网格与背包共享分堆时钟

初轮核对定位两处生产接线缺口。`DoDraw` 的加速在 UI 前，释放归零与递减在 UI 后。初轮 `OriginalDesktop` 把两步都放在 UI 前，在长按后短暂移开指针的场景产生不同的分堆数量。普通背包右键路径也缺少 `SplitClock.take`。主会话已完成两处等价修正，本轮已复核当前源码的调用顺序与背包写回。 [初轮最小修正](MinimalFix.patch) · [初轮源码 SHA-256](production-snapshot-before.json) · [修正后源码 SHA-256](production-snapshot.json)

初轮建议补丁保存在本专项目录，并在当时的私有源码副本中通过 Lean elaboration。当前复跑直接编译修正后的桌面源码私有副本。下述动态对照执行生产的公开 `SplitClock` 与 `guideSlot`，普通背包私有入口的接线由源码核查，实际 GUI 由主会话验收。 [初轮补丁检查](pre-fix-patch-check.log) · [当前完整结果](final-replay.log)

## 原版取证方式

使用本机桌面 Terraria 1.4.5.8 的物理副本，桌面程序 SHA-256 为 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。Cecil 将原版 `Main.DoDraw` 的 `IL_01d0..IL_029c` 和 `IL_1b56..IL_1bb6` 原样复制到两个新增静态方法，保留原字段、原 getter、局部变量类型、运算与分支，外部的结束目标映射为 `ret`。原始 `DoDraw` 保留。 [原版 DoDraw 指令](il/Main.DoDraw.il) · [CIL 片段生成器](ClockPatch.cs)

宿主执行这些原版 CIL 片段，并实际调用原版完整的 `ItemSlot.RightClick`、`RefreshStackSplitCooldown` 和 `Main.HoverOverCraftingItemButton`。右键上下文分别为材料槽 7 与背包 0。选择配方事件配置两条可用配方并改变焦点，再调用原版方法获得 15 刻冷却。时钟逻辑没有使用另写的 C# 算法。 [宿主](ClockProbe.cs) · [原版 RightClick](il/ItemSlot.RightClick.il) · [刷新冷却](il/ItemSlot.RefreshStackSplitCooldown.il) · [选择配方](il/Main.HoverOverCraftingItemButton.il)

运行不打开窗口，SDL 使用 dummy 驱动，进程仅能写本次私有目录，真实 Terraria 存档目录被禁止读取。程序集和依赖通过新建文件物理复制。原版 Terraria.exe、TerrariaServer.exe 与 FNA.dll 保存前后哈希。 [采集与沙箱](capture.py) · [路径与哈希检查](safeio.py) · [最终采集完整性](clock-6373hafl/input-integrity.json)

## 顺序差异和最小修正

原版顺序为以下三个阶段。

1. `DoDraw IL_01d0` 开始更新 `stackCounter`、`timesTriedToFastStack`、`stackDelay`、`superFastStack`。`stackSplit == 0` 时重置加速。
2. `DoDraw IL_1afb` 调用 `DrawInterface`。UI 内的材料槽、背包槽与配方按钮读取或写入共享时钟。右键最多取 `superFastStack + 1` 件，每次成功拾取调用原版刷新冷却。
3. `DoDraw IL_1b56` 检查触发器。鼠标左右键均松开时归零，随后 `IL_1b96` 对正冷却减 1。本轮 `quickCraftStackSplit = false`，抓钩触发器为 false。

初轮生产在 UI 前执行 `scene.splitClock.beginDraw.endDraw mouseHeld`。所需最小顺序修正为 UI 前只调用 `beginDraw`，UI 全部处理后调用 `endDraw mouseHeld`。当前源码已这样安排，`endDraw` 位于网格、材料槽、普通制造和配方重聚焦之后，后续绘制读取已生成的 UI 输出。`clockAdvanced := true` 继续传给网格。

`pause` 轨迹的帧编号从 0 开始。第 141 帧长按右键并把指针移开材料槽。原版 UI 前的冷却为 1、额外数量为 3，帧尾把冷却减至 0。第 142 帧指针返回材料槽，原版开头据此重置加速，取 1 件，鼠标堆叠从 80 到 81，帧尾冷却 29。旧顺序在开头仍读到冷却 1，保留额外数量 3，先递减到 0，随后一次取 4 件，鼠标堆叠到 84，并写入冷却 30。 [可重跑输入与四阶段快照](clock-6373hafl/native.json) · [反例输出](replay.log)

配方轨迹第 35 帧由原版 `HoverOverCraftingItemButton` 写入 15。原版 UI 后快照为 15，帧尾为 14。旧顺序在 UI 前递减，UI 写入的 15 会保留到本帧结束。该轨迹后续取件数量也参与连续比较。

## 背包切换缺口

初轮源码中的普通背包格处理只在左键按下或右键首次按下时进入。左键走交换逻辑，右键走 `toggleBagIn` 后返回。普通木材右键和持续按住右键均未调用 `SplitClock.take`。储物容器的 `rightClickStorage` 和材料槽的 `guideSlot` 已有相应调用。

在原版 `switch` 轨迹第 200 帧，材料槽切换到背包。原版额外数量 15，本次从背包取 16 件，鼠标 646 到 662，背包 9000 到 8984。将背包操作省略的对照仍停在鼠标 646、背包 9000。负对照使用正确的原版时钟顺序，以单独暴露这处接线缺口。

当前源码已把普通背包格的右键入口扩展到 held 位 56，使用同一 `scene.splitClock.take`，写回 `Scene.splitClock`、`state.inventory[slot]` 和 `state.mouseItem`。虚空袋继续仅在 pressed 位 4 时切换。这与原版普通木材路径及本轮共享组件对照贴合。

## 已通过的组件与回放

| 轨迹 | 帧数 | 场景 |
| --- | ---: | --- |
| switch | 500 | 材料槽 → 背包 → 材料槽，持续加速，鼠标到 9999 上限 |
| release | 360 | 长按后释放，连续释放两帧，再按，随后再次释放 |
| pause | 400 | 已加速时在冷却 1 的帧移开指针，再返回材料槽 |
| recipe | 110 | 已有分堆冷却时点击另一配方，设为 15，随后回材料槽继续 |

共 **1,370 帧、5,480 份四阶段快照**，比较全部五个时钟字段、材料槽、鼠标与背包的物品类型、数量、前缀和收藏标记。原版峰值 `superFastStack` 为 62。使用生产共享组件、原版顺序和背包 `take` 时，全部阶段一致。

- `SplitClock.beginDraw` 的加速阈值、延迟下限 2 和额外数量增长与原版 CIL 对齐。
- `guideCraftWithItems` 同步 cooldown、delay、extra，以及 `withGuideCraft` 只把冷却写回全局时钟的方式，与本轮对照一致。`guideSlot` 创建局部时钟后只使用返回的冷却，全局的加速计数得到保留。
- `guideSlot` 通过 `SplitClock.take` 取 `extra + 1` 件，与原版完整 `ItemSlot.RightClick` 的普通木材路径对齐。
- 使用旧时钟顺序的负对照出现 3,133 处时钟阶段差异和 1,030 处物品阶段差异。正确顺序加上省略背包操作的负对照出现各 1,198 处差异。计数按阶段计算，同一帧可以贡献多处差异。

[连续生产组件回放](Replay.lean) · [私有构建和补丁检查](replay.sh) · [结果](final-replay.log)

## BridgeReplay 的覆盖范围

已有 `bridge-native.json` 的 **252 帧、100,220 条精灵参数**回放继续通过。主会话新增的 **78 个右键选配方帧、34,949 条精灵参数**也进入本轮复跑。两组都分别执行原回放，以及在外部先执行一次原 `drawTick`、再调用真实 `OriginalDesktopGuideGrid.advance(clockAdvanced := true)` 的回放。这项回放验证新参数能避免网格重复递减，并保留材料交换、右键选配方与 UI 结果。 [原 BridgeReplay](../forest-desktop-integration/guide-grid/BridgeReplay.lean) · [带参数的 Bridge 回放](BridgeAdvancedReplay.lean) · [原右键回放](../forest-desktop-integration/guide-grid/RightReplay.lean) · [带参数的右键回放](RightAdvancedReplay.lean)

该 Bridge 数据包含 `DECSPLIT`，其自身没有执行完整 `DoDraw` 的加速与释放阶段。全局时钟结论来自本专项新增的 CIL 片段和 1,370 帧采集。

当前 `advance` 在布局前把 `crafting.focusRecipe` 同步到 grid，覆盖了配方列表更新后的重新聚焦。`controlGuideGrid` 在从 toggle 重开时把输入的 `mouseLeftRelease` 置 false，方向上符合本次开启动作只消费一次的要求。重开按钮的正常 GUI 行为由主会话验收，本专项没有为该新分支增加原版动态轨迹。

## 当前最小接线路径

```text
Scene.splitClock.beginDraw
  普通背包 controlInventory → Scene.splitClock.take → 格子、鼠标和全局时钟写回
  controlGuideGrid → guideCraftWithItems → advance(clockAdvanced := true)
    guideSlot → SplitClock.take
    配方点击 → crafting.stackSplit := 15
    withGuideCraft → Scene.splitClock.cooldown 写回
Scene.splitClock.endDraw mouseHeld
读取缓存的网格 Output 绘制
```

材料槽、背包和配方按钮共享一个 Scene 时钟。跨槽切换时沿用五个全局字段，释放归零后在下一帧开头按原版重置加速。 [当前桌面源码](../../Lean4Terria/OriginalDesktop.lean) · [网格桥接](../../Lean4Terria/OriginalDesktopGuideGrid.lean) · [材料槽](../../Lean4Terria/OriginalForestGuideCrafting.lean) · [共享时钟](../../Lean4Terria/OriginalStorage.lean)

## 待集成验收与复跑

初轮最小补丁以及当前完整 `OriginalDesktop.lean` 的私有副本均通过 elaboration。普通背包的真实点击区域、两处修正后的正常 GUI、非木材物品、装备或容器特殊右键、玩家物品动画期间的限制、游戏手柄、快捷制作抓钩分支与窗口焦点切换仍需验收。当前组件回放采用普通木材、无前缀、无收藏和 `itemAnimation = 0`。

```sh
fixture="$PWD/.lake/original-guide-shared-clock"
python3 -B -I "$fixture/capture.py"
bash "$fixture/replay.sh" "$fixture/clock-6373hafl/native.json" --bridge
```

`replay.sh` 在专项目录内编译当前共享组件与桌面源码的私有副本，并执行新时钟回放。`--bridge` 追加 Bridge 与右键数据的两种参数模式，共四次 UI 回放。采集命令返回新的私有 JSON 路径，可替换第二条命令的参数。
