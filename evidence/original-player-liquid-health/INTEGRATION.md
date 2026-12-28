# 接入 Session 的方式（Session/Desktop 未改动）

## 推荐用法：`Health.stepOn`

`OriginalSession.State` 目前没有生命和呼吸字段。调用方在 `State` 旁边另存一个 `OriginalPlayerLiquidHealth.Health`，每帧调用一次。

下面这段在 `replay/SessionCheck.lean` 里对当前的 `OriginalSession` 编译通过，`run.sh` 每次都会重新检查：

```lean
import Lean4Terria.OriginalPlayerLiquidHealth

open OriginalPlayerLiquidHealth in
def State.liquidHealth (state : State) (health : Health) (start : OriginalPlayerCollision.Body) :
    Health × Array Event × State :=
  let (health, events, itemRandom) := health.stepOn state.terrain start state.itemRandom
  (health, events, { state with itemRandom })
```

## 参数和返回值

- **`start`**：这一帧开始时（`State.step` 移动之前）的 `state.player.body`。溺水、岩浆、入水三个探针，以及 `UpdateLifeRegen` 的站立判定，读的都是这个值。对照显示，改用移动后的位置会让岩浆受伤提前一帧（报告第 4 节）。
- **`state.itemRandom`**：玩家阶段的随机流（`SwapRandom("UpdatePlayers")`）。本模块在这条流上抽取：
  - 溺水帧的 `Next(20)`；
  - 每条 `CombatText` 2 次；
  - 岩浆血尘循环的 `NextFloat`。

  液体流和物品流不受影响。
- **`Event`**：
  - `.died cause`：`KillMe` 应在这里执行，它的掉落、墓碑和抽取由调用方负责。原因：`drowned` 对应 `ByOther(1)`，`lava` 对应 `ByOther(2)`，`burned` 对应 `ByOther(8)`；
  - `.respawn`：`respawnTimer` 到 0，调用方执行 `Player.Spawn`，并重置生命和呼吸；
  - `.lavaHit damage`：可用于受伤音效和受伤闪烁。

## 分阶段调用

如果 Session 以后自己展开 `Player.Update`（例如把 `OriginalPlayerWet` 的 prepare / beginOnFoot / contact / finish 分开调用），就按原版顺序分段调用：

1. `beginFrame velocityX rng`：在移动之前；
2. `liquidChecks drowning lava statDefense rng`：在水平移动之后、`WetCollision` 之前。`drowning` 和 `lava` 用 `drownCollision`、`lavaCollision` 在帧开始的位置上计算；
3. `afterWet hit`：用 `OriginalPlayerWet.wetCollision` 在同一位置上的结果。

死亡后每帧只调用 `deadFrame`。
