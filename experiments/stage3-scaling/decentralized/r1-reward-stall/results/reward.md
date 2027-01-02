# r1 results: reward by ending, and stopping against pushing on

Made by `scripts/rl/r1_reward_stall.py report` from the g1 pod evaluations at 3 ducks (200 check starts per policy, 14 cm deep box). Reward terms are rebuilt from each episode's per-step record; `check` compares them with the simulator's own terms (results/check.json).

## 1. Whole episodes: mean return by ending, term by term

**n1 seed 1**

| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |
|---|---|---|---|---|---|---|---|---|---|---|
| team stall | 49 | 444 | +3.34 | +0.14 | +2.07 | -3.00 | +0.00 | +0.00 | +0.00 | **+2.55** |
| fall | 78 | 85 | +3.06 | +0.13 | +1.80 | -0.57 | -10.00 | +0.00 | +0.00 | **-5.57** |
| success | 56 | 100 | +5.83 | +0.26 | +7.22 | -0.68 | +0.00 | +0.00 | +10.00 | **+22.63** |
| other | 17 | 441 | +3.71 | -0.58 | +1.73 | -2.98 | +0.00 | -1.18 | +0.00 | **+0.70** |

**l1 seed 1**

| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |
|---|---|---|---|---|---|---|---|---|---|---|
| team stall | 63 | 444 | +4.28 | +0.04 | +2.88 | -3.00 | +0.00 | +0.00 | +0.00 | **+4.21** |
| fall | 63 | 103 | +3.96 | +0.00 | +2.27 | -0.69 | -10.00 | +0.00 | +0.00 | **-4.47** |
| success | 71 | 95 | +5.82 | +0.21 | +7.36 | -0.64 | +0.00 | +0.00 | +10.00 | **+22.75** |
| other | 3 | 444 | +5.00 | +0.13 | +4.13 | -3.00 | +0.00 | +0.00 | +0.00 | **+6.27** |

**l1 seed 2**

| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |
|---|---|---|---|---|---|---|---|---|---|---|
| team stall | 60 | 444 | +3.91 | -0.01 | +2.88 | -3.00 | +0.00 | +0.00 | +0.00 | **+3.78** |
| fall | 74 | 101 | +3.98 | +0.01 | +2.05 | -0.69 | -10.00 | +0.00 | +0.00 | **-4.65** |
| success | 58 | 103 | +6.07 | +0.25 | +7.35 | -0.70 | +0.00 | +0.00 | +10.00 | **+22.97** |
| other | 8 | 444 | +4.08 | -0.05 | +2.35 | -3.00 | +0.00 | +0.00 | +0.00 | **+3.37** |

**g1 seed 1**

| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |
|---|---|---|---|---|---|---|---|---|---|---|
| team stall | 68 | 444 | +3.92 | +0.05 | +1.67 | -3.00 | +0.00 | +0.00 | +0.00 | **+2.64** |
| fall | 60 | 100 | +3.97 | -0.01 | +2.25 | -0.68 | -10.00 | +0.00 | +0.00 | **-4.47** |
| success | 53 | 85 | +6.22 | +0.15 | +7.51 | -0.57 | +0.00 | +0.00 | +10.00 | **+23.32** |
| other | 19 | 442 | +4.13 | -0.36 | +2.32 | -2.99 | +0.00 | -0.53 | +0.00 | **+2.57** |

**g1 seed 2**

| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |
|---|---|---|---|---|---|---|---|---|---|---|
| team stall | 52 | 444 | +3.84 | +0.06 | +2.64 | -3.00 | +0.00 | +0.00 | +0.00 | **+3.54** |
| fall | 90 | 113 | +3.43 | +0.09 | +1.77 | -0.76 | -10.00 | +0.00 | +0.00 | **-5.47** |
| success | 52 | 101 | +5.86 | +0.27 | +7.30 | -0.68 | +0.00 | +0.00 | +10.00 | **+22.74** |
| other | 6 | 444 | +2.86 | +0.08 | +1.42 | -3.00 | +0.00 | +0.00 | +0.00 | **+1.36** |

## 2. Where the box is when a team stalls

At the step the standing still begins. Quartiles: lower, median, upper.

| policy | team stalls | still standing at the end | step the stall begins | distance to the target centre (cm) | share of the box in the target | angle error (degrees) | stalls with at least 50% in the target | with at least 80% | box speed over the 10 steps before (mm per step) |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 49 | 49 | 111, 141, 184 | 19.6, 28.3, 47.1 | 0.07, 0.20, 0.43 | 4.0, 11.2, 18.1 | 9 | 0 | 1.1, 1.7, 2.2 |
| l1 seed 1 | 63 | 62 | 106, 130, 182 | 16.5, 24.1, 34.1 | 0.16, 0.36, 0.56 | 8.4, 17.3, 30.7 | 19 | 0 | 1.2, 1.9, 2.6 |
| l1 seed 2 | 60 | 60 | 107, 136, 160 | 17.5, 25.7, 33.6 | 0.21, 0.41, 0.53 | 11.2, 19.5, 32.3 | 17 | 0 | 1.2, 1.7, 2.4 |
| g1 seed 1 | 68 | 67 | 120, 150, 187 | 16.2, 24.0, 32.3 | 0.02, 0.18, 0.33 | 9.3, 16.5, 26.1 | 7 | 0 | 1.0, 1.6, 1.9 |
| g1 seed 2 | 52 | 51 | 114, 152, 205 | 21.3, 31.1, 38.5 | 0.11, 0.26, 0.56 | 9.7, 19.4, 25.6 | 16 | 2 | 0.7, 2.1, 3.6 |
| all five pooled | 292 | 289 | 113, 142, 186 | 17.4, 25.7, 36.0 | 0.11, 0.27, 0.48 | 8.6, 17.2, 27.4 | 68 | 2 | 1.0, 1.8, 2.3 |

## 3. The decision: reward from the stall on, against matched episodes that kept pushing

| policy | team stalls (with a match) | matched episodes per stall | different episodes matched | of the matched: a duck fell | succeeded | other | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed | stopping scores higher (discounted) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 49 (49) | 99.1 | 143 | 33% | 59% | 8% | -0.62 | +6.71 | -1.92 | +9.03 | no |
| l1 seed 1 | 63 (63) | 97.3 | 136 | 26% | 72% | 2% | -0.64 | +9.01 | -1.97 | +11.20 | no |
| l1 seed 2 | 60 (60) | 96.9 | 138 | 32% | 62% | 5% | -0.65 | +7.11 | -2.01 | +9.29 | no |
| g1 seed 1 | 68 (68) | 89.7 | 131 | 29% | 60% | 12% | -0.64 | +7.55 | -1.92 | +9.12 | no |
| g1 seed 2 | 52 (52) | 91.6 | 144 | 38% | 61% | 2% | -0.65 | +6.26 | -1.90 | +8.14 | no |
| all five pooled | 292 (292) | 94.7 | 692 | 31% | 63% | 6% | -0.64 | +7.40 | -1.95 | +9.41 | no |

**By the rule: "the reward favours stopping" is NOT SUPPORTED** (pooled: no; policies on their own: 0 of 5 yes; the rule needs pooled and at least 4).

## 4. The same with a tighter match (extra, not part of the rule): same 5 cm band and angle error within 10 degrees

| policy | team stalls (with a match) | matched episodes per stall | different episodes matched | of the matched: a duck fell | succeeded | other | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed | stopping scores higher (discounted) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 49 (49) | 54.0 | 141 | 35% | 60% | 5% | -0.62 | +6.64 | -1.92 | +9.03 | no |
| l1 seed 1 | 63 (61) | 51.0 | 133 | 30% | 67% | 3% | -0.64 | +7.98 | -1.99 | +10.22 | no |
| l1 seed 2 | 60 (60) | 52.4 | 138 | 32% | 61% | 7% | -0.65 | +6.82 | -2.01 | +8.74 | no |
| g1 seed 1 | 68 (68) | 45.9 | 127 | 31% | 57% | 12% | -0.64 | +6.89 | -1.92 | +8.10 | no |
| g1 seed 2 | 52 (51) | 51.6 | 140 | 41% | 58% | 2% | -0.65 | +5.77 | -1.89 | +7.59 | no |
| all five pooled | 292 (289) | 50.7 | 679 | 33% | 61% | 6% | -0.64 | +6.87 | -1.95 | +8.75 | no |

## 6. A harder match, added after seeing sections 1 to 5 (extra, not part of the rule): same 5 cm band, and the box nearly stopped (under 1 mm per step over the last 10 steps, where a box being pushed does about 7) in an episode that did not go on to stall

| policy | team stalls (with a match) | matched episodes per stall | different episodes matched | of the matched: a duck fell | succeeded | other | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed | stopping scores higher (discounted) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 49 (44) | 5.0 | 28 | 26% | 9% | 65% | -0.62 | -1.65 | -1.94 | -1.68 | yes |
| l1 seed 1 | 63 (58) | 2.2 | 16 | 41% | 43% | 16% | -0.64 | -0.56 | -1.97 | +2.46 | no |
| l1 seed 2 | 60 (57) | 2.8 | 22 | 42% | 10% | 48% | -0.65 | -2.01 | -2.02 | -3.98 | yes |
| g1 seed 1 | 68 (66) | 6.6 | 27 | 15% | 4% | 81% | -0.64 | -0.53 | -1.90 | -1.21 | no |
| g1 seed 2 | 52 (41) | 3.8 | 28 | 72% | 8% | 20% | -0.65 | -5.66 | -1.89 | -6.14 | yes |
| all five pooled | 292 (266) | 4.1 | 121 | 37% | 15% | 48% | -0.64 | -1.83 | -1.95 | -1.84 | yes |

## 5. By distance band, all five policies pooled

Every team stall by the band its box was in when the stall began, with the matched episodes of its own policy.

| box distance to the target centre | team stalls | of the matched that kept pushing: a duck fell | succeeded | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed |
|---|---|---|---|---|---|---|---|
| 0 to 5 cm | 4 | 6% | 93% | -0.61 | +8.86 | -1.81 | +9.21 |
| 5 to 10 cm | 17 | 12% | 86% | -0.64 | +9.01 | -1.86 | +9.72 |
| 10 to 15 cm | 28 | 16% | 81% | -0.66 | +9.85 | -1.92 | +11.04 |
| 15 to 20 cm | 47 | 20% | 76% | -0.67 | +10.24 | -2.10 | +12.16 |
| 20 to 25 cm | 42 | 27% | 67% | -0.65 | +8.91 | -1.84 | +11.07 |
| 25 to 30 cm | 39 | 32% | 60% | -0.64 | +7.39 | -1.91 | +9.70 |
| 30 to 35 cm | 38 | 40% | 52% | -0.65 | +5.66 | -1.99 | +7.86 |
| 35 to 40 cm | 24 | 43% | 51% | -0.62 | +5.17 | -1.93 | +7.64 |
| 40 to 45 cm | 14 | 49% | 47% | -0.62 | +4.23 | -1.84 | +6.63 |
| 45 to 50 cm | 17 | 50% | 43% | -0.58 | +3.67 | -1.71 | +6.03 |
| 50 to 55 cm | 10 | 47% | 41% | -0.62 | +4.00 | -2.08 | +6.39 |
| 55 to 60 cm | 5 | 48% | 42% | -0.66 | +3.76 | -2.44 | +6.61 |
| 60 to 65 cm | 5 | 47% | 40% | -0.66 | +4.68 | -2.27 | +6.93 |
| 65 to 70 cm | 1 | 50% | 37% | -0.66 | +4.62 | -2.41 | +6.42 |
| 70 to 75 cm | 1 | 48% | 41% | -0.65 | +5.15 | -2.29 | +7.78 |

## 7. The order of events in a team stall (added after an independent check of sections 1 to 6)

For each team stall: the step at which the first duck stops for good (its commanded forward speed stays below 0.02 to the end), how fast the box was moving over the 10 steps before that, and how long until the whole team stands still. For scale: box speed over all steps of successful episodes. Quartiles: lower, median, upper.

| policy | team stalls | box speed before the first duck stops (mm per step) | stalls where it was under 1 mm | steps from the first duck stopping to the team stall | box speed in successes (mm per step) |
|---|---|---|---|---|---|
| n1 seed 1 | 49 | 4.8, 6.0, 7.5 | 0 of 49 | 19, 64, 117 | 4.2, 6.5, 9.0 |
| l1 seed 1 | 63 | 5.0, 7.3, 9.5 | 0 of 63 | 19, 46, 80 | 4.4, 7.4, 10.2 |
| l1 seed 2 | 60 | 5.3, 7.4, 9.8 | 0 of 57 | 17, 38, 75 | 4.0, 6.6, 9.4 |
| g1 seed 1 | 68 | 5.7, 7.5, 10.8 | 0 of 67 | 36, 70, 115 | 5.0, 8.2, 11.2 |
| g1 seed 2 | 52 | 4.5, 6.0, 7.0 | 0 of 52 | 10, 40, 114 | 4.1, 6.6, 9.2 |
| all five pooled | 292 | 5.0, 6.9, 9.4 | 0 of 288 | 21, 50, 104 | 4.3, 7.0, 9.8 |

