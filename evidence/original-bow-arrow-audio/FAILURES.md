# 失败与废弃记录

所有目录都保留，没有删除任何文件。

| 目录 / 构建 | 结果 | 说明 |
|---|---|---|
| mono-arm64-xory0bgs | 13 例，PASS（构建 a02） | 第一次有声采集。“audio-e2e-kill”用例里的史莱姆生命 14，一箭打不死，没有覆盖死亡音效。处理：改名为 audio-e2e-hit，并新增生命 2 的 audio-e2e-lethal，然后重新采集正式语料 |
| builds/a01 | 构建失败 | 结构体字面量的续行比第一个字段缩进得少，改成单行 |
| builds/s01、r-bow、r-arrows、a02 | 成功 | 冒烟测试、v1 回归、第一版有声回放 |
| controls_regress.py | 说明 | PlayerArrows v1 的 `tile-roll-missing` 和 `expiry-before-hit` 原文写的是 `kill step`，v2 是 `kill ctx step`，按同一变异改写后执行（名字后注 `(kill ctx)`） |
