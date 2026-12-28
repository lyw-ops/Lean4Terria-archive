# client资源冷启动调查与声明初态

本专项仅拥有本目录。Root/mana_heat拥有世界采集，正式模块与其目录均未修改。
目标是把client的原Player/NPC/Dust/Time/Lighting方法继续执行，不通过dedServ=true、
删NPC、跳分支、ignoreErrors或getter固定返回来掩盖缺资源。

## 进展与真实来源

首异常是mana_heat原 `run-y_pick_candle-_i4x8jhi/trace.txt` 的TownNPCProfiles静态初始化，
LegacyNPCProfile ctor的Main.Assets为空。读实际ReLogic ctor/Request/LoadAsset后，采用
真实repo三参数构造（不Start async）、原Request mode0建cache、真实尺寸/Loaded容器。
本机所有214个TownNPCs XNB只读解析，独立desktop冷cctor成功；立即给mana_heat片段，
没有等待更多测试阻塞其首条client。

随后其完整dedServ=false流程真实越过NPC、Dust和Time；各个冷差由原资源初态补齐：
FindFrame的TextureAssets.Npc容器、DD2的三filter、Main.UpdateTime的MoonLordShake、
Lighting SceneMetrics的CaptureManager camera。世界更新没有由本专项重采或改写。
完整世界pipeline当时仍来自server.exe，这是来源边界；后来mana_heat改用physical desktop
并只rename assembly identity适配RPC，真实Main→FNA Game构造卡在无GPU平台窗口/driver。
本专项不能把旧server诊断或独立资源单元升级成完整desktop启动。

## 资源API与关键事实

详见INTERFACE。Repo使用真实 `new AssetRepository(null,null,false)`；
`Request<Texture2D>(name,DoNotLoad0)`原LoadAsset第一分支返回，依靠原cache和lock，
不私改_assets。填Value与State=Loaded后，正常Request fast path返回该真实Asset。
ReLogic相关两constructor与Request的CIL，同mana_heat实际Mono metadata逐字相同，
在relogic-host-parity.json。

Legacy/Variant/Stacked/Transformable profile方法只是选择Asset；不能仅以cctor不异常
证明资源已ready。提供214 Town、当前NPC22/31/123、697 primary NPC0..696、noise一项
metadata（均含路径/SHA/尺寸）。Npc数组也要绑定真实Asset；不改npcFrameCount。
缺Value/Loaded时FindFrame会提前返回或后续加载出错，不能拿空资源作为正常帧证据。

完整DD2.UpdateTime在!Ongoing&&!dedServ时依次Deactivate三filter并ret；
Main.UpdateTime直接filter引用只有MoonLordShake。原注册参数、UseImage/Color等均保留。
Filter.IsActive只读Active，Deactivate只写false，inactive分支无需GPU shader Apply。

CaptureManager dedtrue构造只创建CaptureInterface，camera留null；dedfalse getter即使
CaptureModeDisabled=true也必须访问camera。真实CaptureCamera getter需要正常lock，
检查_activeSettings是否非null。候选 `new CaptureCamera(null)` **真实native失败**：
SpriteBatch(graphics)在GPU RenderTarget catch之前抛ArgumentNull；完整EH显示try从0047开始，
SpriteBatch构造在003d。保留capture-camera-positive.log，不把此候选说成可行。

Root随后明确授权managed inactive projection：真实类型未构造对象，正常lock与Queue，
settings null、GPU字段null、CameraExists/disabled标记，原getter完整执行。
它是一次声明初态，非完整GPU构造、非每tick强制false。源/data头明确projection与exactFields。

## 独立native正反例

最终 `bootstrap-b37gac5h/native.json` / audit-results.json：

- **160次原GetTextureNPCShouldUse**（40个profile×2variation×2alt）全部返回声明Loaded对象。
- **64次完整DD2Event.UpdateTime**，真实四filter保持inactive；同时查询原MoonLordShake IsActive。
- **64次原CaptureManager→CaptureCamera IsCapturing**，dedServ=false，均false；
  分别设置真实CaptureSettings非null得true、恢复null得false，证明未替换getter返回值。
- 三个独立新进程负fixture：Main.Assets不赋值复现原NullReference；不设Loaded虽cctor成功，
  160个选图全部不ready；不注册filter复现原MissingEffectException。

这是真实desktop.exe的物理私有副本，完整原方法未改。Texture为无GPU元数据对象；
Camera为明确投影。不是完整Player/NPC世界回放，独立probe没有GUI、声音播放或GPU。
最初profile矩阵把6变体的猫/狗也声明到variation7，真实方法索引越界；保留该失败日志，
收敛为事先声明的0/1普通变体后通过，不把无效fixture算源码负控。

## desktop/server的明确差异

保存16个相关方法完整instructions/locals/maxStack/EH，15个逐字相同，包括
CaptureManager cctor/getter、CaptureCamera ctor/getter、LightingEngine.ProcessArea、
Main.UpdateSceneMetrics、SceneMetrics.Scan/ScanTiles/AddPlayerEffects、Filter和Shader核心。
唯一区别是CaptureManager.ctor IL001e：

- desktop调用Microsoft.Xna.Framework.Game.get_GraphicsDevice。
- server调用Terraria.Server.Game.get_GraphicsDevice，其完整体是ldnull;ret。

所以server即便用dedfalse构造manager，也不能当真实desktop GPU构造。投影只证明其声明
inactive状态下的getter/Lighting分支；不能把15/16局部parity称整个world所有callee都等价。
NPC.UpdateNPC/FindFrame另读完整CIL相同，仍不替代所有世界阶段的来源审计。

## FNA窗口仍未完成

同一官方FNA.dll（hash46d201…）有SDL2与SDL3；默认是SDL3。首次只dumpCreateWindow导致
误判来源不同，已明确撤回并补全cctor/ProgramInit。FNA_WINDOW_NOTES记录实际选择、
不同入口与仅供审查的无GPUbackend候选。候选尚未native验证，本专项没有修改FNA窗口代码。
不得把这一调查写成真desktop冷启动已通过。

## 守护与交付

每个独立run前后守护本机Terraria.exe d52c7ea7…、TerrariaServer.exe513d8295…、
FNA.dll46d201f5…，全部相同。运行物理私有副本，sandbox写入限run，禁止真实用户存档读取；
XNB只读解析，未改安装或用户文件。没有GUI/Git/网络，也未关闭/创建用户窗口。

可复制的四个C#片段和metadata见INTERFACE。audit_results.py只验证本专项证据；
source-sha256.json绑定源码、CIL、正反例与依赖。后续整合/完整desktop运行属于Root/mana_heat。
