# 蜡烛放置预览的 cursor 写入接口

正式源码 `Lean4Terria/OriginalCandlePlacement.lean`，namespace
`Lean4Terria.OriginalCandlePlacement`。本次只新增 `CursorIconInput` 和
`enableCursorIcon`；`advance`、破坏/支撑规则和旧证据不变。Root 拥有
Session/Desktop 接线，专项未修改它们。

```lean
structure CursorIconInput where
  body : OriginalPlayerCollision.Body
  item : UInt16
  target : Option OriginalMining.Cell
  ownerCodeReached : Bool := true
  noBuilding : Bool := false
  tileTargetDesired : Bool := true

enableCursorIcon : CursorIconInput → Bool
```

返回的是 **写 true 的请求**，不是 cursor 最终状态：

```lean
let request := OriginalCandlePlacement.enableCursorIcon input
let cursor := { cursor with
  cursorItemIconEnabled := cursor.cursorItemIconEnabled || request }
```

不可重建/清空 cursor：原版此处不写 ID、Text、Push、Reversed，也不写 noThrow。
例如先前 hover 已写 ID148，随后拿着 Shadow Candle 进入放置代码，ID148 仍保留。
从 MouseOversClear 开始只有本预览写入时，ID 保持0，绘制阶段回退当时实际选中物品。

## 各参数的真实阶段

- `body`：**ItemCheck 当时的位置，普通 movement 后**；不同于更早 Look 阶段的位置。
- `target`：真实 raw Player.tileTargetX/Y。即使 mouseInterface 或其它输入过滤让
  实际放置工具的 target 为 none，原版预览仍可能读取范围内的 raw target。
- `item`：ItemCheck IL0783..07a3 `TurnToAir` 后、OwnerOnly/PlaceThing 前的选中物品类型。
  本项目 `advance.stack` 正好保留这个普通 candle 语义：刚消耗最后一根时仍
  `some {count:=0}`，动画尚未结束，预览继续；空堆在本次动画减到0时变 none，传 item0。
  调用方应在后续归还/替换/清除 cursor 槽前保存这个类型。
- `ownerCodeReached`：本刻确实执行 `ItemCheck_OwnerOnlyCode` 的事实，默认值只是普通
  无挂载本地路径的便利值。完整 caller 的 CCed（frozen/webbed/stoned）在0028早退。
  普通路径还需 local、!JustDroppedAnItem、IsAllowedToHoldItems。ItemCheck末尾会在
  animation0 时清 JustDroppedAnItem，**不能用最终字段反推此前的 gate**。
  active mount 的 dismountsOnItemUse 可通过19bf→19e9补调 OwnerOnly，调用方若支持
  该挂载路径，仍可传它的真实布尔结果；本专项没有实现挂载。
- `noBuilding`：PlaceThing IL003b..0042 的真实值。true 时在 Tiles 调用前返回。
- `tileTargetDesired`：真实 SmartCursorHelper.TileTargetDesired()。普通未锁定
  `_lockedContinuityCoords` 返回 true；存在锁定值时，仅 SmartCursorShowing 且
  tileTargetX/Y 等于 Main.SmartCursorX/Y 才为 true。此方法不另查 usingGamepad。

范围与 `advance` 的现有普通分支相同：三蜡烛、tileBoost/blockRange0、默认5/3范围、
普通键鼠。不要把其它物品或扩展范围也当作已支持。

## 写入顺序

实际调用是 ItemCheck →（held light /其它效果）→ OwnerOnly → PlaceThing → Tiles。
Tiles 先检查 createTile>=0、Simple reach、TileTargetDesired，再在 IL004f 写 true。
然后才检查 allowPlacement、目标占用/液体、itemTime、animation、controlUseItem、
TileObject.CanPlace/真正放置。上述后续条件都不能成为本 adapter 的 gate。

`mouseInterface`、`noItems`、mouseItem 是否为空、按钮是否按着、是否放置成功，
均不额外限制此写入。Draw40 自己仍有 mouseInterface / MouseDisplayItem 等显示 gate，
它们不等于这次玩家字段的写入条件。

Main.MouseOversClear 留在真实 update 前；Look 的 hover 写入留在较早的阶段。
本 helper 在 ItemCheck 时叠加 true，不替代 clear/hover，也不在 draw 时重算玩家字段。

## 验证与归属

`probe-2_can197/native.json`：154次完整 ItemCheck、12次完整 PlaceThing_Tiles，
共92次原版预览字段写入；原版完整方法的 entry/写入 counter 为只读观察。
三蜡烛、空堆、动画终点、UI、越界、禁止建筑、CCed、local、允许持物、丢物、
占用/熔岩、smart continuity，以及保留其它 hover 图标均通过。

8个生产源码变异全部成功编译且在原版记录上被检出。16-job 正式模块编译通过。
完整 ItemCheck 也执行既有手持光/动画随机数，不能宣称它零抽数；12个独立 Tiles
调用的56项随机表与游标都保持不变。详见 REPORT、replay.log、mutation-results.json。

本轮不接共享 caller，不声称此前11条生产回放已经全部通过，也无 GUI/打包验收。
后续由 Root 用原清单重跑，确认本 adapter 消除了8条 preview 首差并保持原断言。
