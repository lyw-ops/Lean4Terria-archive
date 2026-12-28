# original-merchant-shop — handoff (RELEASED)
Module `Lean4Terria/OriginalMerchantShop.lean` (+Tables). Evidence: RELEASE.json, INTERFACE.md, replay-14.log, controls/results.json (45/45), root-review/REVIEW.md (accept-with-notes; heap-sort fallback + buy-capture hash fixed).
Open: Merchant only (no other shops), no happiness report text, no special currencies; `merchantPriceAdjustment` is for NPC 17 only. Feed its result to `expectedPrice`/`sellItem`.
Hand-over for Main: caller adds the sell-back memo after a successful sale; failed purchases can still change slots (as the original).
- 2026-11-20 12:35 leafkit gc 被 Root 叫停（磁盘优先）：GC-20261120-123300 分块 000–007 已打包、读回核对，并删掉原件（312/415 个成员）；分块 008 是半成品 gc/GC-20261120-123300-008.tar.gz（56 MB，未记入清单，它的原件还在）；剩余 103 个成员原样未动；gc 后的 verify 没跑。清单 gc/GC-20261120-123300.json。续做：删掉 008 后重跑 `leafkit gc`，或用 `leafkit restore --in-place` 全部还原。
