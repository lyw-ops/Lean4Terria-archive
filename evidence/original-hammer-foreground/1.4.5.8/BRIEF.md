# 前景地块的锤击

以 Terraria 1.4.5.8 原版桌面单机 Classic 为基准，独立核对前景地块的锤击和锤除。现有 `Lean4Terria/OriginalWallWork.lean` 已由 Codex 接进正式会话，可以作为读代码和夹具参考。请在独立目录 `.lake/original-hammer-foreground/1.4.5.8` 留原版证据和回放。新实现可写到 `Lean4Terria/OriginalHammerForeground.lean` 及同名目录，正式会话、桌面、掉落物、液体和存档由 Codex 整合。

1. 先复用背景墙的私有原版宿主，阅读并采集 `ItemCheck_UseMiningTools` 的锤子分流、`WorldGen.PoundTile`、`WorldGen.SlopeTile`。优先从本地 `Player.Update` 捕获普通石、泥、木平台的斜坡和半砖循环。保持 Steam 安装和真实存档只读。
2. 用受控夹具对照左键点按与长按、落点所在半格、邻格挡位、前景与背景墙同时存在、连用计时，含玩家挤占和不支持改变形状的格子。记录每帧方块类型、形状、取帧、墙状态、计时、随机抽取和出现的掉落。锤可直接打碎的特殊格子可作为第二组。
3. 从真实 IL 手工翻译为 Lean，并保留可复跑的独立对照与故意改变一个形状分支或目标优先级的失败对照。交接给出逐场景覆盖、失败边界以及正式会话应采用的前景与背景操作次序。墙上附着物的支撑联动若能放进同一夹具，就记录原版证据，后续再整合。

已有背景墙证据在 `.lake/original-wall-work/1.4.5.8/{HANDOFF.md,integrated/REPORT.md}`。避免启动全仓库构建和修改公共入口。如需捕获工具，拷到独立目录使用。
