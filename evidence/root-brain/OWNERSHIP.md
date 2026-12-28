# 接线归属（Root 制定，2026-11-19，用户要求把接线拆给第二个主会话）

两个主会话共用同一个工作区（main 分支），**按文件划分归属，任何文件只有一个写入者**。叶模块会话只写自己新建的 `Original<Name>.lean` 和 `.lake/original-<slug>/`，不受本表影响。

## 主会话 A「Lean4Terria 项目接管」（session-redacted）：世界、NPC、时间、入口

独占以下文件：
- `Main.lean`、`lakefile.lean`、`Lean4Terria.lean`、`native/*`、`scripts/*`、`Tests.lean`
- `Lean4Terria/OriginalSession.lean`、`OriginalDesktop.lean`、`OriginalCombat.lean`
- `OriginalForest*.lean`、`OriginalForestSpawn*`、`OriginalLuck*`、`OriginalTorchLuck`、`OriginalTimeCaller*`，以及现有的天气、夜晚、死亡、受伤运行时文件
- 现有的其他已接线 Original* 文件（不属于下面 B 的新文件的，都归 A）

负责的路线：G01 时间和天气 → G02 首夜、洞穴、群落 NPC → 首领与进度（G06）、居民与住房（G07）、世界模拟。

## 主会话 B「Lean4Terria 接线 B：玩家动作与光照渲染」：玩家侧和画面

只写自己**新建**的胶水文件：
- `Lean4Terria/OriginalPlayerActions.lean`（+同名子目录）：ItemCheck 分发，接 MiningTools、HealingPotions、WeaponStats、BowUse、PlayerArrows，以后的物品动作也接在这里。
- `Lean4Terria/OriginalProjectiles.lean`（+同名子目录）：统一的投射物池（原版 `Main.projectile` 1000 槽、`NewProjectile` 分配、逐类型更新分发）。现有 Combat 里的刺击、向导箭、墓碑投射物，由 A 通过挂接点一次性迁移进来。
- `Lean4Terria/OriginalLightingRuntime.lean`：把 LightingEngine、TileLightSources、TileLightMask、LightMap、MapExploration 组装成每帧可用的光照和地图接口，替换 `OriginalDesktop` 里按深度算灰度的 `lightAt`。
- `Lean4Terria/OriginalPlayerDrawRuntime.lean`：接 PlayerArmorDraw 等角色绘制层。
- `TestsPlayer.lean`：B 自己的回归，作为独立的 test exe（lakefile 条目由 A 加一次）。

负责的路线：G03 物品动作与玩家投射物 → G04 装备、前缀与属性 → G09 光照、渲染层序、地图。

## 挂接点（socket）规则

- B **不改** A 的任何文件。B 需要 Session、Desktop、Combat、`Lean4Terria.lean`、lakefile 或 Tests 调用自己的入口时，在 `.lake/root-brain/SOCKET-REQUESTS.md` 追加一条申请：写清要插入的调用、位置、类型签名和原版调用顺序依据。
- A 在下一个稳定点按顺序处理，处理完把那条标为 DONE 并注明提交行号。挂接点尽量做成一次性的类型化入口，之后 B 只在自己的文件里扩展。
- 原版调用顺序以 CIL 为准（例如 Player.Update 内 ResetEffects → UpdateEquips → ItemCheck 的先后）。双方对顺序有分歧时，交 Root 裁定。

## 构建锁

任何共享构建、测试或打包（`lake build`、`lake exe ...`、`scripts/build-macos.sh`、`scripts/package-macos.sh`）一律这样包一层：

```sh
lockf -k .lake/root-brain/build.lock <命令>
```

私有构建（输出在各自 `.lake/<私有目录>`）不需要锁。私有物理副本一律用 `cp -c -p` 克隆。

## 共同规则

不 commit、push、reset、clean、切分支；提交由 Root 按用户指示做。不删证据，大文件删除先报告用户。Steam 安装和真实存档只读。叶模块按 Root 复核结论接线：有 notes 的按 notes 处理，没过复核的不接。

## 2026-11-20 修订：B 挂接区（用户已同意“全部动手”）

为解除 A 的挂接点瓶颈：
1. A 处理 S00–S05 时，在每个落点用成对注释标出 **B 挂接区**：
   `-- BEGIN B-ZONE <名字>` … `-- END B-ZONE <名字>`（lakefile、Lean4Terria.lean、Session、Desktop、Combat、Tests 各处都可以有）。
2. 此后 B **可以直接编辑挂接区内部**，必须持有构建锁（`lockf -k .lake/root-brain/build.lock`），并在 SOCKET-REQUESTS.md 追加一行“B 自改 Zone <名字>：变更摘要”，方便 A 审查。挂接区以外仍归 A 独占。
3. 需要新的挂接区时，B 仍走 SOCKET-REQUESTS 申请，由 A 开区。
4. A 发现挂接区内的改动与原版调用顺序冲突时，可以回退并在 SOCKET-REQUESTS 里写明原因；有分歧交 Root 裁定。
