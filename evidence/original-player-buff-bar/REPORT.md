# Terraria 1.4.5.8 玩家 Buff 图标栏

独立模块 [OriginalPlayerBuffBar.lean](../../Lean4Terria/OriginalPlayerBuffBar.lean)支持2/23/24/48，现补齐生产拾星实际产生的396（Mana Surge）。本次仍只改该模块与本私有证据目录，没有改Desktop、Session、Combat或Health。接线与GUI由主会话负责。[接口与调用顺序](INTERFACE.md)

## 11月18日追加：396导致正常拾星窗口退出

根线程真实机械师死亡场景掉落184法力星，正常Session拾取后产生396；旧priorityBuffs没有元数据，下一draw返回“Buff 396 has no checked icon/tooltip metadata”。现已注册实际键`BuffName.ManaHeat`/`BuffDescription.ManaHeat`，并完成动态说明。没有吞掉异常或让未知Buff空画。

在本机桌面原版执行实际初始化、Lang.GetBuffName/GetBuffDescription、Language.GetTextValue和静态表读取，得到：396显示名Mana Surge，description是带末尾空格的前缀，debuff=false、buffNoTimeDisplay=false，BuffTextHandlers不含396；本机XNB尺寸32×32。[原版元数据及UI](buffs-lozhdwgl/native.json) · [素材哈希](asset-hashes.json)

仅注册静态description仍会漏掉百分比。原版`Main.GetBuffTooltip`先以Float32计算`manaHeat*100f`，提升double后Ceiling，再减100、转int、追加`%`。新`Input.manaHeat`由caller传当帧效果值，`description`按该次序实现。原版1.2f显示21%、1.1f显示10%，改变浮点乘法的精度会实际改变文字。[原版CIL](mana396/Main.GetBuffTooltip.il)

[新专项](buffs-lozhdwgl/native.json)20场景、**113连续UI帧、18819 sprites、890字体调用**全部通过：[最终回放](396-final-replay.log)。覆盖120tick自然拾星时长输入、0/1/2/3/59/60/61/119/120/121/3599/3600计时、15个不同heat输入及关键Float32相邻值、关背包/装备页2、其他页隐藏、右键释放沿、首槽/中槽/44末槽取消和压缩。每场景携带自己的alpha及types/times，原版后的槽数组不反馈。UI未执行Player.UpdateBuffs，计时/heat是明确外部输入，不把UI采样说成游戏效果更新或自然拾星全链验收。

新回放会直接调用生产`priorityBuffs`，并与原版元数据逐项比较；不再只用native metadata构造Catalog，漏注册会真正失败。再通过桌面相同`OriginalResidentText.load`从安装Terraria.exe读取语言，建立真实生产Catalog，113帧所有字段再次通过：[实际语言加载路径](396-production-catalog-replay.log)。此验证没有依赖另外手填英文文本。

[六个新变异体](mana396/mutation-results.json)均先成功编译后由原版拒绝：漏生产注册、隐藏396计时、禁止396取消、只显示静态前缀、Ceiling改Floor、先提升double再乘100。[脚本](mutations396.py) · [日志](396-mutations.log)。旧四Buff主423帧与末槽4帧全部回归通过：[主](396-old-main-replay.log) · [末槽](396-old-last-replay.log)。合计148场景、540帧、80606 sprites、7587字体调用；新增元数据/渲染范围为396，未扩大为全Buff表。

根线程需将真实Player.manaHeat写入新Input字段；默认1只用于旧调用兼容。ResetEffects、UpdateBuffs、TryApplyManaHeat原版CIL已保存在[mana396](mana396)，游戏效果与随机调用接线归根线程。本专项没有GUI或打包，根线程仍需从真实拾星入口确认窗口保持运行、倒计时、悬停和取消。旧四Buff的原版语义未改。

## 原版依据和采集

直接执行本机桌面 Terraria.exe 1.4.5.8 的物理副本。`DrawInterface_Resources_Buffs`、`DrawBuffIcon`、`TryGetBuffTime`、`TryRemovingBuff`、`Player.DelBuff`、MouseTextHackZoom、MouseTextInner、MouseText_DrawBuffTooltip、ChatManager 与 ReLogic 字体绘制均保留原方法。背包中的 Buff 路径从原始 DrawInventory 复制 CIL 片段，保留所有局部变量、字段、分支、调用与运算，包含 EquipPage=2 的真实入口判断。

原始 CIL 见 [主采集目录](buffs-3ag8htu1)。`GUIBarsDrawInner` 的原版调用条件确认关背包状态栏还受 options / fancy UI / capture 守卫；背包中则只走装备页2。为避开真正GPU的End/Begin与其他装备绘制，采集只执行 Buff 路径与真实 MouseTextInner，不执行完整 DrawInventory/GUIBarsDrawInner。未把 C# 重写布局当作原版证据。[CIL片段与观察器](BuffPatch.cs) · [宿主](BuffProbe.cs)

原版 SpriteBatch 是无GPU的记录对象，FNA自己的 Draw / PushSprite 原样执行，记录SpriteInfo与贴图对象的身份。只把纹理像素存储替换为有真实尺寸的无设备对象。字体按本机 XNB 的全部字形、页尺寸、padding、kerning、间距和默认字符重建，真实 ReLogic 方法计算和绘制。没有用占位字宽，也没有重写其输出。字体调用观察包装仅记录参数后调用原方法，取消音效和DelBuff同样只记录事件。[XNB只读读取](prepare_assets.py) · [用到的素材哈希](asset-hashes.json)

没有打开窗口。宿主只能写自己的私有目录，真实 Terraria 存档目录禁止读取。Steam程序、FNA前后SHA-256一致，源文件未改。[主采集完整性](buffs-3ag8htu1/input-integrity.json) · [末槽采集完整性](buffs-vu9854nt/input-integrity.json)

## 动态结果

| 样本 | 场景 / 帧 | 精灵 / 字体调用 |
| --- | ---: | ---: |
| [主原版数据](buffs-3ag8htu1/native.json) → [完整回放](final-replay.log) | 126 / 423 | 61,434 / 6,609 |
| [第44槽取消补充](buffs-vu9854nt/native.json) → [回放](supplement-replay.log) | 2 / 4 | 353 / 88 |
| 合计 | **128 / 427** | **61,787 / 6,697** |

所有精灵按顺序比较贴图名和13个Float32字段、颜色、翻转，共16字段；原生textureHash是进程堆对象散列，以对应贴图名比较身份。字体调用比较字体、原文、位置、颜色、旋转、原点、倍率、深度/翻转，以及标题阴影的maxWidth与spread。图标/计时层与提示层的分界同样一致。每帧还比较44槽 types/times、alpha、mouseInterface与取消/声音事件。

每条场景从声明的初始槽、初始alpha出发，之后延续Lean自身上一帧的结果，先检查连续输入再检查输出。右键后不把原版改变后的槽数组注入Lean。计时只作为外部输入，UI模块不调用UpdateBuffs、不递减时间。元数据与字体来自本机资源；它们是规则输入，捕获的精灵/文字输出只用于比较。[连续回放](Replay.lean)

覆盖范围：

- 空栏、单状态、多状态、槽间空洞、44槽。44槽夹具使用这四种ID的重复组合，验证槽序和布局，不代表400种Buff全部覆盖。
- 800、1120、1920宽；600、630/631、680/681、704、730/731、1080高；mapStyle 0/1、mapOffset 0/260；关背包、开背包页2、其他装备页隐藏，以及跨状态的alpha延续。
- 0、0.35、0.4、0.65、0.95、1初始alpha，持续悬停、移开、严格鼠标边界、持物偏移、粗/细鼠标边框、文字亮度与屏幕边缘的提示位置。
- 计时0/1/2/3、59/60/61/119、3599/3600/3659、小时和天。tick>2才绘制倒计时，以整数tick/60生成英文缩写；3–59tick显示0 s。蜂蜜接触时隐藏Honey计时，保留图标。
- 23/24右键无法取消；2/48可取消，发出SoundID12并调用DelBuff。按住但没有释放沿不重复取消。立即压缩会影响同帧后续图标与最终tooltip；第44槽保留与删除均单独核对。

这条原版路径的alpha由悬停决定，倒计时与图标共用该颜色，并未按剩余时间实现闪烁。图标与数字用旧alpha绘制，然后hover加0.1 / 移开减0.05，夹在0.4与1之间。装备页在绘制后进一步把alpha下限提到0.65。

## 负对照

[六个变异体](mutation-results.json) 全部先成功编译，再被同一原版数据拒绝：[日志](mutations.log) · [脚本](mutations.py)。分别改错横距、用更新后alpha绘制、允许取消debuff、把悬停边界改为包含左边缘、把最后一槽错误地加入压缩、改错提示的右边距。判定依据是运行时字段不一致，未把编译失败当成检出。

首次实现还被 On Fire! 标题里的空格检出5个缺失字形，修正为原版普通文本的整串绘制后，全部字段回放通过。

## 接线与范围

入口、资源名、44槽UI状态、事件处理及分层绘制见 [INTERFACE.md](INTERFACE.md)。模块保持单文件，UI使用已有的Font / Sprite数据类型。没有打包任何原版贴图或字体。[源哈希](source-sha256.json)

当前动态范围是桌面Classic、键鼠、UI scale1、en-US，以及2/23/24/48/396，无额外饰品栏、无坐骑/宠物。除新增396外的动态属性描述、其他语言、本地化时长格式、特殊种子、BuffTextHandlers、旗帜提示、坐骑/宠物取消、手柄、非1倍率、多个UI同时竞争tooltip仍未扩大验收。options/fancy UI/capture和tooltip.noOverride的调用参数已读原版IL，未对这些组合另作动态对照。当前缺元数据的Buff返回错误，需由调用者补充核对过的配置，不静默猜测。

最初四Buff交付后由主会话完成正常GUI接线；新增396的实际图标可见性、输入互斥、F5与最终包验收仍归主会话。

## 复跑

```sh
p=.lake/original-player-buff-bar
python3 -B -I "$p/prepare_assets.py"
python3 -B -I "$p/capture.py"
python3 -B -I "$p/capture.py" supplement
bash "$p/replay.sh" "$p/buffs-3ag8htu1/native.json"
bash "$p/replay.sh" "$p/buffs-vu9854nt/native.json"
python3 -B -I "$p/mutations.py" "$p/buffs-3ag8htu1/native.json"
python3 -B -I "$p/capture.py" mana396
bash "$p/replay.sh" "$p/buffs-lozhdwgl/native.json" "/absolute/path/to/installed/Terraria.exe"
python3 -B -I "$p/mutations396.py" "$p/buffs-lozhdwgl/native.json"
```

`replay.sh` 在本专项目录编译新模块并引用现有只读依赖；不写共享构建产物。采集命令返回新的私有路径，可替换回放参数。
