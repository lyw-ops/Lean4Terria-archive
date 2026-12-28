# 第 2 批排队（2026-11-20 23:2x，第 2 代 Root）

用户授权（本会话原话）：“接着我准备休息了，然后你自动启动他们要干的事”。范围：已经在跑的任务所需的接替会话，以及下面这份队列。

## 启动条件（全部满足才开下一个）
- 正在运行的 Lean4Terria 会话少于 5 个（app 上限是同时 5 个）。
- 额度：5 小时窗口低于 85%，每周低于 75%。每周超过 80% 就停止派工，只做验收。
- DISK-STATUS 是 OK。
- app 只允许在用户回合，或者紧接用户回合的 side-sessions-event 回合里开会话。被别的会话消息唤醒的回合开不了，只能做成卡片，等用户点开。

## 队列（按顺序）
| # | 名称 | 模型 | 任务 |
|---|---|---|---|
| 0 | （接替） | 同原会话 | 正在跑的叶上下文到 40% 留下检查点时，优先为它开接替会话 |
| 1 | player-arrows-v2 | Sonnet | PlayerArrows v2（叶目录 .lake/original-bow-arrow-audio，7.2G）按 leafkit/1 重新发布：RELEASE 改成用完整路径作哈希键（参考 bow-use rev 2），verify 结果为 ACCEPT* 后跑 lk gc |
| 2 | proj-ai-14 | Sonnet | next-batch #4 OriginalProjAiStyle14 |
| 3 | npc-ai-64 | Sonnet | next-batch #5 OriginalNpcAiStyle64 |
| 4 | wavy-caves-ice | Sonnet | next-batch #6 OriginalWorldGenWavyCavesGenerateIceBiome（用新的 worldgen 模板，leafkit-fixes 已完成，可以开） |
| 5 | add-buried-chest | Opus | next-batch #1 OriginalAddBuriedChest |
| 6 | king-slime | Opus | KingSlime 收尾（不在 M1 范围；arm64 已采完，x86 待重采；看 eye-of-cthulhu 的 WIP） |
| 7 | proj-ai-2 | Opus | next-batch #7 OriginalProjAiStyle2 |
| 8 | npc-ai-39 | Opus | next-batch #8 OriginalNpcAiStyle39 |

每份任务说明都附上 WAVE1.md 的通用规则和 LEAFKIT.md 第 6.5 节；新叶的说明直接引用 .lake/registry/next-batch.md 里对应的段落。

## 维护项（低优先级，有空位再开）
- refreeze-setups（Sonnet）：8 个旧叶的冻结 setup 还经旧别名指向 live `.lake/build`：basic-ground-effects-audit、candle-hammer-audit、candle-placement、candle-removal、held-item-light、night-enemies、pickup-sound、tile-hit-effects。按 bound-build.py 的修法重新冻结，然后 `lk setup-audit` 全部归零，并抽样重跑负控。已发布的结论不受影响，因为负控都在迁移前跑完。
- kit-multi-driver（Sonnet，低优先级；也修 RELEASE 回放 expect 只认最后一行的问题，例子是 zombie-variants）：leafkit 的 rebuild-control 和 verify 支持每个负控指定自己的 driver（一个适配器多 driver）。验证：bow-use、bow-arrow-audio 的 g1 变体重建后，对着正确的语料检出。另外把 original-player-arrows 的旧 RELEASE（v2.0）标为 superseded，指向 bow-arrow-audio rev 2。
- main-b4（Sonnet 或 Opus）：等 main-a3 为 S07 开出 B-ZONE 后再开。按 .lake/main-b/COORDINATION.md 末尾“B3 补充”的五步接 S07。如果 A3 没做，顺带做药瓶手持绘制的 B 侧部分。
- main-a4（Opus，含雨夜 offFlags 的 ForestSpawn 缺口，见 .lake/original-rain-npcs/COORDINATION.md）：按 .lake/forest-desktop-integration/HANDOVER-main-A3-20261121.md 的 “Open for A” 逐项做：药瓶手持的 count-0 修正（参考 B3 的 EntryPotionReplay 1147/12362 帧）、revolverCritChanceBonus、downedBoss1/EoCKilledToday 存档等；再补一份按拉杆的 session 采集，用来验证 WiringSwitches；UpdateWorldGen 的 SwapRandom 流 owner 由 registry 拆成叶。
