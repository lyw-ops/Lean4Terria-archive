# LEAFKIT — 叶会话标准流程（原版对照 → 回放 → 负控 → RELEASE）

工具包：`.lake/leafkit/`（命令 `.lake/leafkit/leafkit <cmd>`，下文简写 `lk`）。完整示例：`.lake/leafkit/example/`
（Utils.Clamp/GetLerpValue，tier float，15 个负控，ACCEPT）。不要再自己搭宿主、构建脚本或负控脚本。

## 0. 规则（不变）
- 只写自己的叶目录 `.lake/original-<leaf>/`，以及任务指定的 `Lean4Terria/<Module>.lean`。不跑共享 Lake，不碰 `.lake/build`。
- Steam 安装和真实存档只读：每次采集前后核对已安装文件和存档的哈希，一旦变化就报错退出。
- 仓库在 `~/Lean4Terria`，`.lake` 是普通目录；`~/Documents/ChatGPT/Lean4Terria` 和 `.lake.nosync` 只是
  兼容链接。leafkit 一律取 realpath，把旧绝对路径、`.lake.nosync/`、`.lake 2/` 映射到新位置，清单里一律写 `.lake/…`。
- 磁盘：`capture`、`build`、`negatives`、`rebuild-control`、`export-defaults` 开始前读 `.lake/root-brain/DISK-STATUS`，
  并与实时空闲空间取较严重者：CRITICAL（< 5 GiB）拒绝开始，LOW（< 20 GiB）警告。`lk disk` 打印当前判断。
- 浮点一律按位比较（Float32/Float64 的 bits）。语料里不允许出现原始浮点数，探针会直接拒绝。

## 1. 开工：`lk new`（首选）
```
lk new <leaf> --family npc-aistyle:<n> | projectile-ai:<n> | worldgen-pass:<名字> | system:<名字>  [--tier float|int] [--module M]
```
- 生成（从不覆盖已有目录）`.lake/original-<leaf>/`：`leaf.json`（tier、captures、按 tier 的 replay 架构）、
  `formal/<Module>.lean`（State、TileView、`Callees m`、`step`：能编译，什么都不做）、`Probe.cs`（夹具 + 实体 + 一次原版调用
  + 状态读回）、`Replay.lean`（夹具校验和、UnifiedRandom 移植、逐字段比较、随机数次数）、`gen_cases.py`、空 `negatives.json`
  （写着 tier 要求的类别计划）、INTERFACE/REPORT 草稿。实体家族的 `types` 取自最新的 export-defaults 表（aiStyle = n 的全部 id）。
- 生成后立即能跑通：`python3 gen_cases.py` → `lk capture . main` → `lk build . b1` → `lk replay . b1`，第一次回放
  在第一个被原版改动的字段上 FIRST MISMATCH；把 `step` 移植到回放通过为止。正式模块定稿后按任务放进 `Lean4Terria/`，
  并改 `leaf.json` 的 `sources`。手工开工：复制 `templates/{leaf.json,Probe.cs,Replay.lean,negatives.json}`。
- **worldgen-pass 不同**（`lk new <leaf> --family "worldgen-pass:<AddPasses 里的名字>"`，如 `Dunes`、`"Sand Patches"`）：直接产出**可用的原生探针**，不再有 TODO。
  - `Probe.cs` = `templates/WorldGenPass.cs`（通用宿主：WgInit/WgNewWorld/WgFlags/WgReset/WgRunPass/WgWorld…）+ `ProbeLeaf.cs`
    （`templates/WorldGenPassLeaf.cs`，`PassUnderTest` 已填）。因为 `capture` 只编译 ProbeHost.cs + Fixtures.cs + 叶的 Probe.cs
    三个文件，通用部分必须拼进 Probe.cs；**每次改 `ProbeLeaf.cs` 后跑 `python3 make_probe.py`** 重新拼。
  - 一个 case = 一个原生世界：用真实的前置 pass（自动取 AddPasses 里排在它前面的全部，不用手写列表）生成 → 快照 `in.w0` →
    真实被测 pass → `out.w1`（整图每列 RLE，9 个 Tile 字段）、`out.randAfter`。被测 pass 读的静态量自己在 `ProbeLeaf.cs` 里记进 `c[...]`
    （如 `c["env"]`），并加到 Lean 模块的 `Env`；多个 pass 连测的写法见参考叶 `.lake/original-world-gen-dunes-ocean-sand/ProbeLeaf.cs`。
  - `Replay.lean` 解码 `w0`、跑 `step`（Callees `tile`/`setTile` 读写这份世界）、逐列比较 `w1` 和随机数抽取次数；骨架 `step` 什么都不改，
    第一次回放是 `FIRST MISMATCH record 0: world: N columns differ …`。
  - 已知限制：被测 pass 的前置列表在进程内只取一次（`WgRegisteredPasses` 缓存），不随 flags 变；remix 等改 pass 列表的种子要自己处理。
- 先读 IL 再写 Lean：`lk il Terraria.NPC AI_003_Fighters --out il`。注意 `.un` 比较（无序时也跳转）、`Single.CompareTo` 等。
  嵌套类型和编译器生成的方法也行：`lk il 'Terraria.WorldGen/<>c' '<AddPasses>b__285_1' --out il`（输出文件名里 `/` 写成 `+`，
  其余非 `[A-Za-z0-9_.+-]` 的字符写成 `_`：`il-Terraria.WorldGen+__c._AddPasses_b__285_1.txt`）。

### Callees 约定（所有家族）
- 正式模块不直接调用模块外的任何东西：读写世界、以及尚未在本模块移植的原版方法，都是 `structure Callees (m : Type → Type)`
  的字段（按原版方法命名，参数取原版传入的，返回原版返回的值以及它改动的状态）；`step` 对 `[Monad m]` 泛型。
- 回放用夹具世界（必要时用探针记录的返回值）实例化 Callees；接线方用真实移植实例化。随机数不是 callee：`step` 显式传递
  `Lean4Terria.UnifiedRandom`，探针在调用后记录 `randAfter = Main.rand.Next(2^30)`，回放用移植取同一次，核对抽取次数一致。

## 2. 原版采集（`lk capture`）与公共夹具
- `Probe.cs` 只写 `NeedsWorldInit`、`Generate()`、`Case(dict) → dict`；`templates/ProbeHost.cs`（Main、程序集解析、en-US、
  ndjson、反射助手 `T/Field/SF/G/S/M/New/Bits/F32/F64/I/L/B`）和 `fixtures/Fixtures.cs` 会一起编译。每个 case 只调用一次
  原版方法；搭好的状态放 `in`，输出放 `out`；异常记成 `throws` 和 `throwsAt`（前 4 层调用栈）。Case 可以往 `in` 里补字段。
- 公共夹具库 `.lake/leafkit/fixtures/`：
  - 场景 `Scene("flat"|"pool"|"house"|"cave", w=200, h=150, surface=60, rock=90, seed=42)`：用描述符搭世界，返回描述符
    和 `tilesChecksum`（FNV-1a 64，覆盖语义字段，未成帧）。Lean 侧 `import LeafkitFixtures.World` 用同一描述符 `build`，再算
    `checksum`，回放先核对两者相等（构建器自动带上这个模块）。自检：`fixtures/selftest`，8 个场景一致，5 个变异全部检出。
  - `StandardPlayer()`：标准角色站在出生点地表（100 生命 / 20 魔力），返回描述符。`EnsureEntityArrays()`：像游戏一样
    把 Main.player/npc/projectile/item 各槽填满不活动的默认对象（AI 代码会先读 `Main.player[target]`）。
  - 实体：`NewEntity(kind, id, slot)`（原版 SetDefaults）、`GetPath/SetPath/ReadState/ApplyState("position.X", "ai[2]")`、
    `RandAfter()`；世界变化：`SnapshotTiles()` + `TilesChanged(snap, max)`。
- case 来源：`cases.ndjson`（`gen_cases.py` 固定种子生成，列入 `evidence`）或 `Generate()`。Cecil 钩子：`"patch": "Patch.cs"`。
```
lk capture . main            # 默认 arm64 + x86_64(Rosetta)；--arch arm64 只跑一个
```
- 产出 `captures/main-<arch>-<时间>/`：`corpus.ndjson.gz`（`gzip -n -9`，读回核对后才删明文，约 1/6）、`capture.json`
  （明文与 gz 的 sha256、宿主每个文件、探针/宿主/夹具/补丁的 sha256、lipo）、`input-integrity.json`、`native.log`。
  宿主是 APFS 克隆（原版 Terraria.exe d52c7e…），运行完即删。环境：Steam 自带 Mono 6.13 + sandbox-exec（禁网、禁读存档）。
- 两个架构的语料应当逐字节相同；不同就查明（示例叶只有 CPU 默认 NaN 不同，写进 `limits`）。

## 3. 回放（`lk build` / `lk replay`）
- 协议：每份语料一行确定的 `PASS …`（只含计数）；第一处不一致向 stderr 打印 `FIRST MISMATCH record <i>: <字段> Lean <x>
  native <y>; input <json>`，exit 1。每个观测字段都比较，不跳过 `throws`；有拒绝时打印 `refused N of M`。驱动直接读 `.gz`。
- `replay[].args` 可用占位符 `{corpus:main-arm64}`（最新一次成功采集），定稿时用 `pins` 写死。
- 私有构建：冻结 import 闭包（复制前后核对哈希），单元按内容寻址缓存在 `leafkit/cache`；`receipt.json` 记录每个单元和产物的
  sha256。默认动态链接 `libInit_shared`/`libleanshared_1`/`libleanshared`（rpath 指向工具链）：每个回放或变体约 0.1 MB
  （静态约 100 MB）；receipt 的 `link`、`runtime` 记录 dylib 路径和 sha256；同样的目标文件总链出逐字节相同的程序。
- `lk linkcheck . b1`：同一批目标文件静态链接一份临时程序，每份语料上 rc/stdout/stderr 必须逐字节相同，写 `linkcheck.json`。
  release 缺它会自动补跑，不同则拒绝。

## 4. 分级与负控（`lk tier` / `lk negatives`）
- `leaf.json` 声明 `tier`（门槛在 `templates/tiers.json`）：
  - `float`：arm64 + x86_64 两份回放，≥ 15 个负控，覆盖 ≥ 5 个类别，其中 float 类 ≥ 2。
  - `int`：只要 arm64，≥ 10 个负控，覆盖 ≥ 4 个类别；正式源里出现 Float32/Float64 就不达标。
- 变异的 `kind` 归到 10 个类别：branch compare boundary constant order state flag arith float callee（多个词可以同时命中，
  如 `"NaN order"` 命中 float 和 order）。负控按类别挑代表，不要一个类别堆很多。`lk tier .` 在跑之前就列出还缺什么。
- `negatives.json` 每项三选一：`old/new`（`old` 在正式源里恰好出现一次；`module` 可指定其他 formal 模块）、`patch`、
  `replace`；写清 `kind` 和 `why`。
```
lk negatives . n1 -j 3
```
- 结果写在 `negatives/n1/results.json`：DETECTED / SURVIVED / BUILD-FAILED / NOT-APPLIED（原始状态；声明的 hole 在这里仍是 SURVIVED）。
  动态链接的变体程序全部保留。
- 存活的变体：补 case；或在 `equivalent` 写 `{"why", "check": "命令"}`（verify 会运行，exit 0 才算成立）；或在 `holes` 声明
  覆盖缺口。没有说明的存活会让 release 被拒绝。超时算检出，但单独列出。

## 5. RELEASE（`lk release . --build b1 --negatives n1`）
- 全部通过才写入：单元源码与当前文件一致；runtime dylib 未变；linkcheck 相同；用绑定的程序重跑全部回放并通过；采集干净；
  没有 NOT-APPLIED；SURVIVED 都已声明；扫描没有硬错误；负控跑的就是当前正式源。
- 产出 `RELEASE.json`（schema `leafkit/1`，含 `verify` 段、build.link/runtime/linkcheck）和 `source-sha256.json`。
  - `negatives` 的计数口径（release 和 verify 一致，2026-11-20 起）：`total = DETECTED + SURVIVED + HOLE + BUILD-FAILED + NOT-APPLIED`；
    **SURVIVED 只含声明为等价的存活变体，`leaf.json` 的 `holes` 里的存活变体单独记 `HOLE`**。
    更早写出的 RELEASE.json 没有 `HOLE` 键、把 hole 算在 SURVIVED 里：verify 看到没有 `HOLE` 键就按旧口径（SURVIVED + HOLE）比较，
    所以旧 RELEASE 不用重写，也不会再报 “negatives claim SURVIVED=3 but results have 2”。
  INTERFACE.md / REPORT.md 要在 release 之前写好才会被绑定进去。

## 6. 自检（`lk verify .`），再交给 Root
- 内容：重算所有哈希；重跑回放，要求声称的 PASS 行原样出现；重跑全部 SURVIVED，抽样 3 个 DETECTED（`--all-negatives`
  重跑全部；缺失的程序先从 gc 归档取，否则重建）；判断 tier 是否达标；扫描正式源。
  - 扫描的硬错误：sorry/admit/axiom/opaque/unsafe/implemented_by/extern。
  - 扫描的提示项：Float64、partial、native_decide、默认值、常量提供者、兜底分支、TODO/未建模之类注释。
  - 放行规则：`scanAllow`。
- 不一致的证据：变体被判"检出"，必须有不一致的输出行（`x/y presses|frames|cases` 只在 x ≠ y 时才算），或者超时。
  usage 错误之类的结果算"不确定"，会换下一组参数再跑。
- 结论：ACCEPT / ACCEPT-WITH-NOTES / INCOMPLETE（回放或负控没跑，或者声明了 tier 但没达标）/ REJECT。REJECT 时退出码为 2。
- 参数：`--read-only`（不写任何文件）、`--scratch DIR`、`--out DIR`。verify 从不写叶目录。

## 6.5 收尾：数据评估与清理（用户长期规则，2026-11-20 起每个任务都做）
用户原话：“我希望在我们每个任务结束之后要删去不需要的缓存等，要对这些数据做一次评估，防止再出现今天这种情况”。
叶会话在 verify 得到 ACCEPT* 之后、写检查点之前做：
1. **记录占用**：开工时和收尾时各记一次 `df -k /System/Volumes/Data` 和 `du -sk` 本任务的目录（叶目录、自己的 scratch、临时克隆）。
2. **逐项分三类**（写进叶目录的 `DATA-ASSESSMENT.md`）：
   - **保留**：证据，包括 RELEASE/INTERFACE/REPORT、manifest、receipt、日志、patch、结果 json、语料、脚本、源码。
   - **删除**：可重建的东西，包括 `*.o *.olean *.ilean`、生成的 `.c`、`.hash`、`.trace`、Mach-O 可执行文件、负控构建产物、临时克隆、重复的宿主副本、下载缓存。
   - **归档**：不常用但不能重建的东西，用 `lk gc` 打包（见第 7 节）。
3. **先写清单再删**：被删的每一项写进 `deleted-manifest.json`（路径、大小、sha256），然后才删。
   - 叶内的编译产物和负控程序一律用 `lk gc .lake/original-<leaf>`，它自带清单和读回核对。
   - 叶目录外自己建的临时克隆和 scratch，记进清单后再删。
   - 可以参考 `.lake/root-brain/delete_control_products.py` 的规则。**`.lake/disk-archive/archive_negatives.py` 没有 main 保护，绝不 import 或 exec。**
   - 只删本任务自己产生的东西；共享目录、别的叶、Steam 安装和真实存档一律不碰。拿不准的归到“保留”，在汇报里问 Root。
4. **注意 APFS 克隆**：克隆和原件共享数据块，删了克隆腾不出空间。释放了多少以 `df` 的实际变化（或 gc 清单里的 `privateBytesFreed`）为准，不能用 `du` 算。
5. **汇报必须写四项**：任务前后的占用、实际释放了多少、还剩多少、留下了什么（三类各列主要项）。缺任何一项，Root 不验收。
6. 删完再跑一次 `lk verify`，结论仍须是 ACCEPT*。
7. 任何工作目录都不放进 iCloud（`~/Documents`、`~/Desktop` 之类）。

## 7. 证据保留（`lk gc`，只在 verify 为 ACCEPT* 之后；叶会话收尾时按 6.5 节自己跑）
```
lk gc .lake/original-<leaf> --dry-run && lk gc .lake/original-<leaf>
```
- 保留：顶层文件（RELEASE/INTERFACE/REPORT…）、root-review/、语料和全部回放参数、发布用的回放程序、负控 results 和
  变体源码/补丁、脚本、日志、JSON。打包：负控可执行文件、旧的 Lean 可执行文件、编译中间产物（构建目录的 src/ir/lib、叶内
  `.lake/`、`*.o *.olean *.ilean`、生成的 `.c`）。
- 打包方式：
  - 写成 `gc/GC-<时间>-NNN.tar.gz`（每块输入 ≤ 512 MiB）+ `GC-<时间>.json`（每个成员的 sha256、大小、权限、类别、
    所在块、硬链接数、APFS 私有字节）。
  - 逐块打包，读回核对通过后才删该块原件。每块开始前检查空闲空间，不够就停在块边界。
  - 打包期间变过的文件不删。删完再跑一次 verify。
- 实际省出的空间：清单里有三个数。
  - `privateBytesFreed`：真正腾出的下限，按 APFS 私有字节算；硬链接组要所有链接都删了才算。
  - `sharedOrLinkedBytesNotFreed`：删了也腾不出来的部分，即 APFS 克隆和仍有别的硬链接的文件。
  - `freedBytesStatvfs`：卷上空闲的实际变化，有其他进程同时写盘时不准。
  - `du` 和 st_size 都把克隆按全额计算，不能用来衡量 gc 省出的空间。
- 之后 verify 把被打包、哈希吻合的绑定文件记为 `archived`。`lk restore <leaf> [--only 前缀] [--to 目录|--in-place]`
  按哈希解出。`lk rebuild-control <leaf> <变体> [--exact]` 从变体源码、patch 或 old/new 重建并重跑（scratch 里）。

## 8. 流水线接口（供 registry 调用；全部是普通命令，结果打到 stdout，失败时退出码 ≠ 0）
- `lk export-defaults Item|NPC|Projectile [--out DIR] [--module M] [--fields f…] [--ids FROM TO] [--arch arm64|x86_64|both]
  [--literal] [--sample N]`
  - 采集：在私有宿主里对每个 id 调原版 SetDefaults（NPC 的负 id 用 SetDefaultsFromNetId；本地玩家是默认构造的 Player），
    记录全部公开的 primitive/enum/string 实例字段。
  - 生成：Lean 表模块 `M`（默认 `Generated.<Kind>Defaults`）。每个字段一列，默认打包成字符串，模块初始化时解码，6000 行
    几秒就能编译；`--literal` 改用分块数组字面量，编译慢，但证明里可以归约。模块提供 `Row`、`get? id`、`minId`、`count`。
  - 复核：生成的 `Check.lean` 把每个 id（或每第 N 个）的每个字段和语料比较。另外故意改一个值重建一份，必须被判不一致；
    `--arch both` 时两个架构的语料必须相同。
  - 产出：`DIR/receipt.json`（schema `leafkit-export/1`），记录 `ok`、`rows`、`threw`、`fields`（C# 类型 → Lean 类型）、
    `requestedButAbsent`、`check`、`negativeControl`、`files`（每个文件的 sha256）、`captures`、`build`。
    stdout 的最后一行是 `receipt: <路径>`。
  - 默认字段集见 `kit/export.py` 的 `DEFAULT_FIELDS`，语料里有全部字段（Item 约 250 个），换字段只需重新生成，不必重新采集。
  - 已导出：`.lake/leafkit/exports/{Item,NPC,Projectile}-1.4.5.8/`，分别 6196、762、1136 行，全部 PASS。
- `lk new <leaf> --family … [--dir D] [--json]`：stdout 输出 JSON
  `{leaf, dir, family, arg, module, formal, tier, types, typesFrom, files, next}`，其中 `next` 是建议的后续命令。
  目录已存在就失败，不覆盖。新叶交给叶会话，按 1–6 节做到 verify 为 ACCEPT*。
- 工具包自带回归测试：`python3 -I .lake/leafkit/tests/test_kit.py`（0.3 s，纯函数 + `lk new` 产物）；`LEAFKIT_FULL=1` 再加真实 `lk il`
  嵌套类型和 worldgen-pass 叶的 capture → build → replay 端到端（约 20 s）。改 kit/ 或 templates/ 之后先跑一遍。
- `lk setup-audit <leaf>…`（有问题 exit 1）：冻结构建的 `*.setup.json`（`importArts`）不得导入冻结目录之外的产物。先把旧仓库别名
  （`~/Documents/ChatGPT/Lean4Terria`，迁出 iCloud 后指向 live 仓库）解析成真实路径再判断：有 `frozen/` 祖先目录的 setup，产物必须在该目录里；
  没有的（逐个负控的 build 目录等），产物不得落在共享的 live `.lake/build` 下。`lk negatives`、`lk rebuild-control` 开工前自动检查，不合格就拒绝；
  `lk verify` 把不合格的 setup 记为 REJECT。（leafkit 自己的构建不用 setup JSON，这条管的是 bound-build.py 系的叶。）
- `lk tier <leaf>`（exit 0 = 达标）、`lk verify <leaf> --read-only`（REJECT 时 exit 2）、`lk disk`。可读的配置：`templates/tiers.json`。

## 9. Root 复核
- 新叶：`lk verify .lake/original-<leaf>`，人工只看 VERIFY.md 里标出的行：等价声明、扫描提示、tier。
- 旧格式叶：`lk adapt .lake/original-<leaf>` 推断适配器，写入 `leafkit/legacy/<leaf>.json`，推断不出的字段列在 MISSING 里。
  - 适配器字段：`formal module driver receipts sums replay[] negatives{} bind scanAllow tier arches`。
  - 现有 8 个适配器，对照结果见 `leafkit/reports/CROSSCHECK.md`。
  - 叶被重新发布后 RELEASE 的结构可能变了，verify 会把找不到的适配器键列为缺陷，不会崩溃；这时要更新适配器。

## 10. 常见坑
- Lean 4.35：`from` 是关键字；`String.trim` 已不存在；`s!` 插值里不能写带引号的字符串，先用 `let` 取值；`open Lean` 后
  `bool` 等名字会和 `Json.bool` 冲突。
- C# 反射：非公开方法要加 `BindingFlags.NonPublic`（例如 `NPC.SetDefaultsFromNetId`）；`Main.GameMode` 是属性。
  `Main.tile` 是 `Tile[,]`（类）。在 partial class Probe 里不要定义名叫 `Convert` 的方法，否则会遮住 `System.Convert`。
- 语言：`Item.Name` 返回 key 说明语言没设，把 `NeedsWorldInit` 设为 true。
- 随机数：`Main.rand` 要自己按 `in.seed` 固定种子。
- 磁盘：不保留 `host/` 和多余的 build-rN；旧 build 留 receipt 就够了，可以重建。
