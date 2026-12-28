# .wld 写回的原版对照（1.4.5.8，文件版本 326）

**做了什么**

- 用本机 Steam 版 `TerrariaServer.exe` 的私有宿主（Mono 启动器副本加游戏程序集的符号链接，只读使用），对 seed42 专用世界副本调用 `WorldFile.SaveWorld(false, false, false)`，也就是专服 `save` 命令使用的形式。
- 保存了三份：未修改的加载结果，以及经过真实 `Player.Update` 挖掘、放置之后的结果。
- 每份保存后用新进程让原版重新加载，同时用独立的 Python 解码器逐字节比对。

**只读范围**：`.lake/original-world/1.4.5.8-seed42/seed42_small.wld` 前后哈希都是 `910d73d8…75652`。仓库源码和 Steam 安装没有改动。

## 1. 复现命令

所有文件都在 `/tmp/scratchpad/save/` 下。

```bash
cd /tmp/scratchpad/save && ./run.sh
```

`run.sh` 依次执行（约 45 秒）：

1. 核对 `source/seed42_small.wld` 的哈希。这是只读副本，权限 444。
2. 重建私有宿主。
3. 运行 5 个保存场景，每个场景都在 `work/` 下复制一份新的副本。
4. 原版重新加载。
5. 逐段比对。
6. 生成最小列样本。
7. 对每个输出文件做一次原版加载验证。
8. 再次核对源文件。

对任意 `.wld` 单独做原版加载验证（只读，加载前后会核对哈希）：

```bash
cd /tmp/scratchpad/save && python3 verify_load.py work/place.wld 2098 305 106 309
```

它会输出：

- `WorldGen.loadFailed`
- `WorldFile._versionNumber`
- 世界尺寸和出生点
- `WorldFile.IsValidWorld(path, false)`
- 指定矩形内各格的“类型、坡面、墙”

最后一行是 `VANILLA LOAD OK` 或 `FAILED`。

两个文件逐段比对：

```bash
cd /tmp/scratchpad/save && python3 wlddiff.py work/unmodified.wld work/place.wld
```

## 2. 场景与结果

| 场景 | 做法 | 原版重新加载 | 与输入相比 |
|---|---|---|---|
| `unmodified` | 加载后直接保存 | OK，`.bak` 与源文件逐字节相同 | 2,941,854 → 2,941,596 字节。tile 分段里有 2,602 格液体差异（详见第 4 节），其余分段字节相同 |
| `mine` | 铜镐挖掉 (2104,307) 的草（按住 16 帧、空闲 20 帧），再保存 | OK | 相对 `unmodified`：tile 分段只有 (2104,307) 和其上的矮草 (2104,306) 两格变空，少 8 字节 |
| `place` | 在 (2100,308) 放一块土（按住 3 帧、空闲 12 帧），再保存 | OK | 相对 `unmodified`：只有 (2100,308) 从空变成土 0，多 2 字节 |
| `unmodified_repeat` | 同一输入再加载保存一次 | OK | 与 `unmodified` 相比，只有 `lastSaveUtcNow` 和 `cloudBGActive` 不同，其他字节全部相同 |
| `resave` | 对 `unmodified.wld` 再加载保存一次 | OK | 液体再次流动：156 格差异，并且 revision 2→3 |

**原版重载与保存前的内存状态比较**（编辑点周围 26×21 格）：

- 类型、激活、坡面、半砖、墙、液体全部一致。
- 只有非帧重要地块的 frameX/Y 不同：存档不保存这些帧，重载后为 −1。被清空格子的帧变为 (0,0)。`frameNumber` 也不保存，重载后为 0。
- Python 独立解码保存后的文件，与原版内存相比在编辑区 546 格内全部一致。

**其他分段是否保留**：箱子（21,544 字节）、告示（2 字节）、NPC（68 字节）、物块实体（4 字节）、称重压力板、城镇管理、图鉴、创造模式能力，在所有场景里都与输入**逐字节相同**，只是偏移因 tile 分段长度变化而整体平移。注意这个世界的告示和物块实体本身都是 0 条，这两段的保留只验证了空表情况。

## 3. SaveWorld 的实际执行顺序（读自 IL）

1. `WorldFile.SaveWorld(a, b, c)` 调用 `_SaveWorld(_isWorldOnCloud, resetTime=a, useTemps=b, noWait=c)`：
   - 若 `Main.worldName` 为空，改为 `"World"`。
   - 在 `IOLock` 下通过 `FileUtilities.ProtectedInvoke` 调用 `InternalSaveWorld`。
   - 出现异常时调用 `FancyErrorPrinter`。
2. `InternalSaveWorld(cloud, resetTime, useTemps)`：
   - `TryCreatingDirectory(Main.WorldPath)`。
   - `useTemps` 为假时调用 `SetTempToOngoing()`，即把当前的昼夜、时间、月相、血月、雨、沙暴、派对、灯笼夜、流星等状态复制到临时值；保存时写的就是这些临时值。
   - `resetTime` 为真时调用 `ResetTempsToDayTime()`，即白天、time 13500。
   - 各游戏入口的参数：保存并退出用 `(false, true, false)`；保存并游玩用 `(false, true, true)`；专服 `save` 和退出用 `(false, false, false)`。
3. 用 `MemoryStream`（初始容量 7,000,000）执行 `SaveWorld_Version2`：
   - 依次写入文件格式头、世界头和 flags、tiles、箱子、告示、NPC、物块实体、称重压力板、城镇管理、图鉴、创造模式能力；每个 `Save*` 返回写完后的流位置，存进一个 11 元数组。
   - 写入尾段 `SaveFooter`：`true`、`Main.worldName`、`ActiveWorldFileData.WorldId`。
   - 最后 `SaveHeaderPointers`：把流位置拨回 0，重写版本号 326，跳过 20 字节（magic、revision、favorite），写入 `short` 分段数和 11 个 `int` 偏移。
4. 如果目标文件已存在，先把**旧字节读入内存**，再写入新文件，然后读回刚写的文件。
5. `Main.validateSaves`（实测为 true）时，对读回的字节执行 `ValidateWorld`：
   - 通过：令 `backup = path + ".bak"`，执行 `DoRollingBackups(backup)`（`WorldRollingBackupsCountToKeep` 实测为 2，最多 9，会把 `.bak` 依次挪成 `.bak2`、`.bak3`……），然后把旧字节写入 `.bak`。
   - 不通过：把**旧字节写回原路径**，不生成新的 `.bak`。

   实测每次保存都生成了与输入逐字节相同的 `.bak`，说明 `ValidateWorld` 都通过了。

**SaveWorld 对内存和文件头的实际修改**：

- `Main.WorldFileMetadata.Revision` 加 1（`FileMetadata.IncrementAndWrite`），即文件偏移 12 处的 u32，实测 1→2→3。
- 写入 `lastSaveUtcNow = DateTime.UtcNow.ToBinary()`。
- 走 `SetTempToOngoing` 或 `ResetTempsToDayTime`。
- 其余 world flags 按当前内存值写出。

`unmodified` 与源文件的头部只有以下字节不同：

| 偏移 | 字段 |
|---|---|
| 12 | revision |
| 34–67 | 分段偏移表的第 2–10 项 |
| 256–260 | `lastSaveUtcNow` |
| 466–467 | `cloudBGActive`（以 int32 写入） |

## 4. 加载本身就会改变世界（未修改保存为何不等于源文件）

`WorldFile.LoadWorld` 在 `LoadWorld_Version2` 之后依次执行：

`CheckSavedOreTiers` → `ConvertOldTileEntities` → `ClearTempTiles` → `Liquid.QuickWater` → `WorldGen.WaterCheck` → `Liquid.UpdateLiquid` 循环 → 一次随机调用 → `Cloud.resetClouds` → 再次 `WaterCheck` → …

因此：

- 第一次保存时，液体已经沉降，2,602 格的液量或液体类型与源文件不同，RLE 段数从 872,948 减到 872,879，文件小 258 字节。
- 沉降是确定性的：挖掘和放置两个场景相对 `unmodified` 只差编辑格。
- 沉降不是不动点：对已保存的文件再加载保存一次，又有 156 格液体变化。
- `cloudBGActive` 每次加载都会被重新随机，所以同一输入的两次保存只有它和保存时间不同。

结论：Lean 端写回时如果要求与原版逐字节一致，需要从“原版加载并沉降后的状态”出发，或者把液体字段排除在比较之外。

## 5. 版本 326 的格式要点

### 文件格式头（`SaveFileFormatHeader`，167 字节）

| 偏移 | 内容 |
|---|---|
| 0 | i32 版本号 326 |
| 4 | u64 magic，`"relogic"` 7 字节，最高字节是 FileType（2 = World） |
| 12 | u32 revision |
| 16 | u64 favorite（bit0） |
| 24 | i16 分段数 11 |
| 26 | 11 个 i32 偏移 |
| 70 | u16 `TileID.Count`（754） |
| 72 起 | `tileFrameImportant` 位图，低位在前，每字节 8 个类型，共 412 个为真 |

偏移表的含义：第 0 项 = 世界头起点 167；第 1 项 = tile 分段起点 11931；第 2–9 项依次是箱子、告示、NPC、物块实体、压力板、城镇、图鉴、创造模式能力的起点；第 10 项 = 尾段起点。加载器按这些偏移跳转。

### 世界头（`SaveWorldHeader` + `SaveWorldFlags`）

依次为：

- `worldName`（string）
- `SeedText`（string）
- `WorldGeneratorVersion`（u64）
- `UniqueId`（16 字节）
- `WorldId`（i32）
- left、right、top、bottom 世界边界（i32）
- `maxTilesY`、`maxTilesX`（i32）
- 大量 flags，包含 creationTime、lastSaveUtcNow，以及 `BannerSystem`、`DD2Event`、`ExtraSpawnPointManager` 的子块

完整字段顺序见 `tools/wld_probe.py` 的 `parse_world_header`，该函数与 1.4.5.8 的 IL 一致。

### Tile 分段（`SaveWorldTiles`）

按列存储（x 在外层，y 在内层）。每条记录的结构是：header1、[header2]、[header3]、[header4]、内容、[游程长度]。

| 位 | header1 | header2 | header3 | header4 |
|---|---|---|---|---|
| bit0 | 有 header2 | 有 header3 | 有 header4 | — |
| bit1 | 有方块 | wire1 | 促动器 | 隐形方块 |
| bit2 | 有墙 | wire2 | inActive | 隐形墙 |
| bit3 | 液体类型 | wire3 | 方块涂料 | 全亮方块 |
| bit4 | 液体类型 | brick | 墙涂料 | 全亮墙 |
| bit5 | 类型占 2 字节 | brick | wire4 | — |
| bit6 | 游程 1 字节 | brick | 墙高位字节 | — |
| bit7 | 游程 2 字节 | — | 微光 | — |

- header1 bit3–4 的液体类型：1 水、2 岩浆、3 蜂蜜；微光由 header3 bit7 表示。
- header2 bit4–6 的 brick：半砖为 1，坡面 s 写为 s+1。

内容依次是：

- 类型：1 或 2 字节。
- 帧：仅帧重要地块有，为 2 个 i16。
- 方块涂料。
- 墙：低 8 位。
- 墙涂料。
- 液量。
- 墙高 8 位。

游程字段存的是“额外重复次数”k，记录覆盖 k+1 格。

**RLE 合并条件**：下一格 `Tile.isTheSameAs(当前格)` 且 `TileID.Sets.AllowsSaveCompressionBatching[type]` 为真。754 个类型中只有 423、520、723、724 为假。游程不跨列。

### 压缩

整个文件没有 deflate 或其他通用压缩，只有上述 RLE 和帧重要位图。

### 签章与校验

文件里**没有校验和或电子签章**。完整性只靠下面三类检查：

1. `FileMetadata.Read`：magic 必须是 `relogic`，FileType 必须是 World。
2. `ValidateWorld`（保存后执行）：
   - 版本号 ≤ 326；
   - 读完 tiles、箱子、告示、NPC、物块实体后，流位置必须分别等于偏移表第 2–6 项；
   - 尾段为 `true`，且名称和 WorldId 与头部一致。
3. `LoadFooter`（加载时执行）：尾段 bool 为真，名称等于 `Main.worldName`，WorldId 一致；否则返回 `StatusID.BadFooter`。

### 最小样本（`work/column_2100.txt`、`work/column_2104.txt`）

放置一块土时，第 2100 列从 583 字节变为 585 字节：

```
unmodified: y=0 n=309  80 34 01   (header1 0x80：2 字节游程，k=308，全空)
place:      y=0 n=308  80 33 01
            y=308 n=1  02 00      (header1 0x02：有方块，类型 0)
```

挖掉 (2104,307) 的草时，第 2104 列从 708 字节变为 700 字节：

```
unmodified: y=304 n=2 40 01 | y=306 n=1 02 03 24 00 00 00 (矮草 3，帧重要，帧 36,0) | y=307 n=1 02 02 (草)
mine:       y=304 n=4 40 03
```

## 6. 注意事项与原版怪癖

- `IsValidWorld` 调用的 `GetFileMetadata` 用 `new FileStream(path, FileMode.Open)` 打开文件，默认请求读写权限。因此**只读的 `.wld` 会被判为无效**，但加载本身正常。本目录的只读 `source/` 副本就是这样，可写副本则返回 OK；`run.sh` 用可写副本做验证。
- 原版加载入口 `serverLoadWorldCallBack` 在加载失败时会尝试 `.bak`（IL 中有 Exists、Copy、Delete 调用），本轮没有触发这条路径。
- 这个世界里实体、告示、压力板都是空表，所以这几个分段只验证了空表能否保留。
- 同一输入的两次保存，整文件哈希会因 `lastSaveUtcNow` 和随机的 `cloudBGActive` 而不同，比较时应排除这两个字段（第 256–263 字节和第 466–469 字节）。

## 7. 文件

全部在 `/tmp/scratchpad/save/`：

- 脚本：
  - `run.sh`
  - `savecase.py`：场景定义、保存、原版重载
  - `savelib.py`
  - `verify_load.py`
  - `wlddiff.py`：独立逐段比对
  - `column_sample.py`
  - `tools/`：宿主构建器，本轮新增 `GETS`（64），读取静态字段
- 输入：`source/seed42_small.wld`（只读）。
- `work/` 下的输出：
  - 保存结果：`<场景>.wld` 及对应的 `.wld.bak`
  - 两个进程的统计、编辑区内存与重载结果：`<场景>.result.json`
  - 逐段比对结果：`*.diff.json`、`*.vs_unmodified.json`
  - 原版加载验证：`*.verify.txt`
  - 列样本：`column_*`
  - `tile_tables.json`：`AllowsSaveCompressionBatching` 为假的类型，以及帧重要类型
- `il/`：读过的 `WorldFile.Save*`、`Load*`、`ValidateWorld`、`InternalSaveWorld`、`DoRollingBackups` 的 IL。
