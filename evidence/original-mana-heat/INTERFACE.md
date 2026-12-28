# Mana heat 接口（第一阶段）

`Lean4Terria/OriginalManaHeat.lean` 已编译，410刻真实desktop方法对照及四个编译负对照通过。

```lean
structure State where
  heat : Float32 := 0
  latestBonus : Float32 := 0
  latestDuration : Float32 := 0

State.apply : State → Float32 → Float32 → Applied
-- Applied.state / Applied.buffTime : Option Int
State.updateEffects : State → Int → State
State.visualsWithoutAllocation : State → UnifiedRandom → (localPlayer := true) → UnifiedRandom
```

正式调用次序：

1. Player.Update最开始，使用**上一刻保存的**heat运行visuals。不要再额外运行旧initialManaHeatPending的skip2。初始heat0会自然消费两次失败样本；heat1完全跳过。
2. ResetEffects/UpdateBuffs阶段，用396在本次UpdateBuffs**入口**的剩余时间调用`updateEffects`。它内部先减1才算比例。当前timer=120→heat=1+.2×119/120。最后timer=1→heat=1。
3. 当前普通ManaStar184拾取位置调用`apply .2 2`；写回其state，再将非none buffTime按正常AddBuff(396,ticks,false)处理。不要即时重算heat。原版即使bonus或seconds0也写latest字段，只是不加Buff；刷新时latestDuration可能比保留下来的现有Buff时间短，比例可以超过1。

`updateEffects`自己不修改Health的Buff数组；由现有Buff阶段保持时间与压缩。传零代表396缺失或已无时间。396过期后原版单独UpdateBuffs仍留下type396,time0，完整Player更新的清理阶段再删；本模块只要求入口time正确。

归档角色只保存Buff类型/时间，不保存最新bonus/duration；新Player默认三个字段为0。首次UpdateBuffs若有396但latestDuration0，原版会把duration置1，bonus仍0，故heat1。不要从保存的时间猜测bonus=.2。

`visualsWithoutAllocation`只适用于NewDust返回sentinel的明确路径。真实客户端使用下面的`State.visuals`。

证据：`heat-e492nwm5/native.json`、`replay.log`、`mutation-results.json`。真实Player.Update CIL仅抽取0x0746..0x0904未改其指令；ResetEffects/UpdateBuffs/TryApplyManaHeat使用原版完整方法。输入在四场景首刻设定，此后自持Lean热度、timer和完整RNG，逐刻四阶段核对，不回喂原版输出。

## 已完成的客户端接口

```lean
State.visuals : State → UnifiedRandom → DustPool → Vector → Nat → Nat → (localPlayer := true) → Visuals
-- Visuals.pool / random / particles (本阶段新生成的267，包括克隆)
Particle.allocation : Particle → DustParticle
Particle.advance : Particle → Vector → Viewport → (density := 0) → Advanced
-- Advanced.particle / emittedLight (position, (r,g,b))
Particle.draw : Particle → Viewport → Drawn
-- Drawn.particle / sprites
```

新粒子独立保存为`Array OriginalManaHeat.Particle`。构造共享DustPool时，把它们与现有活dust一起占位，可用`pool.occupy (manaDust.filter active |>.map Particle.allocation)`；NPC和投射物后续创建也必须看到这些槽。新粒子不能送旧普通DustParticle.advance：267有fadeIn、Player引用位移、专属阻尼与双绘制。世界Dust阶段传本刻玩家`position−oldPosition`；每个粒子先移动velocity，再加玩家位移，0.98阻尼、渐入/渐出及公共尾按原版顺序执行。低占用的当前生产路径density=0已验证；更广Dust密度/其它类型共同更新的全局计数应另做阶段验证。

`emittedLight`为原版Lighting.AddLight的请求位置与线性RGB，已核对2,624次实际调用；场景传播仍由调用者负责。它的强度使用267专属分支加scale0.02后的值，早于公共fade分支。

DrawDust按实际slot升序画。`Particle.draw`使用1000×120的原版Dust atlas、frame8×8、origin4×4，destination=`position−camera`，**没有+4**。GetAlpha267返回自己的RGB且alpha0；蓝/白源粒子的GetColor叠层与基础层相同，所以返回两个相同sprite。必须用原版预乘alpha混合语义；普通非预乘alpha会让alpha0发光消失。

可见性判定使用particle的4×4整数rect与`(cameraX−1000,cameraY−1050,width+2000,height+2100)`相交；越界不仅不画，还将active=false。务必保存Drawn.particle的写回，并在下一共享池分配中释放该槽。

已完成：`heat-a4guwv6f/native.json`（434个热度阶段更新，含24刻死亡；564客户端阶段、2748活粒子观察、2624发光请求、90次DrawDust/108 FNA sprites），`heat-2oou_74g/native.json`（24刻末槽5999成功分配，19次活粒子观察）；对应`*-final.log`及`pressure-replay.log`。13个编译负对照见`mutations-final.log`。

死亡：early visuals先运行，然后真正的UpdateDead把heat设1并清396；latestBonus和latestDuration保留。当前API可在dead分支使用`state.updateEffects 0`。原版真实UpdateDead动态样本已核对，见death-after-star场景。

范围：普通单人、本地玩家、ChildSafety.Disabled=true、此路径产生的267蓝/白双粒子、无shader。其它任意267初始字段、全类型Dust池联合更新、完整场景光传播、多人/特殊种子未扩大。本专项不改共享Session/Combat/Desktop，不构建GUI或发布包。
