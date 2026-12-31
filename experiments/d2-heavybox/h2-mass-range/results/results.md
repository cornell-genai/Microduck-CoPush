# h2 mass range: results

Written by `scripts/rl/run_h2_mass_range.py`. Box mass uniform in [0.5, 0.7] kg per episode, step limit by mass [[0.5, 101], [0.55, 109], [0.6, 126], [0.65, 156], [0.7, 173]], time penalty 3.0 / limit per step, reward v1.1-tmass. Deterministic, one episode per start, each at its own recorded mass and limit. Cooperative success = task success and each duck at least 25% of the pushing (contact impulse unless stated); 95% Wilson intervals. Mass thirds: light 0.5 to 0.5667, middle to 0.6333, heavy to 0.7 kg.

## Training

| seed | early check (400k) | pick (step) | check set at the pick: cooperative / task | wall time |
|---|---|---|---|---|
| 1 | 124/200 task successes at 400000 | 1401408 | 136/200 / 140/200 | 89 min |
| 2 | 118/200 task successes at 400000 | 1201408 | 138/200 / 141/200 | 63 min |
| 3 | 126/200 task successes at 400000 | 601408 | 144/200 / 145/200 | 73 min |

Check set, every evaluated checkpoint (cooperative successes / task successes):

- seed 1: 200k 119/120, 401k 118/120, 601k 122/124, 801k 120/125, 1001k 127/129, 1201k 130/133, 1401k 136/140, 1601k 130/135, 1801k 123/123, 2002k 128/133. Near-duplicate checkpoints not evaluated (the later of each pair is used): [400000, 2001408].
- seed 2: 200k 124/128, 401k 121/123, 601k 127/130, 801k 124/130, 1001k 132/135, 1201k 138/141, 1401k 132/138, 1601k 115/118, 1801k 126/132, 2002k 133/136. Near-duplicate checkpoints not evaluated (the later of each pair is used): [400000, 2001408].
- seed 3: 200k 110/112, 401k 119/124, 601k 144/145, 801k 132/135, 1001k 133/133, 1201k 137/140, 1401k 133/134, 1601k 138/138, 1801k 135/138, 2002k 125/133. Near-duplicate checkpoints not evaluated (the later of each pair is used): [400000, 2001408].

First training episodes (the training vec env, 2 sims; masses vary and the limit follows the table, time cost of a full episode is the same at every mass):

| mass (kg) | limit | steps | ending | time penalty per step | x limit |
|---|---|---|---|---|---|
| 0.690 | 170 | 70 | success | 0.017647 | 3.0 |
| 0.518 | 104 | 104 | timeout | 0.028846 | 3.0 |
| 0.566 | 115 | 79 | success | 0.026087 | 3.0 |
| 0.587 | 122 | 54 | success | 0.02459 | 3.0 |
| 0.556 | 112 | 19 | fall | 0.026786 | 3.0 |
| 0.602 | 128 | 61 | success | 0.023438 | 3.0 |
| 0.540 | 108 | 51 | success | 0.027778 | 3.0 |
| 0.603 | 128 | 128 | timeout | 0.023438 | 3.0 |
| 0.512 | 103 | 67 | success | 0.029126 | 3.0 |
| 0.588 | 122 | 122 | timeout | 0.02459 | 3.0 |
| 0.520 | 105 | 60 | success | 0.028571 | 3.0 |
| 0.530 | 106 | 106 | timeout | 0.028302 | 3.0 |
| 0.653 | 158 | 99 | success | 0.018987 | 3.0 |
| 0.672 | 164 | 108 | success | 0.018293 | 3.0 |
| 0.590 | 123 | 77 | success | 0.02439 | 3.0 |
| 0.543 | 108 | 58 | success | 0.027778 | 3.0 |
| 0.693 | 171 | 76 | success | 0.017544 | 3.0 |
| 0.505 | 102 | 72 | success | 0.029412 | 3.0 |
| 0.559 | 113 | 51 | success | 0.026549 | 3.0 |
| 0.666 | 162 | 74 | success | 0.018519 | 3.0 |

## Results

### Check set (mass check set, L2 start noise; picking and the decision rule), all

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 200 | 66.0% (59.2 to 72.2) | **64.0% (57.1 to 70.3)** | 64.0% (57.1 to 70.3) | 3.0% (1.4 to 6.4) | 5.5% (3.1 to 9.6) | 3/200 | 2/200 | 63/200 | 74 (159) |
| h2 seed 1 (pick, step 1401408) | 200 | 70.0% (63.3 to 75.9) | **68.0% (61.2 to 74.1)** | 67.5% (60.7 to 73.6) | 2.0% (0.8 to 5.0) | 6.5% (3.8 to 10.8) | 0/200 | 3/200 | 57/200 | 76 (158) |
| h2 seed 2 (pick, step 1201408) | 200 | 70.5% (63.8 to 76.4) | **69.0% (62.3 to 75.0)** | 68.0% (61.2 to 74.1) | 5.5% (3.1 to 9.6) | 8.0% (5.0 to 12.6) | 4/200 | 1/200 | 54/200 | 75 (148) |
| h2 seed 3 (pick, step 601408) | 200 | 72.5% (65.9 to 78.2) | **72.0% (65.4 to 77.8)** | 72.0% (65.4 to 77.8) | 3.0% (1.4 to 6.4) | 3.0% (1.4 to 6.4) | 3/200 | 1/200 | 51/200 | 73 (142) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 132 | 2 (2%) | 2 (2%) | 2 (2%) | 126 (95%) |
| h2 seed 1 (pick, step 1401408) | 140 | 4 (3%) | 0 (0%) | 1 (1%) | 135 (96%) |
| h2 seed 2 (pick, step 1201408) | 141 | 3 (2%) | 0 (0%) | 3 (2%) | 135 (96%) |
| h2 seed 3 (pick, step 601408) | 145 | 1 (1%) | 0 (0%) | 0 (0%) | 144 (99%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.57; h2 seed 1 (pick, step 1401408): 0.58; h2 seed 2 (pick, step 1201408): 0.58; h2 seed 3 (pick, step 601408): 0.56.

### Check set (mass check set, L2 start noise; picking and the decision rule), light third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 64.2% (52.2 to 74.6) | **59.7% (47.7 to 70.6)** | 59.7% (47.7 to 70.6) | 3.0% (0.8 to 10.2) | 7.5% (3.2 to 16.3) | 1/67 | 2/67 | 21/67 | 68 (108) |
| h2 seed 1 (pick, step 1401408) | 67 | 62.7% (50.7 to 73.3) | **61.2% (49.2 to 72.0)** | 61.2% (49.2 to 72.0) | 0.0% (0.0 to 5.4) | 9.0% (4.2 to 18.2) | 0/67 | 2/67 | 23/67 | 68 (109) |
| h2 seed 2 (pick, step 1201408) | 67 | 73.1% (61.5 to 82.3) | **71.6% (59.9 to 81.0)** | 70.1% (58.3 to 79.8) | 4.5% (1.5 to 12.4) | 3.0% (0.8 to 10.2) | 1/67 | 1/67 | 16/67 | 68 (105) |
| h2 seed 3 (pick, step 601408) | 67 | 73.1% (61.5 to 82.3) | **73.1% (61.5 to 82.3)** | 73.1% (61.5 to 82.3) | 3.0% (0.8 to 10.2) | 1.5% (0.3 to 8.0) | 0/67 | 0/67 | 18/67 | 67 (106) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 43 | 2 (5%) | 1 (2%) | 0 (0%) | 40 (93%) |
| h2 seed 1 (pick, step 1401408) | 42 | 1 (2%) | 0 (0%) | 0 (0%) | 41 (98%) |
| h2 seed 2 (pick, step 1201408) | 49 | 1 (2%) | 0 (0%) | 1 (2%) | 47 (96%) |
| h2 seed 3 (pick, step 601408) | 49 | 0 (0%) | 0 (0%) | 0 (0%) | 49 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.63; h2 seed 1 (pick, step 1401408): 0.63; h2 seed 2 (pick, step 1201408): 0.63; h2 seed 3 (pick, step 601408): 0.62.

### Check set (mass check set, L2 start noise; picking and the decision rule), middle third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 67.2% (55.3 to 77.2) | **67.2% (55.3 to 77.2)** | 67.2% (55.3 to 77.2) | 6.0% (2.3 to 14.4) | 4.5% (1.5 to 12.4) | 1/67 | 0/67 | 21/67 | 70 (116) |
| h2 seed 1 (pick, step 1401408) | 67 | 79.1% (67.9 to 87.1) | **77.6% (66.3 to 85.9)** | 77.6% (66.3 to 85.9) | 4.5% (1.5 to 12.4) | 3.0% (0.8 to 10.2) | 0/67 | 0/67 | 14/67 | 71 (127) |
| h2 seed 2 (pick, step 1201408) | 67 | 71.6% (59.9 to 81.0) | **71.6% (59.9 to 81.0)** | 70.1% (58.3 to 79.8) | 11.9% (6.2 to 21.8) | 3.0% (0.8 to 10.2) | 1/67 | 0/67 | 18/67 | 69 (118) |
| h2 seed 3 (pick, step 601408) | 67 | 77.6% (66.3 to 85.9) | **77.6% (66.3 to 85.9)** | 77.6% (66.3 to 85.9) | 6.0% (2.3 to 14.4) | 3.0% (0.8 to 10.2) | 1/67 | 1/67 | 13/67 | 70 (126) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 45 | 0 (0%) | 0 (0%) | 2 (4%) | 43 (96%) |
| h2 seed 1 (pick, step 1401408) | 53 | 1 (2%) | 0 (0%) | 0 (0%) | 52 (98%) |
| h2 seed 2 (pick, step 1201408) | 48 | 0 (0%) | 0 (0%) | 1 (2%) | 47 (98%) |
| h2 seed 3 (pick, step 601408) | 52 | 0 (0%) | 0 (0%) | 0 (0%) | 52 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.54; h2 seed 1 (pick, step 1401408): 0.56; h2 seed 2 (pick, step 1201408): 0.54; h2 seed 3 (pick, step 601408): 0.55.

### Check set (mass check set, L2 start noise; picking and the decision rule), heavy third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 66 | 66.7% (54.7 to 76.8) | **65.2% (53.1 to 75.5)** | 65.2% (53.1 to 75.5) | 0.0% (0.0 to 5.5) | 4.5% (1.6 to 12.5) | 1/66 | 0/66 | 21/66 | 85 (159) |
| h2 seed 1 (pick, step 1401408) | 66 | 68.2% (56.2 to 78.2) | **65.2% (53.1 to 75.5)** | 63.6% (51.6 to 74.2) | 1.5% (0.3 to 8.1) | 7.6% (3.3 to 16.5) | 0/66 | 1/66 | 20/66 | 87 (158) |
| h2 seed 2 (pick, step 1201408) | 66 | 66.7% (54.7 to 76.8) | **63.6% (51.6 to 74.2)** | 63.6% (51.6 to 74.2) | 0.0% (0.0 to 5.5) | 18.2% (10.7 to 29.1) | 2/66 | 0/66 | 20/66 | 90 (148) |
| h2 seed 3 (pick, step 601408) | 66 | 66.7% (54.7 to 76.8) | **65.2% (53.1 to 75.5)** | 65.2% (53.1 to 75.5) | 0.0% (0.0 to 5.5) | 4.5% (1.6 to 12.5) | 2/66 | 0/66 | 20/66 | 83 (142) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 44 | 0 (0%) | 1 (2%) | 0 (0%) | 43 (98%) |
| h2 seed 1 (pick, step 1401408) | 45 | 2 (4%) | 0 (0%) | 1 (2%) | 42 (93%) |
| h2 seed 2 (pick, step 1201408) | 44 | 2 (5%) | 0 (0%) | 1 (2%) | 41 (93%) |
| h2 seed 3 (pick, step 601408) | 44 | 1 (2%) | 0 (0%) | 0 (0%) | 43 (98%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.53; h2 seed 1 (pick, step 1401408): 0.54; h2 seed 2 (pick, step 1201408): 0.56; h2 seed 3 (pick, step 601408): 0.51.

h2 (3 seeds averaged per start) minus h1 best, same starts, all, percentage points: task success +5.0 (-0.5 to +10.5); seeds +4.0, +4.5, +6.5; no measurable difference. Cooperative success (contact impulse) +5.7 (+0.3 to +11.0); seeds +4.0, +5.0, +8.0; **measurable**. Cooperative (along the line) +5.2 (-0.2 to +10.5); seeds +3.5, +4.0, +8.0; no measurable difference.

h2 (3 seeds averaged per start) minus h1 best, same starts, light third, percentage points: task success +5.5 (-6.0 to +17.0); seeds -1.5, +9.0, +9.0; no measurable difference. Cooperative success (contact impulse) +9.0 (-2.1 to +20.0); seeds +1.5, +11.9, +13.4; no measurable difference. Cooperative (along the line) +8.5 (-2.4 to +19.3); seeds +1.5, +10.4, +13.4; no measurable difference.

h2 (3 seeds averaged per start) minus h1 best, same starts, middle third, percentage points: task success +9.0 (+0.9 to +17.0); seeds +11.9, +4.5, +10.4; **measurable**. Cooperative success (contact impulse) +8.5 (+0.4 to +16.5); seeds +10.4, +4.5, +10.4; **measurable**. Cooperative (along the line) +8.0 (-0.2 to +16.1); seeds +10.4, +3.0, +10.4; no measurable difference.

h2 (3 seeds averaged per start) minus h1 best, same starts, heavy third, percentage points: task success +0.5 (-7.9 to +8.9); seeds +1.5, +0.0, +0.0; no measurable difference. Cooperative success (contact impulse) -0.5 (-8.7 to +7.7); seeds +0.0, -1.5, +0.0; no measurable difference. Cooperative (along the line) -1.0 (-9.4 to +7.3); seeds -1.5, -1.5, +0.0; no measurable difference.

### Test set: massrange clean, 200 starts, all

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 200 | 65.5% (58.7 to 71.7) | **65.0% (58.2 to 71.3)** | 65.0% (58.2 to 71.3) | 3.0% (1.4 to 6.4) | 3.5% (1.7 to 7.0) | 6/200 | 4/200 | 59/200 | 73 (168) |
| h2 seed 1 (pick, step 1401408) | 200 | 71.0% (64.4 to 76.8) | **70.5% (63.8 to 76.4)** | 70.5% (63.8 to 76.4) | 0.0% (0.0 to 1.9) | 8.0% (5.0 to 12.6) | 3/200 | 2/200 | 53/200 | 73 (156) |
| h2 seed 2 (pick, step 1201408) | 200 | 76.5% (70.2 to 81.8) | **76.0% (69.6 to 81.4)** | 76.0% (69.6 to 81.4) | 4.5% (2.4 to 8.3) | 12.0% (8.2 to 17.2) | 3/200 | 1/200 | 43/200 | 73 (161) |
| h2 seed 3 (pick, step 601408) | 200 | 74.5% (68.0 to 80.0) | **74.5% (68.0 to 80.0)** | 74.5% (68.0 to 80.0) | 4.0% (2.0 to 7.7) | 5.0% (2.7 to 9.0) | 6/200 | 1/200 | 43/200 | 71 (147) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 131 | 1 (1%) | 0 (0%) | 0 (0%) | 130 (99%) |
| h2 seed 1 (pick, step 1401408) | 142 | 1 (1%) | 0 (0%) | 0 (0%) | 141 (99%) |
| h2 seed 2 (pick, step 1201408) | 153 | 1 (1%) | 0 (0%) | 0 (0%) | 152 (99%) |
| h2 seed 3 (pick, step 601408) | 149 | 0 (0%) | 0 (0%) | 0 (0%) | 149 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.54; h2 seed 1 (pick, step 1401408): 0.55; h2 seed 2 (pick, step 1201408): 0.56; h2 seed 3 (pick, step 601408): 0.54.

### Test set: massrange clean, 200 starts, light third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 56.7% (44.8 to 67.9) | **56.7% (44.8 to 67.9)** | 56.7% (44.8 to 67.9) | 6.0% (2.3 to 14.4) | 3.0% (0.8 to 10.2) | 2/67 | 3/67 | 24/67 | 62 (98) |
| h2 seed 1 (pick, step 1401408) | 67 | 65.7% (53.7 to 75.9) | **65.7% (53.7 to 75.9)** | 65.7% (53.7 to 75.9) | 0.0% (0.0 to 5.4) | 7.5% (3.2 to 16.3) | 1/67 | 1/67 | 21/67 | 63 (99) |
| h2 seed 2 (pick, step 1201408) | 67 | 71.6% (59.9 to 81.0) | **71.6% (59.9 to 81.0)** | 71.6% (59.9 to 81.0) | 4.5% (1.5 to 12.4) | 13.4% (7.2 to 23.6) | 0/67 | 1/67 | 18/67 | 64 (112) |
| h2 seed 3 (pick, step 601408) | 67 | 74.6% (63.1 to 83.5) | **74.6% (63.1 to 83.5)** | 74.6% (63.1 to 83.5) | 4.5% (1.5 to 12.4) | 1.5% (0.3 to 8.0) | 0/67 | 0/67 | 17/67 | 62 (98) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 38 | 0 (0%) | 0 (0%) | 0 (0%) | 38 (100%) |
| h2 seed 1 (pick, step 1401408) | 44 | 0 (0%) | 0 (0%) | 0 (0%) | 44 (100%) |
| h2 seed 2 (pick, step 1201408) | 48 | 0 (0%) | 0 (0%) | 0 (0%) | 48 (100%) |
| h2 seed 3 (pick, step 601408) | 50 | 0 (0%) | 0 (0%) | 0 (0%) | 50 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.57; h2 seed 1 (pick, step 1401408): 0.59; h2 seed 2 (pick, step 1201408): 0.60; h2 seed 3 (pick, step 601408): 0.58.

### Test set: massrange clean, 200 starts, middle third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 66 | 68.2% (56.2 to 78.2) | **68.2% (56.2 to 78.2)** | 68.2% (56.2 to 78.2) | 3.0% (0.8 to 10.4) | 1.5% (0.3 to 8.1) | 2/66 | 1/66 | 18/66 | 70 (121) |
| h2 seed 1 (pick, step 1401408) | 66 | 71.2% (59.4 to 80.7) | **71.2% (59.4 to 80.7)** | 71.2% (59.4 to 80.7) | 0.0% (0.0 to 5.5) | 3.0% (0.8 to 10.4) | 2/66 | 1/66 | 16/66 | 70 (104) |
| h2 seed 2 (pick, step 1201408) | 66 | 80.3% (69.2 to 88.1) | **80.3% (69.2 to 88.1)** | 80.3% (69.2 to 88.1) | 4.5% (1.6 to 12.5) | 6.1% (2.4 to 14.6) | 0/66 | 0/66 | 13/66 | 71 (120) |
| h2 seed 3 (pick, step 601408) | 66 | 81.8% (70.9 to 89.3) | **81.8% (70.9 to 89.3)** | 81.8% (70.9 to 89.3) | 4.5% (1.6 to 12.5) | 1.5% (0.3 to 8.1) | 0/66 | 1/66 | 11/66 | 70 (115) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 45 | 0 (0%) | 0 (0%) | 0 (0%) | 45 (100%) |
| h2 seed 1 (pick, step 1401408) | 47 | 0 (0%) | 0 (0%) | 0 (0%) | 47 (100%) |
| h2 seed 2 (pick, step 1201408) | 53 | 0 (0%) | 0 (0%) | 0 (0%) | 53 (100%) |
| h2 seed 3 (pick, step 601408) | 54 | 0 (0%) | 0 (0%) | 0 (0%) | 54 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.54; h2 seed 1 (pick, step 1401408): 0.55; h2 seed 2 (pick, step 1201408): 0.55; h2 seed 3 (pick, step 601408): 0.54.

### Test set: massrange clean, 200 starts, heavy third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 71.6% (59.9 to 81.0) | **70.1% (58.3 to 79.8)** | 70.1% (58.3 to 79.8) | 0.0% (0.0 to 5.4) | 6.0% (2.3 to 14.4) | 2/67 | 0/67 | 17/67 | 83 (168) |
| h2 seed 1 (pick, step 1401408) | 67 | 76.1% (64.7 to 84.7) | **74.6% (63.1 to 83.5)** | 74.6% (63.1 to 83.5) | 0.0% (0.0 to 5.4) | 13.4% (7.2 to 23.6) | 0/67 | 0/67 | 16/67 | 85 (156) |
| h2 seed 2 (pick, step 1201408) | 67 | 77.6% (66.3 to 85.9) | **76.1% (64.7 to 84.7)** | 76.1% (64.7 to 84.7) | 4.5% (1.5 to 12.4) | 16.4% (9.4 to 27.1) | 3/67 | 0/67 | 12/67 | 85 (161) |
| h2 seed 3 (pick, step 601408) | 67 | 67.2% (55.3 to 77.2) | **67.2% (55.3 to 77.2)** | 67.2% (55.3 to 77.2) | 3.0% (0.8 to 10.2) | 11.9% (6.2 to 21.8) | 6/67 | 0/67 | 15/67 | 82 (147) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 48 | 1 (2%) | 0 (0%) | 0 (0%) | 47 (98%) |
| h2 seed 1 (pick, step 1401408) | 51 | 1 (2%) | 0 (0%) | 0 (0%) | 50 (98%) |
| h2 seed 2 (pick, step 1201408) | 52 | 1 (2%) | 0 (0%) | 0 (0%) | 51 (98%) |
| h2 seed 3 (pick, step 601408) | 45 | 0 (0%) | 0 (0%) | 0 (0%) | 45 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.51; h2 seed 1 (pick, step 1401408): 0.53; h2 seed 2 (pick, step 1201408): 0.52; h2 seed 3 (pick, step 601408): 0.51.

h2 (3 seeds averaged per start) minus h1 best, same starts, all, percentage points: task success +8.5 (+3.1 to +13.9); seeds +5.5, +11.0, +9.0; **measurable**. Cooperative success (contact impulse) +8.7 (+3.3 to +14.1); seeds +5.5, +11.0, +9.5; **measurable**. Cooperative (along the line) +8.7 (+3.3 to +14.1); seeds +5.5, +11.0, +9.5; **measurable**.

h2 (3 seeds averaged per start) minus h1 best, same starts, light third, percentage points: task success +13.9 (+3.3 to +24.5); seeds +9.0, +14.9, +17.9; **measurable**. Cooperative success (contact impulse) +13.9 (+3.3 to +24.5); seeds +9.0, +14.9, +17.9; **measurable**. Cooperative (along the line) +13.9 (+3.3 to +24.5); seeds +9.0, +14.9, +17.9; **measurable**.

h2 (3 seeds averaged per start) minus h1 best, same starts, middle third, percentage points: task success +9.6 (+0.4 to +18.8); seeds +3.0, +12.1, +13.6; **measurable**. Cooperative success (contact impulse) +9.6 (+0.4 to +18.8); seeds +3.0, +12.1, +13.6; **measurable**. Cooperative (along the line) +9.6 (+0.4 to +18.8); seeds +3.0, +12.1, +13.6; **measurable**.

h2 (3 seeds averaged per start) minus h1 best, same starts, heavy third, percentage points: task success +2.0 (-6.0 to +10.0); seeds +4.5, +6.0, -4.5; no measurable difference. Cooperative success (contact impulse) +2.5 (-5.4 to +10.4); seeds +4.5, +6.0, -3.0; no measurable difference. Cooperative (along the line) +2.5 (-5.4 to +10.4); seeds +4.5, +6.0, -3.0; no measurable difference.

### Test set: massrange L2, 200 starts, all

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 200 | 63.5% (56.6 to 69.9) | **63.0% (56.1 to 69.4)** | 63.0% (56.1 to 69.4) | 3.0% (1.4 to 6.4) | 4.0% (2.0 to 7.7) | 4/200 | 4/200 | 65/200 | 72 (166) |
| h2 seed 1 (pick, step 1401408) | 200 | 68.5% (61.8 to 74.5) | **67.0% (60.2 to 73.1)** | 67.0% (60.2 to 73.1) | 0.5% (0.1 to 2.8) | 9.5% (6.2 to 14.4) | 6/200 | 1/200 | 56/200 | 74 (162) |
| h2 seed 2 (pick, step 1201408) | 200 | 72.0% (65.4 to 77.8) | **70.0% (63.3 to 75.9)** | 69.5% (62.8 to 75.5) | 4.0% (2.0 to 7.7) | 8.5% (5.4 to 13.2) | 2/200 | 0/200 | 54/200 | 75 (161) |
| h2 seed 3 (pick, step 601408) | 200 | 72.5% (65.9 to 78.2) | **72.5% (65.9 to 78.2)** | 72.5% (65.9 to 78.2) | 3.5% (1.7 to 7.0) | 4.0% (2.0 to 7.7) | 0/200 | 0/200 | 55/200 | 72 (146) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 127 | 1 (1%) | 0 (0%) | 0 (0%) | 126 (99%) |
| h2 seed 1 (pick, step 1401408) | 137 | 3 (2%) | 0 (0%) | 0 (0%) | 134 (98%) |
| h2 seed 2 (pick, step 1201408) | 144 | 3 (2%) | 1 (1%) | 0 (0%) | 140 (97%) |
| h2 seed 3 (pick, step 601408) | 145 | 0 (0%) | 0 (0%) | 1 (1%) | 144 (99%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.54; h2 seed 1 (pick, step 1401408): 0.56; h2 seed 2 (pick, step 1201408): 0.57; h2 seed 3 (pick, step 601408): 0.55.

### Test set: massrange L2, 200 starts, light third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 58.2% (46.3 to 69.3) | **58.2% (46.3 to 69.3)** | 58.2% (46.3 to 69.3) | 3.0% (0.8 to 10.2) | 6.0% (2.3 to 14.4) | 2/67 | 3/67 | 23/67 | 62 (85) |
| h2 seed 1 (pick, step 1401408) | 67 | 65.7% (53.7 to 75.9) | **65.7% (53.7 to 75.9)** | 65.7% (53.7 to 75.9) | 0.0% (0.0 to 5.4) | 7.5% (3.2 to 16.3) | 3/67 | 1/67 | 19/67 | 62 (85) |
| h2 seed 2 (pick, step 1201408) | 67 | 70.1% (58.3 to 79.8) | **68.7% (56.8 to 78.5)** | 68.7% (56.8 to 78.5) | 4.5% (1.5 to 12.4) | 11.9% (6.2 to 21.8) | 1/67 | 0/67 | 19/67 | 62 (102) |
| h2 seed 3 (pick, step 601408) | 67 | 74.6% (63.1 to 83.5) | **74.6% (63.1 to 83.5)** | 74.6% (63.1 to 83.5) | 4.5% (1.5 to 12.4) | 4.5% (1.5 to 12.4) | 0/67 | 0/67 | 17/67 | 62 (95) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 39 | 0 (0%) | 0 (0%) | 0 (0%) | 39 (100%) |
| h2 seed 1 (pick, step 1401408) | 44 | 0 (0%) | 0 (0%) | 0 (0%) | 44 (100%) |
| h2 seed 2 (pick, step 1201408) | 47 | 1 (2%) | 0 (0%) | 0 (0%) | 46 (98%) |
| h2 seed 3 (pick, step 601408) | 50 | 0 (0%) | 0 (0%) | 0 (0%) | 50 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.58; h2 seed 1 (pick, step 1401408): 0.58; h2 seed 2 (pick, step 1201408): 0.58; h2 seed 3 (pick, step 601408): 0.58.

### Test set: massrange L2, 200 starts, middle third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 66 | 68.2% (56.2 to 78.2) | **68.2% (56.2 to 78.2)** | 68.2% (56.2 to 78.2) | 4.5% (1.6 to 12.5) | 3.0% (0.8 to 10.4) | 1/66 | 1/66 | 19/66 | 70 (118) |
| h2 seed 1 (pick, step 1401408) | 66 | 69.7% (57.8 to 79.4) | **69.7% (57.8 to 79.4)** | 69.7% (57.8 to 79.4) | 0.0% (0.0 to 5.5) | 3.0% (0.8 to 10.4) | 1/66 | 0/66 | 19/66 | 75 (129) |
| h2 seed 2 (pick, step 1201408) | 66 | 75.8% (64.2 to 84.5) | **74.2% (62.6 to 83.3)** | 74.2% (62.6 to 83.3) | 4.5% (1.6 to 12.5) | 3.0% (0.8 to 10.4) | 1/66 | 0/66 | 15/66 | 74 (133) |
| h2 seed 3 (pick, step 601408) | 66 | 77.3% (65.8 to 85.7) | **77.3% (65.8 to 85.7)** | 77.3% (65.8 to 85.7) | 3.0% (0.8 to 10.4) | 1.5% (0.3 to 8.1) | 0/66 | 0/66 | 15/66 | 71 (116) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 45 | 0 (0%) | 0 (0%) | 0 (0%) | 45 (100%) |
| h2 seed 1 (pick, step 1401408) | 46 | 0 (0%) | 0 (0%) | 0 (0%) | 46 (100%) |
| h2 seed 2 (pick, step 1201408) | 50 | 0 (0%) | 1 (2%) | 0 (0%) | 49 (98%) |
| h2 seed 3 (pick, step 601408) | 51 | 0 (0%) | 0 (0%) | 0 (0%) | 51 (100%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.55; h2 seed 1 (pick, step 1401408): 0.58; h2 seed 2 (pick, step 1201408): 0.57; h2 seed 3 (pick, step 601408): 0.56.

### Test set: massrange L2, 200 starts, heavy third

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h1 best (seed 2) | 67 | 64.2% (52.2 to 74.6) | **62.7% (50.7 to 73.3)** | 62.7% (50.7 to 73.3) | 1.5% (0.3 to 8.0) | 3.0% (0.8 to 10.2) | 1/67 | 0/67 | 23/67 | 83 (166) |
| h2 seed 1 (pick, step 1401408) | 67 | 70.1% (58.3 to 79.8) | **65.7% (53.7 to 75.9)** | 65.7% (53.7 to 75.9) | 1.5% (0.3 to 8.0) | 17.9% (10.6 to 28.7) | 2/67 | 0/67 | 18/67 | 85 (162) |
| h2 seed 2 (pick, step 1201408) | 67 | 70.1% (58.3 to 79.8) | **67.2% (55.3 to 77.2)** | 65.7% (53.7 to 75.9) | 3.0% (0.8 to 10.2) | 10.4% (5.2 to 20.0) | 0/67 | 0/67 | 20/67 | 88 (161) |
| h2 seed 3 (pick, step 601408) | 67 | 65.7% (53.7 to 75.9) | **65.7% (53.7 to 75.9)** | 65.7% (53.7 to 75.9) | 3.0% (0.8 to 10.2) | 6.0% (2.3 to 14.4) | 0/67 | 0/67 | 23/67 | 82 (146) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h1 best (seed 2) | 43 | 1 (2%) | 0 (0%) | 0 (0%) | 42 (98%) |
| h2 seed 1 (pick, step 1401408) | 47 | 3 (6%) | 0 (0%) | 0 (0%) | 44 (94%) |
| h2 seed 2 (pick, step 1201408) | 47 | 2 (4%) | 0 (0%) | 0 (0%) | 45 (96%) |
| h2 seed 3 (pick, step 601408) | 44 | 0 (0%) | 0 (0%) | 1 (2%) | 43 (98%) |

Steps to success as a fraction of that episode's limit (mean): h1 best (seed 2): 0.51; h2 seed 1 (pick, step 1401408): 0.53; h2 seed 2 (pick, step 1201408): 0.55; h2 seed 3 (pick, step 601408): 0.51.

h2 (3 seeds averaged per start) minus h1 best, same starts, all, percentage points: task success +7.5 (+2.7 to +12.3); seeds +5.0, +8.5, +9.0; **measurable**. Cooperative success (contact impulse) +6.8 (+2.1 to +11.6); seeds +4.0, +7.0, +9.5; **measurable**. Cooperative (along the line) +6.7 (+2.0 to +11.4); seeds +4.0, +6.5, +9.5; **measurable**.

h2 (3 seeds averaged per start) minus h1 best, same starts, light third, percentage points: task success +11.9 (+2.5 to +21.3); seeds +7.5, +11.9, +16.4; **measurable**. Cooperative success (contact impulse) +11.4 (+2.1 to +20.8); seeds +7.5, +10.4, +16.4; **measurable**. Cooperative (along the line) +11.4 (+2.1 to +20.8); seeds +7.5, +10.4, +16.4; **measurable**.

h2 (3 seeds averaged per start) minus h1 best, same starts, middle third, percentage points: task success +6.1 (-1.4 to +13.5); seeds +1.5, +7.6, +9.1; no measurable difference. Cooperative success (contact impulse) +5.6 (-2.1 to +13.2); seeds +1.5, +6.1, +9.1; no measurable difference. Cooperative (along the line) +5.6 (-2.1 to +13.2); seeds +1.5, +6.1, +9.1; no measurable difference.

h2 (3 seeds averaged per start) minus h1 best, same starts, heavy third, percentage points: task success +4.5 (-3.6 to +12.6); seeds +6.0, +6.0, +1.5; no measurable difference. Cooperative success (contact impulse) +3.5 (-3.9 to +10.9); seeds +3.0, +4.5, +3.0; no measurable difference. Cooperative (along the line) +3.0 (-4.2 to +10.2); seeds +3.0, +3.0, +3.0; no measurable difference.

## Fixed-mass cost check (0.60 kg, 130 steps, the h1 config; 200 starts; h1 numbers are h1's committed episodes)

h1 s2 reproduced on 10 starts of each set under the new code: 20 episodes checked, 0 different ([]).

### fixed clean (`experiments/test_sets/stage1_heavy_clean_200.json`)

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h2 s1 | 200 | 71.5% (64.9 to 77.3) | **71.0% (64.4 to 76.8)** | 71.0% (64.4 to 76.8) | 1.5% (0.5 to 4.3) | 10.5% (7.0 to 15.5) | 3/200 | 1/200 | 53/200 | 72 (130) |
| h2 s2 | 200 | 78.5% (72.3 to 83.6) | **78.0% (71.8 to 83.2)** | 78.0% (71.8 to 83.2) | 5.5% (3.1 to 9.6) | 10.5% (7.0 to 15.5) | 1/200 | 0/200 | 42/200 | 73 (130) |
| h2 s3 | 200 | 76.0% (69.6 to 81.4) | **76.0% (69.6 to 81.4)** | 76.0% (69.6 to 81.4) | 3.5% (1.7 to 7.0) | 9.0% (5.8 to 13.8) | 4/200 | 0/200 | 44/200 | 71 (126) |
| h1 seed 1 | 200 | 71.5% (64.9 to 77.3) | **70.5% (63.8 to 76.4)** | 70.5% (63.8 to 76.4) | 0.0% (0.0 to 1.9) | 8.5% (5.4 to 13.2) | 5/200 | 0/200 | 52/200 | 72 (129) |
| h1 seed 2 | 200 | 71.0% (64.4 to 76.8) | **71.0% (64.4 to 76.8)** | 71.0% (64.4 to 76.8) | 3.5% (1.7 to 7.0) | 3.0% (1.4 to 6.4) | 2/200 | 0/200 | 55/200 | 71 (126) |
| h1 seed 3 | 200 | 69.5% (62.8 to 75.5) | **69.0% (62.3 to 75.0)** | 69.0% (62.3 to 75.0) | 0.0% (0.0 to 1.9) | 4.5% (2.4 to 8.3) | 7/200 | 0/200 | 54/200 | 71 (128) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h2 s1 | 143 | 1 (1%) | 0 (0%) | 0 (0%) | 142 (99%) |
| h2 s2 | 157 | 1 (1%) | 0 (0%) | 0 (0%) | 156 (99%) |
| h2 s3 | 152 | 0 (0%) | 0 (0%) | 1 (1%) | 151 (99%) |
| h1 seed 1 | 143 | 2 (1%) | 0 (0%) | 0 (0%) | 141 (99%) |
| h1 seed 2 | 142 | 0 (0%) | 0 (0%) | 0 (0%) | 142 (100%) |
| h1 seed 3 | 139 | 1 (1%) | 0 (0%) | 0 (0%) | 138 (99%) |

h2 (seeds averaged) minus h1 seed 2, same starts, percentage points: task success +4.3 (-0.7 to +9.3); seeds +0.5, +7.5, +5.0; no measurable difference. Cooperative +4.0 (-1.0 to +9.0); seeds +0.0, +7.0, +5.0; no measurable difference.
h2 minus the three h1 picks averaged: task success +4.7 (+1.2 to +8.2); seeds +0.0, +7.5, +6.5; no measurable difference. Cooperative +4.8 (+1.4 to +8.3); seeds +0.5, +7.0, +7.0; **measurable**.

### fixed L2 (`experiments/test_sets/stage1_heavy_L2_200.json`)

| policy | n | task success | **cooperative success (contact impulse, 25%)** | cooperative (along the line, 25%) | duck B alone (A idle): task success | duck A alone (B idle): task success | falls | tip-overs | timeouts | steps to success, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|
| h2 s1 | 200 | 71.0% (64.4 to 76.8) | **68.5% (61.8 to 74.5)** | 68.5% (61.8 to 74.5) | 1.0% (0.3 to 3.6) | 7.5% (4.6 to 12.0) | 5/200 | 1/200 | 52/200 | 74 (129) |
| h2 s2 | 200 | 69.5% (62.8 to 75.5) | **67.5% (60.7 to 73.6)** | 67.5% (60.7 to 73.6) | 4.0% (2.0 to 7.7) | 7.5% (4.6 to 12.0) | 6/200 | 1/200 | 54/200 | 73 (129) |
| h2 s3 | 200 | 70.0% (63.3 to 75.9) | **70.0% (63.3 to 75.9)** | 70.0% (63.3 to 75.9) | 4.5% (2.4 to 8.3) | 3.5% (1.7 to 7.0) | 6/200 | 1/200 | 53/200 | 71 (128) |
| h1 seed 1 | 200 | 65.5% (58.7 to 71.7) | **64.0% (57.1 to 70.3)** | 64.0% (57.1 to 70.3) | 0.0% (0.0 to 1.9) | 4.5% (2.4 to 8.3) | 0/200 | 0/200 | 69/200 | 73 (130) |
| h1 seed 2 | 200 | 66.5% (59.7 to 72.7) | **65.0% (58.2 to 71.3)** | 64.5% (57.7 to 70.8) | 2.0% (0.8 to 5.0) | 4.0% (2.0 to 7.7) | 4/200 | 2/200 | 61/200 | 72 (130) |
| h1 seed 3 | 200 | 61.5% (54.6 to 68.0) | **60.5% (53.6 to 67.0)** | 60.0% (53.1 to 66.5) | 0.0% (0.0 to 1.9) | 4.0% (2.0 to 7.7) | 5/200 | 1/200 | 71/200 | 72 (128) |

Share of the pushing done by the duck doing less (contact impulse), of the task successes:

| policy | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|
| h2 s1 | 142 | 5 (4%) | 0 (0%) | 1 (1%) | 136 (96%) |
| h2 s2 | 139 | 3 (2%) | 1 (1%) | 1 (1%) | 134 (96%) |
| h2 s3 | 140 | 0 (0%) | 0 (0%) | 0 (0%) | 140 (100%) |
| h1 seed 1 | 131 | 3 (2%) | 0 (0%) | 2 (2%) | 126 (96%) |
| h1 seed 2 | 133 | 1 (1%) | 2 (2%) | 1 (1%) | 129 (97%) |
| h1 seed 3 | 123 | 2 (2%) | 0 (0%) | 2 (2%) | 119 (97%) |

h2 (seeds averaged) minus h1 seed 2, same starts, percentage points: task success +3.7 (-1.5 to +8.9); seeds +4.5, +3.0, +3.5; no measurable difference. Cooperative +3.7 (-1.4 to +8.8); seeds +3.5, +2.5, +5.0; no measurable difference.
h2 minus the three h1 picks averaged: task success +5.7 (+2.3 to +9.0); seeds +5.5, +3.0, +8.5; **measurable**. Cooperative +5.5 (+2.2 to +8.8); seeds +4.5, +2.5, +9.5; **measurable**.

## Decision rule (check set)

1. Cooperative success of h2 (seeds averaged) measurably above h1 best on the same randomized-mass starts: **yes** (+5.7 (+0.3 to +11.0); seeds +4.0, +5.0, +8.0; **measurable**).
2. Both solo tests under 10% task success in EVERY mass third for every seed's pick: **no**. k of n (95% interval):

| pick | mode | light | middle | heavy |
|---|---|---|---|---|
| h2 seed 1 (pick, step 1401408) | duck B alone (A idle) | 0/67 (0.0 to 5.4%) | 3/67 (1.5 to 12.4%) | 1/66 (0.3 to 8.1%) |
| h2 seed 1 (pick, step 1401408) | duck A alone (B idle) | 6/67 (4.2 to 18.2%) | 2/67 (0.8 to 10.2%) | 5/66 (3.3 to 16.5%) |
| h2 seed 2 (pick, step 1201408) | duck B alone (A idle) | 3/67 (1.5 to 12.4%) | 8/67 (6.2 to 21.8%) | 0/66 (0.0 to 5.5%) |
| h2 seed 2 (pick, step 1201408) | duck A alone (B idle) | 2/67 (0.8 to 10.2%) | 2/67 (0.8 to 10.2%) | 12/66 (10.7 to 29.1%) |
| h2 seed 3 (pick, step 601408) | duck B alone (A idle) | 2/67 (0.8 to 10.2%) | 4/67 (2.3 to 14.4%) | 0/66 (0.0 to 5.5%) |
| h2 seed 3 (pick, step 601408) | duck A alone (B idle) | 1/67 (0.3 to 8.0%) | 2/67 (0.8 to 10.2%) | 3/66 (1.6 to 12.5%) |

**h2 works: no** (both conditions).

## Full pipeline (r6 rendezvous, then the push policy; a box mass per start, seed 20261203, same masses for both; limit by mass; `experiments/test_sets/rendezvous_large.json`)

| push policy | third | n | docked | task success | **cooperative success (contact impulse)** | cooperative (along the line) |
|---|---|---|---|---|---|---|
| h1 best (seed 2) | all | 200 | 167/200 | 66.5% (59.7 to 72.7) | **62.0% (55.1 to 68.4)** | 62.0% (55.1 to 68.4) |
| h1 best (seed 2) | light | 67 | 58/67 | 59.7% (47.7 to 70.6) | **55.2% (43.4 to 66.5)** | 55.2% (43.4 to 66.5) |
| h1 best (seed 2) | middle | 66 | 53/66 | 71.2% (59.4 to 80.7) | **66.7% (54.7 to 76.8)** | 66.7% (54.7 to 76.8) |
| h1 best (seed 2) | heavy | 67 | 56/67 | 68.7% (56.8 to 78.5) | **64.2% (52.2 to 74.6)** | 64.2% (52.2 to 74.6) |
| h2 seed 3 (pick, step 601408) | all | 200 | 167/200 | 75.0% (68.6 to 80.5) | **73.0% (66.5 to 78.7)** | 73.0% (66.5 to 78.7) |
| h2 seed 3 (pick, step 601408) | light | 67 | 58/67 | 76.1% (64.7 to 84.7) | **74.6% (63.1 to 83.5)** | 74.6% (63.1 to 83.5) |
| h2 seed 3 (pick, step 601408) | middle | 66 | 53/66 | 77.3% (65.8 to 85.7) | **72.7% (61.0 to 82.0)** | 72.7% (61.0 to 82.0) |
| h2 seed 3 (pick, step 601408) | heavy | 67 | 56/67 | 71.6% (59.9 to 81.0) | **71.6% (59.9 to 81.0)** | 71.6% (59.9 to 81.0) |

h2 seed 3 (pick, step 601408) minus h1 best, same starts and masses, all: task success +8.5 (+2.3 to +14.7); seeds +8.5; **measurable**. Cooperative +11.0 (+5.5 to +16.5); seeds +11.0; **measurable**.

h2 seed 3 (pick, step 601408) minus h1 best, same starts and masses, light: task success +16.4 (+3.5 to +29.3); seeds +16.4; **measurable**. Cooperative +19.4 (+7.4 to +31.4); seeds +19.4; **measurable**.

h2 seed 3 (pick, step 601408) minus h1 best, same starts and masses, middle: task success +6.1 (-2.3 to +14.4); seeds +6.1; no measurable difference. Cooperative +6.1 (-1.1 to +13.2); seeds +6.1; no measurable difference.

h2 seed 3 (pick, step 601408) minus h1 best, same starts and masses, heavy: task success +3.0 (-7.2 to +13.2); seeds +3.0; no measurable difference. Cooperative +7.5 (-1.2 to +16.1); seeds +7.5; no measurable difference.

Push endings: h1 best (seed 2): box_tipped 4, fall 11, success 133, timeout 52; h2 seed 3 (pick, step 601408): box_lost 1, fall 1, success 150, timeout 48.

## Clips

- `cooperative_success_light_start252.gif`: cooperative success light, start 252, mass 0.505 kg, limit 102, ended success in 57 steps, duck A contact share 0.4967, push share 0.4971
- `cooperative_success_heavy_start205.gif`: cooperative success heavy, start 205, mass 0.685 kg, limit 168, ended success in 110 steps, duck A contact share 0.4997, push share 0.4851
- `failure_start004.gif`: failure, start 4, mass 0.634 kg, limit 147, ended timeout in 147 steps, duck A contact share 1.0, push share 1.0
- `solo_test_duck_a_idle_start205.gif`: solo test duck a idle, start 205, mass 0.685 kg, limit 168, ended timeout in 168 steps, duck A contact share 0.0, push share 0.0
