# OriginalRainNpcs — WIP（未发布）

## 已确认（IL，Terraria.exe d52c7ea7…，克隆在 il/）
- 选型已存在于已发布模块：夜间雨天 `OriginalSurfaceNightSpawn` IL_b37a（Next(2)==0 → Next(3)!=0 ? 223 : Next(2)==0 ? -54 : -55）；
  白天 `OriginalForestSpawn` IL_a88e..a921（raining: Next(4)==0 → 224；!waterTile && raining: Next(2)==0 → 225）。本叶不重复选型，只做出生/AI/受击/掉落，自然出生用原版采集核对两者衔接。
- SetDefaults（il/NPC.SetDefaults.il IL_7137..IL_7274）：
  223 雨中僵尸 18×40 aiStyle 3 dmg16 def8 life50 kbResist .45 value70 NPCHit1/NPCDeath2；
  224 飞鱼 32×18 **aiStyle 44** dmg9 def4 life20 kb .8 value300 NPCHit1/NPCDeath1；
  225 雨伞史莱姆 38×26 aiStyle 1 dmg10 def5 life35 kb .75 value200 NPCHit1/NPCDeath1。
  -54/-55（SetDefaultsFromNetId IL_1e44/IL_1ee1）：223 的缩放 0.9 / 1.1 变体，defense/damage/life/value 按 scale 取整，npcSlots×scale，kbResist×(2−scale)。
- AI_003_Fighters 中 223 专属 4 处：IL_4bdb（与 203 同组）、IL_7b42（最大速度系数 1.05）、IL_7c5c、IL_d4c2（与 200 同组）。
  `OriginalNightEnemies.update` 只收 3/2，内部函数全是 private，不能直接复用，需照 IL 写 223 的战士路径。
- 飞鱼 aiStyle 44：NPC.AI IL_25aaa..IL_26867（il/NPC.AI.aiStyle44.il），对 224 无随机抽取；
  加速度 .05/.01、上限 3/1、阈值 30/100；同类互推 ±0.05；入水时 vy*0.95（若>0）、vy−=0.5、下限 −4。
- AI_001_Slimes 对 225 用 switch 分派（字面常量搜不到），需用 tools/reach.py 以 this.type=225 折叠。

## 阻塞
- 2026-11-20 00:1x 起 .lake 部分文件读取卡死（Root 去重期间）：original-bow-use/safeio.py、
  original-forest-sky/runtime/Probe.runtimeconfig.json（csc 编译探针要用）。已告知 Root。原版采集尚未开始。

## 2026-11-20 进度（额度用尽前的交接）
- `Lean4Terria/OriginalRainNpcs.lean` 私有构建通过（private_build.py，克隆缓存；TASK 已 resolve 以适配 .lake → .lake.nosync 符号链接）。
- 回放 `ReplayRainNpcs.lean`（最新构建 b07）对 `mono-arm64-f8okufei`：僵尸 223/−54/−55（夜走、撞墙、白天、受击段间）与雨伞史莱姆全部逐帧逐位 PASS（1605 帧、64520 项字段检查）。
- 飞鱼修正：IL_25ed4 `CanHit` 为真（或目标 255/湿/死）时 ai0 重置为 90，原译取反；已改，尚未重放验证。
- 探针修正（RainProbe.cs，均未进入正式语料）：
  - `Initialize_TileAndNPCData2` 补全 tileSolid（之前草皮 2 非实心，自然出生嵌入地下一格）；
  - Reset 清 `NPC.spawnSlotProtected` 与 `BannerSystem.killCount`（接触用例出生失败、第 50 杀横幅 NRE 的原因）；
  - 自然出生改为 1400×600 草地世界、spawnTileX 700、逐帧记录 SpawnNPC 原始样本，出生后跟踪 240 帧；
  - 新增嵌入出生用例和每帧 CanHit 诊断。
- 自然出生回放：用已发布 `OriginalForestSpawn.attempt` 逐帧对照 SpawnNPC 流。**集成缺口**：`surfaceNightBranch` 把 raining 当 offFlag 传给 `OriginalSurfaceNightSpawn`，雨夜一律成为边界。回放驱动 `resumeRainyNight` 从该停点续接 `surfaceNight`，raining 只放在 Context 里。需告知 Root。
- 后台完整采集 `capture-full2.log` 正在运行（含 Data2 修正）。完成后先跑 `builds/<新>/replay <dir>/native.json`。
- HitEffect（IL 已读）：
  - 223 族：活着时尘 5，数量为 i < 伤害/生命上限×100 的个数，速度 (dir,−1)；死亡 50 个尘，速度 (2.5dir,−2.5)，碎片 309、310×2（y+20）、311×2（y+34），按 npc.scale。186/187/590 另有分支，留给 ZombieVariants。
  - 224：活着系数 20；死亡 10 个尘，速度 (2dir,−2)，碎片 312、313，scale 1。
  - 225：尘 4，alpha 100，颜色 (0,80,255,100)，系数 100；死亡 50 个尘 (2dir,−2) 加碎片 314（scale）。
- 掉落：条件规则 CanDrop 为假时不抽随机；CommonDrop 用 RollLuck 再取数量；OneFromOptions[1135,1136] 1/20。225 的凝胶来源仍待查（kills 数据字段名不是 `count`）。
- 待做：
  - Lean 的 strike / hitEffect / loot / contact（复用 OriginalStarterMelee.strikeNpc、NightEnemies 的 dropMoneyAt/dropHealsAt、naturalPrefix、AngryBones.contactNpc）；
  - x86 采集、负控、REPORT / INTERFACE / RELEASE；
  - 然后做 OriginalZombieVariants。自然出生语料里已出现 186/189/190/−39 等变体。

## 2026-11-20 已发布
RELEASE.json d84be106…；交接见 COORDINATION.md。本文件以上内容为历史记录。
