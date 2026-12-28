# Terraria 1.4.5.8 愤怒骷髅敲门与开门

[OriginalAngryBones.lean](../../../Lean4Terria/OriginalAngryBones.lean) 与新 [OriginalDoor.lean](../../../Lean4Terria/OriginalDoor.lean) 已实现完整三格 type 10 门的敲门计时、左右打开、阻挡失败、锁门拒绝及六格地形修改。只修改这两个 Lean 文件和本私有目录；共享 Combat/Session/Desktop、总交接和打包由主会话负责。[接口与调用顺序](INTERFACE.md)

## 原版方法与采样

直接执行本机 1.4.5.8 原版程序的物理副本。原版 NPC.NewNPC、UpdateWorld_NPCs、UpdateNPC、AI_003_Fighters、移动碰撞、FindFrame、CheckActive、WorldGen.OpenDoor、KillTile、TileFrame 和随机发生器均保留实际实现。Cecil 只插入输入/输出观察；没有用 C# 重写门或 AI 逻辑。宿主借用既有 Mono 私有进程，禁止写私有 run 以外的位置，并禁止读取实际 Terraria 存档与 Steam 安装路径；程序集及运行依赖先复制。[捕获脚本](capture.py) · [观察器](Patch.cs) · [安全执行](safeio.py)

原版输入世界与安装程序 SHA-256 在采集前后相同：[NPC/开门完整性](native-6mo_syit/input-integrity.json)、[客户端敲门完整性](knocks-hkb27qa8/input-integrity.json)。世界副本中的 arena 是明确的受控夹具，未改真实玩家世界。原版自然 1200 刻轨迹另见生产段，没有用 arena 替代它。

桌面和服务端程序集内十个相关方法经 Cecil 解析泛型类型/方法引用后，方法体逐条一致，包含 AI_003、OpenDoor、KillTile、三项 KillTile 效果方法、CheckTileBreakability、IsLockedDoor 的两个重载及 get_genRand。[方法体比较](desktop-server-cil.log) · [比较程序](CompareMethods.cs)。直接读出的桌面 [OpenDoor CIL](il/WorldGen.OpenDoor.il) 和 [KillTile CIL](il/WorldGen.KillTile.il) 留在本目录；AI_003 源 CIL 位于上层 il 目录。

## 独立动态结果

| 原版样本 | 结果与比较范围 |
| --- | --- |
| [78 例直接 OpenDoor](native-6mo_syit/native.json) | 66 成功，10 被阻挡/锁住，2 损坏门明确边界。三种点击行、左右方向、closed frameX 的三个变体、样式 0/1/5/10/11/12/13/18/35/36/37/53。门后三行检查还覆盖虚化但 active 的固体；它仍阻挡开门。 |
| 同文件 24 段、4,320 次连续 NPC 更新 | 六种 netID，各有左右、成功/阻挡，每段 180 刻；47 次敲门、12 次成功打开、72 格修改。所有段从声明的 NewNPC 锚点、朝向/target 和 seed=30100+段号初始化，持续使用 Lean 自身敌怪、随机状态和修改后的 Grid，不把逐帧原版输出写回运行时。 |
| [162 例真正客户端 KillTile(fail=true)](knocks-hkb27qa8/native.json) | 样式 0–53，每种三行。dedServ=false、gameMenu=false、地图设置关闭，无 GPU/音频设备；实际 KillTile 和 SoundEngine 原方法执行。159 例非锁门都请求 Dig 0，dustAmount=3，三次 MakeTileDust 均返回无粒子的 slot 6000，没有进入 NewDust。样式11的三例由不可破坏守卫提前返回，既无声音也无造尘尝试。门帧与 tile 语义不变；Main.rand 全表/游标不变。get_genRand 在本版本直接返回 Main.rand，也分别读回同一完整状态。 |

[最终严格回放](replay-final.log) 全部通过。[Replay.lean](Replay.lean) 按 Float32 位比较位置、速度、旧位置/速度、方向/目标矩形、碰撞和台阶标志、四项 AI、生命与计时、动画/特效标志；逐帧比较入槽、AI 前后及出槽完整随机表/游标。每次修改立即作用于本 NPC 的碰撞与回放后续状态。对每帧检查邻域全部格的类型、形状、actuation、液体、墙、paint 和门 frame；本夹具 paint/墙/液体为零。声音请求比对 type、XY、style、volume=1、pitch=0；原有 Skeleton 声音保留独立入口。

NPC 连续测试采用 dedServ=true，与原正式会话探针一致，因此不把“没有 Dig 请求”误认为桌面规则；客户端的 162 例另外核对 Dig 和锁门静音。捕获了实际调用返回值和效果观察，没有把编译失败当成动态结论。初始采集对后续场景的朝向覆写槽号不正确，已更正为实际受保护槽号并完整复采；最终数据使用 native-6mo_syit。

## 关键分支与本轮检出的遗漏

- 每个 grounded door 分支先 ai2++、ai3=0；达到60后，vx=-0.5*direction，ai1 先加5再加6，夹到10，ai2=0。先失败敲门，再尝试方向指定的 OpenDoor，不能自行换边。失败将 ai3=60；该分支跳过普通跳跃/扑向玩家逻辑。
- 一次成功开门后第68刻的原版回放检出了旧 ai1=10 残留。已按 AI_003 IL_dc1d，在前向 grounded 且无跳跃障碍时清 ai1/ai2；离地时也清除。
- 客户端补测检出了锁门不能发 Dig；已按 CheckTileBreakability 的提前返回修正。
- 开门采用原版样式列换算和 2×3 frame，复制铰链每一行的 paint/不可见/全亮 coating，保留各目标格的墙、线路、液体、actuator 和形状。后几项属于源 CIL 转写，当前动态夹具没有非零 coating/线路组合。

## 负对照

[八个错误实现](mutation-results.json) 均先成功编译，再被同一套完整原版数据拒绝，并在最终版本重新完整执行：[最终日志](mutations-final.log)、[脚本](mutations.py)。覆盖59刻提前敲门、少加6、失败不设ai3=60、无障碍仍保留门计时、检查相反 swing、样式列72误写54、遗漏地块发布、锁门错误发声。遗漏发布的首个变异体曾因类型推断无法编译，未计为检出；改为保留类型的空切片后编译成功并被实际地块差异检出。

原有六组 NewNPC 默认值、自然斜坡/台阶场景 2,642 次及六种变体台阶场景 960 次，共3,602次旧连续更新也用本轮模块重跑通过。[回归](earlier-ai-regression.log)

## 正式 Session 与实际范围

主会话已接每槽即时 Grid 更新和 Session 地形持久化。原本第737刻明确停在 closed-door interaction 的**同一份**正常场景，已从 startArchive 经 State.step 完整通过1200刻，没有删门、改轨迹或筛选 NPC：937次被绑机械师更新、5650次占用槽核对、玩家/生成/NPC/时钟四阶段全随机表与游标一致。[原始轨迹生产回放](../../forest-desktop-integration/mechanic-hurt/door-session-native.log)

主会话随后复采并核对了210格最终门邻域，原版与 Session 的类型、形状、actuation、墙、paint、液体和门帧一致；日志明确是 **0 格打开的门**，因此这条自然轨迹验证门前交互与原场景保持一致，未统计是否累计到60刻触发敲击，不能单独作为敲击失败或成功开门后生产写回的证明。[210格核对](../../forest-desktop-integration/mechanic-hurt/door-terrain-native.log)。

本目录另外用真实 `OriginalSession.start` / `State.step` 跑左右两个受控场景，各60刻。初始 terrain 按独立原版 arena 输入构造，森林生成和液体运行器未启用，不把它称为 startArchive 的完整自然会话。每刻比较 NPC 状态、NPC随机表/游标和实际 Session 地形，第60刻六格打开门及其原版帧均已写回：[120刻正例](session-writeback.log)、[生产 State.step 验证器](SessionWriteback.lean)。只在私有副本把 Session 地形持久化改为空数组，成功编译后同一测试在开门时检出地块差异：[第九个负控](session-mutation-results.json)、[日志](session-mutation.log)。未修改共享 Session 源文件。

按主会话后续要求，另以真实 post-Skeletron 种子42世界副本构造干燥平地通道，由原版 `WorldFile.SaveWorld` 实际保存，再用全新原版进程重载。推荐完整生产输入为 [Seed42-Dungeon-Flat-Door.wld](production/Seed42-Dungeon-Flat-Door.wld)，玩家 tile `(3310,600)`，现有 `--scripted-door 3299,600`，31号像素出生锚点 `(52776,9600)`；实际门在 x3300、y597..599，地面y600。没有预设AI计时或打开状态，原版第76刻真正打开，180刻结束仍有六格type11：[输入参数和哈希](production/fixture.json)、[原版保存/重载日志](prepare-production-v2.log)、[完整NPC记录](production/verify-99f6ywgj/native.json)、[保存源完整性](production/save-bdu9tqnm/input-integrity.json)、[重载完整性](production/verify-99f6ywgj/input-integrity.json)。主会话将用它跑全 startArchive/State.step、四阶段随机流与最终门地形；这项结果不能由本目录的受控120刻代替。

初次按 `--scripted-door 3300,600` 的公式出生，NPC右边缘已与关闭门重叠1像素，原版直接穿过去，计时清零而没有开门。这一失败保留为 production/verify-qdnvctys，不作为开门通过。最终输入把出生点左移一格，先正常走近，再累计60刻；不使用改AI计时的方法绕过等待。最新生产输入和旧诊断世界的区别见 [production/README.md](production/README.md)。

最后观察到的主会话状态：新世界完整180刻会话在第77刻因尚未实现的 `Old Slime` 自然生成停止，不计作180刻完整通过。[实际边界](../../forest-desktop-integration/mechanic-hurt/flat-door-180-native.log)。主会话另行完整回放76刻的自然阶段：39次被绑机械师更新、191次占用槽核对，285格最终门邻域及六格type11/帧一致，玩家/生成/NPC/时钟四随机表和游标精确通过。[成功开门的完整76刻生产证据](../../forest-desktop-integration/mechanic-hurt/flat-door-76-native.log)。该新76刻场景与原始自然1200刻已通过的证据保持独立，没有筛掉原版输出或跳过刷新，也没有为这次成功开门而删门或修改原1200刻轨迹。

## 边界

当前支持上下都是 full-solid 普通锚点、空 swing 空间的完整三格 type10门及普通阻挡/锁门。其它锚点明确返回边界。实际 IsADripTile 元数据为373/374/375/461/709，另按已存在的原版 tileCut 表识别植物：[元数据采集](tables-2_eabzw6/native.json)。高门388、可剪植物/挂件/滴落物占据 swing、损坏门的连锁拆除和物品掉落、世界边缘返回明确边界。门的额外锚点破坏、门旁其它 frame-important 对象连锁、液体/特殊种子/多人/墓地玩家分支尚未验证。

失败敲门原版还调用 SquareTileFrame(x,y,true)，成功后对4×4邻域 TileFrame(reset=false)。完整门自身的 frame 已精确对照；普通砖石的 frameNumber 不在当前 OriginalWorld.Tile 中。采集实际记录了这些砖石 frame 改变，回放比较其语义但不把缓存 frame 当作已精确复现。主会话负责既有相邻帧缓存失效；不能据此报告全部邻接对象取帧已覆盖。

客户端采集核对的是 SoundEngine 请求参数，音频设备未加载，未核对可用音频设备下的 LegacySoundPlayer 随机变体选择和实际空间化。当前根线程沿用 Dig_0 / Door_Opened 映射；本报告不把这个后端映射说成原版随机音效或声像已精确复现。没有打开GUI，也没有提交、推送或写全局记忆。

## 复跑

```sh
p=.lake/original-angry-bones/door
bash "$p/replay.sh"
python3 -B -I "$p/mutations.py" "$p/native-6mo_syit/native.json" "$p/knocks-hkb27qa8/native.json"
python3 -B -I "$p/capture.py"
python3 -B -I "$p/capture_knocks.py"
LEAN_PATH="$p/lean-build" lean --run "$p/SessionWriteback.lean" "$p/native-6mo_syit/native.json"
python3 -B -I "$p/mutate_session.py" "$p/native-6mo_syit/native.json"
python3 -B -I "$p/prepare_production.py"
```

采集各自创建新的私有目录，使用新路径传给 replay.sh 即可。客户端敲门首次在缺失客户端地图对象时停止，后在夹具关闭地图设置后完整执行；已有 result.bin 被只读解析以完成断言，不重复运行原版。回放和变异体只编译到本目录，依赖 olean 为只读链接。[最终源码与证据哈希](source-sha256.json)
