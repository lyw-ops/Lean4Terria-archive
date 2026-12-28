# 桶与海绵：接入前的接口草稿

桶与海绵已接入正式入口。现行回放见 [Session 重跑](integrated/replay-session.sh)，接线以 `Lean4Terria/OriginalSession.lean` 和 `Lean4Terria/OriginalDesktop.lean` 为准。

`Lean4Terria/OriginalLiquidBuckets.lean` 只读取 `OriginalLiquid`、`OriginalItems`、`OriginalItemUse`、`OriginalMining`、
`OriginalPlayerCollision`，`OriginalSession`、`OriginalDesktop`、`OriginalLiquid` 均未改动。下面的代码已经在一份私有副本上编译通过：
`session-check/make_copy.py` 读取当前的 `OriginalSession.lean`，加入这两处改动后写成 `session-check/SessionBuckets.lean`，
再用 `lake build` 编译（`run.sh` 每次都会重做这一步）。差异见 `session-check/session.diff`，共 34 行。

## 1. `OriginalSession.lean`

```lean
import Lean4Terria.OriginalLiquidBuckets   -- 加在 import 列表里

/-- `Player.ItemCheck_UseBuckets` for a held bucket or sponge (`OriginalLiquidBuckets.advance`). The
liquid edit runs during the player update on `itemRandom` (vanilla `SwapRandom("UpdatePlayers")`), then
`commitLiquids` writes it back; `step` still runs `tickFrame` afterwards on the liquid stream. -/
private def State.useBucket (state : State) (selected : Nat) (held : Bool) (target : Option Cell) : State :=
  match state.liquids with
  | none => { state with itemUse := state.itemUse.advance false 0 false }
  | some runtime =>
    let carry : OriginalLiquidBuckets.Carry :=
      { inventory := state.carriedItems, mouse := state.mouseItem
        selected := if state.mouseItem.isSome then 58 else selected }
    let r := OriginalLiquidBuckets.advance runtime state.itemRandom state.itemUse carry
      { held, target, body := state.player.body }
    let state := { state.setCarriedItems (r.carry.inventory.map (·.filter (·.count > 0))) with
      mouseItem := r.carry.mouse.filter (·.count > 0)
      itemUse := r.timing
      itemRandom := r.playerRandom }
    -- GetOrDropItem: Item.RequestNewItem at the player's Center (item box centred there; drops here are 16 x 16)
    let state := match r.overflow with
      | some o =>
        let body := state.player.body
        let position : OriginalCollision.Vector :=
          ⟨body.position.x + single (((body.width / 2 : Nat) : Int) - 8),
           body.position.y + single (((body.height / 2 : Nat) : Int) - 8)⟩
        let velocity : OriginalCollision.Vector := ⟨single o.drawX * 0.1, single o.drawY * 0.1⟩
        { state with worldItems := OriginalItems.spawnStackWithVelocity state.worldItems position velocity o.stack }
      | none => state
    if r.used then state.commitLiquids r.liquids else { state with liquids := some r.liquids }
```

在 `State.useSelected` 取到 `stack` 之后、铜镐分支之前分派：

```lean
  let some stack := state.equipped selected
    | return { state with itemUse := state.itemUse.advance false 0 false }
  if OriginalLiquidBuckets.isBucket stack.item then
    return state.useBucket selected held target
```

要点：

- **液体 Runtime 不换主人。** 桶直接编辑 `state.liquids` 里的那份 Runtime。用过的帧立刻 `commitLiquids`（写回地图、`foregroundEdits`、
  液体掉落），与挖掘和放置走 `adoptTerrain` 的结果一致。`step` 末尾的 `commitLiquids runtime.tickFrame` 不变，`skipCount` 节奏也不变。
- **随机流仍归各自的阶段。** 桶的取帧连锁（例如倒岩浆时 `TileFrame` 杀死植物）和溢出物品的两次速度抽取，都来自
  `state.itemRandom`，即原版 `SwapRandom("UpdatePlayers")`。`advance` 在编辑期间把液体流换出，结束后原样放回（`rng` 与 `draws`
  都恢复），`UpdateLiquid` 的流一次也不会被抽到。40 个对照场景逐帧核对了这两条流的抽取次数。
- **`Carry` 就是原版的 0–57 号格加光标。** `inventory` 是 `carriedItems`（50 个主格加 4 个钱币格、4 个弹药格）。
  `selected = 58` 表示正在使用光标物品，对应 `Player.selectedItem` 在 `Main.mouseItem` 非空时返回 58。数量为 0 的堆叠在写回时滤成
  `none`。原版在下一次 `ItemCheck` 把它变成空气，这个时间差对显示没有影响。
- **`held`** 沿用 `useSelected` 已有的 `held && target.isSome`。`target` 是 `tileTargetX/Y`；`body` 是玩家碰撞体，用于判定
  `IsInTileInteractionRange`（玩家 `tileRangeX` 5、`tileRangeY` 3，加物品的 `tileBoost`）和音效坐标。
- **右键无效。** 原版 `ItemCheck_UseBuckets` 只看 `controlUseItem`（`mouse_right` 场景）。
- **光标物品只在背包打开时留在光标上。** 原版背包关闭时，`Player.Update` 会把 `Main.mouseItem` 放回背包。对照里光标场景都打开了背包
  （`Main.playerInventory = true`）。Session 自己的光标流程保持不变即可。
- **溢出落地（`GetOrDropItem`）** 已经核对了物品种类、数量和两次速度抽取。出生位置按 IL 推出（`RequestNewItem` 以玩家 `Center`
  为物品框中心）；探针没有导出物品坐标，这一点没有逐位核对。

## 2. 音效：`OriginalDesktop` 与 `native/desktop.c`（建议，未改动）

`Result.sound = some { type := 19, style := 1, x, y }` 表示这一帧调用了 `SoundEngine.PlaySound(19, (int)position.X, (int)position.Y, 1)`。
IL 中共有 5 个调用点：取液 IL_03f0，倒岩浆 IL_071d、水 IL_082e、蜂蜜 IL_0940、微光 IL_0a45，参数全部相同。
`LegacySoundPlayer.LoadAll` 把 type 19 映射到 `Sounds/Splash_{style}`，所以桶的音效是 `Splash_1.xnb`。
它在 Steam 的 `Content/Sounds` 里，只读。

建议：

1. `native/desktop.c` 在 `sound_count` 前增加 `bucket_splash_sound`，并写 `sounds[bucket_splash_sound] = load_original_sound("Splash_1");`。
2. Session 在 `State` 里加一个每帧清空的 `bucketSound : Option OriginalLiquidBuckets.Sound`（在 `useBucket` 里写入 `r.sound`）。
   Desktop 在 `scene.step` 之后若它非空，就播放这个声音，做法与现有的 `pickupSound` 一样。

**音调的随机抽取（只在真客户端发生）。** `LegacySoundPlayer.PlaySound` 对 type 19、style 1 会抽一次
`Main.rand.Next(-10, 11)` 作为音调（× 0.01），抽在玩家流上，位置正好在 `PlaySound` 被调用的那一刻：
取液时在结果桶入包之后、液体编辑之前；倒液时在液体编辑之前。以下任一情况会提前返回，不抽：

- `Main.dedServ` 为真，或音频不可用；
- `Main.soundVolume == 0`；
- 声源离 `Main.Camera.Center` 超过 `SoundAttenuationDistance`；
- 上一个 `Splash_1` 实例还在播放，即 `SoundInstanceSplash[1].State != Stopped`。

探针运行在 dedicated 宿主上，从不抽这一次；静音的客户端也一样。所以 `Input.soundStarts` 默认为 `false`，所有对照都在这个条件下逐位一致。
如果正式入口要和开着声音的原版客户端保持玩家流一致，Desktop 需要把「这一帧的 splash 能否开播」（音量非零，并且
`IsSoundPlaying(sounds[bucket_splash_sound])` 为假）作为参数传进 `step`，再填到 `Input.soundStarts`。`advance` 会在原版的位置抽这一次，
并把值记在 `Sound.pitchDraw`。这个分支只按 IL 移植，探针无法实测。

## 3. 不在 `ItemCheck_UseBuckets` 里的相关行为

以下行为不属于本模块，由已有模块负责。对照场景特意避开了它们，或者两边都没有调用：

- 掉在地上的同类桶会互相合并（`UpdateItems`），玩家背包有空位时会把它们捡回（`GrabItems`）；
- 背包关闭时，光标物品会被放回背包；
- 液体相遇后生成黑曜石、蜂蜜块等，由 `OriginalLiquid` 的 `LiquidCheck` 负责。4 组接触场景和 `shimmer_contact` 已经覆盖。
