# 普通工作台hover / Item36：已释放的稳定接口

2026-11-19 RELEASED：两份生产源码与本目录证据已冻结，OriginalCandleInteraction.lean、OriginalCursorItemIcon.lean的写权限释放回Root。现有State/Input/Tile/Output/Cache/Clock/draw/look/endUpdate签名全部兼容，不需要Session/Desktop新增字段。

- 新增 `hoverItemForTile (tile : Tile) : Option Int`：type18且frameX恰0/18返回some36，其余复用原三烛映射。`hover`仍要求active和实际target；成功只写noThrow2/iconEnabled/iconID，保留text/push。
- `itemForTile`严格保持49/372/646。Root不要将18并入Use白名单或在外层把hover限制为蜡烛；工作台点击不产生Edit、不切frame、不触发蜡烛cooldown/happened分支。
- `draw`增加Item36。传真实Catalog，Item36视觉尺寸必须32×18且无动画；真实XNB与GetDrawHitbox均已核对。该尺寸下32和9999上限都fit1；不覆盖大尺寸家具。原有UI/NPC guards、ID0使用实际selectedItemType、alpha、缓存/clock语义不变。
- 工作台hover不调用Cache.remember，不重置iconText/push，也不负责MouseOversClear/noThrow倒计时。UI clock仍由Root按真实CursorColor时点更新；图标位于pointer层之后。
- full Check返回void，对active tile先MouseOver再Use，不按item映射筛选；exact frame/style范围只有普通style0的0/18。其它workbench样式与家具不在本次覆盖范围。

正向：新93场景418阶段对、1114完整Draw40/1085 FNA；其中工作台28场景132阶段对，267 Draw40/262 FNA。旧三烛65场景286对/104开关、911 Draw40/887 FNA回归通过。18个变异模块成功编译后均被运行期检出。精确方法、边界与哈希见REPORT/source-sha256.json。

只完成helper验收；Root负责新app构建、原11条991tick严格复跑、GUI/F5/原版读回和包验收。本专项没有把旧shadow_surfaces第107刻首差声明为已通过。
