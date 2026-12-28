# 老人首次 Curse 的桌面原版对照

使用本机 Terraria 1.4.5.8 桌面程序集，单机 Classic、普通种子规则。在扣除存储和图形初始化的受控宿主中，先走真实的 `Main.HoverOverNPCs` 右键路径，再运行 `NPCChatPanel.PrepareInteractions` 和 `DrawButtons`。探针测得后者用于点击的矩形，再把光标放在 Curse 矩形中间。实际 `OldManCurse.Interact` 调用 `NPC.SpawnSkeletron`。下一 NPC 阶段通过真实 `SwapRandom("UpdateNPCs")`，按槽号执行老人、头和新生成双手的 `NPC.UpdateNPC`。

10 个场景核对了 21 次 `NewNPC`、28 次 NPC 更新、2,306 个原始随机样本及各阶段前后的完整随机表。C# 输出保留实际原版英语台词、按钮名、出生调用参数、原始返回时和赋值后的 NPC 字段、第一帧退出字段。Lean 从输入及种子重放。

| 场景 | 原版结果 |
| --- | --- |
| 白天右键老人 | 显示 Close，台词从 `LegacyDialog.82–84` 中选取 |
| 夜间 100 最大生命、0 防御 | 显示 Curse，可以立即召唤 |
| 夜间基础最大生命 299、加成后 400、防御 10 | 仍是 `LegacyDialog.85–88` 的台词，可以召唤 |
| 夜间最大生命 300、防御 9 | 仍是 `LegacyDialog.85–88` 的台词，可以召唤 |
| 夜间最大生命 300、当前生命 1、防御 10 | 采用 `LegacyDialog.89–92`，可以召唤 |
| 保持白天的对话，到夜间再点按钮 | 原台词保留，Curse 即时进入按钮列表 |
| 鼠标在按钮外或已经按住左键 | Curse 可见，点击状态不触发生成 |
| 老人槽 5，槽 0 空闲 | 头槽 0，手槽 1 和 2，随后槽 5 的老人退场 |
| 老人槽 5，槽 0/2 占用、1/4 受保护 | 头槽 3，手槽 6 和 7，先更新头再更新老人和双手 |

`getChat` 在绘制阶段从基准 `Main.rand` 恰好抽一次。点击和头、手分配各抽零次。老人自己的退场先生成 50 个血尘请求，再生成 5 个碎片请求。在夹具的可见、低占用条件下消耗 300＋10 次 `UpdateNPCs` 抽样。头在分配完双手后发出 3 个血尘请求，消耗 18 次，双手第一帧各消耗 0 次。比较了两种老人退场顺序下的每个样本和对应调用来源。

## 调用顺序

1. 使用 `hover` 走已存在的对话命中和距离逻辑，或在宿主的等价右键路径使用 `getChat`。传入玩家的基础最大生命和当前防御。对话随机数使用基准绘制流。面板每帧用 `curseVisible` 按当前时间和对话对象算按钮状态。原版的 Close 排在 Curse 前面。
2. 面板实际点击中 Curse 且左键有新边沿时调用 `click`。消费该边沿，清空对话文字，保留 `talkNPC`。将返回的 `markedOldMan` 各槽记上 `ai[3]=1`。老人此时仍活动，不能立即用原槽分配头。用返回的 `Spawn.part` 建立 35 号头、设槽保护为 2，并发送 `Announcement.HasAwoken`。出生坐标取老人左上角各自先截断再加整数半宽和半高，作为头的底边中心。头初始 4,400 生命、32 伤害、10 防御、`target=255`、`ai[0..3]=0`。
3. 后续 NPC 阶段按原版槽号从小到大推进。老人轮到自己时使用 `retireOldMan`，应用该步的随机流，生命置 −1，清除活动标记，并请求音效 15。通常的对话失效流程会在其玩家阶段结束对话。宿主仍负责共用槽保护相位。
4. 首次轮到头时用 `firstHeadTurn`，引用在世附近玩家的像素位置。头从当前 NPC 流取得效果用随机数，分配本身无抽样。两个 36 号手从头槽向高位查找合法空槽，共享头的出生中心线，出生生命各 600、伤害 20、防御 14。第一只手 `ai[0]=-1, ai[3]=0`，第二只 `ai[0]=1, ai[3]=150`，`ai[1]` 都指头槽。用返回的头、双手和槽状态写回正式会话。
5. 轮到手时用 `firstHandTurn`，传入已经更新的头。这一步复用现有 Classic 手部模型。将返回位置和姿态写回手和槽。后续战斗交给现有骷髅王模型。效果回调可接宿主共享的尘池、视口和碎片处理。独立回放用 `sampleEffect` 验证可见、尘池低占用、碎片启用的路径。

## 重跑和边界

`bash .lake/original-forest-old-man-curse/replay.sh` 重放保存的原版采集。加 `--native` 重采，所需 Lean 依赖使用当前工作区已构建的文件。

原版探针维持了点击、台词、随机、实体生成和更新方法。无窗口宿主以原版 XNB 尺寸设置角色纹理度量，给鼠标字库提供固定字形度量，并跳过纯绘制、焦点位置提交、无关窗口关闭及成就弹窗。按钮几何仅用来驱动实际原版点击，专项没有验收完整 UI 外观。NPC 更新针对隔离场景里的老人及骷髅王三槽，其他占用槽作为静态夹具。首帧范围是附近玩家存活的非特殊种子夜间路径。尘池饱和、血腥设置变化、满槽替换、完整战斗和正式桌面接线没有在这个专项验证。

补丁只写权限为 0700 的独立目录。运行前按路径逐层拒绝符号链接，检查实际文件、目录范围和链接数，输出以新文件方式打开。测试确认拒绝符号链接输入、符号链接输出和跨目录路径。Steam 的 `Terraria.exe` 采集前后 SHA-256 都为 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。夹具在内存中建立地形与角色，没有载入用户世界或角色原档。

## 正式战斗继续帧

另由同一桌面原版探针在私有宿主继续推进四条轨迹。玩家位置、黎明及死亡帧作为记录输入。继续轨迹每帧清空 Dust 与 Gore 池以隔离生成，保留原版创建、视口拒绝及抽取。正式 `OriginalCombat` 重放点击、槽位顺序、部件状态和随机流，核对 **2,160 帧 / 6,480 个部件槽位快照**，其中含退场后的失活槽。2,160 份完整 NPC 随机表和抽查的 312 个 Dust 出生状态一致。骷髅王的头在 NPC 积分前用尚未归零的横向速度发出血尘，手在找不到头时先发出碎骨尘，再沿此前速度移动一次并失活。碎片创建的抽样已对齐，画面上尚待接入碎片。

- `python3 .lake/original-forest-old-man-curse/capture.py --fight` 在另一个物理私有目录采集。
- `lake env lean --run .lake/original-forest-old-man-curse/FightReplay.lean .lake/original-forest-old-man-curse/fight-native.json --production` 逐帧验证。
- [进度保存原版读回](../forest-desktop-integration/skeletron-progress-native-readback.json) · [战斗中保存原版读回](../forest-desktop-integration/skeletron-final-world-native-readback.json)

## 普通难度胜利掉落

- 原版 `NPC.NPCLoot` 直接运行 256 次，覆盖头、手、血月及生命或魔力不足的普通世界场景。Lean 对齐 2,731 个物品的生成顺序、物品 ID、叠数、前缀、出生位置和速度，以及全部 256 份随机表。奖杯先抽，面具和两种物品按失败链抽取，沙发单独抽。治疗药水和心在钱币之前生成。骷髅书使用原版实际前缀候选表。
- 另将 32 组普通和致死攻击与正式 `OriginalCombat.State.advanceProjectile` 对照，核对生命、胜利旗标、掉落及完整随机表。1,245 个骨尘的出生位置、速度和缩放逐项一致，覆盖视窗内外。碎片当前仅按原版顺序消耗随机数。
- 采集脚本 `python3 .lake/original-forest-old-man-curse/capture.py --loot`，回放命令 `lake env lean --run .lake/original-forest-old-man-curse/LootReplay.lean .lake/original-forest-old-man-curse/loot-native.json`。采集使用单人零幸运、普通非特殊种子和空物品槽。

## 首领血条与专属曲目

- `BigProgressBarSystem.Update` 在原版中从视窗外扩 5,000 像素的矩形内捕获最近的头部，保留原槽位直到失效。头部用 `CommonBossBigProgressBar`，手没有首领头像。核对了双手单独出现、竞争、锁定、退场、左右边界合计 10 步。
- `DrawFancyBar` 读取 516×348 的 `UI_BossBar` 与 26×30 的 `NPC_Head_Boss_19`，按原版 456×22 填充区和 2 像素偶数量化绘制，数值为三段 `Item_Stack` 字体。四种窗口尺寸、12 个生命值和两种文字状态共 96 组，480 条原版贴图指令及 1,900 处由 720 条原版边框文字调用换算的测试字形位置一致。最终桌面版使用真实 `Item_Stack.xnb`，截图实测默认显示。
- `Main.UpdateAudio_DecideOnNewMusic` 将普通骷髅王头或手映射到 `Music_104`。72 组原版查询对齐了普通夜间的选曲条件、左右半像素边界、禁用及无关 NPC。`Sound Bank.xsb` 指向 `Wave Bank.xwb` 第 103 项。原版素材用同一 macOS 播放器实测开启、推进及停止，时长 129.8634 秒。预览按游戏帧渐入渐出，沿用当前音量，普通地图配乐和完整交叉淡化待接入。[曲目映射](skeletron-music-cue.json) · [播放检查](skeletron-audio-check.log)
- 复跑 `python3 .lake/original-forest-old-man-curse/capture.py --boss-ui` 和 `lake env lean --run .lake/original-forest-old-man-curse/BossUiReplay.lean .lake/original-forest-old-man-curse/boss-ui-native.json`。[对照结果](boss-ui-compare.log)

## 地牢守卫

普通 Classic 的 `ZoneDungeon` 结合角色中心的原版地牢墙、严格深度边界和至少 250 个地牢计数格。原版刷怪的落点另外检查地砖和非零背景墙。骷髅王的存档或即时胜利状态进入普通生成判定。守卫沿原版 style 11 强制追击，在附近占用一个普通 NPC 槽，使用本机 `NPC_68.xnb`。[官方 Wiki](https://terraria.wiki.gg/wiki/Dungeon_Guardian)

- 干燥地牢夹具验证 32 个原版生成阶段与完整随机表，三个出生分别为白天地牢守卫、夜间地牢守卫、胜利后同夜间种子选中的 294 号愤怒骷髅。两个守卫另对齐原版槽位初始位置、目标和存续计数。
- 正式 `OriginalCombat.advanceNpcs` 与原版对齐 520 帧，覆盖白天、夜间、玩家死亡和距离超界，核对位置、速度、旋转、AI 槽、方向、目标、活动状态、存续、附近槽计数及完整随机表。守卫掉落另外验证 28 组，包含每次一把骨钥匙和可选的生命或魔力恢复物，33 个物品出生全部对齐。
- 采集 `python3 .lake/original-forest-old-man-curse/capture.py --guardian`。回放 `lake env lean --run .lake/original-forest-old-man-curse/GuardianReplay.lean .lake/original-forest-old-man-curse/guardian-native.json`。[对照输出](guardian-compare.log) · [原版记录](guardian-native.json) · [桌面验收](../forest-desktop-integration/REPORT.md)
- 重跑此前森林生成对照，226 个阶段中有 219 个对齐，7 个水域分支仍超出该对照范围。[森林回归](guardian-forest-spawn-regression.log)
- 原版阶段对照为普通单人、零幸运、干地与空敌怪槽。战后选型只覆盖一个原版出生案例。书附近的选型、已有尖刺球的距离判断、普通地牢敌怪完整更新和特殊世界保留为未完成范围。
