# 地牢史莱姆正式会话接入

NPC 71 已接入原版世界预览的共用 NPC 槽。包括正式刷怪、按槽序更新、玩家接触、木剑受击与死亡、金钥匙与钱币掉落拾取、旗帜 107 计数和存档往返。规则、随机流与玩家接触管线复用已验证的[独立模块](../../../Lean4Terria/OriginalDungeonSlime.lean)和[原版对照](../REPORT.md)。运行时不读取任何原版记录。原版只作为对照：本目录每次比较都从正常 `startArchive` 和 `step` 入口出发，逐刻把正式状态与原版状态并列核对。

## 共享文件改动

完整差异见 [shared-files.diff](shared-files.diff)，共 55 行新增。

- `OriginalCombat.lean`：
  - 新增 `Actor.dungeonSlime` 及其 `dungeonSlime?` 访问器，`typeId` 为 71。
  - 命中入口用 `toCombatNpc`，写回用 `applyHit`，玩家攻击记归属。
  - 接触走 `OriginalDungeonSlime.contact`，即愤怒骷髅的玩家接触管线。
  - 受击效果为 type 4 史莱姆尘粒，致死时调用 `dropLoot`（金钥匙、钱币、心与星）。
  - 新增 `dungeonSlimeBanner` 状态，有玩家交互时才计数，与 `NPCLoot` 的 `GetWereThereAnyInteractions` 门槛一致。
  - 新增 `dungeonSlimeSounds`（`.hit` / `.killed`），每刻在 `updateProtectedSpawnSlots` 清空。
  - 槽循环中按 34 像素帧高调用 `OriginalDungeonSlime.update`，叠加附近权重。槽位失活即原版退场。
  - 向导木箭命中也按史莱姆尘粒处理。
- `OriginalForest.lean`：`applySpawns` 把 71 放入 `firstSpawnSlot`。`OriginalForestSpawn` 原本已在 `IL_425d` 选出 71。
- `OriginalSession.lean`：`startArchive` 从存档读取旗帜 107，`saveProgress` 写回旗帜 107。

### 老人改动（`OriginalCombat.lean:677`）

原版 `AI_007_TownEntities` 在 `IL_0eb6` 处理骷髅王已被击败（`downedBoss3`）的情况：老人本次普通更新结束时设置 `ai[3] = 1`，这与 Curse 的标记相同。下一次更新时，老人通过已有的 `retireOldMan` 分支退场。此前共享居民模块对这种情况抛出 `worldState` 边界，正式会话在槽 0 停住。

现在槽循环在这种情况下改用 `downedSkeletron := false` 调用居民更新。该标志在居民模块里只用于这一处边界判断。更新后给老人加上 `curseMarked`，下一刻走现有退场路径。

- **实际边界**：只影响加载时已击败骷髅王、但存档里仍有老人的世界。原版里这样的老人会在第 2 刻消失；真实的战后存档本来就没有老人。老人退场时，桌面客户端会生成 5 个碎片，消耗 10 个随机数；专服宿主不会。因此第 2 刻的 `UpdateNPCs` 随机表与专服采集不同，这是两种宿主本身的差异。验收所用世界改为原版自己保存的战后档（见下文），存档里已经没有老人，这条路径不在对照窗口内。森林 5,857 帧回归里骷髅王未击败，不触发这条改动，结果见下。

### 机械师差异（Codex 模块，未修改）

在旧夹具的站位 (3246, 566)，正式会话前 708 刻与原版逐刻一致，包括 4 次自然出生。第 709 刻，槽 1 中被绑的机械师（第 43 刻出生）在原版里被敌对 NPC 碰到。原版的友好 NPC 会走 `GetHurtByOtherNPCs`，机械师受伤并被击退，Y 坐标从 9706 变为 9704.875，随机流随之改变。`OriginalDungeonMechanic.advance` 没有实现被其它 NPC 伤害，所以正式会话的位置和 `UpdateNPCs` 表从这一刻起不同。

- **实际边界**：只发生在被绑机械师与敌对 NPC 重叠时。差异的第一个字段和第一刻都记录在 [session-replay.log](session-replay.log)。地牢史莱姆本身不抽 `Main.rand`，但共享 NPC 随机流此后不再逐位可比。
- 另一个边界是愤怒骷髅撞上关闭的门（原版的门交互，正式模块报 `closed-door interaction`）。在 (3438, 713) 的原始夹具上，第 871 刻触发。

## 夹具

所有夹具都由原版程序在私有沙箱宿主中生成，然后保存。Lean 端读取的是同一份文件。

| 文件 | 生成方式 |
| --- | --- |
| [post-skeletron.wld](post-skeletron.wld) | 种子 42 完整小世界的私有副本，置 `downedBoss3`。原版读档后运行 2 次 `UpdateWorld_NPCs`，老人按原版退场，然后 `WorldFile.SaveWorld` 保存，得到普通的战后存档。[生成脚本](make_fixture.py) |
| [post-skeletron-open.wld](post-skeletron-open.wld) | 同上。另外由原版 `WorldGen.KillTile(..., noItem)` 移除站位房间两侧 (3388, 708) 和 (3451, 708) 的两扇关闭的门，绕开骷髅未接入的门分支 |
| [gui-post-skeletron-spawn.wld](gui-post-skeletron-spawn.wld) | 同上，并由原版把世界出生点设为 (3438, 713) |

自然出生对照的会话夹具：

- 角色站在指定地格，坐标为 `(x*16-2, y*16-42)`，速度为 0，`fallStart` 取当前地格，免疫时间 1,000,000 刻。专服宿主没有战斗文字字体，也不能走死亡后的相机流程，所以用免疫避免接触触发 `Player.Hurt`。
- 移动后做一次场景扫描。
- 无输入。
- 宿主不运行液体、物品、尘粒、碎片和联网阶段。
- 宿主的本地玩家是槽 1，桌面是槽 0。比较 `target` 时把 1 映射为 0。

## 结果

| 对照 | 结果 |
| --- | --- |
| [自然出生正式回放](session-replay.log)，`post-skeletron-open.wld`，站位 (3438, 713)，1,680 刻 | `startArchive` 后的每刻 `step` 都与原版一致。核对的内容：玩家位置、速度、免疫、生命、AFK 计数，`SpawnNPC`、`UpdateNPCs`、`UpdateTime` 的完整随机表，刷怪锚点和槽号，前 60 槽的占用、netID、坐标（共 2,943 次），以及地牢史莱姆的全部状态。第 638 刻大骨骷髅 −14 生成于槽 1，锚点 (53912, 11472)。**第 1,461 刻地牢史莱姆自然生成于槽 2**，锚点 (53656, 11504)，即地格 (3353, 719)，之后连续核对 220 次更新。第 1,681 刻原版刷出诅咒骷髅 34（尚未接入），对照在此前结束 |
| 同一回放在 `gui-post-skeletron-spawn.wld` 上 | 原版出生刻、槽号一致，正式会话 1,680 刻全部通过 |
| [正式受控战斗](combat-session.YmqmQA9m/session.log) | 世界由正常导出器写入旗帜 49 杀，再经 `startArchive` 读回。角色 500 生命，持木剑。非致死：生命 150 → 146，1 次受击音，3 个 type 4 尘粒，史莱姆在 120 刻内接触玩家 3 次，玩家生命 500 → 413，旗帜不变，不掉钥匙。致死：生命为 1 的史莱姆被一剑击杀，当刻掉落金钥匙 1、银币 2、铜币 11、魔力星 1。旗帜 50 杀、1 次领取资格、新标记。向右走 60 刻拾起钥匙与钱币 |
| [原版读回](readback-8lk0x4_y/readback.json) | 正常导出的世界与角色由原版 1.4.5.8 载入：`downedBoss3`、旗帜 107 为 50 杀和 1 次领取资格，角色 500/500 生命，背包有木剑、铜镐、铜斧、金钥匙 1、铜币 11、银币 2。角色明文由 `/usr/bin/openssl` 按原版固定 AES 密钥加密，并解密回来比对一致。`lean --run` 无法调用加密 extern，这是唯一的工具替代 |
| [回归](regression.log) | 暗黑施法者正式槽循环 20 阶段、施法者与水球接触 24 例、愤怒骷髅正式接触 48 例，以及**森林开场 5,857 帧正式回放**（含 `UpdatePlayers` 的四条完整随机表）全部通过 |
| 独立模块 | 未改动。[results.log](../results.log) 10,404 次更新、[combat-results.log](../combat-results.log) 673 例仍然有效 |

原版运行前后 Steam 中的 `Terraria.exe`、`TerrariaServer.exe` 和种子世界源文件 SHA-256 均不变。本目录 11 次运行全部有记录，夹具与输出中没有符号链接，没有打开窗口。

## GUI 验收

- 世界：[gui/Dungeon-Slime-GUI.wld](gui/Dungeon-Slime-GUI.wld)，即原版保存的战后档：出生点在地牢 (3438, 713)，房间两扇门已移除，旗帜 107 为 49 杀。
- 角色：[gui/Dungeon-Slime-GUI.plr](gui/Dungeon-Slime-GUI.plr)，500 生命，快捷栏 1 为木剑。
- 校验和：[gui/SHA256SUMS](gui/SHA256SUMS)。

```sh
fixture=~/Documents/ChatGPT/Lean4Terria/.lake/original-dungeon-slime/production/gui
cp "$fixture/Dungeon-Slime-GUI.wld" "$fixture/Dungeon-Slime-GUI.plr" /path/to/private-qa/
Lean4Terria.app/Contents/MacOS/lean4terria \
  --original-world /path/to/private-qa/Dungeon-Slime-GUI.wld \
  --player /path/to/private-qa/Dungeon-Slime-GUI.plr \
  --export-world /path/to/private-qa/Slime-After.wld \
  --export-player /path/to/private-qa/Slime-After.plr
```

- 进入后角色站在 (55006, 11366)，即地格 (3438, 713) 的地面。原版在不按键、玩家免疫的条件下，第 638 刻在锚点 (53912, 11472) 生成大骨骷髅，**第 1,461 刻在锚点 (53656, 11504)（地格 (3353, 719)）生成地牢史莱姆**，进入槽 2。出生点在角色左侧约 85 格的屏幕外。在对照的 220 刻内，史莱姆朝向角色（direction +1），但只向右移动约 2 格。它一直不在屏幕上，计时从 936 降到 717，若始终离屏会在约 717 刻后按原版退场。GUI 验收要看到它，需要向左走近。
- GUI 角色没有免疫。大骨骷髅走到身边造成伤害和击退后，角色位置会改变刷怪选址，出生刻可能偏离 1,461。想复现确切的刻数，需要在骷髅接触之前站立不动。
- 木剑击杀后应看到金钥匙与钱币掉落，拾取后，F5 导出的世界应为旗帜 107 计 50 杀、1 次领取资格。可用以下命令让原版读回：
  ```sh
  python3 -B -I .lake/original-dungeon-slime/production/readback.py DIR
  ```
  它读取 `DIR/Slime-After.wld` 和 `DIR/Slime-After.plain`；要读加密角色，请先把它解密为 `.plain`。

## 桌面字段（主会话已接）

- 绘制：每个 `Actor.dungeonSlime` 先画 `keySprite`（`Item_327`，14×24，环境光原色），再画 `bodySprite`（`NPC_71`，44×34 帧，`litColor` 按 alpha 60 变暗，`spriteDirection == 1` 时翻转）。`Slime.frameY` 是像素单位的 `frame.Y`（0 或 34），`bodySprite` 直接把它作为源矩形 Y，绘制端不需要再乘 34。此前的乘 34 缺陷及修正见[独立报告](../REPORT.md#绘制单位修正)。
- 声音：`combat.dungeonSlimeSounds` 中 `.hit` 对应 `NPCHit1`，`.killed` 对应 `NPCDeath1`，每刻在会话开头清空。
- 粒子：命中与死亡的 type 4 尘粒进入 `combat.guideDust`，由现有的 `dust.advance` 推进，带 NPC 的 alpha 60 和颜色 (0,0,0,0)。

## 复跑

```sh
p=.lake/original-dungeon-slime/production
python3 -B -I $p/session_capture.py --world $PWD/$p/post-skeletron-open.wld --player 3438 713 --frames 1680
bash $p/session_replay.sh $PWD/$p/session-3438-713-2b0j5z4x
bash $p/combat_session.sh
python3 -B -I $p/readback.py $PWD/$p/combat-session.YmqmQA9m
python3 -B -I $p/make_fixture.py --out NEW.wld --kill-doors 3388 708 3451 708 --spawn 3438 713
```

`build.sh` 在私有目录中依次编译 `OriginalDungeonSlime`、`OriginalCombat`、`OriginalForest`、`OriginalSession` 和 `OriginalSkeletronPresentation`，不写入共享构建产物。

## 仍未覆盖

- 被绑机械师受敌对 NPC 伤害、愤怒骷髅的门交互、诅咒骷髅 34。这些限制了与原版连续逐位对照的窗口长度。
- 液体、骷髅王未击败的 FTW 或无地表世界的掉落门槛（`LootWorld` 已实现，正式战斗按普通战后世界调用）、困难模式。
- 致死接触后的墓碑：沿用共享的死亡流程，本轮未专门测试。
