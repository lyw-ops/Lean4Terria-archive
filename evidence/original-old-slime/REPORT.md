# 1.4.5.8 Old Shaking Chest 专项

`OriginalOldSlime`已从固定版本原版逐段转译干地、未解锁的NPC685移动/恢复/碰撞/消失，现补齐普通本体的`npcSprite`与10项trail缓存。核心证据为3941次从声明出生位置和种子独立推进的连续更新，另有真实自然出生后104次actor连续状态验证；新增1352组原版绘制姿态和720帧独立Update→Draw验证。AI与绘制各10个错误实现均成功编译后被原版数据拒绝。[模块](../../Lean4Terria/OriginalOldSlime.lean) · [集成接口与世界字段](INTERFACE.md)

NPC685是BoundTownSlimeOld，解锁后679才是长者史莱姆。它的AI虽然进入AI_001_Slimes，但不能用NPC71地牢史莱姆代替：没有71每刻额外ai0+=3；每次跳跃在设置vx/vy之后再vx*=0.2、vy*=0.5，然后Next(2)，结果0时反向。FindFrame的type685 switch走默认尾段，aiStyle1不更新动画计数。原版NPC.NewNPC默认30×28、life250、defense10、damage0、KB0.3、friendly=true、townNPC=false、rarity2、scale1；npcSlots仍为1。此处以本机桌面1.4.5.8 CIL和实际调用为依据。[AI](il/NPC.AI_001_Slimes.il) · [Defaults](il/NPC.SetDefaults.il) · [FindFrame](il/NPC.FindFrame.il)

## 独立连续原版对照

[capture.py](capture.py)只设置初始输入、地形、玩家、种子和明确的玩家离场输入，随后执行原版真实NPC阶段；原版AI未替换。每个场景先实际NewNPC685，再seed；Lean同样从锚点与seed独立起步，只把原版before/after作为断言，没有逐刻喂回NPC输出或随机表。[原版数据](controlled-awfzi6a2/native.json) · [Replay](Replay.lean) · [最新通过日志](replay-all.log)

| 场景 | 实际NPC更新 |
| --- | ---: |
| 地下目标在右 / 左 | 720 / 720 |
| 地表白天 / 夜晚 | 480 / 480 |
| 半砖、坡面、台阶与墙 | 720 |
| 初始220生命的恢复 | 720 |
| 玩家第100刻后离场 | 101 |
| 总计 | 3941 |

共4940个NPC阶段；离场后999阶段无活跃NPC，不能计作NPC更新。41次跳跃、21次跳后改变方向、3次恢复生命。逐Float32位比较坐标/速度、oldPosition/oldVelocity、目标/方向、碰撞、AI四槽、生命、TTL/active、gfx/scale/rotation、动画字段与friendlyRegen/immune255。每次核对入口、AI后、碰撞前后及最终的完整56项Main.rand表和cursor；自己的NPC和RNG连续携带。这组早期采集未记录oldPos，缓存另由下节720帧动态核对。

## 新增：普通本体绘制与连续缓存

[draw_capture.py](draw_capture.py)执行同版桌面原版的整个`Main.DrawNPCDirect`，在其SpriteBatch.Draw调用处记录原始参数。原方法的分支、SetFrameSize、GetAlpha和全部几何运算保留；GPU绘制不执行，LoadNPC资源加载跳过并提供本机XNB核实过的32×28尺寸对象。Lighting.GetColor替换为明确的fixture输入颜色，不把光照传播当作已验证。[观察器](DrawPatch.cs) · [采集输入与宿主](DrawProbe.cs)

[最终原版数据](drawing-all-d0kbc4v_/native.json)包含1352组独立姿态，逐位比较source、position、origin、RGBA、rotation、Vector2 scale、effects和depth。覆盖两种spriteDirection、刻意不同的movement direction、三种gfxOffY、三种基础scale、三种基础rotation、alpha0/64/175/255、三种灯光、正负相机位置、初始oldPos9零哨兵、六种delta、落地/上升/下降，以及地面2/14像素对齐边界。1352组中有370组落地且带历史，124组delta长度>20、62组>30，包含Remap饱和范围；另740组在空中带历史，验证不会误用摇摆分支。

独立连续部分在原版合成干地世界实际NewNPC685，声明锚点2200/3200、种子1212、左右固定玩家，各360刻。Lean从相同初始输入携带自己的NPC、10项oldPos/oldRot和完整56表RNG，不逐刻输入原版NPC输出；每刻比较更新前后动态状态、完整trail以及随机表/游标，再把自己的结果交npcSprite核对真实DrawNPCDirect参数。共720帧，绘制前后原版完整RNG也相同。[DrawReplay](DrawReplay.lean) · [通过日志](draw-final-replay.log)

TrailingMode[685]实测为7，TrailCacheLength10。缓存每次NPC更新都移位，位于FindFrame后、CheckActive前，位置加入原版netOffset；当前单人netOffset0。绘制读取oldPos9，在落地时产生非均匀缩放和旋转。最初对负屏幕坐标的假设被动态记录拒绝：原版`Utils.Floor(Vector2)`用conv.i4向零截断，而非数学floor。已按[真实CIL](il/Utils.Floor.il)修正，正负相机与边界用例通过，后续编译负控能重新检出这个错误。

[10个绘制变异体](draw-mutation-results.json)均成功编译后被同一原版数据拒绝：不更新trail、用oldPos0、压成均匀scale、空中也摇摆、数学floor、漏左侧对齐、用movement direction翻转、忽略alpha、忽略gfxOffY、漏摇摆rotation。[脚本](draw_mutations.py) · [日志](draw-mutations.log)。新模块重新通过3941次原更新、104次自然actor回放和原10个AI负对照：[回归](post-drawing-regression.log) · [AI负控](post-drawing-ai-mutations.log)。

`NpcSprite`接口及二维scale/原点转接说明见[INTERFACE](INTERFACE.md)。没有GUI、像素截图或新包；非零netOffset、shimmer透明、图鉴/肖像及场景照明传播不在此动态范围。

## 自然出生合同验证

[session_capture.py](session_capture.py)在根线程已保存的平地地牢门世界上重新运行原版180刻，保留Player、自然SpawnNPCs、NPC、Projectile、Time等阶段，未屏蔽自然刷怪。出生记录为38刻NPC123、77刻685(slot3，anchor54136/10144)、97刻70、100刻net-14。[新原版捕获](session-3310-600-v24xh0z1/native.json)

[NaturalReplay](NaturalReplay.lean)从77刻实际出生锚点建立Lean状态并连续携带到180刻，共104次685更新全部通过。**这里每个槽入口的RNG由原版caller提供**，因为其他槽也抽取；每次685的完整出口RNG和AI后RNG严格匹配。没有从原版before恢复NPC状态，但这不是四流独立的整个180刻Session验证。捕获的局部685地形无后续更改；远处门打开不影响其路线。敌怪接触、自然解锁与679不在此轨迹。[通过日志](natural-replay.log)

根线程此前正式76刻已验证成功开门；原180刻在77遇685。此次交付提供685独立actor及绘制算法，本专项不改生产共享接线；根线程已开始自行接入，整会话进展以其最新生产日志为准。后续97刻70应作为独立NPC处理，不能因为685专项通过就宣称180刻整会话已通过。

## 世界字段与生成条件

原版生成分支明确需要`NPC.unlockedSlimeOldSpawn=false`，并且该标记在RollLuck20之后检查。提供`eligibleAfterRoll`，不取代caller的Luck逻辑。自然77刻证明一个实际成功生成场景；其余拒绝门槛本专项依据固定CIL，未虚称做了全部拒绝条件的原版动态矩阵。[接口详解](INTERFACE.md)

另调用真实SaveWorld分别保存false/true，再各用全新原版进程加载，字段均读回相同值。独立Python头解析与实际文件字节一致，定位为当前解析器town块index18。这不是可全局硬编码的绝对offset。[采集与读取](world_flag_capture.py) · [结果](world-flag-results.json) · [SaveWorldFlags](il/WorldFile.SaveWorldFlags.il) · [LoadWorldFlags](il/WorldFile.LoadWorldFlags.il)

## 编译负对照

[10个变异体](mutations.py)都先独立成功编译，再运行同一真实连续记录：[结果](mutation-results.json)、[日志](mutations.log)。

- 漏跳跃RNG、漏水平/垂直倍率、颠倒随机反向条件：均在首跳第50刻检出。
- 误加NPC71的ai0+=3：第2刻；误用普通史莱姆动画：第1刻。
- 恢复改+6：受伤场景第1刻；`>180`改`>=180`：第180刻。
- 省CheckActive：第1刻TTL；误标hostile：第1刻friendly分类。

没有把编译失败当作语义检出。[replay.sh](replay.sh)重编译本模块后同时重跑受控和自然数据，最新日志全部通过；没有为此运行不相关的全项目测试。

## 仍未覆盖与保护范围

湿态/进入液体、ai0=-999、生命≤0、敌怪接触均明确返回错误。未转译685特有HitEffect/死亡、金钥匙库存/打开Void Bag消费、Transform679/解锁粒子、679后续TownAI、非普通绘制分支、多人或特殊种子。仅有life220恢复夹具，不能当受伤机制已完成。没有此NPC的GUI验收或新试玩包。

所有原版执行使用物理私有程序集/世界副本和写限制宿主；禁止读用户实际存档目录，未改安装程序、原始世界、网络或VPN。各controlled/session/world-flag run的input-integrity.json前后源哈希一致。共享Combat/Session/Desktop/Spawner未修改；无提交、推送、发布或记忆写入。[代码与证据哈希](source-sha256.json)

```sh
bash .lake/original-old-slime/replay.sh
python3 -B -I .lake/original-old-slime/mutations.py
python3 -B -I .lake/original-old-slime/capture.py
python3 -B -I .lake/original-old-slime/world_flag_capture.py
python3 -B -I .lake/original-old-slime/draw_capture.py all
LEAN_PATH=.lake/original-old-slime/lean-build lean --run .lake/original-old-slime/DrawReplay.lean .lake/original-old-slime/drawing-all-d0kbc4v_/native.json
python3 -B -I .lake/original-old-slime/draw_mutations.py .lake/original-old-slime/drawing-all-d0kbc4v_/native.json
```

重新自然采集使用同目录session_capture.py，指定绝对world路径、`--player 3310 600 --scripted-door 3299 600 --frames 180`。脚本新建唯一run，不覆盖旧证据。
