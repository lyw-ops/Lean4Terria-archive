# 瀑布（原版 1.4.5.8 `WaterfallManager`）

## 结论

`Lean4Terria/OriginalWaterfallDraw.lean` 与原版逐位对照：

```
TOTAL pre 29/29  src 132/132  dist 30/30  stop 132/132  batch 125/125  spr 11277/11277  light 3339/3339  amb 30/30  clock 100/100
ALL 15194/15194 elements, 32/32 scenes
```

* **全部一致。** 32 个场景是 30 个绘制场景加 2 个时钟场景。
* **原版能执行到的绘制调用点全部命中。** 普通水、岩浆、蜂蜜、微光路径共 24 个调用点，命中 23 个，剩下的 1 个不可达（见下文）；云的 5 个调用点全部命中。
* **三个故意打破分支的反例都被检出。**
* **重跑与确定性。**
  * `./run.sh` 全量重采后退出码为 0。
  * 重采的 33 个原版轨迹与上一次采集逐字节相同（`determinism.txt`）。

## 交付与目录

| 路径 | 内容 |
|---|---|
| `Lean4Terria/OriginalWaterfallDraw.lean` | 手写模块（唯一的仓库内新增文件），只依赖 `OriginalCollision` |
| `probe/` | 私有 Mono 宿主（由 liquid-render 探针派生，只改本目录副本的 `tools/build_host.py`）、独立 HOME `probe/home`、seed42 只读副本（sha256 `910d73d8…d75652`）、`il/` 同版 IL 反汇编 |
| `probe/scenes.py` | 32 个私有夹具（seed42 空中 (2000,230) 附近的清空方框） |
| `probe/capture.py`、`probe/wflib.py` | 原版采集（两遍：先读计数，再按计数读全部元素） |
| `traces/` | 每个场景的原版轨迹 JSON 与 `capture.log` |
| `replay/` | 回放与对照，见下表 |
| `build.sh` | 私有构建：olean 输出到 `build/lib/lean`，共享 `.lake/build` 只读 |
| `run.sh` | 一键重跑 |
| `evidence/final/` | 本次全部输出与 `SHA256SUMS`（43 个文件） |
| `evidence/stage1/` | 上一轮的阶段证据 |

`replay/` 下的文件：

| 文件 | 作用 |
|---|---|
| `gen_inputs.py` | 由轨迹生成 Lean 输入 `in/` 和原版期望行 `exp/` |
| `Replay.lean` | Lean 回放 |
| `compare.py` | 逐行比较 |
| `controls.py` | 生成反例 |
| `stats.py` | 覆盖统计 |

未改动：Session、Desktop、OriginalLiquidRender、水色模块、共享 lakefile、`.lake/build`、HANDOFF、README。没有提交。Steam 安装和个人存档只读。

## 运行命令

```bash
cd .lake/original-waterfall-draw/1.4.5.8
./run.sh            # 重建宿主、重采全部原版场景、私有构建、回放、反例、证据快照（约 6 分钟）
./run.sh replay     # 跳过原版采集，只做构建、回放、反例和证据（约 2 分钟）
replay/run_replay.sh got Replay.lean   # 只做回放和比较
```

* `run.sh` 的检查项：
  * 正式回放必须全部一致；
  * 每个反例都不能全部一致；
  * 任何一步失败都会非零退出。
* `replay/got/coverage.log` 是调用点命中表。`replay/stats.out` 是覆盖统计。

## 原版怎么执行的（实测，不是转写）

服务端宿主没有图形设备，但原版 `WaterfallManager.Draw()` 原样执行到底。做法如下：

1. **TileBatch。** `Main.tileBatch` 换成一个未初始化的 `TileBatch`，只放进它构造函数分配的队列数组和两个字典。`Draw` 只往 CPU 队列里写；只有 `End`/`Flush` 才碰 GPU，而它们从不被调用。
2. **纹理。** 28 张瀑布纹理是未初始化的 `Asset<Texture2D>`，其 `Value` 是 `Width = 1000 + 编号` 的未初始化 `Texture2D`。宽度只用作标签，用来识别每个批次的纹理；瀑布用的 `Draw` 重载不读纹理尺寸。
3. **光照。** 在 `Lighting.Initialize` 建好的 `LightingEngine` 里换上一张合成 `LightMap`，值都是 1/8 的倍数，所以 ×255 后在 float32 和 double 下结果相同。`_perFrameLights` 换成新的空 List，用来读回 `AddLight`。
4. **读回。** 调用后读回以下内容：
   * 源列表：`currentMax` 和 `waterfalls[i]`；
   * `stopAtStep`、`waterfallDist`、`qualityMax`；
   * 每个批次的 `LayerStack`、通道纹理号和纹理；
   * 每个精灵：沿切片链 2,2,4,8… 走完，读源矩形、目标位置与尺寸、原点、旋转、翻转、四角颜色；
   * 每次 `AddLight`；
   * `Main.ambientWaterfall*` / `ambientLavafall*`；
   * 扫描区内全部瓦片（`DUMPTILES`），以及 `tileSolid`、`tileSolidTop`、`Platforms`、`BlocksWaterDrawingBehindSelf` 四张表。
5. **时钟场景。** 连续调用 `UpdateFrame()` 60 帧和 40 帧，每帧读 12 个计数器。

## 实际覆盖

| 方面 | 覆盖 |
|---|---|
| 源查找 `FindWaterfalls` | 132 个源。半砖溢流：水 70、岩浆 6、蜂蜜 8、微光 6，包括液量为 0 但残留岩浆类型位的一侧。云：雨云 196 → 11 共 22 个，雪云 460 → 22 共 13 个，717 → 26 共 7 个 |
| 源判定的阈值 | 160 与 161、上方液量 16 与 15、两侧封闭、坡面相邻（`lip_rules`） |
| 数量与镜头 | `maxWaterfallCount` 4、gfxQuality 0.8 → `qualityMax` 3；扫描矩形边界（`camera_edge`，镜头远离时为 0 个源）；非强制调用 29 次不扫描、第 30 次扫描并清零（`unforced`） |
| 云路径 | 奇偶 x 的帧偏移、y 奇偶的 ±1 横移、遇实心块停止、液体切口（`&254`）、上方底坡上移 16、屏幕剔除（`clouds_cull`）、非零帧计数、末 8 步淡出、717 的固定颜色和发光，以及截断后 `stopAtStep` 清零（同一帧只画一次） |
| 普通路径 | 下落、平铺、坡 1/2 的斜下与 8 条 2 px 斜片、半砖、平台、促动块、墙角转弯与转弯计数翻转、浸没终止（`k = 1000`）、`BlocksWaterDrawingBehindSelf` 让高度变 8、末 10 步淡出、`k > 50` 的闪光检查、云 189 让长度变为 `40 × maxTilesX / 4200 × q`、gfxQuality 0.4 → `waterfallDist` 55 |
| 样式 | 水样式 0、3、4、23、24（来自 `liquidAlpha`）；彩虹砖 → 2（Disco）；宝石火花 → 15、18、19、21；岩浆 1、蜂蜜 14、微光 25；两种水样式同时可见时岩浆、蜂蜜、微光每个样式各画一遍（原版没有地方会把 `drewLava` 置真）；在下落或落坡那一步切换样式（`style_changes`） |
| 透明度与颜色 | 墙 1 的 0.6 倍、墙 318 视作无墙、地表以下（`worldSurface` 降到 200）、岩浆每通道下限 190a、Disco、宝石火花 255a、`Color(int…)` 钳位、`Color * float` |
| 发光 | 3339 次 `AddLight`：岩浆、Disco、宝石火花、微光、熔岩雨，逐位一致 |
| 批次 | 125 个批次，层栈有 0、1、256、257、258 五种：雨的第二张纹理落到栈 +1；同键批次在帧内复用 |
| 时钟 | `UpdateFrame` 全部 12 个计数器 100 帧，含各自的回绕 |
| 翻转 | effects 0 共 3845 个，1 共 7432 个 |

调用点命中（`coverage.log`，按原版 `DrawWaterfall(int,float)` 的 IL 偏移）：

* **云：** `040d` 雪、`0443`/`046e` 熔岩雨、`049b`/`04c6` 雨，全部命中。
* **路径：** 除 `0c23` 外全部命中。命中的是 `0b68`、`0baf`、`0ccd`、`0d14`、`0d58`、`0db2`、`0def`、`0e32`、`0e6f`、`0eca`、`0f0e`、`0f55`、`0f93`、`0ff3`、`103a`、`107b`、`10c2`、`110c`、`1150`、`1203`、`1295`、`134a`、`13dc`、`144f`；其中最少的只有 1–2 次，那是 `style_changes` 专门打的点。
* **`0c23` 及其孪生 `0c67` 不可达。** 它们要求从下落转到坡面的那一步方向翻转（`prevDx == 0 && slopeDir != 0 && prevDy == 1 && dir != prevDir`）：
  * 上一步下落时，下落分支已经把转弯计数清零，所以本步不会触发转弯翻转；
  * 坡面分支本身又会把 `prevDir` 设成 `dir`。

  这两个调用点的代码完全相同，Lean 合并成一处，按 IL 转写。
* **对照中修正过的一处转写错误。** 在 `0ccd`，原版画的是**当前** type、上一步的颜色（`IL_0c90 ldloc.s 13`、`IL_0cca ldloc.s 24`）。最初误抄成上一步的 type，`style_changes` 抓到后已修正。其它 6 处"上一步样式"调用点用的确实是 `loc21`。

## 反例（`replay/controls.py`，每个只改私有副本中的一条分支）

| 反例 | 改动 | 结果 |
|---|---|---|
| `no_turn_flip` | 删掉第二次转弯后的方向翻转（`IL_0875`） | 15160/15194，23/32 场景 |
| `lip_160` | 半砖溢流阈值 `> 160` 改成 `≥ 160`（`IL_020e`） | 14957/15194，31/32 场景（`lip_rules` 多出一个源） |
| `rain_no_mask` | 去掉雨的液体切口 `& 254`（`IL_051f`） | 15170/15194，29/32 场景 |

上一轮的 `rain_cut`（把 `cut ≥ 15` 改成 `≥ 16`）不是有效反例：掩码使切口恒为偶数，两个阈值等价，回放 32/32 全过。已换成 `rain_no_mask`。

## 未覆盖或未实测

* **微光的顶点颜色。**
  * 1564 个微光精灵只比较了几何部分：纹理、位置、源矩形（含第二遍的 `Y + 42`）、翻转和批次。
  * 颜色来自 `Lighting.GetCornerColors` 加 `LiquidRenderer.SetShimmerVertexColors*`，后者依赖时间。模块用 `Colors.shimmerBase` / `.shimmerSparkle` 标记，由调用方着色。
* **`TrySparkling`。** 模块只按 IL 输出 `Sparkle` 检查（x、y、方向、光照色）。原版此处会抽 `Main.rand` 并生成尘粒，没有和原版比较。
* **`flushOrder`。**
  * 批次的键、纹理号、创建顺序和批内顺序都已实测。
  * `FlushLayered` 按 `LayerBatch.SortKey`（`LayerStack << 16 | 纹理号`）排序，这一步要用 GPU，按 IL 转写。
* **光照。** 用的是合成光照表。真实的 `Lighting` 没有移植，`DrawEnv.light` 由调用方提供，即 `Lighting.GetColor(x, y)` 的打包颜色。
* **输入取值的覆盖面。**
  * 只测了：`Main.DiscoR/G/B` = (255, 0, 0)、`mouseTextColor` = 0、`ShouldShowInvisibleBlocksAndWalls` = false（原版宿主中的值）。
  * 没测：`showInvisible = true` 与 `invisibleWall` 标志；水样式 5–10、13；宝石火花 16、17、20（与同类走同一段代码，只是贴图号不同）；`drewLava = true`。
* **世界边缘。** `x + 1 == maxTilesX` 时原版会越界抛异常，Lean 读到的是空气。夹具都在世界内部。
* **其余客户端部分。** 以下都未涉及：
  * 帧内调用时机（`Main.DoDraw` 何时调用 `FindWaterfalls(false)` 与 `Draw`、在哪个 TileBatch 段内绘制）；
  * 环境音的播放（只比较了 `ambient*` 这几个锚点值）；
  * `LoadContent` 的贴图加载；
  * `Configuration_OnLoad`（等价于传入 `maxWaterfallCount`）。

## 接入接口（供 Codex 整合；未改 Session/Desktop）

1. **建世界。**
   * `World.ofGrid grid` 由 `OriginalCollision.Grid` 构造。
   * 也可以自建 `World`，`cell` 返回 `Cell`。`Cell` 保留液量为 0 时的 `liquidType`；`OriginalWorld.Tile` 无法表达这一点，`Cell.ofTile` 会把它当作水。
   * `rules` 用 `OriginalTileRules.collision`；`blocksWaterDrawingBehindSelf` 已有默认值。
2. **每帧更新时钟。** `m := { m with frames := m.frames.update }`，即 `UpdateFrame`。
3. **查找源。** `m := findWaterfalls m world camera gfxQuality (forced := …)`。原版每 30 次调用扫描一次；强制刷新时传 `forced := true`。
4. **绘制。**
   1. `let (m', out) := draw m env liquidAlpha`，其中 `liquidAlpha` 由水色模块提供，按 `Main.liquidAlpha` 的下标排列。
   2. `env : DrawEnv` 需要：世界、镜头、gfxQuality、`worldSurface`、`light`（即 `Lighting.GetColor`），以及可选的 Disco、`mouseTextColor`、`showInvisible`、`lightsEnabled`。
   3. 输出：
      * `out.cmds`：`setLayer` 与精灵；
      * `out.lights`：交给光照；
      * `out.sparkles`：交给尘粒或随机数；
      * `out.ambient`：交给环境音。
5. **按 GPU 顺序绘制。** 取 `flushOrder (batches out.cmds)`，每个精灵按下列方式提交：
   * 贴图 `Images/Waterfall_{texture}`；
   * 位置 `(x, y)`，已减去 `screenPosition`；
   * 源矩形 `(srcX, srcY, srcW, srcH)`；
   * 原点 `(originX, originY)`，缩放 1；
   * `effects = 1` 表示水平翻转；
   * `Colors.uniform c` 为四角同色；微光两种标记由调用方着色。
6. **其它。** `checkForWaterfall m x y` 对应 `CheckForWaterfall`。

## 宿主增补（只在本目录的 `probe/tools/build_host.py`）

* 操作码 89–97：对象槽、未初始化对象、`Activator.CreateInstance`、`Array.CreateInstance`、按反射设置实例或静态字段、`Array.SetValue`、装箱值（bool、i32、f32、Vector2、Rectangle、Vector3）。
* CALLM 新增参数种类 14：从对象槽取对象。
* WriteVal 新增种类 8（`u32`）和 9（`u16`）。
* 注意事项：
  * 通过 op 69/81 读空数组元素会让宿主崩溃，所以先读计数再读元素。
  * `DUMPARR` 的布尔数组解码结果是"真值下标 + `("len", n)`"，不是布尔列表。
