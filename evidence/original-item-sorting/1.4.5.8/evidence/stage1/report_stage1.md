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
