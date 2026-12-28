# 蜡烛交互：独立调用合同与可采用提案

正式路径由Root/Claude根会话协调；本会话**没有接入共享Session/Desktop**。因收到避免双写的协调要求，后续仅维护本目录。

- `OriginalCandleInteraction.reference.lean`：最初创建正式模块时的精确副本，SHA256 `cdf7e419a256eedb732bd4f2021301533120d648abd0723af168b0ed232829d6`，保留来源，不覆盖。
- **可采用版本** `OriginalCandleInteraction.proposed.lean`：namespace仍为 `Lean4Terria.OriginalCandleInteraction`，SHA256 `ea135b6cf48d773f093fdd955f919e5a95b4daffda991c16f50b77626b0dcfd7`。
- 独立编译/回放的同逻辑版本 `Reference.lean`：namespace `Lean4Terria.CandleInteractionReference`，SHA256 `b1c29c6ec6b02770a73cec419c3c877d219979fadf2cf52a0464edbabb22a4c0`。
- 与最初版本的代码差异：`proposed-vs-original.patch`。增加gamepad空文本时清icon尾部、cursor Text/Push持久字段、早期cooldown及MouseOversClear的玩家字段辅助函数。

## 数据与接口

```lean
structure Point where x : Int; y : Int
structure Tile where active : Bool; type : Nat; frameX : Int
structure State where
  releaseUseTile : Bool := false
  tileInteractAttempted : Bool := false
  tileInteractionHappened : Bool := false
  noThrow : Int := 0
  cursorItemIconEnabled : Bool := false
  cursorItemIconID : Int := 0
  cursorItemIconText : String := ""
  cursorItemIconPush : Int := 0
  quickGrappleCooldown : Int := 0
  lockTileInteractionsTimer : Int := 0

beginUpdate state localPlayer mapFullscreen : State
clearMouseOver state : State
look state input : Output       -- Output.state 与 Output.edit : Option Edit
endUpdate state mouseInterface : State
```

`look` 的Input包含：真实Look入口body、raw tileTarget、tileAt、已经CopyInto/其它玩家阶段过滤过的controlUseTile，local/net/map/bestiary/paused、smart NPC/proj/tile目标、gamepad/NPC悬停、聊天气泡/非地块交互拦截、WiresUI.Open、ownedProjectileCounts651、实际tileRangeX/Y。普通键鼠默认值已给出；没有把不支持的真实NPC/smart/UI完整流程误称为已接入。

成功只返回一格frameX编辑，caller保留该格其它字段并写回正式terrain。三种49/372/646对应图标148/3117/5322；正frame减18，零/负frame加18，按Int16保存。普通0↔18，不能把其它frame硬吸附为0/18。没有播放声音或抽随机的输出：完整原版方法实测两者均不发生。原版另发送SendTileSquare网络消息；当前普通单人只需要地形写回。

## 按原版阶段接线

1. **普通Main.DoUpdate IL05ab** 调用MouseOversClear，早于UpdateUIStates。提案 `clearMouseOver` 仅复制其中玩家cursor字段的清理，保留noThrow、release、attempt/happened；Main鼠标文字缓存/sign全局的清理不归此State所有。不是“每次draw入口都清”。
2. **Player.Update IL0267..0295，在dead guard之前**：仅local更新quickGrappleCooldown。fullscreen map时置3，否则正值减1，零/负值不变。`beginUpdate` 对应这个片段。
3. **初始dead guard0b47..0b61**：已死则UpdateDead后return，不执行本次drop、Look、ItemCheck或endUpdate。通过guard后普通Update再无中途return，当刻后续Hurt/regen造成死亡也不能据此省略所有晚期阶段。
4. CopyInto的MouseRight只有在 `!player.mouseInterface && !Main.blockMouse && !ShouldLockTileUsage() && !InBuildingMode` 时写controlUseTile。ShouldLockTileUsage是 `LockGamepadTileUseButton && UsingGamepad`。此时的mouseInterface来自调用链当时值，不能直接等同Main.mouseRightRelease。
5. **dropItemCheck IL166d** 在hover之前。仅在真正执行dropItemCheck时，inventory关闭先把noThrow清0，再对正值减1；打开时只减1。忙碌动画可跳过该方法，不能无条件每tick减。鼠标丢物若消费了右键，还会清releaseUseTile和Main.mouseRightRelease。要把此结果保留到Look。
6. **raw tileTarget IL1c1b..1cd1** 来自 `(Float32(mouse)+screenPosition)/16` 的截断；倒重力反转Y；随后各轴clamp到 `[5,maxTiles−5]`。mouseInterface不会把它清空。工具target=None不能拿来替代该原始目标。
7. **GrabItems IL6b2e后、LookForTileInteractions IL6b34** 调用 `look`。**普通步行的范围使用此刻移动前body**：普通Dry/WetCollision及SlopingCollision在8bxx..8c6b，晚于Look；不能传最终post-collision body。绳索/坐骑等更早直接改位置的特殊路径仍应按真实Look入口body，不能声称所有特殊移动都等价。
8. Look先选择smart tile（Genuine且NPC/Proj均−1），使用Simple范围（默认5/3，cap20，TB0），active才Check。hover只在候选等于raw tileTarget时写noThrow2和图标；智能选择别格仍可toggle而没有hover效果。actuated不排除。WiresUI.Open或ownedProjectile651>0只阻止Use，不阻止hover。
9. `tileInteractAttempted` 是过滤paused/gamepad NPC后的controlUseTile；**旧releaseUseTile为true时才清tileInteractionHappened**，不是每tick清。Use还必须有releaseUseTile；成功置happened=true、quickCooldown3，但不立刻把release置false。旧happened可在松开第一刻继续保留。
10. **NPC collision7186/CheckDrowning7270；ItemCheck_ManageRightClickFeatures8e47；ItemCheckWrapped8e4e** 都在Look之后。ItemCheck内部EmitHeldItemLight0852。不要在ItemCheck放下蜡烛后再补做一次当刻hover；真实新放置蜡烛下刻才被Look看到。
11. **UpdateReleaseUseTile IL8ebe** 在ItemCheck后调用 `endUpdate`：基础为 `!tileInteractAttempted`，但正lockTimer且旧release=false时保持false；mouseInterface也强制false；最后才把正lockTimer减1。不能只用物理rightRelease判定“刚按”，也不能在鼠标停UI时重装release。

提案look/endUpdate已通过65段286对完整原方法调用；辅助begin/clear是明确CIL转译，并由完整Player.Update中的3→2→1→0观察支持，未把所有辅助参数分支算作另一个完整动态矩阵。完整共享Session接线、GUI绘制和实际smart/NPC/UI系统仍由Root验收。
