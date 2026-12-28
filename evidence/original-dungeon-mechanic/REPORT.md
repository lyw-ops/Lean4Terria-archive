# Terraria 1.4.5.8 Classic 机械师救援

正常原版世界会话在满足普通地牢刷新、深度、骷髅王胜利、尚未救援且没有同类活动 NPC 时，允许生成 123 号被绑机械师。右键命中原版贴图帧与交互距离后，先打开感谢对白。`AI_000_TransformBoundNPC` 在下一次 NPC 更新中将当前槽变为 124 号，保持脚底坐标与生命比例，立即记录救援旗标。在同一 NPC 随机流中抽两次名字并采用第二次结果。[官方机制](https://terraria.wiki.gg/wiki/Mechanic) · [Lean 源码](../../Lean4Terria/OriginalDungeonMechanic.lean)

## 原版对照

- `Spawner.SpawnAnNPC` 选型对照覆盖 120 个固定随机流。五组分别是允许生成、已救援、低于所需深度、同类已在场以及骷髅王尚未击败。只有允许生成的组出现被绑机械师，共 5 次。所有选型的生成坐标和完整随机表一致。
- 八组 `NPC.NewNPC` 和 `Main.HoverOverNPCs` 对齐，覆盖远距离点击、按住右键、受伤滑动和空中状态。正式 NPC 槽循环共 65 帧对齐，其中 4 次转换后核对了槽、姓名、脚底和速度、生命、朝向、住房锚点、刷新计数及 NPC 随机表。桌面从本机原版程序集读入的 24 个机械师姓名与原版池顺序一致。
- 用 `python3 .lake/original-forest-old-man-curse/capture.py --mechanic` 重采。用 `lake env lean --run .lake/original-dungeon-mechanic/Replay.lean .lake/original-forest-old-man-curse/mechanic-native.json "$TERRARIA_EXE"` 对照。`TERRARIA_EXE` 为本机 Steam 安装中的 `Terraria.exe`。探针对私有二进制副本运行，替代素材加载与纯窗口绘制，保留原版 NPC 与点击逻辑。[采集](capture.log) · [对照](compare.log)

## 签名包

种子 42 的小世界另存副本，设定地牢出生点、铺平测试走廊并预设骷髅王胜利旗标。正常刷新后沿走廊走到被绑机械师身边，右键解救。屏幕显示原版肖像和感谢对白，之后可见站立并行走的机械师。第二次从同一未救援副本重做，F5 保存成功。从输出文件重开可见已获救的机械师。原版世界读取器读回救援旗标、姓名 Amy、活动和无房状态。三个验收窗口均已退出。[夹具](Fixture.lean) · [原版读回](readback.json) · [完整 Lean 回归](regression.log) · [包签名](package.log)

剩余差异包括商店、住房分配与面板动作、入住后对白、扳手自卫 SFX 与攻击、特殊事件和涉液行为。当前测试涵盖单人普通 Classic 与干地，战后的原版地牢普通敌怪仍待集成。
