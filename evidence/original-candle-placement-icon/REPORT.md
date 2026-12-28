# Candle placement cursor write: desktop1.4.5.8

交付 `OriginalCandlePlacement.CursorIconInput / enableCursorIcon`，只加一个可读纯 adapter，
不改原 `advance`。返回“写 Enabled=true”请求；调用方 OR 入既有状态，保留 hover/UI
的 ID/Text/Push/Reversed。这解决的是放置预览写入缺失；整项 caller 与图标渲染由 Root 接。
完整参数和阶段在 INTERFACE.md。

## 精确源码

`PlaceThing_Tiles` IL0015..004f：createTile>=0 → Simple reach（tileBoost+blockRange）→
TileTargetDesired → cursorItemIconEnabled=true。之后才是 allow-placement、占用/液体、
itemTime/animation/controlUseItem 和 CanPlace/Place。PlaceThing 的 noBuilding 在此前返回。
这不是“持蜡烛一律 true”，也不是“只有成功放置才 true”。

ItemCheck 开头的其它 icon 写入是 fishingPole/弹药物品分支；OwnerOnly 的另一处 Enabled
和 cacheUpdate 是 makeNPC>0 分支。普通三蜡烛不进入这些类型分支。PlaceThing 内的其它
paint/wall 等类型也不命中。实际三蜡烛完整 ItemCheck 输入分别预设其它 ID/Text/Push/
Reversed，多次验证只有 Enabled 改变；Tiles 的 wand/rope/gamepad 检查也没有覆盖这些字段。

ItemCheck 最早 CCed 返回；正常 OwnerOnly 在087a。JustDroppedAnItem 或 !IsAllowedToHoldItems
绕到19bf，通常 inactive mount 使该路径不执行 OwnerOnly；特殊 active mount 的
dismountsOnItemUse 可以补调。`noItems` 和 `mouseInterface` 自己均不禁止正常预览写入。
JustDroppedAnItem 末尾可清 false，故 adapter 显式接受 ownerCodeReached。

空堆处理在 ItemCheck IL0783..07a3。count0/animation4→3仍 typed、仍预览；
count0/animation1→0 转为空、停止写入。真实成功消耗最后一根同刻仍 typed，仍 Enabled。
这也是独立 adapter 没有简单接受 stack>0 作为 gate 的原因。

`TileTargetDesired` 的完整方法仅检查 nullable `_lockedContinuityCoords`：无值则 true；
有值则要求 SmartCursorShowing 且 raw target 等于 SmartCursorX/Y。

本次保存原始 desktop 与 server 完整 CIL；下列7个方法的反汇编文字 **逐字相同**：
ItemCheck、ItemCheck_OwnerOnlyCode、PlaceThing、PlaceThing_Tiles、TileTargetDesired、
get_CCed、Mount.get_DismountOnItemUse。对照在 cil-desktop-server-parity.json。
方法体内没有换掉目标判断或固定返回值。

## 动态证据

最终 `probe-2_can197/native.json`：**166个事前声明用例，154次完整 ItemCheck +
12次完整 PlaceThing_Tiles，92次原版 Enabled 写入**。166组与手写 Lean adapter 对齐。

用例覆盖三蜡烛、不按左键、正在动画、itemTime非零、UI、noBuilding、noItems、
!allowed、JustDropped、CCed、remote、占用、熔岩、已有其它 ID/Text/Push/Reversed、
既有 Enabled 的各类失败 gate、typed empty 在动画中/结束、真实耗尽最后一根、
越界、smart continuity 的四种组合、三个非蜡烛，以及4个 Float32 角色位置的64个水平目标。
三个 last-consumed 各成功 PlaceIt 一次，stack 由1减到0，仍 Enabled。

独立声明生成 selected type：仅对非CCed的完整 ItemCheck，在原始 stack0 且
声明 animation<=1 时按减帧/TurnToAir规则置0；没有拿原版逐例输出类型当作答案。
owner/desired 也从声明输入计算，并分别对照真实入口 counter 和原方法返回值。
写请求对照的是原 stfld 前的 counter，避免“原本 Enabled=true”掩盖错误写入。
随后核对最终 Enabled 与全部 ID/Text/Push/Reversed。

执行是私有物理 server 副本上的真实完整方法（对应 desktop CIL 如上完全一致），
用真实世界加载/Spawn/一次完整 Player.Update 初始化，再逐例设置声明输入。
这是完整方法级对照，**不是166次完整 Player.Update，也不是独立 Lean Session 的连续重放**。
Root已有11条有效 UI 初始化的完整更新轨迹与8处首差，是后续集成回归，未被本专项改写。

完整 ItemCheck 会运行既有 held-light/动画效果并推进随机表，本 adapter 不接管它们。
12次独立 Tiles 的56项 UnifiedRandom 表和游标不变。最初 driver 过宽地要求完整
ItemCheck 也不抽数，case0被真实记录检出；保留 replay-overbroad-rng-error.log，
随后将“无抽数”断言限定为实际被本 helper 对应的独立 placement 方法。
没有把这次 driver 问题算作生产负控。

## 成功编译的负控

8个生产源码变异各编译为私有 .olean，再运行同一 native 记录，全部被运行期检出：
漏 owner gate、漏 noBuilding、所有物品都启用、只支持水蜡烛、漏 reach、漏 desired、
永不启用、只在越界启用。结果见 mutation-results.json，编译与检出日志各自保留。
正式 module 的16-job build通过；正例见 replay.log。

## 安装守护与边界

每个 run 哈希守护 Terraria.exe、TerrariaServer.exe、FNA.dll 和两个来源世界；
最终 run 的 before/after 一致。desktop SHA256
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`，
server `513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa`。
Mono launcher、托管程序集和动态库为本专项私有物理副本；运行 sandbox 禁止读 Steam
与用户真实存档，写入限 run。dedServ/gameMenu 的声音/尘门控与原有 host 相同，
不能把本对照说成真实客户端放置音效/完整 GPU/GUI 已完成。

只写指定 OriginalCandlePlacement 和本私有目录；无 Session/Desktop/native/旧证据改动，
无 GUI、网络、Git、用户存档改动。tileBoost/blockRange 非零、挂载完整 caller、
其它物品的预览/图标、全局 UI scaling 等不在本 adapter 复刻范围。

```sh
lake build Lean4Terria.OriginalCandlePlacement
lake env lean --run .lake/original-candle-placement-icon/Replay.lean .lake/original-candle-placement-icon/probe-2_can197/native.json
python3 .lake/original-candle-placement-icon/mutations.py .lake/original-candle-placement-icon/probe-2_can197/native.json
python3 .lake/original-candle-placement-icon/icon_probe.py
```

capture会新建 run；mutations 使用独立路径并拒绝覆盖既有路径，重跑须另选新的私有根。
source-sha256.json 固定本次源码、driver、最终记录、完整 CIL与验证日志。
