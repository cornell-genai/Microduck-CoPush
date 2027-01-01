# tip_eval report

Made by `scripts/rl/tip_eval.py report` on 2027-01-01. One row per run folder. Rates are counts of episodes with a 95% Wilson interval. A step is one controller action (0.2 s).

## The runs

| run | N | controller | config | set | box (length x depth x height m, kg) | step limit | duck start noise |
|---|---|---|---|---|---|---|---|
| n2_policy | 2 | policy | `experiments/stage3-scaling/configs/n2.yaml` | `experiments/test_sets/stage3_n2_checks.json` | 0.28 x 0.10 x 0.09, 0.60 | 130 | none (clean starts: the set has no start_noise) |
| n3_policy | 3 | policy | `experiments/stage3-scaling/configs/n3.yaml` | `experiments/test_sets/stage3_n3_checks.json` | 0.48 x 0.10 x 0.09, 0.90 | 365 | none (clean starts: the set has no start_noise) |
| n2_scripted_toward | 2 | scripted_toward | `experiments/stage3-scaling/configs/n2.yaml` | `experiments/test_sets/stage3_n2_checks.json` | 0.28 x 0.10 x 0.09, 0.60 | 130 | none (clean starts: the set has no start_noise) |
| n2_scripted_toward_365 | 2 | scripted_toward | `experiments/stage3-scaling/configs/n2.yaml` | `experiments/test_sets/stage3_n2_checks.json` | 0.28 x 0.10 x 0.09, 0.60 | 365 | none (clean starts: the set has no start_noise) |
| n3_scripted_toward | 3 | scripted_toward | `experiments/stage3-scaling/configs/n3.yaml` | `experiments/test_sets/stage3_n3_checks.json` | 0.48 x 0.10 x 0.09, 0.90 | 365 | none (clean starts: the set has no start_noise) |

## Outcomes

Task success is the 80% rule; cooperative success also needs every duck to carry at least 1/(2N) of the contact impulse. Falls: any duck counted as fallen. Tipped: the episode ended `box_tipped` (tilt above the limit at the end of a step). Propped: tilt at least 15 degrees for at least 10 consecutive steps (2 s).

| run | episodes | cooperative success | task success | falls | tipped | propped | tipped or propped |
|---|---|---|---|---|---|---|---|
| n2_policy | 200 | 136/200 (68.0%, 61.2 to 74.1) | 136/200 (68.0%, 61.2 to 74.1) | 12/200 (6.0%, 3.5 to 10.2) | 1/200 (0.5%, 0.1 to 2.8) | 6/200 (3.0%, 1.4 to 6.4) | 7/200 (3.5%, 1.7 to 7.0) |
| n3_policy | 200 | 10/200 (5.0%, 2.7 to 9.0) | 15/200 (7.5%, 4.6 to 12.0) | 34/200 (17.0%, 12.4 to 22.8) | 107/200 (53.5%, 46.6 to 60.3) | 102/200 (51.0%, 44.1 to 57.8) | 135/200 (67.5%, 60.7 to 73.6) |
| n2_scripted_toward | 200 | 14/200 (7.0%, 4.2 to 11.4) | 15/200 (7.5%, 4.6 to 12.0) | 34/200 (17.0%, 12.4 to 22.8) | 2/200 (1.0%, 0.3 to 3.6) | 0/200 (0.0%, 0.0 to 1.9) | 2/200 (1.0%, 0.3 to 3.6) |
| n2_scripted_toward_365 | 200 | 20/200 (10.0%, 6.6 to 14.9) | 51/200 (25.5%, 20.0 to 32.0) | 53/200 (26.5%, 20.9 to 33.0) | 2/200 (1.0%, 0.3 to 3.6) | 1/200 (0.5%, 0.1 to 2.8) | 3/200 (1.5%, 0.5 to 4.3) |
| n3_scripted_toward | 200 | 34/200 (17.0%, 12.4 to 22.8) | 36/200 (18.0%, 13.3 to 23.9) | 57/200 (28.5%, 22.7 to 35.1) | 2/200 (1.0%, 0.3 to 3.6) | 14/200 (7.0%, 4.2 to 11.4) | 15/200 (7.5%, 4.6 to 12.0) |

## Tilt, tip time and progress

Peak tilt: the largest end-of-step tilt of an episode. Rock: an episode's median tilt over the steps with a duck in contact. Progress share: the share of the start distance to the target the box covered (negative when it ends farther away). Straight: turn needed within 15 degrees either way. Medians are over episodes.

| run | peak tilt, median (deg) | peak tilt, 90th percentile | rock, median (deg) | box speed in contact, median (mm per step) | tip step, median | tips before step 50 | progress share, median | on straight pushes (episodes) |
|---|---|---|---|---|---|---|---|---|
| n2_policy | 5.4 | 8.0 | 2.01 | 10.5 | 103 | 0/1 (0%) | 92.3% | 95.6% (72) |
| n3_policy | 30.2 | 32.7 | 6.29 | 4.6 | 47 | 60/107 (56%) | 34.0% | 47.5% (69) |
| n2_scripted_toward | 3.5 | 6.6 | 0.28 | 4.3 | 94 | 0/2 (0%) | 48.9% | 76.4% (72) |
| n2_scripted_toward_365 | 3.7 | 7.3 | 0.22 | 4.1 | 94 | 0/2 (0%) | 23.2% | 44.5% (72) |
| n3_scripted_toward | 4.6 | 16.9 | 0.30 | 3.4 | 83 | 0/2 (0%) | 28.1% | 78.1% (69) |

## Where the ducks push

Height above the floor of the duck-box contact points with a normal force above 0.1 N, read every 0.02 s. Typical: the median over ducks and episodes of each duck's force-weighted median. Max: each duck's highest contact in an episode (its median over ducks and episodes, then the largest of all). Before tilt: only up to the first tilt above 5 degrees. Part shares: of the ducks' contact impulse on the box.

| run | box height (m) | typical (m) | max: median, largest (m) | before tilt: typical (m) | before tilt: max: median, largest (m) | feet | thighs | hips | trunk | head |
|---|---|---|---|---|---|---|---|---|---|---|
| n2_policy | 0.090 | 0.090 | 0.095, 0.128 | 0.090 | 0.094, 0.098 | 14% | 0% | 85% | 0% | 0% |
| n3_policy | 0.090 | 0.088 | 0.095, 0.122 | 0.090 | 0.094, 0.098 | 22% | 0% | 75% | 0% | 2% |
| n2_scripted_toward | 0.090 | 0.090 | 0.095, 0.128 | 0.090 | 0.095, 0.097 | 14% | 0% | 85% | 0% | 1% |
| n2_scripted_toward_365 | 0.090 | 0.090 | 0.095, 0.128 | 0.090 | 0.095, 0.098 | 14% | 0% | 85% | 0% | 1% |
| n3_scripted_toward | 0.090 | 0.090 | 0.095, 0.107 | 0.090 | 0.095, 0.097 | 17% | 0% | 82% | 0% | 1% |

## How the episodes ended

| run | success | timeout | fall | box_tipped | box_lost | other |
|---|---|---|---|---|---|---|
| n2_policy | 136 | 51 | 12 | 1 | 0 | 0 |
| n3_policy | 15 | 44 | 34 | 107 | 0 | 0 |
| n2_scripted_toward | 15 | 146 | 34 | 2 | 3 | 0 |
| n2_scripted_toward_365 | 51 | 85 | 53 | 2 | 9 | 0 |
| n3_scripted_toward | 36 | 85 | 57 | 2 | 20 | 0 |

## Tipped or propped by turn needed

| run | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| n2_policy | 0/11 (0%) | 3/72 (4%) | 4/54 (7%) | 0/63 (0%) |
| n3_policy | 5/10 (50%) | 45/69 (65%) | 55/58 (95%) | 30/63 (48%) |
| n2_scripted_toward | 0/11 (0%) | 0/72 (0%) | 1/54 (2%) | 1/63 (2%) |
| n2_scripted_toward_365 | 0/11 (0%) | 1/72 (1%) | 1/54 (2%) | 1/63 (2%) |
| n3_scripted_toward | 2/10 (20%) | 8/69 (12%) | 3/58 (5%) | 2/63 (3%) |

## Paired comparisons (the same starts, matched by start id)

A minus B per start, in percentage points, with the 95% interval of the mean paired difference (`scripts/rl/cooperation_report.paired`, normal approximation) and the exact McNemar p-value on the starts where only one of the two has it. Each side is one evaluation, so "every seed on the same side" does not apply here.

| A | B | shared starts | measure | A | B | A minus B (points) | only A / only B / both / neither | McNemar p | interval excludes 0 |
|---|---|---|---|---|---|---|---|---|---|
| n3_policy | n3_scripted_toward | 200 | tipped or propped | 67.5% | 7.5% | +60.0 (+52.5 to +67.5) | 125 / 5 / 10 / 60 | 0.0000 | yes |
| n3_policy | n3_scripted_toward | 200 | task | 7.5% | 18.0% | -10.5 (-15.8 to -5.2) | 5 / 26 / 10 / 159 | 0.0002 | yes |
| n2_policy | n2_scripted_toward | 200 | tipped or propped | 3.5% | 1.0% | +2.5 (-0.4 to +5.4) | 7 / 2 / 0 / 191 | 0.1797 | no: no measurable difference |
| n2_policy | n2_scripted_toward | 200 | task | 68.0% | 7.5% | +60.5 (+53.7 to +67.3) | 121 / 0 / 15 / 64 | 0.0000 | yes |

## Speed and memory of the runs

| run | seconds per episode, median | largest worker size (MB) | machine |
|---|---|---|---|
| n2_policy | 1.4 | 1406 | x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, mujoco 3.10.0 |
| n3_policy | 1.9 | 1724 | x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, mujoco 3.10.0 |
| n2_scripted_toward | 2.2 | 1312 | x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, mujoco 3.10.0 |
| n2_scripted_toward_365 | 3.8 | 1318 | x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, mujoco 3.10.0 |
| n3_scripted_toward | 5.2 | 1653 | x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, mujoco 3.10.0 |
