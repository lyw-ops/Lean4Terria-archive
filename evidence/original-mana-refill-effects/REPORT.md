# 1.4.5.8 满蓝效果 / dust45 独立交付

本轮完成并释放[OriginalManaRefillEffects](../../Lean4Terria/OriginalManaRefillEffects.lean)：原版完整满蓝效果门控、5次尺度抽取、真实共享池分配、调用点velocity/noGravity/noLight语义、45专属连续更新和Lighting请求、GetAlpha与DrawDust。稳定API与root接线顺序见[INTERFACE](INTERFACE.md)。不改Health/Session/Combat/Desktop/HeldItemLight，不覆盖旧hammer审计证据，不开GUI、网络或Git。

## 固定原版及方法范围

本机桌面Terraria1.4.5.8，Terraria.exe SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。由物理私有副本运行.NET宿主，限制写本次run，拒绝访问真实玩家存档。

原版完整Player.UpdateManaRegen和Dust.NewDust/UpdateDust/GetAlpha保持其逻辑；观察SoundEngine.PlaySound(25)、Lighting.AddLight，原调用仍执行。Main.DrawDust只替换声明的Lighting.GetColor夹具，并跳过GPU shader-state恢复；其可见性、GetAlpha、scale/rotation、SpriteBatch.Draw及FNA SpriteInfo规范化仍原版执行。FNA使用既有记录接口，仅避免GPU flush/scissor。音频后端未初始化，确认的是调用请求，不是播放或Pitch。

[原版满蓝块CIL](il/Player.UpdateManaRegen.il)：restored且满蓝且本地才触发；ManaV2 && (itemAnimation>0 || reuseDelay>0)抑制特效。五次循环每次先Next(20,26)*.1，再NewDust45（20×42、alpha255、color默认），返回槽noLight=true/noGravity=true、velocity*=.5。即使返回6000哨兵，尺度抽数仍发生。noLight不能误读为没有Lighting请求：45仍以scale*.1的(.6,.2,1)发光，并有更快缩小和跟随玩家的分支。

## 最终动态证据

[最终数据](refill-w7q1sdii/native.json)64场景，原版每一阶段的完整RNG表/游标与全部相关粒子Float32位字段逐项对照：

- 853次完整UpdateManaRegen；229个实际45出生。
- 1590次连续Dust.UpdateDust粒子推进；1837个活粒子/GetAlpha观察；1590次实际Lighting.AddLight请求。
- 16组local/ManaV2/itemAnimation/reuse组合，加未满、已满无恢复、disabled headless、full/last/mixed/prefix3100/3700/4300/4900/5500和6个视口边界。压力模式多seed，验证拒绝与抽数位置；capacity6000、初始dCount0。
- 3条各240阶段的静止/移动/湿身轨迹，每40阶段用声明输入扣一点蓝；其余mana/count、RNG、粒子状态持续携带。没有从原版逐tick入口恢复任何这些状态；原版输出只作断言。声明的动作/速度/wet、扣蓝是输入。
- 135次实际Main.DrawDust调用，81条真实FNA SpriteInfo；覆盖scale/rotation及裁剪边缘、active写回、16个贴图/颜色/几何字段、绘制前后完整RNG不变。GetAlpha45的RGB×.75/alpha0不能用普通alpha混合抹掉。

[replay.sh](replay.sh)只在本目录重编并运行上述两类回放，[final-replay.log](final-replay.log)两项均PASS。

## 成功编译的负控

[mutations.py](mutations.py)22个独立变异体全部成功编译，再被动态字段或随机表拒绝；[结果](mutation-results.json)与[日志](mutations.log)保留首差。覆盖遗漏restored/满蓝/local/动画/reuse/ManaV2门、少一次尝试、尺度范围、哨兵冒充client、丢共享池占位、错type/alpha/noGravity/出生半速、更新阻尼/湿身跟随/小scale缩小/发光、普通alpha公式、错origin、相机向0截断顺序及丢绘制失活写回。

初版绘制夹具沿用267的alpha200，正向对照正确报告色差；改为本路径真实出生alpha255后重新采集并先确认两项正向通过，再在同一最终数据重跑全部22个负控。早期19个结果不作为最终通过依据。末次核查补正相机先转int再减边界的顺序，增加正负小数相机135绘制与对应负控后再次全通过。历史run保留，不改旧记录。

## 整合要求与明确边界

emit拥有所有回满效果RNG，不能与Health.skip5重复。应先取得不消耗回满效果随机数的数值恢复结果，再传真入口动作字段/恢复事件、共享池与RNG。World Dust阶段传当前本地玩家velocity/wet，保存active并释放槽；Draw按slot顺序传真实tile light，保存离屏失活写回。复用普通allocation用于占位，不能把45交普通DustParticle.advance。返回Light是传播请求，不实现整片场景Lighting。

这里是无窗口宿主中的真实client分支，不是整段Player.Update/Session联合证明、GUI或像素截图。只有refill-born45、noLight/noGravity、fadeIn0、color0、无customData/shader/fullBright、ChildSafety.Disabledtrue；任意45字段和多类型池共同Update/全局dCount演化未扩大。GetAlpha/Draw使用声明RGB(96,128,192)/A255，完整场景光另验。满蓝声音只验请求，真实音频后端/Pitch未验；普通ManaRegen数值恢复由根线程拥有，装备/法术延迟/特殊模式未在本模块重做。

所有run的安装/原始世界guard前后相同，见[integrity-summary](integrity-summary.json)。本模块/API已release；固定交付见[source-sha256](source-sha256.json)。Root负责正式接线和避免双抽、联合回归/GUI/打包；本专项没有提交、推送或发布。
