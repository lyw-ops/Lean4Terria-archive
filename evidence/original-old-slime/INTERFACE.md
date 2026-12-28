# NPC685 Old Shaking Chest 接线

实现：[OriginalOldSlime.lean](../../Lean4Terria/OriginalOldSlime.lean)。这是 `BoundTownSlimeOld`，友善的老旧摇摇箱；解锁后的长者史莱姆是679，不能混用。

```lean
OriginalOldSlime.spawn (x y : Int) : Enemy
OriginalOldSlime.update world players rng enemy
  (others : Array OriginalTownCombat.Other := #[]) : Except String Step
Enemy.toCombatNpc : OriginalStarterMelee.Npc
```

- `spawn` 接原版像素出生锚点，左上角为 `(x-15,y-28)`。30×28、250生命、10防御、0伤害、0.3击退系数、scale1、npcSlots1。出生不抽随机数。
- Actor保存整个`Enemy`，含`friendlyRegen`；每刻携带上刻输出，不从原版记录恢复。
- 按共享NPC槽顺序调用，传本槽入口的真实NPC随机流，回写`step.rng`。低槽邻居用本刻结果，高槽用尚未更新的状态。
- `toCombatNpc` 为friendly，不能成为玩家近战目标，也不伤害玩家。它不是townNPC；仍占1个NPC计数，消费`step.nearby`，不能因friendly而跳过CheckActive或刷怪计数。
- `others` 必须传真实邻槽。敌对NPC接触尚未实现，模块会明确报边界；不能靠省略邻居掩盖。
- `frameY/frameCounter/rotation`不会走普通史莱姆FindFrame；native单帧texture为32×28。绘制通过下述`npcSprite`，不要套普通Slime几何。

## Spawner与解锁标记

```lean
eligibleAfterRoll (gate : SpawnGate) (roll : Int) : Bool
```

原版`Spawner.SpawnAnNPC` IL_252f–25a1：先判断`NPC.downedBoss3`，然后执行真实`RollLuck(20)`。只有随后才检查waterTile=false、deeperThanRockLayer=true、spawnY<maxTilesY-210、`NPC.unlockedSlimeOldSpawn=false`、`NPC.AnyNPCs(685)=false`。成功SpawnNPC为`(x*16+8,y*16,685,0,0,0,0,0,255)`。`eligibleAfterRoll`只负责RollLuck之后的条件；不能提前因已解锁/水/高度等跳过抽数，也不能替换已有完整Luck实现。[原版CIL](il/Spawner.SpawnAnNPC.il)

**世界头必须读取实际标记**，不能用当前有没有679代替，也不能硬编码false。现有`OriginalWorld.readBackgroundFlags`跳过的`(25+1+3)`字节块包含它：

1. 从该块起点（紧接daily季节两字节与四种pre-hardmode矿石int32之后），先跳18字节。
2. 记录当前绝对offset，读取1个Boolean，即`NPC.unlockedSlimeOldSpawn`。
3. 再跳剩下10字节，然后照旧读取infectedSeed。总长度仍29。

块内index17是Green，**index18是Old**，index19是Purple。原版1.4.5.8 / format326，`SaveWorldFlags` IL_0782–0788写bool；`LoadWorldFlags` IL_0aea–0b08在fileVersion≥261时读取，旧版本默认false。当前Lean读取器只接受当前格式，不需要假装已支持旧版本。

建议由共享世界/存档所有者补：Header.bool、BackgroundFlags.bool+offset、Archive.offset，decode时传递；Session/Spawn保存并传真实值；SaveProgress按解锁进度把对应字节设1，导出保留其余头字段。只更新此进度时不要通过更改Header破坏现有`terrain.header == archive.terrain.header`约束。没有新解锁事件时现有raw header复制会保留输入字节，但这不等于运行时已经读取它。

原版false/true各保存后独立新进程加载成功，[结果](world-flag-results.json)。此特定seed42输入该字段为byte2409，town块起点2391；**不要把2409硬编码**，前面有名字/数组等变长字段。[采集脚本](world_flag_capture.py)

## 已验证的绘制接口

```lean
OriginalOldSlime.npcSprite (enemy : Enemy) (screen : OriginalCollision.Vector)
  (light : OriginalGreenSlime.Color) : NpcSprite
```

返回原版SpriteBatch.Draw实参：

- `source : Int×Int×Int×Int` 为像素矩形 `(0,frameY,32,28)`；普通本体frameY=0。
- `position` 已减相机，`origin=(16,14)`为未缩放的源像素原点。
- `rotation` 为弧度，`scale : Vector`有两个独立分量，`flip`按spriteDirection==1，`color`为GetAlpha后的RGBA；depth固定0。
- 若最终转成Raylib DrawTexturePro，目标尺寸应为`(32*scale.x,28*scale.y)`，原点同样换成`(16*scale.x,14*scale.y)`；不要把二维scale压成一个数，也不要重复减相机。

`Enemy`新增`oldPos : Array Vector`与`oldRot : Array Float32`，均固定10项、出生为0。`update`已在碰撞/FindFrame之后、CheckActive同刻保存新位置与旋转并移位，对应原版TrailingMode7。根线程只需按原约定保存整个`step.enemy`，不额外推进缓存，绘制次数不影响缓存。坐标保存的是世界位置，当前普通单人netOffset=0；非零netOffset仍为边界。

`Main.DrawNPCDirect` type685 IL_f417–f74b读取`oldPos[9]`，只在该值非零且velocity.y==0时按delta计算二维缩放与摇摆旋转；空中保留基础scale/rotation。落地时先调用Utils.Floor，再做2/14像素的16格边缘对齐。这个名为Floor的方法实际使用conv.i4向零截断，负屏幕坐标不能用数学floor替代。[原版Floor](il/Utils.Floor.il)

真实整个DrawNPCDirect执行1352组姿态；另720帧从声明出生输入与种子独立推进UpdateNPC→npcSprite，含完整oldPos/oldRot与RNG比较，全部字段一致。10个成功编译的错误绘制/缓存规则均检出。[最终绘制数据](drawing-all-d0kbc4v_/native.json) · [回放](draw-final-replay.log) · [负对照](draw-mutation-results.json)

这是普通世界本体的绘制实参验证，未做GUI/像素截图、场景光照传播、图鉴/肖像、shimmer或多人平滑。根线程继续负责Desktop接线和正常窗口验收。

## 金钥匙交互边界

`Main.TryFreeingElderSlime`在玩家inventory或**已打开**的Void Bag查327金钥匙，扣1，零堆叠TurnToAir；成功后`NPC.TransformElderSlime`验证type685和未解锁，设置全局标记true，Transform679，并发粒子26/uniqueInfoPiece2；Hover调用另发Sound22/style1。模块未实现这些UI/库存/679TownAI，不可只设置标记或只删掉箱子。[钥匙CIL](il/Main.TryFreeingElderSlime.il) · [Transform CIL](il/NPC.TransformElderSlime.il)

液体、死亡/敌怪伤害、ai0=-999、钥匙解锁/679、非普通绘制分支和整个自然Session仍有明确边界。根线程独占Combat/Session/Desktop/Spawner；本专项未修改这些文件。
