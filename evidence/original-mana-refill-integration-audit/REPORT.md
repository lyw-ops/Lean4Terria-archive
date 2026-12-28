# ManaRefillEffects正式接线只读审查（2026-11-19）

**可按小改动接入，当前尚未接。** 独立helper本体不需更改；现有Health仍在满蓝时消费旧5次尺度，Combat只保存普通尘/267、Desktop也只准备267缓存。审查基于[source快照](source/)和[固定哈希](reviewed-source-sha256.json)，行号随root后续写入可变。

## 审查点

| 位置 | 当前事实 | 最小建议 |
|---|---|---|
| OriginalPlayerLiquidHealth.lean:295–309 | 可选isUsingItem已控制ManaV2，但full时仍skip5 | 追加默认true的consumeRefillScaleRolls；Session显式false，emit唯一消费 |
| OriginalSession.lean:1342–1350 | UpdateLifeRegen→advanceMana→GrabItems | 在advanceMana前后提取restored/满蓝，入口itemAnimation、reuse，不把后续拾星算进来 |
| OriginalItemUse.lean:5–10；Session:1080附近 | Timing只有四计时字段，selection context也未传真reuse | 本轮明确reuseDelay=0，未来加真实状态，不能用itemTime冒充 |
| OriginalCombat.lean:122–127、454–457 | pool从guideDust和manaDust重建，所有主要创建点共用 | 新增45专属数组并占用active allocation；阶段内out.pool或先存数组后重建 |
| OriginalSession.lean:1296–1301、1486–1494 | 早期267先创建；Dust阶段267按位置差推进 | 45出生能看到267槽；45用本地玩家实际velocity/wet，单独生命周期，不进通用guideDust |
| OriginalDesktop.lean:1433–1442、1467–1473、2208 | 267 draw先写回active，按slot缓存再合并排序 | 45追加同一带slot的sprite缓存，保存draw.active，维持排序和释放 |
| OriginalDesktopDialogue.lean:35–42 | drawSprites已包premultiplied alpha | 直接使用helper Sprite；45 alpha0仍保留RGB，不走普通透明混合 |
| Session:1418–1424、Desktop:2077–2078 | 只有其它单刻事件重置/消费，没有满蓝事件 | State.bool事件在step起点清、emit处写、实际更新后消费；不能在NPC阶段重置 |
| native/desktop.c:582–602、669–670、1421–1425 | sound参数是项目枚举；slot25是underworld magic | 新命名映射MaxMana，绝不能直接透传原版25 |

[详细调用顺序与拟议代码](CALLER_PLAN.md)包括每个保存点、headless、Light请求边界及精确取光坐标。

## 私有candidate验证

只在本目录从已读Health快照增加一个可选参数；编译为私有olean，未写生产。Typed [Candidate.lean](Candidate.lean)使用真实已发布emit/draw及共享DustPool接口，验证：

- headless满蓝完整RNG恰5次，动画1/10或reuse3为0次，数值均恢复。
- 已满无恢复、未达上限均不发特效/声音。
- client有两个既占槽，5粒分配为2..6，完整RNG恰35次，后续创建为slot7。
- 绘制离屏写回inactive后，重建池可复用slot2。

[candidate.log](candidate.log)通过。它是拟议caller的类型/状态合同测试，不是修改后的完整Session原版验证；Root仍须从真实声明输入跑独立生产回放与完整随机表。私有Health diff见[Health.proposal.patch](Health.proposal.patch)。

## 原版声音核查与边界

新只读CIL：[LegacySoundPlayer.PlaySound](LegacySoundPlayer.PlaySound.il) IL_1299–12d4的25分支使用SoundMaxMana，LoadAll IL_03f9绑定`Sounds/MaxMana`。其分支及最终公共Pitch/Volume尾没有随机抽数；不加Main.rand补偿。原满蓝调用是非空间(-1,-1)播放，当前FFI新映射可沿默认Pan0/全局音量。此次未初始化音频设备、未动态播放，不宣称声音实机已验。

现有Session Dust阶段丢弃267 emittedLight，Desktop.lightAt是深度近似；45返回的AddLight请求应保存或消费，传播未做时必须保持边界。多类型Dust联合Update/全局dCount演化也不是本helper已有853阶段证据覆盖的内容。此审查未触及TileHitEffects/placement iconState。

本任务只新增本审计目录；未改正式Health/Session/Combat/Desktop/HeldItemLight或已发布helper/旧证据；未开GUI、网络、Git。审查/candidate/建议已交付并释放，Root集中实现与验收。
