# 玩家在液体中的浸没判定与运动（原版 1.4.5.8 Classic，无装备）

> 正式会话接入记录。现在由 `OriginalSession.State.step` 调用运动的四个阶段。正式回放用 `./run.sh replay`，结果写到 `session-replay.log`。下文为独立实现时的交付记录。

## 交付

* **实现。** `Lean4Terria/OriginalPlayerWet.lean` 是唯一新增的源码文件，只 import `OriginalPlayerMovement`。复用的现有函数：
  * `prepareDryTick`、`beginOnFoot`；
  * `Body.tileCollision` / `dryCollision` / `slopeDownMovement` / `stepDown` / `stepUp` / `slopingCollision`。
* **其余文件都在 `.lake/original-player-wet/1.4.5.8`：**

  | 路径 | 内容 |
  |---|---|
  | `probe/` | 私有 Mono 宿主（新增操作 84 `SETLIQUID`）、独立 HOME `probe/home`、seed42 只读副本 `probe/source`（sha256 `910d73d8…d75652`）、采集脚本 `capture_wet.py` |
  | `traces/` | 原版逐帧结果：水 `w_*` 7 个，蜂蜜 `h_*` 4 个 |
  | `replay/` | 生成器 `gen_replay.py`、模板 `WetCore.lean`、`LiquidReplay.lean` 及其输出 `.out`、阴性对照 `NegControl` |
  | `build.sh` | 专属构建，见下文 |
  | `run.sh` | 原版采集加 Lean 回放；`./run.sh replay` 只跑回放，约 15 秒 |
  | `coverage.txt` | 分支覆盖统计 |
  | `evidence/` | `m1-captures`、`m2-water`、`final`，各带 `SHA256SUMS` |
  | `iltools/` | IL 阅读工具 |

* **专属构建（`build.sh`）。** 模块编译到 `build/lib/lean`。共享的 `.lake/build` 只读：私有根目录用符号链接引用其中已有的 olean，因为 Lean 按单一根目录解析 `Lean4Terria` 包。回放用这个根目录直接调用工具链的 `lean`。
* **只读与未改动。** 共享的 Session/Desktop、README、HANDOFF、lakefile 和 `.lake/build` 都没有改动。本机原版安装和个人存档只读。

## 结果

```
水  7 个场景  1164/1164 帧
蜂蜜 4 个场景   681/681 帧
TOTAL 1845/1845 frames
```

* **比较字段。** 每帧逐位比较：
  * `position`、`velocity`（Float32 位模式）；
  * `wet`、`wetCount`；
  * `jump`（跳跃计数）；
  * `gravity`、`maxFallSpeed`（位模式）；
  * `Player.jumpHeight`、`Player.jumpSpeed`（位模式）；
  * `direction`、`releaseJump`、`gfxOffY`（位模式）。
* **回放输入。** 只有初始站位和每帧按键（Left / Right / Jump）；地形为 seed42 加上同一组夹具。
* **阴性对照。** 去掉液体后，只有始终不湿的 `w_shallow_160` 仍然全部一致，总计 245/1164 帧。
* **确定性。** 重跑 `w_walk_in`、`h_fall_in` 的原版采集，输出逐字节相同。
* **采集内容。** 原版轨迹另外记录了 `lavaWet`、`honeyWet`、`shimmerWet`、`fallStart`、`stepSpeed`、`slideDir`、`sliding`、`justJumped`、`statLife`、`Collision.up/down` 和 Players 阶段的随机数抽取次数。这些字段供核对，不参与比较。

### 场景

* 都从站位 (2055, 296) 出发，除非下表另注。
* 水池由夹具显式写入：
  * 池壁：x 2056 和 2065；
  * 池底：第 301 行；
  * 池内：x 2057–2064、第 295–300 行清空；
  * 液体写在第 296–300 行。
* 浅水：第 295 行的地面上铺一层液体。

| 场景 | 内容 |
|---|---|
| `w_walk_in` | 走入满池（液量 255），下沉，撞到对面池壁，池底停住，起跳，跳出水面后落回，左行并跳着出池 |
| `w_fall_in` | 从池上方 16 格自由落体入水：入水当帧，之后下落速度被截到上限 5.01，落到池底 |
| `w_bottom_jumps` | 开局就站在池底（第一帧入水）；点按跳、长按跳、再次点按；左右行走 |
| `w_surface_100` | 顶层液量 100（水面低 9.75 px）；走入，在水面附近起跳，出池 |
| `w_shallow_161` / `w_shallow_160` | 浅水边界：液量 161 会湿，160 不湿 |
| `w_shallow_exit` | 浅水只铺到 x 2057：走出到干地、回来、在水里起跳离开液体 |
| `h_walk_in` / `h_fall_in` / `h_bottom_jumps` / `h_shallow_161` | 蜂蜜（kind 2）下的同类操作 |

覆盖统计（`coverage.txt`）中下列路径都有原版帧：

* 入水 11 次、出水 6 次；
* 出水时 jump 被截到 jumpHeight/5（3 次）；
* `wetCount` 重置为 10（17 次）；
* 水中起跳（jumpHeight 30，6 次）、蜂蜜中起跳（jumpHeight 15，3 次）；
* 水下着地（13 次）；
* 按液体下落上限下落（304 帧）；
* 水下行走（455 帧）。

## 原版逻辑（`Player.Update` 等，IL 偏移）

1. **IL_0037–0265：本帧参数。** 依据上一帧的液体标志选择：

   | 状态 | gravity | maxFallSpeed | jumpHeight | jumpSpeed |
   |---|---|---|---|---|
   | 干地 | 0.4 | 10 | 15 | 5.01 |
   | 水 | 0.2 | 5 | 30 | 6.01 |
   | 蜂蜜 | 0.1 | 3 | 15（不变） | 5.01（不变） |
   | 微光（未实现） | 0.15 | — | 23 | 5.51 |

   * 岩浆没有单独的参数，与水相同（`trident` 分支只排除岩浆）。
   * 随后 `maxFallSpeed += 0.01`。
   * IL_09e3：`gravity *= 高度系数`，系数与 `prepareDryTick` 相同。
   * `UpdateJumpHeight` 对无装备玩家只加 `jumpSpeedBoost`（为 0）。
2. **水平移动、`JumpMovement`、重力与下落上限、`GrabItems`。** 与干地相同。
   * `JumpMovement` 里的 `wet` 只影响 Flipper；无 Flipper 时在水中也必须脚踏实地才能起跳。
   * 出水后最多保留 6 帧上升（jumpHeight 30 / 5）。
3. **IL_7291–80aa：浸没判定。**
   * 先调用 `Collision.WetCollision(position, width, height)`：
     * 探测框以角色中心为准，宽 min(10, width)、高 height/2，玩家为 10×21；
     * 液体格的水面在格顶下 `(256 − liquid) / 32 · 2` px 处，可判定的高度为 `16 − (int)(该值)`；
     * 斜坡实心格若上一格有液体，也算湿；
     * 同时写出 `Collision.honey` 和 `Collision.shimmer`。
   * 入水（此前不湿）：`wetCount` 为 0 时置 10，溅水，置 `wet = true`。漂浮时 `velocity.Y /= 2` 并限到 3，但 `ShouldFloatInWater` 需要 `canFloatInWater` 饰品，普通玩家不执行。
   * 出水：`wet = false`；若 `jump > jumpHeight / 5`，截到该值；`wetCount` 为 0 时置 10，溅水。
   * 之后清理 `honeyWet`、`shimmerWet`（不湿时连同 `lavaWet` 一起清），`wetCount` 减 1。所以快照里刚入水时显示 9。
4. **`gfxOffY` 缓动、`SlopeDownMovement`、`StepDown`、`StepUp`。** 与干地相同。
   * 矿车轨道碰撞对没有坐骑的玩家会恢复原位置和原速度，等于没有效果。
   * 期间 `velocity × 0.5 ÷ 0.5` 是二的幂次，结果精确。
5. **IL_8aa9：碰撞分派。**
   * 湿时（非人鱼、非 Trident、非 `ignoreWater`）调用 `Player.WetCollision(fall, ignorePlats, mult)`，否则走 `DryCollision`：
     1. `velocity = Player.TileCollision(position, velocity, …)`；
     2. 位移 = `velocity × mult`，被碰撞改过的轴改用碰撞后的速度；
     3. `position += 位移`；
     4. `TryFloatingInFluid`（普通玩家不执行）。
   * `mult`：水和岩浆 0.5，蜂蜜 0.25，微光 0.375。
   * 液体中没有 `DryCollision` 的分步路径。
   * 之后的 `SlopingCollision` 和顶头 `vy = 0.01` 与干地共用。

## 接线（Session/Desktop）

* `OriginalPlayerWet.Player` 由 `move : OriginalPlayerMovement.State` 和 `liquid : Liquid`（`wet` / `lavaWet` / `honeyWet` / `shimmerWet` / `wetCount`）组成。
* 每帧顺序：
  1. `prepare width surface`，替代 `prepareDryTick`；
  2. `move.beginOnFoot input`；
  3. `GrabItems`、`ItemCheck` 等仍由 Session 负责；
  4. `contact grid`；
  5. `finish grid effects`，替代 `finishOnFoot`。
* 整帧也可以直接用 `Player.step`。
* **地形与液体。** `grid` 由当前地形构造：`Grid.ofTerrain terrain OriginalTileRules.collision`，液体取自 `Tile.liquid`。液体流动（队列、桶）由另一个会话负责；本模块只读当帧液体。原版也是先结算液体、再在 `Player.Update` 里判定。
* **初始状态。** `liquid` 全为 false 或 0。若开局就在水里，第一帧即按入水处理（见 `w_bottom_jumps`）。

## 覆盖范围与未实现

* **已验收。** 普通水、蜂蜜：参数、浸没判定、入水和出水、`wetCount`、出水截断 jump、水下行走和跳跃、浅水边界、水面在格中部的情况。
* **随机数未建模。** 入水和出水的溅水尘粒（`Main.rand`）与音效 19 不影响玩家状态，Lean 不消耗随机流。若试玩需要和原版共用随机流，要另行接上。
* **未实现：**
  * 岩浆的伤害、`lavaTime`、受击击退，以及独立的 `LavaCollision`（`lavaWet`）。移动参数和水相同，但 `Hurt` 会改变速度，所以没有验收。
  * 微光：`shimmering` 状态机、穿透、`shimmerWet` 参数。
  * 蜂蜜 buff 48 的回血效果。
  * Flipper、人鱼、Trident、`canFloatInWater`、坐骑、水上行走。
  * 雪地专家模式寒冷 debuff、呼吸与溺水。
  * 摔落伤害与 `fallStart`：原版在湿时每帧重置 `fallStart`，已采集但未比较。
* **未单独构造场景。** `WetCollision` 的斜坡分支（斜坡实心格上方有液体）。代码已转写，但站立在地面时探测框底边碰不到脚下的坡格，所以本组轨迹没有走到这条分支。
