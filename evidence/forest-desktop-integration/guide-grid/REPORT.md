# 向导制作网格正式接线与桌面验收

目标：1.4.5.8 desktop Classic，1120×704，默认制作网格。本轮已通过普通桌面入口、签名包实际操作、F5 与原版存档读回，以及完整 Lean 回归。特殊物品图标在下一轮已完成，见文末新增验收。

[Apple Silicon 试玩包](../Lean4Terria-v3.33.0-guide-grid-preview-macos-arm64.zip) · [SHA-256](../SHA256-guide-grid.txt) · [完整回归](full-regression.log) · [打包核验](package.log)

## 已接代码

- `OriginalDesktopGuideGrid`：XNB 尺寸读取、原版字符/剪贴板输入、材料槽操作与绘制时序桥、网格中段裁剪。
- 正常 `OriginalDesktop` Crafting 进入默认网格，跨打开保留窗口实例；按原版复制/剪切/粘贴与退格规则搜索；开启后屏蔽对应世界鼠标与搜索按键；关闭再开按钮；材料与背包共用分堆冷却/加速参数；固定 16.6667ms 的 UI 步长。
- `OriginalForestGuideCrafting` 修复左键比较旧光标丢失、取走/拆完时的物品引用标记，并通过共享 `SplitClock.take` 支持长按增量。全局时钟经过 Codex 新增的 1370 帧、5480 份阶段快照核对。加速在 UI 前，释放与递减在 UI 后；初次提前递减与普通背包缺少 take 的两处缺口已修正。[独立报告](../../original-guide-shared-clock/REPORT.md)
- Claude 已交付完整 `OriginalForestGuideCraftGridCatalog` 与只含元数据/语言键的 Data。运行时仍读本机原版字体、贴图和语言。第一次 app 启动停在缺少 `Item_3665`：原版通过 TextureCopyLoad 复用普通宝箱贴图，已修复完整别名并重新通过目录与窗口测试。

## 原版对照与范围

- [XNB 尺寸](texture-sizes.log)：6153 个实际存在的物品/UI贴图，生产 C 头读取器逐项相同，不创建 GPU 纹理。`test-texture-sizes.sh` 可重跑。
- [持物绘制](holding-replay.log)：90 帧、41158 条 SpriteInfo，含16字段逐位一致。原版两个鼠标持物辅助函数在context7/41/42/43均不高亮、不变暗，因此移除无条件拒绝。
- [材料交换](bridge-replay.log)：252 帧、100220 条 SpriteInfo，含左键放入/取出/交换/合堆/满堆、非材料拒绝、右键拆分/拆空、Shift返还、58格背包/光标/guide物品值、冷却和对象引用变化。每帧输入采用该帧原版操作前状态；纯布局状态连续传递。本探针执行 DoDraw 的 DECSPLIT，未执行完整全局加速与松键重置，不作为后两者的动态证据。
- [Shift 搜索](shift-replay.log)：78 帧、29620 条 SpriteInfo。最终源重跑通过。[最终桥接回归](final-bridge-replay.log)
- [旧布局回归](grid-regression.log)：1123 帧、701270 条 SpriteInfo。其旧输入目录中的缺失 tooltip 键受旧探针语言初始化次序影响；Claude 已按真实客户端先设语言的顺序重新采集，生产目录通过 6195 种物品名称/分类/搜索文本、3603 份配方及 7206 份两种邪恶群系需求文本；新目录回放 1123 帧、701262 条绘制参数一致。[完整目录](../../original-forest-guide-grid/1.4.5.8/catalog-production/REPORT.md)旧回归仅证明兼容旧输入，生产搜索语义以新目录报告为准。
- [共用输入回归](shared-input-regression.log)：1339/1339，含GetInputText、盲样本、聊天标签Backspace及旧改名存档用例；未改变这个共享实现。
- [API 静态复核](../api-work/gpt-grid-bridge.md) 发现旧光标比较问题并要求补实际引用变化；新增原版帧已覆盖。另一轮 [桌面输入审查](../api-work/gpt-grid-desktop.md) 未确认新的确定缺陷，提出时间契约等待核对项；已统一固定UI步长。API均未自行运行测试。

## 正常窗口与签名包

使用旧居民对话专项的私有种子42测试副本，出生点附近地形已布置两名居民及隔离石柱，快捷栏给28木材。未修改用户正档；输入与输出均在 `qa-dir.txt` 指向的私有目录。

- 第一轮：正常右键向导、Crafting进入默认网格，取28木材放入材料槽，键盘输入 `wood`，检查分类、右键选配方、需求文本、滚动与上下边缘裁剪，Escape退出后28木材归还，再F5保存。
- GUI 暴露重开按钮的同帧点击再次关闭；`openingFromToggle` 消费这次 `mouseLeftRelease` 后，第二轮成功关闭再开，28木材仍在材料槽。右键分出1件、放到背包、Escape合并归还，F5保存第二份副本。
- 最终签名包解包后从其真实 `Contents/MacOS/lean4terria` 运行（未改签名bundle），复验默认网格、木材目录、关闭再开、材料槽→背包→材料槽的右键分堆，退出时总数28，并F5保存。[签名包进程与哈希](package-qa.json)
- 原版1.4.5.8加载三份F5输出，世界均成功，角色 `loadStatus=0`、木材28且无前缀。前两轮角色生命100，最后签名包保存时52/100，与当时界面一致。[第一份](Grid-Saved-native-read.json) · [第二份](Grid-Verified-native-read.json) · [签名包输出](Grid-Package-native-read.json)
- Ctrl剪贴板行为已接共享原版输入规则；本轮GUI自动按键未明确确认Ctrl组合送达，故不把桌面复制/剪切/粘贴计为GUI验收通过。ASCII输入在切换到拉丁输入源后成功，验完恢复先前输入源。IME组合输入和非ASCII搜索仍有显式边界。
- 所有本轮试玩进程均已退出。CUA应用清单曾短暂保留旧running缓存，额外用进程表核对实际可执行文件已经退出；没有关闭用户其它应用。

## 后续范围

特殊图标已完成，当前后续范围是普通背包/快捷栏的动画与特殊颜色图标接线（GUI仍把Soul贴图整条绘出），由Claude继续独立核对。完整悬浮提示绘制、装备与前缀影响的搜索数值、中文/IME、手柄、右键切换网格模式、暂停/焦点时序等仍需扩大原版对照。经典列表保留项目原有实现，本轮原版绘制参数对照针对默认网格。

地牢史莱姆的独立生产与主会话GUI已另行完成，见[史莱姆验收](../dungeon-slime/REPORT.md)；其窗口不计入本轮网格帧数。


## 11月18日特殊图标、图标时钟与新包

最新[Apple Silicon试玩包](../Lean4Terria-v3.33.0-dungeon-slime-icons-preview-macos-arm64.zip) · [SHA-256](../SHA256-dungeon-slime-icons.txt) · [新完整回归](icon-full-regression.log) · [新打包核验](icon-package.log)

- 原版DrawItemIcon的12526次绘制、15610条Sprite参数全部通过，包括267种特殊物品、43种特殊原料、Disco、魂/碎片脉动、glow、机关宝箱电线与危险墙标记。13个错误注入被检出。[专项报告](../../original-forest-guide-grid/1.4.5.8/catalog-production/REPORT-icons.md)。
- 原始Specials纯布局回放350/792帧通过、所有367680条Sprite已一致，差异442帧仅focus。原因是回放漏掉调用方的Recipe.UpdateRecipeList；正式Desktop先更新crafting再同步focus，并无该生产bug。新增连续caller状态回放调用实际tryRefocusingRecipe后，792/792帧、367680/367680条全部一致，focusOnly0；没有读取expected输出作输入，也没为此改Layout生产逻辑。[源](SpecialsCaller.lean) · [结果](specials-caller.log)。
- 时钟另用原版CIL片段在游戏自己的Mono运行：604组essScale、39组全局时间转换、801组存活/死亡Player.Update计数一致，6个负控检出。保留double比较和Mono ticks乘1e-07语义。[时钟证据](../../original-forest-guide-grid/1.4.5.8/catalog-production/REPORT-clocks.md)。
- Desktop维护固定更新的全局TimeSpan ticks（本机FNA Game构造器的TargetElapsedTime为166667），每次更新无条件updateTime，集中世界更新后tick/playerTick，每个绘制在制作UI前drawTick。世界失焦时跳过动画与游戏更新，仍推进全局时间；人物死亡时miscCounter继续。完整菜单、autoPause选项和FrameSkip可变时间模式尚未接入。
- 正常GUI实际放入5个Soul of Light、5个Ectoplasm、5个Wire、5个Vortex Fragment，检查材料槽、配方详情、脉动/发光和机关宝箱电线红标，Escape后全部归还。500生命角色仅作为安全测试夹具。两次原版读回均为木材28和八种测试材料各5、loadStatus0、生命500。[第一次](Icon-Before-Focus-native-read.json) · [第二次](Icon-After-native-read.json)。
- 最终签名包解包后直接运行其未改动的真实Contents/MacOS/lean4terria，复验Soul与Wire网格、退出归还和F5。原版读回同样是全部材料原数量、生命500。[包执行快照](icon-package-qa.json) · [包存档原版读回](Icon-Package-native-read.json)。
- 焦点第一次只点Claude的AX输入框，未保证原生游戏真正失焦，159.03秒仍走9539刻，不能算暂停通过。改用游戏Window→Minimize，再Raise，F5间隔123.45秒而世界仅推进1760刻（29.33秒，含前后台操作时留在前台的时间），约94秒未推进，验证真实最小化暂停分支。[两组读回](focus-evidence.json)。没有把UI逻辑选中另一应用当成系统焦点变化。
- 所有窗口已菜单退出、进程表为空；仅测试副本和自建包装启动器被写入，用户正档未改。新包签名为ad-hoc、macOS15+，不含原版资产，仍从本机安装读取。

本轮全量Tests在334个构建任务后通过，Tests编译202秒。它验证既有游戏回归；GUI、原版输入、绘制和保存的专项证据分别列出，不把全量Tests等同于整屏像素复刻。
