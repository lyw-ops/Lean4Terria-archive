# Terraria 1.4.5.8 Classic 森林夜间刷怪

[OriginalForestNightSpawn](../../Lean4Terria/OriginalForestNightSpawn.lean) 实现原版普通地表的非友好选型，保留输出顺序、出生偏移和调用者的 `SpawnNPC` 随机流。模块只依赖 `Init`，可直接传入已有的 `OriginalForestSpawn.nextN`。

## 原版证据

| 连续采集 | 世界种子 / 月相 | 起始夜间时刻 | 普通夜间选型 |
| --- | --- | ---: | --- |
| [满月](full-moon-ubwpabc8/native.json) | 42 / 0 | 753 | 第 681 帧 `TwiggyZombie` 189，第 1,109 帧 `BaldZombie` 132 |
| [新月](new-moon-pq1_bpel/native.json) | 43 / 4 | 16,000 | 第 76 帧小型 `BaldZombie` −28，第 1,880 帧在水格依次生成 −41 和 193，分别占槽 3、6 |
| [后半夜](late-night-kve_wso2/native.json) | 49 / 0 | 27,200 | 第 1,111 帧僵尸 186 |
| [入夜](early-night-lddjrfv_/native.json) | 61 / 4 | 0 | 第 750 帧恶魔眼 194，第 1,811 帧恶魔眼 2 |

四条连续轨迹各运行 2,200 帧，从各自世界种子初始化命名随机流。均使用同一份 seed 42 的实际地形、住民、出生点和读档程序。场景只在私有世界头预置种子字符串、夜间时刻和月相，玩家无输入。相位依次调用槽保护、玩家更新、生成、NPC、投射物、时间及场景扫描。满月复采的世界、原版 JSON 和二进制读回逐字节一致。[连续复采](full-moon-eg_3rzui/native.json)

另有四组独立种子扫测。在同一片自然地形调用原版 `NPC.SpawnNPC`，每次用预选种子进入原版选址，保留保存居民。控制变量为镇民数、附近活动数、100 或 120 基础生命。每次清除新生对象后，调用两次原生槽保护倒计时。专门的萤火虫组把两项分母设为 1，实测四个方向的出生偏移。[满月扫测](sweep-full-moon-19qbp7n8/native.json) · [新月扫测](sweep-new-moon-kjyhats7/native.json) · [120 HP](sweep-new-moon-5q_yy5h4/native.json) · [萤火虫组](sweep-full-moon-y4vx3dsx/native.json)

Lean 对照了 **9,748 次生成相位、94,519 次有界抽取、862 次僵尸设置、719 次普通夜间地表选型，以及 23 个前置内陆水生成结果**。719 次选型中，662 次在干地，57 次在水格，共生成 855 个 NPC。覆盖 22 个普通 Classic 僵尸 netID、12 个恶魔眼 netID 和普通萤火虫。生成阶段的完整 RNG 游标及 56 项表一致。另用原版读回地形从共享 `OriginalForestSpawn.attempt` 重跑了 105 次整次拒绝，涵盖附近 NPC 上限、概率、找不到地格和落点在屏幕内。[回放日志](results.log)

## 生产接入位置

1. 把 `SpawnAnNPC` 入口当前丢弃的 `Next(7)` 换成一次 `getZombieSettings nextN (statLifeMax ≤ 100)` 并保留结果。原版读基础 `statLifeMax`。普通单机 100 HP 和 120 HP 时，`TorchZombie` 590 的分母分别为 5 和 12。普通单机传活跃玩家数 1 即可，采样宿主的帧级计数为 0，两者在这里整数除以 2 同样为 0。[设置 IL](il/Spawner.GetZombieSettings.il)
2. `IL_4635` 是霜月前置判断的一部分。普通干燥夜间继续经过共享前置逻辑，保留仙灵、地下侏儒的抽取。地表夜间在 `IL_98c6` 转至 `IL_aa39`。在现有地表判断和外侧世界检查之后、白天生物分支之前调用 `choose nextN surface settings`。传本帧月相、地面类型、`TooWindyForButterflies` 和 `fireFlyChance / fireFlyMultiple`。此次范围为普通森林、无事件、无特殊群系、零幸运。夜间活树侏儒、雪和冰地面、血月及节日分支仍有各自的入口。[选型 IL](il/Spawner.SpawnAnNPC.il)
3. `choose` 的返回顺序对应原版 `Spawner.SpawnNPC` 调用顺序。出生坐标为 `(x * 16 + 8 + xOffset, y * 16 + yOffset)`，随后用共享 NPC 槽表分配。恶魔眼先判断 `Next(6)`，失败后只在新月补一次 `Next(2)`。小型恶魔眼 −38 至 −42 命中时，原版同位置额外生成基础变体 190 至 194。僵尸分支在普通夜晚也消耗两次 `Next(300)`。时刻和地表限制在前置分支处理，`IL_aa39` 内的选型不读取夜间时刻。[分配 IL](il/Spawner.SpawnNPC.il) · [幸运判断](il/Luck.RollOnlyBadLuck.il)
4. 内陆水可在现有海洋、洞穴深水及丛林水检查后调用 `chooseInlandWater`，对应 `IL_1f20–IL_2455`，将调用者现有的 `Next(4)` 交给该函数。非友好且低于地表时先有 `Next(3)`，命中可生 63。内陆水路径的概率未命中时会继续选择，水格可以进入普通夜间地表选型。更深处水域、友好分支的后续水生物及世界外围由各自分支处理。[选型 IL](il/Spawner.SpawnAnNPC.il)

## 交接到 NPC 更新

[新生对象索引](newborns.json) 以 netID 索引原版出生记录，带原版 NPCID 常量名、槽号、调用坐标，以及 `UpdateNPCs` 前的类型、宽高、位置、速度、生命、防御、伤害、目标、初始 AI 和碰撞标记。普通僵尸为 AI style 3，恶魔眼为 2，萤火虫为 64。小型僵尸使用浮点宽度一半计算新生坐标，宽度为 15 时可落在半像素。所测夜间地表分配没有额外消耗该流。敌怪移动、开门、目标追踪、战斗、动画及槽满的分配策略需要各自对照。

## 复跑及保护范围

从仓库根目录执行。可把新生成的 `native.json` 作为回放脚本的参数。省略参数时读取 [采样路径](cases.txt)。

```sh
fixture="$PWD/.lake/original-forest-night-spawn"
bash "$fixture/replay.sh"
python3 -B -I "$fixture/capture.py" full-moon
python3 -B -I "$fixture/capture.py" new-moon
python3 -B -I "$fixture/capture.py" late-night
python3 -B -I "$fixture/capture.py" early-night
python3 -B -I "$fixture/sweep.py" full-moon --samples 400
python3 -B -I "$fixture/sweep.py" new-moon --samples 400
python3 -B -I "$fixture/sweep.py" new-moon --samples 120 --life-max 120
python3 -B -I "$fixture/sweep.py" full-moon --samples 16 --fireflies
```

沿用 desktop-load 的 Mono 启动和相位顺序。宿主、程序集、动态库和世界为私有物理副本。探针只在副本写入观测和无窗口所需的 `CombatText` 尺寸替代。沙盒禁止宿主读取 Steam 与用户存档目录，写入限于当前私有运行目录及 `/dev/null`。两份 Steam 可执行文件和世界源的前后 SHA-256 一致。宿主未启动窗口。[校验记录](full-moon-ubwpabc8/input-integrity.json)
