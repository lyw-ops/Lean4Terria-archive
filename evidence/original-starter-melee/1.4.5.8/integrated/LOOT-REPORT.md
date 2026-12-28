# 原版世界预览的绿史莱姆击杀与拾取

对照基准为 Terraria 桌面 1.4.5.8 Classic。木剑在玩家阶段击杀，铜短剑在 NPC 更新后的投射物阶段击杀。掉落使用击杀所在阶段的随机流，当帧进入地上物品更新，后续玩家帧可以拾取。已接入凝胶、铜币、体内物品、史莱姆法杖和红心路径。[史莱姆掉落](https://terraria.wiki.gg/wiki/Slimes)

- 本轮重跑 216 组原版掉落样本、318 个阶段，以及 15 组正式会话、902 帧。正式会话核对角色、史莱姆、投射物、掉落顺序、位置、速度、物品槽和拾取。红心落地、拾取和回血用体内红心夹具验证，自然掉心判定在独立原版样本中验证。[正式会话与掉落回放](loot-production-rng-session.log) · [重跑脚本](replay-session.sh)
- macOS 解包后，用键鼠分别完成两场击杀和拾取。铜短剑一场拾得 2 凝胶和 5 铜币，木剑一场拾得 2 凝胶和 3 铜币。两场 F5 双档均由原版读回，59 个背包数组格只有凝胶与钱币格变化，189 个练习场地块一致。木剑双档在 Lean 试玩重新打开后，背包保留这两组物品。[铜短剑读回](loot-copper-desktop-readback.json) · [木剑读回](loot-wood-desktop-readback.json)
- 原版探针确认，绿史莱姆的凝胶拾取前后均为 RGBA `(0,220,40,100)`，从物品 ID 加载的默认色为 `(0,80,255,100)`。Lean 使用原版贴图分两次绘制，物品运行时保留色值。新版解包实测用木剑拾得 1 个绿色凝胶和 4 铜币，F5 重开后凝胶为默认蓝色，原版读回两份副本。[原版探针](loot-native/gel-color-native.log) · [Lean 拾取回放](loot-native/gel-color-replay.log) · [新版双档读回](loot-color-desktop-readback.json)
- 地上凝胶使用预览光照。原版 `DrawItem` 的逐格光照调制和像素对照留待完整光照接入。[原版绘制调用](loot-native/Main.DrawItem.il)
- 最终试玩包接入了法力热度首帧、碎砖检查、普通地板尘粒的显式判断以及非左轮物品分支的玩家抽取。正式回放由 `State.step` 推进随机流。种子 42 的木剑在第 22 帧打到 7 HP，在第 45 帧击杀并掉 1 凝胶和 4 铜币。致死接触的角色状态通过回放，该帧的玩家随机流仍少 `KillMe` 和 `DropTombstone` 共 12 次抽取。可见粒子分配、自然生成、自然掉心的实机验证及装备加成仍待接入或确认。[独立与正式回放](../../../original-player-rng/production-replay.log) · [相邻机制重跑](../../../original-player-rng/replay-related.sh) · [桌面原版 IL 核对](../../../original-player-rng/mac-client-player-il-check.txt)
- 最终包解包实测木剑击杀、拾取 1 凝胶和 4 铜币、F5 导出并重开。原版读回两份副本，59 个背包数组格仅两格变化，189 个练习场地块一致。[最终包双档读回](loot-rng-desktop-readback.json)
- 全量 `lake exe lean4terria_test` 通过。更新老夹具中的重复补抽后，前景锤击 3,824 帧、后墙 789 帧、丢弃 777 帧和桶 1,751 帧均通过。[全量测试](loot-rng-regression.log) · [相关机制回放](../../../original-player-rng/related-replay.log)

[macOS ARM64 试玩包](Lean4Terria-v3.33.0-combat-rng-preview-macos-arm64.zip) · [练习地图](loot-arena.wld) · [练习角色](loot-practice.plr) · [文件校验](loot-rng-SHA256SUMS)

解包后从终端启动，练习地图和角色文件放在当前目录。第 1 格为铜短剑，第 2 格为木剑。Esc 打开背包，F5 导出两份副本。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world loot-arena.wld \
  --green-slime 2103,307 --player loot-practice.plr \
  --export-world edited.wld --export-player edited.plr
```
