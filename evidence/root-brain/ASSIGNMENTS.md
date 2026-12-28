# Root 叶模块分派账本（Root 大脑维护）
来源：leaf-queue.md 第 2 节（Codex 只读清点，2026-11-19）。每个叶只写 NEW `Lean4Terria/Original<Name>.lean`（+同名子目录）和 `.lake/original-<slug>/`；主会话负责共享接线。

| # | 模块 | 负责会话 | 状态 |
|---|---|---|---|
| L1 | OriginalLightingEngine | lighting-engine session-redacted | Root ACCEPT-WITH-NOTES，已告知主会话 |
| L2 | OriginalTileLightSources | tile-light-sources session-redacted | Root ACCEPT-WITH-NOTES，已告知主会话 |
| 1 | OriginalWeaponStats | weapon-stats session-redacted (Sonnet) | ACCEPT-WITH-NOTES，覆盖缺口已补 |
| 2 | OriginalMiningTools | mining-tools session-redacted | Root ACCEPT-WITH-NOTES，已告知主会话 |
| 4 | OriginalPlayerArrows | player-arrows session-redacted | Root ACCEPT-WITH-NOTES，已告知主会话 |
| 5 | OriginalHealingPotions | healing-potions session-redacted (Sonnet) | Root ACCEPT-WITH-NOTES，已告知主会话 |
| 12 | OriginalMapExploration | lighting-engine | Root ACCEPT-WITH-NOTES，已告知主会话 |
| 3 | OriginalBowUse | player-arrows | Root ACCEPT-WITH-NOTES（见 root-review） |
| 6 | OriginalMerchantShop | weapon-stats | Root ACCEPT-WITH-NOTES（见 root-review） |
| 8 | OriginalWorldGrassGrowth | healing-potions | Root ACCEPT-WITH-NOTES（见 root-review） |
| 9 | OriginalWiringSwitches | mining-tools | 已派 |
| 10 | OriginalWorldGenPlan | lighting-engine | Root ACCEPT-WITH-NOTES；PASSES.md 列出全部 pass |
| 13 | OriginalWorldGenTerrain (TileRunner+Terrain) | lighting-engine | 已派 |
| 11 | OriginalPlayerArmorDraw | tile-light-sources | Root ACCEPT-WITH-NOTES（见 root-review） |
| 14 | OriginalPotionBuffs | tile-light-sources | 已派 |
| 7 | OriginalEyeOfCthulhu | — | 待派（依赖共享 Actor 槽接口，先等主会话 G02） |

## 接线
- 主会话 A session-redacted：世界/NPC/时间（G01→G02→G06/G07），独占共享文件。
- 主会话 B session-redacted：玩家动作/投射物池/光照/角色绘制（G03/G04/G09），只写新胶水文件，经 SOCKET-REQUESTS.md 申请挂接点。见 OWNERSHIP.md。
| 15 | OriginalGnome (NPC 624) | healing-potions | 已派 |
| A-L4 | OriginalUndergroundSpawn | session-redacted | RELEASED（47,000 调用逐位一致），待 Root 复核，已通知 A |
| 17 | OriginalCavernEnemies | session-redacted | 已派 |
| A-L1/L2 | OriginalTravelMerchant / OriginalHomelessNpc | weapon-stats | 进行中 |
| A-L3 | OriginalBestiaryProgress | healing-potions | Root ACCEPT-WITH-NOTES（见 root-review） |
| 16 | OriginalRainNpcs（223/224/225） | player-arrows | 已派 |
| 14 | OriginalPotionBuffs | tile-light-sources | RELEASED（22 种增益，60,164 帧），待 Root 复核 |
| 18 | OriginalAccessoryMovement | tile-light-sources | 已派 |
| B | 接线 B 阶段 1–5 | main-b | 自己文件内完成；S00–S05 等 A 处理 |

## 会话轮换规则（2026-11-20）
叶会话每做完 3 个左右模块后，交完当前模块就收尾，由 Root 新开干净会话接手（交接写入各叶 COORDINATION/WIP），以控制上下文成本。
已满额、交完当前模块即收尾：lighting-engine（第 4 个 Terrain）、tile-light-sources（第 4 个 AccessoryMovement）、weapon-stats（Travel+Homeless）、healing-potions（Gnome）、player-arrows（RainNpcs）。
| A-L1 | OriginalTravelMerchant | weapon-stats | RELEASED（49/50 负控），待复核 |
| A-L2 | OriginalHomelessNpc | weapon-stats | 对照一致，负控在跑 |
| 19 | OriginalEyeOfCthulhu | eye-of-cthulhu session-redacted | 已派（M1） |
| 20 | OriginalTownNpcSpawn | town-npc-spawn | 已派（M1） |
| K | LeafKit 工具包 | leafkit session-redacted | 进行中 |
| 复核 | UndergroundSpawn / TravelMerchant ACCEPT-WITH-NOTES，PotionBuffs ACCEPT（2026-11-20） | — | 已通知 A/B |
| 复核 | G01 第 4 包（天气冻结 442c825f） ACCEPT-WITH-NOTES | A | 已通知 |
| 21 | OriginalZombieVariants（189 优先，186–190/430–436） | player-arrows（RainNpcs 后，之后收尾） | 已排队 |
| 17+ | 花岗岩元素 483 并入 CavernEnemies 最高优先 | session-redacted | 已通知 |

## 2026-11-20 ~03:xx 更新
- 新交付待复核（子代理 leafkit verify）：MiningTools（重发）、WiringSwitches、TownNpcSpawn、AccessoryMovement、EyeOfCthulhu、HomelessNpc。
- 进行中：WorldGenTerrain（lighting-engine，之后收尾）、CavernEnemies+花岗岩 483（undergrounds）、RainNpcs（player-arrows，之后收尾）、Gnome（healing-potions，之后收尾）。
- 新派：ZombieVariants → mining-tools；TownNpcAI → town-npc-spawn；KingSlime → eye-of-cthulhu。
- 收尾：weapon-stats（4 个全放行）、tile-light-sources（4 个），不再派活。
- 已知问题：各叶 safeio.py 的别名检查拒绝 `.lake` 符号链接路径，统一改用 `.lake.nosync/...` 真实路径调用；不批量修改已发布证据。
- 复核（leafkit + 人工，2026-11-20）：MiningTools v2、WiringSwitches、TownNpcSpawn、EyeOfCthulhu → ACCEPT-WITH-NOTES，已通知 A/B。
  - HomelessNpc：缺口（QuickFindHome 在有效房间内的情形未覆盖），weapon-stats 补，暂缓接线。
  - AccessoryMovement：3 个真实缺口加 23% 的 binade 拒绝，tile-light-sources 补，暂缓接线。
  - LeafKit：5/6 无适配器，leafkit 会话按 leafkit-feedback.md 改进。

## 2026-11-20 框架建设（用户同意效率方案并要求做框架）
- 第 1、2 层（全游戏清单 Registry、派工器、精简 HANDOFF）：registry 会话 session-redacted。
- 第 3 层（数据表导出器、家族模板、分级验证、公共夹具、动态链接与 gc）：leafkit 会话 session-redacted。
- Root 已换代为第 2 代 session-redacted。第 4 层（护栏）：Root 整合 DISK-STATUS、构建锁、会话轮换，之后补里程碑验收脚本。
- 新派工规则：按行为家族拆模块；机械类用 Sonnet；会话只做 1–2 个模块；整数逻辑单架构加约 10 个负控，浮点密集双架构加约 15 个负控。
- 各叶会话和主会话 A、B 继续暂停，框架就绪后按新规则恢复。

## 2026-11-20 16:10 第 2 代 Root（session-redacted）接手
- registry（第 1、2 层）交付：Root 复核 ACCEPT。抽查表 11/11 一致，next_leaves.py 重跑后输出逐字节相同。scripts/registry 和 docs/history 尚未提交，等用户决定。
- leafkit 上下文 42%，已要求它交完当前阶段后写 LEAFKIT-HANDOFF.md 收尾，剩余工作由 Root 开新会话接手。
  - 可重新生成的约 8.3 万个：formalization/.lake 69k、research/upstream 5k、.venv 0.4k；
  - build/history 46k 和 build/verification 555：上次清理时特意保留（keptHistory），不能当作可再生；
  - build/reusability 8.5k：性质待查；
  - 源码和配置 238 个：其中 160 个已被 git 跟踪，另有 12 个 .git/objects。迁移方案待用户决定。
- 16:30 leafkit（第 3 层）交付：Root 复核 ACCEPT-WITH-NOTES（缺口见 LEAFKIT-HANDOFF.md），leafkit 会话已停。框架就绪。
- 16:30 复核待审叶（lk verify）：WorldGenTerrain、Gnome 阶段 1、BowUse v2、HomelessNpc rev2 为 REJECT，RainNpcs 为 INCOMPLETE，原因都是哈希或绑定过期（BowUse、Gnome 的回放仍 PASS），需重新发布。
- 主会话 A 上下文 70%，退休；旧叶会话全部退休。第一批恢复方案见 WAVE1.md（10 个新会话），等用户确认后启动。

## 18:13 第 2 代 Root
  - 未下载文件按目录分：formalization/.lake 69370、build/history 46158、build/reusability 8482、research/upstream 4992、build/verification 555、venv 409；源码约 100 个；.git 里有 12 个松散对象、3 个日志、5 个 hook 样例。
  - 不可再生、只在 iCloud 里的主要是 build/history、reusability 和 verification。
  - 下载循环继续跑（最多 40 轮），等用户决定是否再重启。
- 注意：build/history 是当初有意保留的（DELETED-2026-11-20.json 里记为 keptHistory），不可再生，现在只存在于 iCloud 原目录。删除 iCloud 原目录前必须先问用户这部分怎么处理。
- 21:00 iCloud 同步已由用户关闭。看门狗改为 v3 并重新启动（后台循环）；launchd plist 已写好，等用户确认后安装。ICLOUD-OFF-CHECKLIST 已标为完成。
- 22:1x 用户经第 1 代 Root 转达“清理完了，开始工作”。复查框架：leafkit verify town-npc-spawn 仍是 ACCEPT-WITH-NOTES，回放 390295 次比较全部相等（只缺证据文件 replay.log）；registry 的 next-batch 还在。额度：5 小时 5%，每周 46%；磁盘剩 474GiB。这一回合是别的会话唤醒的，不能开会话，等用户在本会话确认 WAVE1。

## 派工规则补充：任务收尾的数据评估（用户长期规则，22:2x 经第 1 代 Root 转达）
用户原话：“并且我希望在我们每个任务结束之后要删去不需要的缓存等，要对这些数据做一次评估，防止再出现今天这种情况”。从第一批会话开始执行：
1. 每份任务说明都附上 LEAFKIT.md 第 6.5 节：
   - 叶会话收尾时写 DATA-ASSESSMENT.md，把本任务的数据分成保留、删除、归档三类；
   - 删除前先写 deleted-manifest.json（路径、大小、sha256），叶内的产物用 lk gc；
   - 只删本任务自己产生的可重建产物；archive_negatives.py 绝不 import 或 exec。
2. 叶汇报必须写四项：任务前后占用、实际释放（以 df 为准，APFS 克隆删了不腾空间）、剩余、留下了什么。缺一项 Root 不验收。
3. Root 验收时：用 du 抽查叶目录，并看 DISK-STATUS。状态是 LOW（低于 20GiB）就停止派新会话，先清理；CRITICAL 时 leafkit 本身会拒绝采集。
4. Root 每个任务收尾时也做同样的评估（自己的 scratch、临时克隆、迁移残留）。
5. 任何工作目录都不放进 iCloud。
6. 删除共享或大文件仍要用户同意。叶会话按本规则删自己任务的可重建产物，这一条要用户在 Root 会话里直接确认一次，确认后写在这里。

## 22:4x WAVE1 启动（用户在本会话确认“启动”，同时确认叶会话可以按 6.5 节清理自己任务的可重建产物）
app 限制同时最多运行 5 个会话，所以前 5 个已直接开，后 5 个做成卡片等用户手动启动：
| # | 名称 | 会话 / 卡片 | 模型 |
|---|---|---|---|
| 1 | main-a2 | session-redacted | Opus |
| 2 | zombie-variants-2 | session-redacted | Sonnet |
| 3 | town-ai-homeless | session-redacted | Sonnet |
| 4 | granite-finish | session-redacted | Sonnet |
| 5 | gnome-ai | session-redacted | Opus |
| 6 | accessory-gaps | 卡片 session-redacted | Sonnet |
| 7 | rerelease-terrain-rain | 卡片 session-redacted | Sonnet |
| 8 | rerelease-bowuse | 卡片 session-redacted | Sonnet |
| 9 | floating-eye | 卡片 session-redacted | Sonnet |
| 10 | dunes-ocean-sand | 卡片 session-redacted | Sonnet |
- AccessoryMovement 的幸存负控 ceiling-stop-0.02：Root 决定接受为在原定范围内不可达，不扩展到斜坡。
- 主会话 A 已从 retireQueue 移出，由 main-a2 接替。
- 22:1x 用户点开了后 5 张卡片：
  - accessory-gaps：session-redacted
  - rerelease-terrain-rain：session-redacted
  - rerelease-bowuse：session-redacted
  - floating-eye：session-redacted
  - dunes-ocean-sand：session-redacted

  WAVE1 的 10 个会话全部在跑。（前面几条写的“22:4x”时间有误，实际约 22:0x–22:1x。）
- 用户决定：
  - 看门狗暂不装 launchd：“看门狗有动作了再运行”，用户记得交给过 MacOps。MacOps 的 local.macops.watchdog（launchd，每 5 分钟）已在监控 ~/Lean4Terria/.lake 大小和 Root 换代，但不写 DISK-STATUS。root-watchdog.sh v3 目前是后台循环进程（pid 19751），Mac 重启后要手动重启，或请 MacOps 统一接管。
- 22:2x 用户决定看门狗“交给MacOps统一管”。已把脚本、plist 和后台进程 pid 19751 的情况发给 MacOps，等它回报接管方式。
- 22:2x MacOps 已接管看门狗：DISK-STATUS 和兼容链接改由 MacOps 的 scan.py 写（launchd local.macops.watchdog，每 120 秒，开机自启），配置在 ~/MacOps/config/watchdog.json。临时进程 19751 已停。root-watchdog.sh 只作手动备用，已在文件头注明；local.lean4terria.root-watchdog.plist 留作备用，未安装。
- 22:3x **Gnome 阶段 1 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 141 个哈希核对通过，其中 12 个证据已由 gc 归档；双架构回放 PASS（5000 条记录、18773 项检查、生下 81 只侏儒）；18 个负控全部检出，抽查重跑 3 个，tier float 达标；扫描只有 1 处 Float64 提示。
  - 数据评估合规：有 DATA-ASSESSMENT.md 和 deleted-manifest.json；叶目录从 833M 降到 78M；df 实际释放约 645MiB。
  - 阶段 2（AI_003 的 624 个分支）没做，检查点在 CHECKPOINT-stage2.md，IL 在 stage2/il/，需要新开一个 Opus 会话。gnome-ai 会话（session-redacted）的任务结束，不再派活。
  - 宿主坑：Mono 上调用 NewNPC 之前，要先在 dedServ=true 下触发一次 TownNPCProfiles 的静态构造器，否则会抛 TypeInitializationException。
- 22:4x main-a2 报告：
  - S03、S04、S06、S08 的 B-ZONE 已开；S06 是 potionbuffs-state/air/dispatch/update 四个区，S08 是 bossspawner-dispatch；`lake build Lean4Terria.OriginalSession` 通过；S07 仍 ON HOLD。
  - G02 和 S00–S05 的冻结在进行中：冻结构建 g02-frozen-build 已完成，全量测试和 tests-player 没有漂移，冻结回放在跑，下一步是调用方负控。
- 已提出新 B 会话卡片 main-b2（Opus，由 B 接线 S03/S04/S06/S08），等用户点开启动。
- main B（session-redacted）有了接替会话后，从 retireQueue 移出。
- 22:5x **BowUse v2 rev 2 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 166 个哈希核对通过；双架构 4 组回放 PASS（silent 27 例、audio 14 例）；29 个负控全部检出，抽查重建 3 个，tier float 达标；扫描没有提示。另有 692 个值未绑定，作为提示记录。
  - 之前 REJECT 的原因：正式源其实没改（9df16522…），是 v1 适配器绑定到了 b07，加上 v2.0 的 RELEASE 用裸文件名作哈希键，bow-use 和 bow-arrow-audio 的文件撞了名。现在的 RELEASE 改用完整路径，适配器已重写。
  - 数据评估合规：两个叶的私有 APFS 字节从 12.55G 降到 6.44G，实际净释放约 6.1G。
  - 后续：bow-arrow-audio（PlayerArrows v2 的证据，7.2G，其中私有 3.8G）没有 leafkit/1 的 RELEASE，所以 lk gc 跑不了；它的 RELEASE 可能有同样的裸文件名键问题。放进第 2 批：PlayerArrows v2 按 leafkit/1 重新发布，再跑 gc。
  - 这个会话误删过空的共享目录 leafkit/scratch，已重建。
- 23:0x main-b2（session-redacted）上下文到 40%，已收尾。
  - S03（弓的音效分割点、PlayerArrows 命中音）、S06（药水效果）、S08（召唤克眼的门控和白天分支）已在 B-ZONE 里接好，但还没验证，所以没写 DONE 行。
  - 构建卡在 main-a2 正在改的区外代码：Session 第 929 行 `let scoped`、第 3034 行 `bossChats`。
  - 交接步骤在 .lake/main-b/COORDINATION.md 末尾：A2 编译修好后复跑 Desktop 构建；在正式入口重跑叶语料；跑 dev 回归、full test、tests-player；接 Item_5 音效和 placeEyeOfCthulhu。
  - 已提出卡片 main-b3，要等 main-a2 的 Session 能编译后再启动。
- 23:1x **AccessoryMovement 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 359 个哈希核对通过；10 组回放 PASS（5 个种子，两种架构），零失败零拒绝；42 个负控中 39 个检出，2 个声明等价，1 个洞（ceiling-stop-0.02，按 Root 的决定接受为不可达）；tier float 达标。
  - REVIEW.md 的 3 个缺口都已补上；straddlesBinade 拒绝已去掉。叶目录从 13.36G 降到 4.7G，私有字节至少释放了 11G。
  - **S07 可以恢复接线**：通知 main-b3（启动后），代码在 .lake/main-b/accessories/WITHDRAWN-…。
  - legacy 的 negatives-run1/2/2b（570M）：已请该会话按 6.5 节删掉可执行文件，保留源码、results 和日志。
  - leafkit 待修：release 把声明的洞记作 SURVIVED，verify 记作 HOLE，计数对不上，会在 verify 报“negatives claim SURVIVED=3 but results have 2”。凡是有 holes 的叶都会遇到。放进第 2 批的小修。
- 23:2x AccessoryMovement 的 legacy 负控清理完成：删除 76 个 build-products.tar.zst，df 实际释放约 565MB，有清单 deleted-manifest-legacy-negatives.json；verify 仍是 ACCEPT-WITH-NOTES。整个任务私有字节至少释放 11.62G，叶目录现在 4.4G（私有约 0.22G）。会话 session-redacted 的任务结束。
- 23:3x **DunesOceanSand 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 163 个哈希核对通过；双架构回放 PASS（60 个原版世界、lerp 24000）；21 个负控中 18 个检出，2 个等价，1 个洞；tier 实际按 float 定（正式源用 Float），比 registry 建议的整数档更严。
  - 叶目录收尾时 22M，有 gc 归档，以及 DATA-ASSESSMENT 和 deleted-manifest。
  - 坑：(int)NaN 在 arm64 上是 0，在 x86_64 上是 int.MinValue，所以两种架构的语料不同。
  - worldgen-pass 模板已补齐（.lake/leafkit/templates/WorldGenPass.cs、WorldGenPassLeaf.cs、make_probe.worldgen.py），但 kit/new.py 仍会生成带 TODO 的旧探针。
  - **leafkit 小修清单（第 2 批）**：
    1. lk new 改用新的 worldgen 模板；
    2. lk il 遇到嵌套类型名会崩溃；
    3. release 和 verify 对 HOLE、SURVIVED 的计数不一致。
- 23:4x town-ai-homeless（session-redacted）上下文到 40%，两个叶都没发布，已停下。
  - TownNpcAI：回放 PASS；负控 n2 是 46 个检出、21 个幸存，全被声明成覆盖洞，verify 结果是 INCOMPLETE（float 类负控不够）；n3 可能还在后台跑。
  - **Root 决定：21 个洞不接受**，都是 AI 的核心行为，要补语料；声明为洞的最多 3 个，每个都要有 IL 依据。
  - HomelessNpc：正在转成 leafkit/1，在 Mono 上重新采集，冒烟测试 30/30。
  - 已提出接替卡片 town-npc-ai-2（Opus）和 homeless-npc-2（Sonnet）。
- 23:5x CavernEnemies 阶段 2 已发布，但 verify 是 INCOMPLETE：tier float 缺 arm64 采集，因为探针用的是 tModLoader 自带的 x86_64 .NET 8，跑在 Rosetta 下。
  - 其余都过：g-detour-800 已检出，83 个负控全部检出，9 组回放 0 mismatch。清理用 df 实测释放 1.76GiB，有清单。
  - **Root 决定 (b)**：不接受这个缺口，把探针移植到 Mono ProbeHost 并补 arm64。已提出卡片 cavern-arm64（Sonnet），granite-finish 会话写完移植要点后结束。
- 00:0x main-a2 上下文到上限，已收尾。
  - **G02 起步包和 S00–S05 冻结**：Root 接受为候选（ACCEPT-WITH-NOTES）。冻结回放 84/85，唯一不过的 death_lava_coins 已声明为边界；caller negatives 13 个中 9 个检出，4 个洞超过“最多 3 个”的规则，交给 main-a3 补采集。full test 和 tests-player 都通过。
  - 克眼已接入（State.placeEyeOfCthulhu 已交给 B），S09、Item_5 已完成。
  - TownNpcSpawn 和 WiringSwitches 还没接。清理按 statvfs 释放 2428MiB。
  - **发现**：冻结构建的 setup JSON 经旧别名 ~/Documents/ChatGPT/Lean4Terria 指向 live oleans，所以迁移后跑的负控可能无效（G02 的第 1 轮已作废，第 2 轮有效）。已请 leafkit-fixes 让 negatives、verify、rebuild-control 拒绝这类 setup。
  - 已提出卡片 main-a3（Opus）。
- **leafkit 小修验收通过**：lk new 改用 worldgen 模板、lk il 修好嵌套类型、HOLE 计数统一；test_kit.py 14 项 OK。leafkit 的共享 cache 约 5G，是否 gc 以后再定。
- 00:2x **leafkit 补丁 2（冻结 setup 的旧别名）验收通过**。新增 `lk setup-audit`；negatives 和 rebuild-control 遇到不合格的 setup 先拒绝，verify 记为 REJECT；测试 22 项 OK。
  - Root 全量审计了所有叶：有不合格 setup 的是 8 个旧叶，basic-ground-effects-audit、candle-hammer-audit、candle-placement、candle-removal、held-item-light、night-enemies（19/117）、pickup-sound、tile-hit-effects。
  - 它们的负控结果都是迁移前（11-18、11-19）跑的，当时旧别名就是真实路径，所以**已发布的结论仍然有效**。night-enemies 在 11-20 12:44 改过的只是清理清单，没有重跑负控。
  - 影响：这 8 个叶以后用 verify 或 rebuild-control 重跑负控时会被拒，需要先按 bound-build.py 的修法重新冻结 setup。放进 WAVE2 作为维护项，低优先级。
- 00:3x main-a3（session-redacted）和 player-arrows-v2（session-redacted）已由用户启动。夜里新出的卡片留到早上由用户统一处理；以后报“待点开的卡片”之前，先用 list_sessions 核对。
- 00:5x **PlayerArrows v2 rev 2 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 202 个哈希核对通过；双架构回放 PASS（39 例）；31 个负控全部检出，抽查从 gc 归档重跑了 3 个；tier float 达标。BowUse 复查结论不变。
  - 清理：私有字节从 3.82G 降到 2.13G（其中 1.75G 是 gc 归档），净释放约 1.7G；cache/ 删掉的 975 个文件有清单。
  - 注意事项：
    - leafkit 重建负控时，每个适配器只用一个 driver，所以 g1 变体（需要 ReplayPlayerArrows.lean）重建后可能对着错的语料检出。BowUse rev 2 也有同样的弱点，这次没有重测。
    - original-player-arrows/RELEASE.json（v2.0）没动，verify 很可能还是不过。
- 01:0x **NpcAiFloatingEye 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 239 个哈希核对通过；8 组回放 PASS（双架构，主轨迹和单次调用 s2）；25 个负控全部检出，抽查重跑 3 个；tier float 达标。
  - 12 个成员各有 5 条从出生到 660 帧的轨迹。type 116、133、170、171、180 没有转写（step 返回 none），留给家族 npc-ai:2 以后补，不在 M1 范围。
  - 叶目录 18.6M，gc 实际释放很少（大多是共享克隆）。
- 01:1x **main-b3 完成**：S03（B 侧）、S04 复跑、S06、S08 的 DONE 行都已写进 SOCKET-REQUESTS.md。
  - 入口级回放，两种架构一致：药水 12,362 帧 0 失败；弓 835+873 帧，11 次 Item_5 的音量和声道都一致；克眼白天和门控用例通过。
  - 回归：captures-2 84/85（只有 death_lava_coins）；full test 通过，tests-player 12 项通过。
  - 清理按 df 释放了 325MB，有清单。
  - main-b3 没注意到 S07 已解除 HOLD，已请它在上下文允许时接上 S07；不够就写步骤，另开会话。
- Root 上下文 43%，额度 5 小时 62%、每周 56%。
- 01:2x **Gnome 阶段 2 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 529 个哈希核对通过；回放 PASS（ai 44 个场景 11070 帧，加上阶段 1 的 spawn 18773 项检查，两种架构）；39 个负控全部检出，抽查重跑 3 个；tier float 达标。
  - 新增正式源 Lean4Terria/OriginalGnome/Ai.lean，可覆盖的分支 32/32，另有 2 个声明为不可覆盖，原因写在源码里。Gnome 完整完成。
  - 叶目录 80M→191M（主要是新语料和 gc 归档），gc 净释放下限约 122MiB。
- 01:3x main-b3 结束，没接 S07：挂接点在 A 的 OriginalSession 玩家移动里，还没有 B-ZONE。S07 的五步写在 .lake/main-b/COORDINATION.md 末尾（B3 补充）。
  - main-b3 确认了药瓶问题：喝完最后一瓶药后，原版在动画结束前仍会画手持药瓶（DrawPlayer_27_HeldItem 不读 stack），会话里是立刻清空，影响 1147/12362 帧。
  - 已请 main-a3 开 S07 的 B-ZONE，药瓶问题有余力就一起做。等 A3 开出区之后，再开 main-b4 接 S07。
- 01:4x main-a3 在 State.updatePlayer 里为 S07 开了 B-ZONE：accessory-move-begin 和 accessory-move-finish，Session 能编译。
  - A3 的 dev 回归 captures-3 是 84/85，只有 death_lava_coins；其中已包含 S09、Item_5 和 TownNpcSpawn/WiringSwitches 的接线。full test 通过，tests-player 12 项通过。
  - G02 补覆盖的采集和负控第 3 轮还在跑。
  - 已提出卡片 main-b4（Sonnet）接 S07，夜里留给用户早上点开。
- 01:5x 监视器提醒：Codex 每周 96%（这边没派过 GPT/Codex 工作）；Claude 5 小时 66%、每周 57%。
- 02:0x **HomelessNpc 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 493 个哈希核对通过；双架构回放 PASS（spawn 1500 例，40706 次比较）；70 个负控中 68 个检出、2 个洞，抽查重跑 5 个；tier float 达标。
  - Mono 采集和旧的 .NET 8 结果逐字段一致，3843/3843。清理实际释放约 0.63GiB。
  - **待用户决定**：旧版目录约 4.1G（controls-v1/run2-superseded、failed-captures、hspawn-*），先写清单 legacy-delete-candidates.json，等用户在 Root 会话里同意再删。
- 02:1x HomelessNpc 的 legacy-delete-candidates.json 已写好（532 个文件，4.27GiB），什么都没删；homeless-npc-2 会话结束。
- 02:3x **main-a3 完成；G02 起步包和 S00–S05 冻结正式接受（ACCEPT-WITH-NOTES）**。
  - 冻结回放 87/88，只有 death_lava_coins 不过（已声明为边界）；caller negatives 11/13 检出，2 个等价且有 IL 依据，没有洞；只用冻结 setup。
  - TownNpcSpawn 已接入：人口统计走 newNPC，每 tick 的 UpdatePrioritizedTownNPC 精确。CheckForHousesNearAPlayer 和 TrySpawningTownNPC 作为具名边界，因为 UpdateWorldGen 的 SwapRandom 流还没有 owner。
  - WiringSwitches 已接入（拉杆和开关的悬停、右键 HitSwitch），但现有采集里没有拉杆用例。
  - dev 回归 84/85，full test 和 tests-player 都通过。清理按 df 释放了 1.84GiB。
  - 剩下的 A 项在 HANDOVER-main-A3-20261121.md：药瓶 count-0、revolverCritChanceBonus、downedBoss1/EoCKilledToday 存档，等等。放进 WAVE2，作为 main-a4。
- 02:5x **ZombieVariants 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 516 个哈希核对通过；双架构回放 PASS；47 个负控全部检出，抽查重跑 3 个；tier float 达标。
  - 范围：阶段 A（23 个 net 的默认值、出生、24k 帧 UpdateNPC、自然出生 189 例）和阶段 B（HitEffect、StrikeNPC、掉落和旗帜）。接触伤害没有原生探针，已作为限制写明。
  - 清理：gc 的 privateBytesFreed 是 389MB。
  - 小缺陷：RELEASE 回放的 expect 只认最后一组语料那一行（frames 80），主语料那行只在 stdoutLines 里，所以 verify 只断言了最后那行。放进 kit 维护项：expect 支持多行，或要求每组语料都写一行汇总。
- 03:0x **WorldGenTerrain、RainNpcs 重新发布，验收：都是 ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - Terrain：负控 40/40 检出，main 58087 和 tenth 201 双架构 PASS。
  - Rain：负控 26/26 检出，回放计数和旧发布一致。
  - 清理：Rain 的 privateBytesFreed 3.95GB，Terrain 149.5MB。
  - Root 的决定：
    - Rain 的 gc 归档 2.1GB，先用 --all-negatives 证明能重建，再丢弃，要写清单。
    - Terrain 的 IL 转储 450MB 保留。
  - 未解决：雨夜 offFlags 的 ForestSpawn 缺口（见 rain COORDINATION.md），并入 main-a4。
- 03:2x **TownNpcAI 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 67 个负控：64 个检出，2 个等价，1 个洞（danger-range-200，附 IL 依据和检查脚本）。原来的 21 个洞里，18 个已被新的定向语料 extra 检出（122 个用例，两种架构逐字节相同）。
  - gc 的 privateBytesFreed 是 1.71GB。
  - failed-captures 118M：已批准该会话写清单后删除。
- 03:3x Rain 的 2.1GB gc 归档已删：先把归档挪走跑 --all-negatives，26 个负控全部重建并重跑，结论仍是 ACCEPT-WITH-NOTES；df 实际 +2.06GB，有清单。b1 的中间产物 138MB 已还原保留。rerelease-terrain-rain 会话结束。
- 03:4x TownNpcAI 的 failed-captures 已删：94 个文件，120MB，有清单；df 只少约 14MB，数据块和别处共享。verify 仍是 ACCEPT-WITH-NOTES。town-npc-ai-2 会话结束。
- 03:5x **CavernEnemies（含 arm64）验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 906 个哈希核对通过；27 组回放 0 不一致；83/83 检出；tier float 双架构达标。
  - 探针已移植到 Mono 6.13。Mono x86_64 和 .NET 8 对拍：7 份逐字节相同，2 份只差诊断字段。arm64 和 x86_64 对拍：差异只在 NaN 的符号上，驱动已规范化。
  - 叶目录从 4.3G 增到 9.2G（新增 18 份语料）。已批准用 APFS 克隆替换约 4.4GB 的逐字节重复语料（sha256 不变），要写清单。
  - **第一批 10 个会话加上它们的接替，全部完成。**
- 04:0x 第 2 批卡片已提出（留给用户早上点开）：main-b4 session-redacted、proj-ai-14 session-redacted、npc-ai-64 session-redacted、wavy-caves-ice session-redacted。main-a4、add-buried-chest 等等前面这些开起来、额度允许时再提。Root 上下文 47%，额度 5 小时 7%、每周 58%。
- 04:1x CavernEnemies 的 APFS 克隆去重完成：df 实际释放约 4.35GiB，verify 仍是 ACCEPT-WITH-NOTES，有 dedupe-manifest.json。cavern-arm64 会话结束。第 1 批的会话全部结束。
- 06:xx 用户早上点开了 proj-ai-14（session-redacted）。**ProjAiStyle14（proj:50 Glowstick）验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only）。
  - 24/24 检出，0 个洞，0 个等价；8 组回放双架构 PASS；setup-audit 干净。叶目录 10.9M。
  - 经验：连续的直接调用用例复用同一个场景，采集时间从约 1 小时降到约 20 秒/架构。可以写进 LEAFKIT 常见坑。
- 07:xx **WavyCaves+IceBiome 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only；会话 session-redacted）。
  - 双架构 31/31 个原版世界 PASS；34 个负控检出，2 个洞有依据；setup-audit 干净。
  - pass 015 整图逐位一致；pass 014 只在 Don't Starve 种子下运行，KillTile 的调用序列和 RNG 精确，但 KillTile 本身是 callee、没有转写，所以接入时要提供真正的 killTile。
  - 叶目录 174M（两份 82M 语料）。第一次中止的采集（约 1.2G）提前删了，没写清单，DATA-ASSESSMENT 里有说明。
- 07:xx **NpcAiStyle64 验收：ACCEPT-WITH-NOTES**（Root 独立跑了 lk verify --read-only；会话 session-redacted）。
  - 成员 355、358、654、677；64/66 检出，2 个等价（附穷举的 C 检查），0 个洞；8 组回放双架构 PASS；setup-audit 干净。叶目录 26.7M。
  - 宿主经验：每个探针用例都要重置进程级静态量（如 Main.netMode）；pkill 采集进程后，要连带杀掉 LeafProbe 子进程。
- 更正：上面几条写成 06:xx、07:xx、08:xx 的时间不对，实际是 11-21 02:00–03:21。卡片是用户在 02:00 左右点开的。
