# Scripted push baseline, steer toward: results (c-d1-toward)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:10:11 (`scripts/rl/run_scripted_baseline.py --tag c-d1-toward --ns 4 5 --noises clean L2 --modes all --workers 14 --steer toward --results-dir experiments/stage3-scaling/box-design/results/scripted-d1-toward`), commit `unknown`. Controller, steer `toward`: every duck forward action +1 (full speed), turn action -clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn the same way the box has to turn); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

Counts are episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Progress: the share of the start distance to the target that the box covered (definition of `scripts/rl/z1_progress.py`), median with a 95% bootstrap interval over episodes (2000 resamples, seed 0). Turn needed: at the start, clockwise positive (`copush.angles`). Pooled: clean and L2 start noise together.

## The task each N ran

| N | set file | sha256 | starts per batch | box mass in the simulator | step limit in the env | override asked for |
|---|---|---|---|---|---|---|
| 4 | `experiments/test_sets/stage3_n4_checks.json` | `4da1c6780ba8...` | 200 | 1.8 kg | 135 | none |
| 5 | `experiments/test_sets/stage3_n5_checks.json` | `dcbd517e24db...` | 200 | 2.7 kg | 198 | none |

## Launch-gate numbers (printed only; nothing is decided here)

Not available: they need both N = 2 and N = 3 in one run.

## All ducks active

| N | start noise | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | 400 | 5/400 (1.2%, 0.5 to 2.9) | 5/400 (1.2%, 0.5 to 2.9) | 8/400 (2.0%, 1.0 to 3.9) | 107/400 (26.8%, 22.6 to 31.3) | 0/400 (0.0%, 0.0 to 1.0) | 285/400 (71.2%, 66.6 to 75.5) | 18.3% (15.5 to 20.4; n 400) |
| 4 | clean | 200 | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 5/200 (2.5%, 1.1 to 5.7) | 51/200 (25.5%, 20.0 to 32.0) | 0/200 (0.0%, 0.0 to 1.9) | 145/200 (72.5%, 65.9 to 78.2) | 22.9% (17.1 to 33.8; n 200) |
| 4 | L2 | 200 | 3/200 (1.5%, 0.5 to 4.3) | 3/200 (1.5%, 0.5 to 4.3) | 3/200 (1.5%, 0.5 to 4.3) | 56/200 (28.0%, 22.2 to 34.6) | 0/200 (0.0%, 0.0 to 1.9) | 140/200 (70.0%, 63.3 to 75.9) | 15.1% (13.0 to 18.5; n 200) |
| 5 | pooled | 400 | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 162/400 (40.5%, 35.8 to 45.4) | 0/400 (0.0%, 0.0 to 1.0) | 224/400 (56.0%, 51.1 to 60.8) | 13.4% (10.8 to 16.4; n 400) |
| 5 | clean | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 79/200 (39.5%, 33.0 to 46.4) | 0/200 (0.0%, 0.0 to 1.9) | 114/200 (57.0%, 50.1 to 63.7) | 15.3% (11.7 to 21.6; n 200) |
| 5 | L2 | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 83/200 (41.5%, 34.9 to 48.4) | 0/200 (0.0%, 0.0 to 1.9) | 110/200 (55.0%, 48.1 to 61.7) | 10.8% (9.1 to 15.5; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | below -15 | 22 | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 2/22 (9.1%, 2.5 to 27.8) | 0/22 (0.0%, 0.0 to 14.9) | 20/22 (90.9%, 72.2 to 97.5) | 50.2% (45.3 to 54.7; n 22) |
| 4 | pooled | -15 to +15 | 140 | 5/140 (3.6%, 1.5 to 8.1) | 5/140 (3.6%, 1.5 to 8.1) | 8/140 (5.7%, 2.9 to 10.9) | 9/140 (6.4%, 3.4 to 11.8) | 0/140 (0.0%, 0.0 to 2.7) | 126/140 (90.0%, 83.9 to 93.9) | 60.4% (56.6 to 64.6; n 140) |
| 4 | pooled | +15 to +45 | 118 | 0/118 (0.0%, 0.0 to 3.2) | 0/118 (0.0%, 0.0 to 3.2) | 0/118 (0.0%, 0.0 to 3.2) | 41/118 (34.7%, 26.8 to 43.7) | 0/118 (0.0%, 0.0 to 3.2) | 77/118 (65.3%, 56.3 to 73.2) | 15.6% (14.2 to 18.1; n 118) |
| 4 | pooled | above +45 | 120 | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 55/120 (45.8%, 37.2 to 54.7) | 0/120 (0.0%, -0.0 to 3.1) | 62/120 (51.7%, 42.8 to 60.4) | 9.2% (8.4 to 10.0; n 120) |
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 50.0% (45.3 to 51.1; n 11) |
| 4 | clean | -15 to +15 | 70 | 2/70 (2.9%, 0.8 to 9.8) | 2/70 (2.9%, 0.8 to 9.8) | 5/70 (7.1%, 3.1 to 15.7) | 3/70 (4.3%, 1.5 to 11.9) | 0/70 (0.0%, 0.0 to 5.2) | 65/70 (92.9%, 84.3 to 96.9) | 65.1% (60.4 to 69.7; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 22/59 (37.3%, 26.1 to 50.0) | 0/59 (0.0%, 0.0 to 6.1) | 37/59 (62.7%, 50.0 to 73.9) | 18.4% (15.6 to 21.2; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 26/60 (43.3%, 31.6 to 55.9) | 0/60 (0.0%, -0.0 to 6.0) | 32/60 (53.3%, 40.9 to 65.4) | 9.9% (9.2 to 11.0; n 60) |
| 4 | L2 | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 2/11 (18.2%, 5.1 to 47.7) | 0/11 (0.0%, 0.0 to 25.9) | 9/11 (81.8%, 52.3 to 94.9) | 52.8% (43.0 to 58.8; n 11) |
| 4 | L2 | -15 to +15 | 70 | 3/70 (4.3%, 1.5 to 11.9) | 3/70 (4.3%, 1.5 to 11.9) | 3/70 (4.3%, 1.5 to 11.9) | 6/70 (8.6%, 4.0 to 17.5) | 0/70 (0.0%, 0.0 to 5.2) | 61/70 (87.1%, 77.3 to 93.1) | 47.1% (35.8 to 61.0; n 70) |
| 4 | L2 | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 19/59 (32.2%, 21.7 to 44.9) | 0/59 (0.0%, 0.0 to 6.1) | 40/59 (67.8%, 55.1 to 78.3) | 12.5% (11.5 to 15.9; n 59) |
| 4 | L2 | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 29/60 (48.3%, 36.2 to 60.7) | 0/60 (0.0%, -0.0 to 6.0) | 30/60 (50.0%, 37.7 to 62.3) | 8.3% (6.8 to 9.6; n 60) |
| 5 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 7/20 (35.0%, 18.1 to 56.7) | 0/20 (0.0%, -0.0 to 16.1) | 13/20 (65.0%, 43.3 to 81.9) | 31.2% (26.0 to 38.5; n 20) |
| 5 | pooled | -15 to +15 | 138 | 0/138 (0.0%, 0.0 to 2.7) | 0/138 (0.0%, 0.0 to 2.7) | 0/138 (0.0%, 0.0 to 2.7) | 13/138 (9.4%, 5.6 to 15.5) | 0/138 (0.0%, 0.0 to 2.7) | 125/138 (90.6%, 84.5 to 94.4) | 46.2% (42.0 to 50.5; n 138) |
| 5 | pooled | +15 to +45 | 116 | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 64/116 (55.2%, 46.1 to 63.9) | 0/116 (0.0%, 0.0 to 3.2) | 45/116 (38.8%, 30.4 to 47.9) | 10.5% (9.6 to 13.0; n 116) |
| 5 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 78/126 (61.9%, 53.2 to 69.9) | 0/126 (0.0%, -0.0 to 3.0) | 41/126 (32.5%, 25.0 to 41.1) | 6.8% (6.2 to 7.3; n 126) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 35.0% (28.1 to 44.4; n 10) |
| 5 | clean | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 4/69 (5.8%, 2.3 to 14.0) | 0/69 (0.0%, 0.0 to 5.3) | 65/69 (94.2%, 86.0 to 97.7) | 52.6% (46.7 to 58.5; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 31/58 (53.4%, 40.8 to 65.7) | 0/58 (0.0%, 0.0 to 6.2) | 22/58 (37.9%, 26.6 to 50.8) | 12.4% (10.3 to 15.5; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 40/63 (63.5%, 51.1 to 74.3) | 0/63 (0.0%, -0.0 to 5.7) | 21/63 (33.3%, 22.9 to 45.6) | 7.3% (6.8 to 8.6; n 63) |
| 5 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 3/10 (30.0%, 10.8 to 60.3) | 0/10 (0.0%, -0.0 to 27.8) | 7/10 (70.0%, 39.7 to 89.2) | 26.8% (20.0 to 38.2; n 10) |
| 5 | L2 | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 9/69 (13.0%, 7.0 to 23.0) | 0/69 (0.0%, 0.0 to 5.3) | 60/69 (87.0%, 77.0 to 93.0) | 33.8% (28.7 to 46.0; n 69) |
| 5 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 33/58 (56.9%, 44.1 to 68.8) | 0/58 (0.0%, 0.0 to 6.2) | 23/58 (39.7%, 28.1 to 52.5) | 8.8% (7.5 to 10.7; n 58) |
| 5 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 38/63 (60.3%, 48.0 to 71.5) | 0/63 (0.0%, -0.0 to 5.7) | 20/63 (31.7%, 21.6 to 44.0) | 5.8% (5.0 to 6.5; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | pooled | timeout, angle off 166, timeout, angle fine 119, fall 107, success 5, box_lost 3 |
| 4 | clean | timeout, angle off 84, timeout, angle fine 61, fall 51, box_lost 2, success 2 |
| 4 | L2 | timeout, angle off 82, timeout, angle fine 58, fall 56, success 3, box_lost 1 |
| 5 | pooled | fall 162, timeout, angle off 162, timeout, angle fine 62, box_lost 14 |
| 5 | clean | timeout, angle off 83, fall 79, timeout, angle fine 31, box_lost 7 |
| 5 | L2 | fall 83, timeout, angle off 79, timeout, angle fine 31, box_lost 7 |
