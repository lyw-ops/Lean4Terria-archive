# `Lean4Terria.OriginalBowUse` 接口

本地玩家手持木弓（Wooden Bow，type 39）时的一次 `Player.ItemCheck()`。适用于 Terraria 桌面版 1.4.5.8 Classic，单人模式。只读依赖 `OriginalSelectedItemState`、`OriginalPlayerEquipment`、`OriginalWeaponStats` 和 `OriginalPlayerArrows`（经它也用到 `OriginalTileHitEffects` 的声音上下文）。v2（2026-11-20）加入使用音效的拆分点，见“使用音效（v2）”；v1 接口不变，见 `INTERFACE.v1.md`。证据见 `RELEASE.json`、`REPORT.md`。

## 调用

```lean
itemCheck (bow : Bow) (frame : Frame) (state : State) (random : UnifiedRandom) : Output
```

- **调用时机**：`Player.Update` 的 ItemCheck 位置，`SwapRandom("UpdatePlayers")` 流，在 `ResetEffects` 和装备效果之后。`random` 用本帧玩家流，返回的 `Output.random` 写回。
- **`bow`**：`woodenBow`，即 `Item.base 39`，外加 shoot 1、useStyle 5、不自动连发、有使用音效。带前缀的弓由调用端用 `OriginalWeaponStats` 的前缀结果覆盖 `bow.stats`（伤害、use 时间、shootSpeed、击退）。
- **`state`**：跨帧保存的玩家字段：
  - 计时：`itemAnimation`、`itemAnimationMax`、`itemTime`、`itemTimeMax`、`reuseDelay`；
  - 使用标志：`releaseUseItem`、`pendingItemReuse`、`channel`、`lastItemUseAttemptSuccess`、`attackCD`；
  - 朝向：`direction`、`itemRotation`；
  - `revolverCritChanceBonus`；
  - 背包 0..58，其中 58 是光标槽。
- **`frame`**：本帧输入：
  - `controlUseItem`；`ccd`（frozen、webbed 或 stoned）；
  - 鼠标 `mouseX`/`mouseY`（屏幕像素整数）、`screenPosition`、`screenHeight`；
  - 玩家的 `position`、宽高、`gfxOffY`、`gravDir`；
  - `OriginalWeaponStats.Stats`；
  - 弹药相关标志：魔法箭袋、弹药箱、弹药药水、狩猎、叶绿、80%、75%、archery。
- **`Output`**：
  - `state`、`random`；
  - `startAttempt`：`some ok` 表示本帧尝试开始使用，`ok` 为结果；`some false` 表示被阻止，例如没有弹药；
  - `useSound`：本帧请求了物品使用音效。这次调用总会从客户端的 `SoundStyle._random` 取一个样本；可听时还会从 `Main.rand` 抽音高，见“使用音效（v2）”；
  - `spawn`：类型化的生成请求，内含 `OriginalPlayerArrows.Launch`（中心点、速度、伤害、击退、owner）、`projectileType`、`usedAmmoItemId`、`ammoSlot`；
  - `dryShot`：进入了射击分支但没有取到弹药。
- **生成请求的去向**：调用端在同一帧把 `spawn.launch` 交给 `OriginalPlayerArrows`：`allocate` → `nextKey` → `spawn`（只适用于 type 1）。之后在本帧投射物阶段调用 `OriginalPlayerArrows.step`。端到端链路已用原版逐位验证。

## 原版行为要点（均有原版对照）

- **每帧随机抽取**：除左轮外，每帧都执行 `Main.rand.Next(3)`；为 0 时 `revolverCritChanceBonus -= 2`。空闲帧也抽，处于 CCed 时不抽（提前返回）。
- **开始使用**：条件是 `controlUseItem && releaseUseItem && itemAnimation == 0`。木弓不自动连发，按住不放也不会再射。
  - 被阻止的情形：`HasAmmo` 只扫描槽 0..57，弹药只放在光标槽 58 时会被阻止。
  - 开始后：`itemAnimation = itemAnimationMax = useAnimation`，`reuseDelay = item.reuseDelay`，`attackCD = 0`。
- **计时**：同一帧里先 `itemAnimation--`，再 `releaseUseItem = !controlUseItem`，再 `itemTime--`。当 `itemAnimation > 0` 且 `itemTime == 0` 时射击，射击时 `itemTime = itemTimeMax = useTime`。
- **取弹**：按 `AmmoSlotOrder_Default`，即先弹药栏 50..57，再背包 0..53。取第一格 `ammo == 40` 且 `stack > 0` 的。
  - 速度 = 弓速 + 箭速；魔法箭袋：击退和速度先各乘 1.1，随后才加箭的击退。
  - 伤害 = `GetWeaponDamage(弓) + (int)(箭伤害 × GetWeaponDamageMultiplier(箭))`。
  - archery：速度 < 20 时 ×1.2，上限 20。
  - 最后 `GetWeaponKnockback`。
- **节省弹药**：魔法箭袋 5、弹药箱 5、弹药药水 5、狩猎 10、叶绿 5、80% 5、75% 4。按此顺序各掷一次 `Next(n)`，前面已经省下也照样掷，任一为 0 就不消耗。最后一组堆叠用完时，该格变成空气。
- **发射点**：`RotatedRelativePoint(MountedCenter, false, true)`，按原版的 Single 运算顺序计算，含 `gfxOffY`。
- **朝向**：由 `MouseWorld − 发射点` 的 x 正负决定；为零或 NaN 时朝左。`gravDir = −1` 时鼠标 Y 翻转。
- **速度**：`(float)Math.Sqrt((double)(dx²+dy²))` 后乘缩放；零向量时用 `(direction, 0) × speed`。
- **`itemRotation`**：`atan2(vy·dir, vx·dir)`。

## 范围外

- 坐骑、滑轮、睡觉、坐下、便携凳、`fullRotation ≠ 0`。
- 快捷栏缓冲切换、待处理的背包操作、弹药循环模式 ≠ 0、多人模式。
- 熔火箭袋、锐利倒钩、`noItems`。
- 木箭（40）和烈焰箭（41）以外的弹药。
- **没有原版覆盖的边界**：魔法箭袋对非零基础击退的作用（木弓基础击退为 0），archery 的 20 上限（木弓射速到不了）。

## 使用音效（v2，2026-11-20）

```lean
structure UseSound where typeId := 2; style := 5; position : Vector; pitchOffset : Float32 := 0
useSoundAt (frame : Frame) : UseSound
itemCheckM [Monad m] (bow frame state random) (play : UseSound → UnifiedRandom → m UnifiedRandom) : m Output
playUseSound (context : OriginalTileHitEffects.Context) (sound : UseSound) (random : UnifiedRandom)
  : Except String (Option OriginalStarterMelee.NpcSound × UnifiedRandom)
itemCheck bow frame state random = Id.run (itemCheckM … fun _ r => pure r)   -- 与 v1 逐位相同
```

**拆分点**：`ItemCheck_StartActualUse` IL_013c..0153 调用 `SoundEngine.PlaySound(item.UseSound, Center, item.useSoundPitch, 1f)`。
- 原版位置：`TryStartUse` 成功、`ApplyItemAnimation` 之后，动画与使用时间倒计时、`ItemCheck_Shoot`（弹药节省掷骰）之前。
- 对应的抽取顺序：每帧的 `Next(3)` → 音高 → 弹药掷骰。
- `itemCheckM` 正好在这里调用 `play (useSoundAt frame) random`，并用返回的流继续。
- 会话的声音通道可以是任意 monad，例如带 voice 状态的 `StateT`。

**`playUseSound`**：即 Item_5 的原版通道 `LegacySoundPlayer.PlaySound` type 2 style 5。
- 门控：`dedServ`、音频不支持、`soundVolume == 0`、世界生成中、服务器，以及距离 ≥ `SoundAttenuationDistance`。这些情况返回 `none`，不抽随机数。
- 声像：`clamp(dx / (MaxWorldViewSize.X / 2), −1, 1)`。
- 音量：`clamp(1 − d / 2500) × soundVolume`，位置先截成整数。
- 音高：可听时 `Main.rand.Next(-6, 7) × 0.01`（IL_0730）加 `pitchOffset`，再截到 ±1。
- 新实例会停止上一个 Item_5 实例，这一步不抽随机数。
- 只覆盖 style 5，其他样式会抛出。

**证据**：`.lake.nosync/original-bow-arrow-audio/`。
- 宿主：录音 FNA 克隆，未修改的 Terraria.exe，Mono。
- 语料：arm64 / x86_64 逐字节相同。
- 用例：14 个，覆盖弹药药水、全部节省标志、连射两次、按住、声像打满、远处、音量 0、半音量，以及端到端的箭。
- 负控：6 个使用音效变异全部检出（不播放、音高范围、位置在脚下、声像不截断、音量不乘 `soundVolume`、移到射击之后）。v1 的 23 个负控也在 v2 源码上重跑。
