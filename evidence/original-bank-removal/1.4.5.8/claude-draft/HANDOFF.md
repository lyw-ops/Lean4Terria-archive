# 交接：存钱罐、保险箱、护卫熔炉、虚空保险库的矿镐拆除与支撑拆除（原版 1.4.5.8 Classic）

本轮在仓库里只新增了一个文件：[Lean4Terria/OriginalBankMining.lean](../../../../Lean4Terria/OriginalBankMining.lean)，其他仓库源码一律没有修改。夹具、原版采集和验证都放在本目录下，`.lake/original-bank-removal/1.4.5.8/` 里已归档的资料原样保留。Steam 安装和真实存档只读：两次完整采集后，真实存档目录里都没有新文件（`native/work/real-saves-check.txt`）。

## 1. 结果

| 项目 | 结果 |
|---|---|
| 7 条归档轨迹的重采 | 每帧的输入、坐标、背包、方块变化、世界物品、随机数抽取次数和 bank 第 0 格逐字段与归档相同（`native/work/archive_check.txt`） |
| Lean 逐帧重放 | 7 条归档轨迹加 7 条新增原版轨迹，共 **2,800/2,800 帧**一致（`results.txt`）。核对内容：方块类型；物件格的帧；击打缓存，按最近顺序逐条比较格子、伤害和存活时间；新世界物品的槽位、物品、位置位和速度位；随机数抽取次数 |
| 支撑重检矩阵 | 5 种物件 × 13 种支撑 + 触发格变体 + 挖支撑 + 叠放链式坍塌，共 **88/88** 例一致（`boundary-results.txt`） |
| 反例对照 | 故意把虚空保险库的掉落改到左上角，重放立即报出 2 帧差异，说明对照能抓到这类错误 |
| 角色档 | 新进程原版读回：拆掉四种家具后 bank1–4 的内容与拆除前完全相同，独立解码器结论一致（`native/work/persist_banks.json`） |
| 可重跑 | `native/run.sh` 连跑两遍，19 个输出文件的 sha256 逐个相同（`native/work/determinism.txt`）；箱子采集单独连跑两遍也相同 |

## 2. 原版行为（IL 与原生帧一致）

**击打与积累范围**

- `Player.PickTile` 先用 `HitTile.HitObject(x, y, 1)` 找到这一格的击打记录，伤害按单格累积，不按整件物件。
  - 铜镐威力 35，四种家具都没有特殊伤害，每击 35，同一格第 3 击达到 100 后拆除。
  - 在保险箱的两个格子之间交替挖，要到第 5 击才拆除，也就是第一个格子的第 3 击（`x_safe_alternate_tl_br`）。原版把第二个格子的记录放在 `data[500]` 缓冲槽（`native/work/probe_hitslots.json`）。
- 每次有伤害的击打，`HitTileObject.AddDamage` 都会抽一次 `Main.rand.NextFloat()`，用于裂纹动画，在 `KillTile` 之前。

**多格毁坏**

1. 拆掉目标格：执行 `KillTile(x, y)`（这几种家具本身不掉物品），然后 `SquareTileFrame(x, y, true)`。
2. 依次对 9 个格子调用 `TileFrame`，顺序是 x−1、x、x+1 三列，每列从 y−1 到 y+1。
3. 第一个仍完好的物件格按类型调用检查：工作台 18 和存钱罐 29 用 `Check2x1`，保险箱 97 用 `Check2x2`，虚空保险库 491 用 `Check3x3`，护卫熔炉 463 用 `Check3x4`。
4. 检查函数核对每一格的类型和帧，以及下方支撑。任何一项不满足就置 `destroyObject`，对每一格执行 `KillTile`。
5. 只调用一次 `Item.NewItem(i·16, j·16, 32, 32, 物品)`，这个矩形取自**触发检查的那一格**；`Check2x1` 例外，先把 x 换成左格。所以同一件熔炉，挖的格子不同，掉落位置也不同：挖左下格时掉在 (2059,294)，挖右上格时掉在 (2060,292)。
6. 毁坏后再重框一遍：`Check2x1` 对两格各做一次 `SquareTileFrame(·, ·, true)`；其他三种对外扩一圈的范围逐格 `TileFrame`。

**支撑重检**

| 物件 | 下方每一格的要求 |
|---|---|
| 存钱罐 29 | 必须是桌子（`tileTable`），且不是半砖、不是上斜坡。被促动的桌子也算 |
| 工作台 18、虚空保险库 491、护卫熔炉 463 | `SolidTileAllowBottomSlope`：实心或顶部实心；不是半砖、未被促动；上斜坡只有平台在正确帧时才算 |
| 保险箱 97 | 存在且是实心或桌子，不是半砖。斜坡和被促动的方块都算支撑 |

**链式坍塌**

- 挖掉物件下面的土，土先掉落，物件在同一帧随后掉落。
- 挖掉存钱罐下面的工作台，存钱罐先掉，工作台后掉。
- 挖掉保险箱下面的工作台，同样是保险箱先掉，工作台后掉。

**`resetFrame` 抽样**

`Check2x1` 毁坏后，如果 `SquareTileFrame(x0, j, true)` 的中心格仍是活动的、非帧重要方块（例如一半是土的残缺工作台），`TileFrameCosmetic` 会再抽一次样，重新选择方块变体。

**容器内容**

四种个人存储的内容存在角色档（`Player.bank`…`bank4`）里，拆除家具不影响。原版存档只给 bank4 保存收藏标记，这是存档本身的行为，与拆除无关。

## 3. 随机调用

- 原生宿主中每帧在 `ItemCheck` 之前固定抽 3 次。击打有伤害时 `AddDamage` 抽 1 次，每件掉落物抽 2 次（`Next(-30,31)` 和 `Next(-40,-15)`）。
- 直接调用的结果：`KillTile` 失败击打不抽样，成功拆除只有掉落那 2 次；粉尘因不在屏幕内（`screenPosition = (0,0)`）不抽样（`native/work/probe_rng.json`）。
- **只在桌面客户端发生**：`KillTile_PlaySounds` 每次播放挖掘音效，`LegacySoundPlayer.PlaySound` 会抽 `Main.rand.Next(3)` 和 `Next(-10, 11)`，前提是音量大于 0 且声音可闻（`native/il/client/LegacySoundPlayer.PlaySound.il`，取自 Steam 的 `Terraria.exe`）。屏幕内的粉尘也会抽样。这两项取决于音量和镜头，所以 Lean 模块不抽，留给调用方处理，模块文档里也写了。
- 草地第一击变成土时原版多抽 4 次，属于地形重框，不在本模块范围内。重放时这些帧按原版计数推进随机流，结果里标为 note。另外两条存钱罐轨迹第 254 帧（收取阶段，没有击打）原版多抽了 5 次，来源未查。

## 4. Lean 实现

`Lean4Terria.OriginalBankMining` 提供以下接口：

- `World`：地形、世界物品、随机流、`destroying`（`destroyObject`）、掉落记录和抽样计数。
- `tileFrame`、`squareFrame`（含 `resetFrame`），以及 `check2x1`、`check2x2`、`check3x3`、`check3x4`。
- `afterKill w cell`：任何格子被 `KillTile` 后的重框，地面方块和物件格都适用。
- `hit rules w cache cell power`：一次 `PickTile`。
- `advance pick body rules w held target (addDamageDraw := true)`：铜镐每帧的处理。物件格交给 `hit`，其他格子交给 `OriginalMining.hitGround`；地面方块被挖掉时，先生成它的掉落，再调用 `afterKill`。

覆盖范围：工作台只映射样式 0，四种存储都只有一种样式；其他样式照样毁坏，但不掉物品。

## 5. 供主 Codex 合并的接入修改

> 收尾时（2026-11-17 03:00 前后）看到主 Codex 已经开始合并：`OriginalSession.lean` 已 import 本模块并改用 `OriginalBankMining.advance`。它在 `../integrated/` 下的完整构建通过，两个 harness 的重放也通过。以下各条仍供核对。

1. **`Lean4Terria/OriginalSession.lean`**
   - 加 `import Lean4Terria.OriginalBankMining`。
   - 用 [lean/Integration.lean](lean/Integration.lean) 中的 `useCopperPick` 替换 `State.useCopperPick`。
   - 这份替换已对当前的 `OriginalSession` 编译通过，但没有在游戏里运行过。
   - 替换后保留原签名，返回本帧第一件掉落物。
2. **`Lean4Terria/OriginalPlacement.lean`**：不必修改。
   - `afterMining` 里清除工作台另一半的逻辑在新路径下没有副作用（`Check2x1` 已经处理），平台重框继续使用。
   - 现有路径有两处与原版不同：工作台掉落位置偏了 8 像素（原版是矩形中心 `(左格·16+8, y·16+8)`）；工作台上的存钱罐也不会掉。新路径修正了这两点。
3. **`Lean4Terria.lean`**：如果希望默认目标编译这个模块，加一行 `import Lean4Terria.OriginalBankMining`。这次没有加，以免影响主线编译。
4. **打开中的存储**：家具被拆后，`OriginalBanks.inOpenRange` 检查锚点格类型，下一帧就会自动关闭，不用改。
5. **随机流**：会话的 `itemRandom` 不是原版的 Players 流。接入示例传了 `addDamageDraw := false`，地面击打的随机消耗保持现状；家具击打仍按原版顺序先抽 `AddDamage`。

## 6. 附加：世界箱（tile 21）的拆除、支撑和编号（只做了原版采集，没有写 Lean）

`native/chest_capture.py`，结果在 `native/work/chest_*.json` 和 `chest_summary.json`。为了不和 `run.sh` 抢同一份世界文件，这部分使用独立副本 `work/chest_world.wld`。

| 场景 | 原版结果 |
|---|---|
| 放置编号 | `Chest.FindEmptyChest` 扫描 0–7999，取最小的空位；坐标上已有箱子时返回 −1。seed42 副本上第一个空位是 174，连放两个得到 174 和 175 |
| 空箱被挖 | 铜镐 3 击，与家具相同，每击抽 1 次。`CheckChest` → `DestroyChest`，`Main.chest[174]` 置空，掉落物品 48。掉落矩形同样取触发格：挖左上格时掉在 (2060,295)，挖右上格时掉在 (2060,294) |
| 编号复用 | 拆掉 174 后再放一个箱子，又得到 174 |
| 非空箱被挖 | `CanKillTile` → `Chest.CanDestroyChest` 为假，伤害为 0。击打缓存会新建一条伤害 0 的记录，不抽样，箱子不动 |
| 锁着的金箱，空 | **可以挖掉**，3 击后掉落 306。锁不参与 `CanKillTile` 判定，归档报告第 7 节"用镐挖锁箱会被阻止"的推测不成立（`native/il/W.CanKillTile.il`、`il/chest-callers.txt`） |
| 锁着的金箱，非空 | 和其他非空箱一样，因为有内容而挖不动 |
| 挖箱子下面的土 | `CanKillTile` 的上方检查：上面是 21/88/467（以及树、祭坛等）且类型不同时，这一格不能挖，伤害为 0。空箱和非空箱都一样，所以箱子不会因为支撑被挖而掉落 |

如果以后要在 Lean 里接上箱子拆除，可以直接复用 `OriginalBankMining` 的触发格规则和 `afterKill` 顺序。还需要补三样：`CheckChest` 的支撑和类型核对、`CanDestroyChest`（读世界箱内容）、`Chest` 记录的删除。

## 7. 重跑

```bash
.lake/original-bank-removal/1.4.5.8/claude-draft/replay.sh            # 用已保存的采集重放（数秒）
.lake/original-bank-removal/1.4.5.8/claude-draft/replay.sh --native   # 先重跑原版采集（约 2 分钟）
```

`replay.sh` 用仓库现有的 `.lake/build` oleans 编译本模块和 harness，只读使用，不执行仓库的 lake build。产物在 `lean/build`，其中 `Lean4Terria/*.olean` 是指向仓库产物的软链接。

## 8. 文件

| 路径 | 内容 |
|---|---|
| `native/capture.py`、`capture2.py` | 7 条归档轨迹重采；7 条新增轨迹 |
| `native/probe_support.py` | 支撑矩阵 |
| `native/probe_rng.py`、`probe_hitslots.py` | 抽样来源；击打缓存槽位 |
| `native/persist_banks.py` | 角色档三进程核对 |
| `native/chest_capture.py` | 世界箱拆除、支撑和编号 |
| `native/il/` | 本轮读过的 IL：`P.PickTile`、`H.*`、`HTO.AddDamage`、`W.KillTile*`、`W.Check*`、`W.SquareTileFrame`、`W.TileFrame`、`W.SolidTileAllowBottomSlope`；`client/` 下是桌面版音效 |
| `fixture/`、`fixture-boundary/` | Lean 重放夹具 |
| `lean/Replay.lean`、`Boundary.lean`、`Integration.lean` | 两个 harness 和接入示例 |
| `results.txt`、`boundary-results.txt` | 重放结果 |
