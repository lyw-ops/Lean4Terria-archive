# main-b3 data assessment (LEAFKIT 6.5)
- df -k /System/Volumes/Data used: task start 418,716,520 KB (avail 517,480,536); before cleanup 417,830,148 KB;
  after cleanup 417,505,052 KB (avail 526,032,028). Other sessions were writing throughout, so start→end is not mine.
- Freed by this task (df across the delete only): 325,096 KB (~317 MiB). du of the deleted files was 476,444,121 B;
  the gap is concurrent writes by other sessions (no clones among them: the binaries were linked, not cp -c).
- Deleted (manifest: entry/deleted-manifest.json, path/bytes/sha256 each, 16 items): the 4 linked drivers
  (EntryPotionReplay, EntryBossReplay, EntryBowReplay, DrawProbe) with their .c/.o/.olean — rebuild with
  `lockf -k .lake/root-brain/build.lock bash .lake/main-b3/entry/link.sh .lake/main-b3/entry/<Driver>.lean`.
- Kept (evidence, 348 KB): driver sources entry/*.lean, link.sh, run2.sh, every log (build-*, dev-b3*.log, run2.log,
  entry/*.log, entry/final-*.log), per-driver receipt.txt / .rsp / elab/cc/link logs, CHECKPOINT.md, this file.
- Not touched (shared, A's): .lake/forest-desktop-integration/death-runtime/dev (137,748 KB) and dev-traces
  (191,932 KB) are rewritten in place by every dev-replay / run-dev run; left for their owner. No archive needed.
- task end df: /dev/disk3s5   971350180 421060244 521427232    45% 4776513 5214272320    0%   /System/Volumes/Data
