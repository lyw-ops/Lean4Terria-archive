# 正式 Buff 状态栏接线与窗口验收

独立模块与427帧原版证据见 [专项报告](../../original-player-buff-bar/REPORT.md)。主会话将其接入 OriginalDesktop.Scene：44槽alpha逐绘制帧保留；纹理和两份XNB字体从用户本机读取；每draw一次生成图标/计时与提示两层；取消只写回types/times一次，不重复DelBuff，不改变本刻Health flags，也不多递减计时。菜单声映射原版SoundID12。世界操作使用此前绘制帧mouseInterface，提示竞争与首次快速悬停仍需进一步原版调用链检查。

本次普通窗口使用私有受控角色，500HP，初始Cursed23/Honey48/Regeneration2各18000tick、OnFire24为1800tick，测试输入不是自然获得。程序使用正常State.step，不为GUI写入任何原版输出。目录见 [session.json](session.json)，输入生成器 [Fixture.lean](Fixture.lean)，构造后由独立decodePlain核对四ID。

已观察：四图标及倒计时；右键Cursed保留并显示Cannot use any items；取消Honey后Regeneration前移并立即切换提示；再右键取消Regeneration；OnFire自行到时消失，生命从500降到490/477/470，随后回复；Escape打开背包页0隐藏Cursed栏，关闭后恢复；F5显示双档保存成功。原版GetFileData读回 [Buff-After-native-read.json](Buff-After-native-read.json)：loadStatus0、500/500HP，44槽全空（2被取消，23/24/48按原版不保存），材料数量保留。测试进程已通过菜单Quit退出，ps确认无buff-preview-game。

首轮GUI后源码复查发现旧drawVitals额外绘制OnFire/Honey，已移除，避免旧图标透过新栏或在开背包时显示。删除后的最终窗口/包验证待下一次打包，不能把首轮当成最终新包验收。

现在只注册并核对2/23/24/48；装备页2布局已独立对照，但当前桌面未提供该装备页入口。无完整Buff总表、动态描述、其他语言、非1UI倍率、宠物坐骑或多UI tooltip竞争验收。

## 移除重复绘制后的普通窗口

已用含新InventoryItemDrawing和门接线的真实native可执行程序复验：四Buff不再叠旧图，开背包隐藏所有本页Buff；Cursed右键保留、Honey/Regen逐个取消和同帧提示压缩正常。魂520在快捷栏、背包第11槽和鼠标上均是单帧，完成取出/归还；钱币四栏与鼠标99铜币为单帧硬币，取出/归还后保存。没有把未改变数量的右键尝试称为成功分堆。

原版读回 [Buff-Final-native-read.json](Buff-Final-native-read.json)：loadStatus0，500/500HP，魂520×5、铜99/银12/金3/铂1及其余原材料数均保留，Buff全空。窗口已Quit，ps确认退出。完整Lean回归338任务通过 [日志](full-regression.log)；这一回归包含后来Claude已编译的TownCombat兼容重构，不是该专项动态验收的替代。

桌面现用已有栏位尺寸传入原版item内容函数，没有在此轮重做完整快捷栏缩放布局、游标呼吸倍率、装备/商店/垃圾栏、合成后cursor shader，也没有宣称世界掉落或旧普通配方列表已经改用新ItemSlot路径。
