# 失败与废弃记录（全部保留，未删除任何目录）

## 原版宿主（`capture_mono.py` + `ArrowProbe.cs`，按时间顺序）

| 目录 | 结果 | 原因 / 处理 |
|---|---|---|
| mono-arm64-81dcu1jp | exit 1 | `Activator.CreateInstance` 带 Static 标志，与 `.cctor` 歧义 → `New` 只用 Instance |
| mono-arm64-b6d2a6co | exit 1 | stage 6 NRE：`Item.SetDefaults(int)` 不存在（实际为 `SetDefaults(int, ItemVariant)`） |
| mono-arm64-etx1nwea / x8glrt_o / jou1665e | exit 1 | stage 8 `InvalidCast`：`UnifiedRandom.inext` 不是 int，且没有 `inextp` 字段（由 inext+21 推出）→ 用 `Convert.ToInt32`，状态只记 index+table |
| mono-arm64-_6u05e95 | exit 0（7 例） | 首个成功的分配用例采集，后续被完整采集取代 |
| **mono-arm64-mh0l4w8q** | exit 0，**数据无效（致死部分）** | `Main.ignoreErrors` 默认吞掉异常：三个致死例在 NPCLoot 抛异常后，箭停在半更新状态 1300 刻（timeLeft 卡在 1195）。另有 2 例因夹具位置偏差未命中（blue vy −0.4、arc）。此后设 `ignoreErrors=false` 并重设夹具。该次采集同时暴露“单次穿透忽略免疫”的事实 |
| mono-arm64-tmawy2bo / qkiig9eu / xnwt7a4b / 27nj_fts / f3n9f2cy / mckuxmra | exit 1 | 致死路径逐层补原版初始化：`BestiaryTracker` 为 null → `ContentSamples.Initialize`（需在玩家数组之后）→ `BestiaryDB`（按 `Main.Initialize_AlmostEverything` IL_0092..IL_0102 原顺序建 bestiary/drop 库）→ `Lang.GetNPCName` 需 `LanguageManager.SetLanguage(1)` + `InitializeLegacyLocalization` → `WorldItem.position` 是字段不是属性 |
| mono-arm64-x0olppqk | exit 0（2 例） | 致死例首次通过（凝胶 + 铜币） |
| mono-arm64-8_k5hiw4、mono-x86_64-4p0h_6b2 | exit 0（37 例） | 两份语料 sha256 完全相同（b5b9e7a1…）。均被 b08 回放 PASS |
| mono-arm64-jitrhqbc | exit 0（38 例） | 加入暴击边界用例；b08、b09 PASS。负控 r1 用它 |
| mono-x86_64-_kgldcjd | 见 capture-x86_64-final.log | 38 例 x86_64 |
| **mono-arm64-6y__ycee** | exit 0（39 例） | 正式语料：加入“命中与到期同刻”用例（因 r1 负控 expiry-before-hit 存活）|

## 私有构建

| 构建 | 结果 | 原因 |
|---|---|---|
| b01、b02、b03 | 失败 | 结构体字面量跨行时续行缩进低于首字段（Lean 位置敏感），以及字段缩写混写 |
| b04、b05 | 失败 | 回放驱动同类语法；`OriginalGreenSlime.World` 无 Inhabited；`Json` 无 Repr；链接器找不到 gmp（`LEAN_CC=/usr/bin/clang` 不带工具链 libgmp → 链接改用自带 clang） |
| b06 | 构建成功，**回放失败** | `hit-green-right tick 6`：Lean 少 2 个样本。原始样本定位：暴击与 DamageVar 之后、尘粒之前原版多两次抽取，即 `Damage_PVE_Inner` IL_0d96 `NextVector2FromRectangle(npc.Hitbox)`（owned 投射物命中粒子）→ `rollAndStrike` extraDraws 2 |
| b07 | 构建成功，**回放失败** | `ai[2]`：原版命中后为位模式 3，即 IL_2c7b `AI_001_Features` 置 HarpyCharmed / HarpyCharmConsumed → 加 `Arrow.features` |
| b08 | PASS | 37 例（arm64、x86_64）与 38 例 |
| b09 | PASS | 回放驱动把 fromPlayer 检查改为对照原版命中后的 `playerInteraction[0]`（原为常量 0）；38 例、39 例 PASS |

## 负控

- **r1**（38 例语料 jitrhqbc，回放驱动为 b08 版本）：23 个变异，22 DETECTED，**1 SURVIVED：`expiry-before-hit`**（寿命递减与到期检查移到命中之前）。原因：语料中没有命中刻与寿命归零同刻的用例。保留在 `controls/r1/`。处理：新增 `expiry-on-hit-tick` 用例并重采（6y__ycee），在 r2 中重跑同一组变异。

## 其他

- `il/Terraria.exe` 是安装版 Terraria.exe 的物理副本（sha256 d52c7ea7…），只用于读 IL。
- 每次原版运行都有 `input-integrity.json`（安装二进制与真实存档在运行前后的 hash），任何不一致都会让 `private_run` 失败。
- **r2**（39 例正式语料 6y__ycee，b09 回放驱动）：23/23 DETECTED，`expiry-before-hit` 由 `expiry-on-hit-tick` 检出。

## x86_64 采集

- mono-x86_64-8nv7ol83：csc 编译探针时超过 900 秒的超时（机器负载约 34，与负控构建并行），没有生成语料。保留目录。随后的 mono-x86_64-c9n8x8sf 39 例采集成功，语料与 arm64 6y__ycee 逐字节相同（d1500d90…）。

## v2（2026-11-20）

v2 的失败与废弃记录在 `../original-bow-arrow-audio/FAILURES.md`。本目录只新增了 `RELEASE.v1.json` 和 `INTERFACE.v1.md`（v1 的克隆），并更新了 `RELEASE.json`、`INTERFACE.md`、`REPORT.md` 和本文件。原有脚本与证据都没有改动。
