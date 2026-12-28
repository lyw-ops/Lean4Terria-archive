# 11月19日客户端联合对照：本轮收口暂停

用户要求本轮跑完先暂停并准备新“大脑”对话。此前恢复active仅为此前状态；本次按最新暂停要求收口。整体复刻未完成，不标complete。

## 最终结果

当前应用 **442任务构建成功exit0**；当前完整回归 **368任务、实际测试可执行文件运行exit0**。已从该应用依赖重新编译链接生产Replay。

最新12条真正desktop客户端：**6条audioOff严格通过，6条audioOn仍失败**。通过场景共976刻、976次声明draw/988次LightTiles，覆盖三种蜡烛镐击、支撑移除、工作台嵌套及216刻三次锤击导致蜡烛失去支撑。全44 Buff、五条完整随机表/游标、交互/库存、terrain/NPC、物品physical、真实dust/GetAlpha及有序Dust AddLight断言保留。没有删断言或容差。

权威结果：`../candle-client-integration/client-replay-20261119-013958-56076/{summary,results,binary-receipt}.json`与各场景完整日志。派生trace使用实际LightingEngine.AddLight（含Torch重载），原始native数据未改。

| audioOn场景 | 首差tick | Lean RNG游标 | native游标 |
| --- | ---: | ---: | ---: |
| 水/和平/暗影镐击（各） |51|7|8|
| 支撑暗影 |48|1|2|
| 工作台嵌套 |43|12|13|
| 锤子嵌套 |68|51|52|

每处原版当刻都有global type7 SoundGrab及一次真实pitch抽样。下轮先追实际拾取/GetItem声音门与顺序，再补请求/参数/backend并扩展声音断言；不能直接盲skip1。此前tick8工具挥动声少两次已由真实Item1/18/19 helper接线解决，但不代表audioOn整条已过。新挥动声尚无单独编译负控，需后续补。

## 正式接线与独立交付

本轮已接preview iconEnabled、普通工作台hover/Item36、原版pointer/UIclock/缓存颜色与层序、NPC气泡Look输入、满蓝45共享池/lifecycle/Draw写回/MaxMana、逐次KillTile/锤子FX、蜡烛放置返回声、54/58普通地块Dig/Tink前缀及typed native route、工具起手挥动声。详情 `../candle-client-integration/REPORT.md`。

旧11条UI991刻全过但无真实客户端分配/音频，不能替代新12条。原版12场采集全成功仅为参考数据：1952刻、9760快照、278出生、10774 normalized lights、56 resolved sounds、91 Legacy Next。真实desktop程序集identity-only重命名，20204方法体全同/0字段差；私有非GPU官方SDL3窗口、managed一次性资源/Camera初态和FNA音频recording seam已声明，不升级为完整GPU启动/外层Main或物理音频验收。

- 外部Codex threadsession-redacted host local：已RELEASE OriginalTileHitEffects，54/58普通地块加旧3烛，268/196/140正向与18编译链接后运行期负控通过。147/161、627/628不支持。已明确回复停工，最后cursorsession-redacted:13。
- mana_heat已RELEASE停工，`.lake/original-candle-client-timelines`253项清单SHA25655eef9a58b4a09325dfb5217803c1ca4da2ae81c374141805eea3f34e7065c2d，无正式源修改。
- scene_metrics_clock仅私有`.lake/original-ground-dust-lifecycle`，proposal **尚未接生产**。已RELEASE停工：仅dust0/1/2/7/8/9/10/11；29场/3570 updates/3452 draws/39622 FNA sprites/336 GetAlpha-GetColor正向及13个成功编译后运行期拒绝的负控。proposal SHA25663b3b7319a7073b3ab1e1c4bb3825c4a08389a5aa197f863a6661b2b12a34ee0；354项manifest SHA256ed5dc35227d38545a2772909c6d9b4dedd3585531a1dbc56a092c509bff199da。
- Claude上轮Usage limit，本轮未继续调用。GPT API第12轮完成，无API任务待等，累计330042 tokens。旧子代理句柄不保证跨对话可用；按文件重新分工。

## 下轮顺序

1. 修SoundGrab首差，六条audioOn完整通过，保持audioOff与旧UI回归；补新声效已编译运行期负控。
2. 审阅并接私有生命周期/DrawDust proposal：active写回、真正大drawRect、物理pool与drawBudget分离，按报告限定dust类型。不要把54种地块出生结果当36 dust全生命周期验证。
3. 实查基础地块可玩范围/unsupported回退，完整lighting传播、更多UI和负坐标边界仍开放。
4. 联合通过后再签名候选并实际正常入口键鼠、声音/尘粒/指针/蜡烛、F5、原版读回及重开。当前没有新GUI/包验收，最后验收包仍是selected-clock的v3.33.0 held-light-candles-preview，SHA2565e8f4f732d8b44abdd2b9189d6d4db8f95c5e99d634cd26543ecda572eac60ba。当前源更新于它。

## 冻结与保护

`snapshot.json`记录HEAD/branch、235项源码哈希、当前app/replay与Git index哈希；`source/`保存Lean/C/脚本/构建文件副本；`source-sha256.json`用于接手核对。`candle-replay-tested`、Replay源码/C/rsp及最终log独立保留。Git脏树见`git-status.txt`。没有commit/push/发布/reset/clean，没有改原安装/真实存档或清理旧证据。

本轮未打开GUI测试游戏窗口，进程检查无遗留Terraria/Lean4Terria游戏；用户工作应用保留。新大脑提示词：`BRAIN_PROMPT.txt`。最终goal暂停与最后代理交付记录附在下方。

## 最后收口

全部执行者已明确RELEASE并停工；没有剩余native/API/回放/构建任务。普通粒子DrawDust方案是独立通过的私有交付，未接生产。原版完整DrawDust矩形/opaque-black失活须在绘制后持久保存，不能改为Update阶段或把透明黑误删。低画质预算与物理6000槽分开。13负控都是成功编译后被运行期检出，不算编译失败。

235项生产源码及228项replay绑定最终核对无漂移，Git index哈希与冻结时一致。最终goal操作按用户明确要求设paused；本对话不再推进新一轮。没有新包验收、commit/push/发布。
