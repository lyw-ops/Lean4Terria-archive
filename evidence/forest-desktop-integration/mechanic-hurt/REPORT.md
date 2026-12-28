# 原版地牢居民伤害和门的正式会话

生产入口使用真实 `OriginalSession.startArchive` 与连续 `State.step`。只设置声明的初始位置、长免疫及可选初始NPC夹具；不注入原版逐刻AI输出。`session_capture.py` 原版宿主运行单人Classic普通世界，NPC低槽先更新，高槽读取旧状态。

- `session-3246-566-f1v3myx1`：1200刻、937次123更新、5650个占用槽检查，player/spawn/NPC/time四流完整表和游标逐刻一致。最终210个门邻域格匹配，但没有成功开门，不能把它当成功开门证据。Town兼容重构后 `town-compat-natural.log` 重跑通过。
- `session-3246-566-we0vqksp`：4刻受控123仅5HP，与31相交死亡，原版星184×1槽0、生命/击退/死亡后的同刻移动、事件hit→killed、五个碎片请求及四流一致。Town兼容与新真实Gore池后分别重跑通过；新日志在 `.lake/original-gore/work/production-death.log`。
- `session-3310-600-bi2zon7g`：原版保存的平地地牢门通道，76刻、39次123更新、191占用槽与四流通过；285最终邻域格含6个实际打开type11的正确frame已写回正式地形。日志 `flat-door-76-native.log`。不是把180刻数据截断：为76刻单独重新采集。
- `session-3310-600-0qcsv6lh`：180刻轨迹曾在77刻遇未支持NPC685；685正在另外接入，旧失败保留，不过滤自然出生。

两个成功编译的生产负对照在 `mutation-results.json`：丢NPC掉落第1刻检出；丢回血计数第710刻检出。OldMan/Guide/Town专门验证见 `.lake/original-dungeon-mechanic/npc-hurt/town/REPORT.md`；3111次是恢复/受伤阶段连续核对，后续Town AI使用记录的阶段入口，不能写成完整3111个独立Session更新。

## 死亡碎片的正式调用链（11月18日）

新增 `--gores` 原版采集运行真实UpdateGores、UpdateItems，并设置ignoreErrors=false；它补了无图形宿主的真实Lighting.Initialize与三种未加载Asset对象。原Gore/NPC/碰撞/物品方法保持原版，初始贴图加载集合明确为空。原先漏跑Item阶段会使星停在原地；直接加Item阶段又因缺光照被ignoreErrors悄悄换成空Item，已找到真实异常并修正宿主初始化，没有修改生产掉落来迁就错误采集。

`session-3246-566-k4qoqj31`：40个正式刻，初始致死NPC在3236/566，玩家在3246/566，避免这一碎片专项混入拾星。五个碎片于NPC阶段分配真实池槽、同刻在投射物前更新，连续200次位置/速度IEEE位、旋转/scale/light、寿命、active/sticky/behindTiles/frameCounter、槽位与四随机流全部匹配。完整Gore独立范围见 `.lake/original-gore/REPORT.md`。

靠近玩家的另外原版轨迹 `session-3246-566-ivl0vp56` 在8刻拾星，10刻Player RNG出现差异：已有生产代码添加396，但未保存manaHeat和后续视觉抽数，另外Buff UI缺396元数据会退出。两者已独立分工修复，不能把这条轨迹当通过；原始失败和JSON保留。

每次原版执行有 input-integrity.json 守护原安装与输入文件，输出仅私有副本。当前没有提交/推送；完整应用与签名包验收由根线程负责。

## 418-job调用链回归与环境蜡烛修复

旧近距轨迹失败已保留。新160刻 `session-3246-566-hly2__j6` 在拾星后完整携带manaHeat/latest字段，118次Bound更新、513占用槽与四流通过，396跨第8刻拾取至128刻到期。最初恢复全44格核对时第1刻检出原版86/time1而Lean空；新增OriginalCandleBuffs并在真实已有zone扫描累积计数，缓存zone交给alive refresh/Spawner后，全部160刻44种类与44计时、mana/regen/heat原始位、四随机流完整表/游标通过。日志 `.lake/original-candle-buffs/root-session-160.log`。此处原版无图形scan只在夹具初始设置，玩家静止，不能证明完整Lighting state1场景缓存时钟。

同一新构建回归 `session-3310-600-ig67yafh` 96刻：38刻123、77刻685自然出生，59次Bound、20次Old Shaking Chest、271占用槽、四流及285地形格（6个实际打开门格）通过；日志root-session-96.log。1200刻自然轨迹同样重跑通过，937 Bound、5650占用槽、四流及210地形格；日志root-session-1200.log。96刻之后97刻出现的NPC70由独立Codex转译，未删原版出生来延长已通过范围。
