# 前景地块锤击：报告（原版 1.4.5.8 Classic，单机）

本轮只新增了下列文件，共享源码一律只读，未提交：

- [Lean4Terria/OriginalHammerForeground.lean](../../../Lean4Terria/OriginalHammerForeground.lean)：锤子的前景整形和墙路径交接
- [Lean4Terria/OriginalHammerForeground/Tables.lean](../../../Lean4Terria/OriginalHammerForeground/Tables.lean)：由 `native/fg_gen_tables.py` 从原版运行时导出生成
- 本目录 `.lake/original-hammer-foreground/1.4.5.8/` 下的采集、回放、对照和证据

原版采集复用了背景墙的私有宿主（拷贝到 `native/`）：每个场景单独的 `Program.SavePath`，`TMPDIR=native/home`，世界是 `native/work/fg_world.wld` 副本。Steam 安装只读（宿主里是符号链接），两次完整采集前后源世界 sha256 都是 `910d73d8…75652`，真实存档目录 `~/Library/Application Support/Terraria` 中没有新文件（`native/work/real-saves-check.txt`）。

## 1. 验收结果

| 项目 | 结果 |
|---|---|
| 逐帧对照 | 20 个原生 `Player.Update` 场景，**3824/3824 帧**一致（`hammer-results.txt`） |
| 每帧核对内容 | 盒内（2050–2065 × 285–297）每格的地块类型、半砖、斜坡、墙类型；每个非 frameImportant 活动格的 `frameNumber`（取帧变体，等于随机流上的抽样值）；每面墙的 `wallFrameX/Y/Number`；`itemAnimation`、`itemTime`、`poundRelease`；`HitTile` 槽 0–7 和 493–500 的 X、Y、damage、type、timeToLive，同样位置的 `order` 和 `bufferLocation`；新掉落物的槽位、物品、Float32 位置和速度；玩家被推移后的 `position.Y` 位和 `gfxOffY`；抽样次数（本帧原版次数 − Lean 次数必须等于最近一帧无模块抽样时的玩家基线） |
| 改坏对照 | 10 个单分支变异，9 个立即报错，1 个为已解释的等价变异（`mutation-results.txt`，见第 4 节） |
| 可重跑 | `native/run.sh` 连跑两遍，21 个输出文件的 sha256 逐个相同（`native/work/determinism.txt`） |

## 2. 原版行为（从 IL 翻译，均有采集佐证）

一帧内 `ItemCheck_UseMiningTools` 的次序（`ItemCheck` 已推进挥动；`ItemCheck_OwnerOnlyCode` 在此之前把 `toolTime` 设为递减后的 `itemTime`，所以“`toolTime` 为 0”就是现有 `Timing` 推进后 `itemTime = 0`）：

1. **解除**：挥动有效（`toolTime = 0`、`itemAnimation > 0`、左键按住），且目标格是空气或不是 `IsAHammerTarget`（`tileHammer`，或 `IsTilePoundable`：实心、314、424、442、351、470、活火块），则 `poundRelease := false`。
2. **够不着**：`IsTargetTileInItemRange` 失败就结束，**不会**重新置位 `poundRelease`。
3. **工具**：挥动有效时 `ActuallyUseMiningTool`。目标有地块时先 `HitObject(x, y, 1)`（在缓冲槽预备一条 type 1 记录），再 `TryPoundingTile`：
   - `poundRelease` 为假：直接返回，墙路径保持打开；
   - 地块不可整形：解除 `poundRelease`，墙路径打开；
   - 否则关闭墙路径，`ApplyItemTime`（23），`AddDamage(100)`（抽 1 次 `Main.rand`），`ClearMiningCacheAt`，整形，`poundRelease := false`。
4. **复位**：本帧左键没按（`releaseUseItem`）且在范围内，`poundRelease := true`。
5. **墙**：墙路径打开时 `TryFindingWallToHammer` → `TryHittingWall`（目标格有活动地块且 `poundRelease` 为真时跳过）→ `PickWall`，`itemTime := 11`。

整形规则：

- **方块**：整块和所有 `tileSolidTop` 地块走 `PoundTile`（变半砖）；半砖或斜坡走 `SlopeTile` 循环。
  - 方向 *a, b* 默认是 1, 2。右邻格实心（或右邻是斜坡 1/3）且左邻格不实心时改为 2, 1。
  - 默认循环为 `0 → a → b → a+2 → b+2 → 0`，半砖按 0 算。上方实心且下方不实心时改为 `0 → a+2 → b+2 → a → b → 0`。
  - 所以完整一圈是：整 → 半 → 四种斜坡 → 整，共 6 下。
- **平台**：
  - 半平台：`PoundTile` 变回平。
  - 平：变斜坡 *a*；斜坡 *a*：变 *b*；其余斜坡：`slope(0)` 后 `PoundTile`，变半平台。
  - *a, b* 在右上 (x+1, y−1) 或左下 (x−1, y+1) 有平台，或右实左空时为 2, 1，否则为 1, 2。
- **鼠标所在的半格不影响形状方向**（`mouse_halves` 用 6 个不同像素点得到同一循环）。它只影响目标为空时的墙搜索方向，沿用背景墙的 `TryFindingWallToHammer`。
- **拒绝整形**：`CanPoundTile` 失败时，伤害照记、时间照算、`poundRelease` 照样消耗，但形状不变（`unsupported` 场景中每下 +1 抽样）。
  - 失败的情况包括：门 10、尖刺 48/232、机关 137、花盆 380、活板门 387/388、476、484、巨石。
  - 上方是 `ForbidsSloping` 地块（箱子、祭坛、地狱熔炉、梳妆台等）也会失败。
  - `CanKillTile` 失败（上方是树干、仙人掌、棕榈或箱子类）同样失败。
- **取帧**：`SquareTileFrame(x, y, true)` 按列刷新 3×3。中心格若是活动、非 frameImportant、不是 49/80，就用 `genRand`（即 `Main.rand` 玩家流）抽 `Next(0, 3)` 作新 `frameNumber`。
  - 方块每次整形共 +2 次抽样，平台 +1 次，因为平台属于 frameImportant，不重抽。
  - 模块的抽样总在本帧玩家自身抽样**之后**：取帧变体的值等于本帧流上的最后一次抽样。
- **玩家挤占**：整形结果为整块或平台时，与该格矩形相交的玩家被放到格上：`position.Y = y·16 − height`，`gfxOffY += 原底边 − y·16`。
  - `crowd_platform`：半平台在玩家身体里，锤回平台后玩家 4694 → 4678，`gfxOffY` +16，之后每帧 −1 回落。
  - `crowd_ceiling_slope`：头顶的下斜坡锤回整块后，玩家 4694 → 4646，`gfxOffY` +48。
  - 站在斜坡上锤回整块（`crowd_push`、`crowd_slope`）时，原版物理已经把玩家放到格面上，不相交，所以不推移。
- **前景与背景的优先级**：
  - 点按时只改形状，不碰墙（`tap_with_wall`）。
  - 长按时第一下改形状。之后左键一直按住，`poundRelease` 不会复位，所以从第二次挥动起改打后面的墙（`hold_with_wall`：t15 变半砖，t38、t49 两下拆墙，掉落 93）。
  - 从范围外瞄准后直接按住，第一下就打墙（`first_press_unarmed`），因为 `poundRelease` 只在范围内松开时复位。
  - 同理，`out_of_range` 中移入范围后的第一次点按不改形状，第二次才改。
- **计时**：一次整形后 `itemTime` = 23，`itemAnimation` = 33。
  - 点按比挥动快（`fast_taps`，每 12 帧按 1 帧）时，`itemTime` 归零后的那次按下就会再改一次。所以同一次挥动里可以改两次。
  - 按住 2 帧或 33 帧都只改一次（`press_lengths`）。
- **IL 细节**：
  - `Player.ClearMiningCacheAt(x, y, type)` 的 IL 对两张缓存都传常数 `1`，忽略 `type`。所以 `PickWall` 拆墙后清掉的是目标格上预备的 type 1 地块记录。按 `type` 实现会在拆墙帧把 `order` 排错（变异 `cache-type`）。
  - `HitTile.SortSlots` 会把新的缓冲槽放到 `order[0]`，有伤害的记录从 `order[1]` 起排。

## 3. 逐场景覆盖与逐帧差异

每个场景都从第 10 帧（10 帧 settle 之后）开始比较，所有帧差异数为 0。下表列出 Lean 的事件序列，原版事件完全相同；格式为“帧号 格→形状#取帧变体”。完整逐帧日志见 `hammer-results.txt`，每行末尾的 `=` 表示该帧全部字段一致。

| 场景 | 帧 | 事件 |
|---|---|---|
| `dirt_cycle_tap` | 284/284 | t15 (2060,295)→half#1; t50 →s1#2; t85 →s2#1; t120 →s3#0; t155 →s4#1; t190 →full#2; t225 →half#1; t260 →s1#1 |
| `stone_right_neighbor` | 249/249 | half#1; s2#2; s1#1; s4#0; s3#1; full#2; half#1（右邻实心：2,1） |
| `stone_both_neighbors` | 249/249 | half#1; s1#2; s2#1; s3#0; s4#1; full#2; half#1（两侧实心：1,2） |
| `ceiling_dir` | 249/249 | (2061,291) half#1; s3#2; s4#1; s1#0; s2#1; full#2; half#1（上实下空：先下斜） |
| `preset_shapes` | 144/144 | 预设斜坡 4 →full#1 →half#2；预设半砖 →s1#1 →s2#0 |
| `platform_cycle` | 214/214 | (2060,293) s1; s2; half; full; s1; s2（#0：平台不重抽） |
| `platform_stair` | 249/249 | (2060,294) s2; s1; half; full; s2；(2061,293) s2; s1（台阶：2,1） |
| `hold_with_wall` | 94/94 | t15 →half#1；t38 锤墙 w4（52）；t49 锤墙 w0，掉落 1（木墙 93） |
| `tap_with_wall` | 144/144 | half#1; s1#2; s2#1; s3#0，墙 4 不变 |
| `fast_taps` | 76/76 | t15 half#1; t39 s1#1; t63 s2#0（每 24 帧一次，而非每次挥动一次） |
| `press_lengths` | 151/151 | t15 half#1; t57 s1#0; t99 s2#2（2 帧和 33 帧按压各改一次） |
| `first_press_unarmed` | 85/85 | t15 锤墙 w4；t26 锤墙 w0 掉落；t61 点按 →half#0 |
| `mouse_halves` | 214/214 | 与 `dirt_cycle_tap` 同一循环，鼠标像素 (0,0)、(15,15)、(1,8)、(15,1)、(8,15)、(0,15) |
| `redirect_beside_block` | 68/68 | 鼠标 (12,12) 落在内部 2×2，无事件；(3,3)：t49 锤 (2058,291) 墙（格上有土块），t60 拆，t71 转打 (2059,292) |
| `crowd_platform` | 144/144 | t15 半平台 →full，**推移** y=4678 gfx+16；随后 s1、s2；(2061,295) →full 不相交不推移 |
| `crowd_ceiling_slope` | 74/74 | t15 斜坡 4 →full#1，**推移** y=4646 gfx+48；t50 →half#2 |
| `crowd_push` | 424/424 | 脚下两格各自走完一圈，玩家被物理托起，无推移；基线随站立状态在 5/3 间变化 |
| `crowd_slope` | 354/354 | 站在两块斜坡 1 上：(2058,296) s4; s3; full; half; s2；(2057,296) s2; s3; s4; full; half |
| `unsupported` | 214/214 | 箱子下的地面 ×2、尖刺 ×2：形状不变，+1 抽样；对照格 (2062,296) half#0; s1#1 |
| `out_of_range` | 144/144 | 范围外两下无事件；移入范围后第一下未整形（未复位），第二下 t120 →half#0 |

## 4. 失败对照（`lean/mutate.py`）

每个变异只改模块里的一处（拷贝到 `lean/mutants/<名>/` 单独编译），回放同一组原版采集：

| 变异 | 改动 | 结果 | 首个差异 |
|---|---|---|---|
| `platform-direction` | 平台忽略台阶/右实左空规则 | 3649/3824 | `platform_stair` t15：Lean s1，原版 s2 |
| `block-down-cycle` | 方块不走“上实下空”循环 | 3684/3824 | `ceiling_dir` t50：Lean s1，原版 s3 |
| `half-to-full` | 半砖再锤回整块 | 2236/3824 | `ceiling_dir` t50：Lean 整块，原版 s3 |
| `foreground-always` | 去掉 `poundRelease` 门（目标优先级：前景永远先） | 3566/3824 | `first_press_unarmed` t15：Lean 改形状，原版打墙 |
| `pound-keeps-wall-open` | 整形后不关闭墙路径（目标优先级：点按也打墙） | 3594/3824 | `hold_with_wall` t15：Lean 多打了墙，抽样 4+5 ≠ 7 |
| `rearm-out-of-reach` | 范围外也复位 `poundRelease` | 3595/3824 | `first_press_unarmed` t11：`poundRelease` Lean 真，原版假 |
| `cache-type` | `ClearMiningCacheAt` 按 `type` 查找 | 3698/3824 | `first_press_unarmed` t26：`order[0]` 500 ≠ 1 |
| `no-frame-reroll` | 中心格不重抽变体 | 2146/3824 | `ceiling_dir` t15：抽样 1+5 ≠ 7 |
| `no-push` | 去掉玩家推移 | 3822/3824 | `crowd_ceiling_slope` t15：原版推移，Lean 没有 |
| `wall-skip-gate` | 去掉 `TryHittingWall` 的“目标有地块且 `poundRelease` 为真就跳过” | 3824/3824（等价变异） | 不可达：执行到这里时，`TryPoundingTile` 已经关闭墙路径，或者已经把 `poundRelease` 清掉 |

## 5. 复现命令

```bash
.lake/original-hammer-foreground/1.4.5.8/replay.sh                        # 私有编译后用已保存的采集回放（约 40 秒）
.lake/original-hammer-foreground/1.4.5.8/replay.sh --native               # 先重跑原版采集（约 2 分钟）
.lake/original-hammer-foreground/1.4.5.8/replay.sh --mutations            # 另跑失败对照（约 1.5 分钟）
```

- `lean/build.sh`：用仓库现有的 `.lake/build` oleans 建符号链接镜像，私有编译 `Tables` 和本模块，不执行仓库的 lake build。
- `native/run.sh`：依次运行 `fg_tables.py`（导出表）和 `fg_hammer.py`（20 个场景），然后检查真实存档目录、记录输出 sha256。
- 只跑单个场景：`cd native && python3 fg_hammer.py crowd_platform`，会打印逐帧摘要。

## 6. 对接时序（给正式会话）

`OriginalHammerForeground.hammer` 已经包含墙路径，用的是共享的 `HitTile`，所以它**替换** `OriginalSession.useWallItem` 里锤子分支对 `OriginalWallWork.hammer` 的调用，不是追加一次调用。

1. `State` 增加三个字段：
   - `hitTile : OriginalHammerForeground.HitTile := {}`，代替锤子用的 `wallHits`；
   - `poundRelease : Bool := false`：新玩家为假，不存档；
   - `tileFrameNumbers : OriginalHammerForeground.TileFrameNumbers := {}`。
2. 只要手持锤子，**每帧都调用**，松开左键的帧也要调用，因为第 4 步的复位发生在松开的帧，而且只在范围内。调用时机：玩家本帧移动之后（原版 `ItemCheck` 在移动之后），并在该帧玩家自身的抽样之后，因为模块的抽样是本帧最后几次。
3. 输入参数：
   - `w`：同 `useWallItem` 的 `work`；`stored`：同现有用法；
   - `body`：移动后的 `state.player.body`；`timing`：`state.itemUse`；`progress`：同现有用法；
   - `input = { held, pressed, target, mouse }`：`target` 是 `tileTarget`，`mouse` 是世界像素。没有像素时退回格子中心，与现在相同。
4. 写回：
   - `acceptWallWork r.work`。注意 `work.changed` 只列墙的变化；`r.shaped` 不为空时，同样需要采用 `r.work.terrain`，并把该格及其 3×3 邻格标记为脏，用于重绘、液体和 F5。
   - `itemUse := r.timing`、`hitTile`、`poundRelease`、`tileFrameNumbers`。
   - `r.push` 不为空时：`player.body.position.y := push.y`，如有 `gfxOffY` 就加上 `push.gfxOffY`。
5. 绘制：方块的取帧变体优先用 `tileFrameNumbers`（原版值）。没有记录的格子，桌面现在用 `(x·17 + y·31) % 3`，原版读档时则是随机的。
6. 存档：`Archive.encode` 已写半砖和斜坡（`OriginalWorld` 第 494–495 行），`frameNumber` 不存，这一点与原版相同。本轮没有做 F5 往返核对。
7. `r.unsupported` 不为空时，表示目标属于第 7 节列出的未覆盖类型。此时本帧已停止，`r.timing` 是推进后的值，地块未改。

## 7. 剩余边界

- **未覆盖的目标**：`tileHammer` 目标（祭坛 26、暗影珠/猩红之心 31、695/696）、展示人偶 470、轨道 314、机关 137、442。上下方是锁着的门时，伤害为 0，走 `KillTile(fail)` 分支。以上都通过 `unsupported` 报告。
- 424（接线盒）的 `frameX` 循环按 IL 翻译了，但没有原生场景覆盖。
- **取帧坐标**：
  - 原版的 `frameX/frameY` 每帧都记录在 `native/work/fg_*.json` 里，但回放只核对了 `frameNumber`，没有核对图集坐标。
  - 平台属于 frameImportant，整形后原版会重排它的 `frameX`（如单块平台：平 90、s1 432、s2 414；台阶 342/378）。本模块不更新 `Tile.frame`，平台的图集需要另外移植 `TileFrameImportant` 的平台分支。
- **下落方块**（沙子等）：重取帧时若会生成下落弹幕，不处理。
- **墙上附着物**：墙被拆后附着物（`FramesOnKillWall`）的支撑联动没有放进本轮夹具，沿用背景墙交接里的说明。
- **共享缓存**：
  - `hitReplace`（换块缓存）没有建模。
  - 镐的 `OriginalMining.HitCache` 与本模块的 `HitTile` 是两张表，交替用镐和锤时，记录老化不会互相影响。
- **抽样**：`KillTile(fail, effectOnly)` 的粉尘和音效在专用服务器宿主中不抽样，模块用 `effects` 计数。桌面客户端还会额外抽样，同前几轮，没有模拟。
- **玩家推移**：只处理本地玩家（原版遍历 255 个玩家）。站立在斜坡上时没有推移，这是原版物理行为；夹具只覆盖了“半平台在身体里”和“下斜坡压头”两种相交情况。
- **其他**：只采了木锤；其他锤子的参数取自 `OriginalWallWork.Tables.hammerStats`。`CanKillTile` 中传送机 235 的上方检查做了保守近似（上方有地块就拒绝）。

## 8. 文件

| 路径 | 内容 |
|---|---|
| `native/fg_hammer.py` | 20 个场景的原生采集；像素级鼠标、地块形状预设、玩家与 `HitTile` 字段 |
| `native/fg_tables.py`、`fg_gen_tables.py` | 原版表导出 → `Tables.lean` |
| `native/run.sh` | 全部原版采集，附真实存档检查和 sha256 |
| `native/il/` | `P.ItemCheck_UseMiningTools`、`P.ActuallyUseMiningTool`、`P.TryPoundingTile`、`P.IsTilePoundable`、`P.IsAHammerTarget`、`P.ClearMiningCacheAt`、`P.OwnerOnly`、`P.ItemCheck`、`P.SetItemTime`、`P.ApplyItemTime`、`P.TryHittingWall`、`P.PickWall`、`W.PoundTile`、`W.SlopeTile`、`W.CanPoundTile`、`W.CanKillTile`、`W.ForbidsSloping`、`W.SolidTile`、`W.IsLockedDoor`、`W.TileFrame`、`W.TileFrameCosmetic`、`W.SquareTileFrame`、`F.SelfFrame8Way`、`H.*`（HitTile）、`HO.*`（HitTileObject） |
| `native/work/fg_*.json` | 原版逐帧采集（20 个）和 `fg_tables.json` |
| `lean/HammerReplay.lean`、`lean/build.sh`、`lean/mutate.py` | 回放、私有构建、失败对照 |
| `hammer-results.txt`、`mutation-results.txt`、`native/work/determinism.txt`、`native/work/real-saves-check.txt` | 结果 |
| `SHA256SUMS` | 以上证据的哈希 |
