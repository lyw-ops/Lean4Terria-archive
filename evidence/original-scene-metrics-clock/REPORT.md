# 场景指标扫描时钟：desktop 1.4.5.8

本专项的独立模块是 `Lean4Terria/OriginalSceneMetricsClock.lean`。**模块已交付，尚未接入共享 Forest/Session/Desktop。** 根线程按用户本轮暂停要求冻结共享调用链，不把当前每 step-end 扫描写成已修正的四阶段时钟。

## 实际控制流

原安装 Terraria.exe SHA256：`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。

真实 `LightingEngine.ProcessArea` 的内部 `_state` 初值为0。四阶段每次成功调用后都执行 `IncrementState`，即 `(state + 1) % 4`：

| 入口状态 | 实际动作 | Main.renderCount |
|---|---|---|
| 0 / MinimapUpdate | mapDelay>0则减1，否则调用ExportToMiniMap | 3 |
| 1 / ExportMetrics | Main.UpdateSceneMetrics | 0 |
| 2 / Scan | ProcessScan(area) | 1 |
| 3 / Blur | ProcessBlur，再Present | 2 |

`Clear` 清光照缓冲、逐帧光列表和交换计数，**不改 `_state`**。`Rebuild` / `Lighting.Initialize` 才把引擎状态重置0。此处 `renderCount` 是另一个全局字段，不能用它代替内部 `_state`。

不能简单使用世界刻数或 draw 次数模4：

- 正常世界 `DoDraw` 的 IL_0eac..0eb6 调用一次真实 `Lighting.LightTiles`，后者必调活动引擎的 ProcessArea。
- `renderNow=true` 时，DoDraw IL_0390..03bf 先额外调用两次 LightTiles，再到普通一次，总共三次；其中会暂写 renderCount99。
- `UpdateWeather` 的闪电上升和衰减分支（IL_00ba..010f / 010f..0144）也各额外调用两次 LightTiles。
- `Main.BlackFadeCameraTeleport` 真实调用 Lighting.Clear，随后直接调用 Main.UpdateSceneMetrics，并设置 renderNow。它不是重置引擎时钟。
- `Player.UpdateSceneMetrics` 是直接调用另一个场景 Scan 入口，PerspectivePlayer=null；不要把它与普通 Main.UpdateSceneMetrics 的带玩家扫描混同。
- 截图捕获时 Main.UpdateSceneMetrics 在 CaptureManager.IsCapturing 处早退，但 ProcessArea 的内部状态仍推进。重复同 GameUpdateCount / 同中心的 Scan 返回缓存，连 AddPlayerEffects 都不会重跑。
- 普通世界绘制到上述 LightTiles 调用之前没有 gamePaused 分支；暂停仍可绘制并推进引擎。**本专项没有运行完整 Main.DoUpdate，未确定各种暂停模式下 GameUpdateCount 的真实增量**；测试把它作为声明的输入，调用者仍应提供真实计数，不能由本报告推出暂停计数恒定。

模式范围是 Color / 新光照引擎（LightMode3）。White/Retro/Trippy 使用 LegacyLighting，其 PreRenderPhase 有另一条 UpdateSceneMetrics 路径，本模块不覆盖。

## 原版执行与独立回放

最终数据 `clock-h5ainw2v/native.json`；`replay-final.log`：**10段连续场景、237个声明操作、203次完整真实 ProcessArea 调用**通过。各场景仅设置初始引擎、空512×512完整Tile数组、真实Player/NPC对象、相机矩阵、世界维度及声明的后续输入（GameUpdateCount增量、所选蜡烛、位置、捕获/暂停状态和调用操作）。Lean 独立携带时钟与缓存，不回喂原版阶段输出。

逐操作同时核对：内部phase、mapDelay、renderCount，实际metrics / Scan / ScanTiles / AddPlayerEffects / ProcessScan / Blur / Present / ExportToMiniMap计数、LastScanTime与三种蜡烛flag、完整56项UnifiedRandom表和游标。原版各场景构造的 SceneMetrics.LastScanTime 初值实际是 UInt32.MaxValue，回放使用4294967295，而不是0。

| 场景 | 操作数 | 真实ProcessArea |
|---|---:|---:|
| 普通draw、持水/和平/暗影切换 | 48 | 48 |
| 同一GameUpdateCount重复draw | 24 | 24 |
| 同一GameUpdateCount、中心移动0.125像素 | 24 | 24 |
| 多次计数更新而没有draw | 30 | 8 |
| Clear在不同phase、负mapDelay | 24 | 12 |
| Rebuild在不同phase | 28 | 24 |
| renderNow额外draw和闪电调用 | 7 | 15 |
| 截图捕获早退 | 20 | 20 |
| 暂停draw、声明的计数增量 | 24 | 24 |
| BlackFade与Player.UpdateSceneMetrics | 8 | 4 |

最终累计观察56次 Main.UpdateSceneMetrics、54次 SceneMetrics.Scan入口、44次真实ScanTiles、43次AddPlayerEffects、49次ProcessScan、48次Blur与Present、36次ExportToMiniMap。重复draw场景即使再次进入metrics/Scan，仍保留第一次 held148 的 Water flag；中心移动场景即使同GameUpdateCount也重新扫描，按真实当刻选中物品刷新flag。

**执行范围区分：** ProcessArea、ProcessScan、ProcessBlur、Present、Main.UpdateSceneMetrics、SceneMetrics.Scan/ScanTiles/AddPlayerEffects、Clear、Rebuild、BlackFadeCameraTeleport、Player.UpdateSceneMetrics 均调用完整原版方法。只新增独立 Probe 计数字段并在入口累加，没有替换这些原方法的分支或子调用。DoDraw 和 UpdateWeather 使用原始CPU指令片段克隆，保留locals和跳转，仅把片段外出口转为ret；不是完整GPU DoDraw，也不是完整天气/世界更新。它们调用的 LightTiles/ProcessArea 仍是完整原方法。

场地使用无发光/无液体空Tile，mapEnabled=false；ExportToMiniMap入口真实执行后按原 guard 返回。ProcessScan/Blur/Present确实执行，但没有逐像素验证光传播、地图内容或GPU绘制。本报告不能作为完整Lighting等价证明、完整暂停行为证明或正常GUI验收。

## 编译负对照

`mutations.log` / `mutation-results.json`：8个变异模块均先成功编译，再由真实数据的运行期断言拒绝：初始phase错误、Blur后跳过Minimap、Clear错误重置phase、Rebuild不重置phase、mapDelay过零继续减少、零mapDelay不导出、metrics错误renderCount、Blur额外请求metrics。编译失败没有计作检出；最初隔离导入路径缺少依赖的失败日志保留，补齐只读依赖链接后全部8项运行期检出。

## 完整性与复跑

所有原版程序集为物理私有副本；sandbox阻止读用户Terraria存档并限制写入该run。每次采集前后检查安装版Terraria.exe / TerrariaServer.exe / FNA.dll的SHA256，最终run的 input-integrity.json 前后相同。相机采用显式声明的320×240 identity视口，避免GPU。没有打开测试窗口、改网络、提交、推送或打包。

初始化期间的缺失Camera/NPC数组、反射构造歧义、inext UInt32读取错误及LastScanTime初值错误均保留在历史capture/replay日志，修复的是探针/回放输入，未改原版生产方法来迁就结果。

```sh
lake build Lean4Terria.OriginalSceneMetricsClock
lake env lean --run .lake/original-scene-metrics-clock/Replay.lean .lake/original-scene-metrics-clock/clock-h5ainw2v/native.json
python3 .lake/original-scene-metrics-clock/mutations.py .lake/original-scene-metrics-clock/clock-h5ainw2v/native.json
python3 .lake/original-scene-metrics-clock/capture.py
```

最后一条会新建run，不覆盖既有证据。
