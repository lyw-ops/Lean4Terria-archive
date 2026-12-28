# 原版世界墓碑读写与回收

测试基准为 Terraria 1.4.5.8 桌面版、普通 Classic 世界。原版存档和 F5 副本中的墓碑都可通过四格里的任一格打开。近距离悬停显示原版 `Chat2` 气泡，右键使用原版 `Chat_Back`、`Mouse_Text` 和菜单音效。按 Edit 后可输入或换行，Escape 放弃草稿，Save 提交修改。离开交互范围或拆除墓碑会关闭对话。[原版交互说明](https://terraria.wiki.gg/wiki/Sign)

- 解包后以已有金墓碑的世界进入。通过右下格右键读碑，键入文字再用 Escape 取消。第二次编辑增加一处换行，通过 Save 与 F5 保存。重开同一副本后面板仍显示新增的一行。[Lean 读回](lean-sign-readback.log) · [原版读回](desktop-sign-readback.json)
- 重开后使用第 3 格铜镐拆掉墓碑。铭文面板关闭，金墓碑进入第 4 格。原版 1.4.5.8 再打开 F5 档，核对四格清除、符号表计数为零和背包内的 1 件 3230 号金墓碑。[原版读回日志](desktop-sign-readback.log)
- 生产铜镐入口核对 19 组无鬼魂选址的原版采样，覆盖点按四格和挖掉两侧的泥土或石块支撑。检查每击伤害缓存、下一组 55 次随机抽取、四格和铭文清除、掉落位置与速度。独立模块另单测原版的 25 组采样，含白天刷鬼与上限。[生产回放](production-mining.log) · [独立原版采样](../../original-player-death/mining/REPORT.md)
- macOS 构建、签名校验与全量 Lean 回归通过。[构建](build-final.log) · [回归](regression.log)

鬼魂选址和前 200 帧追踪已有独立回放，生产 NPC 阶段仍待接入。键鼠铭文面板目前按原版的尺寸和素材绘制，富文本标签、光标旁完整预览文字、手柄虚拟键盘及拆除时的可见尘粒仍待对照。

[macOS ARM64 试玩包](Lean4Terria-v3.33.0-gravestone-edit-preview-macos-arm64.zip) · [带金墓碑的练习世界](../desktop-played.wld) · [练习角色](../desktop-played.plr)

解包并把两个练习档放到当前目录，再从终端运行。若想先改碑文再拆除，可先保存 `edited.wld`，随后用它重开，并给第二次 F5 指定新的输出文件名。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world desktop-played.wld \
  --player desktop-played.plr --export-world edited.wld --export-player edited.plr
```
