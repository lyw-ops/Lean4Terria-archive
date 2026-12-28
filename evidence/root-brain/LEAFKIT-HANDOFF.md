# LEAFKIT 交接（2026-11-20 16:2x，第 1 代 leafkit 会话 → 新会话）

工具包 `.lake/leafkit/`（命令 `.lake/leafkit/leafkit <cmd>`，下文简写 `lk`）。用法总说明在 `.lake/root-brain/LEAFKIT.md`
（150 行；第 8 节是供 registry 调用的接口）。所有改动都在 `.lake/leafkit/` 和 root-brain 的两份文档里，没有 commit。

## 已完成（都已在示例或真实叶上跑通）
| 项 | 状态 | 路径 / 命令 |
|---|---|---|
| 动态链接 | 默认 `link: shared`：可执行文件 101 MB → 96 KB；`linkcheck` 验证与静态版输出逐字节相同；receipt/RELEASE 记录 runtime dylib 的 sha256；同样的目标文件总能链出逐字节相同的程序（`rebuild-control --exact` 哈希一致） | `kit/build.py`，`lk linkcheck <leaf> <build>` |
| 压缩语料 | 采集产出 `corpus.ndjson.gz`（gzip -n -9，读回核对）；驱动用 `/usr/bin/gzip -dc` 流式读，截断的包会报错，不会当成短语料 | `kit/host.py`、`templates/Replay.lean` 里的 `corpusLines` |
| 磁盘闸门 | 读 DISK-STATUS 加实时空闲取较严重者：CRITICAL 拒绝开始，LOW 警告 | `common.disk_gate`，`lk disk` |
| gc / restore / rebuild-control | 分块（≤ 512 MiB）打包，读回核对后删除，硬链接按普通文件存；记录 APFS 私有字节；verify 认 `archived`，需要时从包里解出变体重跑 | `kit/gc.py`，`lk gc [--dry-run]`、`lk restore`、`lk rebuild-control [--exact]` |
| 分级验证 | `tier: float\|int`；门槛在 `templates/tiers.json`；变异 kind 归 10 类；不达标判 INCOMPLETE | `kit/tier.py`，`lk tier <leaf>`；示例叶已是 float 档：15 个负控、8 个类别，ACCEPT |
| 数据表导出器 | Item 6196 行（两个架构的语料相同）、NPC 762 行（含负 id）、Projectile 1136 行。每个 id 的每个字段都对照复核，故意改错一个值的负控都被检出 | `kit/export.py`、`templates/DefaultsProbe.cs`，`lk export-defaults <Kind>`；产出 `.lake/leafkit/exports/<Kind>-1.4.5.8/` |
| 家族模板 | npc-aistyle、projectile-ai、worldgen-pass、system 四类都能生成并编译。npc-aistyle:3 用 288 个用例端到端跑通（原版不抛异常，夹具校验和一致，不移植的 step 在第一个被原版改动的字段上报不一致） | `kit/new.py`，`lk new <leaf> --family F:arg [--json]` |
| 公共夹具 | 场景 flat/pool/house/cave、标准角色、实体数组补满、实体读写、随机数抽取次数、tile 快照与差异。自检：8 个场景 C# 与 Lean 校验和一致，5 个变异全部检出 | `fixtures/Fixtures.cs`、`fixtures/LeafkitFixtures/World.lean`、`fixtures/selftest/` |
| Callees 约定 | 写进生成的模块和 LEAFKIT.md 第 1 节 | — |
| 其他 | verify 的不一致证据规则：`x/y` 只在 x ≠ y 时算；RELEASE 缺适配器键时不再崩溃；ProbeHost 记录 `throwsAt` | `kit/verify.py`、`templates/ProbeHost.cs` |

## 收尾结果
- **merchant-shop gc**：两轮共删除 3.74 GiB（表观大小），归档 1.07 GiB，净省约 2.6 GiB（按 du 估算，是上限）。gc 前后
  verify 都是 ACCEPT-WITH-NOTES。另外 103 个文件是 12:44 一次另行批准的清理删掉的，有 9 份 `build-products.deleted-manifest.json`
  记录哈希，不在 leafkit 的归档里。
- **其他 gc**：示例叶净省约 139 MiB。wiring 净省约 2 MiB，因为它的中间产物大多是 APFS 克隆。详见
  `.lake/leafkit/reports/DISK-SAVINGS.md`。
- **旧叶回归**（`reports/CROSSCHECK.md` round 3）：
  - wiring、merchant、town、mining、healing 都是 ACCEPT-WITH-NOTES，与上一轮相同。
  - homeless 由 ACCEPT-WITH-NOTES 变为 REJECT：正式源在发布后被改过，这个叶正在扩展。
  - bow-use 由 ACCEPT-WITH-NOTES 变为 REJECT：11:22 重新发布成新结构，之后正式源又被改过，适配器也已过时。
  - accessory 仍是 REJECT（10:58 改过正式源）。

## 未完成 / 下一步
1. bow-use 的适配器要对着 v2 RELEASE 重写（新结构是 `runs.silent-arm64` 等，还引用了 original-bow-arrow-audio 的证据），
   等它的正式源稳定后再复核。homeless 和 accessory 要等各自的会话重新发布。
2. 家族模板只在 npc-aistyle:3 上端到端跑过。projectile-ai 只采过 3 个用例；worldgen-pass 和 system 的探针里
   `RunOriginal` 还是 TODO（会以 NotImplemented 退出），需要第一个真实叶来补模式（例如怎样单独调起某个 GenPass）。
3. 夹具采集慢：每个用例都重建 200×150 的世界，288 个用例约 105 秒。可以缓存同一描述符的快照，只还原改过的 tile。
4. Callees 目前只有 `tile`。"记录原版对未移植方法的调用和返回值"还没有现成的 Cecil 钩子，第一次真正用到时要做。
5. export-defaults 只导出 primitive/enum/string 字段。Item 默认字段集里的 `netID` 和 Projectile 的 `aiFixed` 在 1.4.5
   里不存在，回执记为 requestedButAbsent。Color/Vector2 等结构字段要导出的话，得扩展 `Encode`。
6. 其余旧叶要不要 gc，由 Root 逐个决定（本轮只演示了 example、wiring、merchant）。gc 现在会报 `privateBytesFreed`。

## 已知坑
- 不要 import 或 exec `.lake/disk-archive/archive_negatives.py`：它没有 main 保护。
- APFS：`du` 和 st_size 把克隆按全额计算。删掉克隆腾不出空间，要看 gc 清单里的 `privateBytesFreed`。
- 1.4.5.8：`Main.tile` 是 `Tile[,]`（类）；`Main.GameMode` 是属性；`NPC.SetDefaultsFromNetId` 不是公开方法；AI 代码会先读
  `Main.player[target]`，所以实体数组必须填满（`EnsureEntityArrays`）。
- C#：在 partial class Probe 里定义名叫 `Convert` 的方法，会遮住 ProbeHost 里用到的 `System.Convert`。
- Lean 4.35：`s!` 插值里不能写带引号的字符串；`open Lean` 后的 `bool` 等名字会冲突；6000 个元素的单个数组字面量编译失败，
  分块写也很慢，导出器因此默认把数据打包成字符串。
- 静态链接的 100 MB 可执行文件已经不再生成。旧叶的变体用 kit 重建出来是动态链接的，哈希和旧记录对不上，这是预期的；
  verify 对旧叶只比较行为，不比较哈希。

## 补丁：worldgen-pass 的 RunOriginal 已补齐（world-gen-dunes-ocean-sand 会话，2026-11-20 22:5x）
第一个真实的 worldgen-pass 叶：`.lake/original-world-gen-dunes-ocean-sand/`（Dunes + Ocean Sand，ACCEPT-WITH-NOTES，float 档，双架构 60 个原版世界，21 个负控）。
改动只在 `.lake/leafkit/templates/`，没有碰 kit/：
- 新增 `templates/WorldGenPass.cs`：通用原生宿主（partial class Probe）。`WgInit`（Data2/PostSetupContent/Lang.gen/WorldFileData）、`WgNewWorld(mx,my)`、
  `WgFlags(dict)`（drunk remix getGood notTheBees dontStarve tenth noSurface surfaceIsInSpace dualDungeons surfaceIsDesert skyblock；Reset 会清标志，要在 `WgReset` 后再设一次）、
  `WgReset()`、`WgRunPass(name, seed)`（真实已注册的 pass，按 `WorldGenerator.RunPass`：`Main.rand = new UnifiedRandom(seed)`、`progress.Start(weight)`、`Apply(progress, GetPassConfiguration(name))`；
  先跑前面的 pass 就得到"上一个 pass 的世界快照"）、`WgWorld()`（整图逐列 RLE，9 个 Tile 字段）、`WgConfig/WgGet/WgGetT/WgCreateBiome`、`WgRandTicks`（测一次调用抽了几次 `Next()`）。
- 新增 `templates/WorldGenPassLeaf.cs`（叶部分骨架，RunOriginal 已写：前置 pass → 快照 → 被测 pass；**骨架本身没有单独编译过**，参考叶 `ProbeLeaf.cs` 是编译并跑通的）和 `templates/make_probe.worldgen.py`（把两者拼成 `Probe.cs`）。
- 用法：复制 `WorldGenPassLeaf.cs` → 叶的 `ProbeLeaf.cs`，`make_probe.worldgen.py` → `make_probe.py`，改 `PassUnderTest/PreviousPasses`，`python3 make_probe.py`，其余走 `lk capture/build/replay…`。
  因为 `capture` 只编译 ProbeHost.cs + Fixtures.cs + 叶的 Probe.cs 三个文件，通用部分必须拼进 Probe.cs。
**没改的（需要 Root 决定）**：`kit/new.py` 的 worldgen-pass 生成物里 RunOriginal 仍是 TODO（它生成 Fixtures 夹具世界的探针）。干净的做法是让 `lk new --family worldgen-pass` 直接复制上面两个模板并生成 `make_probe.py`；
`kit/host.py capture` 也可以直接支持 `"probeExtra": [...]` 额外源文件。
**发现的坑**：
- `lk il Terraria.WorldGen/<>c <AddPasses>b__285_1` 对嵌套类型名会崩（输出文件名含 `/`，shutil.move 失败）；转储留在 `leafkit/toolchain/il/out.txt`，复制出来即可。
- 被测代码"间接"调用的方法也可能从 `WorldGen.genRand`（= `Main.rand`）抽数：测抽数必须在 `Main.rand` 本身上测（SetupDungeonGenVarVariables 用外部生成器少测一个，第一次回放就是这样失败的）。
- `(int)NaN` 在 arm64 是 0，x86_64 是 `int.MinValue`：探针要实测并作为输入，两个语料会不同（见参考叶的 `Env.nanToInt`）。
- verify 把 HOLE 的负控算进"SURVIVED"声明数，报 "negatives claim SURVIVED=3 but results have 2" 的缺陷提示（有 hole 的叶都会）。
- 整图 RLE 的原生采集很快（60 个小世界/双架构约 2 分钟），Lean 回放单架构约 10 s；Terrain 的 `World` 用 `Array Tile`，4200×1200 毫无压力。

## 补丁：第一批叶暴露的 3 个问题已修（leafkit-fix 会话，2026-11-20 23:xx；只改 `.lake/leafkit/` 和两份文档，没碰任何叶）
1. **`lk new --family worldgen-pass:<pass 名>` 直接产出可用探针**（`kit/new.py`）。生成 `Probe.cs`（= `templates/WorldGenPass.cs` + `ProbeLeaf.cs` 拼接，
   满足 capture 只编译三个源文件的约束）、`ProbeLeaf.cs`（`PassUnderTest` 已填；前置 pass 运行时从真实注册表取，不用手写）、`make_probe.py`（改完 ProbeLeaf.cs 后重拼）、
   与新探针记录格式（`in.w0`/`out.w1`/`randAfter`）匹配的 `Replay.lean`（9 字段 Tile、RLE 解码、逐列比较）、`gen_cases.py`（6 个世界）。
   `templates/WorldGenPassLeaf.cs` 的 `PreviousPasses` 改成动态取（参考叶 DunesOceanSand 自带副本，不受影响；`templates/WorldGenPass.cs` 未改）。
   端到端验证（`Sand Patches`，arm64）：6 个原生世界无 throw，w0 ≠ w1，构建 3 个单元，回放第一条 `FIRST MISMATCH record 0: world: 1877 columns differ`，符合预期。
   没做的：`capture` 的 `probeExtra`（不需要了）；`system` 家族仍是旧的 TODO 探针；改了 ProbeLeaf.cs 忘记跑 make_probe.py 不会被 capture 发现。
2. **`lk il` 嵌套类型名不再崩**（`kit/host.py: il_filename`）：`/`→`+`，其余非 `[A-Za-z0-9_.+-]` 字符→`_`。`lk il 'Terraria.WorldGen/<>c' '<AddPasses>b__285_1'`
   产出 `il-Terraria.WorldGen+__c._AddPasses_b__285_1.txt`（Dunes pass 的 IL，含 DunesBiome）。
3. **release/verify 计数统一**（`kit/release.py: release_counts`，`kit/verify.py: claim_count`）：release 把 holes 里的存活变体单独记 `HOLE`，SURVIVED 只剩等价的；
   verify 比较 total/DETECTED/SURVIVED/HOLE；RELEASE 没有 `HOLE` 键时按旧口径（SURVIVED+HOLE）。对 `original-accessory-movement` 和
   `original-world-gen-dunes-ocean-sand` 跑 `lk verify --read-only`：“negatives claim SURVIVED=3 but results have 2” 消失，结论仍是 ACCEPT-WITH-NOTES，两叶的 RELEASE.json 没动。
- **回归测试**：新增 `tests/test_kit.py`（stdlib unittest，14 项；`LEAFKIT_FULL=1` 才跑真实 `lk il` 和 capture/build/replay 端到端）。
  命令见 LEAFKIT.md 第 8 节。覆盖：il 文件名（含 `WorldGen/<>c.<AddPasses>b__285_1`）、release/verify 计数一致与旧 RELEASE 兼容、`lk new` 产物与 make_probe 重现、端到端。

## 补丁 2：冻结构建 setup JSON 的旧别名检查（leafkit-fix 会话，2026-11-20 23:5x，Root 追加的任务）
- 先说清楚：**leafkit 自己的 build/negatives/verify/rebuild-control 不读 setup JSON**（`kit/build.py` 直接 `lean --root=`，单元按源码哈希绑定）。有问题的是 `bound-build.py` 系的叶，它们的负控脚本用 `build/<控制名>/*.setup.json`。
  所以这里做的是**检查和拒绝**，不是"解析后继续用"：`kit/common.py` 的 `check_setup / leaf_setup_problems / require_frozen_setups`、CLI `lk setup-audit`。
- 规则：旧别名（`OLD_REPOS`）先 `remap` 成真实路径。有 `frozen/` 祖先目录的 setup：产物必须在该目录里（否则 old-alias / live / outside-frozen / missing）；没有的：产物不得落在共享 live `.lake/build` 下（old-alias / live）。
  只看解析到哪里，不看写法：别名拼写但解析进叶自己的 `import-artifacts/` 不算问题。
- 接入：`lk negatives`、`lk rebuild-control` 开工前 `require_frozen_setups`（SystemExit）；`lk verify` 对不合格的 setup 记 REJECT（`report["setups"]` 有计数和示例）。
- 实测（`lk setup-audit`）：accessory-movement、bow-use、dunes-ocean-sand、gnome 都是 0 个 setup；candle-placement 128/128 不合格（全是 old-alias，指向 live `.lake/build`）；night-enemies 19/117 不合格（其余指向叶内 `import-artifacts/`）。其他叶的数字请 Root 用 `lk setup-audit .lake/original-*` 自己跑。
- 对这 4 个叶跑 `lk verify --read-only`：都还是 ACCEPT-WITH-NOTES，结论不变。gnome 有 4 条 "evidence hash mismatch"（INTERFACE.md / Probe.cs / Replay.lean / leaf.json 发布后被改），是 gnome 会话仍在改叶文件，与本修复无关。
- 测试：`tests/test_kit.py` 的 `FrozenSetups`（8 项：冻结副本通过、旧别名进 live 拒绝、解析后的 live 路径和外部路径拒绝、别名解析进冻结目录通过、无 frozen 目录的规则、叶扫描和拒绝、CLI 退出码、negatives 和 rebuild-control 在做任何事之前拒绝）。共 22 项，OK。
- 没做的：已冻结的 setup 没有被改写（我不碰叶目录）；需要对不合格的叶按 bound-build.py 的修法重新冻结并重跑负控。
