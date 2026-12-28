# 原版世界预览的初级近战

在原版世界预览中，木剑在玩家阶段结算，绿史莱姆随后更新，铜短剑的刺击在投射物阶段每帧更新两次。三个阶段各用原版对应的随机流。命中会修改史莱姆的生命、击退和受击状态。绿史莱姆与玩家碰撞走普通无装备角色的接触路径，位置边界和免疫时限从原版行为取值。

- 13 个 Terraria 1.4.5.8 原版场景共 541 帧通过正式 `State.step` 回放。覆盖左右刺击、跳跃、隔墙、长按、挥剑时反向、两种武器击杀，以及接触后的击退、免疫过期和角色死亡。核对坐标、速度、计时、受击状态、史莱姆帧序号和刺击姿态。[正式回放](session-replay.log)
- 直接调用原版 `Update_NPCCollision` 的 11 组样本一致。核对相邻边界、两侧击退、免疫挡伤、伤害浮动、防御截断、20 与 40 帧的免疫期、生命恢复延迟及本段随机抽取。[接触边界](contact-boundary-native.log) · [首帧接触前随机流](contact-prefix.log)
- macOS 打包版使用封闭练习场。实际切换两种武器与移动，观察到史莱姆跳跃、玩家失血、击退和复活。F5 双档经原版读回，保留 59 个背包数组格和 189 个练习场地块，死亡次数从 0 增至 2。存档记录了生命 0/100。两种武器的击杀由联合回放验证。[桌面档原版读回](desktop-readback.json)
- 正式桌面构建和全量 Lean 回归通过。武器回放用无 NPC 对照补齐前置玩家随机抽取，接触样本第 1 帧用私有 IL 停点取得接触前的随机游标。NPC 死亡掉落的随机抽取留待接入，受击样本以实际生命、免疫和运动为对照范围。[构建](desktop-build-final.log) · [全量回归](regression-final.log)

原版世界目前通过启动参数放入绿史莱姆。自然生成、凝胶和铜币等掉落、装备和武器前缀、液体和特殊史莱姆路径仍待接入。桌面使用本机原版木剑、刺击与史莱姆贴图。复合手臂和完整的命中粒子仍待接入，预览光照会影响色彩。试玩包使用临时签名，适用于 Apple Silicon 和 macOS 15.0 或更新版本。

[重跑脚本](replay-session.sh) · [macOS ARM64 试玩包](Lean4Terria-v3.33.0-combat-preview-macos-arm64.zip) · [练习地图](combat-arena.wld) · [练习角色](combat-preview.plr)

解包后可在终端运行以下命令。两个存档放到当前目录。

```sh
./Lean4Terria.app/Contents/MacOS/lean4terria --original-world combat-arena.wld \
  --green-slime 2104,307 --player combat-preview.plr \
  --export-world edited.wld --export-player edited.plr
```
