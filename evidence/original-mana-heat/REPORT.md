# 法力热度、随机流与267粒子（desktop 1.4.5.8）

`OriginalManaHeat.lean`完成了原版法力星后续热度的手写Lean转译。最初正式会话在第8刻拾取184星，第10刻玩家随机游标出现34/36差异；原因是旧实现只在入场首刻处理manaHeat=0，未保留拾星后热度与随后的早期视觉随机。

原版TryApplyManaHeat(.2,2)先记录bonus=.2和duration=120，再请求AddBuff396。每刻视觉读取上一刻热度；ResetEffects把热度设1，UpdateBuffs先减timer，再加`bonus*(remaining/duration)`。因此首次热度为1+.2×119/120，最后剩0时为1。较短的刷新仍会覆盖latestDuration，但AddBuff保留更长已有时间，比例可以超过1。bonus或seconds0也会写两个latest字段，即使不加Buff。档案仅保存Buff，不保存latest字段，新角色入场不应猜测bonus。

## 原版执行与连续范围

- [最终数据](heat-a4guwv6f/native.json)：5段、434刻热度更新，每刻核对before / early visual / effects / pickup四阶段热度、latest字段、timer和完整56项随机表/游标。包含真实UpdateDead的24刻死亡场景。早视觉在dead检查前，UpdateDead随后将热度设1并清396，保留latest字段。
- [客户端回放](client-final.log)：7场景、564阶段，2,748次活粒子观察。两条声明移动输入轨迹将出生、CloneDust、运动、Player位移跟随、渐入/渐出和消失连续携带；同时覆盖视口外、6000满池、仅首/末空槽、NewDust密度.5。检查完整随机状态与slot/type/pos/vel/frame/color/alpha/scale/fadeIn/rotation/flags/customPlayer；没有把原版粒子状态回喂Lean。
- 真实[Lighting.AddLight观察](HeatPatch.cs)记录2,624次请求，位置与RGB逐位一致。仅插只读observer，然后继续原版AddLight；不更改光照方法。
- [真实DrawDust](draw-final.log)：90次方法调用、108条真实FNA SpriteInfo。覆盖蓝/白、三scale、三rotation、左右/上边界内外。全部13个Single参数、texture、color/effects、sprite次数与active写回一致。1000×120贴图尺寸另由安装版XNB只读解析确认：[尺寸](dust-texture.log)。
- [末槽成功补充](heat-2oou_74g/native.json)：24刻、19次活粒子观察，真实5999分配通过。原seed93的仅末槽场景只有压力拒绝；补充seed1避免误把该场景称作末槽成功证据。种子先由Lean搜索作为声明输入，然后重新执行原版，未修改原版输出。

所有序列只在开始设置玩家字段、种子及声明池/视口输入。客户端随后的热度、timer、RNG和粒子均由各自实现推进。C#调用原版完整TryApplyManaHeat/ResetEffects/UpdateBuffs/UpdateDead；early visual为原始Player.Update的0x0746..0x0904指令克隆，指令及所有locals保留。完整Session、其它玩家阶段随机顺序由根线程另做生产验收。

## 客户端语义

视觉尝试每刻两次NextFloat；达到阈值时先抽scale，再调用真正NewDustDirect267、抽fade/scale，CloneDust还会调用自己的NewDust并复制原粒子字段。无分配路径仍保留调用点外三次抽取。共享槽和视口由DustPool提供，克隆保留原frame，新增槽同刻进入世界Dust阶段。

267的UpdateDust先pos+=vel，然后跟随Player本刻位移；0.98阻尼、scale+.02与发光后进入公共0.99横阻尼、旋转、fade和noGravity0.92尾。绘制destination是pos−camera，origin4，GetAlpha返回自己的RGB/alpha0，并有第二层同色GetColor。DrawDust越界会写inactive。接口及接线注意见[INTERFACE](INTERFACE.md)。

## 负对照与完整性

[13个变异体](mutation-results.json)全部先编译成功，再被真实原版数据检出：[日志](mutations-final.log)。覆盖恒定bonus、只处理初始heat、漏成功抽取、旧timer比例、漏克隆抽取、克隆不复制frame、漏Player位移、错阻尼、过早清fade、错alpha、加4像素偏移、漏叠层和漏可见性写回。编译失败未计作检出。

Steam的Terraria.exe/TerrariaServer.exe/FNA.dll前后哈希相同，见各run的input-integrity.json。程序在私有目录内运行，sandbox拒绝访问真实Terraria存档并限制写入run。原版绘制调用使用读XNB尺寸的无GPUTexture对象、identity视图矩阵，以及既有录制FNA私有副本：只抑制GPU flush/scissor，保留原始PushSprite参数。DrawDust末尾只跳过GPU pixelShader恢复；几何/颜色/可见性与所有Draw调用保留。没有修改安装文件、用户存档、网络、共享游戏模块，未提交/推送/打包。

范围为普通本地单人、ChildSafety.Disabled=true、此法力视觉创建的无shader蓝/白267粒子。世界光照传播、其他任意267字段、全类型Dust联合密度计数、多人和特殊种子未声称覆盖。当前数据中的`client-still`是历史场景名，实际使用文件声明的移动输入，不作为静止轨迹证据。

## 复跑

```sh
lake build Lean4Terria.OriginalManaHeat
lake env lean --run .lake/original-mana-heat/Replay.lean .lake/original-mana-heat/heat-a4guwv6f/native.json
lake env lean --run .lake/original-mana-heat/ClientReplay.lean .lake/original-mana-heat/heat-a4guwv6f/native.json
lake env lean --run .lake/original-mana-heat/DrawReplay.lean .lake/original-mana-heat/heat-a4guwv6f/native.json
lake env lean --run .lake/original-mana-heat/ClientReplay.lean .lake/original-mana-heat/heat-2oou_74g/native.json
python3 .lake/original-mana-heat/mutations.py
python3 .lake/original-mana-heat/capture.py
python3 .lake/original-mana-heat/capture.py pressure
```

新采集使用新run。源码与主要证据摘要见[source-sha256.json](source-sha256.json)。
