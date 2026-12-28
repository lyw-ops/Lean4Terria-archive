# 弓与箭的可听音效：与原版 1.4.5.8 的逐位对照

本目录是 `OriginalBowUse` 和 `OriginalPlayerArrows` v2 的有声证据，由 Root 应主会话 A 的要求追加。两个模块的接口说明见各自的 `INTERFACE.md`，绑定的哈希见各自的 `RELEASE.json`（v2，内含 `previousRelease` 指向 `RELEASE.v1.json`）。

## 原版路径

1. **使用音效。** `ItemCheck_StartActualUse` IL_013c..0153 调用 `PlaySound(item.UseSound, Center, item.useSoundPitch, 1f)`，进入 `SoundEngine.PlaySound(LegacySoundStyle, …)`（取一个 `SoundStyle._random` 样本），再进入 `LegacySoundPlayer.PlaySound` 的 type 2 分支。style 5 不在豁免名单里，所以会：
   - 停掉上一个 Item_5 实例；
   - `CreateInstance`；
   - 设置音量和声像；
   - 音高取 `Main.rand.Next(-6, 7) × 0.01`（IL_0730）。

   这一步发生在 `TryStartUse` 成功之后、射击的弹药掷骰之前。
2. **NPC 受击与死亡音效。** 与近战共用 `StrikeNPC_Inner`：HitEffect 之后是 `HitSound`，`checkDead` 中在 NPCLoot 之前是 `DeathSound`。音高 `Next(-10, 11)` 由已发布的 `OriginalNpcSound` 处理。
3. **箭的 Kill。** `Projectile.Kill` IL_12736 调用 `PlaySound(0, (int)X, (int)Y, 1)`，即 Dig 音效（int 重载，不取 `SoundStyle._random` 样本），之后才是 10 个 7 号尘。可听时抽取 `Next(3)` 变体和 `Next(-10, 11)` 音高。

## 原版宿主

- **基础**：与 BowUse 相同（Mono 6.13 克隆，未修改的 Terraria.exe 克隆，沙箱运行，前后核对哈希）。探针 `AudioProbe.cs` 是 `BowProbe.cs` 的副本。
- **录音设备**：与已发布 NightEnemies 证据的方法相同。`AudioPatch.cs`（Mono.Cecil，用 tModLoader dotnet 运行）只改写私有的 FNA.dll 克隆：
  - `SoundEffect.CreateInstance`；
  - `SoundEffectInstance` 的 Play、Stop、Pause、Resume、Dispose；
  - Volume、Pan、Pitch 的访问器。
  
  这些调用会回调探针，记录每个 voice 操作。
- **Terraria 部分**：Terraria 的 `LegacySoundPlayer` 原样运行，载入的声音资源只有状态，没有音频数据。`capture.json` 记录了 `terrariaExeUnmodified: true`。
- **记录内容**：每帧分别记录 ItemCheck 阶段和投射物阶段的 voice 操作和完整随机流；每个用例记录相机中心、`MaxWorldViewSize`、衰减距离和 `soundVolume`。

## 结果

正式语料：arm64 是 `mono-arm64-scuukt3i`，x86_64 是 `mono-x86_64-uhaapfv9`，两份逐字节相同（446d14f6…）。回放 `ReplayAudio.lean`（绑定构建 rel-audio）的结论：

> PASS 14 cases, 999 ItemCheck frames, 18 shots, 15 audible use sounds, 3 silent use sounds, 13 projectile-phase voices, 1036 raw samples, 285 end-to-end projectile ticks, 26329 field checks

| 用例 | 原版结论（Lean 逐位一致） |
|---|---|
| 弹药药水 / 全部节省标志 | 每帧的 `Next(3)` → Item_5 音高 → 1 到 7 个弹药掷骰 |
| 连射两次 / 全部节省标志连射三次 | 第二次先 stop 上一个 Item_5 实例再 play，不抽随机数 |
| 按住 70 帧 | 只在开始使用时播放一次 |
| 玩家在左侧 600 | 声像截到 −1，音量 0.315 |
| 玩家远在 5200 | 听不到，不抽随机数 |
| `soundVolume` 为 0 | 不抽随机数 |
| `soundVolume` 为 0.5 | 音量减半 |
| 射中史莱姆不致死 | NPC_Hit_1 → Dig |
| 致死（生命 2） | NPC_Hit_1 → NPC_Killed_1 → NPCLoot（391 个样本）→ Dig |
| 两次命中 | 第二次受击先 stop 上一个 NPC_Hit_1 实例 |
| 抛物线落地 / 远处射回 | Dig 的变体和音高 |

v1 的静音语料（BowUse 27 例、PlayerArrows 39 例，arm64 与 x86_64）用原发布的回放驱动（逐字节相同的克隆）在 v2 源码上重放，全部 PASS。

## 负控

- **r1**（有声语料）：14 个声音变异，**14/14 检出**。
  - BowUse 6 个：不播放、音高范围、位置在脚下、声像不截断、音量不乘 `soundVolume`、移到射击之后。
  - PlayerArrows 8 个：受击缺失、死亡缺失、死亡晚于掉落、Kill 声音缺失、Kill 声音晚于尘、变体不抽、音高范围、位置不截断。
- **g1**：两个模块 v1 的各 23 个负控在 v2 源码上、对 v1 静音正式语料重跑。PlayerArrows 有两个变异的原文含 `kill step`，现在是 `kill ctx step`，按同一变异机械改写后执行，名字后注 `(kill ctx)`。结果见 `controls/g1/results.json` 与 RELEASE.json。
