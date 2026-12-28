# 蜡烛交互图标：desktop1.4.5.8

独立 `OriginalCursorItemIcon.lean` 只包装已有ItemIcon helper，增加原版caller的位置/gate、全局cursor时钟和cache控制，不重复制造inventory renderer。正式Desktop/Session/FFI未由本专项修改，Root拥有整合与GUI验收。接口与时点见INTERFACE。

## 原版事实

真正方法是 `Main.DrawInterface_40_InteractItemIcon`，不是DrawCursor本体。原版先用玩家实际HeldItem类型；若cursorItemIconID非0则改用该ID。Enabled且显示ID非0、MouseDisplayItem.IsAir才直接请求显示；另有ItemIconCache的显示路径。HoveringOverAnNPC或mouseInterface会在一切cache操作之前返回。

三蜡烛由 `ContentSamples.ItemsByType` 的真实Item通过 `ItemSlot.DrawItemIcon` context21、sizeLimit9999绘制。中心是mouse+10+push再加GetDrawHitbox尺寸×cursorScale×0.5，原版两次乘法顺序保留。非0显式ID强制White，再GetItemLight。ItemIconReversed只用于ammo叠图，对蜡烛基础图标无影响。

原版安装的XNB只读解析与真实GetDrawHitbox都给出：148=12×20、3117=16×20、5322=12×20。真实Item样本alpha0、color0、glowMask−1，无itemAnimations、ItemIconPulse=false。因此已存在的itemIconScaled虽然sizeLimit32，在这三种上也没有fit缩放，可完全复用。生产函数取真实Catalog；测试独立声明上述输入，再与原版metadata比较，不从sprite输出反推运行时答案。

CursorColor每次执行用Single `alpha += direction*.015f`，上限1，低限比较是Single转Double与0.6d比较，然后赋0.6f；scale是 `(alpha*.3f+.7f)+.1f`。Main静态初值实际alpha0、direction1、scale0；第一次更新会钳到0.6f。普通DoUpdate086e调用这个更新，gamePaused不会跳过此段；不是draw clock，也不是世界刻计时。

CacheUpdate只记mouse位置、selectedID、time10；Candlehover/普通Candle放置不调用它。验证在Draw40内：原地不减，偏离记忆点每draw减1；距离>4或更换selectedID清0，记忆点不更新。入口NPC/UI guard连verify都跳过。显示的raw icon局部变量在cache临时swap之前取得，因此不能简单把“cachedID”当最终textureID；玩家iconID会恢复。本模块完整保留这点。

层级由真实 `Main.SetupDrawInterfaceLayers` 读取：Cursor index37，Mouse Item/NPC Head39，Interact Item Icon41；交互图标在指针之后。当前应用terria_end的指针位置由Root另改，不能把该层级发现说成本专项已经修好共享FFI。

## 完整原方法执行

最终 `cursor-qtsq6k1g/native.json` / `replay-final.log`：

- **911次完整Main.DrawInterface_40_InteractItemIcon，887条真实FNA SpriteInfo**，逐条texture、13个Single字段原始位、RGBA/effects和数量通过。
- 609个矩阵draw：3ID×4scale×4鼠标位置×3push×2reversed×2held类型，另加各类gate与0scale。覆盖负鼠标坐标、边界外坐标、选择同一蜡烛/铜短剑、显式图标忽略held alpha、ID0 fallback的alpha、dead字段不额外阻止该方法、mouseItem非0空堆、真实FakeCursorItem.Add/Reset。
- **46个连续cache操作**：22次原地不衰减；鼠标移开1px后停住仍逐draw衰减；恰4px/超过4px；对角线3,2/3,3；换selectedID；NPC/UI入口不verify；raw type非0但stack0阻止cached路径；FakeCursorItem非空不阻止原始mouseItem.type0的cached路径；临时swap/恢复与显示局部type。
- **240条连续clock时间线**，更新0/1/3次、绘制0/1/2次交替，独立携带clock→绘制scale，重复draw不推进clock。另6组声明边界各6次CursorColor：alpha0.985/0.615/0.6/1/1.2/0.4及方向±1/0，精确命中上限与Double低限差异。合计 **289次完整原版CursorColor更新**。
- 每次draw与clock边界都检查完整56项UnifiedRandom表/游标保持种子42状态。所有State/cache/Clock由Lean持续携带，不喂入原版逐刻答案；矩阵的输入值是事前声明的独立case。

这些调用没有替换原Draw40、GetDrawHitbox、ItemSlot.DrawItemIcon、ItemIconCacheUpdate/Verification或CursorColor代码。FNA使用此前Inventory专项的记录版私有副本，仅抑制GPU flush/scissor，保留真实PushSprite/SpriteInfo。Texture2D为按本机原XNB尺寸建立的无GPU占位对象；Asset为Loaded、真实Item.SetDefaults构造ContentSamples，SpriteBatch为声明的已Begin UI batch。记录用SpriteInfo.textureHash对应真实Texture2D对象身份，验证实际texture，不是依照输入硬填文件名。没有完整GPU/UI截图证明。

数据中的metadata给出了真实颜色/alpha/glow/animation/pulse/hitbox；assets.json另有源XNB的SHA256与尺寸。测试Catalog的两个空font不会被此路径访问，不把它们当字体绘制证据。

## 编译负对照

`mutation-results.json` / `mutations.log`：**22个变异模块全部先成功编译，再被运行期原版记录断言检出**。覆盖mouse+16、漏push/中心、固定scale/错误16px拟合、漏NPC/UI gate、拿raw type代替MouseDisplayItem.IsAir、错误镜像、未强制White、早于入口guard验证cache、原地倒计时、记忆点随鼠标移动、4px条件、曼哈顿距离、忽略选中物、cached路径错用display-air、漏verify、clock速度、Single低限比较、严格上限比较和漏scale末尾+.1。

两个探针/driver问题保留：最初直接改FakeCursorItem.Item返回对象，getter按其_type/_stack重新构造，因此未建立所宣称的fake状态；该错误在matrix581数量不符时暴露，改用完整原版FakeCursorItem.Reset/Add后重采并通过。加入clock边界后driver变量重名导致编译失败，已保留mutations-driver-error.log；没有把它计作负控检出。

## 证据与边界

源Terraria.exe SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。最终run每次前后哈希检查安装版Terraria.exe、TerrariaServer.exe、FNA.dll相同；执行物理私有副本，sandbox禁止读取用户真实存档、写入仅run。没有打开GUI、改网络、Git操作或打包；占位Texture不进入生产应用或分发包。

本专项仅普通键鼠的三种Candle图标。其它物品/弹药、MouseText、完整FakeCursorItem业务、其它UI层取消Enabled、全局UI缩放矩阵、指针外观/颜色/智能指针与应用focus/minimize/FrameSkip的实际调度仍需Root接线验证。不能把FNA参数一致写成完整GUI已完成。

```sh
lake build Lean4Terria.OriginalCursorItemIcon
lake env lean --run .lake/original-cursor-item-icon/Replay.lean .lake/original-cursor-item-icon/cursor-qtsq6k1g/native.json
python3 .lake/original-cursor-item-icon/mutations.py .lake/original-cursor-item-icon/cursor-qtsq6k1g/native.json
python3 .lake/original-cursor-item-icon/capture.py
```

最后一条新建run，不覆盖既有证据。哈希清单在source-sha256.json。
