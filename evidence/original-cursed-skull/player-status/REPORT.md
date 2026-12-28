# Cursed 玩家状态与物品入口

目标为本机 Terraria 桌面 1.4.5.8、普通单人 Classic。NPC 本体样本沿用上级专项，本轮新增玩家状态与物品入口。独立采集不打开窗口，不访问真实角色或世界存档。安装程序与 FNA 的前后哈希一致。

## 动态证据

[最终原版数据](status-bq81lewg/native.json) · [完整采集](final-capture.log) · [源完整性](status-bq81lewg/input-integrity.json) · [Lean 回放](final-replay.log)

- 15 条状态轨迹、323 个玩家状态帧。每帧核对 ResetEffects、UpdateBuffs、过期清理、装备免疫清理、接触 AddBuff、死亡 Buff 清理的 44 槽和 cursed/noItems 标记。240 刻完整时长、1→0、零与负计时、末槽、末槽保留、短诅咒续时、已有较长诅咒、免疫拒绝、已有诅咒取得免疫、44 槽普通 Buff、44 槽 Debuff 和仅末槽可替换均覆盖。
- 完整原版 `ItemCheck_CheckCanUse_Inner` 的 32 组输入。铜镐、木剑、铜短剑、木弓、泥土、火把、治疗药水和抓钩分别核对 noItems / cursed 的四种组合。无坐骑的这些用例中，新起手取决于 noItems；cursed 单独置真不阻止这个入口。
- 完整原版 `ItemCheck` 共 760 帧。四种物品各六条轨迹，覆盖普通起手、初始诅咒、Buff 更新之后接触、挥动期间接触、到期后保持按住，以及已经有动画但 itemTime 为零。真实 `ItemCheck_StartActualUse`、`ItemCheck_Shoot`、近战与挖掘调用记录由只读观察钩子记录。
- 生产 `OriginalStarterMelee.useFrame` 的木剑/短剑 380 帧，与原版的动画、最大动画、物品时间、最大物品时间、释放沿、attackCD 和短剑投射物发起一致。铜镐另有 190 帧，对照生产 `CopperPick.advance` 的动画、最大动画、物品时间及目标方块存留。
- 原版完整 QuickHeal、QuickMana、QuickBuff、QuickGrapple 共 8 个正反用例。正常组实际消耗药水/增益物品或发出钩子；诅咒组不消耗、不治疗、不恢复魔力、不发钩。
- 原版完整 `ItemSlot.LeftClick`、`CanBeTalkedTo` 与 `SetTalkNPC` 的两组对照。诅咒前后都能把 28 木材拿到光标、保持可交谈并进入同一向导对话状态。未执行真实 GUI 点击、聊天面板绘制或所有方块交互。

## 时序结论与接线

1. 活玩家每帧先 ResetEffects，清 noItems/cursed。UpdateBuffs 对进入时类型、时间均为正的 Buff 执行效果，先扣时再设置 Buff 23 的两个标记。
2. 剩余 1 刻仍禁用当帧。随后删除过期槽不撤销已设置的标记。新接触在本帧 Buff 更新之后写入 240，因此到下一帧才禁用。
3. 装备免疫在更晚阶段删除已有 Buff，也不撤销本帧已设置的两个标记。免疫拒绝新的 AddBuff；接触概率抽取由上级 NPC 模块负责。
4. 禁用检查放在新起手处。已经起手的铜镐继续完成当前挥动，短剑已有动画仍能在 itemTime 为零时发起投射物；已有投射物继续独立更新。不能清动画或统一跳过 ItemCheck。
5. 真实按键仍更新 releaseUseItem。木剑在禁用期间持续按住，恢复后仍要松开再按，不能用简单 `held && !cursed` 输入代替整个物品阶段。
6. 工具的既有 Timing helper 在动画 1 处续挥，因此禁用时要挡住这次续挥，同时保留结束帧的 itemAnimationMax。共享 Session 的适配保留真正的 wallUseHeld。

## 最小补丁与范围

[独立健康状态补丁](Health.patch) 给 Health 增加瞬时标记，并在 beginFrame 的正确位置设置。动态末槽用例确认，原版 DelBuff 只压缩前 maxBuffs−1 槽；一并修正该公共 helper，并删除 OriginalCursedSkull 的旧局部补偿代码。补丁已在私有副本回放通过，再由本任务按主会话授权落到共享源码。[补丁准备器](prepare_patch.py) · [旧源码哈希](health-source-snapshot.json)

状态基准用普通计时的 Buff 2、22、23；本轮没有实现全部 Buff 效果、全装备系统、坐骑卸下例外或完整玩家死亡/复活。ResetEffects 和 UpdateBuffs 为完整原版方法。过期清理、免疫清理、死亡清理和 attackCD 帧首片段直接复制原 `Player.Update` / `UpdateDead` 的 CIL，保留字段、分支与局部类型，未用 C# 重写其算法。[CIL 构建及观察钩子](StatusPatch.cs) · [宿主](StatusProbe.cs)

持物贴图使用本机 XNB 实测尺寸，未创建 GPU 纹理。文字度量使用无图形的占位字体，仅为允许原版治疗文字路径运行；未比较治疗文字位置。projHook 的初始化表来自已对照的生产目录，恢复了无窗口初始化未填的集合；抓钩正例确实创建了原版投射物。

铜镐已有 Timing.setTime 会写 itemTimeMax=15，原版本探针的铜镐路径保持该字段为 0。本轮铜镐未宣称该字段一致，也没有扩展到这个既有差异。木剑和短剑完整比较了它。

```sh
python3 -B -I .lake/original-cursed-skull/player-status/capture.py
bash .lake/original-cursed-skull/player-status/replay.sh .lake/original-cursed-skull/player-status/status-bq81lewg/native.json
python3 -B -I .lake/original-cursed-skull/player-status/verify_native.py .lake/original-cursed-skull/player-status/status-bq81lewg/native.json
```

[正常会话集成及后续自然轨迹](../production/REPORT.md) 单独记录，不把本轮组件回放表述为整个游戏 GUI 验收。
