# Terraria 1.4.5.8 Classic 地牢音乐

普通原版世界预览接入 `Music_23` 地牢和 `Music_104` 骷髅王。骷髅王头或手在原版音乐感应范围时切战斗曲。地牢守卫使用同一套地牢群系条件，仍播地牢曲。战前和战后均按场景选择。新曲的淡入进度超过四分之一后，旧曲以每刻 0.005 淡出。途中换回仍在播放的曲目会从当前进度恢复。[官方 Wiki](https://terraria.wiki.gg/wiki/Music) · [Lean 选曲和混音](../../Lean4Terria/OriginalSkeletronPresentation.lean)

## 原版对照

- 在私有原版程序集副本执行 `Main.UpdateAudio_DecideOnNewMusic`，用 180 组场景核对两首曲的选择，覆盖地牢标记、深度、战后标记、守卫、骷髅王头和手的活动状态与感应距离。重跑此前 72 组骷髅王感应边界及血条对照。[原版选择 IL](../original-forest-old-man-curse/il/Main.UpdateAudio_DecideOnNewMusic.il) · [回放结果](replay.log) · [血条回归](boss-ui-regression.log)
- 执行原版 `Main.UpdateAudio` 和 `LegacyAudioSystem` 的两条普通曲目更新，用记录状态的 `IAudioTrack` 替代播放设备，WaveBank 就绪与焦点固定为真。1,270 刻内有完整切换、短时中断、换回重叠曲目和重新开始播放。两曲淡入值与传给设备的增益逐位一致，播放状态和启停次数一致。[采集日志](capture.log) · [原版采样](dungeon-music-native.json) · [Lean 回放](Replay.lean)

## 实际音频与试玩包

从本机 1.4.5.8 的 XSB 读到两个 cue 分别指向 XWB 的第 22 和 103 项（从 0 起算）。两项的循环起点均为 0，分别为 4,441,472 和 5,726,976 帧。[音轨元数据](cues.json)

Raylib 的 MS ADPCM 路径可推进播放时间，设备回调收到的采样全为零。现先用静态 WAV 解码器解到 16 位立体声 PCM，再交给流播放器。以生产 FFI 播放并测量音频回调，确认两首可同时发声、按序停止和重新开始。复测共享解码器的另七首现有曲目，每首都有非零采样。[解码代码](../../native/desktop.c) · [两首曲目音频检查](streams.log) · [原有曲目检查](prior-tracks.log)

最终签名包用种子 42 的平整地牢测试副本通过正常 `--original-world` 入口，验收后退出游戏进程。完整 Lean 回归、签名和校验和通过。压缩包内只有应用与许可文件，资源从本机 Steam 安装读取。[Lean 回归](regression.log) · [Apple Silicon 试玩包](../forest-desktop-integration/Lean4Terria-v3.33.0-dungeon-music-preview-macos-arm64.zip) · [校验和](../forest-desktop-integration/SHA256-dungeon-music.txt)

当前预览沿用 45% 播放音量。出地牢时已接入曲目会淡到静音。地牢外环境音乐、音乐盒、其它事件的选曲优先级和失焦时的音乐暂停有待接入。

## 复跑

```sh
python3 -I .lake/original-dungeon-music/capture.py --dungeon-music
lake env lean --run .lake/original-dungeon-music/Replay.lean .lake/original-dungeon-music/dungeon-music-native.json
```
