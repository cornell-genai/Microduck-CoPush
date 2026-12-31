# n2 (more long turns in training): results

Written by `scripts/rl/run_n2_turning.py`. Box 0.6 kg, 130-step limit, reward v1.1-t130 + 8.0 x the change in overlap, success under the 80% rule; each duck sees only itself, the box and the target (4 stacked views). n2 is n1 seed 1 fine-tuned for 1000000 duck steps with 30% of training starts redrawn until the turn angle is above 45 degrees. Turn angle: the clockwise rotation that points the box's pushing face at the target. Deterministic, one episode per start. Cooperative = success under that rule and each duck at least 25% of the contact impulse; rates carry 95% Wilson intervals; paired differences are n2 (its seeds averaged per start) minus n1 seed 1 on the same starts, in percentage points, and are measurable only when the 95% interval excludes 0 and every seed is on the same side.

Machine: arm64 Darwin 27.2.1, Python 3.12.4, MuJoCo 3.10.0, stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1.

## Training

| seed | early check | pick (step) | check set at the pick: cooperative / task / mean overlap | wall time |
|---|---|---|---|---|
| 1 | 121/200 task successes at 400000 | 1003520 | 139/200 / 139 / 0.764 | 39 min |
| 2 | 120/200 task successes at 400000 | 801408 | 146/200 / 146 / 0.797 | 33 min |
| 3 | 140/200 task successes at 400000 | 200000 | 130/200 / 130 / 0.792 | 30 min |

Check set, every kept checkpoint: cooperative successes of 200, then by turn angle (below -15, -15 to +15, +15 to +45, above +45):

- n1 seed 1 (step 0 of n2): 147 (6/7, 63/66, 62/68, 16/59)
- seed 1: 200k 131 (6/7, 61/66, 53/68, 11/59); 401k 128 (5/7, 58/66, 55/68, 10/59); 601k 131 (5/7, 60/66, 53/68, 13/59); 801k 132 (6/7, 64/66, 49/68, 13/59); 1003k 139 (5/7, 62/66, 55/68, 17/59)
- seed 2: 200k 135 (4/7, 62/66, 55/68, 14/59); 401k 125 (5/7, 60/66, 53/68, 7/59); 601k 139 (6/7, 62/66, 57/68, 14/59); 801k 146 (3/7, 63/66, 63/68, 17/59); 1003k 132 (5/7, 56/66, 53/68, 18/59)
- seed 3: 200k 130 (6/7, 58/66, 56/68, 10/59); 401k 130 (5/7, 57/66, 55/68, 13/59); 601k 120 (3/7, 54/66, 49/68, 14/59); 801k 122 (3/7, 58/66, 50/68, 11/59); 1003k 129 (5/7, 59/66, 55/68, 10/59)

Control, no oversampling: n1 seed 1's own later checkpoints (the same policy trained on with uniform starts) on the check set:

- step 1401408 (200k after the pick): 130 (7/7, 60/66, 49/68, 14/59)
- step 1601408 (400k after the pick): 126 (7/7, 62/66, 51/68, 6/59)
- step 1801408 (600k after the pick): 127 (6/7, 57/66, 59/68, 5/59)
- step 2002944 (801k after the pick): 136 (5/7, 63/66, 57/68, 11/59)

## Results

### Check set (heavy box, L2 start noise; used for picking and for the decision rule)

Cooperative success, 80% rule (the headline), by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 147/200 (73.5%, 67.0 to 79.1) | 6/7 (85.7%, 48.7 to 97.4) | 63/66 (95.5%, 87.5 to 98.4) | 62/68 (91.2%, 82.1 to 95.9) | 16/59 (27.1%, 17.4 to 39.6) | 84/134 (62.7%, 54.3 to 70.4) |
| n2 seed 1 (pick, step 1003520) | 139/200 (69.5%, 62.8 to 75.5) | 5/7 (71.4%, 35.9 to 91.8) | 62/66 (93.9%, 85.4 to 97.6) | 55/68 (80.9%, 70.0 to 88.5) | 17/59 (28.8%, 18.8 to 41.4) | 77/134 (57.5%, 49.0 to 65.5) |
| n2 seed 2 (pick, step 801408) | 146/200 (73.0%, 66.5 to 78.7) | 3/7 (42.9%, 15.8 to 75.0) | 63/66 (95.5%, 87.5 to 98.4) | 63/68 (92.6%, 83.9 to 96.8) | 17/59 (28.8%, 18.8 to 41.4) | 83/134 (61.9%, 53.5 to 69.7) |
| n2 seed 3 (pick, step 200000) | 130/200 (65.0%, 58.2 to 71.3) | 6/7 (85.7%, 48.7 to 97.4) | 58/66 (87.9%, 77.9 to 93.7) | 56/68 (82.4%, 71.6 to 89.6) | 10/59 (16.9%, 9.5 to 28.5) | 72/134 (53.7%, 45.3 to 62.0) |

Cooperative success, centre rule, by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 154/200 (77.0%, 70.7 to 82.3) | 6/7 (85.7%, 48.7 to 97.4) | 63/66 (95.5%, 87.5 to 98.4) | 64/68 (94.1%, 85.8 to 97.7) | 21/59 (35.6%, 24.6 to 48.3) | 91/134 (67.9%, 59.6 to 75.2) |
| n2 seed 1 (pick, step 1003520) | 152/200 (76.0%, 69.6 to 81.4) | 5/7 (71.4%, 35.9 to 91.8) | 64/66 (97.0%, 89.6 to 99.2) | 60/68 (88.2%, 78.5 to 93.9) | 23/59 (39.0%, 27.6 to 51.7) | 88/134 (65.7%, 57.3 to 73.2) |
| n2 seed 2 (pick, step 801408) | 155/200 (77.5%, 71.2 to 82.7) | 5/7 (71.4%, 35.9 to 91.8) | 63/66 (95.5%, 87.5 to 98.4) | 65/68 (95.6%, 87.8 to 98.5) | 22/59 (37.3%, 26.1 to 50.0) | 92/134 (68.7%, 60.4 to 75.9) |
| n2 seed 3 (pick, step 200000) | 139/200 (69.5%, 62.8 to 75.5) | 7/7 (100.0%, 64.6 to 100.0) | 60/66 (90.9%, 81.6 to 95.8) | 58/68 (85.3%, 75.0 to 91.8) | 14/59 (23.7%, 14.7 to 36.0) | 79/134 (59.0%, 50.5 to 66.9) |

| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | all | 200 | 147 | 44 | 9 | 0 | 0 | 72 (124) | 0.829 |
| n1 seed 1 (the warm start) | below -15 | 7 | 6 | 1 | 0 | 0 | 0 | 71 (88) | 0.852 |
| n1 seed 1 (the warm start) | -15 to +15 | 66 | 63 | 3 | 0 | 0 | 0 | 66 (89) | 0.954 |
| n1 seed 1 (the warm start) | +15 to +45 | 68 | 62 | 3 | 3 | 0 | 0 | 72 (101) | 0.939 |
| n1 seed 1 (the warm start) | above +45 | 59 | 16 | 37 | 6 | 0 | 0 | 98 (124) | 0.561 |
| n2 seed 1 (pick, step 1003520) | all | 200 | 139 | 50 | 9 | 1 | 1 | 73 (124) | 0.764 |
| n2 seed 1 (pick, step 1003520) | below -15 | 7 | 5 | 1 | 0 | 1 | 0 | 70 (81) | 0.703 |
| n2 seed 1 (pick, step 1003520) | -15 to +15 | 66 | 62 | 2 | 2 | 0 | 0 | 68 (116) | 0.952 |
| n2 seed 1 (pick, step 1003520) | +15 to +45 | 68 | 55 | 11 | 1 | 0 | 1 | 72 (96) | 0.844 |
| n2 seed 1 (pick, step 1003520) | above +45 | 59 | 17 | 36 | 6 | 0 | 0 | 95 (124) | 0.468 |
| n2 seed 2 (pick, step 801408) | all | 200 | 146 | 48 | 4 | 1 | 1 | 75 (128) | 0.797 |
| n2 seed 2 (pick, step 801408) | below -15 | 7 | 3 | 4 | 0 | 0 | 0 | 64 (72) | 0.545 |
| n2 seed 2 (pick, step 801408) | -15 to +15 | 66 | 63 | 3 | 0 | 0 | 0 | 67 (112) | 0.945 |
| n2 seed 2 (pick, step 801408) | +15 to +45 | 68 | 63 | 5 | 0 | 0 | 0 | 77 (128) | 0.928 |
| n2 seed 2 (pick, step 801408) | above +45 | 59 | 17 | 36 | 4 | 1 | 1 | 103 (124) | 0.509 |
| n2 seed 3 (pick, step 200000) | all | 200 | 130 | 57 | 13 | 0 | 0 | 72 (123) | 0.792 |
| n2 seed 3 (pick, step 200000) | below -15 | 7 | 6 | 1 | 0 | 0 | 0 | 69 (77) | 0.955 |
| n2 seed 3 (pick, step 200000) | -15 to +15 | 66 | 58 | 5 | 3 | 0 | 0 | 65 (80) | 0.894 |
| n2 seed 3 (pick, step 200000) | +15 to +45 | 68 | 56 | 9 | 3 | 0 | 0 | 74 (113) | 0.887 |
| n2 seed 3 (pick, step 200000) | above +45 | 59 | 10 | 42 | 7 | 0 | 0 | 106 (123) | 0.549 |

Solo tests (one duck held still), task success under the 80% rule:

| policy | duck B alone (A idle) | duck A alone (B idle) |
|---|---|---|
| n1 seed 1 (the warm start) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 1 (pick, step 1003520) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 2 (pick, step 801408) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 3 (pick, step 200000) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |

Paired, n2 (the 3 seeds averaged per start) minus n1 seed 1, same starts:

- all: cooperative success (80% rule) -4.3 (-8.3 to -0.3); seeds -4.0, -0.5, -8.5; **measurable**. Centre rule -2.7 (-6.7 to +1.4); seeds -1.0, +0.5, -7.5; no measurable difference.
- below -15: cooperative success (80% rule) -19.0 (-43.1 to +5.1); seeds -14.3, -42.9, +0.0; no measurable difference. Centre rule -4.8 (-43.6 to +34.1); seeds -14.3, -14.3, +14.3; no measurable difference.
- -15 to +15: cooperative success (80% rule) -3.0 (-7.0 to +0.9); seeds -1.5, +0.0, -7.6; no measurable difference. Centre rule -1.0 (-5.2 to +3.2); seeds +1.5, +0.0, -4.5; no measurable difference.
- +15 to +45: cooperative success (80% rule) -5.9 (-12.9 to +1.1); seeds -10.3, +1.5, -8.8; no measurable difference. Centre rule -4.4 (-10.7 to +1.8); seeds -5.9, +1.5, -8.8; no measurable difference.
- above +45: cooperative success (80% rule) -2.3 (-11.8 to +7.3); seeds +1.7, +1.7, -10.2; no measurable difference. Centre rule -2.3 (-12.0 to +7.5); seeds +3.4, +1.7, -11.9; no measurable difference.
- turn above 15 (both signs): cooperative success (80% rule) -5.0 (-10.6 to +0.7); seeds -5.2, -0.7, -9.0; no measurable difference. Centre rule -3.5 (-9.1 to +2.2); seeds -2.2, +0.7, -9.0; no measurable difference.

### Test set: clean, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_clean_200.json`)

Cooperative success, 80% rule (the headline), by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 147/200 (73.5%, 67.0 to 79.1) | 8/8 (100.0%, 67.6 to 100.0) | 68/68 (100.0%, 94.7 to 100.0) | 58/68 (85.3%, 75.0 to 91.8) | 13/56 (23.2%, 14.1 to 35.8) | 79/132 (59.8%, 51.3 to 67.8) |
| n2 seed 1 (pick, step 1003520) | 155/200 (77.5%, 71.2 to 82.7) | 7/8 (87.5%, 52.9 to 97.8) | 68/68 (100.0%, 94.7 to 100.0) | 64/68 (94.1%, 85.8 to 97.7) | 16/56 (28.6%, 18.4 to 41.5) | 87/132 (65.9%, 57.5 to 73.4) |
| n2 seed 2 (pick, step 801408) | 151/200 (75.5%, 69.1 to 80.9) | 7/8 (87.5%, 52.9 to 97.8) | 67/68 (98.5%, 92.1 to 99.7) | 61/68 (89.7%, 80.2 to 94.9) | 16/56 (28.6%, 18.4 to 41.5) | 84/132 (63.6%, 55.2 to 71.3) |
| n2 seed 3 (pick, step 200000) | 151/200 (75.5%, 69.1 to 80.9) | 7/8 (87.5%, 52.9 to 97.8) | 66/68 (97.1%, 89.9 to 99.2) | 65/68 (95.6%, 87.8 to 98.5) | 13/56 (23.2%, 14.1 to 35.8) | 85/132 (64.4%, 55.9 to 72.0) |

Cooperative success, centre rule, by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 155/200 (77.5%, 71.2 to 82.7) | 8/8 (100.0%, 67.6 to 100.0) | 68/68 (100.0%, 94.7 to 100.0) | 62/68 (91.2%, 82.1 to 95.9) | 17/56 (30.4%, 19.9 to 43.3) | 87/132 (65.9%, 57.5 to 73.4) |
| n2 seed 1 (pick, step 1003520) | 163/200 (81.5%, 75.5 to 86.3) | 8/8 (100.0%, 67.6 to 100.0) | 68/68 (100.0%, 94.7 to 100.0) | 67/68 (98.5%, 92.1 to 99.7) | 20/56 (35.7%, 24.5 to 48.8) | 95/132 (72.0%, 63.8 to 78.9) |
| n2 seed 2 (pick, step 801408) | 160/200 (80.0%, 73.9 to 85.0) | 8/8 (100.0%, 67.6 to 100.0) | 68/68 (100.0%, 94.7 to 100.0) | 63/68 (92.6%, 83.9 to 96.8) | 21/56 (37.5%, 26.0 to 50.6) | 92/132 (69.7%, 61.4 to 76.9) |
| n2 seed 3 (pick, step 200000) | 155/200 (77.5%, 71.2 to 82.7) | 7/8 (87.5%, 52.9 to 97.8) | 66/68 (97.1%, 89.9 to 99.2) | 66/68 (97.1%, 89.9 to 99.2) | 16/56 (28.6%, 18.4 to 41.5) | 89/132 (67.4%, 59.0 to 74.8) |

| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | all | 200 | 147 | 42 | 10 | 1 | 0 | 71 (120) | 0.838 |
| n1 seed 1 (the warm start) | below -15 | 8 | 8 | 0 | 0 | 0 | 0 | 68 (75) | 0.995 |
| n1 seed 1 (the warm start) | -15 to +15 | 68 | 68 | 0 | 0 | 0 | 0 | 64 (78) | 0.998 |
| n1 seed 1 (the warm start) | +15 to +45 | 68 | 58 | 10 | 0 | 0 | 0 | 74 (118) | 0.903 |
| n1 seed 1 (the warm start) | above +45 | 56 | 13 | 32 | 10 | 1 | 0 | 102 (120) | 0.544 |
| n2 seed 1 (pick, step 1003520) | all | 200 | 155 | 36 | 9 | 0 | 0 | 71 (125) | 0.834 |
| n2 seed 1 (pick, step 1003520) | below -15 | 8 | 7 | 0 | 1 | 0 | 0 | 72 (105) | 0.960 |
| n2 seed 1 (pick, step 1003520) | -15 to +15 | 68 | 68 | 0 | 0 | 0 | 0 | 64 (81) | 0.999 |
| n2 seed 1 (pick, step 1003520) | +15 to +45 | 68 | 64 | 4 | 0 | 0 | 0 | 72 (125) | 0.948 |
| n2 seed 1 (pick, step 1003520) | above +45 | 56 | 16 | 32 | 8 | 0 | 0 | 94 (121) | 0.480 |
| n2 seed 2 (pick, step 801408) | all | 200 | 151 | 40 | 7 | 2 | 0 | 73 (130) | 0.840 |
| n2 seed 2 (pick, step 801408) | below -15 | 8 | 7 | 1 | 0 | 0 | 0 | 68 (73) | 0.850 |
| n2 seed 2 (pick, step 801408) | -15 to +15 | 68 | 67 | 1 | 0 | 0 | 0 | 64 (80) | 0.993 |
| n2 seed 2 (pick, step 801408) | +15 to +45 | 68 | 61 | 7 | 0 | 0 | 0 | 76 (107) | 0.905 |
| n2 seed 2 (pick, step 801408) | above +45 | 56 | 16 | 31 | 7 | 2 | 0 | 99 (130) | 0.573 |
| n2 seed 3 (pick, step 200000) | all | 200 | 151 | 41 | 8 | 0 | 0 | 71 (125) | 0.852 |
| n2 seed 3 (pick, step 200000) | below -15 | 8 | 7 | 0 | 1 | 0 | 0 | 68 (78) | 0.966 |
| n2 seed 3 (pick, step 200000) | -15 to +15 | 68 | 66 | 1 | 1 | 0 | 0 | 64 (77) | 0.982 |
| n2 seed 3 (pick, step 200000) | +15 to +45 | 68 | 65 | 3 | 0 | 0 | 0 | 74 (97) | 0.953 |
| n2 seed 3 (pick, step 200000) | above +45 | 56 | 13 | 37 | 6 | 0 | 0 | 100 (125) | 0.556 |

Solo tests (one duck held still), task success under the 80% rule:

| policy | duck B alone (A idle) | duck A alone (B idle) |
|---|---|---|
| n1 seed 1 (the warm start) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 1 (pick, step 1003520) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 2 (pick, step 801408) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 3 (pick, step 200000) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |

Paired, n2 (the 3 seeds averaged per start) minus n1 seed 1, same starts:

- all: cooperative success (80% rule) +2.7 (-1.5 to +6.9); seeds +4.0, +2.0, +2.0; no measurable difference. Centre rule +2.2 (-1.3 to +5.7); seeds +4.0, +2.5, +0.0; no measurable difference.
- below -15: cooperative success (80% rule) -12.5 (-24.5 to -0.5); seeds -12.5, -12.5, -12.5; **measurable**. Centre rule -4.2 (-12.3 to +4.0); seeds +0.0, +0.0, -12.5; no measurable difference.
- -15 to +15: cooperative success (80% rule) -1.5 (-3.1 to +0.2); seeds +0.0, -1.5, -2.9; no measurable difference. Centre rule -1.0 (-2.3 to +0.4); seeds +0.0, +0.0, -2.9; no measurable difference.
- +15 to +45: cooperative success (80% rule) +7.8 (-1.6 to +17.2); seeds +8.8, +4.4, +10.3; no measurable difference. Centre rule +4.9 (-2.4 to +12.2); seeds +7.4, +1.5, +5.9; no measurable difference.
- above +45: cooperative success (80% rule) +3.6 (-5.6 to +12.8); seeds +5.4, +5.4, +0.0; no measurable difference. Centre rule +3.6 (-5.0 to +12.2); seeds +5.4, +7.1, -1.8; no measurable difference.
- turn above 15 (both signs): cooperative success (80% rule) +4.8 (-1.5 to +11.1); seeds +6.1, +3.8, +4.5; no measurable difference. Centre rule +3.8 (-1.5 to +9.0); seeds +6.1, +3.8, +1.5; no measurable difference.

### Test set: L2, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L2_200.json`)

Cooperative success, 80% rule (the headline), by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 144/200 (72.0%, 65.4 to 77.8) | 7/8 (87.5%, 52.9 to 97.8) | 65/68 (95.6%, 87.8 to 98.5) | 60/68 (88.2%, 78.5 to 93.9) | 12/56 (21.4%, 12.7 to 33.8) | 79/132 (59.8%, 51.3 to 67.8) |
| n2 seed 1 (pick, step 1003520) | 135/200 (67.5%, 60.7 to 73.6) | 6/8 (75.0%, 40.9 to 92.9) | 61/68 (89.7%, 80.2 to 94.9) | 54/68 (79.4%, 68.4 to 87.3) | 14/56 (25.0%, 15.5 to 37.7) | 74/132 (56.1%, 47.5 to 64.2) |
| n2 seed 2 (pick, step 801408) | 138/200 (69.0%, 62.3 to 75.0) | 5/8 (62.5%, 30.6 to 86.3) | 62/68 (91.2%, 82.1 to 95.9) | 57/68 (83.8%, 73.3 to 90.7) | 14/56 (25.0%, 15.5 to 37.7) | 76/132 (57.6%, 49.0 to 65.7) |
| n2 seed 3 (pick, step 200000) | 146/200 (73.0%, 66.5 to 78.7) | 8/8 (100.0%, 67.6 to 100.0) | 64/68 (94.1%, 85.8 to 97.7) | 57/68 (83.8%, 73.3 to 90.7) | 17/56 (30.4%, 19.9 to 43.3) | 82/132 (62.1%, 53.6 to 69.9) |

Cooperative success, centre rule, by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 153/200 (76.5%, 70.2 to 81.8) | 7/8 (87.5%, 52.9 to 97.8) | 66/68 (97.1%, 89.9 to 99.2) | 63/68 (92.6%, 83.9 to 96.8) | 17/56 (30.4%, 19.9 to 43.3) | 87/132 (65.9%, 57.5 to 73.4) |
| n2 seed 1 (pick, step 1003520) | 145/200 (72.5%, 65.9 to 78.2) | 8/8 (100.0%, 67.6 to 100.0) | 62/68 (91.2%, 82.1 to 95.9) | 58/68 (85.3%, 75.0 to 91.8) | 17/56 (30.4%, 19.9 to 43.3) | 83/132 (62.9%, 54.4 to 70.6) |
| n2 seed 2 (pick, step 801408) | 149/200 (74.5%, 68.0 to 80.0) | 8/8 (100.0%, 67.6 to 100.0) | 63/68 (92.6%, 83.9 to 96.8) | 59/68 (86.8%, 76.7 to 92.9) | 19/56 (33.9%, 22.9 to 47.0) | 86/132 (65.2%, 56.7 to 72.7) |
| n2 seed 3 (pick, step 200000) | 152/200 (76.0%, 69.6 to 81.4) | 8/8 (100.0%, 67.6 to 100.0) | 64/68 (94.1%, 85.8 to 97.7) | 61/68 (89.7%, 80.2 to 94.9) | 19/56 (33.9%, 22.9 to 47.0) | 88/132 (66.7%, 58.3 to 74.1) |

| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | all | 200 | 144 | 44 | 11 | 1 | 0 | 73 (120) | 0.796 |
| n1 seed 1 (the warm start) | below -15 | 8 | 7 | 1 | 0 | 0 | 0 | 65 (69) | 0.875 |
| n1 seed 1 (the warm start) | -15 to +15 | 68 | 65 | 2 | 0 | 1 | 0 | 65 (102) | 0.958 |
| n1 seed 1 (the warm start) | +15 to +45 | 68 | 60 | 7 | 1 | 0 | 0 | 77 (120) | 0.912 |
| n1 seed 1 (the warm start) | above +45 | 56 | 12 | 34 | 10 | 0 | 0 | 97 (116) | 0.448 |
| n2 seed 1 (pick, step 1003520) | all | 200 | 135 | 61 | 4 | 0 | 0 | 72 (117) | 0.763 |
| n2 seed 1 (pick, step 1003520) | below -15 | 8 | 6 | 1 | 1 | 0 | 0 | 67 (78) | 0.935 |
| n2 seed 1 (pick, step 1003520) | -15 to +15 | 68 | 61 | 7 | 0 | 0 | 0 | 65 (88) | 0.913 |
| n2 seed 1 (pick, step 1003520) | +15 to +45 | 68 | 54 | 13 | 1 | 0 | 0 | 74 (110) | 0.842 |
| n2 seed 1 (pick, step 1003520) | above +45 | 56 | 14 | 40 | 2 | 0 | 0 | 95 (117) | 0.460 |
| n2 seed 2 (pick, step 801408) | all | 200 | 138 | 55 | 7 | 0 | 0 | 73 (113) | 0.785 |
| n2 seed 2 (pick, step 801408) | below -15 | 8 | 5 | 3 | 0 | 0 | 0 | 68 (70) | 0.755 |
| n2 seed 2 (pick, step 801408) | -15 to +15 | 68 | 62 | 3 | 3 | 0 | 0 | 66 (103) | 0.925 |
| n2 seed 2 (pick, step 801408) | +15 to +45 | 68 | 57 | 10 | 1 | 0 | 0 | 76 (112) | 0.889 |
| n2 seed 2 (pick, step 801408) | above +45 | 56 | 14 | 39 | 3 | 0 | 0 | 92 (113) | 0.495 |
| n2 seed 3 (pick, step 200000) | all | 200 | 146 | 43 | 11 | 0 | 0 | 72 (122) | 0.833 |
| n2 seed 3 (pick, step 200000) | below -15 | 8 | 8 | 0 | 0 | 0 | 0 | 67 (79) | 0.998 |
| n2 seed 3 (pick, step 200000) | -15 to +15 | 68 | 64 | 4 | 0 | 0 | 0 | 64 (89) | 0.949 |
| n2 seed 3 (pick, step 200000) | +15 to +45 | 68 | 57 | 8 | 3 | 0 | 0 | 75 (102) | 0.921 |
| n2 seed 3 (pick, step 200000) | above +45 | 56 | 17 | 31 | 8 | 0 | 0 | 96 (122) | 0.564 |

Solo tests (one duck held still), task success under the 80% rule:

| policy | duck B alone (A idle) | duck A alone (B idle) |
|---|---|---|
| n1 seed 1 (the warm start) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 1 (pick, step 1003520) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 2 (pick, step 801408) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 3 (pick, step 200000) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |

Paired, n2 (the 3 seeds averaged per start) minus n1 seed 1, same starts:

- all: cooperative success (80% rule) -2.2 (-6.9 to +2.6); seeds -4.5, -3.0, +1.0; no measurable difference. Centre rule -2.2 (-7.1 to +2.7); seeds -4.0, -2.0, -0.5; no measurable difference.
- below -15: cooperative success (80% rule) -8.3 (-32.2 to +15.6); seeds -12.5, -25.0, +12.5; no measurable difference. Centre rule +12.5 (-12.0 to +37.0); seeds +12.5, +12.5, +12.5; no measurable difference.
- -15 to +15: cooperative success (80% rule) -3.9 (-9.7 to +1.8); seeds -5.9, -4.4, -1.5; no measurable difference. Centre rule -4.4 (-10.2 to +1.4); seeds -5.9, -4.4, -2.9; no measurable difference.
- +15 to +45: cooperative success (80% rule) -5.9 (-14.9 to +3.1); seeds -8.8, -4.4, -4.4; no measurable difference. Centre rule -5.4 (-14.1 to +3.3); seeds -7.4, -5.9, -2.9; no measurable difference.
- above +45: cooperative success (80% rule) +5.4 (-5.1 to +15.9); seeds +3.6, +3.6, +8.9; no measurable difference. Centre rule +2.4 (-9.1 to +13.9); seeds +0.0, +3.6, +3.6; no measurable difference.
- turn above 15 (both signs): cooperative success (80% rule) -1.3 (-7.9 to +5.3); seeds -3.8, -2.3, +2.3; no measurable difference. Centre rule -1.0 (-7.8 to +5.8); seeds -3.0, -0.8, +0.8; no measurable difference.

### Test set: noisy, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_noisy_200.json`)

Cooperative success, 80% rule (the headline), by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 140/200 (70.0%, 63.3 to 75.9) | 8/9 (88.9%, 56.5 to 98.0) | 60/60 (100.0%, 94.0 to 100.0) | 60/70 (85.7%, 75.7 to 92.1) | 12/61 (19.7%, 11.6 to 31.3) | 80/140 (57.1%, 48.9 to 65.0) |
| n2 seed 1 (pick, step 1003520) | 134/200 (67.0%, 60.2 to 73.1) | 5/9 (55.6%, 26.7 to 81.1) | 58/60 (96.7%, 88.6 to 99.1) | 58/70 (82.9%, 72.4 to 89.9) | 13/61 (21.3%, 12.9 to 33.1) | 76/140 (54.3%, 46.0 to 62.3) |
| n2 seed 2 (pick, step 801408) | 138/200 (69.0%, 62.3 to 75.0) | 2/9 (22.2%, 6.3 to 54.7) | 57/60 (95.0%, 86.3 to 98.3) | 62/70 (88.6%, 79.0 to 94.1) | 17/61 (27.9%, 18.2 to 40.2) | 81/140 (57.9%, 49.6 to 65.7) |
| n2 seed 3 (pick, step 200000) | 151/200 (75.5%, 69.1 to 80.9) | 9/9 (100.0%, 70.1 to 100.0) | 59/60 (98.3%, 91.1 to 99.7) | 64/70 (91.4%, 82.5 to 96.0) | 19/61 (31.1%, 20.9 to 43.6) | 92/140 (65.7%, 57.5 to 73.1) |

Cooperative success, centre rule, by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 152/200 (76.0%, 69.6 to 81.4) | 8/9 (88.9%, 56.5 to 98.0) | 60/60 (100.0%, 94.0 to 100.0) | 64/70 (91.4%, 82.5 to 96.0) | 20/61 (32.8%, 22.3 to 45.3) | 92/140 (65.7%, 57.5 to 73.1) |
| n2 seed 1 (pick, step 1003520) | 147/200 (73.5%, 67.0 to 79.1) | 5/9 (55.6%, 26.7 to 81.1) | 58/60 (96.7%, 88.6 to 99.1) | 60/70 (85.7%, 75.7 to 92.1) | 24/61 (39.3%, 28.1 to 51.9) | 89/140 (63.6%, 55.3 to 71.1) |
| n2 seed 2 (pick, step 801408) | 159/200 (79.5%, 73.4 to 84.5) | 8/9 (88.9%, 56.5 to 98.0) | 57/60 (95.0%, 86.3 to 98.3) | 66/70 (94.3%, 86.2 to 97.8) | 28/61 (45.9%, 34.0 to 58.3) | 102/140 (72.9%, 65.0 to 79.5) |
| n2 seed 3 (pick, step 200000) | 158/200 (79.0%, 72.8 to 84.1) | 9/9 (100.0%, 70.1 to 100.0) | 60/60 (100.0%, 94.0 to 100.0) | 64/70 (91.4%, 82.5 to 96.0) | 25/61 (41.0%, 29.5 to 53.5) | 98/140 (70.0%, 62.0 to 77.0) |

| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | all | 200 | 140 | 50 | 9 | 1 | 0 | 71 (130) | 0.820 |
| n1 seed 1 (the warm start) | below -15 | 9 | 8 | 1 | 0 | 0 | 0 | 68 (88) | 0.868 |
| n1 seed 1 (the warm start) | -15 to +15 | 60 | 60 | 0 | 0 | 0 | 0 | 63 (76) | 1.000 |
| n1 seed 1 (the warm start) | +15 to +45 | 70 | 60 | 8 | 1 | 1 | 0 | 75 (114) | 0.889 |
| n1 seed 1 (the warm start) | above +45 | 61 | 12 | 41 | 8 | 0 | 0 | 98 (130) | 0.557 |
| n2 seed 1 (pick, step 1003520) | all | 200 | 134 | 56 | 7 | 3 | 0 | 71 (127) | 0.771 |
| n2 seed 1 (pick, step 1003520) | below -15 | 9 | 5 | 1 | 1 | 2 | 0 | 64 (70) | 0.603 |
| n2 seed 1 (pick, step 1003520) | -15 to +15 | 60 | 58 | 1 | 1 | 0 | 0 | 63 (111) | 0.973 |
| n2 seed 1 (pick, step 1003520) | +15 to +45 | 70 | 58 | 11 | 1 | 0 | 0 | 72 (122) | 0.845 |
| n2 seed 1 (pick, step 1003520) | above +45 | 61 | 13 | 43 | 4 | 1 | 0 | 99 (127) | 0.510 |
| n2 seed 2 (pick, step 801408) | all | 200 | 138 | 54 | 7 | 1 | 0 | 73 (129) | 0.803 |
| n2 seed 2 (pick, step 801408) | below -15 | 9 | 2 | 7 | 0 | 0 | 0 | 64 (64) | 0.496 |
| n2 seed 2 (pick, step 801408) | -15 to +15 | 60 | 57 | 2 | 1 | 0 | 0 | 64 (79) | 0.950 |
| n2 seed 2 (pick, step 801408) | +15 to +45 | 70 | 62 | 7 | 1 | 0 | 0 | 74 (95) | 0.914 |
| n2 seed 2 (pick, step 801408) | above +45 | 61 | 17 | 38 | 5 | 1 | 0 | 100 (129) | 0.577 |
| n2 seed 3 (pick, step 200000) | all | 200 | 151 | 36 | 12 | 1 | 0 | 73 (129) | 0.854 |
| n2 seed 3 (pick, step 200000) | below -15 | 9 | 9 | 0 | 0 | 0 | 0 | 69 (78) | 0.998 |
| n2 seed 3 (pick, step 200000) | -15 to +15 | 60 | 59 | 1 | 0 | 0 | 0 | 63 (73) | 0.989 |
| n2 seed 3 (pick, step 200000) | +15 to +45 | 70 | 64 | 3 | 3 | 0 | 0 | 76 (129) | 0.950 |
| n2 seed 3 (pick, step 200000) | above +45 | 61 | 19 | 32 | 9 | 1 | 0 | 98 (118) | 0.590 |

Solo tests (one duck held still), task success under the 80% rule:

| policy | duck B alone (A idle) | duck A alone (B idle) |
|---|---|---|
| n1 seed 1 (the warm start) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 1 (pick, step 1003520) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 2 (pick, step 801408) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 3 (pick, step 200000) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |

Paired, n2 (the 3 seeds averaged per start) minus n1 seed 1, same starts:

- all: cooperative success (80% rule) +0.5 (-4.0 to +5.0); seeds -3.0, -1.0, +5.5; no measurable difference. Centre rule +1.3 (-3.0 to +5.6); seeds -2.5, +3.5, +3.0; no measurable difference.
- below -15: cooperative success (80% rule) -29.6 (-49.8 to -9.4); seeds -33.3, -66.7, +11.1; no measurable difference. Centre rule -7.4 (-31.2 to +16.4); seeds -33.3, +0.0, +11.1; no measurable difference.
- -15 to +15: cooperative success (80% rule) -3.3 (-6.3 to -0.3); seeds -3.3, -5.0, -1.7; **measurable**. Centre rule -2.8 (-5.1 to -0.4); seeds -3.3, -5.0, +0.0; no measurable difference.
- +15 to +45: cooperative success (80% rule) +1.9 (-6.8 to +10.6); seeds -2.9, +2.9, +5.7; no measurable difference. Centre rule -1.0 (-8.2 to +6.3); seeds -5.7, +2.9, +0.0; no measurable difference.
- above +45: cooperative success (80% rule) +7.1 (-2.6 to +16.8); seeds +1.6, +8.2, +11.5; no measurable difference. Centre rule +9.3 (-1.1 to +19.7); seeds +6.6, +13.1, +8.2; no measurable difference.
- turn above 15 (both signs): cooperative success (80% rule) +2.1 (-4.2 to +8.5); seeds -2.9, +0.7, +8.6; no measurable difference. Centre rule +3.1 (-2.9 to +9.1); seeds -2.1, +7.1, +4.3; no measurable difference.

### Test set: L1, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L1_200.json`)

Cooperative success, 80% rule (the headline), by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 146/200 (73.0%, 66.5 to 78.7) | 8/8 (100.0%, 67.6 to 100.0) | 65/68 (95.6%, 87.8 to 98.5) | 60/68 (88.2%, 78.5 to 93.9) | 13/56 (23.2%, 14.1 to 35.8) | 81/132 (61.4%, 52.8 to 69.2) |
| n2 seed 1 (pick, step 1003520) | 149/200 (74.5%, 68.0 to 80.0) | 7/8 (87.5%, 52.9 to 97.8) | 60/68 (88.2%, 78.5 to 93.9) | 63/68 (92.6%, 83.9 to 96.8) | 19/56 (33.9%, 22.9 to 47.0) | 89/132 (67.4%, 59.0 to 74.8) |
| n2 seed 2 (pick, step 801408) | 140/200 (70.0%, 63.3 to 75.9) | 6/8 (75.0%, 40.9 to 92.9) | 61/68 (89.7%, 80.2 to 94.9) | 59/68 (86.8%, 76.7 to 92.9) | 14/56 (25.0%, 15.5 to 37.7) | 79/132 (59.8%, 51.3 to 67.8) |
| n2 seed 3 (pick, step 200000) | 144/200 (72.0%, 65.4 to 77.8) | 6/8 (75.0%, 40.9 to 92.9) | 65/68 (95.6%, 87.8 to 98.5) | 57/68 (83.8%, 73.3 to 90.7) | 16/56 (28.6%, 18.4 to 41.5) | 79/132 (59.8%, 51.3 to 67.8) |

Cooperative success, centre rule, by turn angle:

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 155/200 (77.5%, 71.2 to 82.7) | 8/8 (100.0%, 67.6 to 100.0) | 65/68 (95.6%, 87.8 to 98.5) | 64/68 (94.1%, 85.8 to 97.7) | 18/56 (32.1%, 21.4 to 45.2) | 90/132 (68.2%, 59.8 to 75.5) |
| n2 seed 1 (pick, step 1003520) | 160/200 (80.0%, 73.9 to 85.0) | 7/8 (87.5%, 52.9 to 97.8) | 64/68 (94.1%, 85.8 to 97.7) | 64/68 (94.1%, 85.8 to 97.7) | 25/56 (44.6%, 32.4 to 57.6) | 96/132 (72.7%, 64.6 to 79.6) |
| n2 seed 2 (pick, step 801408) | 153/200 (76.5%, 70.2 to 81.8) | 8/8 (100.0%, 67.6 to 100.0) | 62/68 (91.2%, 82.1 to 95.9) | 63/68 (92.6%, 83.9 to 96.8) | 20/56 (35.7%, 24.5 to 48.8) | 91/132 (68.9%, 60.6 to 76.2) |
| n2 seed 3 (pick, step 200000) | 151/200 (75.5%, 69.1 to 80.9) | 6/8 (75.0%, 40.9 to 92.9) | 66/68 (97.1%, 89.9 to 99.2) | 60/68 (88.2%, 78.5 to 93.9) | 19/56 (33.9%, 22.9 to 47.0) | 85/132 (64.4%, 55.9 to 72.0) |

| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | all | 200 | 146 | 47 | 7 | 0 | 0 | 72 (124) | 0.828 |
| n1 seed 1 (the warm start) | below -15 | 8 | 8 | 0 | 0 | 0 | 0 | 66 (75) | 0.967 |
| n1 seed 1 (the warm start) | -15 to +15 | 68 | 65 | 2 | 1 | 0 | 0 | 64 (80) | 0.957 |
| n1 seed 1 (the warm start) | +15 to +45 | 68 | 60 | 7 | 1 | 0 | 0 | 76 (121) | 0.909 |
| n1 seed 1 (the warm start) | above +45 | 56 | 13 | 38 | 5 | 0 | 0 | 100 (124) | 0.553 |
| n2 seed 1 (pick, step 1003520) | all | 200 | 149 | 44 | 3 | 4 | 0 | 73 (127) | 0.794 |
| n2 seed 1 (pick, step 1003520) | below -15 | 8 | 7 | 1 | 0 | 0 | 0 | 66 (72) | 0.879 |
| n2 seed 1 (pick, step 1003520) | -15 to +15 | 68 | 60 | 4 | 0 | 4 | 0 | 64 (93) | 0.920 |
| n2 seed 1 (pick, step 1003520) | +15 to +45 | 68 | 63 | 5 | 0 | 0 | 0 | 76 (127) | 0.893 |
| n2 seed 1 (pick, step 1003520) | above +45 | 56 | 19 | 34 | 3 | 0 | 0 | 91 (119) | 0.508 |
| n2 seed 2 (pick, step 801408) | all | 200 | 140 | 45 | 15 | 0 | 0 | 73 (125) | 0.787 |
| n2 seed 2 (pick, step 801408) | below -15 | 8 | 6 | 2 | 0 | 0 | 0 | 68 (70) | 0.804 |
| n2 seed 2 (pick, step 801408) | -15 to +15 | 68 | 61 | 5 | 2 | 0 | 0 | 63 (82) | 0.908 |
| n2 seed 2 (pick, step 801408) | +15 to +45 | 68 | 59 | 7 | 2 | 0 | 0 | 76 (116) | 0.906 |
| n2 seed 2 (pick, step 801408) | above +45 | 56 | 14 | 31 | 11 | 0 | 0 | 99 (125) | 0.493 |
| n2 seed 3 (pick, step 200000) | all | 200 | 144 | 42 | 12 | 2 | 0 | 72 (126) | 0.809 |
| n2 seed 3 (pick, step 200000) | below -15 | 8 | 6 | 1 | 1 | 0 | 0 | 66 (70) | 0.821 |
| n2 seed 3 (pick, step 200000) | -15 to +15 | 68 | 65 | 2 | 0 | 1 | 0 | 64 (75) | 0.965 |
| n2 seed 3 (pick, step 200000) | +15 to +45 | 68 | 57 | 8 | 2 | 1 | 0 | 74 (101) | 0.876 |
| n2 seed 3 (pick, step 200000) | above +45 | 56 | 16 | 31 | 9 | 0 | 0 | 98 (126) | 0.537 |

Solo tests (one duck held still), task success under the 80% rule:

| policy | duck B alone (A idle) | duck A alone (B idle) |
|---|---|---|
| n1 seed 1 (the warm start) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 1 (pick, step 1003520) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 2 (pick, step 801408) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |
| n2 seed 3 (pick, step 200000) | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) |

Paired, n2 (the 3 seeds averaged per start) minus n1 seed 1, same starts:

- all: cooperative success (80% rule) -0.8 (-5.0 to +3.4); seeds +1.5, -3.0, -1.0; no measurable difference. Centre rule -0.2 (-4.6 to +4.2); seeds +2.5, -1.0, -2.0; no measurable difference.
- below -15: cooperative success (80% rule) -20.8 (-38.0 to -3.6); seeds -12.5, -25.0, -25.0; **measurable**. Centre rule -12.5 (-24.5 to -0.5); seeds -12.5, +0.0, -25.0; no measurable difference.
- -15 to +15: cooperative success (80% rule) -4.4 (-8.3 to -0.6); seeds -7.4, -5.9, +0.0; no measurable difference. Centre rule -1.5 (-4.4 to +1.4); seeds -1.5, -4.4, +1.5; no measurable difference.
- +15 to +45: cooperative success (80% rule) -0.5 (-8.3 to +7.3); seeds +4.4, -1.5, -4.4; no measurable difference. Centre rule -2.5 (-9.1 to +4.2); seeds +0.0, -1.5, -5.9; no measurable difference.
- above +45: cooperative success (80% rule) +6.0 (-4.2 to +16.1); seeds +10.7, +1.8, +5.4; no measurable difference. Centre rule +6.0 (-7.0 to +18.9); seeds +12.5, +3.6, +1.8; no measurable difference.
- turn above 15 (both signs): cooperative success (80% rule) +1.0 (-5.0 to +7.1); seeds +6.1, -1.5, -1.5; no measurable difference. Centre rule +0.5 (-6.0 to +7.0); seeds +4.5, +0.8, -3.8; no measurable difference.

### The four test sets pooled (800 episodes; counts only, since the sets share box poses)

| policy | all | below -15 | -15 to +15 | +15 to +45 | above +45 | turn above 15 (both signs) |
|---|---|---|---|---|---|---|
| n1 seed 1 (the warm start) | 577/800 (72.1%) | 31/33 (93.9%) | 258/264 (97.7%) | 238/274 (86.9%) | 50/229 (21.8%) | 319/536 (59.5%) |
| n2 seed 1 (pick, step 1003520) | 573/800 (71.6%) | 25/33 (75.8%) | 247/264 (93.6%) | 239/274 (87.2%) | 62/229 (27.1%) | 326/536 (60.8%) |
| n2 seed 2 (pick, step 801408) | 567/800 (70.9%) | 20/33 (60.6%) | 247/264 (93.6%) | 239/274 (87.2%) | 61/229 (26.6%) | 320/536 (59.7%) |
| n2 seed 3 (pick, step 200000) | 592/800 (74.0%) | 30/33 (90.9%) | 254/264 (96.2%) | 243/274 (88.7%) | 65/229 (28.4%) | 338/536 (63.1%) |

## Decision rule (check set, from PLAN.md)

- (1) Cooperative success on starts with a turn above 15 degrees (both signs pooled) measurably above n1 seed 1's: **no** (-5.0 (-10.6 to +0.7); seeds -5.2, -0.7, -9.0; no measurable difference).
- (2) Cooperative success over all starts not measurably worse: **no** (-4.3 (-8.3 to -0.3); seeds -4.0, -0.5, -8.5; **measurable**).
- (3) Every pick's solo tests under 10% task success: **yes** (n2 seed 1 (pick, step 1003520): A idle 0.0%, B idle 0.0%; n2 seed 2 (pick, step 801408): A idle 0.0%, B idle 0.0%; n2 seed 3 (pick, step 200000): A idle 0.0%, B idle 0.0%).
- **n2 works: no.**

## Push by position during turns (long-turn replays with the per-step push log)

The outer duck's share of the contact force in turning steps (50% = both push equally); the full tables are in `push_by_position_n1_s1.md` and `push_by_position_n2_s2.md`.

| policy | episodes | all replayed | successes | failures |
|---|---|---|---|---|
| n1 seed 1 (the warm start) | 60 | 53.8% (51.8 to 55.7) | 52.4% (50.8 to 54.1) | 55.1% (51.5 to 58.6) |
| n2 seed 2 (pick, step 801408) | 60 | 53.2% (52.1 to 54.4) | 52.6% (51.2 to 54.1) | 53.8% (52.0 to 55.6) |

## Clips

- `long_turn_success_start004.gif`: long turn success, start 4, turn 58.8 degrees, ended success in 102 steps, final overlap 0.92
- `long_turn_failure_start009.gif`: long turn failure, start 9, turn 50.8 degrees, ended fall in 121 steps, final overlap 0.00
- `straight_push_start097.gif`: straight push, start 97, turn -0.0 degrees, ended success in 62 steps, final overlap 1.00
