# NPC70 / Spike Ball 稳定接口（2026-11-18 release）

本轮模块与接口已释放，交接后停工；不进入NPC72或其他新项。实现：[OriginalDungeonSpikeBall.lean](../../Lean4Terria/OriginalDungeonSpikeBall.lean)。本机桌面1.4.5.8实际常量为`NPCID.SpikeBall=70`，AI style20。根线程拥有共享Combat/Forest/Session/Desktop及最终GUI、打包。

```lean
spawn (x y : Int) : Enemy
update (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player)
  (rng : OriginalGreenSlime.Rng) (enemy : Enemy) : Except String Step
Enemy.toCombatNpc : OriginalStarterMelee.Npc
Enemy.contactSource : Option (Int × String)
contact enemy playerBody health defense dustPool random
  : Option OriginalAngryBones.ContactHit
nearSpikeBall (tileX tileY : Int) (enemies : Array Enemy) : Bool
draw (enemy : Enemy) (screen : OriginalCollision.Vector)
  (lighting : Int → Int → OriginalGreenSlime.Color) : Drawing
-- Step: enemy / rng / nearby
-- Drawing: enemy / sprites : Array OriginalForestChatLayout.Sprite
```

## NPC更新和攻击排除

Actor保存完整`Enemy`，按真实NPC槽顺序传玩家、入口RNG，保存`Step.enemy/rng`并处理nearby。

- spawn使用NewNPC像素锚点，左上角为`(float(x)-25.5,float(y-51))`。原始34×34经scale1.5成51×51，横向半宽不能用整数25。
- life100、damage32、defense100、knockBackResist0、npcSlots0.3、alpha0、timeLeft937；friendly=false、dontTakeDamage=true、noGravity=true、noTileCollide=true。
- `toCombatNpc`保留这些攻击/物理标志。真实近战和木箭必须在命中与抽数前排除dontTakeDamage，不可通过改friendly替代。64次原版拒绝和4次确实命中的原版正控已通过，见[攻击回放](weapon-replay.log)。这验证NPC命中拒绝合同，不是完整Player/Projectile更新或箭运动对照。
- AI首刻TargetClosest后反向，Y加整数height/2+8后存ai1/ai2；一次Next15生成`1f+roll*.1f`。初始竖直阶段长度用Float32除法再转int，不能硬编码15。后续AI无抽数。
- 无重力、无TileCollision/SlopeCollision、不更新oldVelocity；noTile路径在移动前保存oldPosition/oldDirection。FindFrame不改变frame/rotation，TrailingMode=-1，原始10项缓存保持0。
- 普通单人Classic、非特殊种子是调用者前提：World没有这些模式字段，本模块**不会动态识别并拒绝这些模式**。活跃的非正生命、wet前态、实际移动后WetCollision及已初始化但ai3非正会明确报错。水中易损效果、强制死亡、NPC异常状态未实现。

## NearSpikeBall与玩家接触

Spawner原版地牢分支的Next(3)结果0后检查NearSpikeBall；false才Spawn70。helper比较`(tileX*16-300,tileY*16-300,600,600)`与active AI20的`((int)ai1,(int)ai2,20,20)`，严格Rectangle.Intersects。不是当前运动位置，也不是AnyNPC70；未执行首刻AI的新槽锚点保持0。传全部AI20 Actor，见[324个动态边缘用例](drawing-near-723aau28/native.json)。

`contact`委托普通NPC接触伤害，传真共享dustPool，保留伤害、CombatText抽数、击退、免疫和血尘；不加Cursed随机数。根线程已在dungeonHit分派，不能退回只跳过部分血尘抽数的generic fallback。160个原版Player.Update_NPCCollision用例包含144次非致死命中和16次拒绝，生命/移动/免疫/44 Buff槽/1841血尘/完整RNG通过。完整致死KillMe未在本专项验证。[数据](combat-contact-kn8n6lbj/native.json) · [结果](contact-replay.log)

## 绘制及精确caller裁剪

`draw`按锁链→底座→球体顺序返回FNA规范化Sprite，直接交现有premultiplied drawSprites，不重复缩放或减相机。纹理为Images/Chain 12×12、Images/Spike_Base 16×16、Images/NPC_70 34×34。lighting接受世界tile坐标，各链段/底座/球体分别取光。只有球体应用NPC.GetAlpha，NPCAddHeight为-4*scale。

**只在实际调用draw时保存Drawing.enemy回Actor**。原版DrawNPCDirect在链绘制前把链角写入NPC.rotation，绘制不抽随机数；不能每次Update提前写入，也不能离屏无条件调用draw。

实际普通世界caller是`Main.DrawNPCs(false) → DrawNPC → DrawNPCDirect`：

```text
view = Rectangle((int)screenPosition.X - 800,
                 (int)screenPosition.Y - 800,
                 screenWidth + 1600, screenHeight + 1600)
npcBox = Rectangle((int)npc.position.X, (int)npc.position.Y, width, height)
call draw iff active && !hide && behindTiles == false && view.Intersects(npcBox)
```

本机真实默认值`MustAlwaysDraw[70]=false / hide=false / behindTiles=false`：[动态元数据](drawing-near-723aau28/native.json)。通用caller还检查`0 < type < NPCID.Count`；普通单人netOffset=0，多人时在测试前加netOffset、画后减去。Float→int均向0截断，相交边缘严格，不能用floor或包含等号。锚点与链范围不参与裁剪，**不要用未扩800的屏幕hitbox剔除长链**。原版NPC槽从maxNPCs-1倒序到0；DrawNPC自身不再裁剪。根线程负责camera条件与顺序，本模块不改共享文件。[完整caller CIL](il/Main.DrawNPCs.il) · [DrawNPC CIL](il/Main.DrawNPC.il) · [DrawNPCCheckAlt](il/Main.DrawNPCCheckAlt.il)

上述caller条件是固定原版CIL加运行时默认表核查；本专项没有动态调用整个Main.DrawNPCs的边界矩阵，不能把Direct绘制回放当成该层动态验证。

1352姿态+720帧独立连续Update→Draw共36710 Sprite×16字段通过。720帧普通轨迹均finite；216个合成零长度链姿态在原版有NaN坐标，保留无效quad，比较NaN类别、不比较payload/sign，其余有限字段逐位核对。末段source height可能负数或0，保持Int，不裁为0。[数据](drawing-draw-2imc8e7d/native.json) · [结果](draw-replay.log)

## 掉落边界与最终证据

原版ItemDropDatabase的NPC70专属规则为空，但含全局规则；`NPC.NPCLoot`也没有dontTakeDamage总保护。普通攻击的64拒绝用例均无掉落；**不能据此实现强制NPCLoot为无操作**。强制进入该路径可能执行全局规则、RollLuck与心/法力星；本模块没有dropLoot接口，活跃life≤0明确报边界。BannerID=0，BannerToItem(0)=1614只是通用fallback，不能认作NPC70旗帜；击杀计数排除表未动态核定。[规则读取](combat-rules-e_2iceon/native.json) · [原版NPCLoot](il/NPC.NPCLoot.il) · [恢复掉落CIL](il/NPC.NPCLoot_DropCommonLifeAndMana.il)

- [最终受控输入](controlled-bxknj186/native.json)：18场景6300阶段/6221更新，从声明锚点与seed连续携带自身NPC状态和完整RNG；地形记录已扩到全部轨迹与hitbox外一格，旧vhe9lxzo留档，不再作为默认输入。
- [自然actor合同](session-3310-600-51c_400i/native.json)：84更新独立携带NPC状态，入口RNG由包含其他槽的caller提供，不等同完整Session独立验证。
- [根线程完整180刻生产](root-session-180.log)：另一次真实startArchive/step验证，包含全部出生、四流和6格打开门/285地形；由根线程拥有。
- [重跑脚本](replay.sh)与[最终正向结果](final-regression.log)；27个成功编译并检出的语义负控分列于[AI10](mutation-results.json)、[生成/绘制12](extra-mutation-results.json)、[接触/攻击5](interaction-mutation-results.json)。
- [固定来源与证据哈希](source-sha256.json)；[输入完整性/地形范围](evidence-integrity.json)。

根线程本轮反馈420-job应用已构建，GUI看到链、底座、球体及摆动，F5后退出；本专项未独立操作GUI，也不代替根线程的截图、存档读回或新包验收。图鉴/肖像、Buff着色、shimmer/多人平滑、液体和特殊模式仍未覆盖。交接后停止工作，不提交、推送或发布。
