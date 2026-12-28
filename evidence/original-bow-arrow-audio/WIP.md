# 检查点（2026-11-20，Root 转达用户指示“这轮跑完先暂停”）

状态：**弓与箭的音效改动已全部完成并发布，没有进行中的步骤。** 本会话就此暂停。

## 源码哈希（写检查点时实测）

| 模块 | 当前源码 sha256 | 发布状态 |
|---|---|---|
| `Lean4Terria/OriginalBowUse.lean` | 9df165227fef216119286db185254ba2ed3d65e68ba274e3be265ab92c33d489 | RELEASE.json v2 |
| `Lean4Terria/OriginalPlayerArrows.lean` | 9b5e869c208e9c2c395af3a0417c1a197b81c4c51bfb230216a30f58db8333e4 | RELEASE.json v2 |
| `Lean4Terria/OriginalRainNpcs.lean` | 1cc68ab0ed7cec9ba3c2fb8a6589159a5820ec7556e080da4c5f95630f84b2e2 | RELEASE.json |

## 已完成

- BowUse v2：新增 `itemCheckM`、`UseSound`、`useSoundAt`、`playUseSound`（Item_5 音高 `Next(-6, 7)`）。
- PlayerArrows v2：新增 `Context.onSound`、`Context.onKillSound`、`digSound`，以及 `Hit.sounds`、`Hit.styleCalls`、`Step.sounds`。
- 有声原版语料：mono-arm64-scuukt3i 与 mono-x86_64-uhaapfv9，逐字节相同，14 例全部 PASS。
- v1 静音语料（两种架构）在新源码上重放 PASS。
- 负控：r1 声音变异 14/14 检出；g1 两个模块 v1 的负控 46/46 检出。
- release_v2.py 已写出两份 RELEASE.json v2；v1 保留为 RELEASE.v1.json / INTERFACE.v1.md。
- INTERFACE、REPORT、FAILURES、COORDINATION 已更新。
- 下游 OriginalPlayerActions / OriginalProjectiles 私有编译通过（s02）。

## 剩余（不属于本会话）

由主会话 A 在会话中接入：
1. 把 `State.useBowItem` 的 “audible use sound” 边界改为调用 `itemCheckM`，并传入 `playUseSound`。
2. 箭的 `Context` 传入 `onSound`（`OriginalNpcSound.strike`）和 `onKillSound`（`digSound`）。
3. 会话自行维护 voice 状态，即各声音实例的停止与替换。
