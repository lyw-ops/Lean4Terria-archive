# 个人存储（猪猪存钱罐 / 保险箱 / 护卫熔炉 / 虚空保险库 + 虚空袋）与世界箱转移（原版 1.4.5.8 Classic）

**测试条件**

- 运行环境：本机 1.4.5.8 `TerrariaServer.exe` 在私有 Mono 宿主里运行，游戏程序集只读。
- 世界：seed42 的只读副本 `source/seed42_small.wld`（权限 444，sha256 `910d73d8…75652`），每个案例都另外复制。
- 角色：用原版代码新建的测试角色 `BankProbe`（Classic），写入本目录的 `*.save/Players`。物品全是测试夹具。
- 只读核对：
  - 源世界前后哈希不变；
  - `~/Library/Application Support/Terraria` 里没有任何文件比上一轮报告更新；
  - Steam 安装和仓库源码没有改动。

```bash
/tmp/scratchpad/bank/run.sh
```

约 70 秒跑完。连跑两遍：15 个 JSON 中 12 个逐字节一致；其余 3 个（`caseA.json`、`A0_created.decoded.json`、`A_played.decoded.json`）只有文件哈希和保存时间字段不同。

此前的报告都保留在原路径：

- `…/scratchpad/craft/REPORT.md`
- `…/scratchpad/chest/REPORT.md`

## 0. 结论速览

| 项目 | 原版行为 |
|---|---|
| `.plr` 里的私人存储 | 位于 misc 装备之后、buff 之前，顺序固定：`bank`（存钱罐）、`bank2`（保险箱）、`bank3`（护卫熔炉）各 40 格 × 9 字节 `{i32 type, i32 stack, u8 prefix}`；`bank4`（虚空保险库）40 格 × 10 字节，多一个 `bool favorited`；最后是 `u8 voidVaultInfo` |
| 收藏标志 | 只有 bank4 保存收藏；bank1–3 的收藏标志在保存时丢失 |
| `voidVaultInfo` | bit0 = `IsVoidVaultEnabled`，本地玩家每帧在 `Player.Update` 里设为 `HasItem(4131)`（背包里有打开的虚空袋）。新建并直接保存时为 0，进过一帧游戏后保存为 1 |
| 混合取料（原生） | 背包 → 已打开的世界箱 → 虚空袋 bank4 → 范围内存钱罐 bank → 附近箱子按下标；保险箱和熔炉没有方块在范围内，不参与 |
| 另进程读回 | 角色和世界的扣料与内存完全一致；独立解码器（`plrdecode.py` / `chestcodec.py`）结果一致；`.plr.bak` 等于保存前的文件 |
| 存钱罐（29）放置 | 只能放在桌类上（实测放在工作台上），放在地面上被拒绝 |
| 点选开关 | 右键物件的任意格：打开（chest = −2/−3/−4/−5，同时打开背包）；再右键同一物件：关闭 |
| 箱子坐标换算 | 左上格 = 点击格 − (frameX/18 的奇偶, frameY/18)；熔炉和虚空保险库再修正：chestX = 中间列，chestY = 顶行 + 2 |
| 虚空保险库 | `player.disableVoidBag ≥ 0` 时右键不打开 |
| 自动关闭 | 与世界箱同一套规则（`IsInInteractionRangeToMultiTileHitbox`），矩形：存钱罐 32×16、保险箱 32×32、熔炉和虚空保险库 48×64（以 chestX/Y 为基准，向左 16、向上 32） |

## 1. 案例 A：`.plr` 私人存储字段 + 混用制作 + 另进程读回（`caseA.py`）

### 1.1 三个进程

**P0：创建角色 → `work/A0_created.plr`**

- `new Player()`，Classic。
- 起始三件铜工具：`Main.rand` 播种为 1，再 `Prefix(-1)`，与 UI 的流程相同。
- `SavedPlayerDataWithAnnoyingRules`、`CreativePowerManager.ResetDataForNewPlayer`，最后 `PlayerFileData.CreateAndSave`。
- 夹具都通过原版 API 写入：`netDefaults`、stack、`Prefix(id)`、`favorited`。

| 位置 | 内容 |
|---|---|
| 背包 | 3: 虚空袋 4131；20: 木材 ×2（收藏） |
| bank（存钱罐） | 0: 木材 ×1；1: 铜短剑 3507，前缀 1；2: 土块 ×25（收藏） |
| bank2（保险箱） | 0: 木材 ×5；1: 铜镐 3509，前缀 15 |
| bank3（护卫熔炉） | 0: 木材 ×4；1: 凝胶 23 ×7 |
| bank4（虚空保险库） | 0: 木材 ×1；1: 铜斧 3506，前缀 38（收藏）；2: 火把 8 ×99 |

**P1：制作并保存**

1. 加载世界副本 `A_world.wld`，再用 `Player.GetFileData(A_played.plr)` 和 `PlayerFileData.SetAsActive()` 载入角色，作为本地玩家 1，然后 `Spawn`。
2. 传送到地牢房间（x 3213，地面 604），沿用 chest 一轮的 consume_order 夹具：

| 夹具 | 内容 |
|---|---|
| 存钱罐方块 (3223..3224, 603) | 原始写格 |
| 箱子 8 | 以 `downedPlantBoss` + `Unlock` 解锁，放木材 ×3 |
| 梳妆台 21 | 木材 ×2 |
| 梳妆台 24 | 木材 ×2 |
| 保险箱、熔炉、虚空保险库方块 | 附近都没有 |

3. 原生帧：
   - t12 右键梳妆台 21（打开的世界箱）；
   - t23 在制作界面做一个工作台（10 木材）；
   - t27 关背包。
4. 调用原版 `Player.SavePlayer(Main.ActivePlayerFileData, true, false)` 和 `WorldFile.SaveWorld(false, false, false)`。

**P2：新进程读回**

加载保存后的世界，再 `GetFileData` 保存后的角色，导出背包、四个 bank、`IsVoidVaultEnabled`，以及箱子 8、21、24。

### 1.2 扣料过程（`work/caseA_frames.json`，原生 31 帧）

`_recipeChests = [21, −5, −2, 8, 24]`。

| 来源 | t23 之前 | 制作之后 |
|---|---|---|
| 背包第 20 格（收藏） | 2 | 0 |
| 打开的梳妆台 21 | 2 | 0 |
| bank4（虚空袋） | 1 | 0 |
| bank（范围内的存钱罐） | 1 | 0 |
| 箱子 8 | 3 | 0 |
| 梳妆台 24 | 2 | 1 |
| bank2（保险箱，不在范围内） | 5 | 5 |
| bank3（熔炉，不在范围内） | 4 | 4 |

工作台放进背包第 4 格（第一个空格）。

### 1.3 读回核对（`work/caseA.json`）

| 检查项 | P1 内存 | P2 原版读回 | `plrdecode.py` / `chestcodec.py` |
|---|---|---|---|
| 背包 | 0–2 起始工具（第 2 格前缀 38）、3 虚空袋、4 工作台；第 20 格空 | 相同 | 相同 |
| bank | 0 空；1 = 3507 前缀 1；2 = 土 ×25，**收藏 false** | 相同 | 相同（bank1 没有收藏字段） |
| bank2 | 木 ×5；3509 前缀 15 | 相同 | 相同 |
| bank3 | 木 ×4；凝胶 ×7 | 相同 | 相同 |
| bank4 | 0 空；1 = 3506 前缀 38，**收藏 true**；2 = 火把 ×99 | 相同 | 相同 |
| `IsVoidVaultEnabled` / `voidVaultInfo` | true | true | P0 文件为 0，P1 文件为 1 |
| 箱子 8 / 21 / 24 | 木材 0 / 0 / 1 | 相同 | 相同 |

其他核对：

- `A_played.plr.bak` 等于 `A0_created.plr`；
- `verify_plr.py` 输出 `VANILLA PLAYER LOAD OK`；
- `verify_load.py A_world.wld` 输出 `VANILLA LOAD OK`；
- `chestcodec.py roundtrip` 逐字节相同。

### 1.4 精确字段

数据来自 `Player.Serialize` 和 `Deserialize` 的 IL（`il/P.Serialize.il`、`il/P.Deserialize.il`）；逐字节表见 `work/caseA_plr_banks_annotated.json`。以下偏移是 v326 明文中的位置，与 plr 一轮相同。

| 偏移 | 字段 | 每格 |
|---|---|---|
| 924 | bank ×40（存钱罐） | `i32 type, i32 stack, u8 prefix`（9 字节） |
| 1284 | bank2 ×40（保险箱） | 同上 |
| 1644 | bank3 ×40（护卫熔炉） | 同上 |
| 2004 | bank4 ×40（虚空保险库） | `i32 type, i32 stack, u8 prefix, bool favorited`（10 字节） |
| 2404 | `u8 voidVaultInfo`（BitsByte，bit0 = `IsVoidVaultEnabled`） | — |
| 2405 | buffs（下一个字段） | — |

**写入**（`Serialize`）

- 循环到各 bank 的 `Chest.maxItems`，即 40。
- 空格写 0,0,0；stack 写 i32，不截断为 short。
- 只有 bank4 写收藏标志。

**读取**（`Deserialize`）

- 每格先 `netDefaults(读 i32)`，再 `stack = 读 i32`，再 `Prefix(读 u8)`；bank4 再读 `favorited`。
- 按版本门限读取：

| 条件 | 读取内容 |
|---|---|
| 版本 < 58 | bank 和 bank2 只读 20 格 |
| 版本 ≥ 182 | 读 bank3 |
| 版本 ≥ 198 | 读 bank4 |
| 版本 ≥ 255 | 读 bank4 的收藏标志 |
| 版本 ≥ 199 | 读 `voidVaultInfo` |

**测试向量**

```
bank slot 1 @933   b30d0000 01000000 01         = 3507, 1, prefix 1
bank4 slot 1 @2014 b20d0000 01000000 26 01      = 3506, 1, prefix 38, favorited
```

## 2. 案例 B：29 / 97 / 463 / 491 的放置、点选开关、触达和帧（`caseB.py`、`bank_sweep.py`）

场景是出生点草地：玩家在 x 2055、地面 296，鼠标指向 (2060,295)，全部原生输入。每种物件的完整帧记录在 `work/caseB_<物件>.json`，摘要在 `work/caseB_summary.json`。

### 2.1 放置结果

| 物品 → 方块 | 放置结果（格 = 类型@frameX,frameY） | 原点（鼠标格） | chestX, chestY |
|---|---|---|---|
| 87 → 29 存钱罐 | 地面上被拒（`probe_piggy.json`）；放在工作台 (2060..2061,295) 上：(2060,294)=29@0,0、(2061,294)=29@18,0 | 左格（0,0） | 2060, 294（左格） |
| 346 → 97 保险箱 | 2060–2061 × 294–295，帧 {0,18} × {0,18} | 左下（0,1） | 2060, 294（左上） |
| 3813 → 463 护卫熔炉 | 2059–2061 × 292–295，帧 {0,18,36} × {0,18,36,54} | 下排中列（1,3） | 2060, 294（中列，顶行 + 2） |
| 4076 → 491 虚空保险库 | 2059–2061 × 293–295，帧 {0,18,36} × {0,18,36} | 下排中列（1,2） | 2060, 295（中列，顶行 + 2 = 底行） |

placeStyle 都是 0。

**坐标换算**（`TileInteractionsUse`）：

- 通用：`x = i − (frameX/18 对 2 取余)`，`y = j − frameY/18`；
- 463/491 还要修正：`frameX == 36` 时 x−1，否则 x+1；然后 y+2。

结果是熔炉和虚空保险库的 chestX 总是中列。点它们的右上格（frameX 36）同样得到 (2060, 294/295)：`rclick_tr` 打开的是同一个容器。

### 2.2 打开、关闭与走开（原生）

四种物件的时间线完全一致：

| 步骤 | 结果 |
|---|---|
| hover 一帧后右键 | 打开：存钱罐 −2、保险箱 −3、熔炉 −4、虚空保险库 −5，背包同时打开 |
| 再右键同一物件 | 关闭（`index == player.chest` → −1，音效 11） |
| 右键右上格 | 重新打开同一个容器 |
| 按住 Left 走开 | 存钱罐和保险箱在 x=32857.92 时关闭；熔炉和虚空保险库在 x=32840.32 时关闭（3 格宽，左边多一格） |

另外：

- 已打开另一个容器时右键，原版会直接切换过去（`OpenChest`，音效 12）。这条只读了 IL，没有实测。
- `void_vault_disabled`：夹具设 `player.disableVoidBag = 0`，右键不打开（IL：`disableVoidBag ≥ 0` 时 index 留在 −1）。

### 2.3 自动关闭的直接扫描（`work/bank_sweep.json`）

每种物件按原生输入放好、打开后，写 `player.position`，再调用 `HandleBeingInChestRange`。

| 物件 | 保持打开的 position.x（y = 4694） | 保持打开的 position.y（x = 32880） |
|---|---|---|
| 存钱罐 | 32862 … 33070 | 4616 … 4766 |
| 保险箱 | 32862 … 33070 | 4616 … 4782 |
| 护卫熔炉 | 32846 … 33070 | 4584 … 4782 |
| 虚空保险库 | 32846 … 33070 | 4600 … 4798 |

这些边界都等于：矩形缩进 1 px、取离玩家中心最近的点、换算成格子后做 ±5 / ±3 判断。

虚空保险库只有 3 行高，却沿用熔炉 48×64 的矩形，而 chestY 是底行，所以判定矩形比物件向下多出一行。这是原版行为，下界 4798 比熔炉多 16 px 就是这个原因。

打开时只检查光标格是否在 ±5 / ±3 内，与世界箱相同（chest 一轮已扫描过）。

## 3. 世界箱的点击、Shift 转移、Loot All / Deposit All / Quick Stack（`caseC.py` → `work/caseC.json`）

**做法**

- 地牢里的梳妆台 21 用原生右键打开；之后每个进程只调用一个原版 UI 入口。
- 格子点击模拟一帧 UI：先设置鼠标标志，再调 `ItemSlot.Handle(inv, context, slot, true)`，即 `OverrideHover → LeftClick → RightClick → MouseHover`。
- Shift 用 `ItemSlot.ShiftForcedOn = true` 代替。
- context：InventoryItem 0、ChestItem 3、BankItem 4、VoidItem 32。

**夹具**

| 位置 | 内容 |
|---|---|
| 背包 | 10: 木 ×50（收藏）；11: 木 ×30；12: 铜短剑，前缀 1；13: 铜短剑，前缀 0（收藏）；14: 火把 ×20；15: 凝胶 ×5；16: 铜锭 ×3 |
| 梳妆台 21 | 0: 木 ×10；1: 铜短剑，前缀 0；2: 火把 ×3（收藏） |

**结果**

| 操作 | 背包结果 | 箱子结果 |
|---|---|---|
| `QuickStack(false)` | 只移走箱里已有类型的物品：木 30、火把 20、铜短剑（前缀 1）；收藏的木和短剑保留；凝胶、铜锭保留 | 0 木 ×40，1 剑（前缀 0），2 火把 ×23（收藏仍为 true），3 剑（前缀 1） |
| `DepositAll()` | 只剩两件收藏物品 | 3 铜锭、4 凝胶、5 剑（前缀 1）。新放入的物品按背包格号从大到小排列 |
| `LootAll()` | 箱子 0 号格的木材叠到收藏的木上（50→60）；火把叠到第 14 格（20→23，收藏为 false）；前缀 0 的剑进第 0 格（第一个空格） | 空 |
| Shift + 背包第 11 格 | `cursorOverride = 9`，木 30 叠进箱子第 0 格 | — |
| Shift + 第 13 格（收藏） | `cursorOverride = −1`，**不转移**，变成普通左键：剑被拿到鼠标上 | — |
| 接着 Shift + 第 12 格 | 前缀 1 的剑进入箱子第 3 格；鼠标上仍是前缀 0 的剑 | — |
| Shift + 箱子第 0 格 | `cursorOverride = 8`，木 10 先叠到背包已有的收藏木堆（50→60） | — |
| 左键：背包第 14 格 → 箱子第 2 格 | — | 火把 3+20 = 23，**这一格的收藏标志变为 false** |
| 左键：背包第 12 格（前缀 1）→ 箱子第 1 格（前缀 0） | 鼠标上换成前缀 0 的剑 | 前缀 1 的剑 |
| 箱子第 0 格右键两次 | 鼠标木 ×1，再变 ×2 | 10 → 8 |

**结论**

- 收藏的背包物品不会被 Quick Stack、Deposit All 或 Shift 转移带走。
- 世界箱里的收藏标志在内存中保留，但不写入存档（见 chest 一轮）；叠入物品后会变为 false。
- 前缀不同的武器不能叠加，左键会互换。

## 4. 模拟点与夹具

**沿用上一轮**

`flowlib.Session` 的帧顺序、绘制侧模拟、`BestiaryUI` 占位对象、`DrawInterface_26_InterfaceLogic3`（见 craft/、chest/ 的报告）。

**本轮新增的补件**

- `Session(loader=...)`：用原版 `GetFileData` + `SetAsActive` 载入测试 `.plr`，代替 `new Player()`。
- `Spawn` 时暂时把 `myPlayer` 设为 0，然后再设回 1。原因：本地玩家 `Spawn` 会走客户端的镜头淡出，调用 `Lighting.Clear`，而 `Lighting` 在服务器构建中为 null。

**夹具汇总**

- 存钱罐方块用原始写格（op 2）。原因：`WorldGen.PlaceObject` / `PlaceTile` 在地面上不放 tile 29，本轮查明是因为它只能锚在桌上。
- `downedPlantBoss` + `Chest.Unlock`；物品写入；传送。
- `disableVoidBag = 0`；`ShiftForcedOn`。

**直接调用的部分**

- `bank_sweep` 的 `HandleBeingInChestRange`；
- 案例 C 的 `ChestUI.*` 和 `ItemSlot.Handle`。

**原生帧的部分**

- 案例 A 的制作；
- 案例 B 的放置、开关和走开。

## 5. 文件

| 文件 | 内容 |
|---|---|
| `caseA.py` | 案例 A |
| `banklib.py` | 存储导出、载入 `.plr`、保存 |
| `annotate_plr.py` | bank 区逐字节表 |
| `plrdecode.py` / `verify_plr.py` | 沿用 plr 一轮的独立解码器和只读原版加载 |
| `chestcodec.py` / `verify_load.py` | 沿用 chest 和 save 一轮的工具 |
| `caseB.py` | 案例 B |
| `bank_sweep.py` | 自动关闭扫描 |
| `probe_piggy.py` | 存钱罐放置条件 |
| `caseC.py` | 世界箱转移 |
| `dungeon.py` / `flowlib.py` / `craftlib.py` | 夹具和帧驱动 |
| `il/` | `P.Serialize`、`P.Deserialize`、`P.TileInteractionsUse`、`P.Update`、`IS.Handle`、`IS.OverrideLeftClick` |

`work/` 下的样本和结果：

| 类别 | 文件 |
|---|---|
| 存档样本 | `A0_created.plr`、`A_played.plr`（+ `.bak`）、`A_world.wld`（+ `.bak`） |
| 解码结果 | `*.decoded.json`、`*_banks_annotated.json` |
| 结果数据 | `caseA.json`、`caseA_frames.json`、`caseB_*.json`、`bank_sweep.json`、`caseC.json` |
| 日志 | `*.log`、`*.verify.txt` |

## 6. 未覆盖

- **虚空袋右键开关（4131 ↔ 5325）的原生帧**：只读了 IL（`ItemCheck_ManageRightClickFeatures`），没有实测。
- **虚空保险库方块在范围内、背包里同时有 5325 的取料**：上一轮只读了 IL。
- **飞猪、钱币槽等容器射弹**：未覆盖。
- **从一个银行直接切换到另一个银行**：只读了 IL。
- **案例 C 的 UI 入口没有经过真实的 `DrawInventory` 布局和鼠标命中**：直接调用了原版的 `ItemSlot.Handle` 和 `ChestUI.*`。

`Restock`、整理、改名、钱币自动合并，以及银行格子里的 Shift 转移（context 4/32）都留待下一步。
