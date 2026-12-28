# Classic 角色 `.plr` 原版样本（Terraria 1.4.5.8，文件版本 326）

**测试角色**：全新建的 `LeanProbe`，Classic 难度。用私有宿主直接跑本机 Steam 版 `TerrariaServer.exe` 里的原版代码，不经过 UI。

**存档目录**：`Program.SavePath` 指向本目录下的 `plr_*.save` 文件夹，所以 `Main.PlayerPath` 是 `…/plr_create.save/Players`。真实目录 `~/Library/Application Support/Terraria` 在采集期间没有任何文件被修改（已核对）。Steam 安装只读；仓库源码没有改动。

## 1. 复现与只读验证命令

全部重建，约 1 分钟：建角色、修改、原版重读、独立解码、篡改实验、生成样本。

```bash
cd /tmp/scratchpad/plr && ./run.sh
```

原版只读加载：调用 `Player.LoadPlayer(path, false)`，不会触发 `.bak` 回退，加载前后核对文件哈希。

```bash
cd /tmp/scratchpad/plr && python3 verify_plr.py samples/v2_stacks.plr
```

独立解密和解析：用系统 `openssl` 做 AES 解密，用 Python 按字段解析。

```bash
cd /tmp/scratchpad/plr && python3 plrdecode.py samples/v2_stacks.plr --plain /dev/stdout | tail -3
```

只解密，得到明文：

```bash
openssl enc -d -aes-128-cbc -nopad -K 6800330079005f006700550079005a00 -iv 6800330079005f006700550079005a00 -in samples/v2_stacks.plr | xxd | head
```

## 2. 样本与原版重读结果

最小样本在 `samples/` 下，附 `SHA256SUMS`。

| 文件 | 生成方式 | 原版重读 |
|---|---|---|
| `v1_starter.plr`（3,840 字节） | `new Player()`、名字、difficulty 0，然后完全照 `UICharacterCreation.SetupPlayerStatsAndInventoryBasedOnDifficulty` 的 Classic 分支：0 号格 3507、1 号格 3509、2 号格 3506，每格先 `SetDefaults` 再 `Prefix(-1)`；接着新建 `SavedPlayerDataWithAnnoyingRules`，调用 `CreativePowerManager.Instance.ResetDataForNewPlayer`，最后 `PlayerFileData.CreateAndSave`（即 `FinishCreatingCharacter` 的路径） | loadStatus 0；名字 `LeanProbe`；生命 100/100；魔力 0/20；未死亡；背包 (0, 3507, ×1, 前缀 0)、(1, 3509, ×1, 0)、(2, 3506, ×1, **38**)；没有出生点 |
| `v2_stacks.plr`（3,840 字节），附 `.plr.bak` | `Player.GetFileData(v1 的副本)`，在 3、4、5 号格分别放入土块 2 ×50、石块 3 ×30、铜矿 12 ×15，再 `Player.SavePlayer(file, true, false)` | v1 的内容加上 (3, 2, ×50)、(4, 3, ×30)、(5, 12, ×15)。`.bak` 与 v1 逐字节相同 |
| `v3_world_spawn.plr`（3,856 字节） | 先加载 seed42 世界，再读入 v2，调用 `ChangeSpawn(2102, 306)` 后保存 | 多出一个出生点：x 2102、y 306、worldId 75846583、世界名 `seed42_small` |
| `work/v1_samename.plr` | 同一进程里再建一个同名角色 | 文件名变成 **`LeanProbe2.plr`**，内部名字仍是 `LeanProbe`。两件铜工具抽到了不同前缀：0 号格 60，2 号格 2 |

**外观**：取 `new Player()` 的默认值。hair 0，skinVariant 0，voice 1，pitch 0。颜色依次为：头发 (215,90,55)、皮肤 (255,125,90)、眼睛 (105,90,75)、上衣 (175,165,140)、内衬 (160,180,215)、裤子 (255,230,175)、鞋 (160,105,60)。原版创建界面会随机外观，并可能按 skinVariant 改发型（`TryAutoAssigningHair`）；这一步依赖 UI，本轮没有执行。

**前缀的随机性**：`Prefix(-1)` 从 `Main.rand` 抽取前缀。宿主先把 `Main.rand` 设为 `UnifiedRandom(1)`，所以样本可以复现。真实游戏里结果取决于菜单留下的随机数状态。

**文件修订号**：v1、v2、v3 都是 **0**。`InternalSavePlayerFile` 调用的是 `FileMetadata.Write`，不是 `IncrementAndWrite`；新角色由 `CreateAndSave` 里的 `FileMetadata.FromCurrentSettings(Player)` 生成，revision 为 0，之后的保存不会递增。

**可重复性**：两次完整运行，四个文件的明文只有 `lastTimePlayerWasSaved` 这 4 个字节不同。

## 3. 原版入口：密文 ↔ 明文

### 保存

调用链：`Player.SavePlayer(file, skipMapSave, canBeSkipped)` → 在 `IOLock` 下调用 `InternalSavePlayer`。`InternalSavePlayer` 依次做：

1. `Main.Achievements.Save()`，写入 `<SavePath>/achievements.dat`。
2. `InternalSaveMap`：如果 `Main.mapEnabled`，调用 `Main.Map.Save()` 保存当前世界的地图，异常会被吞掉。
3. 如果是 `ServerSideCharacter`，到此为止，不写文件。
4. 否则通过 `FileUtilities.ProtectedInvoke` 调用 `InternalSavePlayerFile`。

`InternalSavePlayerFile` 的步骤：

1. 目标文件已存在时，先 `Copy(path, path + ".bak")`。
2. 用 `new FileStream(path, FileMode.Create)` 打开文件。
3. 外面套一层 `CryptoStream(RijndaelManaged.CreateEncryptor(ENCRYPTION_KEY, ENCRYPTION_KEY))`。
4. 写入明文：`Write(326)`、`Metadata.Write`，然后 `Player.Serialize`。
5. 最后 `FlushFinalBlock`。

### 加载

`Player.LoadPlayer(path, cloud)`：

1. 读入全部字节。
2. 用 `RijndaelManaged` 解密，**设置 `Padding = None`**，key 和 IV 都是同一把密钥。
3. 读 `version`；≥135 时执行 `FileMetadata.Read(reader, FileType.Player)`，检查 magic 和类型；>326 时状态为 `LaterVersion`，只读名字。
4. 调用 `Player.Deserialize`。
5. 若 `lastTimePlayerWasSaved` 为 0，用文件修改时间代替。
6. 出现任何异常时，状态为 `UnknownError(2)`，名字取自文件名。

`Player.GetFileData(path, cloud)`（读取角色列表时用）：先调用 `LoadPlayer`；如果状态既不是 Ok 也不是 LaterVersion，而 `path + ".bak"` 存在，就**把 `.bak` 移动覆盖原文件**，再加载一次。

### 密钥与加密方式

- `Player.ENCRYPTION_KEY = new UnicodeEncoding().GetBytes("h3y_gUyZ")`，即 UTF-16LE，16 字节：`68 00 33 00 79 00 5f 00 67 00 55 00 79 00 5a 00`。key 与 IV 相同。
- 算法是 AES-128-CBC（RijndaelManaged 默认 128 位分组）。保存时用 PKCS7 填充，读取时不去除填充；文件长度总是 16 的倍数。
- 本目录的独立解码器对四个文件都恰好读到 PKCS7 填充处为止。

## 4. 明文字段布局（`Player.Serialize`，偏移以 v1 为例）

### 文件头与基础字段

| 偏移 | 字段 |
|---|---|
| 0 | i32 版本 326 |
| 4 | u64：`"relogic"` 7 字节，最高字节是 FileType（3 = Player） |
| 12 | u32 revision |
| 16 | u64 favorite（bit0） |
| 24 | string name（7 位变长长度前缀 + UTF-8） |
| … | u8 difficulty |
| … | i64 playTime（TimeSpan 的 ticks） |
| … | i32 hair |
| … | u8 hairDye |
| … | u8 team |
| … | u8 + u8：hideVisibleAccessory 的位（共 10 位） |
| … | u8 hideMisc |
| … | u8 skinVariant |
| 53 | i32 statLife、statLifeMax、statMana、statManaMax |
| … | 12 个 bool：extraAccessory、unlockedBiomeTorches、UsingBiomeTorches、ateArtisanBread、一个固定为 false 的占位、usedAegisCrystal、usedAegisFruit、usedArcaneCrystal、usedGalaxyPearl、usedGummyWorm、usedAmbrosia、downedDD2EventAnyDifficulty |
| … | i32 taxMoney、numberOfDeathsPVE、numberOfDeathsPVP |
| … | 7 组 RGB：头发、皮肤、眼睛、上衣、内衬、裤子、鞋 |

### 物品与银行

| 偏移 | 字段 |
|---|---|
| 114 | armor ×20，每条（i32 type、u8 prefix、bool fav） |
| 234 | dye ×10，结构同上 |
| **294** | **inventory ×58，每条 10 字节（i32 type、i32 stack、u8 prefix、bool favorited）** |
| 874 | misc ×5，每条（i32 装备、u8 前缀、i32 染料、u8 前缀） |
| 924 | bank、bank2、bank3 各 40 条（i32、i32、u8）；bank4（虚空保险库）40 条（i32、i32、u8、bool） |
| … | u8 voidVaultInfo |

- 槽号从 0 开始顺序读写，第 k 格位于 294 + 10k。
- 背包数组长 59，但只保存 0–57 号格；58 号格（鼠标上的物品）不写入。
- 读取顺序与写入顺序相同，由 `Deserialize` 逐格按 type、stack、prefix 赋值。

### 状态、出生点与尾部

| 偏移 | 字段 |
|---|---|
| 2405 | buffs ×44，每条（i32 type、i32 time）；`buffNoSave` 类 buff 写成 0,0 |
| **2757** | **出生点表**：最多 200 条，每条（i32 x、i32 y、i32 worldId、string worldName），以 x = −1 结束 |
| … | bool hbLocked |
| … | hideInfo ×13 个 bool |
| … | i32 anglerQuestsFinished |
| … | 4 个 i32：手柄十字键绑定 |
| … | builderAccStatus ×12 个 i32 |
| … | i32 bartenderQuestLog |
| 2847 | **bool dead**，为真时紧跟 i32 respawnTimer |
| … | **i64 lastTimePlayerWasSaved = DateTime.UtcNow.ToBinary()**，每次保存都会改写 |
| … | i32 golferScoreAccumulated |
| 2860 | 创造模式献祭记录：bool、i32 n，以及 n 条（string、i32） |
| … | 临时槽：一个 u8 位图（鼠标物品、创造菜单物品、向导物品、重铸物品），每个置位的槽写一条（i32、i32、u8）。这些是**全局 UI 状态**，不属于玩家对象 |
| 2866 | 每玩家创造能力：若干条（bool true、u16 id、负载），以 bool false 结束。本版实测为 id 5 bool（神模式）、id 11 bool（远距离放置）、id 14 f32 0.5（刷怪速率） |
| … | u8 superCart 位 |
| … | i32 CurrentLoadoutIndex |
| … | 3 套装备栏，每套为 Armor ×20 和 Dye ×10（每条 i32、i32、u8、bool），以及 Hide ×10 个 bool |
| … | u8 voiceVariant |
| … | f32 voicePitchOffset |
| … | 合成退款：i32 n，以及 n 条（i32、i32、u8） |
| … | 一次性对话记录：i32 n，以及 n 个 string |
| 尾部 | PKCS7 填充 |

### 版本之间的明文差异

- **v1 → v2**：只有 3、4、5 号格的 type 和 stack 字节（偏移 324、328、334、338、344、348），以及 `lastTimePlayerWasSaved`（2848–2851）。
- **v2 → v3**：在 2757 处插入一条出生点（4 + 4 + 4 + 1 + 12 = 25 字节），其后所有字段整体后移。

## 5. 同名与世界相关的副作用

- **同名**：`Main.GetPlayerPathFromName` 先清洗名字（`.` 和 `*` 变 `_`，空格变 `_`，非法字符变 `-`）。目标已存在时，依次尝试 `<名字>2.plr`、`<名字>3.plr`……，**不会覆盖**已有文件，但存档内的名字保持不变。另外，`CreateAndSave` 会对收藏文件调用 `ClearEntry`。
- **世界相关字段**：出生点表以“世界名 + worldId”共同作为键。`ChangeSpawn` 会把同一世界的已有条目移到最前面，否则在最前面插入一条，最多保留 200 条。同名但 ID 不同的世界算作不同条目。
- **保存角色时的连带写入**：
  - 会顺带保存当前世界的地图，即 `Main.Map.Save()` 写到角色文件夹下（需要 `mapEnabled`）。
  - 会保存 `achievements.dat`。
  - 会写入全局 UI 物品槽（鼠标、向导、重铸）。
  - 本宿主为专服模式，地图没有写出；`achievements.dat` 写进了 scratch 的 SavePath。
- **备份**：每次保存前把旧文件复制成 `.plr.bak`（只保留一份）。加载失败时，`GetFileData` 会**用 `.bak` 替换原文件**。

## 6. 完整性校验

**没有完整性校验。** 只检查 magic `relogic`、FileType 和版本号；AES-CBC 不带认证，文件里也没有校验和。实测（见 `work/tamper.txt`）：

1. **改明文再加密**：把 3 号格的数量从 50 改成 999，用同样的 key/IV 和 PKCS7 重新加密。原版 `LoadPlayer` 状态 OK，读到 999。
2. **翻转 1 个密文字节**（第 20 字节，位于名字所在的分组）：`LoadPlayer` 返回 UnknownError(2)，名字取自文件名。`GetFileData` 随后把 `.bak`（v1）移动覆盖原文件，`.bak` 消失，加载出的是**旧版本**，土、石、矿三叠都没有了。

## 7. 文件

全部在 `/tmp/scratchpad/plr/`：

- `samples/`：v1、v2（附 `.bak`）、v3 三个 `.plr`，以及对应的明文 `*.plain.bin`、字段解码 `*.decoded.json` 和 `SHA256SUMS`。
- `work/`：
  - 全部输出，含 `v1_samename.plr`、`plr_results.json`（原版创建、修改、重读时的字段快照）、`*.verify.txt`、`*.decode.txt`；
  - 篡改实验：`tamper.txt`、`t1_*.plr`、`t2_*.plr`。
- 脚本：
  - `run.sh`
  - `plrcase.py`：创建、修改、重读
  - `plrdecode.py`：独立解密和解析
  - `verify_plr.py`：只读的原版加载
  - `tamper.py`
  - `plrlib.py`
- 宿主：`tools/build_host.py` 新增了以下能力：
  - 对象寄存器：CALLM 可把返回值存为对象或当前玩家，可调用对象上的方法，可作为参数传入；
  - 调用静态字段对象上的方法；
  - 字符串读写；
  - 数组长度（`ARRLEN`，65）；
  - 物品前缀（`INVPREFIX`，66）；
  - 背包导出时附带前缀。
- `il/`：读过的 `Player.SavePlayer`、`InternalSavePlayer*`、`LoadPlayer`、`GetFileData`、`Serialize`、`Deserialize`、`UICharacterCreation.*` 的 IL，以及 `P.Serialize.writes.txt`（写入顺序）。

## 8. 没覆盖的部分

- 没有执行创建界面（`UICharacterCreation`）本身，所以外观随机化和 `TryAutoAssigningHair` 都没跑；物品与属性设置是按 IL 逐步重现的。
- 云存档路径没有测试。
- Journey 难度分支只读了 IL，没有生成样本。
- 角色地图文件没有采集：专服宿主没有 `Main.Map`。
