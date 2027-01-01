# box_tip_probe report

Made by `scripts/rl/box_tip_probe.py report --tag main` on 2027-01-01.

## 1. `box_tipped` in the two z1 runs (the pod's per-episode files)

### Episodes that ended `box_tipped`, per N and set (200 starts per set)

| N | new box: mass | checks | clean | L2 | clean and L2 | old box: clean | L2 | clean and L2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.45 kg | 0/200 | 0/200 | 0/200 | 0/400 | 0/200 | 0/200 | 0/400 |
| 2 | 0.60 kg | 1/200 | 0/200 | 0/200 | 0/400 | 0/200 | 0/200 | 0/400 |
| 3 | 0.90 kg | 107/200 | 114/200 | 100/200 | 214/400 | 26/200 | 27/200 | 53/400 |
| 4 | 1.20 kg | 117/200 | 122/200 | 114/200 | 236/400 | 6/200 | 7/200 | 13/400 |
| 5 | 1.50 kg | 121/200 | 109/200 | 116/200 | 225/400 | 0/200 | 0/200 | 0/400 |

### By turn needed (`box_tipped` of episodes in the bin)

| N | box | set | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|---|---|
| 3 | new | clean | 1/8 (12%) | 46/71 (65%) | 52/66 (79%) | 15/55 (27%) |
| 3 | new | L2 | 4/8 (50%) | 39/71 (55%) | 39/66 (59%) | 18/55 (33%) |
| 3 | new | clean and L2 | 5/16 (31%) | 85/142 (60%) | 91/132 (69%) | 33/110 (30%) |
| 3 | old | clean and L2 | 0/16 (0%) | 23/138 (17%) | 27/134 (20%) | 3/112 (3%) |
| 4 | new | clean | 4/8 (50%) | 44/71 (62%) | 60/66 (91%) | 14/55 (25%) |
| 4 | new | L2 | 2/8 (25%) | 44/71 (62%) | 53/66 (80%) | 15/55 (27%) |
| 4 | new | clean and L2 | 6/16 (38%) | 88/142 (62%) | 113/132 (86%) | 29/110 (26%) |
| 4 | old | clean and L2 | 0/14 (0%) | 3/134 (2%) | 10/135 (7%) | 0/117 (0%) |
| 5 | new | clean | 1/8 (12%) | 36/71 (51%) | 55/66 (83%) | 17/55 (31%) |
| 5 | new | L2 | 3/8 (38%) | 47/71 (66%) | 49/67 (73%) | 17/54 (31%) |
| 5 | new | clean and L2 | 4/16 (25%) | 83/142 (58%) | 104/133 (78%) | 34/109 (31%) |
| 5 | old | clean and L2 | 0/16 (0%) | 0/138 (0%) | 0/134 (0%) | 0/112 (0%) |

### The env step at which the episode ended `box_tipped` (clean and L2 pooled)

| N | box | tipped | earliest | 10% by | 25% by | median | 75% by | 90% by | latest | step limit |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | new | 214 | 18 | 29 | 35 | 45 | 65 | 78 | 280 | 365 |
| 3 | old | 53 | 33 | 52 | 67 | 81 | 96 | 106 | 117 | 117 |
| 4 | new | 236 | 19 | 32 | 37 | 46 | 67 | 92 | 376 | 403 |
| 4 | old | 13 | 51 | 61 | 86 | 95 | 115 | 128 | 131 | 135 |
| 5 | new | 225 | 18 | 31 | 38 | 43 | 57 | 75 | 152 | 617 |

### The same starts on the old and the new box (starts both runs hold, by id)

| N | set | shared starts | tipped on both | on the new box only | on the old box only | on neither |
|---|---|---|---|---|---|---|
| 3 | checks | 200 | 19 | 88 | 7 | 86 |
| 3 | clean | 197 | 21 | 90 | 4 | 82 |
| 3 | L2 | 197 | 13 | 86 | 12 | 86 |
| 4 | checks | 181 | 7 | 100 | 1 | 73 |
| 4 | clean | 186 | 5 | 108 | 0 | 73 |
| 4 | L2 | 186 | 5 | 102 | 2 | 77 |
| 5 | checks | 200 | 0 | 121 | 0 | 79 |
| 5 | clean | 197 | 0 | 107 | 0 | 90 |
| 5 | L2 | 197 | 0 | 113 | 0 | 84 |

### One duck held still (new boxes, check set, 200 starts each): task success, `box_tipped`, falls

| N | all ducks active | duck A held | duck B held | duck C held | duck D held | duck E held |
|---|---|---|---|---|---|---|
| 2 | 136 / 1 / 12 | 0 / 0 / 0 | 0 / 0 / 0 |  |  |  |
| 3 | 15 / 107 / 34 | 38 / 1 / 42 | 97 / 0 / 16 | 106 / 0 / 26 |  |  |
| 4 | 6 / 117 / 33 | 6 / 48 / 59 | 22 / 34 / 65 | 35 / 26 / 67 | 32 / 30 / 84 |  |
| 5 | 2 / 121 / 55 | 2 / 48 / 96 | 13 / 50 / 83 | 23 / 53 / 63 | 17 / 67 / 84 | 2 / 49 / 109 |

## 2. The replays on this machine

### One row per replay

| batch | start | ended | step | built mass | max tilt | tilt first over 5 / 15 / 30 degrees at (s) | lean at the end: forward, left | highest box centre (m) | time tilted over 5 / 15 degrees | box speed (mm per step) | closest two neighbours (m) | strongest contact per duck: hips / feet / no contact | control steps with a duck part on the box's bottom face (per duck) | ducks fallen | same as the pod's z1 record |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n2__clean__policy__all__config | 2 | success | 64 | 0.60 kg | 5.7 | 2.5 / none / none | +3.6, -0.0 | 0.050 | 4% / 0% | 12.5 | 0.14 | 76% / 13% / 11% | 0, 0 of 640 | none | no (pod: success at 65) |
| n2__clean__policy__all__config | 5 | timeout | 130 | 0.60 kg | 5.9 | 6.7 / none / none | +0.1, +0.0 | 0.050 | 1% / 0% | 7.4 | 0.12 | 59% / 8% / 33% | 3, 0 of 1300 | none | yes |
| n2__clean__policy__all__config | 6 | success | 61 | 0.60 kg | 5.8 | 2.7 / none / none | +2.9, +0.0 | 0.050 | 1% / 0% | 12.0 | 0.14 | 76% / 12% / 12% | 0, 0 of 610 | none | no (pod: success at 62) |
| n3__clean__openloop0.20__all__config | 1 | timeout | 365 | 0.90 kg | 6.1 | 68.6 / none / none | +1.2, -0.0 | 0.050 | 0% / 0% | 9.5 | 0.13 | 71% / 10% / 19% | 0, 0, 0 of 3650 | none | n/a |
| n3__clean__openloop0.20__all__config | 2 | timeout | 365 | 0.90 kg | 21.4 | 43.7 / 59.5 / none | +10.7, +0.0 | 0.060 | 22% / 12% | 10.2 | 0.12 | 70% / 16% / 14% | 91, 201, 164 of 3650 | none | n/a |
| n3__clean__openloop0.20__all__config | 5 | timeout | 365 | 0.90 kg | 4.3 | none / none / none | +2.2, -0.0 | 0.049 | 0% / 0% | 11.3 | 0.12 | 73% / 16% / 12% | 0, 0, 0 of 3650 | none | n/a |
| n3__clean__openloop0.20__all__config | 6 | timeout | 365 | 0.90 kg | 21.0 | 41.3 / 55.8 / none | +14.0, +0.0 | 0.060 | 26% / 15% | 9.6 | 0.12 | 67% / 18% / 16% | 110, 286, 280 of 3650 | none | n/a |
| n3__clean__policy__all__0.60kg | 1 | box_tipped | 61 | 0.60 kg | 31.1 | 4.9 / 8.3 / 12.1 | +30.8, -0.0 | 0.064 | 51% / 32% | 9.3 | 0.10 | 55% / 8% / 35% | 36, 1, 19 of 610 | none | n/a |
| n3__clean__policy__all__0.60kg | 2 | fall | 20 | 0.60 kg | 7.3 | 3.2 / none / none | +1.4, -0.0 | 0.051 | 7% / 0% | 11.9 | 0.09 | 56% / 9% / 30% | 3, 1, 1 of 200 | C | n/a |
| n3__clean__policy__all__0.60kg | 5 | fall | 37 | 0.60 kg | 11.7 | 2.1 / none / none | +0.5, +0.1 | 0.054 | 46% / 0% | 11.4 | 0.10 | 56% / 9% / 32% | 3, 22, 17 of 370 | A | n/a |
| n3__clean__policy__all__0.60kg | 6 | box_tipped | 31 | 0.60 kg | 31.3 | 2.5 / 5.4 / 6.2 | +31.3, -0.0 | 0.064 | 42% / 10% | 10.3 | 0.07 | 57% / 10% / 31% | 9, 30, 0 of 310 | none | n/a |
| n3__clean__policy__all__1.20kg | 1 | fall | 93 | 1.20 kg | 5.5 | 3.4 / none / none | +1.4, +0.0 | 0.050 | 0% / 0% | 4.3 | 0.07 | 63% / 12% / 25% | 0, 0, 0 of 930 | C | n/a |
| n3__clean__policy__all__1.20kg | 2 | fall | 103 | 1.20 kg | 6.5 | 3.5 / none / none | +0.1, -0.0 | 0.050 | 2% / 0% | 2.9 | 0.04 | 46% / 10% / 40% | 0, 0, 2 of 1030 | A | n/a |
| n3__clean__policy__all__1.20kg | 5 | fall | 295 | 1.20 kg | 4.8 | none / none / none | +0.1, +0.0 | 0.049 | 0% / 0% | 2.4 | 0.00 | 48% / 13% / 38% | 0, 0, 0 of 2950 | C | n/a |
| n3__clean__policy__all__1.20kg | 6 | fall | 63 | 1.20 kg | 7.9 | 5.8 / none / none | +0.8, +0.0 | 0.051 | 9% / 0% | 4.3 | 0.08 | 64% / 12% / 23% | 0, 0, 0 of 630 | C | n/a |
| n3__clean__policy__all__config | 1 | fall | 36 | 0.90 kg | 7.0 | 3.8 / none / none | +1.1, +0.1 | 0.051 | 3% / 0% | 7.6 | 0.08 | 56% / 11% / 31% | 0, 0, 3 of 360 | A | no (pod: box_tipped at 52) |
| n3__clean__policy__all__config | 2 | box_tipped | 83 | 0.90 kg | 31.0 | 2.6 / 13.0 / 16.2 | +30.2, -0.0 | 0.064 | 75% / 22% | 5.8 | 0.08 | 61% / 10% / 29% | 38, 12, 56 of 830 | none | no (pod: box_tipped at 73) |
| n3__clean__policy__all__config | 5 | fall | 81 | 0.90 kg | 21.1 | 2.8 / 10.9 / none | +10.5, +0.0 | 0.060 | 79% / 9% | 5.5 | 0.00 | 51% / 16% / 31% | 91, 71, 145 of 810 | A | no (pod: box_tipped at 56) |
| n3__clean__policy__all__config | 6 | box_tipped | 39 | 0.90 kg | 31.0 | 2.4 / 4.7 / 7.7 | +30.9, -0.0 | 0.064 | 64% / 40% | 5.9 | 0.08 | 59% / 10% / 30% | 12, 58, 2 of 390 | none | no (pod: box_tipped at 57) |
| n3__clean__policy__all__config | 12 | fall | 83 | 0.90 kg | 25.9 | 9.1 / 13.6 / none | +16.3, +0.0 | 0.062 | 42% / 17% | 6.9 | 0.08 | 63% / 10% / 27% | 39, 28, 18 of 830 | C | no (pod: success at 96) |
| n3__clean__policy__all__config | 47 | fall | 51 | 0.90 kg | 7.3 | 3.3 / none / none | -0.0, -0.0 | 0.051 | 11% / 0% | 6.2 | 0.05 | 51% / 11% / 31% | 2, 0, 2 of 510 | A | no (pod: success at 130) |
| n3__clean__scripted_toward__all__config | 1 | success | 50 | 0.90 kg | 5.1 | 9.3 / none / none | +3.5, +0.0 | 0.049 | 1% / 0% | 10.9 | 0.17 | 72% / 13% / 15% | 0, 0, 0 of 500 | none | n/a |
| n3__clean__scripted_toward__all__config | 2 | timeout | 365 | 0.90 kg | 7.4 | 14.4 / none / none | +1.1, -0.0 | 0.051 | 2% / 0% | 11.8 | 0.14 | 73% / 12% / 15% | 0, 0, 0 of 3650 | none | n/a |
| n3__clean__scripted_toward__all__config | 5 | fall | 115 | 0.90 kg | 5.9 | 1.8 / none / none | +0.0, +0.0 | 0.050 | 1% / 0% | 3.0 | 0.00 | 40% / 10% / 51% | 0, 0, 0 of 1150 | B | n/a |
| n3__clean__scripted_toward__all__config | 6 | timeout | 365 | 0.90 kg | 4.8 | none / none / none | -0.1, -0.1 | 0.049 | 0% / 0% | 10.1 | 0.12 | 64% / 10% / 26% | 0, 0, 0 of 3650 | none | n/a |

### Contacts and forces by how far the box is tilted (control steps of a batch pooled)

Per control step: how many ducks touch the box, how many have a contact at or under the lifted rear bottom edge (`low`), the ducks' summed forward and upward force on the box at the end of the control step, and the box's speed.

| batch | tilt band (degrees) | control steps | ducks touching | ducks with a low contact | forward force (N) | upward force (N) | box speed (m/s) |
|---|---|---|---|---|---|---|---|
| n2__clean__policy__all__config | 0 to 3 | 1943 | 1.45 | 0.00 | 3.6 | -0.8 | 0.043 |
| n2__clean__policy__all__config | 3 to 8 | 607 | 1.87 | 0.01 | 5.3 | -1.4 | 0.069 |
| n3__clean__openloop0.20__all__config | 0 to 3 | 10551 | 2.53 | 0.00 | 6.9 | -1.7 | 0.054 |
| n3__clean__openloop0.20__all__config | 3 to 8 | 2475 | 2.83 | 0.04 | 7.9 | -1.7 | 0.061 |
| n3__clean__openloop0.20__all__config | 8 to 15 | 576 | 2.35 | 1.54 | 3.4 | +0.9 | 0.014 |
| n3__clean__openloop0.20__all__config | 15 to 25 | 998 | 2.15 | 1.15 | 3.8 | -0.2 | 0.014 |
| n3__clean__policy__all__0.60kg | 0 to 3 | 550 | 1.94 | 0.00 | 4.6 | -1.5 | 0.057 |
| n3__clean__policy__all__0.60kg | 3 to 8 | 547 | 2.15 | 0.20 | 5.5 | -2.2 | 0.060 |
| n3__clean__policy__all__0.60kg | 8 to 15 | 164 | 2.15 | 0.50 | 5.2 | -2.2 | 0.043 |
| n3__clean__policy__all__0.60kg | 15 to 25 | 100 | 1.78 | 0.53 | 3.8 | -1.6 | 0.030 |
| n3__clean__policy__all__0.60kg | 25 to 90 | 129 | 1.81 | 0.35 | 3.5 | -2.3 | 0.024 |
| n3__clean__policy__all__1.20kg | 0 to 3 | 5020 | 1.92 | 0.00 | 5.8 | -0.7 | 0.014 |
| n3__clean__policy__all__1.20kg | 3 to 8 | 520 | 2.37 | 0.04 | 7.7 | -0.7 | 0.024 |
| n3__clean__policy__all__config | 0 to 3 | 1383 | 2.09 | 0.00 | 5.8 | -1.3 | 0.036 |
| n3__clean__policy__all__config | 3 to 8 | 1124 | 2.24 | 0.25 | 6.6 | -1.3 | 0.035 |
| n3__clean__policy__all__config | 8 to 15 | 676 | 2.08 | 0.90 | 5.5 | -0.9 | 0.026 |
| n3__clean__policy__all__config | 15 to 25 | 410 | 1.94 | 0.73 | 4.5 | -1.3 | 0.018 |
| n3__clean__policy__all__config | 25 to 90 | 137 | 2.07 | 0.72 | 4.6 | -2.1 | 0.017 |
| n3__clean__scripted_toward__all__config | 0 to 3 | 7706 | 2.20 | 0.00 | 5.1 | -1.2 | 0.047 |
| n3__clean__scripted_toward__all__config | 3 to 8 | 1244 | 2.77 | 0.02 | 7.4 | -1.7 | 0.064 |

### What each controller asked for over the same steps

For each start, the env steps from 1 to the step at which the learned policy's replay ended; mean commands per duck (A, B, C).

| N | start | controller | steps | forward command (m/s) | turn command, signed mean (rad/s, + = counter-clockwise) | stand-still share | box speed (mm per step) | max tilt |
|---|---|---|---|---|---|---|---|---|
| 2 | 2 | policy | 64 | 0.30, 0.30 | +0.78, +0.08 | 0%, 0% | 12.5 | 5.7 |
| 2 | 5 | policy | 130 | 0.21, 0.30 | +0.01, -0.41 | 29%, 0% | 7.4 | 5.9 |
| 2 | 6 | policy | 61 | 0.30, 0.30 | +0.93, +0.18 | 0%, 0% | 12.0 | 5.8 |
| 3 | 1 | openloop 0.20 | 36 | 0.20, 0.20, 0.20 | +0.00, +0.00, +0.00 | 0%, 0%, 0% | 10.0 | 4.1 |
| 3 | 1 | policy | 36 | 0.30, 0.30, 0.30 | +1.50, +0.98, -1.46 | 0%, 0%, 0% | 7.6 | 7.0 |
| 3 | 1 | scripted_toward | 36 | 0.30, 0.30, 0.30 | +0.74, +0.74, +0.74 | 0%, 0%, 0% | 11.0 | 4.2 |
| 3 | 2 | openloop 0.20 | 83 | 0.20, 0.20, 0.20 | +0.00, +0.00, +0.00 | 0%, 0%, 0% | 11.7 | 4.2 |
| 3 | 2 | policy | 83 | 0.30, 0.30, 0.30 | +1.24, +1.23, -1.50 | 0%, 0%, 0% | 5.8 | 31.0 |
| 3 | 2 | scripted_toward | 83 | 0.30, 0.30, 0.30 | +0.30, +0.30, +0.30 | 0%, 0%, 0% | 11.5 | 7.4 |
| 3 | 5 | openloop 0.20 | 81 | 0.20, 0.20, 0.20 | +0.00, +0.00, +0.00 | 0%, 0%, 0% | 11.4 | 4.2 |
| 3 | 5 | policy | 81 | 0.29, 0.23, 0.30 | +0.42, -1.00, -1.50 | 5%, 25%, 0% | 5.5 | 21.1 |
| 3 | 5 | scripted_toward | 81 | 0.30, 0.30, 0.30 | -1.50, -1.50, -1.50 | 0%, 0%, 0% | 3.8 | 5.9 |
| 3 | 6 | openloop 0.20 | 39 | 0.20, 0.20, 0.20 | +0.00, +0.00, +0.00 | 0%, 0%, 0% | 11.1 | 3.8 |
| 3 | 6 | policy | 39 | 0.30, 0.30, 0.30 | +1.29, +1.37, -1.50 | 0%, 0%, 0% | 5.9 | 31.0 |
| 3 | 6 | scripted_toward | 39 | 0.30, 0.30, 0.30 | -0.19, -0.19, -0.19 | 0%, 0%, 0% | 12.1 | 4.8 |
| 3 | 12 | policy | 83 | 0.30, 0.30, 0.30 | +1.50, +1.23, -1.46 | 0%, 0%, 0% | 6.9 | 25.9 |
| 3 | 47 | policy | 51 | 0.30, 0.30, 0.30 | +1.40, +0.68, -1.16 | 0%, 0%, 0% | 6.2 | 7.3 |

## 3. The pod's push logs before a tip

| N | replays | ended box_tipped | forward command, first 30 steps (m/s, per duck) | stand-still share, first 30 steps | box speed, first 10 steps (mm per step) | box speed, last 10 steps before the tip | slower before the tip | distance between the two end ducks along the box: first step, last step (m) |
|---|---|---|---|---|---|---|---|---|
| 2 | 60 | 0 | 0.30, 0.28 | 2%, 6% | 7.7 | n/a | n/a | n/a |
| 3 | 60 | 18 | 0.30, 0.30, 0.30 | 0%, 0%, 0% | 7.6 | 3.3 | 18 of 18 | 0.37, 0.25 |
| 4 | 60 | 14 | 0.30, 0.30, 0.30, 0.30 | 0%, 0%, 0%, 0% | 7.6 | 3.0 | 14 of 14 | 0.61, 0.36 |
| 5 | 60 | 20 | 0.30, 0.30, 0.30, 0.30, 0.30 | 0%, 0%, 0%, 0%, 1% | 7.3 | 2.7 | 19 of 20 | 0.77, 0.46 |
