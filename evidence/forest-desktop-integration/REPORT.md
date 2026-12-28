# Terraria 1.4.5.8 Classic 森林开场

普通 `--original-world` 读取原版世界档。保存的向导和老人从档案进入 NPC 槽，随后自然生成的绿史莱姆、兔子、普通鸟、蓝鸦和蜗牛进入同一槽表。晴天的背景环境生成、云背景计时和风速随模拟更新，气球、蝴蝶和 V 字鸟群读取本机原版贴图。F5 副本写入运行时的时钟、居民位置、目标风速、云数和云背景计时。NPC 对照在同版本专服宿主上运行单机分支，液体沉降使用桌面参数。

## macOS 试玩

[Apple Silicon 试玩包](Lean4Terria-v3.33.0-dungeon-slime-icons-preview-macos-arm64.zip) · [校验和](SHA256-dungeon-slime-icons.txt) · [特殊图标验收](guide-grid/REPORT.md) · [地牢史莱姆验收](dungeon-slime/REPORT.md)

解压后可从终端指定存档副本。贴图和字体从本机 Steam 的 Terraria 安装读取。

```sh
Lean4Terria.app/Contents/MacOS/lean4terria \
  --original-world /path/to/test.wld \
  --export-world /path/to/export.wld
```

- 在两条原版环境包请求的固定 macOS 回放窗口确认气球和蝴蝶入镜，之后退出窗口。背景鸟群已经接线并有原版绘制实参对照，该种子首个鸟群在原版受控相机的画面上沿外。天空实体使用原版干燥白天光色。太阳和整片背景仍用森林预览的合成，原版整屏像素待核对。[背景实体对照](../original-forest-sky/REPORT.md) · [白天环境光色](../original-forest-sky-lighting/REPORT.md)
- 在此前的天气试玩包中，种子 42 原版世界可见向导活动，F5 副本由原版 1.4.5.8 读回向导 Levi、老人、时间 21141、33 朵云和重抽后的目标风速。目标风速从 `-0.18296748399734497` 变为 `-0.2669674754142761`。两个天气验收窗口均已退出。[原版读回](desktop-weather-final-native-readback.json)
- 另用种子 43 的平整地形副本行走，在森林开场包中看到自然生成的绿史莱姆，受接触伤害后生命为 80。F5 导出经原版 1.4.5.8 读回时间 14850 和两名居民的更新坐标。[森林开场包原版读回](desktop-forest-verified-native-readback.json)
- `--green-slime X,Y` 保留独立固定战斗练习入口。上面的自然生成试玩未使用该参数。
- 使用当前桌面绘制代码和临时存档回放第 4,800 帧，观察到向导头顶的老人头像气泡。该窗口在核对后关闭。[桌面回放源](GuideEmoteWindowProbe.lean)
- 用当前桌面绘制代码和同一临时存档回放第 5,864 与 6,025 帧，观察到飞行中的木箭及史莱姆受击后的粒子。该窗口在核对后关闭。[桌面回放源](GuideArrowWindowProbe.lean)

## 原版对照

- 种子 42 开场在普通受伤条件下连续通过 5,857 帧。第 3,572 帧史莱姆击杀蓝鸦，原槽保留失活的蓝鸦及击退后位置。第 3,833 帧蜗牛在 `(32552, 5648)` 自然生成。第 4,771 帧向导进入主动闲聊，第 4,786 帧创建老人头像气泡。回放核对 14 次玩家受伤和 17 次向导受伤，以及居民、时钟、槽位和计数。用 `LEAN4TERRIA_COMPARE_PLAYER_RNG=1` 同时核对 `UpdatePlayers`、`SpawnNPC`、`UpdateNPCs`、`UpdateTime` 的完整随机表。原版读回 19,357 时刻及两位居民新坐标。[生产回放](seed42-production-5857.log) · [原版采集](desktop-load/capture_opening.py) · [原版读回](seed42-5857-runtime-native-readback.json)
- 早期探针缺少 `CombatText` 字体，伤害代码进入异常处理，导致蓝鸦槽清空和后续刷怪偏移。新探针仅替换私有副本的字体尺寸测量，保留真实伤害、击退、特效和掉落分支。此前的 3,980 帧轨迹用于排查旧探针。[旧探针回放](snail-production-3980.log)
- 含投射物的种子 42 原版对照延伸到 6,450 帧。第 5,859 帧箭出生并推进，第 5,881 帧撞地消失。第二支箭第 6,001 帧复用槽位，第 6,023 帧使史莱姆生命从 14 降到 3。通过 44 个活动箭帧和 58 个墓碑帧。第 6,399 帧墓碑落在 `(2104,305)`，四格贴图与原版一致，时钟 19,950、墓碑试验铭文和居民位置均经原版读回。箭的干地尘粒另用桌面原版核对 400 个槽位和帧的组合。[生产回放](seed42-production-archer-grave.log) · [原版读回](seed42-archer-grave-runtime-native-readback.json) · [尘粒回放](dust-client/results.log)
- 新的 7,100 帧连续回放累计核对 109 个活动木箭帧和 58 个墓碑帧。第 6,939 帧木箭撞上草坡，两段位移均触发斜面修正。第 6,941 帧在世界出生点复活，生命 100，无敌时间 180，兔子动作重置的两次随机抽取与原版一致。继续核对复活后的玩家、居民及已采集的五条随机流。原版读回时钟 20,600、居民位置、墓碑四格和试验铭文。[复活生产回放](seed42-production-archer-respawn.log) · [原版读回](seed42-respawn-readback-native-readback.json)
- 后续 9,000 帧探针在第 7,200 帧首次发现差异，当帧原版会在 `UpdateTime_SpawnTownNPCs` 的城镇检查里抽取 `Next(40)`。这一差异已在夜间里程碑中修正。[延长回放](seed42-production-after-respawn-9000.log) · [原版定期检查](desktop-load/Main.UpdateTime_SpawnTownNPCs.il)
- 种子 43 回放使用原来的地形，仅改世界档的数字种子字符串。连续通过 210 帧和两条相位随机流。绿史莱姆于第 76 帧在 `(32552,4736)` 生成，核对其 135 次更新。普通鸟于第 136 帧在 `(32408,4736)` 生成，核对其 75 次更新。普通鸟和蓝鸦另有原版独立的靠近起飞轨迹。[生产回放](first-green-bird-social-production.log) · [普通鸟和蓝鸦专项](../original-forest-bird/REPORT.md)
- 兔子独立回放覆盖未干预的 386 帧、水中移动，以及另取的 320 帧行走和平台边缘样本。[兔子采集和回放](../original-forest-critter/1.4.5.8/REPORT.md)
- 种子 42 正式读档的 2,760 帧对照风速、云数、外层随机表和两个命名随机流。风计数在第 1,439 和 2,597 帧重置。对照使用原版采集的独立 GUID 哈希，实机使用独立系统随机数。天气与环境合跑的 4,920 帧中，第 4,913 帧的背景鸟群生成请求类型为 0、种子为 1261703904，计时、风和外层随机表逐帧对上。[天气回放](weather-production-with-ambience.log) · [环境回放](ambience-production.log) · [原版天气步骤](../original-forest-clock/load/extended/REPORT.md)
- 气球、蝴蝶和背景鸟群共对照 17,470 个游戏帧和 18,860 次原版绘制实参。干燥白天的光色与大气系数核对 4,920 个生产帧、10,608 个网格样本和 3 次原版鸟群绘制。蜗牛另行核对 1,269 帧，覆盖自然出生、爬墙、爬顶和落地。[背景环境回放](../original-forest-sky/results.log) · [白天光色回放](../original-forest-sky-lighting/results.log) · [蜗牛专项](../original-forest-snail/1.4.5.8/REPORT.md)
- [夜间构建日志](build-resident-night-final.log) · [全量回归](regression-resident-night-final.log) · [夜间打包日志](package-resident-night.log)
- [构建日志](build-ambience.log) · [全量 Lean 回归](regression-ambience.log) · [902 帧战斗回归](regression-battle-902.log)

## 黄昏、夜间和黎明

- 种子 42 开场连续通过 9,000 帧。前三个投射物槽中逐帧核对 156 个活动木箭帧、1,023 个活动墓碑帧及捕获的命名随机表。第 7,200 帧城镇检查纳入派对女孩的随机抽取。后来向导击杀史莱姆时，掉落流程和原版一致。[连续生产回放](seed42-production-resident-night-final-9000.log)
- 原始地形副本仅预置时钟，黄昏与黎明分别通过 380 和 120 帧。原版读取黎明副本为白天时钟 87、月相 1、渔夫任务 1，并读回两名居民。[黄昏回放](dusk-y83gc67k-final.log) · [黎明回放](dawn-hiqbuldc-final.log) · [黎明原版读回](dawn-production-native-readback.json)
- macOS 试玩看到了从本机原版贴图绘制的午夜月亮。F5 生成副本，原版读回夜间时间 32,024、月相 0 和两名居民，验收窗口已关闭。夜空专项对照了 4,820 个输入和 4,508 条原版月亮绘制记录。[午夜原版读回](night-desktop-native-readback.json) · [夜空专项](../original-forest-night-sky/REPORT.md)

夜间前景仍偏亮。星星、云遮挡、部分夜行小动物和敌对夜间刷怪、住房资格、箭的液体运动及植被切割仍待接入或验收。

## 居民对话

- 正常世界入口的向导和老人对话从本机 Steam 安装读取原版英文、头像和字体。独立英文资源回放与原版对齐 20,279 个键。实际 XNB 字体在 749 个输入中对齐了 356,443 个面板绘制记录，644 个文本的宽高和换行也一致。[本机字体布局回放](../original-forest-chat-layout/1.4.5.8/runtime-xnb-layout.log) · [英文资源对照](../original-resident-text/1.4.5.8/REPORT.md)
- 实际打包版用种子 42 的出生点布置测试居民。右键打开向导台词，看到角色名替换，依次点击 Help、Housing、Crafting。将 28 块木材放进材料栏，列表改为包含木材的配方，按 Escape 退出后木材归还。右键打开老人白天台词，点击 Close 退出，F5 保存世界和角色。原版成功读回世界时间 19,820、两名居民和第 4 个快捷栏格的 28 块木材。验收窗口已退出。[布置脚本](ResidentDialogueFixture.lean) · [世界读回](pocket-export-native-readback.json) · [角色读回](resident-dialogue-player-native-readback.json)
- Crafting 沿用经典列表，默认网格待接入。居民对话期间的朝向和移动规则、Happiness 尚需接入。[当前构建](build-resident-dialogue-focus.log) · [全量 Lean 回归](regression-resident-dialogue.log) · [打包签名核验](package-resident-dialogue-focus.log)

## 老人 Curse 与骷髅王

- 老人夜间对话动态显示 Curse，点击后正式 NPC 槽负责头的立即分配、老人下一次更新退场、双手出生与移动。四条普通 Classic 原版轨迹覆盖夜间追击、黎明、玩家死亡和玩家远离。2,160 帧里三个部位的 6,480 个槽位快照一致，也对齐每帧完整 NPC 随机表和抽查的 312 个粒子出生状态。[逐帧对照](../original-forest-old-man-curse/fight-production-compare.log)
- 最终签名包用调整了居民站位的种子 42 副本，实测夜间右键、Curse、召唤消息、头和双手入镜、受击及战斗中 F5。原版读回夜间时间 12,307、向导和角色档。退出后确认验收窗口关闭。[验收副本生成器](SkeletronCurseFixture.lean) · [世界原版读回](skeletron-final-world-native-readback.json) · [角色原版读回](skeletron-final-player-native-readback.json)
- 低血量夹具用铜短剑击败头部，原版读回胜利位。白天城镇检查另用未击败的副本让老人回到地牢入口，保存后原版读回老人住处与旗标。[两条回放源](../original-forest-old-man-curse/ProgressReplay.lean) · [原版读回](skeletron-progress-native-readback.json)
- Boss 掉落、血条和音乐、碎片显示、整屏光照、击败后的地牢与居民流程继续处理。[最终构建](build-skeletron-final.log) · [打包校验](package-skeletron-final.log) · [全量回归](regression-skeletron-final.log)


## 骷髅王胜利掉落

- 正式原版世界的木剑、铜短剑和向导箭命中按原版顺序生成骨尘并结算掉落。32 组生产刺击对齐 1,245 个骨尘出生记录，256 组独立原版掉落对齐 2,731 个物品和完整随机表。[逐项对照](../original-forest-old-man-curse/loot-compare.log)
- 使用同一桌面运行代码和种子 42 夜间副本，在点击时注入一生命的头部，将角色设为 60 生命。用铜短剑击败后拾取 15 瓶治疗药水、1 本骷髅书和钱币，地上的心让角色回到 100 生命。按 F5 保存并退出窗口。预览仍需接入药水使用、骷髅书攻击、碎片绘制、Boss 血条、音乐以及地牢后续。[桌面夹具](SkeletronVictoryProbe.lean) · [原版双档读回](skeletron-loot-native-readback.json)
- Apple Silicon 包通过签名校验，全套 Lean 回归通过。[包校验和](SHA256-skeletron-loot.txt) · [回归](regression-skeletron-loot.log)


## 骷髅王血条和音乐

- 签名 Apple Silicon 包从正常 `--original-world` 入口加载种子 42 夜间场地副本，右键老人并点 Curse，实测血条与头、双手在同一画面，默认原版数字是 `4400/4400`。玩家死亡并复活后确认首领退场且血条已隐藏，随后退出验收窗口。[桌面构建](build-skeletron-presentation.log) · [Lean 回归](regression-skeletron-presentation.log)
- 血条和音乐选择通过私人原版宿主对照。实际读入本机波形库的专属曲目并验证播放推进、停止。包内资源目录只有许可文件。预览仍缺普通场景音乐选择与交叉淡化、Boss 条显示设置和死亡碎片。[血条与音乐对照](../original-forest-old-man-curse/boss-ui-compare.log) · [音频检查](../original-forest-old-man-curse/skeletron-audio-check.log)

## 地牢守卫与战前战后通行

- 种子 42 的小世界副本把世界出生点置于地牢的 `(3502,456)`。从副本生成战前与战后两个文件，内容只有一字节骷髅王胜利旗标的差别。使用普通 `--original-world` 入口，两个窗口依次从解压验证后的签名包启动。[副本生成器](../original-forest-old-man-curse/make_dungeon_pair.py) · [构建](build-dungeon-guardian.log) · [打包](package-dungeon-guardian.log)
- 战前从出生房间向左下行，看到大骷髅头穿越砖块追向角色，随后出现 `0/100` 与 `You were slain...`。战后由相同出生点下行并通过战前死亡位置，继续走到下层平台，生命仍为 `100/100`。当场关闭两个窗口并确认进程退出。此对照使用预设世界胜利旗标。上一版记录了从战斗获得同一旗标及原版读回的过程。
- 原版独立宿主对齐地牢守卫实际刷新、AI 和掉落。战后原版与 Lean 都在同一个生成阶段选中 294 号愤怒骷髅。预览尚缺战后普通敌怪实体、机械师解救、服装商和地牢完整视听。[守卫对照](../original-forest-old-man-curse/guardian-compare.log) · [骷髅王回归](../original-forest-old-man-curse/guardian-skeletron-regression.log)
- 完整 `lake exe lean4terria_test` 通过。解包后以 `codesign --verify --strict --deep` 校验应用并重算 ZIP 的 SHA-256。[Lean 回归](regression-dungeon-guardian.log) · [校验和](SHA256-dungeon-guardian.txt)

## 机械师救援

- 从签名包以 `--original-world` 打开种子 42 私有副本。副本预设了骷髅王胜利旗标，在地牢出生点附近铺平蓝砖走廊。使用普通随机生成与右键交互，一次验收看到了被绑贴图、走动的机械师、原版肖像和感谢对白，另一次完成 F5 导出并确认保存提示。
- 重开导出的副本，确认已获救的机械师仍在世界中。之后确认验收窗口都已退出。原版 1.4.5.8 也读回 `savedMech = true` 和一名无房的 124 号机械师 Amy，住宅锚点为 `(3432, 456)`。原档的向导及测试用老人记录留在副本中。[世界读回](../original-dungeon-mechanic/readback.json) · [详细验收](../original-dungeon-mechanic/REPORT.md)

## 愤怒骷髅

- 战后普通地牢接上六种愤怒骷髅的自然出生、干地行动、碰撞受伤、木剑与铜短剑战斗和普通地牢深度的掉落。F5 保存 247 号共享旗帜条目。签名包用种子 42 测试走廊实测自然刷新和追击、死亡与复活，并导出双档。正式会话的受控对战另证实击杀、拾取和计数从 49 增到 50。[详细验收](angry-bones/REPORT.md) · [正式回放读回](angry-bones/Replay-After-native-read.json)


## 11月18日默认向导制作网格

普通 Crafting 按钮进入原版默认网格，完整配方目录与语言在本机原版资源上构造。6195种物品名称/分类/搜索文本、3603份配方、贴图别名、240刻动画与新客户端次序的1123帧绘制对照通过。1370帧共享时钟原版CIL对照修正了提前递减与背包右键两处接线缺口。正常窗口与签名包实测材料放入/分堆/归还、搜索过滤、分类/滚动、网格关闭再开和F5；原版读回木材总数28。完整Lean回归通过，验收进程均已退出。[完整范围与证据](guide-grid/REPORT.md)

特殊图标等边界仍在开发。此前暗黑施法者包保留在 [原试玩包](Lean4Terria-v3.33.0-dark-caster-preview-macos-arm64.zip)，其已验收范围见 [专项](../original-dark-caster/integration/REPORT.md)。


## 11月18日地牢史莱姆、特殊图标与诅咒骷髅接线

新包已完成普通窗口、签名包实机与原版双档读回，完整Lean回归通过。地牢史莱姆真实动画帧0/34的单位缺口已由GUI发现、动态组合回放和负控定位后修正；受控1HP目标木剑击杀、钥匙拾取、50杀/1旗帜保存经原版确认。[史莱姆](dungeon-slime/REPORT.md)

默认制作网格接上完整特殊图标和三类时钟，12526次原版图标绘制、792帧完整调用链、367680条网格参数通过。正常GUI检查魂、灵气、电线和碎片，签名包复验Soul与Wire，原版读回全部材料数量。真实最小化时世界暂停；自动暂停配置、可变帧时间模式仍待扩大。[网格和时钟](guide-grid/REPORT.md)

包中也包含Codex已完成的诅咒骷髅正常NPC接线和主会话Desktop全白绘制/音效；生产2400刻、818次34更新、四阶段完整随机状态、160接触、380武器帧和72原版Update→Draw组合通过。其独立GUI验收仍待下一轮；装备免疫来源和完整蓝尘生命周期仍有边界。[生产报告](../original-cursed-skull/production/REPORT.md)
