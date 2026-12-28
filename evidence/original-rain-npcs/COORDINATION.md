# OriginalRainNpcs — 交接给 Root（G02，主会话 A 申请）

## 交付（证据见 RELEASE.json）

**正式源**：`Lean4Terria/OriginalRainNpcs.lean`，sha256 1cc68ab0…。RELEASE.json 用 b13 绑定它的 olean、C、对象文件和整个导入闭包。

**接口**：
- `birth`、`update`（雨中僵尸、飞鱼、雨伞史莱姆）；
- 受击 `toCombatNpc` / `applyHit`；
- `hitEffects`：尘 + 碎片 309–314；
- `dropLoot`：规则、钱币、补给；
- `contact`。

详细说明见 INTERFACE.md。

**证据**：
- 正式语料：`mono-arm64-m2turv9v` 与 `mono-x86_64-tcc7vjok`，逐字节相同（c45ce98f…）。
- b13 回放：
  - 14 个逐帧用例共 2705 帧，含 13 次受击；
  - 213 次受击，其中 203 次死亡，8768 个尘、728 个碎片、630 件掉落；
  - 6 次接触；
  - 自然出生 9019 帧，24 次出生；12 个雨天 NPC 出生后共 2880 次更新。
  
  全部逐位一致。
- 负控 r1：26/26 检出。

## 给主会话 A / Root 的集成要点

1. **出生入口。** 选型由已发布的 `OriginalSurfaceNightSpawn`（夜，223/−54/−55）和 `OriginalForestSpawn`（昼，224/225）给出，接着调用 `OriginalRainNpcs.birth grid netId x y`。槽位由调用端分配，不消耗随机数。

2. **雨夜集成缺口（请修 OriginalForest*，本叶没有改动它）。** `OriginalForestSpawn.surfaceNightBranch` 把 `Main.raining` 同时放进 `Context.raining` 和 `offFlags`，雨夜因此一律停在 `Spawner::SpawnAnNPC: raining is set`。

   正确的组合是：
   - `offFlags` 中去掉 `raining`，与 underground 分支的 filter 做法相同；
   - `raining` 只经 `Context.raining` 传入。
   
   回放驱动 `ReplayRainNpcs.lean` 的 `resumeRainyNight` 就是这样做的，15 次雨夜选型与原版逐位一致。可以直接照抄到 ForestSpawn。

3. **每帧调用。** `update world players rng npc` 用 `UpdateNPCs` 流，返回的 `Step` 字段：
   - `nearby`：调用端累加到 `Player.nearbyActiveNPCs`；
   - `groan`：僵尸呻吟，只是请求，由声音拥有者播放。

   湿的 NPC、僵尸前方有门：会抛边界。

4. **受击顺序。** `strikeNpc` → `applyHit` → `hitEffects` → 生命 ≤ 0 时 `dropLoot`，然后把 `active` 置为假。都在同一条流上（本地玩家近战用 `UpdatePlayers`）。
   - 尘池用调用端的共享池；
   - 碎片槽位由调用端提供 `goreOccupied`；
   - 掉落只支持幸运值为 0，否则抛出。

## 给后续 ZombieVariants 会话的线索（Root 已改派）

- **自然出生语料里已有僵尸变体**：在 `mono-arm64-m2turv9v` 的 `extras.natural[0]` 中，出现了 −39、191、590、186、189、194、−37、−28 等（雨夜，1400×600 草地世界）。
- **HitEffect**：僵尸族块（IL_17e…）同时覆盖 3、52、53、536、104、109、331、332、132、161、162、186–189、200、223 等。186 活着被打时有 `Next(5)` 的碎片 242；187 有额外的彩尘。死亡碎片按类型链排列（IL_18…）。
- **探针坑**（详见 FAILURES.md）：
  - 必须同时调用 `Initialize_TileAndNPCData2`，否则草皮不是实心的；
  - 每个场景要清 `NPC.spawnSlotProtected`、`BannerSystem.killCount`、`NPC.noSpawnCycle`；
  - 自然世界要足够宽，避开海洋，且 `worldSurface` 必须大于地面行；
  - 跟踪出生时要重置 `player.nearbyActiveNPCs`。

## 遵守的规则

- 只写了新文件 `Lean4Terria/OriginalRainNpcs.lean` 和本目录，没有改其他正式源、lakefile、Tests、native。
- 没有用共享 Lake，没有执行任何 git 操作。
- 私有副本都用 `cp -c -p` 克隆。每次采集前后核对安装二进制和真实存档的哈希，均未变化。
- 没有删除任何文件。唯一的例外：`.lake` 符号链接被改名为 `.lake 2` 期间，我的构建脚本误在原位置建出一个**空**目录树，我用 `rmdir` 撤销了这几层空目录（0 个文件），之后脚本只使用 `.lake.nosync` 真实路径。
