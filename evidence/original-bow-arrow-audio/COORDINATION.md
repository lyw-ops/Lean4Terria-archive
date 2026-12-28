# 弓 / 箭可听音效（v2）——交接给 Root 与主会话 A

## 交付

`OriginalBowUse` v2 和 `OriginalPlayerArrows` v2 的 RELEASE.json 各在原目录。v1 保留为 `RELEASE.v1.json` 和 `INTERFACE.v1.md`。

**OriginalBowUse**
- `itemCheckM bow frame state random play`：使用音效在原版位置交给会话的声音通道（任意 monad）。
- `playUseSound context sound random`：Item_5 的原版通道，可听时 `Main.rand.Next(-6, 7)`。
- `itemCheck` 与 v1 逐位相同。

A 的会话可以这样接：把 `State.useBowItem` 中 “audible use sound” 那个边界，改为调用 `OriginalPlayerActions.useBow`，内部用 `itemCheckM`，通道传入 `playUseSound effects.context`。`pendingStyleSamples` 的 `SoundStyle._random` 计数不变，每次使用音效调用都要计一次。

**OriginalPlayerArrows**
- `Context.onSound`：签名与近战 `OnSound` 相同。建议用 `OriginalNpcSound.strike death netId npc.position context`。
- `Context.onKillSound`：建议用 `OriginalPlayerArrows.digSound context`。
- 结果在 `Hit.sounds`、`Hit.styleCalls`（`SoundStyle._random` 计数）和 `Step.sounds` 中。
- 默认值与 v1 相同，所以会话不传就是静音行为。

## 证据

本目录：
- 正式语料：`mono-arm64-scuukt3i` 与 `mono-x86_64-uhaapfv9`，逐字节相同。
- 构建：rel-audio、rel-bow、rel-arrows。
- 负控：r1（声音变异）和 g1（v1 负控在 v2 源码上重跑）。

## 注意

- **Dig 的实例停止**：同一变体会停掉上一个实例（`SoundInstanceDig[variation]`），不抽随机数。会话的 voice 状态要自己维护，原版记录里有 stop 操作。
- **NPC_Hit 的实例停止**：两次命中时，第二次受击会先 stop 上一个 NPC_Hit_1，也不抽随机数。
- **没有原版覆盖的情况**：Item_5 以外的使用音效，以及受击音效 57 / 死亡音效 10（`OriginalNpcSound` 会拒绝）。
