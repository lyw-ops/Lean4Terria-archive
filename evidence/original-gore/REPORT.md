# 普通居民死亡碎片151/152/153（desktop 1.4.5.8）

手写可读Lean模块 `Lean4Terria/OriginalGore.lean`，从本机原版CIL读取NewGore、Update、GetAlpha、DrawGore及调用阶段。支持单人普通类型151/152/153、ChildSafety.Disabled=true、goreTime600、gfxQuality1；没有把原版记录作为运行时答案。

## 原版执行证据

- `work/explore-c.json` 读取实际texture尺寸151=22×24，152=10×18，153=10×16；三种SpecialAI=0、IsDrip=false、DisappearSpeed=DisappearSpeedAlpha=1。
- `work/update.json` / `work/replay.log`：12次真实NewGore和10800次连续Gore.Update调用，3类型×4速度/缩放，包括左右、静止、小缩放与超过32速度；同一Lean状态和完整随机表/游标连续携带。每刻核对位置、速度、旋转、scale、light的Single原始位及active/sticky/behindTiles/frameCounter、timeLeft/alpha。包含着地减速、墙、速度封顶、600刻寿命、255刻淡出、失活后的早退；调用数包含失活后的Update。
- `work/edges.json` / `work/edges-replay.log`：22组分配/边缘及48次连续更新，覆盖server/paused/generating不分配不抽数、全600槽满、首槽空、末槽空、四边界外、未加载纹理32回退、非sticky、timeLeft=1、alpha254/253边界。场地和一次性初始覆盖都是事前声明的输入。
- `work/draw.json` / `work/draw-replay.log`：72次真实Main.DrawGore产生的FNA SpriteInfo，13个Single字段原始位、texture、color/effects逐项一致；45组真实GetAlpha含低alpha光色与255淡出。三种均单帧，原版多帧分支才有Y减2，普通三种没有。绘制测试使用真实资源路径/尺寸和记录版FNA，无GPU；Lighting以dedicated初始化跳过截图相机，真实灯光引擎返回当前测试场景颜色，另直接测试多种RGBA输入。不能当成完整场景光照传播验证。

采集最初的高速场地太窄/单层地面会穿出，撞到原地图未声明的地形，已扩至x2800..3500、y560..605并用600..604实心地面，Lean同样构造该场地。没有为此改变生产碰撞。原版inext实际用转换读取，behindTiles是Boolean、frameCounter是Byte，探针已修读取类型。

## 负对照

`mutation-results.json` / `work/mutations.log`：8个错误模块均先成功编译再被真实记录检出：较大边碰撞、去地面摩擦、调换出生抽数顺序、满槽仍抽数、非sticky淡出+1、忽略未加载回退、多帧-2误用于单帧、忽略RGB淡出。未将编译失败当检出；未加载回退的初版夹具未触及地面，负控未检出，随后把同一声明输入设为向下6速度，重新采集并通过正例和负例。

## 正式调用链

TownCombat.Effects新增可选goreContext，死亡时先由真实600槽池分配，再抽Y/X速度；满槽不抽数。Hit返回池和本刻出生请求，Combat立即保存，使后续槽看到占用。旧event-only默认接口保留为空池夹具用途。没有先无条件抽五次再丢弃，也没有把NewGore速度重复抽一次。Guide.step.effects/hit/noSpawnCycle已接共享Combat；救援123/124同样传当前池。

Session在NPC与门地形写回之后、投射物之前运行Gore phase，符合DoUpdateInWorld_Inner IL_00c0..00ed。贴图加载集合按实际DrawGore发生后持久化；第一更新若未画过使用32回退，多次模拟更新/一次绘制也不会提前加载。Desktop用原版纹理和手译sprite，灯光仍取当前预览场景的近似lightAt。

正式原版40刻数据 `.lake/forest-desktop-integration/mechanic-hurt/session-3246-566-k4qoqj31/native.json` 与 `work/production-far-gore.log`：声明初始致死NPC3236/566，玩家3246/566，五碎片200次状态、槽位、四随机流、NPC和最终门邻域一致。原版采集真实Gore/物品更新；此前物品阶段未初始化光照会被ignoreErrors换成空Item，已设false并真正初始化灯光，保留全部异常记录。

旧4刻致死、1200自然/76成功开门回归另见mechanic-hurt报告。新上下文后Town3111阶段回归通过（work/town-pool-regression.log）。

## 尚未完成

11月18日后续已修复396元数据与完整ManaHeat客户端。416-job二进制的受控桌面窗口实际观察到旋转的红发头部碎片及脚边碎片，F5界面显示两份Gore-After已保存，原版加载返回loadStatus0、worldLoadFailed=false、500/500HP、工具及wood28保留；见 `.lake/forest-desktop-integration/gore/REPORT.md`。没有在截图上逐一计数全部五个碎片；五个的数量/字段由原版动态对照支持。新签名包验收仍在根线程收尾。

没有支持全部Gore类型、ChildSafety开启、液体/全斜坡平台组合、空tile引用/部分加载世界、多人与特殊种子。当前Grid是完整导入地形，未把空引用视为空气后声称等价。共享池目前只由已转写的三种居民碎片占用，其他敌怪/玩家死亡的Gore尚未全部接入。魔法星热度粒子另见 `.lake/original-mana-heat/REPORT.md`；Town聊天公告/Hardcore墓碑生命周期不在本专项内。

原安装哈希由每次采集前后steam_check或input-integrity.json确认，所有写入为私有副本。无提交、推送或发布。

## 复跑

```sh
python3 .lake/original-gore/probe/capture_update.py
python3 .lake/original-gore/probe/capture_edges.py
python3 .lake/original-gore/probe/capture_draw.py
lake env lean --run .lake/original-gore/Replay.lean .lake/original-gore/work/update.json
lake env lean --run .lake/original-gore/Replay.lean .lake/original-gore/work/edges.json
lake env lean --run .lake/original-gore/DrawReplay.lean .lake/original-gore/work/draw.json
python3 .lake/original-gore/mutations.py
```
