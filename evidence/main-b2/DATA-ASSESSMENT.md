# main-b2 数据评估（LEAFKIT 6.5）
- 开工 df（/System/Volumes/Data，KB）：used 430329244 / avail 506915404（2026-11-20 本会话第一条命令）
- 收尾 df：见 df-end.txt（used 417892524 / avail 521450272）。差值约 12.4 GB 来自其他会话的清理，不是本任务。
- 本任务实际释放：约 200 KB（一个 APFS 克隆的 scratch 副本，按 df 不可测；克隆共享块，实释接近 0）。
- 保留（证据）：build-1/2/3.log（构建日志）、df-start.txt/df-end.txt、本文件、deleted-manifest.json，共约 16 KB。
- 删除：见 deleted-manifest.json（1 项）。
- 未产生：私有构建、可执行文件、语料。共享 .lake/build 产物属于共享构建，不归本任务删除。
