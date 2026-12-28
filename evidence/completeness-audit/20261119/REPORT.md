# 全游戏完整度审计 — 2026-11-19

结论：**当前还不是完整的桌面原版复刻。** 源码同时提供一个有较多首领/道具的旧紧凑地图 campaign，以及一条真实 `.wld/.plr` 的 `OriginalDesktop → OriginalSession → OriginalCombat` 路线。后者目前是森林/地牢/骷髅王与有限工具动作的高精度子集。旧 campaign 的同名首领和原版贴图、物品/配方数据齐全，均不能填补这条实际运行路线中的缺口。

本次只读审计冻结234份源码/文档（约5.7MB），形成28项 requirement→实现→证据→状态及106个源码行号。`REQUIREMENTS.json` 每条证据都有原始路径、行号、原文、文件SHA与本目录的冻结副本；不报告任意“完成百分比”。没有构建共享target、整套build、GUI、Git或网络操作，也没有穷举6196物品。

## 实际入口与证据等级

- `Main.lean:982` 只有显式 `--original-world FILE` 进入 OriginalDesktop。无参路径 `Main.lean:992` 使用旧 GameState world chooser；`WorldSlots.lean:15` 保存world.json，`:103` 调用旧newGame。`World.lean:430` 的宽度512、`:493` 自定义噪声、固定地形布置不是原版WorldGen。原版模式 `OriginalDesktop.lean:2343` 必须读取已有world，`:2348`可读取已有player，`:2490`没有原版新建入口。
- 原版Boss不能由README列表推定。旧 `Game.lean:447/:518/:563` 有Golem/Wall/Plantera等独立状态；原版 `OriginalCombat.lean:38` 的封闭Actor并集没有这些分支，`:93` Projectile仅stab/GuideArrow/gravestone。已有独立AI模块可以作为后续转译材料，不能算完成了自然召唤、真实地图碰撞、共享槽/RNG/伤害/掉落/存档/绘制。
- 已只读检查本轮12条客户端结果：`receipts/client12/results.json` 全exit0，共1952ticks；11条UI共991ticks也全exit0。12条receipt的226个bindings与本审计冻结源码相符、无差异，executable SHA为6ebca987c16e824daa753101da7954ec17beaa239107333380397dfe85847f65。**这证明该绑定二进制通过这些限定输入，不证明首夜、120HP后Time、装备、全部武器/首领或最终画面。** 本审计没有重新运行回放。原路径、hash和逐项核查在receipt-review.json。
- 这组原版捕获声明非GPU SDL窗口、一次性managed资源/Camera、recording audio替身、未跑完整GPU DrawDust；不能称完整原版桌面启动/物理声音/截图验收。此前最后真实签名包GUI/F5/原版读回仍是handoff所记旧held-light-candles-preview，不能把新源码build直接等同已验收包（HANDOFF.md:410–414，历史状态必须结合新receipt读）。

## 要求矩阵

以下path:line均以`source/`冻结副本为准；完整现状、依赖、关闭条件和106条证据见JSON。状态描述的是原版世界链，不取消旧campaign中的工作价值。

| ID | 要求 | 当前状态 | 权威源码位置 |
| --- | --- | --- | --- |
| R01 | 统一原版启动/选择入口 | 交付分叉 | Main.lean:981；Main.lean:992 |
| R02 | 原版世界生成 | 原版链未接 | Lean4Terria/World.lean:430；Lean4Terria/World.lean:493 |
| R03 | 原版世界解码 | 部分已接 | Lean4Terria/OriginalWorld.lean:8；Lean4Terria/OriginalWorld.lean:635 |
| R04 | 装备/配饰/染色/前缀 | 原版链未接 | Lean4Terria/OriginalPlayerFile.lean:27；Lean4Terria/OriginalPlayerFile.lean:170 |
| R05 | 玩家属性/Buff/移动 | 部分已接 | Lean4Terria/OriginalSession.lean:1135；Lean4Terria/OriginalSession.lean:1380 |
| R06 | 通用物品动作 | 动作大量缺失 | Lean4Terria/OriginalItemStats.lean:58；Lean4Terria/OriginalStarterMelee.lean:132 |
| R07 | 玩家与敌方投射物 | 大范围未接 | Lean4Terria/OriginalCombat.lean:93；Lean4Terria/OriginalCombat.lean:966 |
| R08 | 时间/天气/居民事件 | 显式范围边界 | Lean4Terria/OriginalForestClock.lean:436；Lean4Terria/OriginalForestClock.lean:441 |
| R09 | 首夜/洞穴/群落敌怪 | 显式范围边界 | Lean4Terria/OriginalForestSpawn.lean:838；Lean4Terria/OriginalForestSpawn.lean:842 |
| R10 | 普通进度/事件flags | 显式范围边界 | Lean4Terria/OriginalForest.lean:168；Lean4Terria/OriginalForestSpawn.lean:944 |
| R11 | 完整首领进度 | 大范围未接 | Lean4Terria/OriginalCombat.lean:38；Lean4Terria/OriginalCombat.lean:53 |
| R12 | 工具/地块/物体操作 | 部分已接 | Lean4Terria/OriginalSession.lean:842；Lean4Terria/OriginalMining.lean:101 |
| R13 | 液体整链 | 部分已接 | Lean4Terria/OriginalLiquid.lean:13；Lean4Terria/OriginalSession.lean:492 |
| R14 | 持续世界地块模拟 | 大范围未接 | Lean4Terria/OriginalSession.lean:1530；Lean4Terria/OriginalSession.lean:1641 |
| R15 | 电路与机关 | 原版链未接 | Lean4Terria/OriginalSession.lean:100；Lean4Terria/OriginalSession.lean:1530 |
| R16 | 配方/合成/容器 | 部分已接 | Lean4Terria/OriginalRecipeCatalog.lean:9；Lean4Terria/OriginalRecipeCraft.lean:73 |
| R17 | 逐项拾取事件 | 限定回放已验 | Lean4Terria/OriginalItems.lean:335；Lean4Terria/OriginalSession.lean:675 |
| R18 | 居民/住房/商店 | 大范围未接 | Lean4Terria/OriginalForestGuide.lean:29；Lean4Terria/OriginalCombat.lean:350 |
| R19 | 钓鱼/渔夫/匣子 | 原版链未接 | Lean4Terria/OriginalForestSpawn.lean:823；Lean4Terria/OriginalForestGuide.lean:29 |
| R20 | 传播光照 | 存在近似 | Lean4Terria/OriginalDesktop.lean:1027；Lean4Terria/OriginalDesktop.lean:1518 |
| R21 | 角色/全局层序/特效 | 部分已接 | Lean4Terria/OriginalDesktop.lean:1188；Lean4Terria/OriginalDesktop.lean:1215 |
| R22 | 完整UI/地图 | 部分已接 | Lean4Terria/OriginalDesktop.lean:73；Lean4Terria/OriginalDesktop.lean:157 |
| R23 | 音效/音乐调用所有者 | 部分已接 | Lean4Terria/OriginalSession.lean:704；Lean4Terria/OriginalDesktop.lean:105 |
| R24 | 正常保存生命周期 | 仅复制导出 | Lean4Terria/OriginalDesktop.lean:2064；Lean4Terria/OriginalDesktop.lean:2265 |
| R25 | 全进度存档字段 | 大范围未接 | Lean4Terria/OriginalWorld.lean:835；Lean4Terria/OriginalSession.lean:536 |
| R26 | 分层整体验收 | 仅限定证据 | HANDOFF.md:410；HANDOFF.md:412 |
| R27 | 目标模式边界 | 目标边界 | README.md:3；docs/roadmap.md:3 |
| R28 | 共享CombatText | 模块有、caller未接 | Lean4Terria/OriginalCombatText.lean:1；Lean4Terria/OriginalSession.lean:699 |

## 十个实质缺口与依赖

这是关闭“完整游戏”目标的工作包，不是十个小补丁。依赖表示联合验收前置；资源调查、模块实现可并行。每包都需要从真实入口独立推进，不以fixture中每帧回填原版状态代替。

| 优先 | 工作包 | 依赖 | 最小关闭标准 |
| ---: | --- | --- | --- |
| 1 / G01 | 普通世界时钟、天气与真实事件入口（R08） | 无 | 120HP、普通雨/风、一天一夜及arrival概率首次命中不再进入永久Time边界。 |
| 2 / G02 | 森林首夜、洞穴与群落NPC完整调用链（R09,R10） | G01 | 自然出生→统一slot Actor→AI/碰撞/接触/掉落/死亡/音尘/绘制；不能只删unsupported。 |
| 3 / G03 | 通用物品动作、工具和玩家投射物（R06,R07,R12） | G02,G04 | 普通取得的升级镐、远程/魔法武器、药水和召唤物真正可用；metadata/图标不算动作。 |
| 4 / G04 | 装备、前缀、Buff与玩家属性/动作（R04,R05） | 无 | 真实armor/accessory状态经Reset/UpdateEquips导出hurt/伤害/移动属性与外观，并可保存。 |
| 5 / G05 | 真实世界生成与持续地块模拟（R02,R13,R14,R15） | G03 | 原版尺寸/种子世界创建，生长/掉落块/传播/机械/结构级联与液体剩余边界有真实owner。 |
| 6 / G06 | 实际原版世界完整Classic首领与进度链（R11,R25） | G01,G02,G03,G04,G05 | 正常召唤/遭遇和条件进入所有阶段直至终局；沿共享槽/RNG/真实地图运行，不借旧GameState通过。 |
| 7 / G07 | 基本居民迁入、住房、商店与活动（R18,R19） | G01,G02,G04 | 商人等已保存NPC不再savedNpc占位；可真实判房/入住/交易/救援/任务钓鱼。 |
| 8 / G08 | 统一正常原版入口和可重复持久化（R01,R03,R24,R25） | G04,G05,G06,G07 | 无参app的世界/角色/新建/继续游戏进入同一原版链；正常重复保存、退出与原版重开完整状态。 |
| 9 / G09 | 原版光照传播、渲染层序与完整UI/地图（R20,R21,R22,R23） | G02,G03,G04 | 替换lightAt深度灰度；共享lightmap、玩家pose/装备、全局NPC/粒子层序、探索地图和必要菜单可验。 |
| 10 / G10 | 覆盖登记与当前打包实玩闭环（R26,R27） | G01,G02,G03,G04,G05,G06,G07,G08,G09 | 逐域/逐family登记数据、动作、接线、方法/整链/GUI/存档证据；全游戏旅程验收，不能把1952刻等同整体完成。 |

## 可直接分工的确定触发点

**Time：** `OriginalForestClock.lean:441` 遇lifeMax≥120或slimeRainTime>0即.weather；`:445–446` 砂暴随机首次命中、`:466`旅行商人及`:468`无家居民分支也退出。`OriginalForest.lean:284`原下雨世界直接.weather。`:280`已有timeBoundary后继续推进clock，但不再推进该Time随机/事件模型。不能表述为“整个世界时钟停了”，也不能忽略其对后续全流/自然事件的影响。普通玩家第一次生命水晶即是重要跨界输入，不应把无120HP的子集当普通全程。

**首夜与群落：** `OriginalForestSpawn.lean:838`先friendly、`:839`先Dungeon，之后`:842`任何非友好非Dungeon夜间候选都unsupported。最小例子是普通森林夜间实际spawn attempt，不是所有地牢夜间都失败。`:880` cavern、`:975` beach以及多处水域/沙漠/邪恶/丛林分支也有边界。`OriginalForest.lean:168–175`把hardMode/rain/bloodMoon/downedGoblins等交给`:946–949`整体拒绝。仅删边界会产生未拥有的NPC类型；需同步Actor→AI→接触/命中→掉落/死亡→音尘→绘制和持久进度。

**装备与动作：** `OriginalPlayerFile.lean:170`跳过armor/dye字节，结构`:27`没有可编辑装备状态；保存保留旧字节不等于装备有效。`OriginalPlayerLiquidHealth.lean:60`没有防御/装备属性所有者，`OriginalCombat.contact`默认defense0且Session没有提供装备计算结果。`OriginalStarterMelee.lean:132`只映射3507/24，`OriginalSession.lean:842/:848`只处理铜镐/斧；未匹配动作在`:879–880`无声返回idle。能够显示/存储/合成某itemID不是能使用它。

**住房/商店：** `OriginalForestGuide.lean:29–32`只导入Guide/OldMan/Mechanic；其他saved NPC在`OriginalCombat.lean:350–360`保留槽位并标boundary，而不是完整居民。`OriginalDesktop.lean:904–906`住房按钮固定Guide.NoHome；`:925`其它交谈按钮不做事。实际居民迁入/商店/住房/钓鱼入口要补原版链，不能用旧campaign演示抵消。

**光照与可见完成度：** `OriginalDesktop.lean:1027–1032`将墙固定136、地下按深度灰度最低78；`:1518–1522`明确承认这不是原版传播。当前精确lightEngine请求对照是输入层证据，不能升级成LightingEngine传播/取样颜色正确。角色`:1188`walking以tick/4选帧，`:1215`工具角度硬编码；NPC`:1883`起按类型分组绘制。旧Map或新buff/cursor精确子层也不是完整PlayerRenderer/UI全链。

**存档与正常交付：** 原版模式F5仅在显式export路径下写副本（OriginalDesktop.lean:2265–2276）；`OriginalSaveCopy.lean:15–25`硬链接保护已有文件，所以再次同路径导出会拒绝；关闭窗口`:2065`直接退出循环。这是保护原存档的复制工作流，不是正常可反复Save&Exit/自动保存游戏。World.SaveProgress（OriginalWorld.lean:835）只有有限clock/weather/quest/resident/Skeletron/Mechanic/banner进度；后续Boss/Hardmode/worldgen要有对应writer，而不是继续保留原字节不更新。

## 已完成部分应保留的正向信用

- 真正RLE原世界读取/保留未改段、箱子/标牌/玩家背包和个人银行、AES玩家文件复制写入已有实质实现。目标版本是326/1.4.5.8，拒绝别的版本不自动算目标缺陷。
- 液体不是纯贴图：OriginalLiquid实际载入settling、运行队列/水接触和部分对象级联，Session每帧tickFrame已接。剩余明确边界在Core的panic/active replacement、Objects多格级联、Plants/Piles/Tree等，应该继续补，不应重写为“完全没有液体”。
- 3603配方/34组/站点继承查询、实际消耗/前缀、容器转移和库存排序等已有广范围数据/规则。它们不能自动证明产物动作、完整装备统计或每种环境原版条件。
- 近期选择状态/SceneMetrics时钟、蜡烛放置/破坏音尘、逐次拾取、满蓝/热度、普通ground dust、鼠标指针等已正式接线并有对应限定原版receipt。此审计不否定这些通过，也不把它们扩大成全游戏。
- 新OriginalCombatText模块在本次快照中已存在但caller仍skip2；其代理正在实现，Root后续接线属于下一绑定版本。满100槽零抽样是已知真实边界，不能因为普通空池通过而忽略。

## 顺手核实的API顺序与工作区漂移

`ORDER_AUDIT.md`保留fresh desktop CIL/guard。准确顺序是ResetEffects→UpdateEquips→gemCount达到10时TurnToAir(type0/stack0)→GrabItems。给定typed-zero4346，原版先锁存prevent再清理，因此cleanup后重新derive与原方法不等价。尚未发现普通4346玩法会把typed-zero留到下一UpdateEquips，不能称已复现自然玩家bug，也不能证明绝对不可达。Root已据此修先锁存，旧12pass属于修前绑定；新pass需另列。

审计进行时只有OriginalSession与OriginalCombatText相对234份快照发生变化，见workspace-drift.json。所有核心完整度结论都标明冻结源证据；Root的锁存修复不应继续算当前未修，CombatText WIP也不预先判通过。本目录不改handoff/正式源/旧release，不覆盖对方工作。

## 后续完成规则

每个feature/family至少登记四层：原版数据/规则可用、模块已实现、正式caller拥有状态与顺序、独立原版与当前实际包验收。正常游玩链应覆盖新建/加载→装备与合成→首夜/洞穴/群落→首领和进度→世界变化→保存退出/读回，并持续记录每个首次边界。全游戏目标继续active；本审计交付或任一局部包通过均不是停止条件。不要开6196物品海量矩阵来代替家族/调用链覆盖，也不要用旧报告声称代替当前源/二进制绑定。
