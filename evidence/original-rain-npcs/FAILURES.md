# 失败、诊断与废弃记录

所有目录都保留，没有删除任何文件。

## 原版宿主（`capture_mono.py` + `RainProbe.cs`）

### 早期采集失败（第一份语料之前）

目录：mono-arm64-5usfrt5n、87p1081g、cbjn8vb_、hmy0invs、ms27_0ba、svsp4emd。依次遇到并解决的问题：

1. **`NewNPC` 抛出 `TypeInitializationException`。** Mono 在 JIT `GiveTownUniqueDataToNPCsThatNeedIt` 时会运行 `TownNPCProfiles` 的类型初始化器，而 `LegacyNPCProfile` 在 `dedServ` 为假时读取 `Main.Assets`。处理：在临时的 `dedServ=true` 下先运行一次该初始化器，再恢复为假。
2. **`FindFrame` 的 NRE。** 处理：提供 NPC_223/224/225 的贴图资源，只带 xnb 的实际尺寸（见 `xnb.txt`）。
3. **字段类型不符。** `rainTime` 是 double，`maxRaining` 是 float。处理：改用 `Convert.ChangeType`。
4. **两处 csc 错误。** 处理：未声明的局部变量改为声明；与外层同名的局部变量改名。

### 有效采集与诊断运行

| 目录 | 结果 | 说明 |
|---|---|---|
| mono-arm64-uvhonnnv | 11 个逐帧用例 | 第一份逐帧语料 |
| mono-arm64-f8okufei | 11 个用例 + 附加数据，有缺陷 | 回放发现僵尸和雨伞史莱姆全部一致，飞鱼第 2 帧 `ai0` 不一致。附加数据有三处问题：<br>① −54/−55 在第 50 次击杀时，横幅公告触发 `ChatMessageContainer` 的 NRE；<br>② 接触用例的 NPC 快照是空的：`NewNPC` 把 `spawnSlotProtected[slot]` 设为 2，而探针不跑游戏循环、从不递减，200 次出生后槽位全部被保护，`NewNPC` 返回 200；<br>③ 自然出生 6000 帧都是 0：360 格宽的世界整体被判为海洋/海滩，而且 `worldSurface` 等于地面行 |
| mono-arm64-bp0j49dp | 失败 | 1.4.5.8 中 `NPC.killCount` 不存在。击杀计数在 `BannerSystem.killCount` |
| mono-arm64-gra89uw5 | 中止（−15） | 我自己停的：跟踪帧会让 `player.nearbyActiveNPCs` 一直累加（原版由 `Player.Update` 每帧清零），之后每帧都是 tooManyNPCs |
| mono-arm64-ztaqga6d | 只采了自然出生 | 第一次采到雨天自然出生。但所有出生都嵌在地面下一格，原因是只调用了 `Initialize_TileAndNPCData1`，`tileSolid` 只填了 187 项，草皮（2）不是实心的 |
| mono-arm64-qq_dx46n | **仅诊断** | `fish-chase` 每帧记录 `CanHit`、玩家 `wet` / `dead`。`CanHit` 一直为真，说明 IL_25ed4 之后是 `brfalse` 跳到递减分支，即视线畅通时重置为 90，Lean 的条件写反了 |
| mono-arm64-inpjjsut | **仅诊断** | 嵌入地面出生：泥土上会上台阶，“草皮”上不会，由此定位到上面的 `tileSolid` 缺项。补调 `Initialize_TileAndNPCData2`（其他已发布探针也这样做） |
| mono-arm64-_e9uavq3 | 14 个用例 + 附加数据 | 逐帧、受击、击杀、接触全部 PASS。自然出生还有两个探针问题：<br>① 前面用例的 NPC 死亡/消失置了 `NPC.noSpawnCycle`，Natural 的 Reset 没清，夜间第 1 帧 0 样本；<br>② 跟踪目标用了 `FirstOrDefault`，没有雨天 NPC 时默认槽 0，跟踪到了旧 NPC。修正后重新采集正式语料 |

## 私有构建与回放

- **TASK 路径**：`.lake` 改为指向 `.lake.nosync` 的符号链接之后，`private_build.py` 改用 resolve 后的路径。
- **b09 首次运行**：期间 `.lake` 符号链接被改名为 `.lake 2`，构建脚本在原位置用 `mkdir` 建出了一个真实的空目录树 `.lake/original-rain-npcs/builds/b09`。确认里面 0 个文件后，我用 `rmdir` 撤销了自己建的这几层空目录，不涉及任何文件。之后 `private_build.py` 直接使用 `.lake.nosync` 真实路径，这也是 Root 的要求。
- **b02**：`Npc` 没有 `Inhabited` 实例，改用 `zip`。
- **b04**：`single` 没有 open。
- **b05–b07**：自然出生对照时，发现已发布 `OriginalForestSpawn` 在雨夜成为边界（见 INTERFACE 的集成缺口）。回放驱动用 `resumeRainyNight` 续接。
- **b09**：引入 `OriginalNightEnemies` 后，根命名空间的 `World` / `Player` 遮蔽了绿史莱姆的同名类型。处理：在本模块中定义 `abbrev`。
- **b11**：受击、死亡、掉落、接触在 `_e9uavq3` 上一次通过。
- **b12**：`args[1]?` 的类型推断失败，加上类型标注。
- **b13**：回放驱动的正式构建，失败时以非零退出，可写摘要 JSON。

## 正式语料与负控

- mono-arm64-m2turv9v、mono-x86_64-tcc7vjok：正式语料，逐字节相同；b13 回放 PASS。
- 负控 r1（26 个变异，正式语料）：26/26 DETECTED，无存活，无需第二轮。
