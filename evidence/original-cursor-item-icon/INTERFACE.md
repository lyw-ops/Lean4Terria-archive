# 三类蜡烛交互光标图标：稳定接口

实现：`Lean4Terria/OriginalCursorItemIcon.lean`，namespace `Lean4Terria.OriginalCursorItemIcon`。本专项只写此模块和本目录，没有改Desktop/Session/旧renderer；正式接线状态由Root报告。

## 调用

```lean
Clock.update : Clock → Clock
-- 初始 Main 静态值：alpha0 / direction1 / scale0。
-- 第一次 CursorColor 更新得到alpha0.6f、scale约0.98f。

Cache.remember : Cache → Int → Int → Int → Cache
-- mouseX, mouseY, selectedItemID；time10，记住当前鼠标点。
Cache.verify : Cache → Int → Int → Int → Cache

draw : OriginalForestGuideCraftGridLayout.Catalog → Cache → Input → Except String Output
-- Output.cache / Output.sprites
```

传入现有真实Catalog：它的148/3117/5322 ItemVisual尺寸分别12×20、16×20、12×20，无animation、color/alpha/glow/pulse均普通默认。函数直接复用 `itemIconScaled` context21。原版此处sizeLimit9999，现有helper为32；三种均小于32，所以两者fit都为1，无需新造通用渲染器。

`Input`：

- `mouseX/mouseY : Int`：此UI层当时的Main鼠标坐标。
- `cursorScale : Float32`：真实当前Clock.scale，不能固定1。
- `iconEnabled/iconID/iconPush/iconText/iconReversed`：最终玩家cursor字段，包括先前UI层可能取消Enabled的结果。
- `hoveringOverNPC/mouseInterface`：此方法入口的实际两项gate。
- `mouseDisplayItemIsAir`：Main.MouseDisplayItem.IsAir，含FakeCursorItem；与下项不同。
- `mouseItemType`：原始Main.mouseItem.type，含“type非0但stack0”的状态。
- `selectedItemType/selectedItemAlpha`：真实选中槽（含58 override），不无条件优先鼠标物品。

普通蜡烛hover只需要三种正ID、空Text、默认selectedAlpha0。ID0且Enabled时原版fallback实际selected type；若是三蜡烛也支持。`iconReversed`在原版只给ammo分支用，三种基础图标不会翻转，本函数同样忽略。

真实Candle帧上角定位为：

```text
offset = 10 + iconPush
center.x = float32(mouseX + offset) + (float32(hitboxWidth) * cursorScale) * 0.5f
center.y = float32(mouseY + offset) + (float32(hitboxHeight) * cursorScale) * 0.5f
```

传这个center给原版item icon helper，不能传近似mouse+16，也不能套48格的inventory绘制。明确iconID时颜色强制White，再走GetItemLight；这些三种不随essScale/Disco变色。scale跟随CursorColor，整个三蜡烛图标没有独立帧动画。

## 阶段与层级

- `Clock.update`对应完整Main.CursorColor。普通Main.DoUpdate IL086e调用DoUpdate_AnimateCursorColors，前面的gamePaused分支只跳过EmoteBubble，**不跳过此时钟**。不要按世界更新才推进，也不要每draw推进。菜单/世界间是Main全局时钟，不进世界/player存档；Root仍须核实自己的focus/minimize/FrameSkip调用次数。
- `Cache.remember`只能在真实ItemIconCacheUpdate调用点触发。普通蜡烛hover和放置都不调用它；已查全部引用是MiningTools、Buckets、WiringTools和OwnerOnlyCode的makeNPC>0分支。不能自创hover后10帧延长。
- `draw`先检查HoverNPC或mouseInterface，早退时不verify缓存。其后才Cache.verify；同记忆点不减time，偏离但≤4px每draw减1，>4px或切换selected type清0，记忆点不跟随鼠标更新。
- 生效图标需要Enabled、非0显示ID、MouseDisplayItem.IsAir；缓存显示另要求time>0且原始mouseItem.type<1。不能把这两条合并成同一个“鼠标空”。函数会返回更新cache，玩家iconID的临时swap/restore在外部无变化。
- 真正 `SetupDrawInterfaceLayers` 数组：Cursor index37 → Mouse Item/NPC Head39 → Interact Item Icon41，均UI空间。**交互图标晚于鼠标指针**，不是EndDrawing末尾仍重画指针。Root当前native/desktop.c的terria_end固定最后画指针，需由Root拆分/排队以保持这个顺序；本模块没改FFI。
- Main.MouseOversClear仍是正常DoUpdate05ab清玩家cursor字段，不是每draw清；本专项没有改这点。

## 范围

仅三蜡烛；非空MouseText、其它物品/弹药/特殊图标返回明确边界，不拿错误32px slot绘制替代。若Root尚未接其它工具的真实cacheUpdate，保持空cache并记录该既有范围；不要在本函数外随意记忆蜡烛来“补齐”缓存。

数据是完整原版Draw40/FNA与CursorColor方法执行。没有完整GPU画面/GUI交互验收，UI矩阵使用既有默认UI空间；实际全局UI scaling、指针renderer和其它UI层取消图标的效果仍由Root客户端接线验收。
