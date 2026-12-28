# DATA-ASSESSMENT — OriginalWorldGenTerrain（2026-11-21，LEAFKIT 6.5）

## 占用（任务前 → 任务后）
- 叶目录 `du -sk`：1,718,604 KB → **505,620 KB**（du 把 APFS 克隆按全额算，只作参考）。
- 卷 `df -k /System/Volumes/Data`（22:12 → 00:3x，两个叶合计，期间别的会话也在写盘/清理）：已用 427,626,452 → 419,244,292 KB，可用 519,055,388 → 524,291,760 KB（**+约 5.0 GiB**）。
- 其中本叶的 `lk gc`：`privateBytesFreed` = 149,508,096 B，`sharedOrLinkedBytesNotFreed` = 11,320,914 B，归档 42,539,555 B（`gc/GC-20261121-001425*`）；statvfs 变化 −37 MB（同时有其他会话在写盘，不准）。
- 手工删除的克隆（见 deleted-manifest.json）按 APFS 共享块计 ≈ 0 释放。

## 保留（证据）
`RELEASE.json`、`source-sha256.json`、`INTERFACE.md`、`REPORT.md`、`COORDINATION.md`、`leaf.json`、`negatives.json`、`Probe.cs`、`Replay.lean`、`cases-*.ndjson`；
`captures/` 里 4 份成功采集（main/tenth × arm64/x86_64：语料 `.gz`、`capture.json`、`input-integrity.json`、`native.log`）；
`builds/b1`（receipt、link.rsp、log、`replay` 84 KB）；`negatives/n1`（results.json、变体源码/补丁、日志、变体程序）；`runs/`；
旧发布证据：`harness/` 里的旧语料 `mono-*/corpus.txt`、`capture.json`、旧探针/回放源码、`*.replay-r*.log`、`negatives.py`、`SearchSeeds.lean`、`build.py`、`release.py` 等脚本；
`negatives-run1/2/3`（results.json、变体源码、日志）；`build-r*.deleted-manifest.json`（12:44 清理的清单）；`dumpsel-*`、`fieldattr-*`、`fieldscan-*`（IL/字段转储，每个 ≈ 27 MB，共约 450 MB）。

## 删除（可重建，先写清单再删：`deleted-manifest.json`）
- 本任务被打断的 5 份采集目录里的主机克隆（4 个在本叶：`main-*-221513`、`tenth-*-222403`）：148 个文件，293,523,040 B（没有语料）。
- 旧 `harness/mono-*/host`（34 个 Steam 安装的 APFS 克隆，哈希记在各 `capture.json`）：464 个文件，1,172,814,896 B。
- `lk gc` 清单 `gc/GC-20261121-001425.json`：423 个编译中间产物（旧 `build-*` 的 src/ir/lib）+ 40 个旧负控程序 + 6 个旧回放程序，160,829,010 B，已读回核对。

## 归档
`gc/GC-20261121-001425-*.tar.gz`（42.5 MB）：上面 gc 那一批，可用 `lk restore` 按哈希解出。

## 留给 Root 判断
- `harness/dumpsel-*` 等 IL/字段转储（≈ 450 MB）：不确定能否由 `lk il` 精确重建，按规则保留；Root 认可后可删。
- `negatives-run1/2` 是旧发布的负控历史（不是 leafkit/1 的 n1），保留。
- 共享的 `.lake/leafkit/cache` 不是本任务产物，没有动。

## 结论
`lk verify` 清理前后均为 ACCEPT-WITH-NOTES（gc 自带 verifyBefore/After，最后又单独跑了一次）。
