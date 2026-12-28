# z_hammer_platform 第254刻随机流分叉：独立诊断

**已定位：既有法力回满特效遗漏 ManaV2/物品动作门控，与本刻蜡烛支撑清除无关。** 当前生产源码的 `Health.advanceMana` 一旦从不足回满便无条件 `rng.skip 5`，而原版 `Player.UpdateManaRegen` 在 `ManaV2 && (itemAnimation > 0 || reuseDelay > 0)` 时会抑制回满特效。保留数值恢复，但不执行五次尘粒尺度抽取。

本任务只在 `.lake/original-candle-hammer-audit` 写文件；未改生产源码、已有证据、真实存档、安装、网络、Git或GUI。根线程负责正式补丁和最终验收。

## 独立复现及具体状态

使用当前生产源码私有重编译，原始 `run-z_hammer_platform-pq0903hv/native.json` 声明初态和441刻输入。自身State/RNG从startArchive连续携带；原版每刻输出只作比较，不回填。未使用tolerate。

- [baseline-replay.log](baseline-replay.log)：精确复现首差第254刻，UpdatePlayers游标Lean9/原版4，此前253刻的玩家、地形、背包、物品、四随机流和绘制扫描检查均未失败。
- [trace-replay.log](trace-replay.log)：私有Session观测表明第254刻入口游标1；mana visual后仍1，`advanceMana`之后、grab之前变6，随后常规抽取变9。敲击和手持发光阶段没有新增抽数。
- 第254刻物品196（Wooden Hammer），鼠标左键已释放，但**入口itemAnimation=10**、reuseDelay=0；statMana19/20、manaRegenCount108。本刻regen13，恢复到20、余count1。五个额外样本来自既有Health.advanceMana，不能用mouseLeft作为门控。
- 原始记录的本刻KillTile/NewItem累计值不变，没有tilesChanged；左平台蜡烛第51刻、右平台蜡烛第227刻已脱离支撑，不能把迟到的随机差异归到第254刻蜡烛分支。

复现命令（从仓库根目录运行；只写本审计目录）：

```sh
python3 -B -I .lake/original-candle-hammer-audit/build.py baseline
.lake/original-candle-hammer-audit/build/baseline/candle-replay \
  .lake/forest-desktop-integration/mechanic-hurt/post-skeletron.wld \
  .lake/original-candle-placement/run-z_hammer_platform-pq0903hv/native.json
```

## 原版实际调用点与只读观测

对原有物理私有host再复制一份，只在随机采样及UpdateManaRegen入口增加**只读**观察；输入commands.bin逐字节不变，仍连续执行全部441刻。执行限制在审计run目录内写，实际Steam和玩家存档读取被阻止。成功运行位于 [observer-917ad9yv](observer-917ad9yv/)。其result.bin与原始完整result.bin **逐字节相同**，不是只比最终状态。[运行日志](observer-mana-run.log) · [精简调用记录](native-call-summary.json)

运行时入口实测：`Main.myPlayer=1 / whoAmI=1 / ManaV2=true / gameMenu=true / itemAnimation=10 / reuseDelay=0 / statMana=19 / statManaMax2=20 / manaRegenCount=108`。

本刻真实Player.Update只执行三次Main.rand采样：

| 入口游标 | 实际调用栈 | 调用 |
|---|---|---|
| 1 | Player.Update → CheckCrackedBrickBreak | Next(2,12) |
| 2 | Player.Update → CheckCrackedBrickBreak | Next(2,12) |
| 3 | Player.Update → ItemCheckWrapped → ItemCheck | Next(3) |

没有来自UpdateManaRegen的采样。这里不是Dust.NewDust的headless哨兵删掉五次：尺度的Next(20,26)本来在NewDust调用**之前**，整个特效块因门控没有进入。

[服务器CIL](Player.UpdateManaRegen.il)与[桌面CIL](Player.UpdateManaRegen.desktop.il)的全部指令已逐行相同：

- IL_0000–0015：local0 = itemAnimation>0 || reuseDelay>0。
- IL_03ee–03f8：ManaV2 && local0时将“本轮确实恢复了一点法力”特效flag清false。
- IL_040b–041b：只有本地玩家且flag true才进特效块。
- IL_046a–047f：五次循环分别先Next(20,26)再Dust.NewDust(type45)。
- IL_04cd：无论是否画特效，最终法力仍夹到上限。

首次observer的计数比较使用了不匹配的IL整型宽度，启动即InvalidProgramException，未执行场景；保留失败run，不计入成功证据。加Conv_U8后两次成功只读运行均与原始result.bin逐字节一致。全部run的安装/世界/既有输入前后哈希相同，见[integrity-summary](integrity-summary.json)。

## 私有补丁因果验证

[fix_build.py](fix_build.py)仅编译私有Health和Session变体：Health.advanceMana新增可选isUsingItem参数，只有full且!isUsingItem时保留skip5；Session用**物品阶段递减前**的itemAnimation>0传入。

- [fix-replay.log](fix-replay.log)：原始完整z_hammer_platform **441/441刻零容差通过**；441draw/443 LightTiles、1198占用NPC槽检查、92378地形检查、四随机流每刻完整table/cursor、全部玩家/背包/物品/场景检查通过。
- [idle-full-mana-control.log](idle-full-mana-control.log)：shadow_surfaces **276/276刻零容差通过**；该轨迹在第255刻入口animation0时法力19→20，仍执行原版五次抽取。此正控防止以全删skip5来迁就失败场景。

建议根线程按 [suggested.patch](suggested.patch) 的已测最小改动接线；完整原版门应为 `ManaV2 && (itemAnimation > 0 || reuseDelay > 0)`。此私有补丁针对现有Session声明的reuseDelay=0范围，用animation>0已经足够。日后支持reuseDelay或可变ManaV2时，应将这些真实状态传入，不能宣称本补丁已覆盖。无需改HammerForeground、BankMining、ChestMining来解决这个首差。

```sh
python3 -B -I .lake/original-candle-hammer-audit/fix_build.py
.lake/original-candle-hammer-audit/build/fix-mana-effects/candle-replay \
  .lake/forest-desktop-integration/mechanic-hurt/post-skeletron.wld \
  .lake/original-candle-placement/run-z_hammer_platform-pq0903hv/native.json
```

边界：这里仍是gameMenu=true的原版整段headless证据，不包含真实client尘粒45分配/生命周期或整屏视觉；不替代另两项client尘/hover审计、不宣称整个锤子/蜡烛模块完成。未做新全量Tests、GUI、打包或发布。所有既有源码及输入在诊断后仍与基线哈希一致。当前诊断完成，交由根线程集中整合。
