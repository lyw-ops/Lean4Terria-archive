# Terraria 1.4.5.8 NPC70 / Spike Ball 最终交付

2026-11-18本轮完成并释放[OriginalDungeonSpikeBall.lean](../../Lean4Terria/OriginalDungeonSpikeBall.lean)，稳定API见[INTERFACE](INTERFACE.md)。交付普通单人Classic干地AI20、无地形碰撞移动、真实不可受伤攻击过滤、接触伤害、锚点刷怪检查，以及锁链/底座/球体绘制和rotation写回。强制死亡/掉落、液体及特殊模式保留明确边界。按本轮暂停指令，完成本交接后停工，不进入NPC72。

固定对照为本机桌面1.4.5.8，Terraria.exe SHA-256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。所有原版执行只在物理私有副本，限制写目录并阻止访问实际玩家存档；安装程序集/原始世界的前后哈希记录于每次input-integrity.json，汇总见[evidence-integrity](evidence-integrity.json)。

## 独立验证结果

| 合同 | 证据与范围 |
|---|---|
| AI与更新 | 18个声明输入场景，6300阶段中6221次真实更新，18次初始化、243次方向变化；状态和56项随机表/游标连续携带，不回填原版输出。[最终输入](controlled-bxknj186/native.json) |
| 自然出生 | 97–180刻84次NPC70更新；自身NPC状态连续，其他槽影响下的入口RNG由真实caller提供。[输入](session-3310-600-51c_400i/native.json) |
| NearSpikeBall | 324组正负坐标、active/inactive、严格边缘与截断锚点；RNG不变。[输入](drawing-near-723aau28/native.json) |
| Update→Draw | 1352合成姿态+720独立连续更新/绘制，36710 Sprite×16字段，空间取光及draw.rotation写入下一帧。[输入](drawing-draw-2imc8e7d/native.json) |
| 玩家接触 | 160真实Player.Update_NPCCollision阶段，144次非致死命中、16次拒绝、1841血尘；生命/击退/免疫/44 Buff槽/完整RNG。[输入](combat-contact-kn8n6lbj/native.json) |
| 攻击过滤 | 32近战+32木箭Damage_PVE拒绝阶段，无生命变化/命中特效/掉落/抽数；4个原版正控将dontTakeDamage设false，全部确实造成伤害。[输入](combat-blocked-weapons-xl25efsx/native.json) |
| 负控 | 10个AI/物理、12个生成/绘制、5个接触/攻击变异体均先成功编译再由原版数据拒绝，共27个；无编译失败冒充检出。 |

[replay.sh](replay.sh)从当前源码重编译本模块并运行全部六项正向合同，[最终结果](final-regression.log)。[AI负控](mutation-results.json)已在扩大地形后的最终数据重跑；[生成/绘制负控](extra-mutation-results.json)与[接触/攻击负控](interaction-mutation-results.json)保留各自数据与首个动态差异。

原受控记录y585..605没有覆盖全部轨迹，未继续沿用该范围：重新声明并原版重采到y576..624，核对所有before/afterAI/after hitbox及外一格均在记录中，再重跑6221次与10负控。旧controlled-vhe9lxzo为历史，最终默认controlled-bxknj186。15个seed实际覆盖13个ai3倍率，跨度1.0–2.4，不宣称15值全覆盖。

## 机制细节与绘制caller

原版NPCID常量为SpikeBall=70，不是投射物。SetDefaults34×34经scale1.5为51×51；NewNPC横向用25.5浮点半宽（首版int25错误已被原版第1刻拒绝并修复）。life100、damage32、defense100、KB0、npcSlots0.3；dontTakeDamage/noGravity/noTileCollide均true，friendly=false。TrailingMode=-1、oldPos/oldRot缓存长度10且不更新。

首刻TargetClosest后反向、Y加整数height/2+8，保存ai1/ai2，然后Next15生成倍率；初始直线时长用Float32除法转int，不能固定15。随后严格保留竖向、横向反转/夹限及加速度顺序。Update不运行Tile/SlopeCollision、不加重力、不更新oldVelocity。[AI20 CIL](il/NPC.AI_style20.il)

DrawNPCDirect先按整数中心与锚点计算链角并写NPC.rotation，再按12像素链段、Spike_Base和本体绘制。NPCAddHeight为-4*scale；链/底座不套NPC alpha。末段height可能≤0，保留FNA的带符号规范化quad。720连续帧均有限值严格逐位比较；216个零长链合成姿态产生NaN，只比较NaN类别，不能声称NaN payload/sign逐位一致。字体测量和纹理资源使用探针夹具；SpriteBatch.Draw/PushSprite计算是真实FNA执行，不能把参数对照当整屏像素对照。

**普通caller裁剪已核清**：Main.DrawNPCs按NPC槽倒序，active、合法type、!hide、behindTiles匹配后，只有MustAlwaysDraw或矩形相交才进DrawNPC。NPC70的实际MustAlwaysDraw=false/hide=false/behindTiles=false，运行时表已读取。矩形为`((int)screenX-800,(int)screenY-800,screenWidth+1600,screenHeight+1600)`，与`((int)npcX,(int)npcY,width,height)`严格相交；只看球体、不看锚点/锁链。只在此条件为真时调用draw并保存rotation。普通单人netOffset=0。DrawNPC不另作裁剪。[caller CIL](il/Main.DrawNPCs.il) · [DrawNPC](il/Main.DrawNPC.il) · [真实默认值](drawing-near-723aau28/native.json)

该caller结论来自固定CIL及动态默认表，没有本专项整条DrawNPCs边界矩阵；root负责camera接线及最终桌面验收。

## 攻击、掉落及精确边界

原版攻击入口Player.ItemCheck_MeleeHitNPCs→ProcessHitAgainstNPC和Projectile.Damage_PVE在dontTakeDamage时排除目标，64个阶段的生命、NPC状态、尘、掉落、完整RNG均不变。生产`Enemy.toCombatNpc`保留该bool，复用的近战和木箭过滤合同通过。此处不声称完整Player更新或木箭移动同帧等价。

原版ItemDropDatabase的NPC70-specific规则为空，但完整规则仍有全局项。[动态规则读取](combat-rules-e_2iceon/native.json)。**NPCLoot没有dontTakeDamage总入口保护，不能实现“强制调用也必然无掉落”**：DropItems仍交resolver，DropCommonLifeAndMana可先RollLuck(6)再依血/蓝判断心或法力星。没有动态执行并验证强制NPC70死亡/NPCLoot，也没有提供假空dropLoot；活跃life≤0返回显式错误。BannerID=0及BannerToItem(0)=1614是fallback，不能认作专属旗帜；ExcludedFromDeathTally表值未动态核定。[掉落CIL](il/NPC.NPCLoot.il) · [恢复掉落](il/NPC.NPCLoot_DropCommonLifeAndMana.il)

普通单人Classic、非特殊种子是caller前提；World不携带模式字段，因此不是运行时拒绝承诺。wet前态、移动后实际入液、强制非正生命和非法已初始化倍率明确报错。接触数据均非致死，完整KillMe未在本专项验证；图鉴/肖像、NPC异常状态/Buff着色、shimmer/多人平滑、特殊种子/难度均未覆盖。

## 生产接线、GUI与停止点

本专项没有修改共享Combat/Forest/Session/Desktop。根线程另有真实startArchive/step完整180刻验证，未删出生：38刻123、77刻685、97刻70、100刻-14；143次Bound、104次685、84次70、772占用槽检查、四随机流完整表/游标、285最终地形含6格开门通过。[root-session-180](root-session-180.log)。这与本专项84次caller入口RNG外供的actor合同分开记录。

根线程本轮交接反馈420-job应用已构建，GUI实际看到链/底座/球体和摆动、F5保存并退出。本专项没有独立操作GUI或核验该次存档读回，不将其写作本专项GUI验证。最新全回归、新包、caller camera最终接线及大脑提示词由根线程收口。

[源码/证据哈希清单](source-sha256.json)固定本次交付。模块/API现已release，之后不再改本模块或证据，不提交、不推送、不发布；等待新对话明确分配任务。
