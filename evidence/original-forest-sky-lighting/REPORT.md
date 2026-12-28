# Terraria 1.4.5.8 森林白天天空光色

普通桌面默认用 `NextHorizonRenderer`。`DoDraw` 先更新相机，然后 `SetBackColor` 按 `Main.time`、月相和上一绘制帧的 `Main.atmo` 写入 `ColorOfTheSkies`。随后 `ApplyColorOfTheSkiesToTiles` 取该值计算地块光色，接着 `UpdateAtmosphereTransparencyToSkyColor` 以更新后的 `screenPosition.Y + (screenHeight / 2)` 计算当前 `atmo`，分别缩放 RGB 再写回 `ColorOfTheSkies`。这里除法取整数屏幕半高。颜色与大气值随后传到 `DrawBG → DrawSurfaceBG → SkyManager.DrawToDepth`。大气阶段在背景批次的相机平移与缩放之前，按实际未缩放相机输入计算。[DoDraw](desktop/Main.DoDraw.il) · [背景调用](desktop/Main.DrawBG.il) · [大气公式](desktop/Main.UpdateAtmosphereTransparencyToSkyColor.il)

干燥以原版 `IsItRaining` 为准，即 `cloudAlpha > 0` 已进入雨色分支。风速、普通云数量、远景云层的 `cloudBGAlpha` 不参与这条干燥路径。原版普通白天仍应用月相的最低光色和日出日落渐变，渐变强度使用旧 `atmo`。大气阶段的 RGB 缩放和环境实体最终 Draw 中的 `Color * atmo` 是连续两处计算，接线需要同时提供写回后的 RGBA 和当前大气值。[SetBackColor](desktop/Main.SetBackColor.il) · [地平线渐变](desktop/NextHorizonRenderer.ModifyHorizonLight.il) · [渐变强度](desktop/NextHorizonRenderer.GetVisibilities.il) · [原版 IsItRaining](desktop/Main.get_IsItRaining.il) · [环境实体 Draw](../original-forest-sky/desktop/SkyEntity.CommonDraw.il)

## 接线数据

调用 `OriginalForestSkyLighting.forestDay` 时传本次绘制的 `time` 和 `moonPhase`、世界宽度（格）、地表高度（格）、未缩放相机顶部的世界像素 Y、屏幕像素高度，以及上一绘制帧的 `atmo`。从菜单进入存档时，菜单大气阶段已把 `atmo` 设为 1。无菜单的探针也从 1 开始。保存本次返回的 `atmosphere` 供下一次绘制使用，每帧的所有 `Sky.draw` 深度段共用本次 `color` 和 `atmosphere`。返回的 `beforeAtmosphere` 对应 `ApplyColorOfTheSkiesToTiles` 所见的值。模型覆盖默认地平线渲染器、普通地表、干燥白天，探针以零群系色、墓地、极光、闪电和日食过渡强度运行。[地平线默认构造](desktop/Main..ctor.il) · [原版大气阶段](desktop/Main.UpdateAtmosphereTransparencyToSkyColor.il)

`SetBackColor` 的白天基础渐变在 time 13500、37800、45900 切段。日出渐变在 0–10800 生效，日落在 43200–54000 生效，`NextHorizonRenderer` 取相应梯度的中点色。上午用上一月相选择渐变，下午用当前月相。当前大气值的分子在 Float32 计算，分母使用 Float64，最后转回 Float32 并夹到 0–1。大气值 ≤ 0.01 时写入不透明黑色，其余 RGB 按 Float32 相乘后截断，A 保持 255。[月相索引](desktop/Main.get_HorizonPhase.il) · [梯度源值](desktop/SunGradients..cctor.il) · [渐变混合](desktop/NextHorizonRenderer.BlendColor.il)

## 原版验证

时间序列来自种子 42 的 [生产天气录制](../forest-desktop-integration/ambience-native/desktop-ambience-20261117.json)。探针取已录制的玩家位置及风速和原版存档的月相 0、世界宽度 4200、地表 323，用生产的 1120×704 跟随相机规则得到左上角 `(33080, 4539)`。原日志在本帧递增时间前采样，复放以每帧增加 1 后的时间作为绘制输入。第 4913 帧绘制 time 18413，结果 `(255, 255, 255, 255)` 与 `atmo = 1`。这条录制的 4920 帧均处于相同的白昼平台色。

除此之外逐项验证了 10608 个样本，含 34 个时间点、8 个月相、3 个上帧大气值和 13 组相机与世界尺寸，覆盖三个白天色段边界、大气 0.01 附近、全黑、饱和、奇数屏幕高度和非整数相机坐标。三组干燥环境改变风、云量与远景云层透明度，返回值一致。每个样本按原版顺序执行 `SetBackColor → ApplyColorOfTheSkiesToTiles → UpdateAtmosphereTransparencyToSkyColor`，比较两处原版 RGBA 写入和当前大气值的 Float32 原始位。

为核对实际深度段，同一个探针以三组输入执行原版 `DrawSurfaceBG_BackMountainsStep1 → SkyManager.DrawToDepth → BirdsPackSkyEntity.Draw`。鸟群取生产首包并设透明度为 1，隔离天空色输入。探针在本地 FNA 副本的最后一级 Draw 截取参数，日出和日落使用受控相机，完整窗口、GPU 混合和天空纹理未验。三次实际 Draw 的 RGBA 和位置均与 Lean 一致。[原版执行入口](Probe.cs) · [原始数据](native.json)

| 样本 | `SetBackColor` 后 RGBA | 背景天空 RGBA | `atmo` | 鸟群实际 Draw RGBA |
| --- | --- | --- | ---: | --- |
| 生产帧 4913 | 255, 255, 255, 255 | 255, 255, 255, 255 | 1 | 255, 255, 255, 255 |
| 日出 time 5001.125 | 110, 116, 133, 255 | 65, 69, 79, 255 | 0.5959752202033997 | 61, 63, 67, 151 |
| 日落 time 50101.125 | 165, 89, 136, 255 | 98, 53, 81, 255 | 0.5959752202033997 | 76, 55, 68, 151 |

在仓库根目录运行 `bash .lake/original-forest-sky-lighting/replay.sh --native`。省略 `--native` 时用已采集的 JSON 做对照。[验收日志](results.log)
