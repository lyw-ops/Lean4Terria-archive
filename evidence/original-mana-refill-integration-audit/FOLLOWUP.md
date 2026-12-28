# 当前共享候选复核（2026-11-19，未运行构建）

已只读审查root的新Health/Session/Combat/Desktop/native候选，相对于首轮reviewed快照的差异保存在[candidate-current](candidate-current/)及其source-sha256.json。没有启动或重启app构建/全回归，没有将root正在跑的第3次构建计作通过。placement icon与cursor改动不在本审查范围。

## 一个建议修正的顺序差异

**[P2] Session 1520–1522更新45前未按slot排序。** 当前为`state.combat.manaRefillDust.map ...`，数组按出生追加，只有Drawing端才全局qsort。旧高槽粒子存活、低槽释放后，新粒子会以较低slot追加在尾部，例如存活[5,9]再出生[2]，本刻更新/发光请求顺序为[5,9,2]，而原版Dust.UpdateDust按槽[2,5,9]。当前45.advance无RNG且各粒子独立，所以这不会凭空造成随机表差异，但manaRefillLights的调用顺序不忠实，后续联合Dust/Lighting也不能以此声明原版顺序。

最小修正为在map前排序：

```lean
state.combat.manaRefillDust.qsort (fun a b => a.dust.slot < b.dust.slot)
  |>.map (fun p => p.advance state.player.body.velocity state.playerLiquid.wet view)
```

也可在保存数组时强制维护slot递增不变量，但目前append处1374没有这样的保证。无需变更helper本体。

## 取光范围差异（普通非负世界坐标一致）

Desktop 1451–1452仍用`((at.x.toFloat + 4).toUInt64.toNat / 16)`。原版Main.DrawDust IL_0a2e–0a64是double加4→有符号int→整数向0除16。例x=-36时原版tx=-2，当前Lean tx=0，因为Float.toUInt64会把负数钳到0（实际Lean4.35 runtime lean.h:3270–3271已读）。正坐标域结果一致；本点不改变RNG，不属于完整Lighting尚未移植的传播问题，而是caller保留取样坐标的问题。

建议先算`(at.x.toFloat + 4).toInt64.toInt.tdiv 16`和Y同式，保留Int，再显式处理不在terrain范围的颜色/边界；不要用无符号转换隐式把边外取光投到第0列。当前lightAt本身仍是深度近似，因此本轮若不做越界处理，应明确限制caller的逐项等价范围为非负取点，不能沿用helper负坐标合成绘制的全部范围作为已集成验证。

## 已正确落实的合同

- Health295–309：consumeRefillScaleRolls默认true，保留旧独立调用；Session1362–1374显式false，emit单独持有RNG，不会同时skip5。
- restored只从1357后的局部health.statMana前后计算，尚未GrabItems；数值已满、未恢复以及拾星不会被错误当作这次自然恢复。
- 动画取clientSelect/drop/SelectedItemState.Update之后、ItemCheck之前的state.itemUse.itemAnimation；动画1仍会抑制。reuse未新增状态，helper默认0，与当前声明范围一致；不是用itemTime替代。
- enabled=viewport.isSome；headless仍调用emit，真实哨兵语义保留5次scale，客户端分配取同一共享pool，Random写回itemRandom。早期267已经入池，后续接触/NPC/投射物通过中心dustPool看到45。
- Combat129与456–460：专属45数组和active占位存在，不能进guideDust普通生命周期；newparticles保存后可重建当前density0池，不强求另存一份pool。
- Session1522传真正velocity/wet，不是267的位置差；filter保存active，光请求在滤掉失活粒子之前从全部Advanced收集，保留了最后失活刻已经发生的Lighting请求。
- Session1448在每次step开始清sound/lights，晚于Player阶段的advanceNpcs没有再清新声音；dead早退也不会保留上一刻音效。State.clearStabs/revive保留颗粒符合世界Dust寿命；saveProgress没有把它们塞进角色/世界存档。
- Desktop1448–1457保存45.draw粒子写回、滤inactive并将(slot,sprites)并入manaDraws；现有drawGuideDust全局slot排序及drawSprites预乘路径覆盖它们，未重复变换和未进入旧8px小范围裁剪。
- Desktop2125仅在实际Scene.step后消费声音一次；暂停/仅draw不会重复消费。
- manaRefillLights已保存，当前没有传播消费：这是明确保留的边界；不写成场景Lighting已完成。

## MaxMana声音请求和后端

新native1453–1473使用专用MaxMana资源，不透传项目槽25；716–719加载、738–750关闭时先卸alias再卸底层sound；每次回满用新LoadSoundAlias，可保留旧实例继续播放，并回收已结束alias。静态资源/实例语义与本地raylib6.2头文件一致，未把设备播放当作已验证。

原版LegacySoundPlayer.PlaySound IL_1299–12d4：case25每次由SoundMaxMana.CreateInstance，Volume读取公共量、Pan读取公共量，不在该分支抽Main.rand。LoadAll IL_03f9绑定Sounds/MaxMana；UpdateManaRegen请求(25,-1,-1,style1,volume1,pitch0)令公共Pan为0、无玩家距离衰减，最终公共尾只加pitchOffset0和乘volume1。当前C后端SetSoundVolume1/SetSoundPitch1分别是满值/中性比率，SetSoundPan0在本项目实际raylib6.2中是**居中**（include/raylib.h:1712），无需误改为旧版本API的0.5。

没有动态音频设备、重叠播放或音量配置验收；本段是固定CIL及实际链接库接口的静态核查，不声称完整音频等价。没有增加任何Main.rand音效补偿是正确的。

## 状态与交付

核心接线按静态合同成立，上述slot更新顺序建议补正；负坐标取光/实际传播/联合Dust以及音频设备仍各按其范围验收。本复核只新增私有目录内容，不修改正式代码、不运行构建/全回归。Root正在修构建的record缩进/类型推导，不在本报告计作通过。复核完成释放，根线程集中修改与验证。

补记：复核期间仅观察到Desktop将局部变量at改名为position；取光表达式语义不变。已保存post-review-source-sha256.json，这项并发改名不影响上述结论。
