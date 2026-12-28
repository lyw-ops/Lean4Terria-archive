# DATA-ASSESSMENT — OriginalRainNpcs（2026-11-21，LEAFKIT 6.5）

## 占用（任务前 → 任务后）
- 叶目录 `du -sk`：9,684,812 KB → **2,257,520 KB**（du 把 APFS 克隆按全额算，只作参考）。
- 卷 `df -k /System/Volumes/Data`（22:12 → 00:3x，两个叶合计，期间别的会话也在写盘/清理）：已用 427,626,452 → 419,244,292 KB，可用 519,055,388 → 524,291,760 KB（**+约 5.0 GiB**）。
- 本叶 `lk gc`（`gc/GC-20261121-001723.json`）：删除 8,261,549,538 B（表观），`privateBytesFreed` = **3,948,687,360 B**，`sharedOrLinkedBytesNotFreed` = 4,312,862,178 B，`freedBytesStatvfs` = +5,382,332,416 B，归档 2,126,544,328 B（17 块）。
- 手工删除的克隆按 APFS 共享块计 ≈ 0 释放。

## 保留（证据）
`RELEASE.json`（leafkit/1）、`source-sha256.json`、`INTERFACE.md`、`REPORT.md`、`COORDINATION.md`、`FAILURES.md`、`WIP.md`、`leaf.json`、`negatives.json`、`Probe.cs`、`Replay.lean`；
`captures/` 里 2 份成功采集（main × arm64/x86_64，语料逐字节相同）；`builds/b1`（receipt、link.rsp、log、`replay`）；`negatives/n1`（results.json、变体源码、日志、变体程序）；`runs/`；
旧发布证据：`mono-*/native.json`、`capture.json`、`input-integrity.json`（旧发布用 `m2turv9v` / `tcc7vjok`，其余是更早的试验采集）、旧脚本（`private_build.py`、`release.py`、`controls.py`、`capture_mono.py`）、`controls/r1`、`il/`（IL 转储 33 MB）、`tools/`、各 `capture-*.log`、旧 `builds/b01..b13` 的 receipt/link.rsp/log。

## 删除（可重建，先写清单再删：`deleted-manifest.json`）
- 本任务被打断的采集目录 `captures/main-x86_64-20261120-221841`（主机克隆，无语料）：36 个文件，73,415,234 B。
- 旧 `mono-*/host`（16 个 Steam 安装的克隆）：406 个文件，1,026,499,754 B。
- 旧私有构建的单元缓存 `cache/`（内容寻址，可由源码重建）：545 个文件，439,569,449 B。
- `lk gc` 清单：8,600 个编译中间产物（旧 `builds/b01..b13`、`controls/r1/*` 的 src/ir/lib/olean/C/o）4.65 GB，52 个旧负控程序 2.87 GB，9 个旧回放程序 0.74 GB。读回核对后才删。

## 归档
无。Root 批准后（2026-11-21 00:3x）删除了 `gc/` 的 17 块归档（2,126,544,328 B），条件已满足：
归档（含 manifest）挪走后 `lk verify --all-negatives` 重建并重跑全部 26 个负控，结论 ACCEPT-WITH-NOTES（399 个哈希、无缺失）。
`builds/b1` 的 src/ir/lib（138 MB，release 绑定的中间产物）先用 `lk restore --in-place` 还原到原位。
17 块的路径、大小、sha256 记在 `deleted-manifest.json` 最后一批；成员级清单（路径、sha256、大小）是 `gc-GC-20261121-001723.deleted-manifest.json`。
删除前后 df 可用空间：523,500,092 → 525,557,056 KB（+2.06 GB，期间别的会话也在写盘）。叶目录 du 现在约 290 MB。

## 留给 Root 判断
- （已处理）`gc/` 归档已按 Root 决定删除，见上。
- 旧发布的 `RELEASE.json`（d84be106…）已被 leafkit/1 的新 RELEASE.json 覆盖（`lk release` 的行为）；旧版内容的主要数字在 `COORDINATION.md` 和 `REPORT.md` 里。
- 共享的 `.lake/leafkit/cache` 不是本任务产物，没有动。

## 结论
`lk verify` 清理前后均为 ACCEPT-WITH-NOTES（gc 自带 verifyBefore/After，最后又单独跑了一次）。
