# 单人容器 Restock / Sort / Rename 与转移边界（原版 1.4.5.8 Classic）

**测试条件**

- 本机 1.4.5.8 `TerrariaServer.exe` 在私有 Mono 宿主里运行，游戏程序集只读。
- 世界用 seed42 的只读副本 `source/seed42_small.wld`（权限 444，sha256 `910d73d8…75652`）。
- 只写本目录 `scratchpad/storage-ui/`，以及按要求写入仓库里被 git 忽略的 `.lake/original-storage-restock/draft/`。
- 核对：
  - `locks/` 和 `bank/` 未改动；
  - Steam 安装未改动；
  - `~/Library/Application Support/Terraria` 中没有比上一轮更新的文件；
  - 仓库被跟踪的文件没有动过（`git status` 里的 M 都是会话开始前就有的）。

```bash
/tmp/scratchpad/storage-ui/run.sh
```

约 2 分钟跑完，同时会重新生成并编译 Lean 草稿。连跑两遍：37 个 JSON 逐字节一致，Lean 文件也一致。

每批完成后，先把证据存进 `evidence/batch{1,2,3}/`（原始 JSON、相关 IL、`SHA256SUMS`），再开始下一批。

## 0. 按钮与“真实 UI 触发”

**按钮列表**

`ChestUI.DrawButtons` 依次绘制 `ButtonID` 0–6。

| ID | 文字（英文） | 点击时调用 |
|---|---|---|
| 0 | Loot All | `ChestUI.LootAll()` |
| 1 | Deposit All | `ChestUI.DepositAll()` |
| 2 | Quick Stack | `ChestUI.QuickStack(false)` |
| 3 | Restock | `ChestUI.Restock()` |
| 4 | Sort Items | `ItemSorting.SortChest()` |
| 5 | Rename；编辑名字时为 Save | `ChestUI.RenameChest()`，玩家打开的是银行（`player.chest < -1`）时不显示 |
| 6 | Cancel | `ChestUI.RenameChestCancel()`，只在编辑名字时显示 |

**按钮位置**（UI 坐标，未乘 UI 缩放）

- 起点 X = 506，Y = `Main.instance.invBottom + 40 + ID·26`。实测 `invBottom` = 258，所以 Y 依次为 298、324、350、376、402、428、454。
- 文字宽度 `w = MouseText.MeasureString(文字).X`，`scale = ButtonScale[ID]`：
  - 每帧悬停 +0.05，最大 1；不悬停 −0.05，最小 0.75；
  - 进入悬停时播放音效 12。
- 命中框：
  - 未悬停时 `(X, Y−12, w·scale, 24)`；
  - 已悬停时 `(X−10, Y−12, w·scale+16, 24)`。
- 按下的条件：`!PlayerInput.IgnoreMouseInterface && Main.mouseLeft && Main.mouseLeftRelease`；同时设置 `player.mouseInterface = true`。

**本轮的触发方式**

- `MeasureString` 需要客户端字体，专服构建没有，所以命中测试无法执行。
- 每个案例的做法是：先原生右键打开容器，然后模拟一个点击帧：`mouseLeft`、`mouseLeftRelease`、`mouseInterface` 置真，再调用上表中 switch 指向的原版方法（`uilib.press_button`）。
- 字体宽度未取，只给出公式。

**默认修饰键**（`work/ui_constants.json`）

| 键 | 作用 |
|---|---|
| `Main.FavoriteKey` = LeftAlt | 收藏，`cursorOverride` 3 |
| Shift（`Keys` 160/161，或 `ItemSlot.ShiftForcedOn`） | 快速转移：TransferToChest 9 / TransferFromChest 8 / TransferToBackpack 7 |
| Ctrl（162/163） | 丢弃或卖出；`Options.DisableQuickTrash` 默认 false，`DisableLeftShiftTrashCan` 默认 true |

## 1. 第一批：Restock（`restock.py` → `work/restock_*.json`）

### 1.1 原版规则（`il/CU.Restock.il`）

**容器**

- `player.chest > −1` 时是世界箱；−2/−3/−4/−5 分别是 bank/bank2/bank3/bank4。
- `player.chest == −1` 时是存钱罐（bank）。按钮只在打开容器时显示。

**第 1 步：扫描背包**

从 57 到 0 倒序扫描背包，跳过钱币格 50–53 和钱币类物品 71–74：

- 空格（stack 0 或 type 0）：记入 `emptySlots`；
- 否则若 `maxStack > 1`，且不满足“收藏且 `OnlyNeedOneInInventory()`”：类型记入 `types`；若未满，记入 `partialSlots`。

`OnlyNeedOneInInventory` 的判定：

- 先查 `ItemID.Sets.OnlyNeedOneInInventoryOverride`；
- 否则为 `!consumable && (useStyle != 0 || CanBeEquipped())`。

**第 2 步：逐格处理容器**

容器格 c 从 0 开始，满足 stack ≥ 1、**prefix == 0**、类型在 `types` 中时：

1. 按 `partialSlots` 的顺序（即背包格号从大到小）逐格尝试：
   - 条件是 `Item.CanStack`（类型和前缀都相同），且 `PickItemMovementAction` 允许：主包格（上下文 0）总是允许；弹药格（54–57，上下文 2）要求 `Item.FitsAmmoSlot`；
   - 搬入 min(剩余, 空间)；这一格满了就从列表移除；容器格变空时替换为 `new Item()`，停止。
2. 没有搬完、还有空格、且该物品 `ammo != 0` 时：取 `emptySlots` 中第一个允许的格子（即格号最大的空格），与容器格整体交换，这一格加入 `partialSlots`。
3. 只要有任何移动，播放音效 7。

**补充**

- 1.4.5.8 的 `Item.ResetStats` 把 `maxStack` 设为 `CommonMaxStack` 9999，铜短剑、铜镐等工具和武器也能叠放；钱币 71–73 的上限是 100（`work/item_props.json`）。

### 1.2 原版夹具

| 场景 | 输入要点 | 结果 |
|---|---|---|
| `order_partial_then_empty_ammo` | 火把在第 2 格 10、第 30 格 5；第 12 格箭 9999（满）；箱：火把 30、箭 100、火枪子弹 50、火把 9990 | 火把 30 先进第 30 格（格号大的先）；火把 9990 把第 30 格填到 9999，剩下 26 进第 2 格（→36）；箭没有未满的格，进格号最大的空格 57（弹药格）；子弹的类型不在背包里，不动 |
| `ammo_partial_order` | 第 55 格箭 10，第 56 格箭 20；箱：箭 100 | 全部进第 56 格（→120），第 55 格不变 |
| `nonammo_no_empty_slot_fill` | 背包只有满的火把 9999；箱：火把 50 | 不动（非弹药不会进空格） |
| `favorites_only_need_one` | 收藏的铜短剑、收藏的凝胶、未收藏的铜镐、收藏的空桶 | 短剑不补（收藏且只需一件）；凝胶补（消耗品）；铜镐补成 2；空桶补成 5（覆盖表判定它不属于“只需一件”） |
| `container_prefix` | 背包短剑前缀 0；箱：前缀 1 的短剑、前缀 0 的短剑 | 只补前缀 0 的那把（→2）；箱里有前缀的格子跳过 |
| `coins_skipped` | 主包铜币、钱币行银币；箱：铜币、银币 | 不动 |
| `inventory_full` | 主包和弹药格全满 | 不动 |
| `void_vault_favorites` | 原生放置并打开虚空保险库；bank4：火把 20（收藏）、凝胶 5 | 两者都补进背包。**容器里的收藏不排除**，Restock 只排除背包里“收藏且只需一件”的物品 |

### 1.3 Lean 草稿（`.lake/original-storage-restock/draft/`）

| 文件 | 内容 |
|---|---|
| `StorageRestock.lean` | 只依赖 Lean 核心库（工具链 v4.35.0）。`scan`、`restockSlot`、`restock` 按上面的 IL 顺序实现；物品属性表来自 `fixtures/item_table.json`；8 个原版夹具各写成一条 `#guard` |
| `check.sh` | 运行 `lean StorageRestock.lean`，输出 `8 vanilla fixtures OK` |
| `fixtures/` | 原始 JSON |
| `README.md` | 说明 |

- 草稿由本目录的 `gen_lean_restock.py` 生成。
- 反向测试：把一个期望值改掉后，`#guard` 会报错（`evidence/batch1/`）。
- 仓库的构建不引用它。

## 2. 第二批

### 2.1 Sort（`sort.py` → `work/sort_*.json`）

**原版规则**

- `ItemSorting.SortChest()` 等于 `SortInventory(GetCurrentContainer(), sync, feedback)`，再调用 `Sort(..., ignoreSlots = [])`。
- `Sort` 的规则：
  1. 收藏的物品（以及空格）不参加排序，**留在原格**。
  2. 其余物品先合并同类未满的堆。
  3. 按 52 个排序层排列，层内另有比较规则。
  4. 依次填入没有被收藏物占用的格子。

**排序层**（`GetSortingLayer` / `GetSortingLayerIndex`）

| 层号 | 层名 | 物品 |
|---|---|---|
| 0 | Weapons - Melee | 3507 |
| 5 | Weapons - Ammo | 箭 40、子弹 97、钱币 71/72 |
| 8 | Tools - Pickaxes | 1、3509 |
| 9 | Tools - Axes | 3506 |
| 11 | Tools - Terraforming | 205 |
| 17 | Weapons - Ammo Leftovers | 凝胶 23 |
| 18 | Tools - Misc | 4131 |
| 29 | Potions - Life | 28 |
| 40 | Misc - Ropes | 965 |
| 48 | Last - Tiles (Frame Important) | 火把 8 |
| 49 | Last - Tiles (Common), Walls | 土 2、木 9 |

**实测**

- `chest_mixed`（梳妆台 21）：两件收藏物留在第 22 和第 26 格；两堆土 30 和 50 合并成 80。排序结果为：前缀 1 的剑、前缀 0 的剑、银币、铜币、箭、铜镐、铁镐、前缀 38 的斧、凝胶、药水、绳子、火把、土、木。
- `void_vault_mixed`：结果完全相同。
- `inventory`（背包的 Sort 按钮 → `SortInventory()`）：
  - 先 `SortCoins`：铜币 50 + 70 = 120，升位成银币；结果为第 50 格银币 3、第 51 格铜币 20；
  - 再 `SortAmmo`：主包里的箭并入弹药格（→35）；子弹上移到第 55 格；
  - 最后 `Sort` 的忽略格有 19 个：快捷栏 0–9 不动，收藏格（第 24 格）不动；其余从第 10 格起排列；土 40 + 9990 拆成 9999 + 31。
  - 背包里有物品 905 时，跳过钱币和弹药的整理。

### 2.2 Rename（`rename.py` → `work/rename_*.json`）

**原版路径**

1. 按钮 5 → `RenameChest` → `IngameFancyUI.OpenVirtualKeyboard(2)`。
2. `UIVirtualKeyboard.CanDisplay(2)` 恒为 true，所以桌面版改名也会打开虚拟键盘面板，最大长度 20。
3. 面板初始文本：
   - 有名字时取 `chest.name`；
   - 名字为空时取 `defaultChestName`（按物件类型：箱子用 `Lang.chestType[frameX/36]`，467 用 `chestType2`，梳妆台用 `dresserType[frameX/54]`）。
4. 输入经过 `UITextBox.SetText` → `Utils.TrimUserString(text, 20)`：
   - 按 UTF-16 码元截到 20；
   - 若第 20 个码元是高代理项，则截到 19，不拆开 emoji。
5. 提交：`RenameChestSubmit(player)`：
   - 播放音效 12，`editChest = false`；
   - 若 `player.chest < 0` 直接返回（银行不能改名）；
   - 若文本等于 `defaultChestName`，按空名字处理；
   - 名字不同时写入 `chest.name`。
6. 取消：`RenameChestCancel()`：音效 12，`editChest = false`，`npcChatText = ""`，`blockKey = "Escape"`。

**模拟方式**

虚拟键盘的构造函数需要客户端贴图，在专服构建里会抛异常。所以：

- 打开面板的前半段按 IL 转写；
- 截断调用原版的 `Utils.TrimUserString`；
- 提交和取消调用原版方法。

**结果**（每个场景都 `SaveWorld`，然后用新进程读回，并用 `chestcodec.py` 核对）

| 场景 | 输入 | 保存后的名字 | UTF-16 码元 / UTF-8 字节 |
|---|---|---|---|
| `utf8_emoji` | `Lean测试🙂箱` | 原样 | 9 / 17 |
| `long_40` | 40 个字母 | 前 20 个 | 20 / 20 |
| `exactly_20` | 20 个数字 | 原样 | 20 / 20 |
| `surrogate_at_20` | 19 个字母 + 🙂 + Z | 只保留 19 个字母 | 19 / 19 |
| `spaces_kept` | `"  two  spaces  "` | 原样，不去空格 | 15 / 15 |
| `cancel` | 输入后取消 | 不变（""） | — |
| `default_name_submitted` | 不改，直接提交默认名 "Pink Dungeon Dresser" | ""（保持空名字） | — |
| `named_then_default_typed` | 原名 "Old Name"，输入默认名 | **""（被清空）** | — |

## 3. 第三批：Deposit All / Quick Stack / Loot All 边界（`ext.py` → `work/ext_*.json`）

**钱币**

- `deposit_coins_promotion`（Deposit All）：背包里所有钱币（含钱币行）都存入。箱内铜币 50 + 60 + 30 = 140，升位成 1 银 + 40 铜；银币 1 + 99 + 1 = 101，升位成 1 金 + 1 银。结果为第 0 格铜 40、第 1 格金 1、第 3 格银 1；木材进第 2 格。
- `quickstack_coins_ammo`（Quick Stack）：只处理主包。主包的箭和凝胶并入箱子；钱币行的铜币和弹药格的箭、子弹不动。
- `deposit_ammo_slots`（Deposit All）：同样不动弹药格，只存入主包的箭。
- `loot_all_coin_promotion`（Loot All）：
  - 铜 70 + 50 = 120 → 1 银 + 20 铜；
  - 银 99 + 2 + 1 = 102 → 1 金 + 2 银；
  - 金 1 + 1 = 2；
  - 结果：第 51 格银 2、第 52 格金 2、第 53 格铜 20，第 50 格为空。

**箱子已满**

`deposit_full_chest_remainder` 和 `quickstack_full_chest_remainder` 结果相同：

- 木材把第 39 格从 9990 补满到 9999，搬走 9 个，背包剩 21；
- 火把没有空格可放，不动。

**虚空袋**

| 场景 | 结果 |
|---|---|
| `loot_all_voidbag_full_inventory`：主包全满，背包有打开的虚空袋（`IsVoidVaultEnabled` = true） | 箭进弹药格 54；木 10、凝胶 5、土 7 进 bank4 的空格；火把 3 叠到 bank4 已有的火把上（2→5）；箱子清空 |
| `loot_all_voidbag_closed_full_inventory`：虚空袋是关闭的（5325） | 只拿走箭；木和火把留在箱子里；bank4 不变 |

**同类不同前缀**

| 场景 | 背包 | 箱子 | 结果 |
|---|---|---|---|
| `quickstack_prefix_slots` | 短剑前缀 0/1/2 + 收藏的前缀 1 | 第 0 格前缀 0、第 5 格前缀 1 | 前缀 0 → 第 0 格（2），前缀 1 → 第 5 格（2），前缀 2 → 第一个空格（第 1 格）；收藏的留在背包 |
| `deposit_prefix_slots` | 同上 | 同上 | 与 Quick Stack 完全相同 |
| `loot_all_prefix_slots` | 前缀 0 在第 20 格、收藏的前缀 1 在第 22 格 | 前缀 0/1/2 各一把 | 前缀 0 叠到第 20 格（2）；前缀 1 没有和收藏的那把叠在一起，进第 0 格；前缀 2 进第 1 格 |

## 4. 文件

| 文件 | 内容 |
|---|---|
| `uilib.py` | 打开容器、按钮点击帧、夹具写入、导出 |
| `restock.py` | 第一批 |
| `item_table.py` / `probe_items.py` | 物品属性 |
| `gen_lean_restock.py` | 生成 Lean 草稿 |
| `sort.py` | Sort |
| `rename.py` | Rename |
| `probe_ui.py` | 按钮 ID 与英文文字 |
| `probe_keys.py` | 修饰键与常量 |
| `ext.py` | 第三批 |
| `il/` | 本轮读过的 IL：`ChestUI.*`、`ItemSorting.*`、`ItemSlot.*`、`Item.*`、`IngameFancyUI.OpenVirtualKeyboard`、`Main.InputTextChest` |
| `evidence/batch{1,2,3}/` | 每批的证据快照 |
| `work/` | 全部结果 |

## 5. 局限

- **按钮命中测试未执行**：需要客户端字体。按钮动作调用的是原版处理方法，宽度只给出公式。
- **改名面板是转写**：虚拟键盘面板需要贴图；截断、提交和取消用的都是原版代码。
- **排序层只采样了用到的物品**：完整的 52 层白名单可以用 `GetSortingLayer` 批量导出，本轮没有导出全表。
- **多人模式未覆盖**：`netMode=1` 时会发送 `SendData(32)`。
