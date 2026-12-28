# 三类蜡烛悬停与右键：desktop 1.4.5.8独立审计

普通单人目标：Water/Peace/Shadow Candle，tile49/372/646。无GUI、无网络或Git变更。所有数据和后续提案均在本私有目录；最初按分工创建的正式模块在收到冲突协调后冻结，未再修改，也没有接共享Session/Desktop。可采用提案与SHA、完整caller合同见 `INTERFACE.md`。

## 原版来源与实现事实

Desktop Terraria.exe SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。`meta-gayw6od4/` 保存真实IL，重点是：

- `Player.LookForTileInteractions-100665812.il`
- `Player.TileInteractionsMouseOver-100665836.il`
- `Player.TileInteractionsUse-100665818.il`
- `Player.UpdateReleaseUseTile-100665783.il`
- `Player.Update-100665742.il`
- `TriggersSet.CopyInto-*.il` / `TriggersSet.ShouldLockTileUsage-*.il`
- `Main.MouseOversClear-100666990.il` / `Main.DoUpdate-100666649.il`
- `TileReachCheckSettings.GetRanges/GetTileRegion/.cctor-*.il`

悬停三种分别写noThrow2、Enabled=true、ID148/3117/5322，与frame开关无关。完整MouseOver末尾还会在gamepad且cursorItemIconText为空时清Enabled/ID，但保留noThrow2。Look的raw-pointer匹配与Simple范围均不可省略。Wires radial打开或玩家拥有651号投射物时，Use提前返回，hover仍执行。

Use要求tileInteractAttempted与releaseUseTile，frameX正数减18、零或负数加18，按signed-short写回；成功写happened与grappleCooldown3，另有SendTileSquare。**这条路径没有声音请求，也没有RNG抽取**。没有擅自调用Wiring.HitSwitch或加菜单音效。

阶段与release细节必须按INTERFACE实现；尤其Look在ItemCheck之前，也在普通碰撞移动之前，不能把“当刻最终位置/放置后的格子”当作其入口状态。

## 完整原方法的独立连续矩阵

`meta-s37p3qb4/native.json` / `direct-replay-final.log`：**65段、286对完整LookForTileInteractions与UpdateReleaseUseTile、104次实际frame编辑**，全部交互State字段、signed-short frame、声音调用计数、完整56项随机表/游标通过私有Lean reference回放。

每场景只在开始建立真实Player对象、声明的空512×512完整Tile数组与蜡烛格、种子42、初始release/lock/text；后续输入是声明的按键控制、UI/map/bestiary/paused、smart候选、游戏手柄/NPC悬停、非tile拦截、wires及投射物计数。原版和Lean分别持续携带状态及所有蜡烛frame，不把上一刻原版输出回喂Lean。

覆盖三种蜡烛按下/长按/松开、纯hover、inactive、actuated，frameX为−32768/−18/−1/0/1/17/18/19/36/32767，完整box范围四边内/外，UI重装release、map/bestiary早退保留旧attempt、smart指向其它格/空指针区域、游戏手柄空/非空icon文本、651正/零/负计数、wires先hover、lockTimer、聊天气泡/其它交互拦截，以及远端/server早退。

这里直接设置的是**Look入口的controlUseTile**，不是物理MouseRight：例如故意给mouseInterface=true、controlUseTile=true的阶段输入，Look自身仍可能Use；完整CopyInto会在先前阶段过滤此组合。不能据直接矩阵跳过CopyInto，或把它当作完整Main/GUI/Player.Update等价证明。

真实原版Look/MouseOver/Use/UpdateRelease均调用完整方法；只在Use的SoundEngine调用点加独立只读计数，不替换原分支。没有GPU。完整方法无异常返回，声音计数全0，完整RNG自种子42保持一致。

## 完整Player.Update原版时间线审计

`whole-audit.log` / `whole-audit-results.json`：**7条原版完整时间线，237次真实Player.Update**。宿主仍按已验证的原版世界阶段顺序运行NPC/Gore/Projectile/Items/Time和真实LightTiles；不运行Dust、液体和WorldGen.UpdateWorld。gameMenu=true导致NewDust哨兵早退；dedServ=true不实际播放声。这是完整原版执行和阶段观察，**不是独立Lean完整Session回放**。

原版入口/出口observer记录dropItemCheck、LookForTileInteractions和UpdateReleaseUseTile的状态；移动专项还记录其真实位置IEEE位。observer只写新增Probe字段，不改原版玩家字段、分支、地形或随机流。

| 数据目录 | 完整Player.Update | 重点 |
|---|---:|---|
| run-y_right_click-vhkpccmd | 72 | 放水蜡烛，再三次按/松与长按 |
| run-audit_water-_su9okf6 | 24 | 预放水蜡烛、范围、UI release |
| run-audit_peace-540njirg | 24 | 同上，和平 |
| run-audit_shadow-y_ntfhn2 | 24 | 同上，暗影 |
| run-audit_cursor_first-jcork9_o | 30 | cursor首刻进入/稳定hover/离开后的丢物 |
| run-audit_range-w6l_43nh | 34 | 实际玩家box四边Simple范围 |
| run-audit_moving-k74i5vbq | 29 | 移动前范围反例 |

关键可直接复用的反例：

1. **放置不是当刻hover。** 72刻轨迹第7刻由ItemCheck放下49，此前Look已执行，所以该刻noThrow0；第8刻才2。33/46/59刻frame分别18/0/18；60..64长按仍进Use，但release=false不再切换。33刻cooldown3，随后Look入口2/1/0。
2. **UI里的松开不能重装release。** 三种预放轨迹17..19刻mouseInterface=true，controlUseTile=false、release=false；范围内hover仍写2。20刻离UI再按右，仍不能toggle；21刻松开末尾rearm，22刻再按才toggle。
3. **hover不能提前到drop。** cursor轨迹第3刻首次进入蜡烛并同时右击，先丢掉木材2、清release，再hover写2，当刻不toggle。等真实掉落动画结束，第18刻另拿木材3；稳定hover每刻noThrow2→drop后1→Look后2，第21刻右击只切frame18，3木仍在cursor。25刻离开hover变1，26刻变0，28刻场外右击丢3木。早期14刻探针没等待掉落动画，不能拿其“忙碌时没drop”当noThrow阻止的证据；新版30刻已经修正。
4. **普通移动后body会错一刻。** 移动轨迹第9刻Look入口X=51935.67578125，完整Update结束X=51936.234375。目标x3240在旧box左边界内、在新box外；原版该刻noThrow2，下一刻0。把Look移到bodyMove之后会错过此刻hover。

全237刻实际TileInteractionsUse声音调用计数0。前三种预放轨迹都只在3/10/22刻切frame；范围轨迹只在5/13/21/29刻切，覆盖四边闭区间。以上均由audit_whole.py断言，而非肉眼挑图。

## 编译负对照与范围

`mutation-results.json` / `mutations-final.log`：**16个私有reference变异体**全部成功编译后由真实数据运行期检出，覆盖长按重复toggle、点击才hover、smart无指针也hover、零frame向负、硬snap frame、范围边缘排除、忽略651、wires跳过hover、UI错误rearm、map清旧attempt、Use过早清release、漏grapple3、忽略锁计时、游戏手柄错误icon、noThrow1和错误水图标。

这是reference合同的负控，不冒充Root/Claude正式共享接线的负控。Root采用提案后仍需对实际Session/客户端集成验证。新增beginUpdate/clearMouseOver辅助按精确CIL转译；普通cooldown观察支持其常规分支，但没有把全部参数组合另计入286对Look矩阵。真实完整GUI、智能交互候选系统、NPC聊天/游戏手柄控制、特殊重力/坐骑/绳索等调用链未声称完成。

## 私有安全与复跑

原版安装/真实存档未修改。Mono世界宿主使用物理私有副本，sandbox禁止读Steam与用户存档，写入仅本run；每个世界run前后哈希核对Terraria.exe / TerrariaServer.exe / FNA.dll及两份原世界。Desktop直接方法宿主也复制程序集并限制写入run、禁止用户存档，input-integrity.json核对两exe和种子世界（该旧工具的清单不含FNA，不能把它写成三文件全哈希）。未分发原版资产。

失败保留：首次MetaProbe漏using Linq的编译错误；Observer重复创建同名Probe字段造成AmbiguousMatch，修为复用字段；talkNPC是属性而非字段；首份reference遗漏gamepad尾部，被真实矩阵检出后只修私有reference。均不计成功负控。

```sh
LEAN_PATH=.lake/build/lib/lean lean -o .lake/original-candle-interaction/Reference.olean .lake/original-candle-interaction/Reference.lean
LEAN_PATH=.lake/original-candle-interaction:.lake/build/lib/lean lean --run .lake/original-candle-interaction/DirectReplay.lean .lake/original-candle-interaction/meta-s37p3qb4/native.json
python3 .lake/original-candle-interaction/mutations.py .lake/original-candle-interaction/meta-s37p3qb4/native.json
python3 .lake/original-candle-interaction/audit_whole.py
python3 .lake/original-candle-interaction/timeline.py audit_cursor_first
python3 .lake/original-candle-interaction/meta.py
```

重新采集会新建run；audit_whole.py固定引用本报告的既有7份证据。
