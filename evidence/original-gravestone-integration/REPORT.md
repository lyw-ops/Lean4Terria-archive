# 原版世界墓碑试玩

当前验收以 Terraria 1.4.5.8 普通 Classic 世界中的绿史莱姆接触致死为准。死亡时按原版顺序抽取头、身、腿速度，按测试所用的血尘分配推进随机流，再抽英文死亡文案、掉落钱币并抛出墓碑。投射物阶段更新旋转、位移、墙面和地面反弹，并尝试放置 85 号四格家具。英文文案从本机 Terraria 安装读取，墓碑沿用本机 Projectile 与 Tiles XNB。

- 生产 `State.step` 核对 19 条轨迹共 245 次更新。这一组覆盖 11 种墓碑样式、英语视口内和视口外、浮空、撞墙、四格放置与铭文。单格支撑样本在 100 次更新中反复弹起。无语言表样本的 20 次玩家阶段抽取及英语视口内样本的 621 次抽取均纳入随机流检查。[生产轨迹](death-frames-final.log) · [原版独立对照](../original-player-death/REPORT.md)
- 15 组战斗共 902 帧回放通过，包括致死接触的玩家随机流。全量 Lean 测试和 macOS 构建通过。[战斗回归](session-rng.log) · [全量测试](regression.log) · [桌面构建](build-final.log)
- 原版读回了 Lean 写入的 UTF-8 长铭文、空铭文和墓碑四格。未编辑的世界段保持逐字节一致。[存档核对](native-sign-readback.json)
- 在从 ZIP 解包的桌面版中，用 4 HP、11 金币的原版角色被绿史莱姆撞死。复活后看到金墓碑位于出生点旁，F5 写出世界和角色。原版读回 `(2102,305)` 的墓碑、四格贴图帧、英文铭文和从 0 增到 1 的死亡次数。用同一试玩包重开副本，看到墓碑并再次保存。第二份副本在原版读取的字段与第一份一致。[实机双档读回](desktop-readback.json)

桌面使用靠近本地角色的低占用尘池样本推进死亡抽取，血尘与尸体的绘制、高占用尘池、其他死因和特殊世界仍待对照。铭文现可在原版中读取。Lean 的右键铭文界面、铜镐回收、失去支撑、墓地效果以及其他语言仍待接入。

[macOS ARM64 试玩包](Lean4Terria-v3.33.0-gravestone-preview-macos-arm64.zip) · [练习世界](desktop-arena.wld) · [练习角色](desktop-input.plr)

解包后，放好两个练习档并在终端运行。F5 写入指定的副本。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world desktop-arena.wld \
  --green-slime 2104,307 --player desktop-input.plr \
  --export-world edited.wld --export-player edited.plr
```
