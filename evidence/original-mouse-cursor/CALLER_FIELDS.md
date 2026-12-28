# 邻接UI缓存字段：只读原CIL事实

源是最终私有desktop副本（1.4.5.8），`field-writes.txt` 列出了全程序集这几个字段的
直接stfld/stsfld；对应完整方法保存在 `pointer-b6qbb_v6/*.il`。这是源码阶段审计，
不是整个UI绘制循环的动态验收。没有修改Root共享caller。

## currentNPCShowingChatBubble

全部三个写入点：

- `Main..ctor` IL005f：初始化−1。
- `Main.HoverOverNPCs` IL0425：写当前NPC槽位。普通路径此前已命中鼠标/NPC框，
  NPC active且非shimmer透明；townNPC或105/106/123/354/376/579/453/589满足
  Simple可达范围，或对应smart genuine命中；ownedProjectile651/stinky/mouseInterface
  可取消候选，dead也阻止写。完整例外与框修正在原CIL，不声称原有Talk helper覆盖全部。
- `Main.DrawInterface_1_1_DrawEmoteBubblesInWorld` IL0054：若旧slot!=-1，先在IL0049
  DrawNPCChatBubble(slot)，随后无条件设−1。不是Main.MouseOversClear或每update重置。

普通层序：Emote Bubbles index2消费旧slot并清；晚些MouseOver index40执行
`DrawInterface_39_MouseOver → DrawMouseOver → HoverOverNPCs`，写新的slot，供下一Look读取。
如果该layer/DrawInterface根本没执行，不能模拟一个无条件“每draw清slot”。
DrawMouseOver在IL034f把HoveringOverAnNPC=false，随后IL0356调用HoverOverNPCs；后者
合格候选在041e置true、0418给noThrow4，0425才写chat slot。Emote清slot并不等于清Hovering。

## HasInteractableObjectThatIsNotATile

全部直接写入点：

- Main.cctor IL1c21：初始false。
- `Main.DoDraw` IL127f：spriteBatch.End(1279)后写false，接着SortDrawCacheWorms(1285)
  与后续projectile等绘制；本方法更晚的DrawInterface在1afb，mapFullscreen会跳过它。
  不是每update，也不是简单的UI draw结束清理。
- true：`TryInteractingWithVoidLens`009f、`TryInteractingWithMoneyTrough`009f、
  `TryDespawningProjectile`0127、`TryPetting`00b5、
  `AHoverInteractionChecker.AttemptInteraction`009f。

这些true分支先做对象可交互/范围与hover检查，通常是
`(actualHover || SmartInteractProj==projectileSlot) && !lastMouseInterface`；
AHoverInteractionChecker允许其虚方法覆写hover状态。VoidLens/MoneyTrough/Petting
还在gamePaused/gameMenu时早退。各方法的完整特殊对象条件保留在CIL。
条件成立后即写true，不要求本刻右键成功；该布尔也会影响后续Player.Look早退。

**HoverOverNPCs没有给HasInteractableObjectThatIsNotATile赋值。** 不应把
Talk.hover.effects.hovering同时映射给它；普通NPC hover给chat slot/Hovering即可。
尚未支持的projectile/通用object交互应保持明确范围。

## MouseText对raw鼠标物品的阶段影响

`Main.DrawInterface_33_MouseText` 入口0000..0013：若原始Main.mouseItem.stack<=0，
把同一对象.type设0；没有以FakeCursorItem或MouseDisplayItem替代这项清理。
随后若hoverItemName非空且MouseDisplayItem.IsAir，在IL0048清cursorItemIconEnabled。

SetupDrawInterfaceLayers中的真实顺序/空间：

| index | layer | space |
|---|---|---|
| 2 | Emote Bubbles | World |
| 34 | Mouse Text | UI |
| 37 | Cursor | UI |
| 39 | Mouse Item / NPC Head | UI |
| 40 | Mouse Over | World |
| 41 | Interact Item Icon | UI |

因此InteractIcon的`mouseItemType`输入是上述draw清理之后的真实rawtype；
MouseDisplayItem.IsAir仍是另一项输入。若生产继续保留typed-empty raw mouseItem直到
update结束，就不能把rawtype缓存路径说成完整draw caller已对齐。Root已有的
单mouseItem/58镜像属于既有边界，本专项不重构它。

Setup原CIL副本保存在 `borrowed-SetupDrawInterfaceLayers.il`，来源为先前相同desktop SHA。
