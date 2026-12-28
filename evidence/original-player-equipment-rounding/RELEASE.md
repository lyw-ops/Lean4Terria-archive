# RELEASED to Root — 2026-11-19 (Aglet double-precision control)

No source changed. `REPORT.md` here: on Root's four declared `moveSpeed` start values the real
`UpdateEquips` gives the single-precision sum; the released replay passes (24 updates, 1,008
comparisons) and the original control executable `aglet-added-in-double` is rejected at run time in all
four timelines. A search of 2,093,663 ordinary equipment states found none where the two computations
differ, so the control stays undetected on reachable states and the old record is left as it was.
Hashes: `source-sha256.json`.
