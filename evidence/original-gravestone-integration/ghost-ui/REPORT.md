# Terraria 1.4.5.8 Classic 墓碑鬼魂

铜镐拆除墓碑和敲掉普通泥石支撑时，`CheckSign` 在墓碑掉落后从玩家随机流抽一次 `Next(8)`。有空位且活动鬼魂少于两只时，正常生成路径会读取刚更新的地形，用相同随机流选址，并把 NPC 316 放进从槽 1 起的原版槽位。鬼魂在生成当帧进入 NPC 更新。玩家接触、木剑和铜短剑使用同一槽位表。死于鬼魂会生成含 Ghost 来源的碑文。干地中目标死亡或离开追击范围时，墓碑鬼魂按原版透明度和飞行分支退场。

## 原版对照

- 铜镐生产入口移除了碑体和铭文，拾取物为 321，样本鬼魂在槽 1 从 `(31772,4532)` 出发。接下来的 55 次玩家随机数一致。分别从零只、一只和两只活动鬼魂起步的样本中，每次敲击后的鬼魂计数与后续 55 个随机数一致。[连续回放](ghost-fade-replay.log)
- 连续比对 200 帧干地追踪，附加两条共 110 帧的死亡淡出轨迹。对照覆盖浮点位置和速度、朝向、动画格、活动状态、寿命、透明度和 NPC 随机流。两条淡出轨迹分别从静止出生及移动中触发，并覆盖零横速时的额外抽取。[原版淡出采集](native-fade.log)
- 192 个鬼魂掉落样本共 256 个原版阶段对上物品、叠数、初始位置、速度和后续 55 个随机数。90 铜基准价值可拆为铜币与银币，空的银币拆分仍推进拆分抽取。绿史莱姆此前的 216 个样本、318 个阶段和 15 条近战完整轨迹共 902 帧也重放通过。[鬼魂掉落](loot-replay.log) · [史莱姆掉落](slime-loot-regression.log) · [近战](starter-melee-regression.log) · [25 条拆碑回归](native-mining-regression.log)
- 用打包程序打开试验存档。按住左键用铜镐拆碑，拾取墓碑，原版 `NPC_316.xnb` 的鬼魂追近角色并造成伤害和死亡。F5 副本由原版和 Lean 分别读回。首次试玩记录了 6 座已拆墓碑和 3 条鬼魂碑文。含淡出的最终包再次实测拆碑、拾取和 F5，第二份副本读回另一次试玩的 12 座已拆墓碑。淡出使用连续原版轨迹验收。[试验存档](ghost-arena.wld) · [原版鬼魂读回](desktop-native-readback.json) · [首次 Lean 读回](desktop-lean-readback.log) · [最终包读回](desktop-fade-lean-readback.log)

## 试玩

[macOS ARM64 试玩包](Lean4Terria-v3.33.0-tombstone-ghost-preview-macos-arm64.zip) · [SHA-256](SHA256SUMS)

在已安装原版 Terraria 1.4.5.8 的 Mac 解压试玩包。将本目录的试验存档路径传给程序。需要写出改动时，给 `--export-world` 指定另外一个文件，再在游戏内按 F5。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world /path/to/ghost-arena.wld
```

本次逐帧对照范围为普通单人 Classic 的铜镐和干地鬼魂。水中、光照像素级对照、鬼魂淡出音效和粒子、拆碑的其他工具与支撑物分支还需对照。自然森林开场是后续生产接线。
