# 愤怒骷髅正式会话验收

六个 netID `31, 294, 295, 296, -13, -14` 进入原版世界预览的共用 NPC 槽。正式玩家和投射物阶段处理命中、击退、骨尘、掉落与物品拾取，NPC 更新保留所需的朝向、动画行和各槽随机表。四幅 NPC 图集及 `NPC_Hit_2`、`NPC_Killed_2` 取自本机安装。旗帜计数使用世界档索引 247，检查玩家是否参与战斗，每 50 杀增加一次领取资格。[原版敌怪](https://terraria.wiki.gg/wiki/Angry_Bones) · [原版实现对照](../../original-angry-bones/REPORT.md)

## 窗口和存档

- 签名包以 `--original-world` 打开预设骷髅王已击败的种子 42 副本。场地铺为干燥地牢走廊，测试角色装木剑且最大生命为 500，世界计数从 49 开始。实际窗口看到两侧自然出生并追击、接触伤害、死亡和复活。F5 双档可由原版打开，读回生命 `250/500`、49 杀、0 次旗帜领取资格。窗口已关闭。[夹具生成](Fixture.lean) · [窗口双档读回](Angry-Bones-After-native-read.json)
- 独立正式 `OriginalSession.step` 回放在同一地砖上测试六种变体。各做一次非致死木剑挥击与一次一生命测试敌怪的木剑击杀，六次走近并拾取骨头。F5 所用相同编码器输出的最终世界与角色，由原版读回 50 杀、1 次旗帜领取资格和背包中的 1 根骨头。[会话回放](ProductionReplay.lean) · [结果](production.log) · [击杀后原版读回](Replay-After-native-read.json)

## 覆盖范围

原版独立验证包括 9,050 个干地更新、120 个受击场景、48 个接触场景、1,014 个掉落场景及 288 个旗帜场景。正式接触入口复跑全部 48 个接触场景。地牢守卫与机械师对照再次通过。稀有计数器的完整前缀池读自原版，补齐后 1,014 个掉落和随机表均一致。[原版战斗结果](../../original-angry-bones/combat-results.log) · [正式接触](contact-production.log) · [守卫回归](guard-regression.log) · [机械师回归](mechanic-regression.log)

最终包通过完整 Lean 回归、签名与校验和检查，解包后通过 120 帧烟测。最终包再次从普通世界入口确认自然刷新并关闭窗口。[完整 Lean 回归](final-regression.log) · [包签名](final-package.log) · [烟测](package-smoke.log)

剩余差异包括地下深处的 Cascade 掉落、门与液体、碎片绘制和环境叫声播放、旗帜领取界面与战斗加成。当前包沿用现有的地牢光照。难度和特殊世界范围沿用 1.4.5.8 普通世界的预览边界。
