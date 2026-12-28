# 手持发光物：`Player.ItemCheck_EmitHeldItemLight`

2026-11-18。独立模块由根会话的内部子代理交付（只写 `Lean4Terria/OriginalHeldItemLight.lean` 与本目录）；子代理的工具不能写本文件，由根会话据其最终报告整理。文末“根会话接入”一节是之后的生产接线结果。调用合同见 `INTERFACE.md`。

模块 SHA256 `d93ca7cf38fedd7341ce0865dd492dad1e2440d12d117d49e59cf05cb61dc01f`。

## 对先前 IL 记录的更正

- 火把空闲界限是 30（不是 20）；20 属于蜡烛 105 与铂金蜡烛 713；水蜡烛、和平蜡烛是 10；`itemAnimation > 0` 时一律 7。
- `Main.rand.Next(3)` 在 `NewDust` 返回之后抽，即使返回的是哨兵。无窗口宿主因此每次命中是 2 次抽数。
- `NewDust` 对火焰类尘粒（6、29、59..65、75、135、158、169、228、242、269、279、293..298、302、307、310）多抽一次 `Next(-10, 6)` 并改写速度与缩放；共享的 `DustPool.create` 没有这一步，也没有类型 ≥ 100 的图集行回绕。现有调用者不创建这些类型，不算缺陷；模块内的 `newDust` 包装补上了两者。
- 和平蜡烛先把 `Player.itemLocation.X` 改 `-direction*4`，其尘粒与光照不加坐骑偏移。

## 模块内容

- `emit`：一次方法调用，返回随机流、尘粒池、0 或 1 个带调用点修改的 `DustParticle`、`Lighting.AddLight` 请求、新的 `itemLocation`、洞穴探险计时。
- `locate`：`AnimatePlayerAndGetItemFrame` 对这些物品的结果（hold style 1 与 use style 1 挥动）；`update` = `locate` 后 `emit`。
- `advance`、`dustAlpha`、`handlesDust`：它能创建的 25 种尘粒的 `Dust.UpdateDust` 与 `Dust.GetAlpha`。
- `coverage`：`untouched` / `exact` / `partially` / `unsupported`。

## 原版证据

### 方法级（`held-lbbau2e3/`）

宿主是安装版桌面 `Terraria.exe`（`d52c7ea7…03e0`）的私有沙箱副本，安装哈希前后不变。反射运行的原版代码：`Item.SetDefaults`、`Player.AnimatePlayerAndGetItemFrame`（含 `GetDrawHitbox`、`ApplyHoldStyle` / `ApplyUseStyle`）、`Player.ItemCheck_EmitHeldItemLight`（含真实 `Dust.NewDust`）、`Dust.UpdateDust`、`Dust.GetAlpha`。唯一补丁是在五个 `Lighting.AddLight` 重载入口插入记录调用，不替换任何指令。声明输入：逐刻玩家字段、种子、屏幕、`gameMenu`/`netMode`/`dedServ`、Disco 颜色、`demonTorch`、`mouseTextColor`、世界层、池填充；物品贴图是从安装 XNB 读尺寸的桩。Lean 侧是编译链接的驱动，自带随机流、活粒子、`itemLocation` 与计时，不回喂原版输出。

| 层 | 场景 | 调用 | 覆盖 |
|---|---:|---:|---|
| 客户端（真实 `NewDust`） | 27 | 36,997 | 16 组每刻运行真实 `UpdateDust` 直到粒子死亡；11 组覆盖屏幕外、400 像素边距、满池、首末槽、50–90% 池压与 3000/3001 边界 |
| 宿主（哨兵 `NewDust`） | 4 | 7,590 | `gameMenu`（`dedServ` 真/假）、`netMode = 2`、声明 `itemLocation` 遍历全部火把与蜡烛 |

合计 44,587 次方法调用逐位一致。每次调用后比较完整 56 项随机表与游标、前后 `itemLocation`、光照位置与 RGB 位、每个活粒子的字段、`GetAlpha`、`Dust.dCount`；`UpdateDust` 后再比较粒子、随机流和每个尘粒光照。

| 计数 | 值 |
|---|---:|
| `UpdateDust` 调用 | 28,177 |
| 创建的尘粒（25 种，各 27–597 个） | 2,387 |
| 活粒子观测 | 267,604 |
| 手持光照请求 | 41,823 |
| 尘粒光照请求 | 64,740 |
| `itemLocation` 核对 | 42,175 |
| 与共享 `OriginalDarkCaster.advanceDust`（172、6）交叉核对 | 24,633，全部相同 |

### 整段 `Player.Update`（`integration.py`、`session-host/`）

核对调用位置。子代理用 `OriginalSession.lean` 的私有副本加三处改动，与未改动的 `client-caller-integration/Replay.lean` 链接后零容差回放；并在同一 `TerrariaServer.exe` 会话宿主上新采了两段：`h_torch_surface`（火把 8 共 252 刻、蜡烛 105 共 81 刻、水蜡烛 81 刻、和平蜡烛 96 刻，站立、左右走、跳）与 `h_torch_dungeon`。

| 场景 | 接线后 | 未接线对照 |
|---|---|---|
| `b_peace_water`（187 刻） | 通过 | 第 8 刻失败 |
| `f_surface`（94 刻） | 通过 | 第 27 刻失败 |
| `h_torch_surface`（527 刻） | 通过 | 第 7 刻失败 |
| `h_torch_dungeon`（527 刻） | 第 345 刻停在会话自身的 `Spawner::SpawnAnNPC IL_43c1: dungeon book check` 边界 | 第 7 刻失败 |
| 既有 9 组（1,962 刻） | 通过 | 通过 |

`h_torch_dungeon` 没有截断或过滤，停点是与手持发光无关的既有刷怪边界。该宿主 `NewDust` 返回哨兵，所以这一层核对的是抽数与调用位置，不是粒子。

## 负对照

- 模块：31 个变异体全部编译、链接并被原版数据在运行期检出，无编译失败；同一私有流水线上不改源码时 31 组场景全过。覆盖各界限、stealth 门、wet 规则、哨兵后的 `Next(3)`、火焰重抽、尘粒修改顺序与偏移、图集行、和平蜡烛位移、手持与挥动位置、群系顺序、水下火把、洞穴探险计时、视口判定、尘粒重力/衰减/光照样式、屏幕底部清除、三处 `GetAlpha`。结果 `mutation-results.json`。
- 调用者：三种接线错误（在左轮衰减之前调用、无窗口宿主用了窗口池、调用两次）编译链接后均被四段手持发光轨迹检出。

## 方法分支

| IL | 物品 | 状态 |
|---|---|---|
| 002c..0517 | `Sets.Torches` 24 种、水下火把 3 种、`BiomeTorchHoldStyle` | 精确 |
| 0517..0819 | 蜡烛 105、铂金蜡烛 713 | 精确 |
| 0819..0b0a | 水蜡烛 148 | 精确 |
| 0b0a..0dfa | 和平蜡烛 3117 | 精确 |
| 0dfa..0ed4 | 暗影蜡烛 5322（只有光） | 精确 |
| 0ed4.., 10fa.., 1200.., 140b.. | 荧光棒 282、286、3112、5643（只有光） | 精确 |
| 0fda..10fa | 洞穴探险荧光棒 3002 | 光与计时已核对；`AddSpotToCheck` 调用未观测到 |
| 1306..140b | 仙灵荧光棒 4776 | 直接光照已核对（75 次）；`FloodFillTile` 扩散未移植 |
| 150b..163b | 3542（`HandPosition` 处四个尘粒 242） | 未移植，`emit` 不做任何事 |
| 163b..1780 | 4952（`Next(40)`、`NewDustPerfect` 43） | 未移植，`emit` 不做任何事 |

## 其他发现

- `TorchID` 样式 12 的绿色分量是单精度 `0x3FACCCCC`，比 `1.35f` 小一个 ulp，模块直接写位模式。
- `UpdateDust` 循环末尾的密度分支是死代码（循环内 `dCount ≥ 1`，用于重算的计数器从不自增）。
- 方法还有第二个调用者 `TEDisplayDoll.Draw` IL_036e（绘制阶段的人体模型），未覆盖。

## 缺口与未知

- 坐骑、睡、坐、抚摸、展示人偶路径只有 IL。
- 挥动中的 `itemLocation` 只在手持物品等于 `lastVisualizedSelectedItem` 时核对。
- `fullRotation ≠ 0` 只在本机 5 个角度对上，依赖 libm 与 .NET `Math.Cos/Sin` 一致。
- `DrawDust` 未移植未核对（取光规则、屏幕外剔除、类型 66 的 `GetColor` 叠层），只核对了 `GetAlpha`。
- `UpdateDust` 只覆盖 `emit` 创建的状态（`fadeIn = 0`、无 `customData`、`ChildSafety.Disabled`）；没有与其他尘粒类型的联合更新，`maxDustToDraw ≠ 6000` 未测。
- 没有带真实窗口的整段 `Player.Update` 轨迹；客户端证据是方法级。

## 根会话接入（生产）

- `OriginalSession.State.emitHeldItemLight`：在 `updatePlayer` 最后分支的 `updateSelectedItem` 之后调用（不在死亡、CC、丢物动画分支），两个入口（`step`、`stepClient`）都生效；新增持久字段 `itemLocation`、`spelunkerTimer`；群系火把读 `unlockedBiomeTorches` 与现有 Zone 标志（微光、神庙、地下沙漠三种样式没有来源，按否处理；`builderAccStatus[11]` 开关按开启处理）。尘粒阶段对 `handlesDust` 类型调用 `advance`。
- Desktop：启动时读取所覆盖物品的贴图尺寸，经 `ClientInput.heldItemFrame` 传入；`drawGuideDust` 对 172/6 与 `handlesDust` 类型按 `DrawDust` 的白光规则取光、用 `GetAlpha` 颜色并改为预乘混合绘制（此前 172/6 用普通透明混合，偏暗）。
- 接入后的整段 `Player.Update` 零容差结果见 `../client-caller-integration/REPORT.md` 的最新一节：`b_peace_water`、`f_surface` 通过，`h_torch_surface` 527 刻通过。
- 实机：源码构建手持水蜡烛时角色旁可见蓝色火焰粒子上升（`../forest-desktop-integration/selected-clock/gui-light/`）。手持物品本身的空闲持握贴图桌面仍未绘制。

## 复跑

```sh
cd ~/Documents/ChatGPT/Lean4Terria
lake build Lean4Terria.OriginalHeldItemLight
python3 .lake/original-held-item-light/build.py
.lake/original-held-item-light/build/replay .lake/original-held-item-light/held-lbbau2e3
python3 .lake/original-held-item-light/mutations.py .lake/original-held-item-light/held-lbbau2e3   # 约 8 分钟
python3 .lake/original-held-item-light/integration.py                                              # 私有接线原型；生产接线后其文本锚点可能已失效
python3 .lake/original-held-item-light/capture.py all                                              # 新的原版采集
python3 .lake/original-held-item-light/session-host/capture.py h_torch_surface
```

证据哈希：`evidence-sha256.json`（91 个文件）。`held-lbbau2e3/native.json` 为 `59b8df3cf7288daa9009727ac1c60adbe72052c45365c309537194277fc91ebe`。目录约 1.7 GB，主要是 `integration/*/client-replay`、`build/replay` 与 `superseded/`（较早的通过采集），可按需清理。
