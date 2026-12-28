# 1.4.5.8 镇民受敌怪伤害与机械师死亡收尾

已完成 `OriginalTownCombat`、`OriginalDungeonMechanic` 与 `OriginalForestGuide` 兼容重构的专项验证，并修复救援当刻死亡的 Combat Wrench 前缀遗漏。接管时场景9已实际掉出4818，但制作目录没有它的前缀池，原实现直接返回无前缀、不消费对应随机流，因而少了两次抽取。现在按真实前缀池、概率与原版物品结果执行。[实现](../../../../Lean4Terria/OriginalTownCombat.lean) · [接口](INTERFACE.md)

本专项只修改拥有的 TownCombat 实现、原 HurtProbe/私有验证文件；没有改共享 Combat/Session/Desktop、全局记忆或网络配置。此前 Claude 服务地区拒绝后，由本地工具继续读原版和验证，没有调整VPN或代理。完整应用、Gore生命周期和GUI仍由根线程负责。

## 前缀不是补抽两个数

直接调用本机桌面1.4.5.8原版物品方法，在私有程序集副本中执行真实 `Item.SetDefaults`、`GetRollablePrefixes`、`Item.Prefix(-1)`。原版Combat Wrench 4818的顺序为：

```text
36,37,38,53,54,55,39,40,56,41,57,59,60,61
```

原版逐一接受这14项的显式前缀，均不发生属性舍入后的拒绝。自然生成先有1/4机会无前缀，否则均匀选池中一项；39/40/41/56再以1/3保留，其余结果无前缀。故每个普通项为3/56、四个低概率项各1/56、无前缀总计11/28。该分支在 TownCombat 内实现，其他物品委托现有制作目录，不修改目录或借用别的物品掉落。[原版捕获](../HurtProbe.cs) · [Lean实现](../../../../Lean4Terria/OriginalTownCombat.lean)

[新原版数据](../combat-prefix-l8vokg5h/native.json) 对4818与对照物品55各跑4000个种子（另一份独立采集 [ldj7kqv9](../combat-prefix-ldj7kqv9/native.json) 的8000个结果也全部一致），逐例比较前缀与紧随其后的原版 Next()；每物品另有128份完整前后随机表/游标，全部一致，共8000个结果、256组完整状态。池顺序也直接核对，并未只从频率反推。每物品的4000例结果：无前缀1568；普通项分别212–216；低概率39/40/41/56分别77/66/71/78，与相同原版输入逐例一致。[PrefixReplay](PrefixReplay.lean) · [结果与完整频数](prefix-replay.log)

场景9的实际掉落现为4818、prefix54，物品数量、位置、速度与后续完整RNG均匹配，证明前缀值与流程都已接上。

## Town 原版动态范围

[新完整捕获](../combat-town-qc68d76z/native.json) 执行17段原版真实NPC阶段（前14段与 [上一份捕获](../combat-town-fz2xaqck/native.json) 数据逐项相同，只有JIT内联造成的调用点文字不同；新增32、34重叠与295/−13围攻三段，使暗影法师和诅咒骷髅也实际命中），每段仅在开始设一次种子。已救机械师场景先从type123的救援更新开始；其他场景为Guide22。敌怪在各自真实共享槽连续更新，不手写其AI。每刻清空dust/gore/item/projectile效果池作为声明的采样夹具，记录本刻实际产生的效果。[采集程序](../HurtProbe.cs) · [观察器](../CombatPatch.cs) · [运行器](../combat_capture.py)

[连续验证](TownReplay.lean) / [通过日志](replay.log)：

| 已核对 | 数量 |
| --- | ---: |
| 原版居民更新 | 3891，17场景 |
| 实际NPC接触命中 | 24 |
| 实际恢复1生命 | 21 |
| 机械师死亡 | 5，其中2次在救援当刻 |
| 纯模块Hardcore墓碑 | 2 |
| 本刻血尘 / Gore出生 / 物品出生 | 397 / 25 / 3 |
| 同一死亡再经主路径的活Gore池（`goreContext`） | 5 |
| 免疫阻挡的接触 / 免疫到期同刻命中 | 223 / 5 |
| Guide死亡明确边界 | 1 |

实际命中者：31、294、32暗影法师、33水球、34诅咒骷髅、71地牢史莱姆、−14、295，覆盖当前6种地牢敌怪（31、294、32、33、34、71）；296与−13在场景中运行但未实际命中，不计入。**更正**：上一版把救援当刻的命中者一律记为31（验证器写死），场景2救援当刻实际是32暗影法师，“32未命中”的说法有误；现按攻击槽读取真实类型。Classic已救124恢复+1，Guide22恢复+6；对照还覆盖两侧、连续围攻、死亡后的同刻移动、接触顺序、恐慌AI随机数、救援保留的恢复与免疫、掉落与Hardcore墓碑。

严格比较生命、friendlyRegen、immune[255]、active、速度与方向、panic、血尘各字段、Gore出生位置/速度、物品ID/数量/前缀/位置/速度、墓碑类型/中心/速度/owner、原版墓碑文本，以及每个UpdateCollision入口的完整RNG。暗影法师生成的水球可占低号NPC槽（如槽0）先于居民更新并先产生本刻尘粒，回放按原版第一颗血尘的槽位预占粒子池，不改变模块。每次死亡另以 `goreContext := some (grid, 空池)` 重跑，经 `OriginalGore.Pool.spawn` 的Gore出生位置/速度与随机表同样一致。死亡后继续用正式 `OriginalForestGuide.finishUpdate` 核对最终位置、速度、旧状态、动画与碰撞。墓碑最初出现3像素差异是验证器混淆了NewProjectile中心请求和已创建投射物左上角；补采真实width/height后按半尺寸换算，模块请求接口没有改变。

**连续范围有边界**：救援首刻从原始输入和声明种子完整运行。后续Town AI（机械师投掷扳手等）尚未转写，阶段验证在CheckLifeRegen入口使用原版的AI后位置/速度/方向、邻槽、入阶段随机状态；生命、恢复计数和免疫持续携带Lean上一刻结果并先与原版核对，然后才进入恢复/受伤逻辑。不能把这3891次阶段验证称为整个Town AI或完整自然Session全部由Lean独立推进。效果池每刻重置，也不是粒子/墓碑全生命周期证明。根线程已在主路径加入 `OriginalGore`（`Pool.advance`、绘制）；本专项只验证Gore出生（spawn）与随机流，未验证 `Gore.Update` 后续帧。

## 负对照与旧回归

[九个变异体](mutation-results.json) 都先成功编译，再被17场景与前缀原版数据拒绝：[日志](mutations.log)、[脚本](mutations.py)。分别改错机械师+6、Guide+1、忽略免疫、遗漏panic随机数、遗漏4818前缀、调换前缀池顺序、遗漏低概率项抽取、死亡后不移动、遗漏Hardcore墓碑。前缀值、频率路径、随机状态和死亡移动都有独立检测。

验证器另保留参数/旧接口负控：旧救援在15个场景首刻中错13个（另两例满血且当刻未受伤，旧救援恰好相同）；机械师恢复误设+6在3377次比较中错3365次，Guide误设+1在308次中错299次；取消免疫增加223次命中；停在死亡原地错3/3，去掉Hardcore墓碑错2/2。未把编译失败计作检出。

使用当前三个模块重跑旧123与Guide原版数据，全部通过：[回归日志](regressions.log)、[脚本](regressions.sh)。

- 123原有45例受伤更新，含36非致死接触与1例致死，比较270血尘和完整RNG；另外17例死亡、7例救援，含3次救援当刻被命中。
- 123原有四条连续数据共4771次更新，含一条致死记录，恢复/命中/RNG均匹配。
- Guide/老人原有534个连续世界帧、1068次居民更新、4308次居民随机抽取，每帧下一批55个随机样本一致。该旧回放沿用其明确记录的其他NPC抽取边界。

## 并行修改说明

本轮恢复时发现本目录与 `OriginalTownCombat.lean` 已有另一执行者的成果（前缀修复、墓碑中心换算、变异体、上面的旧报告），根线程也已加入 `goreContext`/`OriginalGore`。这些修改全部保留，没有回退。本轮只：补3个原版场景并重采；把回放改为按攻击槽读救援当刻命中者、预占低槽NPC尘粒、加活Gore池复核；恢复 `PrefixReplay` 的池顺序与128组完整随机表检查（曾被本轮的简化版短暂覆盖）；在新数据上重跑回放、前缀、回归和9个变异体。

## 范围与完整性

原版桌面程序在无GPU、私有.NET宿主中执行。只插入随机和阶段观察；资源加载、广播及成就呈现沿用原验证器的跳过方式，CombatText使用固定字体尺寸，不把客户端实际字形布局或声音后端计入本专项。NPC命中、Strike、HitEffect、checkDead、NPCLoot和前缀方法保留原版。实际Terraria存档读取被沙箱拒绝，写入限制在采集run。安装程序和世界源文件前后哈希一致：[Town完整性](../combat-town-qc68d76z/input-integrity.json)、[上一份Town](../combat-town-fz2xaqck/input-integrity.json)、[Prefix完整性](../combat-prefix-l8vokg5h/input-integrity.json)。

共享调用接口保持兼容。Guide22死亡仍因未实现NPCLuck和Guide特殊掉落而返回边界；OldMan37仍跳过NPC伤害。特殊近战命中盒、居民交谈伙伴panic、其他镇民、特殊种子/多人/运气等没有扩大覆盖。纯模块可验证Hardcore墓碑；Classic角色导入已拒绝非0难度，所以当前应用没有Hardcore入口，不宣称UI支持。此次没有GUI、提交或推送。

## 复跑

```sh
p=.lake/original-dungeon-mechanic/npc-hurt/town
bash "$p/town_replay.sh"
bash "$p/prefix_replay.sh"
bash "$p/regressions.sh"
python3 -B -I "$p/mutations.py" "$p/../combat-town-qc68d76z/native.json" "$p/../combat-prefix-l8vokg5h/native.json"
python3 -B -I "$p/../combat_capture.py" town
python3 -B -I "$p/../combat_capture.py" prefix
```

所有编译在私有目录使用只读依赖，新采集创建新run。将新native.json路径传给对应回放即可。[源与证据哈希](source-sha256.json)
