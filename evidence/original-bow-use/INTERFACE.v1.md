# `Lean4Terria.OriginalBowUse` 接口

本地玩家手持木弓（Wooden Bow，type 39）时的一次 `Player.ItemCheck()`。适用于 Terraria 桌面版 1.4.5.8 Classic，单人模式。只读依赖 `OriginalSelectedItemState`、`OriginalPlayerEquipment`、`OriginalWeaponStats` 和 `OriginalPlayerArrows`。证据见 `RELEASE.json`、`REPORT.md`。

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
  - `useSound`：请求物品使用音效。音高抽自 `SoundStyle._random`，不是 `Main.rand`，由声音拥有者处理；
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
