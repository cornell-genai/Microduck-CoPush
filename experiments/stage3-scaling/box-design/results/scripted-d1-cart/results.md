# Scripted push baseline, steer cart: results (c-d1-cart)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 03:46:03 (`scripts/rl/run_scripted_baseline.py --tag c-d1-cart --ns 4 5 --noises clean L2 --modes all --workers 14 --steer cart --results-dir experiments/stage3-scaling/box-design/results/scripted-d1-cart`), commit `unknown`. Controller, steer `cart`: every duck forward action +1 (full speed), turn action +clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn opposite to the rotation the box needs); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | pooled | 400 | 2/400 (0.5%, 0.1 to 1.8) | 2/400 (0.5%, 0.1 to 1.8) | 9/400 (2.2%, 1.2 to 4.2) | 118/400 (29.5%, 25.2 to 34.1) | 0/400 (0.0%, 0.0 to 1.0) | 280/400 (70.0%, 65.3 to 74.3) | 21.5% (19.7 to 23.3; n 400) |
| 4 | clean | 200 | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 6/200 (3.0%, 1.4 to 6.4) | 58/200 (29.0%, 23.2 to 35.6) | 0/200 (0.0%, 0.0 to 1.9) | 140/200 (70.0%, 63.3 to 75.9) | 24.7% (22.2 to 31.0; n 200) |
| 4 | L2 | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 3/200 (1.5%, 0.5 to 4.3) | 60/200 (30.0%, 24.1 to 36.7) | 0/200 (0.0%, 0.0 to 1.9) | 140/200 (70.0%, 63.3 to 75.9) | 18.9% (16.5 to 21.1; n 200) |
| 5 | pooled | 400 | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 200/400 (50.0%, 45.1 to 54.9) | 0/400 (0.0%, 0.0 to 1.0) | 187/400 (46.8%, 41.9 to 51.6) | 16.8% (15.7 to 17.8; n 400) |
| 5 | clean | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 94/200 (47.0%, 40.2 to 53.9) | 0/200 (0.0%, 0.0 to 1.9) | 100/200 (50.0%, 43.1 to 56.9) | 18.9% (16.2 to 22.2; n 200) |
| 5 | L2 | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 106/200 (53.0%, 46.1 to 59.8) | 0/200 (0.0%, 0.0 to 1.9) | 87/200 (43.5%, 36.8 to 50.4) | 16.1% (13.9 to 16.9; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | below -15 | 22 | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 12/22 (54.5%, 34.7 to 73.1) | 0/22 (0.0%, 0.0 to 14.9) | 10/22 (45.5%, 26.9 to 65.3) | 27.0% (24.2 to 30.4; n 22) |
| 4 | pooled | -15 to +15 | 140 | 2/140 (1.4%, 0.4 to 5.1) | 2/140 (1.4%, 0.4 to 5.1) | 9/140 (6.4%, 3.4 to 11.8) | 22/140 (15.7%, 10.6 to 22.6) | 0/140 (0.0%, 0.0 to 2.7) | 116/140 (82.9%, 75.8 to 88.2) | 46.8% (41.7 to 51.1; n 140) |
| 4 | pooled | +15 to +45 | 118 | 0/118 (0.0%, 0.0 to 3.2) | 0/118 (0.0%, 0.0 to 3.2) | 0/118 (0.0%, 0.0 to 3.2) | 41/118 (34.7%, 26.8 to 43.7) | 0/118 (0.0%, 0.0 to 3.2) | 77/118 (65.3%, 56.3 to 73.2) | 21.4% (20.2 to 22.8; n 118) |
| 4 | pooled | above +45 | 120 | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 43/120 (35.8%, 27.8 to 44.7) | 0/120 (0.0%, -0.0 to 3.1) | 77/120 (64.2%, 55.3 to 72.2) | 7.5% (6.1 to 8.9; n 120) |
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 6/11 (54.5%, 28.0 to 78.7) | 0/11 (0.0%, 0.0 to 25.9) | 5/11 (45.5%, 21.3 to 72.0) | 27.9% (24.6 to 33.2; n 11) |
| 4 | clean | -15 to +15 | 70 | 2/70 (2.9%, 0.8 to 9.8) | 2/70 (2.9%, 0.8 to 9.8) | 6/70 (8.6%, 4.0 to 17.5) | 9/70 (12.9%, 6.9 to 22.7) | 0/70 (0.0%, 0.0 to 5.2) | 59/70 (84.3%, 74.0 to 91.0) | 53.7% (50.4 to 58.8; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 19/59 (32.2%, 21.7 to 44.9) | 0/59 (0.0%, 0.0 to 6.1) | 40/59 (67.8%, 55.1 to 78.3) | 24.1% (21.8 to 26.6; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 24/60 (40.0%, 28.6 to 52.6) | 0/60 (0.0%, -0.0 to 6.0) | 36/60 (60.0%, 47.4 to 71.4) | 8.0% (5.8 to 9.8; n 60) |
| 4 | L2 | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 6/11 (54.5%, 28.0 to 78.7) | 0/11 (0.0%, 0.0 to 25.9) | 5/11 (45.5%, 21.3 to 72.0) | 26.8% (17.5 to 33.8; n 11) |
| 4 | L2 | -15 to +15 | 70 | 0/70 (0.0%, 0.0 to 5.2) | 0/70 (0.0%, 0.0 to 5.2) | 3/70 (4.3%, 1.5 to 11.9) | 13/70 (18.6%, 11.2 to 29.2) | 0/70 (0.0%, 0.0 to 5.2) | 57/70 (81.4%, 70.8 to 88.8) | 34.2% (28.6 to 41.7; n 70) |
| 4 | L2 | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 22/59 (37.3%, 26.1 to 50.0) | 0/59 (0.0%, 0.0 to 6.1) | 37/59 (62.7%, 50.0 to 73.9) | 19.2% (16.5 to 21.0; n 59) |
| 4 | L2 | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 19/60 (31.7%, 21.3 to 44.2) | 0/60 (0.0%, -0.0 to 6.0) | 41/60 (68.3%, 55.8 to 78.7) | 6.9% (5.5 to 8.8; n 60) |
| 5 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 10/20 (50.0%, 29.9 to 70.1) | 0/20 (0.0%, -0.0 to 16.1) | 6/20 (30.0%, 14.5 to 51.9) | 16.0% (13.0 to 18.5; n 20) |
| 5 | pooled | -15 to +15 | 138 | 0/138 (0.0%, 0.0 to 2.7) | 0/138 (0.0%, 0.0 to 2.7) | 0/138 (0.0%, 0.0 to 2.7) | 51/138 (37.0%, 29.4 to 45.3) | 0/138 (0.0%, 0.0 to 2.7) | 86/138 (62.3%, 54.0 to 70.0) | 32.0% (30.4 to 35.1; n 138) |
| 5 | pooled | +15 to +45 | 116 | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 65/116 (56.0%, 47.0 to 64.7) | 0/116 (0.0%, 0.0 to 3.2) | 47/116 (40.5%, 32.0 to 49.6) | 17.3% (16.4 to 18.4; n 116) |
| 5 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 74/126 (58.7%, 50.0 to 66.9) | 0/126 (0.0%, -0.0 to 3.0) | 48/126 (38.1%, 30.1 to 46.8) | 7.3% (6.2 to 8.6; n 126) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 0/10 (0.0%, -0.0 to 27.8) | 2/10 (20.0%, 5.7 to 51.0) | 18.1% (14.8 to 22.0; n 10) |
| 5 | clean | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 23/69 (33.3%, 23.4 to 45.1) | 0/69 (0.0%, 0.0 to 5.3) | 45/69 (65.2%, 53.4 to 75.4) | 35.5% (33.3 to 39.0; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 31/58 (53.4%, 40.8 to 65.7) | 0/58 (0.0%, 0.0 to 6.2) | 24/58 (41.4%, 29.6 to 54.2) | 18.7% (17.4 to 21.0; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 34/63 (54.0%, 41.8 to 65.7) | 0/63 (0.0%, -0.0 to 5.7) | 29/63 (46.0%, 34.3 to 58.2) | 7.9% (6.2 to 9.9; n 63) |
| 5 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 13.0% (9.4 to 17.1; n 10) |
| 5 | L2 | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 28/69 (40.6%, 29.8 to 52.4) | 0/69 (0.0%, 0.0 to 5.3) | 41/69 (59.4%, 47.6 to 70.2) | 28.4% (22.0 to 31.1; n 69) |
| 5 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 34/58 (58.6%, 45.8 to 70.4) | 0/58 (0.0%, 0.0 to 6.2) | 23/58 (39.7%, 28.1 to 52.5) | 16.3% (15.6 to 17.2; n 58) |
| 5 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 40/63 (63.5%, 51.1 to 74.3) | 0/63 (0.0%, -0.0 to 5.7) | 19/63 (30.2%, 20.2 to 42.4) | 6.8% (5.7 to 8.8; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | pooled | timeout, angle off 190, fall 118, timeout, angle fine 90, success 2 |
| 4 | clean | timeout, angle off 90, fall 58, timeout, angle fine 50, success 2 |
| 4 | L2 | timeout, angle off 100, fall 60, timeout, angle fine 40 |
| 5 | pooled | fall 200, timeout, angle off 113, timeout, angle fine 74, box_lost 13 |
| 5 | clean | fall 94, timeout, angle off 60, timeout, angle fine 40, box_lost 6 |
| 5 | L2 | fall 106, timeout, angle off 53, timeout, angle fine 34, box_lost 7 |
