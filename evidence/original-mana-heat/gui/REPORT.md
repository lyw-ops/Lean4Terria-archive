# Mana Surge 桌面交互验收（11月18日）

418-job完整应用、私有原版world/player输入。GuiFixture.lean通过正式Archive.encodePlain写入396/time18000，并自行decode核对；不是自然拾星的120刻时长。档案原本不保存latestManaPotion字段，因此入场heat随后为1、悬停说明0%是预期，不冒充自然拾星后的20%热度。初始保护及NPC使用已声明mechanic-encounter受控选项。

正常窗口实际显示396图标与4m计时。左键定位悬停看到“Mana Surge / Magic damage increased by 0%”；右键后图标消失，F5界面显示Heat-After两份保存。原版Player.GetFileData/world加载返回loadStatus0、worldLoadFailed=false、500/500HP、全44格Buff空，见Heat-After-native-read.json。菜单Quit后应用清单已无该测试应用。输入、二进制SHA见session.json。

自然拾星后的热度、随机流与396完整数组由160刻独立正式Session对照支持；这次长时导入GUI仅验图标/tooltip/右键/保存，没有验证自然120刻内鼠标悬停或267粒子的肉眼可见性。
