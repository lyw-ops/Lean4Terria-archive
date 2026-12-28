# Terraria 1.4.5.8 普通森林夜间敌怪更新

[OriginalForestNightEnemies.lean](../../Lean4Terria/OriginalForestNightEnemies.lean) 转译普通难度、单机、干地夜间的僵尸和恶魔眼更新。五个已测 netID 的出生初值来自实际 `NPC.NewNPC` 调用。见[出生记录](birth-defaults-42bn6dt6/births.json)和上一阶段的[自然出生索引](../original-forest-night-spawn/newborns.json)。

## 连续回放

| 场景 | 槽位与 netID | 原版 tick | 连续更新 | 经过的行为 |
| --- | --- | --- | ---: | --- |
| [满月，种子 42](full-moon-fyx7umab/native.json) | 3，树枝僵尸 189 | 681–920 | 240 | 自然出生、八像素台阶和跨缺口跳跃、草坡侧向碰撞、卡住计数 |
| [新月，种子 43](new-moon-cysgp240/native.json) | 2，小型秃头僵尸 −28 | 76–340 | 265 | 自然出生、半像素起点、体型速度上限、干地接近 |
| [入夜，种子 61](early-night-zi9kgtut/native.json) | 2，恶魔眼 194 | 750–990 | 241 | 自然出生、碰地后反弹、追踪和转向 |
| [僵尸撞墙](zombie-wall-_qrdjlzp/native.json) | 2，僵尸 3 | 1–160 | 160 | 第 81 tick 从地面以 `vy = -6` 起跳，越墙时调整垂直朝向 |
| [僵尸走坡](zombie-slope-fns2wn2p/native.json) | 2，僵尸 3 | 1–155 | 155 | 沿坡过渡到台面 |
| [恶魔眼撞墙](eye-wall-0_j01xal/native.json) | 2，恶魔眼 2 | 1–160 | 160 | 第 54 tick 撞墙，第 55 tick 根据原速度反弹 |
| [僵尸退场](zombie-despawn-idt5xkrn/native.json)与[恶魔眼退场](eye-despawn-e8t1hven/native.json) | 2，分别为 3 和 2 | 1 | 2 | 玩家在活动矩形外，完成该次更新后退场 |

共 **1,223/1,223** 次连续 NPC 更新及 **5/5** 组出生默认值通过。每条轨迹以出生坐标初始化模块，自此沿用 Lean 上一帧的敌怪状态。核对位置、速度及其上一帧状态、目标矩形、朝向、碰撞标记、台阶偏移、存活计时、AI 槽、贴图行及旋转。浮点位置和速度以 IEEE-754 位比较。动画计数保留原版的双精度累加，比较采样器记录的 Float32 位。

每次调用使用原版 `UpdateNPCs` 流抵达该 NPC 槽时的 RNG 状态。僵尸抽 `Next(1000)`，恶魔眼抽 `Next(40)`。核对抽取参数、结果及从 AI 返回到 `UpdateNPC` 退出时的游标与 56 项表。其他槽位及外层相位由采样提供。观测到 6 次恶魔眼血尘请求，采样的无窗口宿主走专服尘粒路径。[通过日志](results.log)

首轮满月运动差异在第 692 tick，树枝僵尸的速度上限为 0.8。校正变体上限后，首个差异是第 784 tick，槽 3 在草坡 `(2173, 304)` 侧面相撞。玩家的 `StepUp` 会容许该坡，原版僵尸的内联台阶分支拒绝它。按 `AI_003_Fighters` 的坡面和净空条件独立实现后，该帧位置恢复到原版 `(34784, 4858.2998046875)`，满月轨迹继续通过第 920 tick。当前八条轨迹均无差异。

## 接入

```lean
OriginalForestNightEnemies.spawn (netId x y : Int) : Option Enemy
OriginalForestNightEnemies.update
  (world : OriginalGreenSlime.World)
  (players : Array OriginalGreenSlime.Player)
  (rng : OriginalGreenSlime.Rng)
  (enemy : Enemy)
  (emit : Effect → OriginalGreenSlime.Slime → OriginalGreenSlime.Rng →
    OriginalGreenSlime.Rng := fun _ _ r => r) : Except String Step
```

- `spawn` 接 `NPC.NewNPC` 的像素锚点。负 netID −28 的实例保留 `npcType = 132`、15 像素宽和原版 NPC 槽权重。共享槽号继续由调用者分配。
- 每次 `update` 用原版 NPC 槽顺序传入同一条 `UpdateNPCs` 流。结果的 `enemy` 写回该槽，`rng` 传给下一槽，`nearby` 提供活跃 NPC 的玩家计数增量。绘制可使用 `enemy.body.frameY` 的贴图行号、`spriteDirection` 和 `rotation`。
- `emit` 在 AI 的抽取位置收到当时的 NPC 状态。默认回调复现无窗口采样的随机消耗。接桌面时，命中恶魔眼血尘会调用原版 `Dust.NewDust`。其出生矩形从 `position.y + height * 0.25` 开始，宽为原宽，高为原高的一半。客户端尘池和声音路径尚未回放。
- 已测范围是上述五种 netID 的自然或受控干地夜间更新。白天、液体、门、达到 60 的卡住计数、受击及死亡会返回明确边界。雨、血月、墓地、更多变体、接触玩家、战斗掉落以及桌面场景接线待独立验证。受控退场验证的是超出活动矩形的首帧失活。

## 复跑

在仓库根目录执行。默认回放使用独立编译目录和现有依赖的 `.olean`。

```sh
fixture="$PWD/.lake/original-forest-night-enemies"
bash "$fixture/replay.sh"
bash "$fixture/replay.sh" --diagnose "$fixture/full-moon-fyx7umab/native.json"
python3 -B -I "$fixture/route.py" "$fixture/full-moon-fyx7umab/native.json" 784 --slot 3
python3 -B -I "$fixture/capture.py" full-moon
python3 -B -I "$fixture/capture_births.py"
```

原版自然场景保留真实地形、保存居民、出生点和相位顺序。受控场景编辑私有副本内存里的地形，在每轮调用实际的 `Main.UpdateWorld_NPCs`。三个自然场景均使用同一小世界的地形，种子字符串、起始夜间时间和月相按场景设置。满月[独立复采](full-moon-eu9_ypxr/native.json)与现有 JSON 逐字节一致。采样写入独立物理副本及私有输出目录。[输入哈希记录](full-moon-eu9_ypxr/input-integrity.json)
