# Terraria 1.4.5.8 Classic 墓碑镐击

原版探针直接调用 `Player.PickTile(x, y, 35, -1)`（无修饰铜镐）。分别点击普通 style 2、金色 style 8 和既有存档中的金色 style 7 墓碑四格，以及两个支撑格。旧档来源为 `.lake/original-gravestone-integration/desktop-played.wld`，只在 `desktop-played-copy.wld` 上运行，校验原件和副本的 SHA-256，并在每组完成后重新校验原件。Lean 回放亦从该副本读取旧档地形与铭文。探针保留 `netMode=0`，取样设 `gameMenu=true` 且相机远离现场，直接测量铜镐算法与同一阶段的玩法随机流。

## 镐击、四格清理与回收

墓碑的单格伤害为 35。连续敲同一格时，前两次留下 35 和 70 点伤害，实际击破在第 3 次。用 35 镐力敲泥土支撑每次造成 70 点，第二次破。旧档的两个支撑是石块，各要 3 次。原版 `TileFrame` 在前两次敲墓碑时也会检查完整性。四格与支撑有效时保留铭文和墓碑。支撑检查采用 `SolidTileAllowBottomSlope`。

原版先清被击破的格。若是支撑，先生成 16×16 的支撑回收物，再按列从左到右、每列从上到下运行 `SquareTileFrame`。第一块现存墓碑格触发 `CheckSign`，按贴图帧找左上角和款式。发现缺格或失去支撑后，打开 `destroyObject`，余下的墓碑格按左上、左下、右上、右下的顺序清除，跳过先前已清掉的格。清除的格去活且帧值全为 `(-1,-1)`。递归进来的 `CheckSign` 由 `destroyObject` 短路。之后 `Sign.KillSign` 按左上角坐标清匹配的符号槽，才调用 `Item.NewItem`。探针在开始、未击破时分别读到原槽，在结束后恢复四个带正确帧的地格再查询，读到 `-1`。恢复格只用于查询，且发生在最终地形、掉落和 RNG 快照之后。

| 点击格 | 首个触发 `CheckSign` 的幸存格 |
| --- | --- |
| 左上 | 左下 |
| 左下、右上或右下 | 左上 |
| 任一支撑 | 左下 |

墓碑回收物的生成矩形以**触发格**的世界像素角 `(16x, 16y)` 为原点，宽高各 32。实际 16×16 物品居中，因此位置为 `(16x+8, 16y+8)`。出生速度按 `Next(-30,31)·0.1f`、`Next(-40,-15)·0.1f` 抽两次。style 2、7、8 分别回收 1174、3230、3231，style 0 回收 321。款式由触发格的横帧计算，超出 0–10 的款式沿用原版默认物品 321。

普通无鬼用例中，直接敲墓碑三个阶段分别抽 1、1、4 次。每击先抽 1 次裂纹随机数，最后一击另有 2 次回收物速度和 1 次刷鬼判定。泥土支撑分别抽 2、6 次，旧档石块支撑抽 2、2、6 次。未击破支撑的额外一抽来自活动中心格的 `TileFrameCosmetic`。真正移除支撑时依次抽裂纹、支撑物速度两次、墓碑物速度两次、刷鬼。

## 白天也可以刷鬼

`CheckSign` 在掉墓碑物品后抽 `WorldGen.genRand.Next(8)`，常规运行时它就是 `Main.rand`。单机 Classic 中，抽到 0 才评估活跃的 NPC 316 数量，少于 2 时调用 `NPC.SpawnOnPlayer`，目标为离触发格最近的玩家。已有两只鬼时仍消费判定抽取。此分支同时适用普通、金色墓碑和失去支撑的拆除，白天和夜间采用同一判定。专家与大师的判定分母分别为 4 与 2，联机客户端跳过判定。Lean 实现覆盖单机 Classic。

种子 4 的普通墓碑在白天和夜间均生成 NPC 316。白天初始有一只会再生成一只，已有两只保持两只。金墓碑用同一种子也在白天生成。种子 42 的四格与两支撑用例均消耗判定抽取。种子 35 的普通墓碑在右侧支撑被移除后也实际刷出鬼。鬼的选址由后续 `NPC.SpawnOnPlayer` 处理，使用同一随机流。原版种子 4 的成功样本中，NPC 选址另抽 20 次，种子 35 的支撑用例另抽 4 次。独立 Lean 回放核对判定和请求，之后用记录的选址抽数核对整体随机流，具体选址由生产侧的 NPC 接口负责。

## 生产接线

1. 构造 `GravestoneMiningWorld`，传入当前地形、地上物品、`Main.rand` 对应的玩家阶段流、铭文记录及当前 NPC 316 数量。该值的 `removals` 与 `ghostRequests` 可用于本次更新和验收。
2. 普通按键与镐具时序沿用现有铜镐入口。已满足工具范围和使用时机后，直接瞄准 85 号地格调用 `hitGravestone rules world hits cell 35`，采用其命中缓存和世界更新。若瞄准的是石块或泥土支撑，可以使用完整路径 `hitGravestoneSupport`。
3. 若接入现有通用框选分发，则在第一次 `KillTile` 及其本格掉落后，按原 `SquareTileFrame` 顺序在每个被访问的 85 号格调用 `GravestoneMiningWorld.frameTile`。可用 `squareFrame` 做仅含墓碑的局部扫描。该函数开启中心重置时会对尚存、无存档帧的普通方块消耗一次外观变体抽取。共用已有地形框选时，同一中心格的变体抽取只由一次调用负责。物品和符号变动已经包含在模型的结果里，生产侧应据 `signs` 是否变化设置世界 signs 脏标记。
4. 若已有原版选址实现，传入 `SpawnGravestoneGhost` 回调立即推进 NPC 316 的实际计数和 RNG。这一步跟在墓碑掉落和概率判定之后。默认回调只记录 `ghostRequests`，供调用方接线的范围为刷鬼判定以前的 RNG 和请求本身。

采集/回放限定在 Classic、干燥地形，关闭沙盒音频和视口粒子。可见尘粒和桌面音频的额外随机抽取仍由实际效果阶段推进。

```sh
.lake/original-player-death/mining/replay.sh --native
.lake/original-player-death/mining/replay.sh
```

原版入口证据见同目录的 `Player.PickTile.il`、`WorldGen.SquareTileFrame.il`、`WorldGen.CheckSign.il`、`WorldGen.SolidTileAllowBottomSlope.il`、`Sign.KillSign.il` 和 `NPC.SpawnOnPlayer.il`。每组 JSON 保留原版调用顺序、完整 RNG 表、逐击地块和掉落、符号槽与命中缓存。本次重跑通过 25 个用例、69 次镐击，并重新通过已有的 245 次投射物更新回放。输出见 `full-replay.log`。
