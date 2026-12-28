# Seed 42 完整世界的黄昏和黎明回归

用 Terraria 1.4.5.8 的 Classic seed 42 小世界。两份存档保留同一世界 ID、全部地形和保存的 NPC。玩家以默认装备从世界出生点 `(33630, 4870)` 出现，此后每帧无输入。老人在槽 0，向导 Levi 在槽 1。

| 轨迹 | 独立存档 | 原版对照 | 观察结果 |
| --- | --- | --- | --- |
| 黄昏及入夜 | [seed42.wld](dusk-y83gc67k/seed42.wld) | [380 帧](dusk-y83gc67k/native.json) | 从白天 53,968 起跑。第 33 帧 NPC 阶段仍在白天 54,000，随后时钟切到夜间 0。老人第 36 帧在 `(3519, 201)` 站稳。向导自然回到 `(2102, 307)`，结束闲聊后第 366–380 帧站立待机。 |
| 黎明 | [seed42.wld](dawn-hiqbuldc/seed42.wld) | [120 帧](dawn-hiqbuldc/native.json) | 从夜间 32,368 起跑。两名居民第 18–33 帧均在各自的落脚格站立待机。第 33 帧 NPC 阶段仍在夜间 32,400，随后变为白天 0，月相由 0 变 1。第 34 帧两人的待机计时分别由 344、206 减至 343、205。 |

站稳条件来自该帧原版 AI 对当前位置和落脚格的比较，以及 NPC 阶段结束后 `ai[0] = 0`、速度为零和 `sitting = false`。原版老人的保存住所坐标仍为 `(3519, 200)`，脚下的落脚格为 `(3519, 201)`。两条自然轨迹均无坐姿。真正坐下和离座可用[独立有椅子轨迹](../REPORT.md)补测。

黄昏的 NPC 阶段共 3,217 个原始随机样本，黎明 1,538 个。第 33 帧 `UpdateTime` 分别消耗 13 和 2 个样本。黄昏第 148 帧自然生成兔子，进入槽 2。两组均核对槽 10 至 199 的活动标记，始终为空。第二次黄昏的 `seed42.wld`、`native.json` 和 `result.bin` 与第一次逐字节一致。[校验日志](verify.log)

## 从相同存档启动 Lean

直接将表中的两份 `seed42.wld` 传给 `OriginalWorld.decodeArchive`。调用 `OriginalSession.startArchive archive (UnifiedRandom.seed 20261117)`，读取箱子和告示牌。此夹具省略 `windGuidHash`，与原版探针只运行普通开场的相位一致。每帧调用 `state.step {} 0 false none`。用于原版加载的随机流种子是 20,261,117，各命名游戏相位仍从世界种子 42 初始化。原版加载后 `_gameUpdateCount` 为 65,536，每帧用 `65,536 + tick`，第一帧为 65,537。Lean 的相对帧号从 1 开始读取，每帧使用 `clockBefore` 作为 NPC 进入相位的时钟，`clockAfter` 则对应本帧 `UpdateTime` 结束后的值。

可以从仓库根目录编译私有回放。它读取现有 Lake 产物，并把回放构建放在夹具下的唯一子目录。需要验证更新后的生产代码时，先让根线程构建其共享 Lake 产物，再重新构建私有回放。

```sh
fixture="$PWD/.lake/original-forest-resident-night/world"
replay="$(bash "$fixture/build-replay.sh")"
"$replay" "$fixture/dusk-y83gc67k/seed42.wld" "$fixture/dusk-y83gc67k/native.json"
"$replay" "$fixture/dawn-hiqbuldc/seed42.wld" "$fixture/dawn-hiqbuldc/native.json"
```

实际核对了两份 Lean 读档的时钟、玩家和居民初始状态、初始 `UpdateNPCs` 表，以及 `OriginalForestClock.advance` 推进的全部 500 个时钟步。加 `--step` 检查生产会话的时钟、居民位置和速度以及 NPC 随机表。使用 19:36 构建的生产代码，黄昏走到第 33 帧的 `UpdateTime.phaseTransition`，黎明第 1 帧遇到 `SpawnNPC` 的 `unsupported "night"`。这两个生产结果留在相应目录，作为接线前的基线。[黄昏回放日志](dusk-y83gc67k/lean-replay.log) · [黎明回放日志](dawn-hiqbuldc/lean-replay.log)

## 采集和覆盖范围

- 唯一的时间预置在私有存档头，覆盖 `time` 的 8 字节（偏移 357）和 `dayTime` 的 1 字节（偏移 365）。启动后由原版加载保存时钟，再由 `Main.UpdateWorld_Time` 连续推进。座椅、家坐标、玩家出生点、居民位置及镜头参数沿用原版加载结果。
- 沿用已验证的开场顺序。设桌面液体加载参数，读世界，执行 `Player.Spawn` 和群系扫描。每帧推进槽保护、玩家、自然生成、全部 NPC、投射物、时钟，最后扫描场景。外层天气、世界事件的其他相位、完整绘制和镜头跟随在本夹具范围之外。保留原版用于 NPC 的 `sWidth × sHeight = 1920 × 1200`，无窗口宿主实际的 `Main.screenPosition = (0, 0)`、`screenWidth × screenHeight = 1152 × 864`。
- `residentsBefore` 和 `residents` 是 NPC 阶段进入和退出采样。浮点坐标、速度、AI 计时、动画字段保留原始位。另存坐姿、实际落脚格判定参数、各槽原始抽取归属和有界抽取、各帧的 `npc.index` 和 56 项 `npc.rng`，以及玩家、SpawnNPC、投射物和时钟的随机表。原版只在私有宿主中加入观测标记，并沿用开场探针对无窗口 `CombatText` 文字尺寸的零值替代。
- 运行时使用宿主、程序集及动态库的私有物理副本，原版可执行文件和种子源只供复制及哈希。沙盒把宿主写入限制在本次运行目录和 `/dev/null`，禁止读取 Steam、默认 Terraria 用户目录和 `Documents/My Games`。保存目录、HOME 和临时目录均指向本次运行。Steam 两个可执行文件及种子源的运行前后 SHA-256 相同。每次运行的 `input-integrity.json` 保存记录。

```sh
python3 -B -I "$fixture/capture_opening.py" --phase dusk
python3 -B -I "$fixture/capture_opening.py" --phase dawn
python3 -B -I "$fixture/verify.py" \
  "$fixture/dusk-y83gc67k" "$fixture/dawn-hiqbuldc" "$fixture/dusk-od6kxzky"
```

采集命令会打印新目录。要对比一轮新采集，把校验命令中的目录替换为两次黄昏和一次黎明的对应运行路径。
