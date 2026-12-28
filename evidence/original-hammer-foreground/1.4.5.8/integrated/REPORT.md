# 原版世界预览的前景锤击

锤子在正式的 `OriginalSession.State.step` 处理方块整形和后方墙壁。逐帧保存松手闩锁、原版命中缓存、受影响方块的帧变体及角色挤出偏移。地形改动通知液体调度和相邻取帧。木平台按邻格和坡向选择原版图集帧，斜面使用预切的台阶图，半平台裁去八像素，满足条件时补绘下方台阶脚。

- Terraria 1.4.5.8 的 `Player.Update` 采集有 20 组，共 3,824 帧。生产会话核对方块与墙、平台贴图坐标、计时、缓存、掉落编号和槽位、角色纵向挤出和随机流。回放逐帧输入原版记录的上一帧角色位置、速度及物品阶段前的随机抽取量。[前景回放](session-replay-final.log)
- 同样 3,824 帧的模块独立回放一致。九个改变可达行为的分支变更均被检出。另一个变更只涉及单人流程不会抵达的条件。[改坏对照](independent-replay-final.log)
- 原有 21 组背景墙放置、替换和拆除回放共 789 帧一致。[背景墙回放](old-wall-replay-final.log)
- 液体调度的正式会话回归通过 40 组、1,751 帧和 125 次出入液。[桶和海绵回放](buckets-regression.log)
- 在 macOS 解包运行试玩版。点按两次把石块打成斜坡，保留后方木墙。长按另一块石块，将其打成半砖，再拆除并拾取后墙。点按木平台将其打成台阶。实际 F5 导出两份副本，原版 1.4.5.8 成功载入。斜坡石块编号为 1、坡度 1、墙 4。半砖石块的墙为 0。平台编号为 19、坡度 1、墙 4、帧坐标 (432, 0)。玩家第一格木墙从 12 加到 13，其余原版背包数组槽位一致。[原版读回](desktop-readback.json) · [读回脚本](desktop-readback.py)
- 正式桌面二进制构建和全量 Lean 回归通过。试玩包使用临时签名，适用于 Apple Silicon 与 macOS 15.0 或更新版本。[构建日志](build-final.log) · [全量回归](regression-final.log)

当前实机使用木锤。锤的物品前缀、镐与换砖的完整共享缓存、特殊锤击目标、墙上附着物的连锁掉落、客户端音效尘粒待接入。已采样的普通地块变体和平台帧有实证，其他复杂地形的全部相邻贴图组合仍需验证。

[正式会话重跑](replay-session.sh) · [macOS ARM64 试玩包](Lean4Terria-v3.33.0-hammer-preview-macos-arm64.zip) · [试玩地图](hammer-preview.wld) · [试玩角色](hammer-preview.plr)

解包后从终端指定试玩地图和角色。输出文件请使用新的路径。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world hammer-preview.wld \
  --player hammer-preview.plr --export-world edited.wld --export-player edited.plr
```
