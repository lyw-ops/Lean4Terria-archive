# 手持发光物接口（`Lean4Terria/OriginalHeldItemLight.lean`）

对应原版桌面 1.4.5.8 的 `Player.ItemCheck_EmitHeldItemLight`，以及它之前由 `Player.AnimatePlayerAndGetItemFrame` 设置 `Player.itemLocation` 的两条分支、它生成的尘粒在 `Dust.UpdateDust` 与 `Dust.GetAlpha` 中的分支。模块为叶模块，只依赖 `UnifiedRandom` 与 `OriginalCombat/Dust`，没有改任何共享文件。证据与范围见子任务的最终报告（工具拒绝写入本目录的 REPORT.md，报告正文已交回根会话，可由根会话落盘）；数据、日志与哈希都在本目录，入口是 `replay-baseline.log`、`mutation-results.json`、`integration/results.json`、`evidence-sha256.json`。

方法还有第二个调用者 `TEDisplayDoll.Draw` IL_036e（人体模型手持物品，在绘制阶段调用），不在本接口范围内。

## 类型与函数

```lean
structure Holder where          -- 方法读取的 Player 字段
  position : Vector; width : Nat := 20; height : Nat := 42
  velocity : Vector := ⟨0,0⟩; direction : Int := 1; gravDir : Float32 := 1
  gfxOffY : Float32 := 0; fullRotation : Float32 := 0
  wet pulley happyFunTorchTime : Bool := false
  stealth : Float32 := 1
  itemAnimation : Int := 0     -- 本次 ItemCheck 起手和递减之后的值
  itemLocation : Vector         -- 上一刻留下的 Player.itemLocation
  mountOffset : Vector := ⟨0,0⟩ -- 只验证了零（无坐骑）
  spelunkerTimer : Nat := 0

structure Ambient where         -- TorchColor / BiomeTorchHoldStyle 读取的 Main 静态量
  discoR discoG discoB : Nat; demonTorch : Float32; mouseTextColor : Nat
  worldSurface : Float; underworldLayer : Int; remixWorld : Bool
structure Biome where           -- Player.UsingBiomeTorches 与各 Zone 标志
structure ItemFrame where width height : Nat   -- Item.GetDrawHitbox：物品贴图整幅

coverage : Nat → Coverage      -- untouched / exact / partially / unsupported
locate   : (dedServ : Bool) → (itemType : Nat) → ItemFrame → Holder → (itemAnimationMax : Int) → Vector
emit     : (itemType : Nat) → Holder → Ambient → Biome → DustPool → UnifiedRandom → Emitted
update   : (dedServ) → (itemType) → ItemFrame → Holder → (itemAnimationMax) → Ambient → Biome → DustPool → UnifiedRandom → Emitted
           -- = locate 后 emit；不认识的物品与两个未支持物品原样返回

structure Emitted where
  random : UnifiedRandom; pool : DustPool
  dust : Array DustParticle     -- 本次新建的粒子（0 或 1 个），已含调用点的修改
  light : Option Light          -- Lighting.AddLight(Vector2, r, g, b) 请求；会话目前不消费
  itemLocation : Vector         -- 和平蜡烛把 itemLocation.X 向身体移 4 像素，需写回
  spelunkerTimer : Nat; spelunkerSpot : Option Vector

handlesDust : Nat → Bool        -- emit 可能生成的尘粒类型
advance  : DustParticle → Viewport → Ambient → Advanced   -- UpdateDust 一步：particle / active / light
dustAlpha : DustParticle → (light : UInt32) → UInt32      -- Dust.GetAlpha，RGBA 字
```

## 调用位置（`OriginalSession.State.updatePlayer` / `updateSelectedItem`）

原版顺序（`Player.ItemCheck`，由 `Player.Update` IL_8e4e 的 `ItemCheckWrapped` 每刻无条件调用）：

1. IL_0007 `CCed`（frozen / webbed / stoned）直接返回：**不调用**。
2. IL_02f4 左轮暴击衰减 `Main.rand.Next(3)`（已有 `otherItemRevolverDecay`）。
3. IL_0451..0698 起手门与 `ItemCheck_StartActualUse`。
4. IL_071b..0742 `itemAnimation` 递减；IL_07ce itemTime 递减。
5. IL_0833 `AnimatePlayerAndGetItemFrame` 设置 `itemLocation`。
6. IL_083a..084b 守卫：`!JustDroppedAnItem && IsAllowedToHoldItems`，不成立则跳到 IL_19bf。
7. **IL_0852 `ItemCheck_EmitHeldItemLight(inventory[selectedItem])`**。
8. IL_0859 / IL_0860 食物、饮料粒子；IL_087a `ItemCheck_OwnerOnlyCode`（放置、挥砍、挖掘的随机数在这之后）。
9. IL_19ee 若 `itemAnimation == 0` 才清 `JustDroppedAnItem`。

接线要点：

- 放在 `updateSelectedItem` 的起手与递减之后，放置、命中等 owner-only 随机数之前。现有会话里蜡烛没有 owner-only 抽数，因此直接接在 `updateSelectedItem` 返回之后即可（私有原型就是这样接的，见下）。实现蜡烛放置时要把它插在递减与放置之间。
- **读取的 `itemAnimation` 是本刻起手并递减之后的值**，即 `updateSelectedItem` 之后的 `state.itemUse.itemAnimation`。15 帧放置动作各刻读到 14…1（界限 7），读到 0 的那一刻回到空闲界限。自动连用时 `ItemCheck_AutoReuseLogic` 在同一次 `ItemCheck` 开头把 1 置 0 再起手，读到的仍是递减后的 14。
- 守卫：死亡不进入；`crowdControlled` 分支不调用；丢物动画期间（会话的 `throwAnimation` 分支，含动画归零的那一刻）不调用，对应 `JustDroppedAnItem`，其写入点只有 `DropSelectedItem`、`PlayDroppedItemAnimation`（置真）和 `ItemCheck` IL_19f8（清零）。`IsAllowedToHoldItems` 由 `ResetEffects` 置真，只有 `Mount.UpdateEffects` 清零，无坐骑时恒真。方法本身没有 `whoAmI == myPlayer` 判断。
- 物品是 `inventory[selectedItem]`，即会话的 effective selected（58 为光标堆），与 `otherItemRevolverDecay` 用的是同一格。
- `selected` 物品 `coverage == .untouched` 时方法不抽数、不改状态，可以跳过调用。

## itemLocation

`locate` 是 `AnimatePlayerAndGetItemFrame` 对所覆盖物品（全部 `holdStyle = 1`、`useStyle = 1`、`useAnimation = 15`，已用原版 `Item.SetDefaults` 核对）的结果：

- 空闲：`ItemCheck_ApplyHoldStyle` 的 hold style 1。窗口客户端 `X = position.X + width·0.5 + (贴图宽·0.5 + 2)·direction`（荧光棒类再减 `2·direction`，洞穴探险荧光棒减 `4·direction`），`Y = position.Y + 24`，倒重力时按 `position.Y + height + (position.Y − Y)` 翻转。`pulley` 时原版不进这条分支，`itemLocation` 保持旧值。
- 动作中：`ItemCheck_ApplyUseStyle` 的 use style 1 三段挥动，偏移由贴图宽高分档。
- 专用服务器（`Main.dedServ`）：空闲 `X = 中心 + 20·direction`；动作中 `ApplyUseStyle` 立即返回，`itemLocation` 保持旧值。

所需输入：

- `ItemFrame` 是 `Item.GetDrawHitbox` 的结果。所覆盖物品都不是食物、没有物品动画，结果是 `Images/Item_<type>` 整幅贴图。桌面用现成的 `OriginalDesktopGuideGrid.textureSize s!"Images/Item_{type}"` 读取；本机安装的尺寸：火把类 14×16，蜡烛 105 / 713 / 148 / 5322 为 12×20，和平蜡烛 3117 为 16×20，荧光棒 282 / 286 / 3112 / 4776 / 5643 为 16×16，洞穴探险荧光棒 3002 为 18×18。`dedServ := true` 时不读。
- 动作中原版用 `lastVisualizedSelectedItem`（动画上次为零时手持的物品）取贴图；同一物品连续使用时与手持物品相同。
- `Holder.itemLocation` 传上一刻的值，`Emitted.itemLocation` 写回。会话目前没有这个字段，需要新增持久字段。旧值只在两种情况下被读到：`pulley`（此时所有已移植分支都不发光不抽数）和专服动作中（没有粒子，只影响光照请求位置）。其他持握方式的物品（剑、镐）由各自的 `ApplyHoldStyle` / `ApplyUseStyle` 分支改写 `itemLocation`，本模块不覆盖。
- 无坐骑、不睡不坐、非展示人偶为边界。`heightOffset`（`HeightOffsetHitboxCenter`）无坐骑、无便携凳时为零。

`itemLocation` 不影响抽数序列，只进入 `NewDust` 的视口判定、粒子位置和光照请求位置。

## 尘粒池与粒子归属

- 池的构造与 ManaHeat、接触伤害相同：`{ state.combat.dustPool viewport with enabled := viewport.isSome }`，随机流为 `state.itemRandom`（UpdatePlayers）。
- `Emitted.dust` 追加到 `state.combat.guideDust`（共享的 `DustParticle` 列表），同一刻后续的创建者经 `dustPool` 看到它占的槽。
- Dust 阶段：`handlesDust typeId` 的粒子用 `OriginalHeldItemLight.advance`，`active = false` 的丢弃。现有分支 `typeId == 172 || typeId == 6 → OriginalDarkCaster.advanceDust` 在这些粒子上与本模块逐位一致（24,633 次交叉核对），可以保留；其余类型（59..65、66、75、135、156、158、169、234、242、293..298、307、310）必须走 `advance`，通用 `DustParticle.advance` 对火焰类重力（0.05）和彩虹火把尘粒不对。这些类型在 `UpdateDust` 中不抽随机数，顺序只影响光照请求。
- 绘制（`Main.DrawDust` IL_0a2e 起，本模块只核对了 `GetAlpha`）：取光 `Lighting.GetColor((int)(x+4)/16, (int)(y+4)/16)`，类型 6、15、59..64 改用 `Color.White`（65 不在内），再过 `dustAlpha`；`drawGuideDust` 里 `typeId == 172 || typeId == 6` 的判断可换成 `handlesDust`。彩虹火把尘粒 66 的 `dust.color` 非零，原版还有一遍 `Dust.GetColor` 叠层，未移植。`DrawDust` 会把屏幕外扩 (1000, 1050) 之外的粒子置为不活动；`GetAlpha` 结果恰为黑色时也会，这些类型的 alpha 不是 255，不会触发。这两条只读了 IL，没有对这些类型做原版对照。
- 尘粒光照（`Advanced.light`）与手持光照（`Emitted.light`）是原版 `Lighting.AddLight` 的请求，场景传播由调用者决定。

## 无窗口宿主（`viewport = none`）

`enabled := false`，`Dust.NewDust` 返回哨兵：不抽创建用的随机数、不生成粒子。方法仍抽 `Next(bound)`，抽中后仍抽 `Next(3)`。水蜡烛 / 和平蜡烛每刻 1 次或 2 次抽数，暗影蜡烛与荧光棒不抽。`locate` 传 `dedServ := true`。原有回放驱动不需要改。

## Ambient 与 Biome

蜡烛与普通火把在没有解锁生物群系火把时用默认值 `{}` 即可。需要注意：

- 生物群系火把会换尘粒类型，进而改变窗口客户端的抽数（类型 156、234、66 没有 `NewDust` 末尾的 `Next(-10, 6)`）。条件是 `unlockedBiomeTorches && builderAccStatus[11] == 0` 且手持物品为 8。
- `discoR/G/B`、`demonTorch`、`mouseTextColor` 只影响颜色（彩虹火把尘粒颜色与光照、恶魔火把和微光火把的光照），不影响抽数。会话没有这些量的时间演化，需要时另行移植。

## 私有接线原型（证据，不是生产改动）

`integration.py` 在本目录内复制 `OriginalSession.lean`，加三处改动后重新编译链接，并用未改动的 `.lake/client-caller-integration/Replay.lean` 零容差回放：

```lean
private def State.emitHeldItemLight (state : State) (selected : Nat)
    (viewport : Option OriginalForestGuideArrow.Viewport) : State :=
  let item := ((state.equipped selected).map (·.item.toNat)).getD 0
  let body := state.player.body
  let holder : OriginalHeldItemLight.Holder := {
    position := body.position, width := body.width, height := body.height, velocity := body.velocity
    direction := state.player.direction, wet := state.playerLiquid.wet
    itemAnimation := state.itemUse.itemAnimation, itemLocation := body.position }
  let holder := { holder with
    itemLocation := OriginalHeldItemLight.locate viewport.isNone item ⟨0, 0⟩ holder state.itemUse.itemAnimationMax }
  let pool := { state.combat.dustPool viewport with enabled := viewport.isSome }
  let out := OriginalHeldItemLight.emit item holder {} {} pool state.itemRandom
  { state with
    itemRandom := out.random
    combat := { state.combat with guideDust := state.combat.guideDust ++ out.dust } }
```

调用点在 `updatePlayer` 最后一个 `else` 分支里 `updateSelectedItem`（及 `lastItemUseAttemptSuccess`）之后：`used.emitHeldItemLight selected viewport`。原型没有持久化 `itemLocation`、没有传贴图尺寸和 `gravDir`、`gfxOffY`：这些量不改变抽数，无窗口回放无法区分，正式接线时需要补齐。原型也没有 `pulley` 和 `stealth` 的来源（会话目前没有滑轮与隐身）；这两项会改变抽数（`pulley` 时整个分支不执行，`stealth < 1` 时不抽），出现对应玩法时必须传入。结果在 `integration/results.json`：接线后 `b_peace_water`（187 刻）、`f_surface`（94 刻）、`h_torch_surface`（527 刻，含火把 8 与蜡烛 105）零容差通过，既有 9 个场景不变；不接线的对照在第 8 / 27 / 7 刻失败；三个调用点错误（提到左轮衰减之前、无窗口宿主用有窗口的池、每刻调用两次）都被拒绝。`h_torch_dungeon` 前 344 刻一致，第 345 刻生产会话停在既有未支持边界 `Spawner::SpawnAnNPC IL_43c1: dungeon book check`。
