# Mana refill effects / dust45 稳定接口（release）

[OriginalManaRefillEffects.lean](../../Lean4Terria/OriginalManaRefillEffects.lean)已编译、原版对照和22个编译负控通过。本模块与接口现释放，root拥有Health/Session/Combat/Desktop接线；本专项不改这些文件，也未改HeldItemLight或旧审计证据。

```lean
eligible (input : Input) : Bool
emit (input : Input) (pool : OriginalForestGuideArrow.DustPool)
  (random : UnifiedRandom) : Emitted
-- Emitted.random / pool / particles : Array Particle / sound : Option Nat
Particle.allocation : Particle → OriginalForestGuideArrow.DustParticle
Particle.advance (particle : Particle) (playerVelocity : OriginalCollision.Vector)
  (wet : Bool) (view : OriginalForestGuideArrow.Viewport) : Advanced
-- Advanced.particle / light : Option Light (tile x,y and Float32 r,g,b)
Particle.getAlpha (particle : Particle) (light : UInt32) : UInt32
Particle.draw (particle : Particle) (view : OriginalForestGuideArrow.Viewport)
  (light : UInt32) : Drawing
-- Drawing.particle / sprites : Array OriginalForestChatLayout.Sprite
```

Input字段：restored（本轮真的加过一点蓝）、mana/maximum（该次恢复后）、localPlayer、manaV2（本机默认true）、itemAnimation/reuseDelay（UpdateManaRegen入口，ItemCheck递减前）、position/width/height。完整门为`localPlayer && restored && mana>=maximum && !(manaV2 && (itemAnimation>0 || reuseDelay>0))`。仅“蓝已满”不足以触发。普通Session可从前后数值变化导出restored；特殊数值路径应传真正原版恢复事件。

## 接线顺序与RNG所有权

1. 在Player.updateBuffs/updateLifeRegen后、移动/GrabItems/接触前的UpdateManaRegen位置计算数值恢复。
2. **禁止同时跑Health.skip5与emit**：emit独占全部5次Next(20,26)和真实NewDust45创建抽数。建议root把Health数值恢复与效果请求分开，或加明确的“不消费回满特效RNG”参数，不回填RNG。
3. 给emit真实共享pool：此前manaHeat/其它早期效果已占的槽必须可见。保存Emitted.pool/random，将新particles加入独立存储。后续NPC/投射物与物品效果也必须看到这些占位。
4. World Dust阶段按slot升序advance；传本刻完整Player.Update之后的本地玩家velocity与wet。保存Advanced.particle；inactive释放槽。light是Lighting.AddLight请求，场景传播由root处理。
5. DrawDust顺序按slot升序；传真实tile light（UInt32为RGBA，非FNA小端）。保存Drawing.particle：离屏会active=false。下一次构建共享pool时只occupy active粒子的allocation。

可将两个Session入口统一为“数值恢复不抽特效 → emit”。headless给enabled=false的pool，emit自然保留5次尺度抽取且零分配；client给真实共享pool。不需要保留另一套skip5，也不要把isUsingItem谎设true当作关闭效果抽数的开关。

每次先`Next(20,26)*0.1`作为scale，再调用pool.create；满池、屏外或NewDust哨兵仍各抽一次scale，因此符合门控的headless路径仍有5次。成功粒子type45/alpha255/noLight=true/noGravity=true、velocity*=0.5、color0/fadeIn0/shader无。noLight是Particle类型的路径不变量，没有扩共享DustParticle结构；不要把allocation单独送旧通用advance丢掉该语义。

Particle.advance依次移动自身velocity、0.94阻尼、scale+.002、按此时scale*.1产生light强度、noLight额外缩小（scale<1再缩一次）、随本地玩家velocity移动（wet时*.5）、公共X阻尼/rotation/缩小/noGravity尾。无额外RNG。仅用于本emit生成且未任意改字段的45。

GetAlpha45将opacity改成(opacity+3)/4；本路径alpha255仍保留四分之三RGB、输出alpha0。Draw使用真实Dust atlas1000×120、8×8 frame、origin4×4、position−camera，不加4；**须用premultiplied blend**。默认color0只有一层，返回FNA规范化Sprite，不再重复缩放。裁剪为4×4粒子rect与(cameraX−1000,cameraY−1050,width+2000,height+2100)严格相交，camera先向0转int再减1000/1050。

sound=some25为原版播放请求，eligible即返回（不依分配成功与否）；原版调用已观察，实际音频后端/Pitch和空间播放未验证。

## 已验证与边界

最终默认[原版输入](refill-w7q1sdii/native.json)，[replay.sh](replay.sh)重编当前模块后：853真实完整UpdateManaRegen阶段、229个45出生、1590连续Dust更新、1837活粒子/GetAlpha观察、1590实际Lighting请求；135真实Main.DrawDust调用/81 FNA sprites、裁剪/active写回/全部16字段与完整RNG不变通过。[最终结果](final-replay.log) · [22个编译负控](mutation-results.json)

64场景含16组本地/ManaV2/动画/reuse门控、未满/已满/未恢复、disabled headless、满池/末槽/混占/5档池压力及6个视口边界。3条240阶段的静止/移动/湿身轨迹，每40阶段仅以声明输入扣一点蓝，全部数值、RNG与粒子连续携带，不回填原版before/after。

覆盖的是无窗口原版**client分支**（gameMenu=false/dedServ=false、真实NewDust/UpdateDust），不是GUI验收或整屏像素对照。共享池birth混占已验，整个多类型Dust联合Update/全局密度传播未验；初始dCount=0、maxDustToDraw=6000、ChildSafety.Disabled=true。本路径之外的任意45、fadeIn/customData/shader/fullBright、特殊模式、装备/增益下的数值ManaRegen仍不作完成声明。GetAlpha/Draw使用声明场景光(96,128,192,255)，不代表完整Lighting传播已验证。

原安装/原始世界前后哈希不变，见[integrity-summary](integrity-summary.json)；固定源码/证据见[source-sha256](source-sha256.json)。Root最终生产接线、联合回归、GUI和打包仍需另验。
