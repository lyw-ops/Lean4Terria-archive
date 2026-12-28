# 锁箱完整交互与个人存储家具拆除（原版 1.4.5.8 Classic）

**测试条件**

- 本机 1.4.5.8 `TerrariaServer.exe` 在私有 Mono 宿主里运行，游戏程序集只读。
- 世界用原版生成的 seed42 只读副本 `source/seed42_small.wld`（权限 444，sha256 `910d73d8…75652`），每个场景都另外复制一份工作副本。
- 测试角色只在本目录的 `*.save` 里新建。
- 前后核对：
  - 源世界哈希不变；
  - `~/Library/Application Support/Terraria` 里没有任何文件比上一轮报告更新；
  - Steam 安装和仓库源码没有改动。
- 前几轮的报告和原始 JSON 都原样保留：
  - `…/scratchpad/bank/`（个人存储 A/B/C）
  - `…/scratchpad/chest/`
  - `…/scratchpad/craft/`

```bash
/tmp/scratchpad/locks/run.sh
```

约 95 秒跑完。连跑两遍：35 个 JSON 中 34 个逐字节一致；`persist.json` 只有文件哈希字段不同。

## 0. 结论速览

| 项目 | 原版行为（IL 与原生帧一致） |
|---|---|
| 钥匙种类 | 金锁箱 → 金钥匙 327；暗影箱（tile 21，frameX 144–178）→ 暗影钥匙 329；生物群系箱（frameX 828–1006，样式 23–27）→ `1533 + (样式 − 23)`：丛林 1533、腐化 1534、猩红 1535、神圣 1536、冰冻 1537；tile 467 样式 13 → 沙漠钥匙 4714。其他锁样式（36/38/40）也用金钥匙 |
| 钥匙查找顺序 | `inventory[0..58]` 按格号从小到大：快捷栏 0–9 → 主包 10–49 → 钱币行 50–53 → 弹药行 54–57 → 鼠标 58（`inventory[58]` 是 `Main.mouseItem` 的镜像）；背包里没有可用钥匙，且背包里有打开的虚空袋 4131 时，才查 bank4 的 0–39 格 |
| 消耗 | 第一个可用钥匙格 stack −1，减到 0 时替换为 `new Item()`；58 号格被消耗后，`Main.mouseItem` 也跟着更新。后面的格子仍会被扫描，但箱子已解锁，`Unlock` 返回 false，所以只扣一把 |
| 暗影钥匙 | 不消耗（329 是唯一不扣的钥匙），背包里和 bank4 里都一样 |
| 世纪之花闸门 | 生物群系箱和 467 样式 13：`NPC.downedPlantBoss` 为 false 时 `Chest.Unlock` 直接返回 false，钥匙不扣、帧不变，右键没有任何反应 |
| 两次右键 | 第一次右键解锁，箱子不会打开（`chest` 仍为 −1，背包不打开）；第二次右键才打开。钥匙不对或没有钥匙时，两次都没有反应 |
| 2×2 帧变更 | `Chest.Unlock` 对 (x..x+1, y..y+1) 中类型相同的格子做 `frameX −= Δ`，frameY 不变 |
| 帧变化幅度 Δ | 金锁 36（72→36）、暗影 36（144→108）、生物群系 180（例如冰冻 972→792）、467 样式 13 是 36（468→432）、样式 36/38/40 是 36 |
| 音效（IL） | 解锁 `PlaySound(22 = SoundID.Unlock, x·16, y·16, 1)`，每格 4 个 dust 11；打开 `MenuOpen 10`；再右键关闭 `MenuClose 11`；从另一个容器切换过来 `MenuTick 12` |
| 成就事件（IL） | 金锁 `NotifyProgressionEvent(19)`；生物群系和 467 样式 13 为 20 |
| 持久化 | 解锁后的帧随 tile 分段保存，重载后 `IsLocked` 为 false，箱子内容不变；钥匙数量随 `.plr` 保存 |
| 个人存储家具拆除 | 铜镐从任一角或格开挖，3 击（第 1、16、31 帧）后整件消失，掉落物品本身；挖掉下方支撑也会整件掉落；bank 内容在玩家身上，全部保留 |

## 1. 夹具与站位

- 锁箱都是 seed42 原生生成的：
  - 金锁箱 9 个；
  - 暗影箱 10 个（地狱）；
  - 生物群系箱 4 个：丛林 5 号、腐化 6 号、神圣 7 号、冰冻 8 号（都在地牢）；
  - tile 467 样式 13：9 号（3499,457）。

  完整列表在 `work/seed42_chest_tiles.json`。
- 站位由 `find_stand.py` 自动寻找（`work/stands.json`）：两格宽、三格高的空位，脚下是实心或平台，箱子某一格在右键范围内。
- 世界里缺的两类，用原版 `WorldGen.PlaceTile(2060, 295, 21, mute, forced, −1, 样式)` 构造（内部走 `PlaceChest`，生成 `Main.chest[174]`，左上角为 (2060,294)），站位为出生点草地 x 2055、地面 296：
  - 猩红箱（样式 25，frameX 900）：seed42 是腐化世界，没有猩红箱；
  - 锁样式 36（frameX 1296）。
- 钥匙、背包格、`Main.mouseItem`、bank4 内容、`downedPlantBoss` 都是测试夹具。
- 右键全部走原生 `Player.Update → LookForTileInteractions → TileInteractionsUse`。

每个场景的流程：settle 10 帧 → 光标停在左上格 1 帧 → 右键 1 帧 → 空闲 5 帧 → 再右键 1 帧 → 空闲 5 帧。每帧记录：

- `player.chest`、`chestX/Y`；
- 箱子 2×2 的类型和帧；
- 指定钥匙格的类型和数量、鼠标物品。

结果在 `work/lock_<场景>.json`，摘要在 `work/locks_summary.json`。

## 2. 结果（22 个场景）

| 场景 | 箱子 | 夹具 | 第一次右键（t12） | 第二次右键（t18） |
|---|---|---|---|---|
| gold_hotbar | 13 金 (3242,629) | 第 2 格 327 ×1 | 解锁：72/90 → 36/54，第 2 格清空 | 打开 `chest=13`，背包打开 |
| gold_stack3_main | 13 | 第 20 格 327 ×3 | 解锁，第 20 格 3→2 | 打开 |
| gold_order_all | 13 | 第 5、20、52、56 格各 1 把，bank4 第 0 格 1 把，开启的虚空袋 | 只扣第 5 格；第 20、52、56 格和 bank4 都不动 | 打开 |
| gold_order_coin_ammo | 13 | 第 52、56 格 | 扣第 52 格，第 56 格保留 | 打开 |
| gold_ammo_only | 13 | 只有第 56 格 | 扣第 56 格 | 打开 |
| gold_voidbag | 13 | 只有 bank4 第 3 格，背包有虚空袋 4131 | 扣 bank4 第 3 格 | 打开 |
| gold_voidbag_closed | 13 | 只有 bank4 第 3 格，背包是关闭的虚空袋 5325 | 无反应（`useVoidBag` 为假） | 无反应 |
| gold_cursor | 13 | 先打开背包，钥匙放在鼠标上 | 扣第 58 格，`mouseItem` 变成空 | 打开 |
| gold_no_key | 13 | 无钥匙 | 无反应 | 无反应 |
| shadow | 62 暗影 (1051,1048) | 第 20 格 329 | 解锁：144/162 → 108/126，**钥匙保留** | 打开 |
| shadow_with_gold_key | 62 | 只有金钥匙 | 无反应 | 无反应 |
| biome_frozen_no_plantera | 8 冰冻 (3203,602) | 1537，`downedPlantBoss` 为 false | 无反应，钥匙保留 | 无反应 |
| biome_frozen_plantera | 8 | 1537，`downedPlantBoss` 为 true | 972/990 → 792/810，扣钥匙 | 打开 |
| biome_frozen_wrong_key | 8 | 丛林钥匙 1533，`downedPlantBoss` 为 true | 无反应 | 无反应 |
| biome_jungle_plantera | 5 丛林 (3237,628) | 1533 | 828 → 648 | 打开 |
| biome_corruption_plantera | 6 腐化 (3225,592) | 1534 | 864 → 684 | 打开 |
| biome_hallowed_plantera | 7 神圣 (3192,649) | 1536 | 936 → 756 | 打开 |
| desert467_no_plantera | 9（467 样式 13） | 4714 | 无反应 | 无反应 |
| desert467_plantera | 9 | 4714，`downedPlantBoss` 为 true | 467@468/486 → 432/450 | 打开 |
| crimson_built_no_plantera | 174 猩红（构造） | 1535 | 无反应 | 无反应 |
| crimson_built_plantera | 174 | 1535，`downedPlantBoss` 为 true | 900/918 → 720/738 | 打开 |
| style36_built_gold_key | 174 样式 36（构造） | 327 | 1296/1314 → 1260/1278，不需要世纪之花 | 打开 |

frameY 始终为 0（上排）和 18（下排）。

## 3. 原版分支（`il/P.TileInteractionsUse.il` IL_24af–IL_2780，`il/Chest.Unlock.il`）

**1. 换算左上角**

`x = i − (frameX/18 的奇偶)`，`y = j − frameY/18`。

**2. 未上锁时**

`Chest.IsLocked(x,y)` 为假，直接 `FindChest` → `OpenChest`。

**3. 上锁时**

按第 0 节的表选出钥匙类型，然后把 `consume = (key != 329)`。

- 在背包里找：

  ```
  for k in 0..58:
      if inventory[k].type == key && stack > 0 && Chest.Unlock(x,y):
          若 consume：stack−−（到 0 时换成 new Item()），k == 58 时 Main.mouseItem = inventory[58].Clone()
  ```

- 如果上面没有成功，且 `useVoidBag()`（背包 0–57 里有 4131）：对 `bank4.item[0..39]` 做同样的事。
- 整个分支里都没有调用 `OpenChest`，所以这一下只解锁。

**4. `Chest.Unlock(x,y)`**

- tile 21：

| 样式 | 结果 |
|---|---|
| 2（金） | Δ = 36，成就事件 19 |
| 4（暗影） | Δ = 36 |
| 23–27（生物群系） | `downedPlantBoss` 为假时返回 false；否则 Δ = 180，成就事件 20 |
| 36、38、40 | Δ = 36 |
| 37、39 及其他 | 返回 false |

- tile 467：样式 13 要求 `downedPlantBoss`，Δ = 36，成就事件 20；其余样式返回 false。
- 成功后：音效 22；对 2×2 中同类型的格子执行 `frameX −= Δ`，每格 4 个 dust（类型 11）；返回 true。

**5. 第二次右键**

`IsLocked` 已为假，走 `FindChest` 和 `OpenChest`：

| 当时状态 | 动作 | 音效 |
|---|---|---|
| `player.chest == -1` | 打开 | 10（MenuOpen） |
| 已打开的就是这个箱子 | 关闭 | 11（MenuClose） |
| 打开着别的容器 | 切换到这个箱子 | 12（MenuTick） |

`OpenChest` 同时打开背包。

**音效编号**：在宿主里读 `Terraria.ID.SoundID` 得到 MenuOpen 10、MenuClose 11、MenuTick 12、Unlock 22（`work/sound_ids.log`）。专服构建的 `SoundEngine` 不发声，所以音效顺序取自 IL，没有被录到。

## 4. 持久化（`persist.py` → `work/persist.json`）

**P1**

1. 世界副本 `P_world.wld`，金锁箱 13，背包第 20 格 327 ×3。
2. 原生帧：
   - 第一次右键：解锁，3→2；
   - 第二次右键：打开；
   - 关背包。
3. `WorldFile.SaveWorld`。
4. 用 `PlayerFileData.CreateAndSave` 把测试角色 `LockProbe` 存为 `P_player.plr`。

**P2：新进程读回**

| 检查项 | 结果 |
|---|---|
| `loadFailed` | false |
| 箱子 13 的四格 | 21@36,0 / 36,18 / 54,0 / 54,18 |
| `Chest.IsLocked(3242,629)` | false |
| `FindChest` | 13 |
| 箱子内容 | 8 件，与源文件相同（`chestcodec.py` 解码的箱子记录完全相同） |
| 角色第 20 格 | 327 ×2（原版读回与 `plrdecode.py` 一致） |

其他核对：

- 世界的 `.bak` 等于源文件；
- `verify_load.py` 和 `verify_plr.py` 都通过（`VANILLA LOAD OK` / `VANILLA PLAYER LOAD OK`）。

解锁状态只存在于 tile 分段的 frameX 里，箱子分段没有“锁”字段。

## 5. 个人存储家具拆除（`removal.py` → `work/rm_*.json`，原生帧）

**做法**

- 玩家站在 x 2057、地面 296，铜镐 3509 的触达范围为 2052…2062。
- 物件按 bank 一轮的 caseB 放在 (2060,295)；存钱罐放在工作台上。
- 夹具：对应 bank 的第 0 格放 7 木材。
- 切到铜镐（Hotbar3），按住左键，最多 150 帧。

**结果**

| 场景 | 目标格 | 命中帧 | 结果 |
|---|---|---|---|
| safe_corner_top_right | 保险箱右上 (2061,294) | t30、45、60 | 第 3 击 2×2 全部消失，掉落 346，t79 拾回 |
| forge_corner_bottom_left | 熔炉左下 (2059,295) | t30、45、60 | 3×4 全部消失，掉落 3813 |
| vault_corner_top_right | 虚空保险库右上 (2061,293) | t30、45、60 | 3×3 全部消失，掉落 4076 |
| piggy_right_cell | 存钱罐右格 (2061,294) | t50、65、80 | 2×1 消失，掉落 87，工作台保留 |
| piggy_support_bench | 存钱罐下面的工作台 (2060,295) | t50、65、80 | 工作台和存钱罐同一帧消失，掉落 87 和 36 |
| safe_support_floor | 保险箱下方的地面 (2060,296) | t30、45 | 第 2 击挖掉这格土，保险箱同一帧掉落 346 |
| vault_support_floor | 虚空保险库下方的地面 (2060,296) | t30、45 | 同上，掉落 4076 |

- 所有场景结束时，对应 bank 第 0 格仍是 7 木材：内容属于玩家，拆家具不影响。
- 世界箱则不同：它的内容在 `Main.chest` 里。本轮没有测试拆除有内容的世界箱。

## 6. 文件

| 文件 | 内容 |
|---|---|
| `locks.py` | 22 个锁箱场景 |
| `persist.py` | 保存和读回 |
| `removal.py` | 家具拆除 |
| `find_stand.py` | 自动寻找站位 |
| `probe_chesttiles.py` | 箱子类型、帧、锁 |
| `probe_place_chest.py` | 构造猩红箱和样式 36 箱的验证 |
| `probe_sound.py` | 读取 SoundID |
| `banklib.py` / `dungeon.py` / `flowlib.py` / `craftlib.py` | 沿用前几轮 |
| `chestcodec.py` / `plrdecode.py` / `verify_*.py` | 独立解码和原版加载验证 |
| `il/` | `P.TileInteractionsUse`、`Chest.Unlock` |

`work/` 下的结果：

| 类别 | 文件 |
|---|---|
| 锁箱场景 | `lock_*.json`（每帧数据）、`locks_summary.json` |
| 持久化 | `persist.json`、`P_world.wld`（+ `.bak`）、`P_player.plr` |
| 家具拆除 | `rm_*.json`、`removal_summary.json` |
| 夹具数据 | `stands.json`、`seed42_chest_tiles.json`、`seed42_chests.json` |
| 日志 | `*.log`、`*.verify.txt` |

## 7. 模拟点与未覆盖

**模拟点**

- 帧驱动和补件沿用前几轮：`BestiaryUI` 占位、`DrawInterface_26_InterfaceLogic3`、按 `DoDraw` 顺序的绘制侧。
- 锁箱场景没有 UI 悬停，不需要模拟制作界面。

**未覆盖**

- **多人模式**：`netMode=1` 时会发 `SendData(52)` 解锁消息。
- **锁住的金门**：同一函数里的另一个分支。
- **锁箱上的电线和陷阱**：`IsChestRigged`。
- **用镐挖锁箱**：原版的 `CanKillTile` 会阻止，本轮没有实测。
- **有内容的世界箱被挖**：同样没有实测。
