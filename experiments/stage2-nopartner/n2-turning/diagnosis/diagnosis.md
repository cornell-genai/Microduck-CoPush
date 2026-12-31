# n2 diagnosis: where and how n1 fails on long turns

Written by `scripts/rl/n2_diagnose.py` from the cached n1 evaluations (`runs/stage2-nopartner-n1/evals/`); no simulation. Policy: n1 seed 1, the seed with the most cooperative successes on the check set (seed 1 147/200, seed 2 145/200, seed 3 140/200). Data: the four 200-start heavy test sets pooled (800 episodes) unless a row names a set. Cooperative success is under the 80% rule (at least 80% of the box inside the target, angle within 15 degrees, both ducks standing, held 1 s, and each duck at least 25% of the contact impulse). Intervals are 95% Wilson intervals.

**Turn angle** of a start: the rotation that points the box's pushing face at the target centre, positive = clockwise (the target is ahead and to the right, so clockwise is the long side). It is not the box's start yaw offset `dyaw` (at most 45 degrees) that the n1 summary's table uses; the last table here gives that view.

## 1. Cooperative success and how the failures end, by turn angle

| turn angle | episodes | cooperative success | task success | failures | fall | box tipped | box lost | timeout, angle off | timeout, angle ok, under 80% in | timeout, both met, not held |
|---|---|---|---|---|---|---|---|---|---|---|
| below -15 | 33 | 31/33 (94%, 80 to 98) | 31/33 | 2 | 0 | 0 | 0 | 1 (50%) | 1 (50%) | 0 |
| -15 to +15 | 264 | 258/264 (98%, 95 to 99) | 258/264 | 6 | 1 (17%) | 1 (17%) | 0 | 2 (33%) | 2 (33%) | 0 |
| +15 to +45 | 274 | 238/274 (87%, 82 to 90) | 238/274 | 36 | 3 (8%) | 1 (3%) | 0 | 11 (31%) | 21 (58%) | 0 |
| above +45 | 229 | 50/229 (22%, 17 to 28) | 50/229 | 179 | 33 (18%) | 1 (1%) | 0 | 107 (60%) | 37 (21%) | 1 (1%) |

Percentages in the ending columns are of that row's failures. A fall is counted ahead of every other ending.

## 2. The timeouts: where the box was at the last step

| turn angle | timeouts | angle error at the end, deg: median (10th to 90th) | signed angle error: median (10th to 90th) | share of the box inside at the end | largest share inside at any time | distance to the target centre at the end, m | reached 80% inside at some point | passed the centre rule |
|---|---|---|---|---|---|---|---|---|
| below -15 | 2 | 15 (7 to 22) | 15 (7 to 22) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 0.29 (0.28 to 0.29) | 0 | 0 |
| -15 to +15 | 4 | 12 (8 to 17) | 12 (8 to 17) | 0.11 (0.00 to 0.44) | 0.12 (0.00 to 0.49) | 0.24 (0.18 to 0.52) | 0 | 1 |
| +15 to +45 | 32 | 9 (4 to 20) | 9 (4 to 20) | 0.62 (0.00 to 0.77) | 0.82 (0.00 to 0.94) | 0.13 (0.10 to 0.43) | 17 | 15 |
| above +45 | 145 | 23 (8 to 76) | 23 (8 to 76) | 0.47 (0.00 to 0.81) | 0.70 (0.00 to 0.91) | 0.14 (0.07 to 0.37) | 41 | 20 |

The cached evaluations hold only the last step. When the angle first came within 15 degrees, and whether it was still improving at the end, come from the replays with per-step logging: [push_by_position_n1_s1.md](push_by_position_n1_s1.md).

## 3. Steps to success against the 130-step limit

| turn angle | successes | mean steps | median (10th to 90th) | longest | successes after step 100 |
|---|---|---|---|---|---|
| below -15 | 31 | 67 | 66 (62 to 75) | 88 | 0 (0%) |
| -15 to +15 | 258 | 64 | 63 (56 to 71) | 102 | 1 (0%) |
| +15 to +45 | 238 | 75 | 73 (60 to 92) | 121 | 15 (6%) |
| above +45 | 50 | 99 | 97 (84 to 118) | 130 | 22 (44%) |

## 4. How often each turn angle appears in training

Training draws the box's offset uniformly (x and y within 0.15 m, yaw within 45 degrees of the target's; `env.box_start`, `hard_frac` 0), with the target fixed at (0.95, -0.3). 200000 simulated draws of that rule (turn angles from -33 to 89 degrees):

| turn angle | share of training starts | share of the test starts |
|---|---|---|
| below -15 | 5.7% | 4.1% |
| -15 to +15 | 31.3% | 33.0% |
| +15 to +45 | 33.5% | 34.2% |
| above +45 | 29.5% | 28.6% |

Training starts with a turn above 15 degrees on either side: 68.7%. The test sets also keep only starts whose box must travel more than 0.507 m, which training does not.

## Context: every n1 seed and the teacher by turn angle (four test sets pooled, cooperative success)

| policy | below -15 | -15 to +15 | +15 to +45 | above +45 | all |
|---|---|---|---|---|---|
| h3 seed 1 (teacher) | 28/33 (85%) | 250/264 (95%) | 227/274 (83%) | 81/229 (35%) | 586/800 |
| n1 seed 1 | 31/33 (94%) | 258/264 (98%) | 238/274 (87%) | 50/229 (22%) | 577/800 |
| n1 seed 2 | 22/33 (67%) | 237/264 (90%) | 242/274 (88%) | 104/229 (45%) | 605/800 |
| n1 seed 3 | 30/33 (91%) | 254/264 (96%) | 228/274 (83%) | 79/229 (34%) | 591/800 |

## Context: n1 seed 1 per test set (cooperative success by turn angle)

| set | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| check | 6/7 (86%) | 63/66 (95%) | 62/68 (91%) | 16/59 (27%) |
| clean | 8/8 (100%) | 68/68 (100%) | 58/68 (85%) | 13/56 (23%) |
| L2 | 7/8 (88%) | 65/68 (96%) | 60/68 (88%) | 12/56 (21%) |
| noisy | 8/9 (89%) | 60/60 (100%) | 60/70 (86%) | 12/61 (20%) |
| L1 | 8/8 (100%) | 65/68 (96%) | 60/68 (88%) | 13/56 (23%) |

## Context: the same episodes by the box's start yaw offset (the n1 summary's bins), n1 seed 1, four test sets pooled

| start yaw offset | episodes | cooperative success | turn angle in that bin: median (10th to 90th) |
|---|---|---|---|
| dyaw below -15 | 268 | 261/268 (97%, 95 to 99) | -3 (-16 to 13) |
| dyaw -15 to +15 | 269 | 226/269 (84%, 79 to 88) | 26 (11 to 41) |
| dyaw above +15 | 263 | 90/263 (34%, 29 to 40) | 56 (40 to 69) |
