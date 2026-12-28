# Terraria 1.4.5.8 Classic 普通鸟与蓝鸦

在完整加载的小世界上通过原版 `UpdateWorld_SpawnNPCs` 自然选址，保留档内居民和其余活动 NPC，按原顺序调用 `UpdateWorld_NPCs`。使用单人专服宿主执行，玩家持续免疫以隔开接触伤害。两条靠近用例在自然生成后的第 8 帧移动玩家，再执行当帧原版玩家和 NPC 阶段。

| 场景 | 自然生成帧、槽位 | 出生中心脚点 | 连续更新 | 起飞 |
|---|---|---|---|---|
| seed 43 普通鸟，站在出生处 | 136，3 | (32408, 4736) | 136–279 | 持续停在地面 |
| seed 43 普通鸟，从右侧靠近 | 136，3 | (32408, 4736) | 136–279 | 第 144 帧向左 |
| seed 42 蓝鸦，站在出生处 | 2156，6 | (34952, 4960) | 2156–2299 | 持续停在地面 |
| seed 42 蓝鸦，从左侧靠近 | 2156，6 | (34952, 4960) | 2156–2299 | 第 2164 帧向右 |

Seed 43 用种子 42 的真实小世界地形和原存档内容，只修改保存的种子字符串。第 136–210 帧的活动鸟字段、生成随机表和 NPC 随机表与既有开场夹具一致。[重叠帧核对](verify_opening.py) · [既有夹具](../forest-desktop-integration/seed43-first-green.json)

## Lean 回放与源素材

- 四条轨迹共 576 帧，比较位置、速度、碰撞标记、前后朝向、无重力状态、寿命、临时友好计时、动画和旋转。分别使用原版加载后地形与原始保存地形重放，两套地形均通过。每条轨迹只初始化一次随机状态。按槽位顺序推进其余 NPC 的原版抽取参数并核对结果，每帧核对共享随机表和游标。两种鸟这四条晨间轨迹各自每帧一次 `Next(400)`。[Lean 回放](ReplayBird.lean) · [结果](results.log)
- `NPC_74.xnb` 和 `NPC_297.xnb` 都是 30×120。两者走 `NPC.FindFrame` 的同一分支。地面静止用第 4 行，移动时循环第 0–3 行，每行 30×24。两条起飞轨迹使用了所有行。[取帧 IL](NPC.FindFrame.il)
- 15 个隔离的原版用例核对屏幕边缘、活动矩形横纵边缘、寿命归零、`noSpawnCycle`、鸣叫及上方投射物的随机流。活跃鸟的 `nearbyActiveNPCs` 增量为 0.4。在本例的 1920×1200 视口下，原版活动范围的半宽和半高分别为 4032 和 2520 像素。屏幕内刷新寿命后当帧递减至 749，范围内屏幕外按原值递减。四条连续轨迹均覆盖贴地碰撞，飞行中撞墙、触顶待对照。[独立原版结果](edges-native.log)
- 晨间鸣叫在 AI 前。普通鸟抽中后再取 `Next(3)` 选择音效风格，蓝鸦使用固定风格 16。原版桌面创建新的音效实例时随后取 `Next(-70, 26)` 作为音高。Lean 提供可选的实例创建判定，默认走无播放的宿主路径。该桌面抽取顺序用原版 IL 核对，声音播放、实例创建条件和实际窗口不在本回放中。[鸣叫 IL](NPC.UpdateNPC_CritterSounds.il) · [音高 IL](LegacySoundPlayer.PlaySound.il)

生产调用使用 `OriginalForestBird.spawn world kind x y` 和 `update world players npcRng bird time`。时间用当帧时间阶段之前的值。按槽处理返回的 `bird`、`rng`、`nearby` 和 `noSpawnCycle`。绘制可读 `kind.textureName`、`textureFrame`、`spriteDirection` 和 `rotation`。投射物发射由可选的玩家运气与名字判定驱动，模块只返回 1080 号的发射原点。液体、受击结算、捕捉与桌面共用槽接线留在各自模块。[Lean 模块](../../Lean4Terria/OriginalForestBird.lean) · [重跑](replay.sh)
