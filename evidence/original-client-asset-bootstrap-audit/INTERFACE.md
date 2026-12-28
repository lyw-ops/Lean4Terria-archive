# 无GPU client采集的资源初态接口

本专项只写本目录；没有改正式Lean、其它专项、原版安装、Player/NPC/Dust/Time/Lighting逻辑。
Root/mana_heat持有完整世界采集和接线。下列是可复用私有host片段，不是发布版客户端启动器。

## 1. 真实AssetRepository与Texture元数据

`TownAssetBootstrap.cs` 的 `TownAssetBootstrap.Init(metadataPath)`：

1. 真实 `new AssetRepository(null,null,false)`，构造cache/lock，不启动缺席的async loader。
2. 原 `Request<Texture2D>(path, DoNotLoad=0)` 创建/缓存真实Asset；这个mode原LoadAsset立即返回。
3. 用原版XNB尺寸建立无GPU Texture2D对象，给Asset.Value和State=Loaded。
4. 赋Main.Assets，必须早于dedServ=false下第一次TownNPCProfiles静态初始化。

已提供只读实测metadata：

- `assets.json`：214项完整Images/TownNPCs（包括Shimmered/变体/portrait），每项原路径、SHA、尺寸。
- `npc-active-assets.json`：当前原版轨迹类型22/31/123，尺寸40×1456、40×840、42×34。
- `npc-all-primary-assets.json`：697项严格NPC_数字，ID0..696，不混Alt/Head子贴图。
- `filter-image-assets.json`：Images/Misc/noise。

需要Main.TextureAssets.Npc时，**还要**把相应真实Loaded Asset赋入Npc[id]。
若数组为空，按原NPCID.Count和字段元素类型建数组；不要改npcFrameCount。
FindFrame在client分支先读取Npc[type].IsLoaded：数组/Asset为空抛错；NotLoaded直接返回，
不能把这种跳帧当正常通过。Loaded后才用Texture.Height / Main.npcFrameCount[type]。

合并metadata应在同一个repo里seed，不能每份文件都新建repo覆盖以前的cache。
本repository没有loader/async/source服务，不能调用TransferCompletedAssets/PendingAssets或
让未声明的非0mode Request流入加载；这是明确的metadata fixture边界。

## 2. 普通Time读取的四个inactive filter

先把noise放入同repo，调用：

- `InactiveDd2FilterBootstrap.Init()`：按原ScreenEffectInitializer.Load参数注册
  CrystalDestructionColor、CrystalDestructionVortex、CrystalWin。
- `MoonLordShakeBootstrap.Init()`：原MoonLordScreenShaderData("FilterMoonLordShake",false)。

均为原ScreenShaderData/Filter构造、VeryHigh(4)、原Filters.Scene索引器注册。
Vortex调用原UseImage(noise,0,null)；Color调用原UseColor(1,0,.75)/Intensity1/Opacity.8。
保持普通无DD2/无MoonLordCountdown的Active=false初态，不调用全Load/Apply/GPU。
Main.UpdateTime自身的所有Filters.Scene key只有MoonLordShake；同名UpdateTime辅助方法中
DD2Event读其余三个。不要因此称其它event/GPU shader已经覆盖。

## 3. 明确声明的截图camera投影

`CaptureCameraProjection.Init()` 仅适用于现有host已创建CaptureManager.Instance但camera为空的情形，
调用时要求dedServ=false。它不调用完整GPU构造，不改任何getter，也不每tick强制false。

必须进入数据头的投影字段：

```text
projection = CaptureCamera managed inactive initial state, no GPU constructor
type = Terraria.Graphics.Capture.CaptureCamera
_captureLock = new System.Object
_renderQueue = new Queue<CaptureChunk>
_activeSettings = null
GPU fields (_graphics/_spriteBatch/frameBuffers/waterTarget) = null
CameraExists = true
Main.CaptureModeDisabled = true
fullCameraConstructorInvoked = false
getterPatched = false
```

这是Root明确接受的无GPU初态投影。Main.CaptureModeDisabled不是get_IsCapturing的早退gate，
单设该flag不能修复空camera。真实Camera getter会锁_captureLock并检查_activeSettings；
因此不能给一个只有null字段的未构造camera。

## 已验证范围

最终独立desktop单元 `bootstrap-b37gac5h/native.json`：160次完整原profile选图全部为声明
Loaded对象；64次完整DD2.UpdateTime与MoonLordShake查询保持inactive；64次原CaptureManager→
CaptureCamera查询false，真实CaptureSettings非null反例得到true，恢复null得到false。

与server比较16个相关完整CIL（含locals/stack/EH），15个完全同；CaptureManager.ctor有实际
差异：desktop调用FNA Game.get_GraphicsDevice，server调用始终返回null的Terraria.Server.Game stub。
不能把后者构造升格为desktop GPU初始化。世界连续回放由mana_heat持有，本专项没有重采。

真实desktop.rename-host接下来卡在FNA平台窗口/driver初始化；只读分析见FNA_WINDOW_NOTES。
本接口不宣称完整桌面启动、GPU、音效设备或GUI通过。
