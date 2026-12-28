# Buff bar 接线接口

源码 `Lean4Terria/OriginalPlayerBuffBar.lean`。本次没有改 Desktop、Session、Health。

```lean
OriginalPlayerBuffBar.priorityBuffs (lookup : String → String) : Array Buff
OriginalPlayerBuffBar.frame (catalog : Catalog) (state : State) (input : Input) : Except String Output
```

`Catalog` 提供已从本机 XNB 载入的 `OriginalForestChatLayout.Font` 两份字体与 Buff 元数据。字体名应为 `Fonts/Mouse_Text`、`Fonts/Item_Stack`。`priorityBuffs lookup` 使用本机语言提供器的10个 BuffName / BuffDescription 键建立2、23、24、48、396的元数据，均为32×32。贴图为对应的`Images/Buff_<id>`，396键名是`ManaHeat`，显示名Mana Surge。当前Desktop既有`ResidentResources.load`循环会随priorityBuffs加载并检查新图标尺寸，无需另外列举资源。不打包贴图或字体。

`State` 只有44个按槽保存的 alpha，默认0.4。放在 Scene 中按绘制帧保留；不是 Health 或角色存档字段。`Input` 传当前44槽 types/times、UI空间鼠标与窗口尺寸、背包开关、EquipPage、mapStyle、Main.mH对应的mapOffset，以及鼠标右键与释放沿。thickMouse默认true，holdingItem、honeyWet和mouseTextColor按实际绘制状态传。UI scale 1 已对照，其他倍率尚未动态验收。

接线顺序：

1. 调 `frame catalog scene.buffBar input`，保存 `output.state`。本函数完全不减 Buff 计时。
2. `output.mouseInterface` 与其他 UI 的鼠标捕获取或，避免图标悬停时触发世界物品操作。
3. 本地取消已按原版顺序模拟，`output.types/times` 是最终槽数组。把它们写回 Health 一次即可；或按 `.removeBuff slot` 调同一个原版 DelBuff helper 一次。**两种方式选一种，勿重复删除。** 保留 Health 本帧已产生的状态标记。
4. `.menuTick` 对应原版 SoundID 12。23/24 是 debuff，不发取消事件；2/48/396 可取消，蜂蜜接触时后续重施加由已有 Health 负责。
5. `output.sprites[0:tooltipStart]` 在 Buff 栏层画，`[tooltipStart:]` 在鼠标提示层画，调用已有 `OriginalDesktopDialogue.drawSprites` 即可。`output.texts` 是核对和审查用的字体参数，已经包含在 sprites 中，勿再绘制一次。
6. `output.tooltip` 含 slot、buff、name、description、noOverride。关背包的提示按原版 noOverride=true；装备页为false。多 UI 提示的竞争行为本轮只读取了原版调用参数，未动态合测。

布局是原版实际分支。背包关闭，11列，起点(32,76)，横距38、纵距50。背包打开时，只有 EquipPage=2 的宠物/坐骑等装备页显示此栏；其余装备页不显示。该页从右往左按列排列，起点(screenWidth−84,421+mapOffset)，间隔46，每列3–6个，取决于screenHeight和mapStyle。Classic没有额外饰品栏的这条布局已对照。

## 396动态说明输入

`Input.manaHeat : Float32 := 1`新增可选字段，保持旧调用可编译。根线程应在Scene.controlBuffBar构造Input时传**当帧实际Player.manaHeat**；默认1只适合无增幅状态，不能用剩余buffTime直接代替。该UI字段不保存或更新玩家效果，也不改变Health/Session游戏时序。

原版`Main.GetBuffTooltip`在396时追加`(int)(Math.Ceiling((double)(manaHeat * 100f))-100d)`和`%`。`description`函数保留Float32乘法，再提升Float64取Ceiling的次序；原语言描述末尾的空格必须保留。Float32的1.2f实际显示21%，1.1f显示10%，已以原版动态字形核对。右键取消后读压缩后的槽，提示也按同刻最终状态计算。

真实元数据：debuff=false、buffNoTimeDisplay=false、BuffTextHandlers不含396，故可取消、tick>2时显示通常计时、无需特殊图标下文字handler。UI不递减计时；由调用者提供真实44槽，取消结果照原有约定写回一次。

原版`ResetEffects`把manaHeat设1；`TryApplyManaHeat(damageBonus,seconds)`写latestManaPotionDamageBonus和seconds*60的latestManaPotionDuration，非零时AddBuff396；`UpdateBuffs`再按实际字段累加。实际拾星调用及前后状态由共享Session/PlayerRandom所有者接线，不能把此UI专项当成这些游戏机制也已验证。[GetBuffTooltip](mana396/Main.GetBuffTooltip.il) · [TryApplyManaHeat](mana396/Player.TryApplyManaHeat.il) · [UpdateBuffs](mana396/Player.UpdateBuffs.il) · [ResetEffects](mana396/Player.ResetEffects.il)

当前注册并动态核对的是2/23/24/48/396。其他普通状态可由调用者补充经核对的Buff元数据；缺元数据时仍返回Except.error，不忽略未知Buff。除396外的动态tooltip、其他BuffTextHandlers、宠物/坐骑取消、旗帜列表等未覆盖分支不能只填静态字符串后声称一致。
