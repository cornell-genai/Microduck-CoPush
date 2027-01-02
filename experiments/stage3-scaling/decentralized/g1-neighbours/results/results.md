# g1 results: 3 ducks with neighbour information (exploratory)

Made by `scripts/rl/run_g1_neighbours.py report` from evaluations on one RunPod `cpu5c` pod: 200 clean check starts per team size, every duck active, up to the step limit (444, 130, 115 steps for 3, 2, 1 ducks), the 14 cm deep box at 0.30 kg per duck. Exploratory: 2 seeds, check sets only. Rates are shown with 95% intervals (Wilson).

## The rule (fixed before training)

Neighbour information helps at 3 ducks if, on the 3-duck check set, the final checkpoint of both seeds beats l1 at 1M on cooperative success (starts with turn needed up to +45 degrees, 137 of 200), with falls and team stalls both lower (all 200 starts); and 2-duck cooperative success is not more than 5 points (10 of 200) below n1's.

| policy | condition | value | against | met |
|---|---|---|---|---|
| g1 seed 1 | more cooperative successes on the starts up to +45 degrees than both l1 seeds | 52 | 64, 49 | no |
| g1 seed 1 | fewer falls than both l1 seeds (all 200 starts) | 60 | 63, 74 | yes |
| g1 seed 1 | fewer team stalls than both l1 seeds (all 200 starts) | 68 | 63, 60 | no |
| g1 seed 1 | at 2 ducks, at most 10 fewer cooperative successes of 200 than n1 seed 1 | 19 | 120 | no |
| g1 seed 2 | more cooperative successes on the starts up to +45 degrees than both l1 seeds | 44 | 64, 49 | no |
| g1 seed 2 | fewer falls than both l1 seeds (all 200 starts) | 90 | 63, 74 | no |
| g1 seed 2 | fewer team stalls than both l1 seeds (all 200 starts) | 52 | 63, 60 | yes |
| g1 seed 2 | at 2 ducks, at most 10 fewer cooperative successes of 200 than n1 seed 1 | 65 | 120 | no |

**Neighbour information is not shown to help at 3 ducks, by the rule.**

## 3 ducks

| | n1 seed 1 | l1 seed 1 | l1 seed 2 | g1 seed 1 | g1 seed 2 |
|---|---|---|---|---|---|
| cooperative success, turn needed below -15 (10 starts) | 1/10 (10%, 2 to 40) | 2/10 (20%, 6 to 51) | 4/10 (40%, 17 to 69) | 0/10 (0%, 0 to 28) | 4/10 (40%, 17 to 69) |
| cooperative success, turn needed -15 to +15 (69 starts) | 37/69 (54%, 42 to 65) | 41/69 (59%, 48 to 70) | 40/69 (58%, 46 to 69) | 43/69 (62%, 51 to 73) | 35/69 (51%, 39 to 62) |
| cooperative success, turn needed +15 to +45 (58 starts) | 6/58 (10%, 5 to 21) | 21/58 (36%, 25 to 49) | 5/58 (9%, 4 to 19) | 9/58 (16%, 8 to 27) | 5/58 (9%, 4 to 19) |
| cooperative success, turn needed up to +45 (137 starts) **headline** | 44/137 (32%, 25 to 40) | 64/137 (47%, 39 to 55) | 49/137 (36%, 28 to 44) | 52/137 (38%, 30 to 46) | 44/137 (32%, 25 to 40) |
| cooperative success, turn needed above +45 (63 starts) known limit | 0/63 (0%, 0 to 6) | 1/63 (2%, 0 to 8) | 0/63 (0%, 0 to 6) | 0/63 (0%, 0 to 6) | 0/63 (0%, 0 to 6) |
| cooperative success, all 200 starts | 44/200 (22%, 17 to 28) | 65/200 (32%, 26 to 39) | 49/200 (24%, 19 to 31) | 52/200 (26%, 20 to 32) | 44/200 (22%, 17 to 28) |
| task success (80% rule), all starts | 56 | 71 | 58 | 53 | 52 |
| falls, all starts | 78 | 63 | 74 | 60 | 90 |
| falls, turn needed up to +45 | 51 | 39 | 47 | 38 | 54 |
| timeouts, all starts | 64 | 66 | 68 | 86 | 58 |
| team stalls, all starts | 49 | 63 | 60 | 68 | 52 |
| team stalls, turn needed up to +45 | 26 | 28 | 27 | 38 | 28 |
| steps with two ducks touching, every step | 47% | 44% | 48% | 39% | 54% |
| steps with two ducks touching, in successes | 76% | 72% | 72% | 78% | 84% |
| median distance between neighbours, in successes (m) | 0.141 | 0.145 | 0.141 | 0.138 | 0.138 |
| push share on turns, median per duck: outer, middle, inner | 37%, 28%, 35% | 31%, 31%, 38% | 34%, 31%, 35% | 34%, 30%, 35% | 36%, 31%, 35% |

Paired on the same 200 starts, each new seed minus each l1 seed, in points with 95% intervals:

| | cooperative, all starts | falls | team stalls |
|---|---|---|---|
| g1 seed 1 minus l1 seed 1 | -6.5 (-12.7 to -0.3) | -1.5 (-9.9 to 6.9) | +2.5 (-5.4 to 10.4) |
| g1 seed 1 minus l1 seed 2 | +1.5 (-4.8 to 7.8) | -7.0 (-16.0 to 2.0) | +4.0 (-4.5 to 12.5) |
| g1 seed 2 minus l1 seed 1 | -10.5 (-17.8 to -3.2) | +13.5 (4.0 to 23.0) | -5.5 (-13.7 to 2.7) |
| g1 seed 2 minus l1 seed 2 | -2.5 (-9.1 to 4.1) | +8.0 (-1.0 to 17.0) | -4.0 (-11.8 to 3.8) |

## 2 ducks

| | n1 seed 1 | l1 seed 1 | l1 seed 2 | g1 seed 1 | g1 seed 2 |
|---|---|---|---|---|---|
| cooperative success, turn needed below -15 (11 starts) | 10/11 (91%, 62 to 98) | 3/11 (27%, 10 to 57) | 9/11 (82%, 52 to 95) | 0/11 (0%, 0 to 26) | 8/11 (73%, 43 to 90) |
| cooperative success, turn needed -15 to +15 (72 starts) | 72/72 (100%, 95 to 100) | 29/72 (40%, 30 to 52) | 56/72 (78%, 67 to 86) | 12/72 (17%, 10 to 27) | 36/72 (50%, 39 to 61) |
| cooperative success, turn needed +15 to +45 (54 starts) | 31/54 (57%, 44 to 70) | 15/54 (28%, 18 to 41) | 14/54 (26%, 16 to 39) | 5/54 (9%, 4 to 20) | 17/54 (31%, 21 to 45) |
| cooperative success, turn needed up to +45 (137 starts) **headline** | 113/137 (82%, 75 to 88) | 47/137 (34%, 27 to 43) | 79/137 (58%, 49 to 66) | 17/137 (12%, 8 to 19) | 61/137 (45%, 36 to 53) |
| cooperative success, turn needed above +45 (63 starts) known limit | 7/63 (11%, 5 to 21) | 1/63 (2%, 0 to 8) | 4/63 (6%, 2 to 15) | 2/63 (3%, 1 to 11) | 4/63 (6%, 2 to 15) |
| cooperative success, all 200 starts | 120/200 (60%, 53 to 67) | 48/200 (24%, 19 to 30) | 83/200 (42%, 35 to 48) | 19/200 (10%, 6 to 14) | 65/200 (32%, 26 to 39) |
| task success (80% rule), all starts | 120 | 48 | 83 | 20 | 65 |
| falls, all starts | 8 | 26 | 12 | 11 | 21 |
| falls, turn needed up to +45 | 4 | 20 | 7 | 7 | 11 |
| timeouts, all starts | 72 | 122 | 105 | 169 | 113 |
| team stalls, all starts | 28 | 22 | 45 | 49 | 52 |
| team stalls, turn needed up to +45 | 7 | 16 | 28 | 30 | 42 |
| steps with two ducks touching, every step | 31% | 30% | 36% | 23% | 35% |
| steps with two ducks touching, in successes | 26% | 18% | 53% | 19% | 34% |
| median distance between neighbours, in successes (m) | 0.145 | 0.167 | 0.140 | 0.161 | 0.145 |
| push share on turns, median per duck: outer, inner | 48%, 52% | 46%, 54% | 47%, 53% | 51%, 49% | 48%, 52% |

## 1 duck

| | n1 seed 1 | l1 seed 1 | l1 seed 2 | g1 seed 1 | g1 seed 2 |
|---|---|---|---|---|---|
| success (1 duck: task success), turn needed below -15 (10 starts) | 6/10 (60%, 31 to 83) | 0/10 (0%, 0 to 28) | 4/10 (40%, 17 to 69) | 9/10 (90%, 60 to 98) | 8/10 (80%, 49 to 94) |
| success (1 duck: task success), turn needed -15 to +15 (69 starts) | 3/69 (4%, 1 to 12) | 9/69 (13%, 7 to 23) | 42/69 (61%, 49 to 72) | 48/69 (70%, 58 to 79) | 11/69 (16%, 9 to 26) |
| success (1 duck: task success), turn needed +15 to +45 (58 starts) | 23/58 (40%, 28 to 53) | 26/58 (45%, 33 to 58) | 19/58 (33%, 22 to 46) | 22/58 (38%, 27 to 51) | 11/58 (19%, 11 to 31) |
| success (1 duck: task success), turn needed up to +45 (137 starts) **headline** | 32/137 (23%, 17 to 31) | 35/137 (26%, 19 to 33) | 65/137 (47%, 39 to 56) | 79/137 (58%, 49 to 66) | 30/137 (22%, 16 to 30) |
| success (1 duck: task success), turn needed above +45 (63 starts) known limit | 16/63 (25%, 16 to 37) | 18/63 (29%, 19 to 41) | 7/63 (11%, 5 to 21) | 0/63 (0%, 0 to 6) | 8/63 (13%, 7 to 23) |
| success (1 duck: task success), all 200 starts | 48/200 (24%, 19 to 30) | 53/200 (26%, 21 to 33) | 72/200 (36%, 30 to 43) | 79/200 (40%, 33 to 46) | 38/200 (19%, 14 to 25) |
| task success (80% rule), all starts | 48 | 53 | 72 | 79 | 38 |
| falls, all starts | 0 | 0 | 0 | 0 | 0 |
| falls, turn needed up to +45 | 0 | 0 | 0 | 0 | 0 |
| timeouts, all starts | 152 | 147 | 128 | 121 | 162 |
| team stalls, all starts | 152 | 144 | 125 | 118 | 162 |
| team stalls, turn needed up to +45 | 105 | 102 | 72 | 58 | 107 |

