# Terraria 1.4.5.8 单机 `Player.ItemCheck_UseBuckets`：手写移植与原版逐帧对照

模块：`Lean4Terria/OriginalLiquidBuckets.lean`（新增，tracked 目录中唯一新增的文件）。`OriginalLiquid`、`OriginalSession`、
`OriginalDesktop` 均未改动，调用方式见 `SESSION-CALLS.md`。Steam 安装只读；对照使用私有只读世界副本 `probe/work/seed42_buckets.wld`
（与 `original-world/1.4.5.8-seed42/seed42_small.wld` 逐字节相同，chmod 444），宿主 HOME 为 `probe/home`，从未读写真实世界或角色存档。

**结论：普通桶、无底桶和吸水海绵共 40 个场景，1,751 帧逐帧一致（`out/compare.log`，40/40）。**

## 1. 移植范围（IL：`probe/il/`）

| 原版方法 | Lean |
|---|---|
| `Player.ItemCheck_UseBuckets`（取液与倒液两支、3×3 求和、门槛、补液顺序） | `advance`、`pickUp`、`pour` |
| `Player.PutItemInInventoryFromItemUsage`、`GetOrDropItem`、`Item.RequestNewItem` | `putFromUsage`、`Overflow` |
| `Player.ApplyItemTime`；`ItemCheck` 的挥动时钟、自动连用 | `OriginalItemUse.Timing.setTime / advance` |
| `Player.IsInTileInteractionRange(Simple, tileBoost)` | `OriginalMining.inToolRange body cell 5 3 tileBoost` |
| `SoundEngine.PlaySound(19, x, y, 1)`、`LegacySoundPlayer.PlaySound` 的音调抽取 | `Sound`、`Input.soundStarts` |

物品参数从运行时读出（`out/item_stats.json`）：

- 205/206/207/1128：useTime 10、useAnimation 15、tileBoost 0；
- 3031/3032/4820/4872/5302/5303/5364：5、12、2；
- 5304：3、8、3；
- 全部自动连用，堆叠上限 9999。

关键规则：

- **取液条件**：205 且目标不是微光；3032 且目标是水或微光；4872 且目标是岩浆；5303 且目标是蜂蜜；或者 5304。
  先按 x 外层、y 内层，对 3×3 内同类液体求和。目标液量为 0 时不动作；普通桶要求总和大于 100。
- **取液步骤**：先把结果桶放进背包，再播放音效、设 itemTime，然后清空目标、`SquareTileFrame(x, y, false)`、`AddWater`。
  若取得的量不足 255，按列序从 8 个邻格补足，每格同样 `SquareTileFrame` 加 `AddWater`。
- **倒液条件**：目标液量须小于 200；实心且不是平台顶面的方块拒绝，546 格栅例外；目标须为空或已是同种液体。
- **倒液步骤**：设为 255，`SquareTileFrame(x, y, true)`（由 `TileFrame` 入队）；普通桶再把空桶放回背包。
- **结果桶放到哪里**：先找 0–57 号格中第一个未满的同类堆叠；否则若所用格（58 = 光标）已空就放进去；否则 `GetItem`；
  仍放不下时在玩家 Center 生成物品，速度抽两次。
- **随机流**：桶的取帧连锁和溢出速度都用玩家流（`UpdatePlayers`）；液体流不受影响。

## 2. 采集方法

探针（`probe/blib.py`）复用液体接入轮的读档复现（先按时钟种子读档，再用 `Main.rand = UnifiedRandom(20261117)` 重放液体尾段，
Lean 侧用 `Runtime.load` 加同一种子）。之后按单机客户端初始化：本地玩家 1，Classic 新角色。每帧按原版顺序执行：

1. `SwapRandom("UpdatePlayers")`，写入按键状态与 `Main.mouseX/Y`；
2. 真正的 `Player.Update(1)`，其中 `ItemCheck` 调用 `ItemCheck_UseBuckets`；
3. `SwapRandom("UpdateItems")`，`UpdateWorld_Items`；
4. `mouseInterface = false`；
5. `Liquid.cycles 7`、`curMaxLiquid 25000`；
6. 每第二帧 `SwapRandom("UpdateLiquid")`，执行 `UpdateLiquid`。

每帧记录：

- ItemCheck 的输入：`controlUseItem`、`releaseUseItem`、`controlUseTile`、`tileTargetX/Y`、`position`（含位模式）、`selectedItem`、`noBuilding`；
- 挥动时钟：`itemAnimation`、`itemTime`、`itemAnimationMax`、`itemTimeMax`；
- 0–58 号格、光标物品、世界物品；
- 液体队列与缓冲；全图变化格（液量、种类、skip、checking、active、半砖、促动、斜坡、类型，按位打包）；
- 两条随机流的 SeedArray，由此算出抽取次数。

Lean 侧（`replay/Replay.lean`）用原版记录的输入逐帧调用 `OriginalLiquidBuckets.advance`，再执行 `Runtime.frame`，输出同样的量。
`probe/compare.py` 每帧比较以下各项：

- 挥动时钟；
- 0–57 号格与光标；
- 新生成的世界物品（按种类计增量，因为同类落地物会合并）；
- 队列与缓冲；
- 全图变化格；
- 液体流抽取次数；
- 玩家流上桶造成的抽取次数（原版取当帧抽取数减去本场景静止帧的基线：平台上是 3，池塘边是 5）。

两个场地：

- **平台**：在种子 42 天空 (1000, 100) 处铺一块 24 格宽的石台，台面在 y 110，用 FILL 与 SETTILE 写成，液体用 SETLIQ 直接写入、不入队，
  玩家站在 x 1008–1009；
- **真实地形**：不铺平台，直接用种子 42 的地面草地和池塘 A。

## 3. 对照结果（40/40 一致）

| 场景 | 物品 | 帧数 | 使用帧 | 落地 | 结果 | 说明 |
|---|---|---|---|---|---|---|
| `scoop_water` | 205×3 | 42 | [3, 13, 23] | 0 | 一致 | hold: three scoops, autoReuse, water buckets stack in slot 1, last empty bucket used up |
| `scoop_lava` | 205×2 | 32 | [3, 15] | 0 | 一致 |  |
| `scoop_honey` | 205×2 | 32 | [3, 25] | 0 | 一致 |  |
| `scoop_shimmer` | 205×2 | 26 | [] | 0 | 一致 | an empty bucket cannot take shimmer |
| `scoop_stack` | 205×3, 206×9999, 206×7 | 42 | [3, 13, 23] | 0 | 一致 | result goes to the first non-full stack (slot 4), the full 9999 stack is skipped |
| `threshold_low` | 205×2 | 22 | [] | 0 | 一致 | 3x3 water sum 100: refused (lava neighbour not counted) |
| `threshold_high` | 205×2 | 22 | [3, 19] | 0 | 一致 | sum 301: taken 60, topped up from (11,11) 41 then (13,10) 154 of 200 |
| `pickup_lava_mixed` | 205×2 | 22 | [3, 13] | 0 | 一致 | lava target, water neighbour ignored, partial top-up |
| `pour_water` | 206×3 | 42 | [3, 13, 23] | 0 | 一致 |  |
| `pour_lava` | 207×3 | 42 | [3, 15, 27] | 0 | 一致 |  |
| `pour_honey` | 1128×3 | 42 | [3, 25] | 0 | 一致 |  |
| `pour_partial` | 206×2 | 50 | [3, 13] | 0 | 一致 | 150 water: pour; 220 water: refused (>=200); 100 lava: refused (other liquid) |
| `pour_tiles` | 206×9 | 70 | [15, 27, 63] | 0 | 一致 | stone floor refused; platform 19 and grate 546 accept; half brick and slope refused |
| `contact_lava_water` | 207×1 | 42 | [3, 13, 23, 33] | 0 | 一致 | lava poured beside water: obsidian; then the empty bucket scoops |
| `contact_water_lava` | 206×1 | 42 | [3, 13, 23, 33] | 0 | 一致 |  |
| `contact_honey_lava` | 1128×1 | 42 | [3, 13, 23, 33] | 0 | 一致 |  |
| `contact_honey_water` | 1128×1 | 42 | [3, 13, 23, 33] | 0 | 一致 |  |
| `range` | 206×9 | 94 | [3, 27, 51, 75] | 0 | 一致 | reach edges: x 1014/1015, 1003/1002, y 104/103, 112/113 (an open shaft at x 1005) |
| `mouse_item` | 光标 205×1 | 32 | [3] | 0 | 一致 | bucket on the cursor (selectedItem 58): the water bucket replaces it on the cursor |
| `mouse_stack` | 206×9999; 光标 205×3 | 42 | [3, 13, 23] | 0 | 一致 | cursor stack not air, no open stack: GetItem stores the water bucket |
| `ground_drop` | 205×4, 2×9999, 2×9999 … | 32 | [3, 13, 23] | 3 | 一致 | full inventory, held stack never air: each water bucket is dropped at the player (two velocity draws); the inventory stays full so world-item pickup does not interfere |
| `mouse_right` | 205×2 | 22 | [] | 0 | 一致 | right button: no use |
| `hold_release` | 206×6 | 50 | [3, 21, 31, 42] | 0 | 一致 | taps, release mid-swing, re-press and hold |
| `real_meadow_lava` | 207×1 | 100 | [41, 51, 61, 71, 81, 91] | 0 | 一致 | lava bucket onto the surface meadow of lava_meadow (short grass 3 on grass 2, x 2060-2063, y 295), then the empty bucket keeps swinging |
| `real_pond_a` | 205×3 | 125 | [106, 116] | 0 | 一致 | pond A (x 2013-2033, y 308-317): (2013, 309) above the shore holds no liquid (refused), then two scoops at (2014, 310) |
| `bottomless_water` | 3031×1 | 42 | [3, 8, 13, 18] | 0 | 一致 |  |
| `bottomless_lava` | 4820×1 | 42 | [3, 15, 27, 39] | 0 | 一致 |  |
| `bottomless_honey` | 5302×1 | 42 | [3, 25] | 0 | 一致 |  |
| `bottomless_shimmer` | 5364×1 | 42 | [3, 8, 13, 18] | 0 | 一致 |  |
| `bottomless_refuse` | 3031×1 | 46 | [27, 32, 39, 44] | 0 | 一致 | lava 100: refused; water 210: refused; water 150: pours; then the open pit cell above (1012,110) takes pours |
| `shimmer_contact` | 5364×1 | 32 | [3, 8, 13, 21, 26, 31] | 0 | 一致 | shimmer poured beside shimmer / honey / lava / water: what the liquid engine makes of the contacts |
| `bottomless_range` | 3031×1 | 58 | [3, 8, 23, 28, 43, 48] | 0 | 一致 | tileBoost 2: reach x 1016 / 1017, 1001 / 1000, y 102 / 101 |
| `sponge_water` | 3032×1 | 42 | [3, 8, 13, 18, 23, 28] | 0 | 一致 |  |
| `sponge_low` | 3032×1 | 22 | [3] | 0 | 一致 | no threshold for sponges: 3x3 water 100 is absorbed |
| `sponge_kinds` | 3032×1 | 46 | [3, 8, 39, 44] | 0 | 一致 | super absorbent on walled pits: water yes, lava refused (falls to the pour branch), honey refused, shimmer yes |
| `sponge_lava` | 4872×1 | 34 | [15] | 0 | 一致 | lava absorbent: water and honey refused, lava yes |
| `sponge_honey` | 5303×1 | 34 | [15] | 0 | 一致 | honey absorbent: lava and shimmer refused, honey yes |
| `sponge_ultra` | 5304×1 | 48 | [3, 6, 13, 23, 33, 36] | 0 | 一致 | ultra absorbent: every liquid; the empty cell (1011,109) does nothing |
| `sponge_range` | 5304×1 | 38 | [3, 6, 23, 26] | 0 | 一致 | tileBoost 3: reach x 1017 / 1018, 1000 / 999 |
| `sponge_mouse` | 光标 3032×1 | 32 | [3, 8, 13, 18, 23, 28] | 0 | 一致 | sponge on the cursor: stays on the cursor |

（场景说明取自 `probe/scenarios.py`。`使用帧`取 Lean 侧 `Result.used`，每次使用都输出一个音效。）

### 要求逐项对应

- **普通空桶取水、岩浆、蜂蜜**：`scoop_*`。长按自动连用，每 10 帧一次；结果桶堆进第 1 格；最后一个空桶用完后，该格变成结果桶。
- **倒水、岩浆、蜂蜜**：`pour_*`。倒液后液体流走，目标降到 200 以下才能再倒；岩浆、蜂蜜流得慢，所以使用间隔更长。
- **微光限制**：空桶不能取微光（`scoop_shimmer`，0 次使用）；无底微光桶可以倒（`bottomless_shimmer`）；
  只有 3032 和 5304 能吸微光（`sponge_kinds`、`sponge_ultra`），4872、5303 都不能（`sponge_honey` 第三组）。
- **3×3 取液顺序与数量门槛**：
  - `threshold_low`：同类总和恰好 100，拒绝；旁边的岩浆不计入。
  - `threshold_high`：总和 301，取 60，按列序先从 (1011, 111) 补 41，再从 (1013, 110) 补 154，该格剩 46；岩浆邻格不动。
  - `pickup_lava_mixed`：以岩浆为目标时，水邻格不计入。
  - 海绵没有门槛：`sponge_low` 在总和 100 时照样吸走。
- **两种液体接触**：`contact_lava_water`、`contact_water_lava`、`contact_honey_lava`、`contact_honey_water`、`shimmer_contact`，
  包括接触后生成的方块和连锁取帧。`real_meadow_lava` 在真实草地上倒岩浆后，草和植物被烧毁。
- **容器堆叠与去向**：
  - 背包：`scoop_stack` 跳过已满 9999 的格子，放进第一个未满的堆叠。
  - 光标：`mouse_item` 中结果桶留在光标上；`mouse_stack` 中光标堆叠未空，结果桶由 `GetItem` 放进背包。
  - 地上：`ground_drop` 背包已满，3 个水桶落在玩家处，每次抽两次速度。
- **左右键与长按时钟**：`mouse_right` 中右键不触发；`hold_release` 覆盖点按、挥动中途松开、再按和长按，各帧的 itemAnimation 和 itemTime 都一致。
- **可放与不可放的地块**（`pour_tiles`、`pour_partial`、`bottomless_refuse`）：
  - 可放：平台 19、格栅 546，以及液量低于 200 的同种液体；
  - 不可放：石块、半砖、斜坡，液量不低于 200 的格，以及有其他液体的格。
- **范围**：
  - 普通桶（`range`）：x 1014 可、1015 不可；x 1003 可、1002 不可；y 104 可、103 不可；y 112 可、113 不可。
  - tileBoost 2（`bottomless_range`）：可达 x 1016、1001、y 102，外一格均不可。
  - tileBoost 3（`sponge_range`）：可达 x 1017、1000，外一格均不可。
- **原版音效**：IL 中 5 个调用点都是 `PlaySound(19, (int)position.X, (int)position.Y, 1, 1f, 0f)`，即 `Sounds/Splash_1`。
  每次使用发一次，倒在其他液体上等被拒绝的情况不发。dedicated 宿主不播放声音，所以只能核对调用点；音调抽取见 `SESSION-CALLS.md` 第 2 节。
- **无底桶**：`bottomless_*`。从不消耗，每 5 帧一次（useTime 5），倒液条件与普通桶相同。
- **吸水海绵**：`sponge_*`。从不消耗，种类限制如上，没有数量门槛。5304 的 useTime 为 3，所以每 3 帧一次（`sponge_ultra`、`sponge_range`）。
- **真实世界**：
  - `real_meadow_lava`：岩浆倒在草地上，玩家继续长按，空桶把岩浆取回后又倒出，共使用 6 次。
  - `real_pond_a`：先瞄准池塘 A 岸边上方的空格，被拒绝；然后取液两次。

## 4. 存档与重跑

```
.lake/original-liquid-buckets/run.sh                    # 全部：原版采集 → Lean 重放 → 对照 → Session 调用编译检查
.lake/original-liquid-buckets/run.sh --no-vanilla       # 只用已存的原版记录
.lake/original-liquid-buckets/run.sh scoop_water range  # 只跑指定场景
```

- `out/`：每个场景的 `*.vanilla.json` 和 `*.lean.json`，以及 `compare.log`、`SHA256SUMS`、`item_stats.json`。
- `evidence/normal/`：普通桶通过时存档的快照，含 25 个场景的数据、比较脚本、模块快照，校验和见 `normal.SHA256SUMS`。
- `evidence/special/`：无底桶和海绵的 15 个场景，校验和见 `special.SHA256SUMS`。
- `evidence/all/`：40 个场景的 `compare.log`、脚本，以及最终的模块快照。
- `probe/il/`：`ItemCheck_UseBuckets`、`PutItemInInventoryFromItemUsage`、`GetOrDropItem`、`Item.RequestNewItem`、`ApplyItemTime`、
  `IsInTileInteractionRange`、`SoundEngine.PlaySound`、`LegacySoundPlayer.PlaySound` 和 `LegacySoundPlayer.LoadAll` 的 IL。
- `replay/`：独立的 Lake 包（`lake build` 后得到 `bucket-replay`）。
- `session-check/`：调用建议的编译检查。
- 主项目里 `lake build Lean4Terria.OriginalLiquidBuckets` 也已通过。

## 5. 未覆盖与剩余

- **音调抽取**：真客户端在 splash 实际开播时会在玩家流上抽一次 `Next(-10, 11)`。已按 IL 移植为 `Input.soundStarts`，探针无法实测。
  默认关闭时，与 dedicated 宿主和静音客户端一致。
- **溢出物品的出生坐标**：按 IL 推出（`RequestNewItem` 以玩家 Center 为物品框中心），探针没有导出物品坐标；种类、数量和速度抽取都已核对。
- **`noBuilding`**：原版检查到它就直接返回，Lean 有同样的分支，但没有构造对应场景。场景里也没有促动（actuated）方块。
- **多人模式**：`NetMessage` 同步不在单机范围内。
- **整条 Session 链路**：对照是在模块层用原版输入逐帧做的；`State.step` 的完整流程（玩家移动、`grabItems`）没有和原版逐帧对照。
  调用代码只做了编译检查。
