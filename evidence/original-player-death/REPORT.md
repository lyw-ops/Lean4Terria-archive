# Terraria 1.4.5.8 Classic 接触致死

种子 42 的无钱绿史莱姆用例中，玩家阶段共 20 次 `Main.rand` 抽取。多出的 12 次精确分成 `KillMe` 写头、身、腿速度的 6 次和 `DropTombstone` 的 6 次。前者依次抽三次纵速，再抽三次横速，仍在无窗口原版宿主内发生。墓碑 6 次来自横向初始扰动、两次重抽、普通款式、横向击退分量及纵速。横向扰动绝对值小于 2 时反复叠加重抽，12 是这个用例的结果。款式采用死亡前的随身钱币总额，大于 100,000 铜币才再次抽金墓碑款式。普通钱币掉出在身体速度之后、墓碑之前，每个实际掉出的栈抽两次。

21 组触碰样本覆盖正反朝向、起始速度、普通零散钱币、10 金币边界和多种种子。首帧依次包含开局 manaHeat、绿史莱姆接触伤害与伤害飘字、致死处理、碎砖检查与 ItemCheck。左右镜像样本的墓碑速度随伤害方向而变，改变角色朝向或初速度保留同侧的墓碑速度。证据为无窗口 1.4.5.8 原版逻辑加随机调用栈诊断。

## 视口与英语语言表

原版宿主用 `netMode=0` 跑本地玩家，保留宿主的 `dedServ=true` 初始化，将视口设为 1280 × 720 并把角色放在中央。设置 `gameMenu=false`、`gamePaused=false`、`maxDustToDraw=6000`，初始检查的前 110 个尘粒槽为空。通过 `LanguageManager.SetLanguage(int)` 从另一语言切回英语，确保真正加载英语语言表，`DeathTextGeneric` 有 77 项。使用 Steam macOS 客户端的原始程序集交叉检查，`Dust.NewDust`、`KillMe_DustExplosion`、`CreateDeathMessage` 和 `RandomFromCategory` 的 IL 与探针相同。音频设备与高占用尘池留待独立对照。

种子 42 无钱、同侧触碰在视口内共抽 621 次。6 次身体速度之后，100 个新建尘粒均为 type 5，合计 600 次。每次依序抽坐标 X/Y、速度 X/Y、贴图取帧与缩放。死亡文案类别接着抽 1 次，墓碑再抽 6 次。墓碑为投射物 201，速度 Float32 `(0xc0933333, 0xc04ccccd)`，约 `(-4.6, -3.2)`。首个投射物更新生成 style 1，拆除回收 1173。原版存入牌子的完整字符串如下。

```text
Death Probe was eaten from the bottom up by Green Slime.
November 17, 2026
```

同一英语环境与菜单设置只把视口原点移到 `(0,0)`，死亡现场在视口外时抽 22 次。血尘抽取为 0，文案仍抽 1 次，墓碑因横向扰动重抽用 7 次。墓碑为 203，速度约 `(-4.3, -2.4)`，文案首行是 `Death Probe got snapped in half by Green Slime.`。另存有 `gameMenu=true` 的英语原版对照，同为 22 次。较早的未加载语言表样本得到 `DeathSource.NPC\n2026年11月17日`，保留为无语言表的对照。

视口内携带 11 金币的用例共抽 623 次，100 次血尘分配与文案先发生，随后掉 6 金币并抽 2 次，再抽 6 次创建投射物 529。速度 Float32 `(0x3dccccc0, 0xc0800000)`，约 `(0.1, -4.0)`。落款与视口内无钱样本相同。首个投射物更新生成 style 8，拆除回收 3231。

## 碰撞、四格与铭文

AI 17 先更新速度、旋转，再尝试从当前坐标放置。原版平地用例含 64 像素高空的普通墓碑和金墓碑，分别于第 45 和第 40 次投射物更新放置。普通墓碑撞墙样本在第 4 次更新把横速乘以 `-0.75` 并用反弹后速度移动，第 45 次更新放置。金墓碑单格支撑样本在第 43 和第 86 次更新向上反弹，纵速乘以 `-0.7`，100 次更新内一直飞行。逐帧按 Float32 位比较坐标、速度、旋转，并核对方向、剩余时间和 active。普通与金色共 11 个款式均核对 85 号墓碑的四个地块、相应的帧，以及原版拆除返还的物品。

`KillMe` 在金币掉落之前解析 `GetDeathText(player.name)`，`DropTombstone` 创建投射物后取 `DateTime.Now`，英语用 `MMMM d, yyy`，其他语言用 `D`。随后写入 `deathText.ToString() + "\n" + date` 到 `projectile.miscText`，字符串恰好在日期末尾结束。落成四格后，`Sign.ReadSign(x, y, true)` 分配或读取牌子槽，将坐标归到左上角，再用 `Sign.TextSign(index, miscText)` 写入完整铭文，然后结束投射物。可见英语用例存入牌子的坐标为 `(2057,294)`。世界 `SaveSigns` 写 Int16 数量、BinaryWriter 长度前缀字符串、Int32 X、Int32 Y。没有额外的换行符或 NUL 终止符。原版证据见 `DropTombstone.il`、`Projectile.GraveAI.il`、`Sign.ReadSign.il`、`Sign.TextSign.il`、`WorldFile.SaveSigns.il` 和 `WorldFile.LoadSigns.il`。

生产调用可用 `corpseVelocities`、`consumeBloodDustAllocations`、`deathTextIndex`、`dropClassicCoins`、`gravestoneInscription`、`throwGravestone` 和 `Gravestone.step`。把已本地化的文案和日期组装后挂在投射物上。每帧将地形传入 `step`，若结果含 placement，按 `placement.frames` 写四格，`(placement.x, placement.y)` 写 `placement.inscription`。当帧的投射物运动已包含在结果中。逐帧证据限定于单机 Classic 的干燥普通世界，草株/可替换物、液体、特殊种子与多人同步留待后续场景。

从仓库根目录重新捕获：

```sh
.lake/original-player-death/replay.sh --native
.lake/original-player-death/replay.sh
```

第一条重采原版并用 Lean 对照。第二条直接重放上一次保存的原版样本。当前 `replay.log` 通过 21 组基础死亡场景、19 条投射物轨迹及 245 次逐帧更新，其中 18 条放置后实际拆除。原版无窗口宿主资源放在已有的 `.lake/original-starter-melee/1.4.5.8/native` 夹具，原版执行文件的随机堆栈探针副本与全部输出放在本目录。
