# 铜斧砍森林树的原版轨迹，以及木工作台与木平台配方（1.4.5.8 Classic）

用本机 Steam 版 `TerrariaServer.exe` 1.4.5.8 的原版代码（在私有宿主中运行，只读使用游戏文件），在 seed42 世界的专用副本 `work/seed42_tree.wld` 上，让新建的 Classic 角色手持**无前缀铜斧（3506，prefix 0）**，走本地 `Player.Update` 砍树。

- 主轨迹（`tree_A_bottom_hold.json`）在不同进程里重跑，逐字节一致。
- 6 个“砍倒”帧的随机数调用顺序，全部由 Players 流的逐次回放解释到每一次抽取。
- 真实世界、角色存档和 Steam 文件都没有改动。

## 1. 命令

全部重建，约 10 分钟：可达性测试、7 个场景、随机数核对、配方读取。

```bash
cd /tmp/scratchpad/tree && ./run.sh
```

只重放主轨迹，或任选场景：

```bash
cd /tmp/scratchpad/tree && ./run.sh A_bottom_hold
```

单独核对随机数调用顺序：

```bash
cd /tmp/scratchpad/tree && python3 rngverify.py work/tree_A_bottom_hold.json
```

列出任意一帧的原始抽样，以及按 `Next(2)`、`Next(3)`、`Next(35)` 和速度公式换算后的值：

```bash
cd /tmp/scratchpad/tree && python3 rngreplay.py work/tree_A_bottom_hold.json 263
```

## 2. 出生区与树的位置

**从出生点步行到不了任何树。** 角色从出生点 (2102, 脚下 307) 出发，用真实 `Player.Update` 按住方向键，并按“按 15 帧 / 松 15 帧”和“按 20 / 松 10”两种节奏跳跃，各跑 600 帧：

- 向左最远到 x 2090.63，被谷底西侧约 11 格高的崖壁挡住；
- 向右最远到 x 2105.75，卡在头顶 y 298–299 的草地檐下。

出生点在一个封闭的坑里，要挖或者搭方块才能出去。原始数据见 `work/reach_from_spawn.txt`。

因此砍树场景把角色**直接放在树旁的地面上**：位置设为 (站立格 x×16, 地面行×16 − 42)，速度为 0，再空跑 10 帧落定。这是唯一的非原生步骤，已在 JSON 的 `player.placement` 中注明。

最近的普通森林树（帧数据取自原版加载结果，也就是 `.wld` 中保存的帧；格式为 (y, frameX, frameY)）：

- **树 A**：出生点左侧约 50 格，长在草地 (2052,296) 和 (2053,296) 上，共 11 格。主场景用它，角色站在 x 2055。
  - x=2052（树干）：(289, 22, 242) 树冠、(290, 44, 88)、(291, 22, 44)、(292, 66, 88)、(293, 88, 0)、(294, 66, 66)、(295, 0, 154) 最底格
  - x=2051：(293, 44, 242) 左枝
  - x=2053：(292, 88, 66)、(294, 66, 220) 右枝、(295, 22, 132) 根
- **树 B**：出生点右侧约 54 格，树干 x 2156，y 269–296，地面行 297，共 35 格。树冠在 (2156,269)，附属格在 x 2155 和 2157。角色站在 x 2152。
- 另外还有：树 C，树干 x 2160，y 272–296；树 D，x 2040，y 285–294。完整清单见 `../frame/trees.json` 和上一轮的帧数据。

## 3. 铜斧与砍树规则（读自 IL，并经实测验证）

**物品 3506 的数据**：axe 7，useTime 21，useAnimation 30，tileBoost −1，autoReuse 为真，伤害 3。

**触达范围**：tileBoost −1 时，x 方向为玩家碰撞框左右各外扩 4 格，y 方向上下各外扩 2 格。角色站在 x 2055 时，可达 x 2051–2060；站在 x 2058 时只能到 x 2054–2063，树干不在范围内。

**每次命中的伤害**：在 `ItemCheck_UseMiningTools_ActuallyUseMiningTool` 的斧头分支里，伤害为 `(int)(axe × 1.2f) = 8`（仙人掌另乘 3，getGoodWorld 再乘 1.3）。若 `CanKillTile` 为假，伤害为 0。伤害累积在 `hitTile` 中**被瞄准的那一格**上：

- 累积 ≥100 时，执行 `ClearMiningCacheAt`，再对该格执行 `KillTile`；
- 不足 100 时，执行 `KillTile(fail: true)`。

两种情况都会接着调用 `ApplyItemTime`，把 itemTime 设为 21。所以要 **13 次命中**（8×12 = 96，第 13 次清零并砍断）。

**断开后的连锁**：被砍断的格子会通过 `CheckTree` 带走所有失去支撑的格子，这些格子在**同一帧**消失。

**掉落规则**：每个消失的树格在 `KillTile_GetTreeDrops` 中处理：

1. 若是树冠或树枝（frameX ≥ 22 且 frameY ≥ 198），且不是多人客户端：`genRand.Next(2) == 0` 时，额外掉一个橡实 27（需要 `TreeTypeDropsAcorns`，森林树满足）。
2. 掉木材 9。
3. 找离树底最近的玩家，读取他**手持物品的 axe 值**。`genRand.Next(35) ≤ axe`，或者 `Main.rand.Next(3) == 0`，就掉 2 块木材；其中 `Next(3)` 只在 `Next(35) > axe` 时才抽取。
4. `KillTile_DropItems` 用 `Item.NewItem` 在该格左上角生成掉落物，大小 16×16，速度为 vx = `Next(-30,31) × 0.1`、vy = `Next(-40,-15) × 0.1`。

在非世界生成期间，`genRand` 就是 `Main.rand`；砍树发生在 Players 阶段，所以用的是 SwapRandom 的 "UpdatePlayers" 流。

**树木摇晃**：第一次**没砍断**的命中，走 `KillTile(fail)` → `WorldGen.ShakeTree`。每棵树按树底坐标登记在 `treeShakeX/Y` 中，同一棵树只摇一次（上限 `maxTreeShakes`，由 `ResetTreeShakes` 重置）。摇晃会做一长串概率判定（`Next(50)`、`Next(12,21)`、`Next(300)`、`Next(200)`、`Next(1000)` 等）。本次两棵树都只摇出一个**橡实**，从树冠掉落。这一帧共抽取 97 次，橡实的速度对应流中第 13、14 次抽样。

## 4. 场景结果

全部都是在空闲 10 帧之后开始。帧号 t 从 1 计，玩家从 t11 开始按键。

| 场景 | 目标 | 命中节奏 | 断开帧 | 消失的格子 | 掉落（Players 阶段后、合并前） | 结束时背包 |
|---|---|---|---|---|---|---|
| `A_bottom_hold`（主轨迹） | 最底格 (2052,295)，按住 | t11、32、53…242，每 21 帧，hitTile 为 8、16…96 | t263 | 全部 11 格 | 摇晃橡实 1（t11）；倒下时木材 16（11 堆）+ 橡实 2（来自树冠和左枝） | 橡实 2、木材 10，其余还在地上 |
| `A_middle_hold` | 中段 (2052,292) | 同上 | t263 | 只消失 5 格：(2052,289–292) 和 (2053,292)，树桩留下 | 木材 7 + 橡实 1 | — |
| `A_branch_hold` | 左枝 (2051,293) | 同上 | t263 | 只消失这一格 | 木材 1，这次没有橡实（`Next(2)` 抽到 1） | — |
| `A_out_of_reach` | 站在 x 2058，目标最底格 | 照常挥动（itemAnimation 29→…），但 itemTime 一直为 0 | 无 | 无 | 无，hitTile 一直为 0 | — |
| `A_bottom_taps` | 最底格，每 40 帧点击 1 帧 | 每次点击都命中：t11、51…451 | t491 | 11 格 | 木材 16 + 橡实 3 | — |
| `A_bottom_fast_taps` | 最底格，每 12 帧点击 1 帧 | **每 24 帧命中一次**：点击时若 itemTime 还没归零就无效，下一次点击才命中 | t299 | 11 格 | 木材 18 + 橡实 2 | — |
| `B_bottom_hold` | 树 B 最底格 (2156,296) | 每 21 帧 | t263 | 全部 35 格 | 木材 50 + 橡实 3 | 木材 32 |

**格子消失的顺序**（就是掉落物的生成顺序）：先是被砍的格子，然后沿树干向上；同一行的树枝紧跟在该行树干之后；最后是另一侧的附属格。树 A 的顺序为：

(2052,295) → (2052,294) → (2052,293) → (2051,293) → (2052,292) → (2052,291) → (2052,290) → (2052,289) → (2053,292) → (2053,294) → (2053,295)

## 5. 随机数调用顺序（逐次抽取已验证）

**本地单人模式**（`Main.netMode = 0`）下，砍断那一帧 "UpdatePlayers" 流的调用顺序：

1. 先有 4 次（按住场景）或 3 次（`A_bottom_taps`）抽取，都发生在第一个树格之前。其中每帧 `Player.Update` 自身固定消耗 3 次，命中时 `HitTileObject.AddDamage` 还会调用一次 `Main.rand.NextFloat` 计算裂纹动画。
2. 然后按第 4 节的消失顺序，对每个树格依次执行：
   - 若是树冠或树枝帧：`Next(2)`；
   - `Next(35)`，必要时再 `Next(3)`；
   - 木材的 `NewItem`：vx、vy 两次；
   - 若掉橡实：橡实的 `NewItem`：vx、vy 两次。

`rngverify.py` 从记录下的 `SeedArray` 和 `inext` 起，逐次回放 `UnifiedRandom`（包括 `InternalSample`、`Sample`、`Next(n)`、`Next(a,b)`），把每个格子的“是否掉橡实、几块木材、每个物品的 vx 和 vy”与原版结果按 float 位逐一比对。6 个砍断帧全部吻合：

| 场景 | 本帧抽取数（全部解释） |
|---|---|
| `A_bottom_hold` | 52/52 |
| `A_middle_hold` | 26/26 |
| `A_branch_hold` | 9/9 |
| `A_bottom_taps` | 54/54 |
| `A_bottom_fast_taps` | 52/52 |
| `B_bottom_hold` | 148/148 |

其他帧：没砍断的命中帧是 4 次（3 次基础加 1 次 `NextFloat`）；普通帧是 3 次；出生后第一帧是 5 次；摇晃帧是 97 次。

## 6. 需要标记的路径

- **多人模式**：本次 `netMode = 0`。按 IL：
  - 多人客户端（`netMode = 1`）在 `ActuallyUseMiningTool` 里会本地调用 `KillTile`，并发送 `NetMessage 17`；
  - `KillTile_GetTreeDrops` 在 `netMode = 1` 时跳过橡实的 `Next(2)`；
  - 掉落物由服务器的 `KillTile_DropItems` 生成，因此客户端的随机数流和掉落位置与本轨迹不同。

  本轮没有采集多人模式。
- **受控的随机数**：`Main.SwapRandom(name)` 为每个更新阶段保留独立的随机数流，在第一次使用时以世界种子 42 建立。宿主中这两条流都从进入世界后的第一帧开始；真实对局里它们自进入世界起就一直在消耗，所以具体抽到的值取决于之前的历史。可以把每帧的 `players_stream_state_before` 当作已知状态来做逐位对照，JSON 里在所有非 3 次抽取的帧都提供了这一状态。
- **前缀**：本轮的斧头由 `SetDefaults(3506)` 生成，prefix 为 0。
  - 前缀会在 `ItemCheck` 里通过 `TryGetPrefixStatMultipliersForItem` 改变 useTime 和 useAnimation，从而改变命中节奏（例如上次角色样本中铜斧的前缀 38）。
  - 前缀不改变 axe 值。每次命中的伤害 `(int)(axe × 1.2)`，以及双倍木材判定读取的“最近玩家手持物品的 axe 值”，都与前缀无关。

## 7. 木工作台与木平台（读自原版 `Main.recipe`，共 3,603 条）

| 物品 | 配方 | 合成站 | 放置后的地块 |
|---|---|---|---|
| 木平台 94 | 木材 9 ×1 → **×2**，配方序号 299 | 无（`requiredTile = −1`，徒手合成） | 地块 19，placeStyle 0 |
| 木材 9 | 木平台 94 ×2 → ×1，配方序号 300（拆回木材） | 无 | — |
| 木工作台 36 | 木材 9 ×10 → ×1，配方序号 1014 | 无（徒手合成） | 地块 18，placeStyle 0；放置后本身就是合成站 18 |

- 这几条配方都没有使用“任意木材”之类的配方组（`acceptedGroups` 为空），只接受普通木材 9。
- 木材 9 可放置为地块 30，橡实 27 可放置为地块 20（树苗）。木材、木平台、木工作台都可消耗、autoReuse 为真，useTime 10，useAnimation 15。完整读数见 `work/recipes.json`。
- 配方在 `Main.Initialize_AlmostEverything` → `Recipe.SetupRecipes` 中建立；木平台配方位于 `SetupRecipes` IL 中 `createItem.SetDefaults(94)` 加 `stack = 2` 的那一段。

## 8. 文件

全部在 `/tmp/scratchpad/tree/`：

- `work/tree_A_bottom_hold.json`：**可重放的主轨迹**，格式 `lean4terria-tree-chop-v1`。内容包括：
  - 文件头：世界、角色、放置方式、每帧的执行顺序；
  - 砍树前所有树格及其帧；
  - 每帧的输入（`controlUseItem`、鼠标所在格）、`tileTarget`、玩家位置和速度（含 float 原始位）、itemAnimation、itemAnimationMax、itemTime、itemTimeMax、toolTime、hitTile[0..3] 的累积值；
  - 本帧消失的树格、剩余树格数、Players 流的抽取次数（非 3 次的帧附带抽取前的流状态）；
  - Players 阶段之后与 Items 阶段之后的世界物品（ID、数量、位置和速度原始位、尺寸、存在时长、是否被吸取）；
  - 背包。
- 其余场景：`work/tree_A_middle_hold.json`、`tree_A_branch_hold.json`、`tree_A_out_of_reach.json`、`tree_A_bottom_taps.json`、`tree_A_bottom_fast_taps.json`、`tree_B_bottom_hold.json`，以及 `SHA256SUMS`。
- 其他输出：`work/rngverify.txt`、`work/reach_from_spawn.txt`、`work/recipes.json`、`work/treerun.log`。
- 脚本：
  - `run.sh`
  - `treerun.py`：场景定义
  - `treelib.py`
  - `rngverify.py`、`rngreplay.py`
  - `reach_test.py`
  - `recipes.py`
- 宿主：`tools/build_host.py` 新增 `RECIPE`（67），用于读取单条配方。
- `il/`：本轮读过的 `KillTile_GetTreeDrops`、`KillTile_DropItems`、`KillTile_GetItemDrops`、`CheckTree`、`ShakeTree`、`TreeTypeDropsAcorns`、`Recipe.SetupRecipes` 的 IL。

## 9. 没覆盖的部分

- 从出生点挖出一条路走到树旁的完整过程。
- 多人模式。
- 摇晃帧那 97 次抽取的逐项分解。
- 砍断后掉落物的完整拾取过程。主轨迹里已经记录了拾取：结束时背包有木材 10、橡实 2，其余还在地上。
- 其他树种（例如腐化树、红木树，它们的木材 ID 来自 `GetTreeType` 的分支）。
- 砍倒后剩余树桩的重新框架化。
