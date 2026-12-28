# 1.4.5.8 原版世界预览的液面绘制

正式 `--original-world` 入口使用本机 `water_0…14`、`Liquid_N` 和 `LiquidSlope_N`。前景与背景液体分别绘到距可视区外扩 200 像素的渲染目标。墙前叠加半砖和坡面上的部分液体，再画地形。水池前景覆盖角色和地上物品。微光的颜色按每个角计算，闪点保留 alpha 为零时的发光分量。动画时钟随 60 Hz 游戏更新，失焦时暂停液面时钟。

## 实测

- 原版 `LiquidRenderer` 与 Lean 对齐 11 个场景共 9,582 个缓存元素、230 帧时钟。去掉液体和清空上一帧缓存的阴性对照均出现预期差异。见 [replay.log](replay.log)。
- 同版原版私有宿主调用 `GetShimmerBaseColor`、`GetShimmerGlitterColor` 与 `GetShimmerFrame`。7 个时刻、9 个坐标及两种闪点模式得到 126 组返回，每组按 FNA 的归一化与截断规则核对六种透明度。126 个取帧索引、756 个底色以及 756 个闪点 RGBA 一致。初次回放发现水下闪点应将空间波强乘上带符号的噪声正弦后再截断。见 [shimmer-replay.log](shimmer-replay.log)。
- macOS OpenGL 读回通过 7 个像素断言，覆盖透明目标、alpha 为零的彩色闪点、相机负偏移、目标图像的垂直方向和原版岩浆图集的边界采样。见 [compositor.log](compositor.log)。
- 解包、验签并启动 macOS 应用。在同一画面看到水、蜂蜜、岩浆和微光，带墙与无墙区域，半砖池缘、斜坡池底和变化的微光闪点。走入蜂蜜后镜头跟随，前景液体覆盖角色。F5 显示保存成功。同版原版重新载入该副本并读回四池共 200 个液体格。见 [desktop-readback.json](desktop-readback.json)。
- [桌面构建](desktop-build.log)、[应用打包](desktop-package.log)和[全量回归](regression.log)通过。

`replay.sh` 重跑缓存与时钟、微光、像素混合及原版读回。加 `--capture-shimmer` 可重采微光颜色和索引。用于桌面实测的四池夹具可用 `DesktopWorld.lean` 从私有种子 42 世界生成。

当前液体使用预览光照与静风。森林、雪地和深度输入可用，其他群系、喷泉、血月、天气、原版瀑布管理、波纹滤镜和睡莲的绘制变体仍需对照。
