# 最小caller顺序（提案，未写生产）

以下行号对应reviewed-source-sha256.json与source/快照；root后续编辑会移动行号。

## Health → Player

Health.advanceMana保留当前返回类型和默认行为，仅追加可选`consumeRefillScaleRolls : Bool := true`，将原309行门改为`consumeRefillScaleRolls && full && !isUsingItem`。现有独立调用不变；统一Session入口显式传false，特效随机流全归emit。已编译的私有候选见Health.candidate.lean、Candidate.lean，最小diff为Health.proposal.patch。

替换Session 1346–1348的拟议代码：

```lean
let manaBefore := health.statMana
let entryAnimation : Int := state.itemUse.itemAnimation
let entryReuse : Int := 0 -- 当前Session不存储reuseDelay；只承诺现有reuseDelay=0范围
let (health, rng) := health.advanceMana
  (body.isConsideredStandingStill || body.hasGrapple) manaBuff rng
  (isUsingItem := entryAnimation > 0 || entryReuse > 0)
  (consumeRefillScaleRolls := false)
let emitted := OriginalManaRefillEffects.emit {
  restored := health.statMana > manaBefore
  mana := health.statMana, maximum := health.statManaMax
  itemAnimation := entryAnimation, reuseDelay := entryReuse
  position := body.position, width := body.width, height := body.height }
  { state.combat.dustPool viewport with enabled := viewport.isSome } rng.stream
let state := { state with
  health, itemRandom := emitted.random, healthEvents := regenEvent.toArray
  manaRefillSound := emitted.sound.isSome
  combat := { state.combat with
    manaRefillDust := state.combat.manaRefillDust ++ emitted.particles } }
```

`restored`只比较这一次数值恢复的前后；不能比较完整Player tick前后，否则后面的GrabItems拾法力星也会误触发。门控取1346处的动作状态，已经包含dropItemCheck和SelectedItemState.Update改动，尚未执行1396处ItemCheck；不能用tick入口、鼠标held或ItemCheck后的动画。itemAnimation=1仍应阻止特效。reuseDelay当前不存在于Timing/Session；不拿itemTime、throwDelayUse替代。未来支持时传真reuseDelay。

建议State增加`manaRefillSound : Bool := false`并在stepWith 1418–1424处清false；不能在Combat.advanceNpcs 737处清除Player刚生成的声音。Desktop每次Scene.step后、2078附近消费该标志一次，暂停/仅draw不能重放声音。

## Pool / 持久保存

Combat.State 126–127附近新增`manaRefillDust : Array OriginalManaRefillEffects.Particle := #[]`。

Combat.State.dustPool 454–457追加occupy `(state.manaRefillDust.filter (·.active) |>.map (·.allocation))`。该中心函数被接触、近战、NPC、投射物以及早期ManaHeat/手持发光复用，改这里即可让它们看到45。不要每个caller各自造空池。

当前State没有持久DustPool字段，且重建density固定0：持久保存particles后从它们重建occupancy即可保留当前接口的pool语义，不必额外引入第二份池状态。在同一阶段串多个emitter时，要么直接传emitted.pool，要么先把颗粒保存到state再重建；不能只保存random、丢掉新颗粒。非零dCount的持久演化仍另列边界。

headless给enabled=false，依旧执行emit：符合门控时正好5次scale，零分配。不要保留旧skip5再调用，也不要把isUsingItem谎设true当作关闭旧抽数的开关。

## World Dust

在Session 1486–1494附近给45单独advance/filter分支：

```lean
let next := p.advance state.player.body.velocity state.playerLiquid.wet view
```

传的是当前Player.Update结束后的**velocity**，不是267使用的位置差；湿身的*.5由helper处理。按slot升序保存next.particle并释放inactive，不可送guideDust普通advance（其noLight/45缩小/跟随语义不同）。所有数组都保存后再由dustPool重建占位。保持headless无client存活粒子。

`Advanced.light`必须保存为请求或交实际Lighting接收器。目前267的emittedLight也未被该caller消费，Desktop.lightAt仍是深度近似。若本轮不实现光照传播，至少保留45请求并在验收写“未传播”，不要把只画粒子写成已接Lighting.AddLight。当前Items数值更新写在Dust数组计算之后（1493），与原版Items→Dust的全局顺序不能据此等价；当前Items无45创建副作用时不改变本helper，但联合粒子阶段需另验。

## Draw与声音

Scene.prepareManaDust 1433–1442可复用现有`manaDraws : Array (Nat × Array Sprite)`：保留267循环，追加45循环，将p.draw的粒子写回manaRefillDust，将(dust.slot,sprites)追加同一缓存；drawGuideDust 1467–1473已经把缓存与guideDust按slot排序，沿用即可，不需要再分组末尾画45。

45的light输入取`(int)((double)position.X+4)/16`和Y同式（整数除法向0），调用当前lightAt时明确仍为近似。不能传267自色或强制白光。使用drawSprites的premultiplied batch（OriginalDesktopDialogue 35–42）；helper已算source/origin/相机，不重复变换。必须保存Drawing.particle.active：helper在原版4×4大范围裁剪外会失活，下次池分配释放该槽，不是只少画一帧。camera先转int再减边界，helper已处理。

**原版声音25不是项目FFI槽25。** 真实LegacySoundPlayer.PlaySound case25使用SoundMaxMana，LoadAll绑定`Sounds/MaxMana`，UpdateManaRegen传(-1,-1,style1,volume1,pitch0)，是无位置衰减请求。native/desktop.c当前25号枚举为underworld_magic_cast_sound；不能`sound 25`直接透传。最小做法在C enum末尾追加命名`mana_refill_sound`，load_original_sound("MaxMana")，Lean定义对应项目槽再消费State.manaRefillSound。保持既有槽编号，root统一分配（不要与另一项新音效冲突）。这只需新增映射，不在Main.rand再抽数；case25和公共尾没有随机抽样。实际播放/重叠和设备音量仍需GUI/音频验收。
