# Glowstick (proj:50) corpus statistics, arm64

| totals | |
| --- | ---: |
| trajectory frames | 18480 |
| trajectories | 28 |
| refusal records | 17 |
| single calls | 2800 |

## Trajectories (NewProjectile + Update loop, 660 frames each)

| chunk | record | scene | frames | counter<=5 | counter>5 airborne | rolling | resting | stopped | fall cap | active at end |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| main | 0 | flat | 660 | 14 | 468 | 178 | 0 | 0 | 4 | True |
| main | 1 | flat | 660 | 7 | 278 | 375 | 0 | 0 | 0 | True |
| main | 2 | flat | 660 | 12 | 457 | 53 | 138 | 1 | 0 | True |
| main | 3 | flat | 660 | 5 | 361 | 291 | 3 | 0 | 0 | True |
| main | 4 | house | 660 | 5 | 269 | 351 | 35 | 1 | 3 | True |
| main | 5 | house | 660 | 11 | 269 | 380 | 0 | 0 | 0 | True |
| main | 6 | house | 660 | 10 | 362 | 245 | 43 | 1 | 2 | True |
| main | 7 | house | 660 | 9 | 338 | 199 | 114 | 0 | 1 | True |
| main | 8 | pool | 660 | 6 | 466 | 188 | 0 | 0 | 6 | True |
| main | 9 | pool | 660 | 13 | 470 | 177 | 0 | 1 | 1 | True |
| main | 10 | pool | 660 | 15 | 297 | 327 | 21 | 1 | 1 | True |
| main | 11 | pool | 660 | 7 | 302 | 140 | 211 | 1 | 2 | True |
| main | 12 | cave | 660 | 10 | 542 | 94 | 14 | 0 | 0 | True |
| main | 13 | cave | 660 | 8 | 277 | 192 | 183 | 1 | 1 | True |
| main | 14 | cave | 660 | 12 | 340 | 307 | 1 | 0 | 10 | True |
| main | 15 | cave | 660 | 13 | 267 | 380 | 0 | 0 | 0 | True |
| main | 16 | flat | 660 | 5 | 102 | 218 | 335 | 1 | 0 | True |
| main | 17 | flat | 660 | 5 | 122 | 205 | 328 | 1 | 0 | True |
| main | 18 | flat | 660 | 5 | 68 | 174 | 413 | 1 | 0 | True |
| main | 19 | house | 660 | 5 | 47 | 165 | 443 | 1 | 0 | True |
| main | 20 | house | 660 | 5 | 47 | 205 | 403 | 1 | 0 | True |
| main | 21 | house | 660 | 5 | 68 | 174 | 413 | 1 | 0 | True |
| main | 22 | pool | 660 | 5 | 102 | 218 | 335 | 1 | 0 | True |
| main | 23 | pool | 660 | 5 | 148 | 152 | 355 | 1 | 0 | True |
| main | 24 | pool | 660 | 5 | 68 | 174 | 413 | 1 | 0 | True |
| main | 25 | cave | 660 | 5 | 102 | 218 | 335 | 1 | 0 | True |
| main | 26 | cave | 660 | 5 | 122 | 205 | 328 | 1 | 0 | True |
| main | 27 | cave | 660 | 5 | 68 | 174 | 413 | 1 | 0 | True |

## Branch frames, trajectories vs single calls

| branch | trajectory frames | single calls |
| --- | ---: | ---: |
| counter <= 5 | 217 | 809 |
| counter > 5 | 18263 | 1970 |
| ai0 NaN | 0 | 21 |
| airborne (vy != 0) | 6827 | 819 |
| rolling | 6159 | 1081 |
| resting (vx == 0) | 5277 | 70 |
| stopped (vx -> 0, netUpdate) | 19 | 265 |
| fall cap hit | 31 | 617 |
| NaN velocity | 0 | 48 |
