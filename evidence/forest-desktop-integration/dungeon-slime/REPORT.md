# 地牢史莱姆正式桌面验收

NPC71的自然生成、槽循环、战斗和保存见[Claude生产报告](../../original-dungeon-slime/production/REPORT.md)。自然逐帧为1680刻、出生1461刻，220次史莱姆更新；独立模块10404次更新、673战斗/绘制例。窗口验收使用500生命木剑角色和私有战后世界副本，真实用户档未改。

## GUI发现并修复的绘制单位缺陷

共用Slime.frameY由FindFrame以像素累加，正式NPC71为0或34。bodySprite原来再乘34，非零动画帧读到纹理外Y1156，窗口只剩钥匙。旧CombatReplay却把原版frame.Y先转成frameRow，掩盖了生产表示问题。Claude已修正函数与探针，新增160刻真实原版UpdateNPC→DrawNPCDirect组合，帧0/34自然交替；旧乘34负控在动画第8刻与绘制第4例失败。10404次更新及673例重跑通过。[修正说明](../../original-dungeon-slime/REPORT.md) · [负控](../../original-dungeon-slime/negative-control.log)

## 窗口流程

- 首轮使用上一签名网格包，从正常自然地牢进入。大骨骷髅围攻导致多次死亡，未确认史莱姆入镜或击杀。F5双档被原版载入，旗帜仍49、领取0，无钥匙。[原版读回](Slime-After-native-read.json)。
- 为稳定检查单只敌怪，在Desktop加与既有--green-slime相同用途的受控调试入口`--dungeon-slime X,Y[,LIFE]`：保留载入的计数和随机状态，隔离自然生成与其它NPC；默认150生命，可指定1..150生命。正常入口的生成和150最大生命未改变。默认150生命窗口用于发现上述动画问题，F5输出同样被原版载入，未计击杀。[原版读回](Controlled-After-native-read.json)。
- 修复后使用`--dungeon-slime 3440,713,1`的**1生命目标**，从原始500生命木剑角色开始。窗口显示蓝紫身体与内部金钥匙，接触受伤、死亡/复活后用木剑击杀，向右走拾取，背包可见金钥匙与钱币，F5保存。未把此受控低生命击杀当作完整150生命实战或GUI自然出生证明。
- F5保护已存在的输出文件，第二次保存明确显示already exists。先把两份早期输出改名保留为Slime-Fixed-Before-Kill，再保存新的Slime-Fixed-After；没有覆盖旧档。
- 原版1.4.5.8实际加载最终F5输出：worldLoadFailed=false、loadStatus=0、战后位true、banner107杀数50/可领取1、金钥匙327数量1、木剑24、铜镐3509、铜斧3506、铜币68和银币1。保存时生命392/500，截图稍后因自然回复显示397。[最终原版读回](Slime-Fixed-After-native-read.json)
- 所有本轮测试窗口均已菜单退出，并以进程表核对没有测试可执行文件运行。源夹具SHA-256前后相同。[输入与程序快照](qa-manifest.json) · [受控程序](controlled-manifest.json) · [修复后的程序](fixed-manifest.json) · [夹具后哈希](fixture-hashes-after.json)。

## 当前限制

普通地图的敌怪门交互、被绑机械师受敌怪伤害仍限制连续原版窗口。诅咒骷髅NPC34已由Codex继续接入，下一阶段独立验收。当前根线程Desktop接线含34像素帧纯绘制接口与音效；本报告的71窗口不证明34 GUI已通过。最新源码的图标时钟与焦点暂停接线另行验证、重建打包。
