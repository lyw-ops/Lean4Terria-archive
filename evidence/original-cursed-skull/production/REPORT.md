# Cursed Skull 正常会话集成

NPC 34 已接入原版世界预览的正常出生、共用 NPC 槽、逐槽更新、玩家接触、木剑和铜短剑投射物命中、受击与死亡、掉落、旗帜 102 和存档。Cursed 的玩家时序先完成 [独立动态对照](../player-status/REPORT.md)，再落到共享源码。运行时不读原版轨迹。Desktop、GuideGrid 和 HANDOFF 由主会话维护，本任务未改它们。

[共享差异](shared-files.diff) · [旧源哈希](before-sha256.json) · [交付源哈希](source-sha256.json)

## 自然出生与完整随机状态

使用地牢史莱姆刚交付的 [GUI 世界](../../original-dungeon-slime/production/gui/Dungeon-Slime-GUI.wld) 的物理副本。它由原版保存，已击败骷髅王，出生点 `(3438,713)`，两侧门已移除。宿主玩家位于同一地格，零输入，免疫 1,000,000 刻，以保持连续站位并避开专服缺少战斗文字的伤害入口。单人 Classic，原始种子 42 地形。原版逐阶段执行玩家 Update、自然刷怪、NPC、投射物、时间和场景扫描；液体、世界物品、尘粒、碎片和联网阶段不在宿主循环中。

生产端从同一副本的正常 `startArchive` 和每刻 `State.step` 出发，只有上述初始玩家站位、免疫及一次场景扫描作为夹具。原版输出不会注入运行状态。

| 结果 | 证据 |
| --- | --- |
| 2,400 刻完全通过 | [回放](session-full-rng.log) · [原版数据](session-3438-713-ynmr7kzs/native.json) |
| 第 638 刻 −14 槽 1、第 1,461 刻 71 槽 2、第 1,681 刻 34 槽 3、第 1,772 刻 296 槽 4、第 2,065 刻 123 槽 5、第 2,303 刻 34 槽 6 | 出生类型、像素锚点、实际返回槽与生产一致 |
| 818 次 NPC 34 更新，6,882 次活动槽检查 | 34 的坐标、速度、前次位置/速度、AI、朝向、目标矩形、生命/活性计时、动画、碰撞字段逐刻核对。前 60 槽的占用、netID 和位置均核对 |
| 四阶段完整 RNG | 每刻比较 UpdatePlayers、SpawnNPC、UpdateNPCs、UpdateTime 的全部 56 项随机表和游标；另核对 NPC 阶段入口表和游标 |
| 玩家 | 坐标、速度、生命、免疫、免疫时间和 AFK 计数一致 |

[采集器](session_capture.py) · [原版 CIL 观察钩子](Patch.cs) · [正常会话回放](SessionReplay.lean) · [完整性](session-3438-713-ynmr7kzs/input-integrity.json)

专服本地玩家槽为 1，生产为 0，比较目标编号时只做这项编号映射。专服 NPC 帧高为 1；生产桌面帧高为 30，比较时用像素 frame.Y / 30 得到同一帧行。下节另直接比较桌面的像素状态和实际 DrawNPCDirect，避免帧单位转换掩盖接线问题。

原先的 2,400 刻记录只含随机表，补采后使用新增的只读 `ProbeRandomCursor` 读出真实游标。表与游标均核对成功的证据是上面链接的最终目录。旧记录及宿主读回标签的修正保留供审计，不作为额外帧数累计。

## 玩家状态和共享战斗入口

- [160 个原版接触案例](contact-production.log) 通过实际 `OriginalCombat.State.contact`，包括两侧、四档防御、视口内外、免疫时间、零伤害、未重叠、已有诅咒、满槽和显式诅咒免疫。核对生命、击退、恢复、44 个 Buff 槽、尘粒和完整 RNG。显式免疫输入对应新增可选参数 `immuneToCursed`。正常 Session 尚无装备产生免疫的来源，目前采用默认 false；不宣称 Nazar 等装备效果已经完成。[生产接触回放](ContactReplay.lean)
- [380 个武器帧](weapon-production.log) 直接调用新的公共 `Combat.useWeapon`，与真实 ItemCheck 的木剑和短剑动画、全部计时、释放沿、attackCD 和投射物发起一致。[生产武器回放](WeaponReplay.lean)
- [正常 step 控制测试](controls-session.log) 验证诅咒下仍可移动、1→0 当帧仍禁用、到期后保持按住的木剑不误起手、真正松开再按可用。接触种子 2 当刻写入诅咒仍允许首次起手，下一刻禁用标记成立且原挥动继续。已存在的短剑投射物继续更新。[控制夹具](ControlsSession.lean)

Health 的 noItems/cursed 在 beginFrame 中按进入 Buff 阶段的状态生成；NPC 接触只改变 Buff 槽，不提前改本帧标记。Combat 对新起手施加门槛，保留真实输入的 releaseUseItem。工具在动画 1 的续挥也受门槛限制，结束帧保留原来的最大动画，wallUseHeld 保留真实输入。没有按冻结路径清空原挥动或已有投射物。

## 命中、掉落、旗帜和原版读回

[受控正常会话](combat-session.Hmb75j0y/session.log) 从正常世界导出器写旗帜 49 杀后，用 `startArchive` 重新读入。无自然刷怪、无液体队列，玩家 500 生命，站在同一地牢地面。仅把一只普通 NPC 34 放在玩家右侧；击杀夹具把其当前生命设为 1。

- 木剑一次非致死命中，40 → 36 生命，1 次命中音事件，6 个 type 15/26 尘粒；120 刻内一次接触使玩家 500 → 460。未增加旗帜，也无死亡掉落。
- 木剑击杀夹具掉 1 根骨头、2 银 79 铜。拾取并保持 50 杀、1 次领取资格、新提示。
- 铜短剑通过真正的投射物更新命中并击杀，也得到 50 杀和 1 次领取资格。
- 正常导出后重新 `startArchive` 读回旗帜。角色编码会按原版未保存 Buff 表移除 23 号 Cursed，这项也通过检查。
- 原版的 WorldFile 和 Player.GetFileData 读回保存的世界及角色，加载状态成功，旗帜 102 为 50 杀 / 1 次领取资格，背包有 1 根骨头、2 银 79 铜、500 生命。[原版读回](readback-trk5ldax/readback.json) · [读回完整性](readback-trk5ldax/input-integrity.json)

这些受控战斗检查证明接线和存档；对应独立原版接触、StrikeNPC、掉落和旗帜机制仍见 [NPC 专项](../REPORT.md)。没有把低血量夹具称为完整自然战斗验收。

## 桌面绘制接口

```lean
OriginalCursedSkull.npcSprite (enemy : Enemy) (screen : OriginalCollision.Vector) : NpcSprite
```

`NpcSprite` 提供 source、position、origin、rgba、rotation、scale、flip。原版 NPC_34 为 28 × 90，三帧各 28 × 30。生产 `advanceNpcs` 使用 `frameHeight = 30`，body.frameY 是像素 **0 / 30 / 60**。`npcSprite.source.y` 直接取 body.frameY，绝不再次乘 30。origin 为 (14,15)，RGBA 恒为全白，坐标运算保留原版 Float32 顺序。

[72 帧桌面组合回放](sprite-replay.log) 从每条轨迹的首个状态开始，连续运行真实 UpdateNPC 与生产 update(frameHeight 30)，再把生产返回的 Enemy 直接送入 npcSprite。两种朝向、所有三帧都有实际 DrawNPCDirect 的 source、位置、原点、旋转、倍率、翻转和全白颜色对照。输入使用原版实际的像素 frame 矩形，没有使用 frameRow 重建状态。[桌面原版数据](combat-update-draw-18owd3b4/native.json) · [组合回放](SpriteReplay.lean) · [采集](sprite_capture.py)

主会话已接 Desktop 绘制与 cursedSkullSounds。每次命中 / 击杀分别使用它的音效槽 66 / 67，即 NPCHit2 / NPCDeath2。本任务没有打开 GUI 窗口，最终包、声音实际播放及 F5 实机验收由主会话完成。

## 私有 GUI 夹具

- [世界](gui/Cursed-Skull-GUI.wld)：原版保存的战后世界副本，出生点 (3438,713)，旗帜 102 为 49 杀。
- [角色](gui/Cursed-Skull-GUI.plr)：500 生命，快捷栏 1 木剑、2 铜短剑、3 铜镐、4 铜斧、5 为 28 木材。[校验和](gui/SHA256SUMS)
- [生成与重读结果](gui-fixture.log) · [生成器](GuiFixture.lean)

```sh
fixture=~/Documents/ChatGPT/Lean4Terria/.lake/original-cursed-skull/production/gui
Lean4Terria.app/Contents/MacOS/lean4terria \
  --original-world "$fixture/Cursed-Skull-GUI.wld" \
  --player "$fixture/Cursed-Skull-GUI.plr" \
  --export-world /path/to/private-qa/Skull-After.wld \
  --export-player /path/to/private-qa/Skull-After.plr
```

精确第 1,681 刻出生的自然对照使用长免疫来固定站位；GUI 角色没有这种免疫，早先骷髅的接触会改变站位、随机消耗及后续出生时刻。可正常自然游玩，精确出生时刻以受控对照条件为准。夹具没有把 NPC 34 伪装为存档居民。

## 范围与复跑

本轮只改 OriginalCombat、OriginalForest、OriginalSession、OriginalPlayerLiquidHealth、自己负责的 OriginalCursedSkull，以及本专项目录。保留地牢史莱姆、老人和向导改动。共享更新编译、上列动态对照及生产检查已通过。最终全量回归和 GUI 包验收由主会话执行。没有提交或推送。

装备免疫来源、完整 Buff 系统、蓝尘的完整生命周期和场景发光传播、液体、特殊种子、完整夜间地牢生态仍不在本次完成范围。被绑机械师受敌对 NPC 伤害及门交互由相应专项继续处理，本轮未改它们。自然回放截至 2,400 刻，不外推到所有随机分支。

```sh
p=.lake/original-cursed-skull/production
bash "$p/build.sh"                         # 返回私有 LEAN_PATH 根
python3 -B -I "$p/session_capture.py" --player 3438 713 --frames 2400
# 在 build.sh 输出的私有 LEAN_PATH 下运行
lean --run "$p/SessionReplay.lean" "$p/session-3438-713-ynmr7kzs/dungeon.wld" "$p/session-3438-713-ynmr7kzs/native.json"
lean --run "$p/SpriteReplay.lean" "$p/combat-update-draw-18owd3b4/native.json"
lean --run "$p/ContactReplay.lean" contact .lake/original-cursed-skull/combat-contact-qee5olel/native.json
```

所有原版运行只写私有物理副本，Steam 程序和输入世界前后哈希一致。沙箱禁止读取真实 Terraria 存档目录。本轮失败的宿主读回格式或断言适配仅影响私有验证工具，已保留日志；最终数据和结果使用上面明确链接的通过记录。
