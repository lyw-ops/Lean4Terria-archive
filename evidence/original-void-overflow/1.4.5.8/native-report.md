# 虚空袋与虚空保险库的拾取溢出（原版 1.4.5.8 Classic）

## 测试条件

- 运行的是本机 Steam 版 1.4.5.8 的 `TerrariaServer.exe`，宿主为私有 Mono。游戏程序集、Steam 安装目录和真实存档全程只读。
- 宿主从 `.lake/original-crafting/1.4.5.8/native-probe.txt` 记录的探针复制而来，经由 banks 那一轮的副本，放在 `.lake/original-void-overflow/native/`。本轮只给宿主加了一处功能：`REGSETF` 支持写入 `float` 和 `Vector2`，用来设定世界物品的精确位置和速度。
- 每个场景的宿主进程使用独立的 `<case>.save` 作为 `Program.SavePath`，`TMPDIR` 也指向本目录的 `home/`。
- 世界用 `work/seed42_tree.wld`，它是 `source/seed42_small.wld` 的副本，sha256 为 `910d73d8…75652`。运行前后，源文件和副本的哈希都没有变化。
- 角色是内存里用原版代码新建的 Classic 本地玩家 1（`Main.myPlayer = 1`），站在出生点的平地上：x = 2055，地面 y = 296，`position = (32880, 4694)`。
- 夹具都通过原版 API 写入：`SetDefaults`、`netDefaults`、`Prefix`、`Item.NewItem`，或者用反射写字段。世界物品先用 `Item.NewItem` 生成，再把 `position`、`velocity` 和 `grabDelayTime = 0` 改成精确值。
- 逐帧顺序与原版 `DoUpdateInWorld_Inner` 相同：

  1. 前快照
  2. `SwapRandom("UpdatePlayers")`
  3. 按键
  4. `player.Update(1)`，其中 IL_055e 锁存 `IsVoidVaultEnabled`，IL_6b2e 调用 `GrabItems`
  5. 后快照
  6. `SwapRandom("UpdateItems")`
  7. `UpdateWorld_Items()`
  8. 物品快照

- 默认每个场景先空跑 1 帧再生成物品，这样前快照里的锁存位已经由 `Update` 写过一次。B10f 不空跑，专门用来看新角色的第一帧。

## 结果概况

- 52 个场景，每个场景单独加载世界、单独新建角色。
- `native/run.sh` 连续完整跑了两遍，55 个输出文件的 sha256 逐个相同。真实存档目录 `~/Library/Application Support/Terraria` 中没有比本次运行更新的文件（`native/work/real-saves-check.txt`）。
- 手工移植的 Lean 草稿重放了全部 137 步 `GrabItems` 或帧间 `PickupItem`。背包 58 格、虚空保险库 40 格（含前缀和收藏）、地上物品的堆叠，以及被吸物品的速度 `Float32` 位和 `beingGrabbed`，均与原版逐位一致（`results.txt`）。

```bash
.lake/original-void-overflow/1.4.5.8/replay.sh --native
```

上面这条命令会重跑原版采集（约 45 秒）、导出夹具、编译草稿并完成重放。不加 `--native` 时，只用已保存的原版数据重放。原版那一侧也可以单独运行：

```bash
.lake/original-void-overflow/native/run.sh --il
```

## 0. 结论速览

### 三个判断的差别

| 名称 | 原版实现 | 谁在用 | 求值时机 |
|---|---|---|---|
| `useVoidBag()` | 实时扫描 `inventory[0..57]`，找 `type == 4131 && stack > 0` | 制作取料 `Recipe.CollectItemsFromChests`、`QuickStacking`、快捷回血/回蓝/增益、团结药水、`HasItemInInventoryOrOpenVoidBag`、`TileInteractionsUse`（`il/void-callers.txt`） | 每次调用都重新算 |
| `IsVoidVaultEnabled` | `voidVaultInfo` 的 bit 0 | `GetItem` IL_0114、`ItemSpaceForCofveve` IL_0001、网络同步 | 本地玩家在 `Player.Update` IL_055e 写入 `HasItem(4131)`，早于同帧 IL_6b2e 的 `GrabItems`。存档读入时取存档里的值 |
| `CanVoidVaultAccept(item)` | `!questItem && type != 3822` | `GetItem`、`GetItem_VoidVault`、`ItemSpaceForCofveve` | 只看物品，与袋子无关 |

- `IsVoidVaultEnabled` 是每帧锁存的值，`useVoidBag` 是实时值。正常游戏里两者在 `GrabItems` 时总是相等：袋子开关发生在界面那一侧，下一帧的 `Update` 会先重新锁存，再执行拾取（C25）。
- 只有在两帧之间直接调用拾取逻辑时，两者才会不同。C26 中锁存为真而袋子已关闭，物品照样进了保险库。C27 中锁存为假而袋子已打开，物品留在地上，下一帧才进保险库。
- 新角色第一帧 `Update` 之前，锁存位是 0，但 IL_055e 在 `GrabItems` 之前就已执行，所以第一帧照样可以溢出（B10f）。
- 闭合的虚空袋（5325）不影响拾取（C20）。两种袋子同时携带时，以打开的袋子为准（C21）。这和制作取料不同：制作那边只要有闭合袋就会排除保险库（banks 那一轮的结论）。

### `GetItem(item, PickupItemFromWorld)` 的顺序（`il/P.GetItem.il`）

`PickupItemFromWorld` 的设置为 `CanGoIntoVoidVault = true`，`NoCoinMerge = false`（`il/GIS.cctor.il`）。

1. **唯一堆叠（IL_000e）**：`uniqueStack && HasItem(type)` 时原样返回。1.4.5.8 中没有任何物品设置了 `uniqueStack`（`work/item_scan.json`）。D39 用夹具强行设置后验证了这个分支。
2. **弹药（IL_002f）**：`FitsAmmoSlot` 时先调用 `FillAmmo`。先叠入 54–57 格中能叠的格子（只检查 `CanStack`），然后在 `CanFillEmptyAmmoSlot` 为真时占用第一个空弹药格。凝胶的这个属性为假，不会占空弹药格（D32、D33、D35）。
3. **已占格（IL_0056）**：钱币从 −4 开始循环，即先 50–53 格，再 0–49 格；其余物品只走 0–49 格。判定用 `CanItemSlotAcceptPickup`，收藏的 `OnlyNeedOneInInventory` 格拒收（D46）。每叠一次调用 `DoCoins(i)`。
4. **快捷栏（IL_008a）**：非钱币且 `useStyle != 0` 的物品，先找 0–9 格中的第一个空格（A02a）。
5. **空格（IL_00b9）**：收藏物品从 0 向上找，否则从 49 向下找；钱币的范围是 53→0（A01、A02b）。
6. **虚空保险库（IL_010b）**：条件是 `CanGoIntoVoidVault && IsVoidVaultEnabled && CanVoidVaultAccept`。

   - 先扫描 40 个已占格，判定只用 `CanStack`，不检查收藏（B11、B17、D48），也不调用 `DoCoins`。
   - 再找第一个空格，存入后调用 `DoCoins(i)`。这个下标作用在 `inventory[i]` 上，而不是 `bank4[i]`（D31）。

7. 剩余部分留在地上。可能先部分入包再溢出（B15），也可能保险库只收下一部分、余下的留在地上（B18）。

### 吸取（`GrabItems` IL_009c–IL_0296）

- 物品与玩家碰撞盒相交时调用 `PickupItem`，进而调用 `GetItem`。
- 只进入 42 像素的吸取框时，先调用 `ItemSpace` 判断（`il/P.ItemSpace.il`）：

  - 前 50 格（钱币为 54 格）中有任一格满足 `CanItemSlotAcceptPickup`，返回 `(true, false)`。
  - 物品满足 `ammo > 0 && !notAmmo` 时，检查 54–57 格的 `CanGoIntoAmmoOnPickup`，满足则返回 `(true, false)`。
  - 54–57 格中任一非空、未满且与物品 `CanStack` 的格子，返回 `(true, false)`。
  - `ItemSpaceForCofveve` 成立时，返回 `(true, true)`。该函数要求 `IsVoidVaultEnabled && CanVoidVaultAccept`，且保险库中有格子满足 `CanItemSlotAcceptPickup`。

- `ItemIsGoingToVoidVault` 为真时，调用 `PullItem_ToVoidVault`，即 `PullItem_Pickup(12, 5)`：

  ```
  v = (v * 4 + dir * 12 / |dir|) / 5
  ```

  其中 `dir` 指向玩家中心。从 22 像素外起步，连续吸取 5 帧后，第 6 帧接触并收入保险库（E50）。普通的 `PullItem_Common(0.75)` 要吸 10 帧，第 11 帧才接触（E51）。两种速度的 `Float32` 位都已对上。
- 保险库满时既不吸也不拾（B13、E52）。中途关袋，吸取当帧停止，物品按普通运动减速（E53）。
- 背包里只要有能叠的格子，就走普通吸取，哪怕放不下全部。接触后先填满背包，余下的进保险库（E54）。

### `ItemSpace` 与 `GetItem` 判定不对称

保险库的收藏格中放着 `OnlyNeedOneInInventory` 物品（如铜斧），其余格子全满时，`ItemSpaceForCofveve` 判定放不下，物品不会被吸过来。但只要物品接触到玩家，`GetItem_FillIntoOccupiedSlot_VoidBag` 只检查 `CanStack`，物品就会叠进那个收藏格（D45）。背包那一侧两处都用 `CanItemSlotAcceptPickup`，判定一致（D46、D47）。

## 1. 场景与结果

逐帧前后分栏的快照见 `cases.md`，原始数据见 `native/work/case_*.json`。可达性一栏：「正常」指正常游戏可以出现；「夹具」指依赖界面不允许的放置方式，或者需要帧间宿主调用。

| 组 | 场景 | 可达性 | 原版结果 |
|---|---|---|---|
| A 无袋 | A01 只剩 30 号空格 | 正常 | 泥土进 30 号格 |
| | A02a/b 4 号和 30 号空 | 正常 | 泥土有 `useStyle`，进 4 号（快捷栏）；凝胶从后往前找，进 30 号 |
| | A03 12 号格凝胶 9990，掉 20 | 正常 | 9 个入包，11 个留在地上 |
| | A04 背包满 | 正常 | 不动 |
| B 开袋 | B10 / B10f 保险库空 | 正常 | 进 `bank4[0]`；新角色第一帧也能溢出 |
| | B11 5 号格凝胶 100 | 正常 | 叠成 107 |
| | B12 0–4 号格放泥土，5 号格凝胶 9990，掉 30 | 正常 | 5 号格叠到 9999，余下 21 进 6 号格 |
| | B13 保险库满 | 正常 | 不动，`ItemSpace` 为假 |
| | B14 保险库满，17 号格凝胶 9000 | 正常 | 叠成 9007 |
| | B15 背包 12 号格凝胶 9990，掉 30 | 正常 | 9 个入包，21 个进 `bank4[0]` |
| | B16 背包有空格 | 正常 | 进背包，保险库不变 |
| | B17 保险库两摞 9995，掉 12 | 正常 | 两摞各补 4，余下 4 个进 0 号格 |
| | B18 保险库满，17 号格 9990，掉 30 | 正常 | 补 9 个，21 个留在地上 |
| | B19 收藏的凝胶格 | 正常 | 照常叠入（凝胶不属于 `OnlyNeedOne`） |
| C 袋子状态 | C20 只有闭合袋 | 正常 | 不动 |
| | C21 开、闭两种袋都带 | 正常 | 进保险库 |
| | C22 开袋拿在鼠标上 | 正常 | 不动（鼠标物品被复制到 `inventory[58]`，`HasItem` 只扫描到 57） |
| | C23/C24 鼠标上有凝胶 10 | 正常 | 有袋时进保险库，无袋时不动；鼠标上那摞都不变 |
| | C25 逐帧开关袋 | 正常 | 关袋当帧停止溢出；重新开袋的当帧补收 |
| | C26/C27 帧间直接调用 `PickupItem` | 夹具 | 读到的是旧锁存值，与 `useVoidBag` 相反 |
| D 限制 | D30 钱币 | 正常 | 0–53 格都满时，铜币进 `bank4[0]` |
| | D31 `inventory[0]` 放 100 铜币 | 夹具 | 铜币进 `bank4[0]`；`inventory[0]` 被 `DoCoins(0)` 换成 1 银币 |
| | D32 弹药格凝胶 9990，掉 20 | 正常 | `FillAmmo` 补 9 个，11 个进保险库 |
| | D33 / D34 木箭 | 正常 | 弹药格有空时占 54 号格；弹药格满时进保险库 |
| | D35 凝胶，弹药格全空 | 正常 | 不占空弹药格，进保险库 |
| | D36 / D37 蝙蝠鱼（任务鱼） | 正常 | 保险库拒收，留在地上；背包有空格时进背包 |
| | D38 3822 号物品 | 正常 | 保险库拒收 |
| | D39 `uniqueStack` | 夹具 | 已有同类物品时，`GetItem` 原样返回，`ItemSpace` 为 `(F, F)` |
| | D41 收藏的空桶格 | 正常 | 照常叠入（空桶被覆盖表设为非 `OnlyNeedOne`） |
| | D44 前缀不同的铜斧 | 正常 | 不叠，进 0 号格，前缀 1 保留 |
| | D45 保险库收藏铜斧格，其余全满 | 正常 | 不吸；接触后叠进收藏格（判定不对称） |
| | D46 / D47 背包收藏铜斧格 | 正常 | 收藏格拒收；有袋时进保险库，无袋时留在地上 |
| | D48 保险库收藏铜斧格，其余全空 | 正常 | 优先叠进收藏格，不占 0 号空格 |
| E 吸取 | E50 / E51 | 正常 | 保险库吸取 5 帧，普通吸取 10 帧，下一帧接触；速度逐位记录 |
| | E52 保险库满 | 正常 | 不吸 |
| | E53 中途关袋 | 正常 | 吸取当帧停止 |
| | E54 背包可叠一部分 | 正常 | 普通吸取，接触后 9 个入包，21 个进保险库 |
| | E55 吸取框外 | 正常 | 不动 |
| F 多物品 | F60 保险库只剩 39 号格，两件物品同帧接触 | 正常 | 下标小的凝胶占 39 号格，泥土留在地上 |
| | F61 两摞凝胶同帧接触 | 正常 | 先放入 7 个，再叠入 5 个 |
| | F62 两件物品同时被吸，只剩 1 格 | 正常 | 两件都被吸；凝胶先接触，占格后泥土的 `ItemSpace` 变假，被松开 |
| | F63 开袋放在弹药格 55 | 夹具 | 保险库开启 |
| | F64 两个开袋叠成一摞 | 正常 | 保险库开启（1.4.5.8 中袋子 `maxStack` 为 9999） |
| | F65 开袋放在钱币格 50 | 夹具 | 铜币进 `bank4[0]` |

## 2. Lean 手工移植草稿

- 代码在 `draft/VoidOverflow/`：`Basic.lean` 是逐段手写的转译；`Tables.lean` 由 `native/gen_tables.py` 从原版全量扫描生成；`Defaults.lean` 负责绑定这些表。
- 草稿放在独立的 lake 包里，编译产物在 `draft/.lake`，不进入仓库工作区。
- `draft/Replay.lean` 把 `native/work/case_*.json` 导出的 137 步逐一重放。结果为 137/137，没有容差（`results.txt`）。
- 接入仓库的最小位置是 `OriginalSession.State.grabItems`，具体见 `draft/INTEGRATION.md`。`State.step` 现有的锁存顺序已经与原版一致，不需要改动。

## 3. 未覆盖或不可达

- **爱心和星星类 `IsAPickup` 物品（D43）**：`PickupItem` 会调用 `Heal` 或 `ManaEffect`，二者都需要客户端字体（`CombatText.NewText`），这个宿主跑不了，没有采到原版数据。已知它们的 `ItemSpace` 直接返回 `(true, false)`，见 IL。
- **`uniqueStack`**：1.4.5.8 没有任何物品使用，只用夹具验证了这个分支。
- 磁铁类加成（金戒指、魔力磁铁、生命磁铁、宝藏磁铁的吸取范围和吸取方式）、星云增益、负重石的 `preventAllItemPickups`、创造模式的吸取速度、微光，以及多人下的物品归属：本轮都没有测。
- 关闭背包时鼠标上有物品，`dropItemCheck` 会调用 `GetOrDropItem`（同样经过 `GetItem`）。这条路线本轮没有测。

## 4. 文件

| 路径 | 内容 |
|---|---|
| `native/run.sh`、`native/cases.py`、`native/voidlib.py` | 原版采集，每个场景单独一个进程 |
| `native/il/*.il`、`native/il/void-callers.txt` | 本轮读过的方法的 IL，以及调用方列表 |
| `native/work/case_*.json` | 每帧的前、后、物品三栏快照 |
| `native/work/item_info.json`、`item_scan.json` | 所用物品的属性；全部 6,195 种物品的 `uniqueStack`、`questItem`、`maxStack`、弹药和 `IsAPickup` 扫描结果 |
| `native/work/outputs.run{1,2}.sha256` | 两次运行的输出哈希 |
| `cases.md` | 逐帧前后分栏对照 |
| `results.txt` | Lean 草稿重放结果 |
| `tables-crosscheck.txt` | 仓库 `OriginalItemStats` 弹药表与原版扫描的核对结果（相同） |
| `replay.sh` | 一键重跑 |
