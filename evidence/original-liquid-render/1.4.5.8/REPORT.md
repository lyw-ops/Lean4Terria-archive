# 液面绘制数据（原版 1.4.5.8 `LiquidRenderer` / `TileDrawing`）

## 交付

* **实现。** 新增源码 `Lean4Terria/OriginalLiquidRender.lean`，只依赖 `OriginalCollision`（`Grid`、`OriginalWorld.Tile`）。不改动任何现有模块。
* **其余文件都在 `.lake/original-liquid-render/1.4.5.8`：**

  | 路径 | 内容 |
  |---|---|
  | `probe/` | 私有 Mono 宿主，新增 `LRNEW`/`LRPREP`/`LRUPD`/`ARRIDX`（操作 85–88）；独立 HOME `probe/home`；seed42 只读副本（sha256 `910d73d8…d75652`）；`il/` 下是同版 IL 反汇编 |
  | `probe/capture_render.py` | 原版采集脚本，包含 11 个场景和液面时钟 |
  | `traces/` | 每个场景的 `_cache`、`_drawCache`、`_drawCacheForShimmer` 全量导出，以及 `clock.json` 和 `capture.log` |
  | `replay/` | 生成器 `gen_replay.py`、模板 `RenderCore.lean`、`RenderReplay.out`；对照 `controls.py` → `NegControl.out`、`FreshControl.out`；仅转译部分的结构检查 `sanity.py` → `Sanity.out` |
  | `xnb/` | `xnb_tex.py`（与 `native/desktop.c` 相同，用 LZX→CAB→系统 libarchive 只读解包本机 XNB）、`texture_sizes.txt` |
  | `build.sh` / `run.sh` | 构建与重跑，见下文 |
  | `determinism.txt` | 原版重采的逐字节比较结果 |
  | `evidence/final` | 本次全部输出，带 `SHA256SUMS` |

* **专属构建（`build.sh`）。** 输出放 `build/lib/lean`。共享 `.lake/build` 只读，私有根目录用符号链接引用其中的 olean。
* **重跑。** `run.sh` 依次重跑原版采集、回放和三项对照；`./run.sh replay` 只跑回放，约 1 分钟。脚本检查 `TOTAL 9582/9582` 和 `SANITY OK`，并确认两项对照没有全部一致。
* **只读与未改动。** 共享的 OriginalDesktop、`native/desktop.c`、Session、HANDOFF、README、lakefile 和 `.lake/build` 都没有改动；本机原版安装、XNB 和个人存档只读。

## 结果

```
w_pool_surface 961  w_pool_sky 961  w_half_slope 537  w_half_slope_low 537  w_fall 889  w_two_frames 961
l_pool_sky 961  h_pool_sky 961  s_pool_sky 1036  l_fall 889  h_fall 889
TOTAL 9582/9582 cache elements, clock 230/230
```

### 已直接执行原版并逐位比较的字段

宿主直接调用原版：

* `new LiquidRenderer()`；
* `PrepareDraw(Rectangle)`，内部即 `InternalPrepareDraw` 的全部九趟；
* `Update(GameTime)`。

调用后，从运行中的对象读出缓存，Lean 用同一地形调用 `prepare` / `Clock.update`，逐元素比较。Float32 一律比较位模式。

| 原版对象 | 比较的字段 | 元素数 |
|---|---|---|
| `_cache`（`LiquidCache`，扩两格的区域，按列优先，元素 0 不比较） | `LiquidLevel`、`VisibleLiquidLevel`、`Opacity`、`IsSolid`、`IsHalfBrick`、`HasLiquid`、`HasVisibleLiquid`、`HasWall`、四个 `Has*Edge`、四个 `*Wall`、四个 `Visible*Wall`、`Type`、`VisibleType`、`FrameOffset.X/Y` | 5 680 |
| `_drawCache`（`LiquidDrawCache`） | `IsVisible`、`Opacity`、`Type`、`IsSurfaceLiquid`、`HasWall`、`SourceRectangle` 的 X/Y/W/H、`LiquidOffset.X/Y` | 3 816 |
| `_drawCacheForShimmer`（`SpecialLiquidDrawCache`，比较到结束标记为止） | `X`、`Y` 以及上一行的全部字段 | 86（75 个可见条目，以及每个场景的结束标记） |
| 液面时钟，230 帧 | `_frameState`、`_waterfallFrameState`、`_animationFrame`、`_waterfallAnimationFrame` | 230 帧 |
| 常量（从运行中的游戏读出，Lean 中写成常量） | `WATERFALL_LENGTH` = {10, 3, 2, 10}，`DEFAULT_OPACITY` = {0.6, 0.95, 0.95, 0.75}；`WAVE_MASK_STRENGTH` 全为 0，`VISCOSITY_MASK` = {0, 200, 240, 0, 0} | — |

* **时钟场景。** 风速依次为 0、0.3、−0.5、0.05、−0.01，每次步进 166667 tick（1/60 s），覆盖逆风时 `_frameState` 小于 0 的回绕和超过 16 的回绕。宿主需要设置 `FocusHelper.IsSelectedApplication = true`；否则 `PauseLiquidRenderer` 成立，时钟不走，对应 Lean 的 `paused`。
* **阴性对照。**
  * `NegControl`：去掉全部液体后为 7921/9582。一致的大多是无液体格的全零元素。
  * `FreshControl`：`w_two_frames` 的第二次 `prepare` 不传上一帧缓存时，只有 875/961 一致。这说明原版确实读取了上一帧的残留字段，也说明 `previous` 参数是必要的。
* **确定性。** 对 `w_half_slope`、`s_pool_sky`、`l_fall` 和 `clock` 重新采集，输出逐字节相同（`determinism.txt`）。

### 场景

除 `w_pool_surface` 外，场景都在 seed42 空中的私有夹具上（第 240 行附近，不在地表带内）。seed42 的 `worldSurface` = 323，地表带为 y > 283。

| 场景 | 覆盖 |
|---|---|
| `w_pool_surface` | 地表带内的水池：满池；顶层液量 200/128/60/10；悬空薄层；单格外溢；部分格有墙。`IsSurfaceLiquid` 共 16 格，取帧 Y 1280 |
| `w_pool_sky` | 同一组形状放在地表带外，`IsSurfaceLiquid` 为假 |
| `w_half_slope` | 半砖、坡 1–4、平台 19、实心块浸没在满池里：`IsHalfBrick`、坡面的 `IsSolid` 和边、壁边 |
| `w_half_slope_low` | 同样的形状放在水面线上，底部两行液量 60/128：半砖和坡面上的薄层与边缘 |
| `w_fall` | 蓄水池从缺口漏进空气，另有一条自由水柱：瀑布延伸（`WATERFALL_LENGTH`）、逐格透明度和瀑边 |
| `w_two_frames` | 同一个渲染器连续两次 `PrepareDraw`。两次之间排掉右池的一部分、在左池上方加一列水，并把一格改成岩浆：验证残留字段 |
| `l_pool_sky` / `l_fall` | 岩浆版的水池与瀑布，`WATERFALL_LENGTH[1]` = 3 |
| `h_pool_sky` / `h_fall` | 蜂蜜版，`WATERFALL_LENGTH[2]` = 2 |
| `s_pool_sky` | 微光版：75 格移进 `_drawCacheForShimmer`，原 `_drawCache` 中的对应格不可见 |

### 只按同版 IL 转译、未执行原版的部分

以下代码只在客户端运行：它们走 `TileBatch`/`SpriteBatch`、光照和渲染目标，私有服务端宿主执行不到，因此按 `TerrariaServer.exe` 1.4.5.8 的 IL 逐条转译。`Sanity.out` 只做结构检查，不是原版比较：

* 源矩形都落在本机 XNB 贴图范围内；
* 精灵数等于可见格数；
* 背景遍历与逐格调用结果一致。

| Lean | 原版 | 说明 |
|---|---|---|
| `sprites` | `LiquidRenderer.DrawNormalLiquids` | 取帧 Y 的规则：表面格固定为 1280；`src.X == 16` 的格加 `waterfallAnimationFrame × 80`；其余格加 `animationFrame × 80`。透明度乘 `DEFAULT_OPACITY`（背景绘制时不乘）。水用 `waterStyle` 和 `globalAlpha`，岩浆乘 `lavaOpacity`，蜂蜜用贴图 11，结果上限为 1。目标位置是 `(x·16, y·16) + LiquidOffset + drawOffset`。光照角色不在其内 |
| `screenDrawArea` | `TileDrawing.GetScreenDrawArea` | `Main.DrawWaters` 交给 `PrepareDraw` 的矩形 |
| `fadeLiquidAlpha` | `Main.DrawWaters` 开头 | 当前水样式 +0.2，其余 −0.2。Float32 残差会让第 5 次后仍剩 2.98e‑8，于是多画一帧混合 |
| `liquidPasses` | `Main.DrawWaters` → `Main.DrawLiquid` | 先画其他可见水样式的仅水 pass，再画当前样式 |
| `behindTile` | `TileDrawing.DrawTile_LiquidBehindTile`、`DrawPartialLiquid` | 半砖、坡面和块边后的液体：贴图 `Liquid_N` 或 `LiquidSlope_N`（X + 18·(slope−1)）、源矩形、位置、颜色系数序列，以及顶部两角置零 |
| `behindTiles` | `TileDrawing.DrawLiquidBehindTiles` | 背景 pass 的遍历范围与顺序 |
| `blocksWaterDrawingBehindSelf` | `TileID.Sets.BlocksWaterDrawingBehindSelf` | {54, 328, 459, 470, 541}，从运行中的游戏读出 |

本机 XNB（只读）：

| 贴图 | 尺寸 |
|---|---|
| `Images/Misc/water_0..13` | 48×1360：16 行动画 × 80 px，加上 1280 处的表面行 |
| `water_14` | 144×1360 |
| `Images/Liquid_N` | 306×16（`Liquid_1`、`Liquid_11` 为 16×16，`Liquid_14` 为 306×72） |
| `Images/LiquidSlope_N` | 72×16，即 4 种坡 × 18 |

`behindTile` 只用 `Liquid_N` 左上 16 px。原版的默认矩形 (0, 4, 16, 16) 本身就比 16 px 高的贴图多出 4 px（IL_03d3）。实际取样结果取决于客户端 `TileBatch` 的采样器，未执行。

## 接线（供 Desktop 逐条绘制）

每帧按原版顺序：

1. **时钟。** `clock := clock.update Main.windSpeedCurrent (paused := 窗口失焦或暂停)`，每帧一次，与绘制无关。
2. **样式渐变。** 前景 `DrawWaters` 时，`waterStyle` 由调用方给出（`CalculateWaterStyle` 是生物群系逻辑，未转译），然后 `liquidAlpha := fadeLiquidAlpha waterStyle liquidAlpha`。
3. **准备缓存。**
   1. `area := screenDrawArea cameraX cameraY sizeX sizeY offScreenRange true maxTilesX maxTilesY`。
   2. `prepared := prepare grid worldSurface area.1 area.2.1 area.2.2.1 area.2.2.2 (previous := prepared)`。
   3. 保留上一帧的 `Prepared`，这样才能和原版的缓存复用逐位一致。
   4. `grid` 用 `Grid.ofTerrain terrain OriginalTileRules.collision`，读当帧的 `Tile.liquid`。
4. **逐 pass 绘制。** 对 `liquidPasses waterStyle liquidAlpha false` 的每一项 `(style, alpha, singlePass)`，取 `sprites prepared clock style alpha lavaOpacity false singlePass`，逐条绘制：
   * 贴图：`Images/Misc/water_{sprite.texture}`；
   * 源矩形：`(srcX, srcY, srcW, srcH)`；
   * 目标位置：`(tileX·16 + offsetX, tileY·16 + offsetY) + (offScreenRange, offScreenRange) − screenPosition`；
   * 颜色：四角光照颜色 × `opacity`。
5. **微光。** 只有最后一个 pass 还要画微光：`prepared.shimmer` 遇到第一个 `isVisible = false` 即结束，贴图为 `water_14`。`DrawShimmer` 的颜色未转译。
6. **背景。** 背景层（`DrawWaters(true)`）不调用 `prepare`，沿用前景的缓存：
   1. `liquidPasses ... true`：其他水样式的 alpha 取 1；
   2. 每个 pass 先画 `behindTiles grid worldSurface area style (liquidAlpha ·) lavaOpacity waterfall`，贴图为 `Images/Liquid_{texture}`，`slopeTexture` 为真时改用 `Images/LiquidSlope_{texture}`，位置为 `posX/posY − screenPosition + 偏移`；
   3. 四角颜色依次乘 `colorScales` 中的各个系数，每乘一次就按字节取整；
   4. `topZeroed` 时，把上方两角乘 0；
   5. 然后画 `sprites ... (isBackgroundDraw := true)`。
   6. 带样式覆盖时，原版会顺带把 `Main.waterStyle` 改成该样式。
7. **调用方提供。** `WaterfallManager.CheckForWaterfall`（`waterfall` 参数）、光照、`lavaOpacity`（本地玩家）。

## 覆盖范围与未实现

* **已逐位验收。**
  * 水、岩浆、蜂蜜：液位、可见液位、类型、壁值、边、`FrameOffset`、透明度、表面判定、取帧矩形、像素偏移。
  * 水面、地表带、半砖和坡面、壁边、薄层、瀑布和瀑边、缓存复用。
  * 微光进入独立缓存的分拣。
  * 连续动画时钟，含不同风速和回绕。
* **只按 IL 转译，未执行原版：** 见上表。可以先按结构检查接入；如需逐位确认，要用客户端宿主截取 `SpriteBatch`/`TileBatch` 调用。
* **未实现。**
  * 光照（`Lighting.GetCornerColors`）与顶点色。
  * `WaveFilters`、`_waveMask`。
  * 岩浆气泡尘粒（`_random`）。
  * `Main.DrawTileInWater`。
  * `DrawShimmer` 的颜色与 `water_14` 的横向取帧。
  * `CalculateWaterStyle`、`WaterfallManager`。
  * 旧版光照模式（`Lighting.NotRetro` 为假时走 `oldDrawWater`）。
  * `drawToScreen` 路径下的 `PrepareDraw` 调用点：`DrawWaters` 只在渲染目标路径准备缓存，同版 IL 中另有 `DrawCapture`（相机模式）也会调用。
