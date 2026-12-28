# 第一批恢复方案（第 2 代 Root，2026-11-20 16:30）

框架状态：registry（第 1、2 层）ACCEPT；leafkit（第 3 层）ACCEPT-WITH-NOTES（verify 和 tier 在示例叶与 town-npc-spawn 上可复现；导出表抽查 NPC 4/1/-3 的 lifeMax 为 2800/25/14，正确）。leafkit 遗留缺口见 LEAFKIT-HANDOFF.md：worldgen-pass 和 system 模板的 RunOriginal 是 TODO，由第一个真实叶补齐。

旧会话处置：主会话 A（session-redacted）上下文 70%，退休。旧叶会话都已做过 3–4 个模块，按新规则全部退休、不再唤醒。B 读不到用量，等 A2 开出挂接区后在第 2 批开新 B。

## 复核结果（lk verify，16:25）
- WorldGenTerrain：REJECT，107 个证据缺失（多半被 12:44 的清理删除），控制组重建后 INCONCLUSIVE → 需重新发布。
- RainNpcs：INCOMPLETE，427 个值未绑定，回放未运行（RELEASE 结构旧）→ 需重新发布。
- Gnome 阶段 1：REJECT，只有一个依赖哈希不一致；回放 PASS（5000 次调用）→ 重新发布即可。
- BowUse v2：REJECT，正式源和证据在发布后改过；双架构回放都是 PASS，23/23 负控检出 → 重新发布，适配器按 v2 重写。
- HomelessNpc rev2：REJECT，正式源在发布后改过，回放 FAIL（路径在仓库迁移后失效）→ 重新跑 make_release 后发布。

## 通用规则（每份任务说明都附上）
- 仓库 `~/Lean4Terria`（main，不在 iCloud）。只写自己的 `Lean4Terria/Original<Name>.lean`（+同名子目录）和 `.lake/original-<slug>/`；不改共享文件，不跑共享 Lake，不 commit、不切分支、不删证据。
- 流程一律按 `.lake/root-brain/LEAFKIT.md`：lk il → capture → build/replay → negatives → release → verify。
- 验证档位：整数逻辑单架构 + 约 10 个负控；浮点密集双架构 + 约 15 个负控（在 leaf.json 里写 `tier`）。
- 收尾按 LEAFKIT.md 第 6.5 节做数据评估和清理（用户长期规则）：先写 DATA-ASSESSMENT.md 和 deleted-manifest.json，再删本任务产生的可重建产物；汇报必须写任务前后占用、实际释放（以 df 为准）、剩余和留下了什么，缺一项不验收。
- 完成后在 notes 目录写 `<slug>-RELEASED.md`，并 SendMessage 给 Root（ROOT-CURRENT.json 的 currentRootSessionId）。上下文超过 40% 时写检查点并收尾。

## 会话清单
| # | 名称 | 模型 | 任务 |
|---|---|---|---|
| 1 | main-a2 | Opus | 主会话 A 第 2 代：先读交接 `.lake/forest-desktop-integration/HANDOVER-main-A-20261120.md`（源码哈希见 `.lake/original-world-time-weather/COORDINATION.md` 末条），然后继续：冻结 G02 起步包 + S00–S05（caller negatives + RELEASE）；开 S03/S04/S06/S08 B-ZONE；接 TownNpcSpawn、EyeOfCthulhu、WiringSwitches（均 ACCEPT-WITH-NOTES）。开出挂接区后通知 Root |
| 2 | zombie-variants-2 | Sonnet | 按 `.lake/original-zombie-variants/WIP.md` 完成 x86 采集、负控（30 个已写）、阶段 B 和发布 |
| 3 | town-ai-homeless | Sonnet | TownNpcAI：按 notes town-npc-ai-WIP.md 重跑负控并发布。HomelessNpc：路径迁移后重跑 make_release 并发布，让 lk verify 通过 |
| 4 | granite-finish | Sonnet | 按 notes granite-elemental-WIP.md 补焦点采集，补检出 g-detour-800，然后发布 CavernEnemies 阶段 2 |
| 5 | gnome-ai | Opus | Gnome：先重新发布阶段 1，再按 `.lake/original-gnome/COORDINATION.md` 做阶段 2 AI（AI_003 的 624 分支），探针 GnomeAiProbe 已可用 |
| 6 | accessory-gaps | Sonnet | AccessoryMovement：补 Root 指出的 3 个覆盖缺口和 binade 拒绝，重新发布（B 已撤出接线，等重新接受） |
| 7 | rerelease-terrain-rain | Sonnet | WorldGenTerrain 和 RainNpcs 按 leafkit/1 重新发布（证据缺失的部分重采），lk verify 达到 ACCEPT* |
| 8 | rerelease-bowuse | Sonnet | BowUse v2（+bow-arrow-audio）按当前正式源重新发布，适配器按 v2 结构重写 |
| 9 | floating-eye | Sonnet | next-batch #2 OriginalNpcAiFloatingEye（任务说明见 `.lake/registry/next-batch.md`） |
| 10 | dunes-ocean-sand | Sonnet | next-batch #3 OriginalWorldGenDunesOceanSand，同时补齐 leafkit worldgen-pass 模板的 RunOriginal |

第 2 批（视额度）：新 B（S03/S04/S06/S08 接线，S07 等 accessory 重新接受）、KingSlime 收尾（非 M1）、AddBuriedChest（Opus）、next-batch #4–8。
