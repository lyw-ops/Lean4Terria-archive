# 失败、诊断与废弃记录（全部保留，未删除任何目录）

## 原版宿主（`capture_mono.py` + `BowProbe.cs`）

| 目录 | 结果 | 原因 / 处理 |
|---|---|---|
| mono-arm64-ookzaa16、q98ev9v4 | exit 0，**每帧 ItemCheck 都抛 NRE** | `AnimatePlayerAndGetItemFrame` → `Item.GetDrawHitbox` → `Main.LoadItem(39)`：`TextureAssets.Item[39]` 未加载。处理：提供只带 xnb 实际尺寸（16×32，`xnb.txt`）的已加载贴图资源，与 Guide 箭探针相同 |
| mono-arm64-b4ki91jr | csc 失败 | 局部变量与外层作用域同名（CS0136） |
| mono-arm64-_zwa9c_f | exit 0，NRE | `ItemCheck_PlayInstruments` → `Camera.ScaledSize`：缺 `GameViewMatrix`。处理：1120×704 视口的 `SpriteViewMatrix`，与 Guide 箭探针相同 |
| mono-arm64-5hhe31_r | exit 0，**无效** | 第一帧就按下，`Player` 构造后 `releaseUseItem=false`，始终不开始使用。处理：每个用例先跑一帧空闲帧 |
| mono-arm64-s9ohdycr | 失败 | **磁盘写满**（ENOSPC，整机只剩约 0.1 GB）。Root 清理后改用 APFS 克隆（`cp -c -p`，`safeio.physical_copy`） |
| mono-arm64-h1cvr702 | 失败 | 同上，磁盘写满期间的残留 |
| mono-arm64-2r2knqv9、_e2frnfv | exit 0（1 例） | 改为克隆后的首个成功采集；发现每帧（含空闲帧）消耗 1 个样本 |
| **diag-arm64-okxe0vt6** | 仅诊断，**不是证据** | `UnifiedRandom` 方法非虚，子类拦截不可行（运行记录在 `capture-*.log`）。改用 `capture_diag.py`：Cecil 在 Terraria.exe 私有克隆的 `InternalSample` 返回处加钩子，记录调用栈。结论：每帧那 1 个样本来自 `ItemCheck` IL_02f4 的 `Main.rand.Next(3)`（非左轮分支，为 0 时 `revolverCritChanceBonus -= 2`）；`StartActualUse` 的音高随机来自 `SoundStyle._random`，不在 `Main.rand` 上 |
| mono-arm64-5a7g2dej | exit 0（26 例） | 第一份完整语料，缺 `revolverCritChanceBonus` 字段（b04 回放因此在 `no-ammo` 失败）。保留 |
| mono-arm64-1_oqge0l | exit 0（26 例） | 26 例语料；b06、b07 PASS；负控 r1 用它 |
| mono-x86_64-i9bw94ll | exit 0（26 例） | 与 1_oqge0l 逐字节相同（f99143d2…），b07 PASS |
| **mono-arm64-2yowc7nq、mono-x86_64-_4dijmjp** | exit 0（27 例） | **正式语料**：加入 `ammo-cost-75`（因 r1 负控 `ammo-cost-75-as-5` 存活），40 次射击中有 1 次 75% 掷值落在 [0.2, 0.25) |

## 私有构建与回放

| 构建 | 结果 | 原因 |
|---|---|---|
| b01 | 失败 | `Output` 派生 `Repr` 需要 `Repr UnifiedRandom`；结构体字面量跨行续行缩进 |
| b02、b03 | 失败 | 回放驱动同类续行问题；`single` 未 open |
| b04 | 构建成功；回放对旧语料 5a7g2dej 在 `no-ammo frame 2 revolverCritChanceBonus` 失败（旧语料无该字段）；对 1_oqge0l 在 `end-to-end-hit frame 25` 投射物随机流失败 | — |
| b05 | 诊断构建 | 打印命中刻：Lean 尘 60（史莱姆按死亡算 50）、原版 75。原因是**回放驱动**用了用例末尾的 NPC 快照（生命 5）作初值，而非第一次投射物阶段前的快照（生命 14） |
| b06 | PASS 26/26 | 修正 NPC 初值 |
| b07 | PASS 26/26 | 去掉 b05 的诊断输出；绑定构建 |

## 负控

见 `controls/`。两个变异起初在木弓上是等价的（木弓基础击退为 0，魔法箭袋的击退 ×1.1 无从体现；木弓射速 9.1 → ×1.2 后到不了 20 的上限），已在运行前换成 `quiver-speed-missing` 和 `archery-ignored`。上述两条边界在本叶里**没有原版覆盖**，INTERFACE 中已注明。

- **r1**（26 例语料 1_oqge0l）：23 个变异，22 DETECTED，**1 SURVIVED：`ammo-cost-75-as-5`**（`Next(4)` 改成 `Next(5)`）。两者都只抽一个样本，只有掷值落在 [0.2, 0.25) 且没有其他节省标志兜底时结果才不同，原语料里没有这种情形。保留在 `controls/r1/`。处理：新增只开 ammoCost75、连射 40 次的用例并重采，r2 在新语料上重跑同一组变异。
- **r2**（27 例正式语料 2yowc7nq，b07 回放驱动）：23/23 DETECTED，`ammo-cost-75-as-5` 由新用例 `ammo-cost-75` 检出。

## v2（2026-11-20）

v2 的失败与废弃记录在 `../original-bow-arrow-audio/FAILURES.md`。本目录只新增了 `RELEASE.v1.json` 和 `INTERFACE.v1.md`（v1 的克隆），并更新了 `RELEASE.json`、`INTERFACE.md`、`REPORT.md` 和本文件。原有脚本与证据都没有改动。
