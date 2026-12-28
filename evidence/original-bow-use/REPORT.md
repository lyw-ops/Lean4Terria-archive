# 木弓使用：与原版 1.4.5.8 的逐位对照

新叶模块：[`Lean4Terria/OriginalBowUse.lean`](../../Lean4Terria/OriginalBowUse.lean)。接口见 [INTERFACE.md](INTERFACE.md)，失败与诊断记录见 [FAILURES.md](FAILURES.md)，绑定的哈希见 RELEASE.json。

## 原版路径怎样确定

`ItemCheck_Shoot` 有 12830 行 IL。我写了一个常量折叠的可达性分析工具 [tools/reach.py](tools/reach.py)：已知 `sItem.type = 39`、`shoot = 1`、`projToShoot = 1` 时，把能判定的类型分支折叠掉，列出可达的调用点和仍未判定的条件，输出在 `il/reach-shoot.txt`。木弓剩下的路径如下：

1. `PickAmmo`；
2. `GetWeaponKnockback`；
3. `ApplyItemTime`；
4. 计算发射点 `RotatedRelativePoint(MountedCenter)`；
5. 按鼠标 `ChangeDir`；
6. 计算速度；
7. useStyle 5 的 `itemRotation`；
8. IL_8116 起的通用块，在 IL_83c6 调用 `NewProjectile(源, 发射点, 速度, projToShoot, 伤害, 击退, owner, 0, 0, 0)`。

`ItemCheck` 本身同样用这个工具分析。每帧那 1 个随机样本，起初在 IL 里看不出来源，后来用一次**仅诊断**的运行确定：在私有克隆的 `InternalSample` 上加钩子，记录调用栈。来源是 IL_02f4 的 `Next(3)`。该次运行不计入证据。

## 原版宿主

- 与 PlayerArrows 相同：Mono 6.13 的 `Terraria.bin.osx` 克隆，加上**未修改**的 `Terraria.exe` 克隆，只用反射，在沙箱中运行，运行前后核对安装二进制和真实存档的哈希。私有副本按 Root 的磁盘规则一律用 APFS 克隆。
- 探针 [BowProbe.cs](BowProbe.cs)：每个用例先跑一帧空闲帧，之后每帧依次执行：
  1. `Player.ResetEffects()`；
  2. 设置本用例的标志；
  3. 设置 `controlUseItem` 和鼠标坐标；
  4. 在 `SwapRandom("UpdatePlayers")` 下调用真实的 `Player.ItemCheck()`；
  5. 端到端用例接着在 `SwapRandom("UpdateProjectiles")` 下调用真实的 `Main.UpdateWorld_Projectiles`。
- `ItemCheck` 要用到的两样环境，与 Guide 箭探针一样补上：只带实际尺寸的 `Item_39` 贴图（16×32，见 `xnb.txt`），以及 1120×704 的视图矩阵。
- 随机流用克隆后逐步 `InternalSample` 的办法，取得每帧的全部原始样本。

## 结果

正式语料共 27 例：arm64 是 `mono-arm64-2yowc7nq`，x86_64（Rosetta）是 `mono-x86_64-_4dijmjp`。此前 26 例的 arm64 与 x86_64 两份语料逐字节相同。绑定构建 b07 的回放：

> PASS 27 cases, 2674 ItemCheck frames, 78 shots, 4 blocked starts, 2765 raw samples, 144 end-to-end projectile ticks, 55826 field checks

| 类别 | 用例 | 原版结论（Lean 逐位一致） |
|---|---|---|
| 空弹药 / 被阻止 | 无弹药；弹药只在光标槽 58；冻结 | 前两种 `TryStartUse` 失败，`lastItemUseAttemptSuccess=false`，每帧仍抽 `Next(3)`；冻结时提前返回，清零动画，0 个样本 |
| 优先级 | 弹药栏 vs 背包；两个弹药栏格；两个背包格；空弹药格 | 顺序为 50..57 → 0..53；烈焰箭在弹药栏时射出 type 2，伤害 11 |
| 最后一组堆叠 | 只剩 1 支 | 该格变成空气，下一次点击被阻止 |
| 计时 | 单击；按住 70 帧；连点两次 | 动画 30→29，`itemTime` 30；不自动连发，松开再按才再射 |
| 节省弹药 | 弹药药水；全部标志；魔法箭袋；只开 ammoCost75 连射 40 次 | 每帧最多 7 个样本，各掷骰不短路；省下时堆叠不变 |
| 速度与方向 | archery；向左/向上/正对发射点；面朝左瞄右；重力反转；`gfxOffY`；亚像素位置 | 发射点、速度、朝向和 `itemRotation` 全部逐位一致 |
| 前缀 | 17、65 | 使用时间 26 等，由 WeaponStats 提供的字段驱动 |
| 端到端 | 射中绿史莱姆；抛物线落地 | BowUse 的 `Launch` 交给 `OriginalPlayerArrows.spawn` 和 `step`，同一帧投射物阶段的箭状态、尘、随机流、史莱姆生命全部一致 |

## 负控

23 个单点变异，每个都用私有构建产出真实的可执行文件，再对正式语料回放。

- **r1**（26 例语料）：22 个检出，1 个存活（`ammo-cost-75-as-5`，原因见 FAILURES.md）。记录保留在 `controls/r1/`。
- **r2**（27 例正式语料）：**23/23 检出**，没有构建失败。见 `controls/r2/results.json`。

## 已知限制

见 INTERFACE.md 的“范围外”。其中有两条是有意识的覆盖缺口：魔法箭袋对非零基础击退的作用，以及 archery 的 20 上限。木弓本身触发不到这两处，相应的负控在运行前就换掉了，换掉的原因记在 FAILURES.md。

## v2（2026-11-20）：可听音效

应 Root / 主会话 A 的要求，加入可听音效的调用点：
- BowUse：`itemCheckM`、`playUseSound`；
- PlayerArrows：`onSound`、`onKillSound`、`digSound`。

原版对照、语料、负控见 `../original-bow-arrow-audio/REPORT.md`：
- 有声语料 14 例，arm64 / x86_64 逐字节相同；
- 14 个声音负控全部检出；
- 两个模块 v1 的各 23 个负控在 v2 源码上重跑，46/46 检出。

v1 的静音语料在 v2 源码上用原回放驱动重放 PASS。v1 的发布记录保留为 `RELEASE.v1.json`。
