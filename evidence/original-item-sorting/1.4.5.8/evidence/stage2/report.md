# 原版储物排序 Sort Items（Terraria 1.4.5.8 Classic 单机）

Lean 实现：[`Lean4Terria/OriginalItemSorting.lean`](../../../Lean4Terria/OriginalItemSorting.lean)，数据模块 [`Lean4Terria/OriginalItemSorting/Data.lean`](../../../Lean4Terria/OriginalItemSorting/Data.lean)（由脚本生成，勿手改）。

## 测试条件

- 原版：本机 Steam 安装的 `TerrariaServer.exe`（sha256 `513d8295…1eaa`），只读。用之前会话的私有 Mono 宿主重建到 `harness/host/`，生成的 `Probe.exe` 与上一轮逐字节相同。
- 隔离：宿主进程的 `HOME` 和 `TMPDIR` 都指向 `harness/home/`，`Program.SavePath` 指向各次运行的 `harness/<name>.save/`。跑完后 `harness/home/` 为空，存档目录里只有空的 `Players/`。
- 世界：种子 42 小世界的只读副本 `harness/source/seed42_small.wld`（权限 444，sha256 `910d73d8…5652`），每次运行再复制到 `harness/work/`。
- 语言：宿主加载 en-US（`LanguageManager.Instance.SetLanguage(1)`），与 Lean 桌面版的英文物品名一致。只有三个层按 `Item.Name` 比较。
- 未改动：Steam 安装目录和 `~/Library/Application Support/Terraria` 中都没有比本轮世界副本更新的文件（[isolation_stage1.txt](results/isolation_stage1.txt)）。

## 阶段 1：SortChest 核心（世界箱与四种个人存储）

### 原版路径

`ChestUI` 按钮 4 → `ItemSorting.SortChest()` → `SortInventory(GetCurrentContainer(), true, true)` → `Sort(true, chest.item, [])`。`GetCurrentContainer` 按 `player.chest` 取 `Main.chest[i]`，或 −2/−3/−4/−5 的存钱罐、保险箱、护卫熔炉、虚空保险库。多人模式下才发 `SendData(32)`。

`Sort` 的步骤（[IL](il/ItemSorting.Sort.il)）：

1. 收集非空、非收藏、未被忽略的格。
2. 按格序合并同类型、同前缀的未满堆。源格被并空后移出列表，并且同一格再试一次。
3. 可用格包括参与排序的格和全部空格，按升序排列。收藏格不在其中，所以留在原位。
4. 按运行时的层顺序，每层先用过滤器和白名单认领物品，再用该层比较器排序。比较相同时按原格号升序（`SortIndicesStable`）。没有被任何层认领的物品按原顺序放在最后。
5. 按顺序填进可用格，剩下的可用格清空。

### 52 个组和运行时顺序

- 白名单 `_layerWhiteLists` 由 `SetupWhiteLists` 用 −48…6195 的默认物品建立，共 6,244 个条目。全部 6,162 个正类型各只属于一个组。`GetSortingLayerIndex` 与白名单位置全部一致。
- 34 个类型不在任何白名单里，比如 226、1803–1807、2772 等废弃物品。`netDefaults` 会把它们换成别的类型，226→227，1803–1807→1533–1537；其余 28 个变成类型 0，按空格处理（[unlisted.json](data/unlisted.json)，`unlisted_types` 用例）。
- *Potions - Elixirs* 和 *Last - Not Trash* 的白名单是空的，运行时不会有物品进入。
- 运行时顺序（`SetupSortingPriorities`）：先是四个武器职业层，按玩家的 `meleeDamage` / `rangedDamage` / `magicDamage` / `minionDamage` 从高到低排列（`Single.CompareTo`，NaN 最小，相等时按近战、远程、魔法、召唤）。其余 48 层按白名单顺序排在后面。
- 比较器（52 个 lambda，[精简 IL](il/layers.short.txt)）逐个转写在 `compareIn`。它们读取的字段：`OriginalRarity`、`OriginalDamage`、`OriginalDefense`，以及 pick / axe / hammer、`ItemID.Sets.SortingPriority*`（20 张）、`BuffID.Sets.SortingPriorityFoodBuffs`、`IsFishingCrate`、`IsBasicFish` 等默认字段，`Item.Name`（OrdinalIgnoreCase），以及实时的 `stack` 和 `value`。

### 前缀和玩家动态属性

- **前缀不改变排序。** `Original*` 读的是 `ContentSamples.ItemsByType[type]`，不受前缀影响（[get_OriginalDamage IL](il/layers.predicates.il)）。会被前缀改变的只有实时 `rare`（*Last - Materials* 的过滤器）和 `value`（*Last - Materials* / *Last - Trash* 的比较器），而可加前缀的 886 个类型全部在武器、工具和饰品层（`CanHavePrefixes` 全表导出）。前缀只影响合并：同类型不同前缀不会合并。实测 `prefix_order_melee_*`：Legendary/Godly 的铜短剑始终排在 Broken/Annoying 的木剑之后。
- **玩家动态属性会改变排序。** 四个伤害倍率决定四个武器职业层的先后。18 个 `dynamic_*` 用例覆盖相等、单项更高、两两并列、负数、0、±∞、NaN，以及 `1.2` 与 `1.2000000476837158` 这类 float32 相等的输入，共得到 9 种不同的职业顺序。
- 1.4.5.8 里武器的 `maxStack` 也是 9999，所以同类型、同前缀的武器会合并。

### 可复用的导出数据

| 文件 | 来源 |
|---|---|
| [data/sort_tables_0_6196.json](data/sort_tables_0_6196.json) | `export_tables.py`：52 张白名单全部条目、每个类型的 `GetSortingLayerIndex`、35 个默认字段、en-US `Name`、`CanHavePrefixes`、24 张 Sets 表 |
| [data/ammo_tables.json](data/ammo_tables.json) | `export_ammo.py`：每个类型的 `CanFillEmptyAmmoSlot()` / `FitsAmmoSlot()`，以及 `SortInventory` 忽略格探针 |
| [data/item_flags.json](data/item_flags.json) | 由上面两份生成，供 Lean 核对 `OriginalItemStats` |

`gen_lean_data.py` 把它们写成 `Data.lean`。每个类型存所在层和该层比较器要读的字段，名字存为 OrdinalIgnoreCase 下的稠密名次；只在三个按名字比较的层断言名字为 ASCII。全部 6,196 个类型的 `Item.ammo != 0`、`FitsAmmoSlot`、`maxStack` 和 `CanFillEmptyAmmoSlot` 与 Lean 现有的 `OriginalItemStats` 一致。

### 组内排序的验证方法

比较器按 IL 手工转写，数据从原版导出。验证方式是在原版里直接调用 `SortChest` 并逐格对比 Lean：`gen_cases.py` 用固定种子生成用例，`harness/sort_cases.py` 在同一宿主进程里依次设置倍率、`player.chest` 和 40 格内容，然后读出排序前后的格子。随机前缀用 `Item.Prefix(-1)` 由原版生成，Lean 的输入用原版读出的排序前状态。`replay.sh` 只重放 Lean；`replay.sh --native` 会从导出开始全部重跑。

### 结果

| 用例集 | 内容 | 用例 | 逐格 |
|---|---|---|---|
| smoke | 上一轮的 `chest_mixed`，在 5 种容器里各跑一次 | 5/5 | 200/200 |
| dev | 填满间隔、全收藏、交替收藏、部分堆叠（9990+20、三方合并、钱币 100 上限、超上限堆、收藏不合并、武器合并）、前缀冲突、前缀与武器顺序、相同键、同名物品（Strange Plant ×4、Deathweed Planter Box ×2）、废弃类型；4 轮打乱的 50 个非空组各一件；每个非空组 1–8 组密集抽样；18 组伤害倍率；60 组随机混合 | 253/253 | 10,120/10,120 |
| blind 911317 | Lean 冻结后才用新种子生成：随机层、重复物品、随机收藏、空格比例、前缀比例和倍率 | 150/150 | 6,000/6,000 |
| native_ui | 原生右键打开地牢梳妆台 21 和放置的虚空保险库，再按 `ChestUI.DrawButton` 的点击帧派发按钮 4 | 2/2 | 80/80 |

- 5 种容器（`bank`、`bank2`、`bank3`、`bank4`、`Main.chest[21]`）轮流使用，结果都与同一套 Lean 核心一致。
- 冻结前的 Lean 源码哈希见 [frozen_before_blind.sha256](results/frozen_before_blind.sha256)。
- dev 用例中有 251 个改变了物品顺序、175 个合并了堆叠，覆盖 89 种前缀的 626 格和 634 个收藏格。
- 反向对照（[check_stage1_controls.log](results/check_stage1_controls.log)）：忽略伤害倍率后 403 个用例中有 34 个失败；层顺序倒转后有 247 个失败。

证据快照：[evidence/stage1/](evidence/stage1/)，含用例、原版原始输出、导出表、IL、Lean 源码副本、脚本和 `SHA256SUMS`。

### 已知局限

- 层过滤器在 Lean 里只按白名单判断。理由是过滤器读取的字段对每个类型固定，只有 *Last - Materials* 的实时 `rare` 例外，而该层没有可加前缀的类型。从存档读入、带非法前缀的非前缀物品不在验证范围内。
- `value` 使用默认值，理由同上。
- 不在任何白名单里的类型（34 个废弃 ID）在 Lean 里会落到末尾的未分类组。原版的 `netDefaults` 不会生成这些类型，所以没有原版对照。
- 名字比较只核对了 en-US。换语言后 *Last - Tiles* 两组和 *Last - Not Trash* 的顺序会变。

## 阶段 2：背包 Sort 按钮（SortInventory）

### 原版路径（[IL](il/ItemSorting.SortInventory.il)）

1. `HasLockedInventory()`，即正在堆叠或有待处理的背包操作时，直接返回。Lean 用参数 `locked` 表示。
2. 若 0–57 格里**没有**钱币枪（905），执行 `SortCoins`。`brtrue.s 35` 跳到 `IL_0023`，所以有钱币枪时只跳过钱币整理，`SortAmmo` 照常执行。上一轮报告说两者都会跳过，这是错的；`coin_gun_*` 两个用例确认了这一点。
3. `SortAmmo` = `ClearAmmoSlotSpaces` + `FillAmmoFromInventory`。
4. `Sort(true, inventory, 19 个忽略格)`。忽略格为 0–9、50–58，已用 59 格探针实测（[ammo_tables.json](data/ammo_tables.json) 的 `ig.*`）。

**SortCoins**（[IL](il/ItemSorting.SortCoins.il)、[CoinsCount](il/Utils.CoinsCount.il)、[CoinsSplit](il/Utils.CoinsSplit.il)）

- 统计除第 58 格外所有格的钱币总值，再拆成铜、银、金、铂四种面额。
- 所需格数：铜、银、金各按每 99 个一格计；铂金只在超过 9,999 时每多一个 9,999 加一格。
- 0–57 格里的钱币格比所需少时，什么都不做。实测：一格 9,999 枚银币需要 2 格，只有 1 格，钱币保持不动。
- 否则清掉 0–57 格的全部钱币，最多放 100 次：每次从最高面额开始放进第一个空的钱币格，没有再放进第一个空的主背包格，铂金每次最多 9,999。
- 100 次后还有剩余，就用 `QuickSpawnItem` 按铂、金、银、铜的顺序生成到世界里。Lean 把这些作为第二个返回值交给 Session。实测：主背包和钱币格都被占满时，弹药格里的 4 种钱币全部生成到地上。

**SortAmmo**（[IL](il/ItemSorting.ClearAmmoSlotSpaces.il)、[Fill](il/ItemSorting.FillAmmoFromInventory.il)）

- `ClearAmmoSlotSpaces`：54–57 格中未满的弹药，从后面的弹药格补满；收藏的弹药从全部 4 格补。之后非收藏物品上移到更靠前的空弹药格。上移不检查是不是弹药。
- `FillAmmoFromInventory`：
  - 已有弹药从主背包 0–49 格补满，跳过收藏格。补充只比较类型，不比较前缀。
  - 空弹药格先接收与已有弹药同类型的主背包物品，再接收任何 `FitsAmmoSlot` 的物品。两轮都要求 `CanFillEmptyAmmoSlot`，所以鱼饵、油漆和凝胶等不会被移入。
  - 搜索范围包括快捷栏。`ammo_hotbar_is_not_used` 用例（名字是运行前的猜测，与结果相反）中，第 1 格的 50 支箭并入第 54 格（10→60），第 2 格的 50 发子弹移进空的第 55 格。

`Item.ammo != 0`、`FitsAmmoSlot`、`maxStack` 继续用现有的 `OriginalItemStats`，6,196 个类型全部核对一致。`CanFillEmptyAmmoSlot` 由原版逐类型导出，存为 `Data.cannotFillEmptyAmmoSlot`。

### 结果

| 用例集 | 内容 | 用例 | 逐格 |
|---|---|---|---|
| inventory | 上一轮报告的背包用例；钱币：四种面额、弹药格和快捷栏里的钱币、铂金拆成 9,999/9,999/501、格数不足、无空格时生成到世界、主背包满但钱币格空；钱币枪在主背包或弹药格；弹药：从后面的格补、收藏从全部格补、上移、收藏不移、从主背包补、先同类型再其他、只能手放的物品、快捷栏、前缀；固定快捷栏、收藏、空背包；30 组随机背包 | 51/51 | 2,958/2,958 |
| inventory blind 52021 | Lean 冻结后用新种子生成：随机物品、钱币（含 400、9,999 这类超上限堆）、弹药、只能手放的物品、收藏、钱币枪、倍率 | 80/80 | 4,640/4,640 |

- 生成到世界的钱币也逐项核对。
- blind 集覆盖 7 个带钱币枪的用例、60 个钱币格发生变化的用例、62 个弹药格发生变化的用例、343 个收藏格和 42 组非默认倍率。
- 冻结哈希见 [frozen_before_inventory_blind.sha256](results/frozen_before_inventory_blind.sha256)。
- 对照（[check_stage2_controls.log](results/check_stage2_controls.log)）：忽略倍率后 131 个用例中有 10 个失败。

### 全量重跑

`replay.sh --native` 在 1 分 37 秒内重建宿主，重新导出全部表并重跑所有原版用例，再在 Lean 里核对：541/541 个用例、23,998/23,998 格一致（[replay_native.log](results/replay_native.log)）。

- 导出表和 `Data.lean` 与第一次逐字节相同。
- 结果文件的差异只在 `Item.Prefix(-1)` 生成的随机前缀：`Main.rand` 以时间为种子，共 264 个用例只有排序前的前缀值不同。第一次运行的结果保存在 [results/run1/](results/run1/)，同样 536/536 一致（[check_run1.log](results/check_run1.log)），相当于又独立抽样了一次前缀。

## 接入说明（给 Session / 界面）

- 箱子按钮：`OriginalItemSorting.sortChest multipliers container`，适用于 `Main.chest` 的 40 格和四种个人存储的 40 格。
- 背包按钮：`OriginalItemSorting.sortInventory multipliers carried (locked := …)`，`carried` 为 58 格（0–49 主背包、50–53 钱币、54–57 弹药），返回 `(背包, 要生成到世界的钱币)`。
- `multipliers` 取本地玩家当帧的 `meleeDamage`、`rangedDamage`、`magicDamage` 和 `minionDamage`（`Float32`）。Lean 目前还没有这些字段时，用默认值 `{}`（全部为 1），对应近战、远程、魔法、召唤的顺序。
- 原版的排序发光（`ItemSlot.SetGlow`）和多人同步不在本模块内。

## 编译

- `lake build Lean4Terria.OriginalItemSorting` 通过；单独用 `lake env lean` 编译两个文件都没有警告（[build.log](results/build.log)）。
- 本模块还没有被 `Lean4Terria.lean` 引用，所以默认目标和现有回归不受影响。

证据快照：[evidence/stage2/](evidence/stage2/)。

## 内容缺口（未对照的原版方法与输入）

| 原版方法 | 缺的输入 | Lean 现状 |
|---|---|---|
| `Player.HasLockedInventory()`：`IsStackingItems()` 或 `Main.LocalPlayerHasPendingInventoryActions()` | 正在堆叠物品或有待处理背包操作的玩家 | 参数 `locked` 直接返回原背包，没有原版对照 |
| 各层的 `SortingMethod` 过滤器对实际物品求值 | 不可加前缀的类型带着前缀（只可能来自外部存档），尤其是 *Last - Materials* 的实时 `rare` | 只按白名单分组 |
| `Sort` 末尾的未分类分支（`_sort_itemsToSort` 剩余项） | `Item.type` 为 34 个废弃 ID 之一的物品；`netDefaults` 不会生成这种物品，只能直接写字段 | 放到末尾，保持原相对顺序 |
| `Lang.GetItemNameValue`（`Item.Name`） | en-US 以外的语言 | 只有 en-US 名次 |
| `ItemSorting.SortInventory(Chest, sync, …)` 的 `NetMessage.SendData(32)` | `netMode == 1` | 不涉及（单机） |
