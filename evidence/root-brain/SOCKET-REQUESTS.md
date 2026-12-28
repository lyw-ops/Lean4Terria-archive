# 挂接点申请（B → A）

格式：`## Sxx 标题` / 申请方 / 目标文件与位置 / 调用与签名 / 原版顺序依据 / 状态（OPEN → DONE @ 提交或行号）

## S01 原版光照运行时替换 lightAt 与 sceneClock 相位
- 申请方：主会话 B（2026-11-20）。模块 `Lean4Terria/OriginalLightingRuntime.lean`（+`/Tables.lean`），接口 `.lake/main-b/lighting/INTERFACE.md`。联合原版对照 0 mismatch（arm64+x86_64），证据同目录。
- `OriginalSession.lean`：
  1. `State` 加字段 `lighting : OriginalLightingRuntime.Runtime`（`create` 的三个 Guid hash 与 `scanRandom` 种子由 A 定策略并写明；原版不可复现）。删去 `sceneClock` 的相位用途：引擎 `_state` 是唯一相位计数（INTERFACE 要求不得双计数）。
  2. `enterClient`：`sceneClock.mapDelay := 2` 改为 `lighting.statics.mapDelay := 2`。
  3. `State.lightTiles camera`：改为 `OriginalLightingRuntime.lightTilesAt state.lighting world globals ⟨camera.position, camera.size⟩`；`.ok (rt, o)` 存 rt，`o.updateSceneMetrics` 为真时紧接着 `mainUpdateSceneMetrics camera`（相位 1 只做这一件事，顺序等价）；`.error f` 视为致命（原版 worker 异常崩溃），写入 stopped/boundary，不得替代。
  4. `drawLighting` 的 renderNow 两次额外调用：`renderCount := 99` 改写 `lighting.statics.renderCount`。
  5. 每次更新末尾（`dustLights` 生成后）：先对 `heldItemLights` 逐个 `addLightAt rt gamePaused 0 (pos.x, pos.y) r g b`，再对 `dustLights` 逐个 `addLight rt gamePaused 0 x y r g b`（Player.Update 先于 Dust.UpdateDust；原版 AddLight 在调用时立即入队 `_perFrameLights`）。
  6. `World`：`{ terrain := state.terrain, frameOf := <Desktop 的 foregroundFrame/terrainFrame> }`；`Globals` 按 INTERFACE「Producers」逐项从现有状态取（`tileColor := tileColorOfSkies` 取 SetBackColor 之后、大气透明之前的 ColorOfTheSkies，即 `OriginalForestSkyLighting.Lighting.beforeAtmosphere`）。现有 producer 缺的字段（liquidAlpha、jellyfishCageMode、disco、globalTimeWrappedHourly 等）需 A 接到真实 Main 静态量所有者，不能填默认值；暂缺时请在该字段注明 boundary。
- `OriginalDesktop.lean`：`lightAt` 的全部调用点（1109/1157/1269…2437 行）改为 `OriginalLightingRuntime.packedColor scene.state.lighting x y`（fullbright 分支保留）；渲染读取的是 active map，只在相位 3 Present 时变化。`packed`（rain 用的 ABGR 顺序）同样从 packedColor 转换。
- `OriginalDesktop.lean` 雨与水尘（A 本轮新加，Root 转达，2026-11-20 补充）：两处都换成 `OriginalLightingRuntime.packedValue scene.state.lighting x y`，它直接返回 FNA `Color.PackedValue`（A<<24|B<<16|G<<8|R），不再需要手写字节重排：
  - `drawGuideDust` 里给 `OriginalWaterDust` 用的 `packedLight`（现 1548–1550 行，lightAt 后接字节重排）；
  - 主绘制里传给 `weatherState.drawRain` 的 `packed`（现 2436–2438 行）。`drawRainSprites`（1611 行）只转换 `sprite.color`，它的颜色来自这个 `packed`，换掉源头后这里不用改。
  - 1576–1578 行（注释写着 "lightAt is still the existing depth approximation"）及其余全部 lightAt 调用点同样切换，切换后删除 `lightAt`。
- `Lean4Terria.lean`：`import Lean4Terria.OriginalLightingRuntime`（Session import 后自动进入）。
- 原版顺序依据：`Lighting.LightTiles` IL 100666294（render=true → UpdateGlobalBrightness → ProcessArea）、`Main.DoDraw` IL_039e/03a8/0eac、`Main.GetAreaToLight` 100667233、`Lighting.GetColor` 100666309、`AddLight` 100666298/299/302、`ApplyColorOfTheSkiesToTiles` MethodDef 3922（DoDraw IL_0735，SetBackColor 之后、UpdateAtmosphereTransparencyToSkyColor 之前）。
- 状态：DONE @ Lean4Terria/OriginalSession.lean（B-ZONE lighting-import、lighting-state、lighting-seeds、lighting-draw、lighting-black-fade、lighting-update-statics、lighting-add-lights、lighting-enter），Lean4Terria/OriginalDesktop.lean（B-ZONE lighting-draw-light、lighting-scene、lighting-draw-globals、lighting-seeds-desktop；`lightAt` 已删除），Lean4Terria.lean（B-ZONE lighting-import），death-runtime/DeathReplay.lean（B-ZONE lighting-replay；compareLight 读 runtime 的 _state/renderCount/mapDelay）。回归 dev 80/85（非通过的 5 个与已知完全相同：death_lava_coins t15、night_zombie_contact t38、night_surface_spawn t49、time_dusk t49、luck_contact_bones_long t264 cursor），无光照 fault；全量测试通过。种子策略与 Globals 逐项 producer/boundary 见 .lake/forest-desktop-integration/socket-runtime/NOTES.md（A，2026-11-20）

## S00 TestsPlayer 独立测试 exe
- 申请方：主会话 B。`lakefile.lean` 加 `lean_exe «tests-player» where root := `TestsPlayer``（B 的回归入口，文件由 B 写）。在 B 交付 TestsPlayer.lean 之前不需要处理。
- 2026-11-20 B 已交付 `TestsPlayer.lean`（导入 B 的四个模块；12 项以原版录制值为期望的回归检查，私有构建 `.lake/main-b/tests/build-t2` 通过）。请加 `lean_exe «tests-player» where root := `TestsPlayer``。
- 状态：DONE @ lakefile.lean `-- BEGIN B-ZONE tests-player`（A，2026-11-20；`lake build tests-player` 通过，`lake exe tests-player`：12 checks passed）

## S02 物品动作分发：镐（MiningTools）与快捷回血/回蓝（HealingPotions）
- 申请方：主会话 B（2026-11-20）。模块 `Lean4Terria/OriginalPlayerActions.lean`，接口 `.lake/main-b/actions/INTERFACE.md`。叶语料经适配层重跑：镐 4544/4544 + 680/680，药水 467 场景全过。
- `OriginalSession.lean` `useSelected`：在 `copperPickaxe` 分支之前加 `match OriginalPlayerActions.actionOf stack.item with | .pickaxe p => …usePickaxe…`。前提：把 `miningHits`/`swapHits`/`hammerHits` 统一为一张 `OriginalHammerForeground.HitTile`（原版 `Player.hitTile` 只有一张；MiningTools 叶明确要求共享）。`outcome.unsupported` 时（目标为箱子/银行/墓碑/树等）在任何改动之前转给现有 owner，不能接受半截结果。事件按序播放，不得重新抽随机。铜镐可暂留旧路线，统一 HitTile 后再切。
- `OriginalSession.lean` Player.Update：在 `isOperatingAnotherEntity` 清控制位之后、`controlCreativeMenu` 之前（IL_0d87..0dd3）调用 `OriginalPlayerActions.quickKeys`；State 需要 `releaseQuickHeal/releaseQuickMana` 两个字段（新角色初值见原版 Player 构造，B 可再核），按键来自桌面输入（H/B 默认键位，A 的 Desktop 输入层）。`HealingPotions.Player` 由 Session 现有生命/魔力/背包/个人银行/延迟/Buff 组装，`Rng` 用现有 `OriginalPlayerLiquidHealth.Rng` 与 CombatText 通道。
- 原版顺序依据：`Player.Update` IL_0d87..0dd3（`.lake/original-mining/1.4.5.8/il/Player.Update.il` 1209–1237 行）；ItemCheck 调用配方见 MiningTools INTERFACE「How to call it」。
- 状态：DONE @ Lean4Terria/OriginalSession.lean（B-ZONE actions-import、actions-client-keys、actions-hit-tile、actions-state、actions-hit-adapter、actions-pickaxe、actions-dispatch、actions-quick、actions-potion-delay、actions-quick-keys、actions-potion-sickness、actions-update-reset），Lean4Terria/OriginalDesktop.lean（actions-hit-cracks、actions-desktop-keys），death-runtime/DeathReplay.lean（actions-replay-keys）。miningHits+hammerHits 合并为 State.hits（Player.hitTile）；swapHits 原版是 Player.hitReplace，单独保留；HitCache 旧 owner 经 hitCacheOf/adoptHitCache 读写。铜镐保留旧路线（其非普通目标需要旧 owner，且无 session 录制覆盖铜镐打普通块），铁/金/梦魇镐走 usePickaxe，unsupported → npcBoundary（旧 owner 按铜镐参数写，不能代路由）。quickKeys 在 IL_0d87 位置，releaseQuickHeal/Mana 初值 false（ctor 不写）。回归 dev 80/85（同 5 个已知），全量测试通过，tests-player 12 checks passed。未决：native/desktop.c 无 Item_2/Item_3 声音，quickSounds 未提交播放。详见 socket-runtime/NOTES.md（A，2026-11-20）

## S03 统一投射物池与弓
- 申请方：主会话 B（2026-11-20）。模块 `Lean4Terria/OriginalProjectiles.lean` + `OriginalPlayerActions.useBow`，接口 `.lake/main-b/projectiles/INTERFACE.md`。BowUse/PlayerArrows 叶语料经池重跑全过，新增原版多箭语料 3 例 10 支箭全过。
- `OriginalSession.lean`/`OriginalCombat.lean`：
  1. State 加 `projectiles : OriginalProjectiles.Pool κ`（κ = Combat 现有的投射物类型：刺击、向导箭、墓碑），`slotGenerations` 随进程/世界保留（原版从不重置）。
  2. Combat 现有投射物迁入：每个 `NewProjectile` 调用改为 `Pool.newProjectile`（`.other info value`），更新改为 `Pool.update` 的 `World.updateOther` 回调；原版 Main.UpdateProjectiles 只有一条槽号升序循环，现在刺击/向导箭/墓碑各自的循环需合并为这一条。
  3. `useSelected`：`actionOf stack.item = .bow b` → `useBow`（玩家 UpdatePlayers 流），把 `output.state` 存回玩家，`unsupportedSpawn` 非空时写 boundary。
  4. 投射物阶段（Main.DoUpdateInWorld：Players → NPCs → Projectiles）调用 `Pool.update`，`ctx.text` 用真实 CombatText 通道，`World.applyHit` 把 NPC 写回 Actor 槽并处理掉落，`Event.unowned` 时停在 boundary。
- 原版顺序依据：PlayerArrows/BowUse INTERFACE「调用顺序」；`NewProjectileSetup`/`FindOldestProjectile`；Main.UpdateWorld_Projectiles。
- 状态：DONE @ Lean4Terria/OriginalCombat.lean（B-ZONE projectiles-import、projectiles-kind、projectiles-slot-info、projectiles-pool、projectiles-access、projectiles-wooden-arrow、projectiles-headless-loop），Lean4Terria/OriginalSession.lean（projectiles-state、projectiles-slot、projectiles-bow、projectiles-dispatch、projectiles-release），Lean4Terria/OriginalDesktop.lean（projectiles-draw）。Combat.projectiles 改为 OriginalProjectiles.Pool Projectile（.other info p；NewProjectileSetup/FindOldest 分配，slotGenerations 不重置，Guide 箭沿用旧槽 direction）；投射物阶段为一条 Pool.update 升序循环，updateOther 回调跑原刺击/向导箭/墓碑逻辑；弓射出的木箭重新以 Projectile.woodenArrow 放回同槽同代，在回调中用同一 OriginalPlayerArrows.step 与 session 的 NPC/粒子/CombatText 状态更新（避免池内部线程化的 dust/text 与 session 分叉）。useBow：unsupportedSpawn、unowned、可闻的弓音（Main.rand 音高夹在叶的抽取之间）→ boundary。回归 captures-2 84/85（仅 death_lava_coins），全量测试与 tests-player 通过。详见 socket-runtime/NOTES.md（A，2026-11-20）

- 状态补充（B2，2026-11-20）：弓音分割点与箭命中音已在区内接好（见文末 B2 自改记录），UNBUILT；Item_5 播放等 A 的 native voice。
## S04 武器数值（WeaponStats）进入实际持有物与伤害
- 申请方：主会话 B（2026-11-20）。`OriginalPlayerActions.weaponItem/bowFor/weaponNumbers`。验证：BowUse 语料改由 `bowFor`（SetDefaults+Prefix）生成弓数值并逐项比原版（含前缀 17、65），27 例全过；负控 3/3 检出。
- `OriginalSession.lean`：背包/快捷栏里的武器实例按存档前缀字节经 `weaponItem type prefix Main.rand` 实现（有效前缀不抽随机；被拒前缀会重掷，返回的 rng 写回 Main.rand）；弓走 `bowFor` 后交 `useBow`；`BowUse.Frame.stats` 用 `OriginalWeaponStats.Stats.ofEffects`（装备更新结果）再叠 buff/手套等字段。
- `OriginalCombat.lean`/StarterMelee：近战命中伤害、暴击、击退改为 `weaponNumbers stats item`（GetWeaponDamage/Crit/Knockback）。注意：`weaponNumbers` 本身是 WeaponStats 叶函数的直通，B 没有另做原版会话级对照；叶的 stats 语料覆盖了 1719 刻装备统计，Root 复核指出魔法/远程暴击接线 (effects-minion-crit) 是覆盖缺口。
- 状态：DONE @ Lean4Terria/OriginalSession.lean（B-ZONE weapons-numbers、weapons-melee、weapons-equipment-flags、weapons-ranged-crit），Lean4Terria/OriginalCombat.lean（weapons-stab-crit、weapons-use-crit）。持有武器实例 = weaponItem(type, 存档前缀字节)；近战（3507/24）伤害/暴击/击退改为 weaponNumbers(Stats.ofEffects 装备结果)，刺击 CritChance 存 Combat.stabCrit；被拒前缀原版在读角色文件时用菜单线程的全局 Main.rand 重掷——session 不知道该流状态，故记 boundary、不重掷；影响武器数值的 buff（声明列表）→ boundary。魔法/远程暴击来自装备（effects-minion-crit）是覆盖缺口：魔法暴击无消费者，远程暴击只给弓箭用且在 equipmentBoundaries 标注未覆盖。回归 captures-2 84/85（7 个近战录制全过，无差异字段），全量测试与 tests-player 通过。详见 socket-runtime/NOTES.md（A，2026-11-20）

## S05 角色盔甲/头发/身体绘制层
- 申请方：主会话 B（2026-11-20）。模块 `Lean4Terria/OriginalPlayerDrawRuntime.lean`（+`/Tables.lean`），接口 `.lake/main-b/playerdraw/INTERFACE.md`。六份原版语料经运行时 context 全过（与叶一致）。
- `OriginalDesktop.lean` 角色绘制（审计 R21：1188 行 walking tick/4 选帧、1215 行工具角度硬编码处）：普通无坐骑玩家的腿/躯干/头部改为 `OriginalPlayerDrawRuntime.drawArmor (context scene.state.lighting screenPos eyelidSize) equipment player drawPos 0`，按返回的 `DrawData` 顺序绘制（Tex 标识 → 已加载贴图；colour/rotation/origin/scale/effect 原样）。`eyelidSize` 取真实加载的 `Players[skin,15]` 贴图尺寸。`OutOfScope` 时退回现有路线并记 boundary，不能当作已覆盖。前置：S01（光照运行时进入 Session）；玩家姿态帧 `bodyFrame/legFrame` 仍来自 A 现有的帧动画（PlayerFrame 其余部分不在叶内）。
- 状态：DONE @ Lean4Terria/OriginalDesktop.lean（B-ZONE playerdraw-import、playerdraw-texture-size、playerdraw-scene、playerdraw-armor、playerdraw-route、playerdraw-call；另 actions-quick-sounds），native/desktop.c（playerdraw-texture-size：terria_original_loaded_texture_size 取真实加载尺寸；quick-potion-voices：Item_2/Item_3），Lean4Terria.lean（playerdraw-import）。活着的普通玩家腿/躯干/头部走 drawArmor（drawPosition = position + (0,gfxOffY)，shadow 0，依 DrawPlayerFull IL_0876..08d5）；OutOfScope、染料、饰品槽、石化、闪烁中、无法如实渲染的层 → 旧路线 + Scene.playerDrawBoundary（变化时写 stderr）。死亡/手持物品/无坐骑/无手臂/无残影仍走原路线。回归 dev 82/85（不过：death_lava_coins t15 未变；night_zombie_contact 与 luck_cave_scan 停在协调者新 L4 地下刷怪分支的 “Main.halloween unknown”，非 S05 所致），全量测试与 tests-player 通过。详见 socket-runtime/NOTES.md（A，2026-11-20）
- S01 补充（B，2026-11-20）：光照 Globals 的 producer 缺口已在 B 文件 `OriginalLightingRuntime/Statics.lean` 补上并原版验证（demonTorch=DoUpdate_AnimateTileGlows、shimmerDarken=SceneState.UpdateShimmer、timeForVisualEffects）。调用位置：TileGlows.update 在 DoUpdate IL_0873（每次更新）；Shimmer.update 在 DoUpdateInWorld_Inner IL_0236 的 SceneState.Update→ApplyVisuals 内（之后清 skipTransitions）；stepTimeForVisualEffects 在 DoUpdate IL_08cc。仍无 owner：`jellyfishCageMode`（只由 Main.AnimateTiles_CritterCages 写，8493 行 IL、每次更新 218 处 Main.rand；属于世界模拟 RNG，需 A 或 Root 指派整段转译，否则 Session 的 Main.rand 流本身也与原版不一致）。另：HeldItemLight 的 ambient demonTorch 默认 0，原版 .cctor 为 1f。

## S06 增益药水（PotionBuffs）
- 申请方：主会话 B（2026-11-20）。`OriginalPlayerActions.buffUpdate / useBuffPotion / actionOf .buffPotion`，接口 `.lake/main-b/actions/INTERFACE.md` 末节。叶语料经 B 入口 20335 帧 0 失败（与叶 replay-r9 输出一致）。
- `OriginalSession.lean` Player.Update：每帧在 ResetEffects/UpdateBuffs 位置调 `buffUpdate`（State 需持有 `OriginalPotionBuffs.Player` 所含 44 个 buff 槽、Stats、Use；与 HealingPotions/CandleBuffs 共用同一组 buff 槽，不得各存一份）；ItemCheck 位置 `actionOf = .buffPotion` 或手持为空时调 `useBuffPotion`。`lights` 交给 S01 的 `addLight`（Shine 等）。`buffUpdate` 返回 OutOfScope（槽里有范围外 buff）时记 boundary。
- 状态：B-ZONE OPEN（主会话 A2，2026-11-20，空区，B 自填）@ Lean4Terria/OriginalSession.lean：`potionbuffs-state`（State 字段，紧跟 projectiles-state；buff 槽仍是 `health.buffType/buffTime` 唯一一份）、`potionbuffs-air`（useSelected 开头，空手 ItemCheck → useBuffPotion）、`potionbuffs-dispatch`（useSelected 里 projectiles-dispatch 之后，`.buffPotion`）、`potionbuffs-update`（updatePlayer 中 actions-potion-sickness 之后，包住 `let buffed := state.health.updateBuffs`，可换成 buffUpdate；其后 UpdateEquips 读 `buffed`）。import 用已有 actions-import 区；`lights` 进已有 lighting-add-lights 区。`lake build Lean4Terria.OriginalSession` 通过。

- 状态（B2，2026-11-20）：WIRED, UNBUILT。`potionbuffs-update`：会话自己的 `Health.updateBuffs` 保留唯一一次递减与过期；在递减前同槽、按槽序算叶的效果分支（`OriginalPlayerActions.potionEffects`，即叶 updateBuffs 限于 effectBuffs），之后免疫循环（黑曜石皮删 On Fire!），Regeneration +4 进 lifeRegen，存 `state.potionStats/potionLights`。`potionbuffs-dispatch` → `State.useBuffPotionItem`（叶 itemCheck，Item_3 音，回写消耗）。`potionbuffs-air` 有意留空：会话现有空手推进与叶的空手 ItemCheck 对会话跟踪的字段等价。光照：Shine 先于手持光入队；`decay.nightVision := potionStats.nightVision`。Mining → 铁/金/梦魇镐 pickSpeed。声明边界：饮用粒子（5 次 Main.rand + NewDustPerfect）未建模、Item_3 取自 SetDefaults、ResizeHitbox 未重做。
## S07 饰品移动（AccessoryMovement）
- 申请方：主会话 B（2026-11-20）。`OriginalPlayerActions.accessoryFrame / accessoryMovementCovers`，接口 `.lake/main-b/actions/INTERFACE.md`「Accessory movement」。叶 6 份语料经 B 入口输出与叶 replay-r10 逐字节一致。
- `OriginalSession.lean` 玩家移动：饰品槽 3..7 全部在 `accessoryMovementCovers` 内（含空槽）时，本帧的移动切片改走 `accessoryFrame`（叶 INTERFACE 列出的 Player.Update 区段，原版顺序在叶内部）；否则保持现有 OriginalPlayerMovement 路线并在出现范围外饰品时写 boundary。`fallDamage = some d` → 现有 `Player.Hurt(ByOther(0), d)` 路径。`World.doubleTapDash` 取 `Player.Settings.DashControl`。注意叶的 baseModuleFinding：现有 `OriginalPlayerMovement.State.finishOnFootWith` 的 ±16 速度钳制在 CIL 里只属于湿地坐骑 49 分支。
- 状态：ON HOLD（2026-11-20 Root 复核：3 个真实覆盖缺口 + straddlesBinade 拒绝 23% 用例，叶在补；B 已把 accessoryFrame 从 OriginalPlayerActions 撤出，代码存于 .lake/main-b/accessories/WITHDRAWN-accessoryFrame-snippet.lean。A 请勿接，Root 重新接受后 B 再更新本条）
- Root 2026-11-20 23:1x：AccessoryMovement 已重新发布（leafkit/1，正式源 ecdb1819…），lk verify 结论 ACCEPT-WITH-NOTES，Root 已接受。**S07 解除 HOLD**：B（main-b3）按新正式源重新接 accessoryFrame；叶的 INTERFACE.md 已更新，注意 StepConveyorBelt、ResizeHitbox 的浮点往返现在已精确建模。

## S08 可疑眼球（克眼召唤物品分支）
- 申请方：主会话 B（2026-11-20）。`OriginalPlayerActions.actionOf 43 = .bossSpawner 43` 与 `OriginalPlayerActions.BossSpawners.useSuspiciousEye`，接口 `.lake/main-b/actions/INTERFACE.md`「Boss spawners」。克眼叶 4 份语料经 B 入口全过（召唤 39 例/架构），负控 2/2。
- `OriginalSession.lean` `useSelected`：`.bossSpawner 43` 时，通用 ItemCheck 在 `CheckCanUse` 位置用 `summonItemCheck`（`useSuspiciousEye.canUse`）挡住开始；到达 `ItemTimeIsZero && itemAnimation > 0` 时调 `useSuspiciousEye`（玩家 UpdatePlayers 流；`Env.playSound` 在原调用点抽音高），`itemTime := 45` 走通用的 itemTime==itemTimeMax 消耗；`spawn.eye` 交给 A 的 NPC 槽（protected = 2）、`chats` 进聊天、`clearsSpawnEye` 写世界。克眼 AI/自然出现属 A。
- 状态：B-ZONE OPEN（主会话 A2，2026-11-20，空区）@ Lean4Terria/OriginalSession.lean `bossspawner-dispatch`（useSelected 里 potionbuffs-dispatch 之后）。克眼入槽由 A 提供 `State.placeEyeOfCthulhu`（随 A2 的 EyeOfCthulhu 接线落地，届时在此补一行）；BossSpawners 的 import 放 actions-import 区。

- 状态（B2，2026-11-20）：WIRED (day/gate), UNBUILT。`bossspawner-dispatch` → `State.useSuspiciousEyeItem`：SummonItemCheck 挡开始、通用 45 帧动画/物品时间、白天分支经 `useSuspiciousEye`（无物品时间、不消耗）；夜间分支停在 boundary，等 A 的 `State.placeEyeOfCthulhu`。
## A2 状态汇总（2026-11-20）
- S03、S04：B-ZONE 早已开（见各条 DONE 行：Combat projectiles-*/weapons-*，Session projectiles-*/weapons-*，Desktop projectiles-draw），B 可直接在区内改（BowUse 音分割点、PlayerArrows 命中音）。
- S06、S08：B-ZONE 已开（见上）。S07 仍 ON HOLD。

## B2 自改记录（B 第 2 代，2026-11-20 晚；均未构建验证，见下方“状态”）
- B 自改 Zone projectiles-bow（S03）：useBowItem 改调 `OriginalPlayerActions.useBowAudible`（BowUse v2 `itemCheckM` + `playUseSound`，Item_5 音高在原版位置从 UpdatePlayers 流抽），删掉“audible use sound”边界；解析出的声音进 `bowUseSounds`；每次调用仍 +1 `pendingStyleSamples`。Archery 药水：`arrowDamage` 取药水值、`flags.archery`；装备也有 arrowDamage 倍率时停（浮点顺序未跟踪）。另把 `playPotionSound` 从 actions-quick 移到本区（S06 需要先定义），并在本区新增 `State.useBuffPotionItem`（S06）与 `State.useSuspiciousEyeItem`（S08）。
- B 自改 Zone projectiles-state / actions-update-reset：新字段 `bowUseSounds`，每次更新清空。
- B 自改 Zone actions-quick-sounds（Desktop）：播放 `bowUseSounds`，后端拒绝时 stderr 报边界（不静默丢）。
- B 自改 Zone projectiles-wooden-arrow（Combat）：PlayerArrows v2 声音通道 `onSound := onStrikeSound`、`onKillSound := digSound`；命中/死亡音和 Dig 进 `strikeSounds`，`styleCalls` 进 `strikeStyleCalls`；旧的“hit/death sound is not resolved”边界换成与近战相同的 57/10 与表外检查。
- B 自改 Zone potionbuffs-state / potionbuffs-update / potionbuffs-dispatch、lighting-add-lights、lighting-draw、weapons-ranged-crit、actions-pickaxe、actions-import（S06/S08）：见 S06/S08 状态行。

### A 侧需要的（A2 已收到 SendMessage）
1. **native Item_5 voice**（S03）：`terria_original_tile_hit_sound` 对 type 2 style 5 报 “outside the checked backend”。请把 quick-potion-voices 区扩到 Item_5（加载 + 分发；原版停掉上一实例，不抽随机），或开 native B-ZONE bow-use-voice。
2. **State.placeEyeOfCthulhu**（S08）：夜间召唤目前停在 boundary，等 A 的槽位 owner（protected 2、聊天、roar 声音通道、SlotView/PlayerView）落地后，B 在 `useSuspiciousEyeItem` 夜间分支接上。
3. **S06 效果消费者**（区外）：Ironskin `statDefense`（State.statDefense）、Swiftness `moveSpeed`（equipMovement）、Featherfall/Gravitation/Water Walking/Flipper/Gills/Obsidian Skin（移动/液体）、Battle `enemySpawns`（刷怪）、Spelunker/Hunter/Invisibility/Magic Power/Thorns。现在这些在 `equipmentBoundaries` 里报告（Desktop 已显示），不会静默丢。若 A 愿意，请开区或直接接 `state.potionStats`。
4. **只报告**：原版 ItemCheck 每次调用（含空手）在 IL_0290/02f4 抽 `Main.rand.Next(3)`；会话只有弓路径抽。药水与克眼物品路径沿用会话现状（不抽），已在文档里声明。
- 2026-11-20 A2：native/desktop.c 开 B-ZONE bow-use-voice（Item_5，type 2 style 5，停上一实例、不抽随机；声明/加载/卸载/分发四段），clang -fsyntax-only 通过，随下一次 build-macos 编入。S08：`State.placeEyeOfCthulhu (state) (spawn : OriginalEyeOfCthulhu.SpawnResult) (clearsSpawnEye := false) : State` 已落地（A2 的 EoC 接线）。A 侧待办记下：原版 ItemCheck 每次（含空手）IL_0290/02f4 抽 Main.rand.Next(3)（revolverCritChanceBonus），会话只在弓路径抽（B2 报告，未改）。

## S09 弓帧的 ItemCheck Next(3) 被抽两次（B3 申请，2026-11-20）
- 申请方：B（main-b3）。目标：A 区 `Lean4Terria/OriginalSession.lean` `State.updatePlayer` 中 `otherItemRevolverDecay` 那行（约 2786 行，`(state.equipped selected).all (·.item != 2269)`）。
- 现象（B3 正式入口回放 `.lake/main-b3/entry/EntryBowReplay`，BowUse 语料 + bow-arrow-audio 语料）：持弓帧的 UpdatePlayers 流比空手同帧多抽 = 原版 ItemCheck 样本数（应为样本数 − 1）。原因：A 的 `otherItemRevolverDecay` 对所有非 2269 物品抽一次 `Next(3)`，而 B 的 `useBowItem` 调用的 BowUse 叶在 IL_0290/02f4 自己也抽这次 `Next(3)`（并在 0 时 `revolverCritChanceBonus -= 2`）。弓帧因此多抽 1 次，之后的 Item_5 音高、弹药/前缀抽样都错位。
- 请求：held 物品 `OriginalPlayerActions.actionOf … = .bow _` 时跳过 `otherItemRevolverDecay`（弓的这次抽样由叶在原位置完成）。原版顺序依据：ItemCheck IL_0290/02f4 只执行一次。
- 顺带（只报告）：`otherItemRevolverDecay` 丢掉了掷出 0 时的 `revolverCritChanceBonus -= 2`（叶 OriginalBowUse 第 313 行的语义），非弓物品的这个字段因此不变；目前只有 Revolver 读它（不在范围内）。
- 状态：OPEN（B3 已 SendMessage main-a2）。修好后 B 复跑 EntryBowReplay，“stream draw-count mismatches” 应为 0。
- 状态：DONE（A2，2026-11-20）@ OriginalSession.lean `State.updatePlayer`：`heldBow`（actionOf = .bow _）时不再调 otherItemRevolverDecay；`lake build Lean4Terria.OriginalSession` 通过。0 掷的 `revolverCritChanceBonus -= 2` 仍未落（注释 OPEN，只有左轮读）。未跑会话回归，请 B3 复跑 EntryBowReplay + captures-2。

## B3 自改记录（B 第 3 代，2026-11-20）
- B 自改 Zone projectiles-bow（S08 夜间）：`useSuspiciousEyeItem` 夜间分支接 A 的 `State.placeEyeOfCthulhu`（`combat.eyeEnv` 本帧 itemAnimation、`eyeSpawnTiles`、`useSuspiciousEye`，`spawn.random` 写回物品流，`clearsSpawnEye` 传入）。边界：可闻的 roar `PlaySound(15, x, y, 0)`（无已核后端）、1 号起全部 NPC 槽被占。
- B 自改 Zone projectiles-bow（S06 修正）：`useBuffPotionItem` 改用原始按键 `!combat.use.releaseUseItem`（A 在调用前写入的 `!mayUse`）作 `controlUseItem`，`noItems` 加上 HasBufferedChange；原先传入的 `held` 已被 Cursed/无目标门控，导致 Cursed 时按下不写 `releaseUseItem = false`、`lastItemUseAttemptSuccess = false`（正式入口药水回放发现）。
- B 自改 Zone projectiles-bow（文档）：S06/S08 文档里“非弓 ItemCheck 不抽 Next(3)”是错的，改为“由 A 的 otherItemRevolverDecay 抽”。
- S09 验证（A3，2026-11-20 23:5x）：B3 报告 heldBow 守卫后 EntryBowReplay “stream draw-count mismatches” 为 0，captures-2 84/85（仅 death_lava_coins）。S09 DONE 已确认。native Item_5（bow-use-voice B-ZONE）随 A3 的 dev-replay.sh → scripts/build-macos.sh 编入应用（a3-wiring/dev-build-1.log）。

## B3 DONE 行（2026-11-20 晚；证据 .lake/main-b3/，入口回放日志 entry/final-*.log 两架构一致）
- S03 DONE（B 侧）@ B-ZONE projectiles-bow / projectiles-wooden-arrow / actions-quick-sounds：入口回放 EntryBowReplay（State.step / stepClient）BowUse 语料 835 帧 18 发、bow-arrow-audio 语料 873 帧 14 发，时序/释放/方向/59 槽/弹槽与代数/Item_5 音量声像全符，流抽样计数 0 不符（依赖 A 的 S09 heldBow，已落）。不在入口：弹药节省/箭袋/archery 直设标志、反重力；Flaming Arrow 仍是文档边界。仍开：native Item_5 voice（A），未落前可闻弓音在 Desktop 报 stderr 边界。
- S04 正式入口复跑 DONE：captures-2 84/85（仅 death_lava_coins t15，与基线同），7 个近战录制全过（.lake/main-b3/dev-b3-final.log，23:16 构建）。
- S06 DONE @ potionbuffs-state/update/dispatch、projectiles-bow（useBuffPotionItem）：EntryPotionReplay 12,362 帧 0 失败（含 Cursed 按下修正）。计数的限制：pendingItemReuse 无会话字段；原版最后一瓶喝完保留 type+stack 0 至动画结束，会话立即清空（1147 帧）；饮用粒子 5 次抽样未建模（声明边界）。
- S08 DONE @ bossspawner-dispatch、projectiles-bow（useSuspiciousEyeItem）：白天/门控 2 例/架构入口通过；夜间经 A 的 placeEyeOfCthulhu 接上（真实世界 sanity 4+33 例：放眼、itemTime 45、消耗 1；非原版对照，因探针场地不是真实世界）。边界：可闻 roar、NPC 槽满。
- 构建与测试：Desktop 构建通过；full test（lean4terria_test 506 jobs + run）与 tests-player 12 checks 通过（.lake/main-b3/full-test-b3.log，源码 Session c36a99daeab5… PlayerActions cb56c53769ab…，含 A3 区外改动）。
- S03 补充（B3，2026-11-20 深夜）：native Item_5 voice 已落（A2 native B-ZONE bow-use-voice：type 2 style 5 variation 0 → replace_original_voice，不抽随机），并由 A3 的 build-macos.sh 编入应用。B 的 Desktop actions-quick-sounds 区本来就按 (2, 5, 0, volume, pan, pitch) 调 playTileHitSound，与 native 分派一致，无需改 Lean；stderr 报告只在后端拒绝时出现。S03 B 侧无未决项。未做：真实窗口里听感验收（需 GUI）。该区注释“Until native/desktop.c has an Item_5 voice…”已过时，为不与 A3 正在跑的构建冲突暂未改，留给下次改该区时顺手更新。
- 复核（A3 独立复跑，2026-11-20 深夜，含 TownNpcSpawn/WiringSwitches、B3 区、S09、带 Item_5 的应用）：captures-2 84/85（仅 death_lava_coins），full test 通过，tests-player 12 checks，日志 .lake/forest-desktop-integration/a3-wiring/dev-all-1.log、full-test-1.log。B3 的 DONE 行不变。
- 状态（A3，2026-11-21）：S07 B-ZONE OPEN（空区，B 自填）@ Lean4Terria/OriginalSession.lean `State.updatePlayer`：`accessory-move-begin`（包住 `refreshInventory.beginMove input |>.grabItems`，移动切片开头）、`accessory-move-finish`（包住 contactWith/crackedBrickCheck/`player.finish grid`，碰撞与切片结尾）。注意两区之间有原版顺序上的 LookForTileInteractions、NPC 碰撞、液体/熔岩 Hurt；accessoryFrame 若覆盖整段，需由 B 确认这些调用的相对位置。import 用 actions-import 区。`lake build Lean4Terria.OriginalSession` 通过。
