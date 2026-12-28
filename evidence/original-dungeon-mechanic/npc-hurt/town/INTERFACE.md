# TownCombat 交接接口

三个模块的现有调用参数保持兼容：`OriginalDungeonMechanic.advanceAmong` / `rescueAmong`、`OriginalForestGuide.step` 继续使用此前的签名和可选 Effects。此次前缀修复在 `OriginalTownCombat` 内，不需要改共享 Combat/Session/Desktop 调用，也没有改共享制作目录。

新增可复用查询：

```lean
OriginalTownCombat.combatWrenchPrefixes : Array UInt8
OriginalTownCombat.rollDroppedPrefix : UInt16 → UnifiedRandom → UInt8 × UnifiedRandom
```

4818使用直接从原版 `Item.GetRollablePrefixes` 读回的14项池和真实自然概率。其它物品仍委托现有 `OriginalRecipeCatalog.rollNaturalPrefix`。不是单独补抽随机数，也没有把物品55替换成4818掉落。

共享调用者应沿用已接好的顺序：NPC AI、免疫递减/重力之后，`CheckLifeRegen`，再 `GetHurtByOtherNPCs`，最后即便死亡仍执行本次移动碰撞/取帧。`OriginalTownCombat.hurt` 的返回 RNG 继续传给同刻后续槽，死亡掉落也在原NPC阶段产生。

- Guide22每刻受伤恢复计数+6；被绑123和已救124为+1。恢复计数超过180才清零并加1生命。
- `immune[255]` 是通用NPC更新先递减后的值；非零阻挡NPC接触。命中写30。
- Hit包含原有 `panic`、`dust`、`gores`、`drops`、`killed`、`deathText`、`tombstone`。`Effects.goreContext = none` 时 `gores` 是出生请求（旧接口）；传入 `some (grid, pool)` 时经 `OriginalGore.Pool.spawn` 入池并在 `Hit.gorePool` 返回，两种路径的出生位置/速度与随机流均已对原版5次死亡核对。后续 `Gore.Update` 由根线程负责，本专项未验证。
- `Tombstone.position` 是传入原版 NewProjectile 的中心坐标。原版生成后的 projectile.position 是左上角；当前采样墓碑为6×6，验证时将原版左上角加半尺寸后比较请求中心。
- `allHardcore` 控制纯模块的原版镇民墓碑路径。当前应用只接受Classic角色导入，没有Hardcore UI入口，不能据本专项宣传UI支持Hardcore。
- OldMan37仍由Guide兼容层明确跳过NPC伤害；Guide22死亡仍返回明确边界，NPCLuck/其特殊掉落未实现。

原版样本、逐阶段连续范围、负对照和剩余边界见 [REPORT.md](REPORT.md)。当前代码和接口已稳定，可由根线程重建共享应用。
