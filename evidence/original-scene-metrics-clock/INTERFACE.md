> **2026-11-18 下午更新（根会话）**：本模块已接入 Session/Desktop 正式调用链（`OriginalSession.State.drawLighting`），见 `.lake/forest-desktop-integration/selected-clock/REPORT.md`。暂停/失焦期间 GameUpdateCount 不自增（IL 结论）。下文“尚未接入”为交付时状态。

# 场景指标时钟调用合同

稳定文件 `Lean4Terria/OriginalSceneMetricsClock.lean`，namespace `Lean4Terria.OriginalSceneMetricsClock`。已完成独立验证，**尚未接入生产共享调用链**；本轮用户要求暂停，不应仓促接线。

```lean
structure State where
  phase : Phase := .minimap
  mapDelay : Int := 0
  renderCount : Int := 0

State.processArea : State → Step
-- Step.state
-- Step.updateSceneMetrics / exportToMinimap / processScan / processBlurAndPresent
State.clear : State → State      -- 保留phase
State.rebuild : State → State    -- phase置minimap，保留两个Main全局输入
```

`Phase` 为 minimap / metrics / scan / blurPresent。每次**实际** Lighting.LightTiles→ProcessArea调用执行一次 processArea，按返回值保存state；updateSceneMetrics=true时才请求Main场景刷新。不要用worldTick%4或drawTick%4代替此状态。初始值对应真实constructor/Rebuild的phase0；Main.mapDelay/renderCount仍由调用者提供真实入口值。

root接线建议与责任：

1. 当前每次Session.step末尾scan只是历史抽象。本模块没有改它。后续应由真正客户端绘制/天气的LightTiles调用推进时钟，并在metrics请求时更新共享场景缓存；无draw的headless会话不应自动伪造一次draw。
2. 普通世界draw一次；renderNow额外先两次（总3），两次前后原CIL会写renderCount99；闪电升/降分支各两次。完整控制条件见REPORT与原版IL。当前干天普通范围可先只接普通draw和已实现的黑屏路径，未覆盖天气保持显式边界。
3. BlackFadeCameraTeleport先Clear，再**直接**UpdateSceneMetrics，不推进引擎phase；其renderNow会在后续draw产生额外调用。Rebuild与Clear不可混同。
4. updateSceneMetrics是请求，并不保证实际Scan：捕获时Main早退；其余由SceneMetrics.Scan的同GameUpdateCount/同中心缓存决定。缓存应包含上次AddPlayerEffects合并的held结果，重复请求不能OR新选中物品。
5. 普通Main.UpdateSceneMetrics给PerspectivePlayer=本地玩家（分离相机时另有处理）；Player.UpdateSceneMetrics的PerspectivePlayer=null，不加held。不要把两者合并为同一个“总是withHeld”的函数。
6. 真正GameUpdateCount、实际选中槽（含SelectedItemState/58 override）、center、placed candle计数与Capture/SeparateCamera状态仍由调用者提供。此模块只管理引擎phase，不拥有Buff、玩家选择、场景Tile计数或光照传播。**本专项没确定Main.DoUpdate在各种暂停模式下的GameUpdateCount增量**，不要据测试里的声明增量推导生产暂停规则。
7. 暂停仍可有客户端draw；重复draw推进phase，但同计数/中心Scan返回旧缓存。更新多次而无draw不推进这个时钟。GUI焦点/最小化/FrameSkip是否真的产生draw，需要Root按实际客户端循环确认。

Color新光照模式专用。Legacy模式、完整GPU调用链、分离跟踪相机/观战、完整Main.DoUpdate/自动暂停和场景光传播没有声称完成。Native数据、成功编译负控和复跑入口见REPORT；所有文件现已release给Root。
