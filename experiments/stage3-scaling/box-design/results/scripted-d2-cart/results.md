# Scripted push baseline, steer cart: results (c-d2-cart)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:16:59 (`scripts/rl/run_scripted_baseline.py --tag c-d2-cart --ns 4 5 --noises clean L2 --modes all --workers 14 --steer cart --mass 4=1.20 5=1.50 --max-steps 4=75 5=75 --results-dir experiments/stage3-scaling/box-design/results/scripted-d2-cart`), commit `unknown`. Controller, steer `cart`: every duck forward action +1 (full speed), turn action +clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn opposite to the rotation the box needs); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

Counts are episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Progress: the share of the start distance to the target that the box covered (definition of `scripts/rl/z1_progress.py`), median with a 95% bootstrap interval over episodes (2000 resamples, seed 0). Turn needed: at the start, clockwise positive (`copush.angles`). Pooled: clean and L2 start noise together.

## The task each N ran

| N | set file | sha256 | starts per batch | box mass in the simulator | step limit in the env | override asked for |
|---|---|---|---|---|---|---|
| 4 | `experiments/test_sets/stage3_n4_checks.json` | `4da1c6780ba8...` | 200 | 1.2 kg | 75 | mass 1.2, step limit 75 |
| 5 | `experiments/test_sets/stage3_n5_checks.json` | `dcbd517e24db...` | 200 | 1.5 kg | 75 | mass 1.5, step limit 75 |

## Launch-gate numbers (printed only; nothing is decided here)

Not available: they need both N = 2 and N = 3 in one run.

## All ducks active

| N | start noise | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | 400 | 31/400 (7.8%, 5.5 to 10.8) | 31/400 (7.8%, 5.5 to 10.8) | 48/400 (12.0%, 9.2 to 15.6) | 19/400 (4.8%, 3.1 to 7.3) | 0/400 (0.0%, 0.0 to 1.0) | 350/400 (87.5%, 83.9 to 90.4) | 34.2% (25.3 to 41.4; n 400) |
| 4 | clean | 200 | 20/200 (10.0%, 6.6 to 14.9) | 20/200 (10.0%, 6.6 to 14.9) | 33/200 (16.5%, 12.0 to 22.3) | 6/200 (3.0%, 1.4 to 6.4) | 0/200 (0.0%, 0.0 to 1.9) | 174/200 (87.0%, 81.6 to 91.0) | 40.7% (31.9 to 51.2; n 200) |
| 4 | L2 | 200 | 11/200 (5.5%, 3.1 to 9.6) | 11/200 (5.5%, 3.1 to 9.6) | 15/200 (7.5%, 4.6 to 12.0) | 13/200 (6.5%, 3.8 to 10.8) | 0/200 (0.0%, 0.0 to 1.9) | 176/200 (88.0%, 82.8 to 91.8) | 25.9% (19.1 to 36.7; n 200) |
| 5 | pooled | 400 | 36/400 (9.0%, 6.6 to 12.2) | 36/400 (9.0%, 6.6 to 12.2) | 59/400 (14.8%, 11.6 to 18.6) | 29/400 (7.2%, 5.1 to 10.2) | 0/400 (0.0%, 0.0 to 1.0) | 335/400 (83.8%, 79.8 to 87.0) | 22.8% (18.6 to 30.7; n 400) |
| 5 | clean | 200 | 32/200 (16.0%, 11.6 to 21.7) | 32/200 (16.0%, 11.6 to 21.7) | 51/200 (25.5%, 20.0 to 32.0) | 11/200 (5.5%, 3.1 to 9.6) | 0/200 (0.0%, 0.0 to 1.9) | 157/200 (78.5%, 72.3 to 83.6) | 42.3% (35.0 to 52.6; n 200) |
| 5 | L2 | 200 | 4/200 (2.0%, 0.8 to 5.0) | 4/200 (2.0%, 0.8 to 5.0) | 8/200 (4.0%, 2.0 to 7.7) | 18/200 (9.0%, 5.8 to 13.8) | 0/200 (0.0%, 0.0 to 1.9) | 178/200 (89.0%, 83.9 to 92.6) | 16.9% (15.3 to 19.0; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | below -15 | 22 | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 2/22 (9.1%, 2.5 to 27.8) | 0/22 (0.0%, 0.0 to 14.9) | 20/22 (90.9%, 72.2 to 97.5) | 49.7% (44.1 to 56.0; n 22) |
| 4 | pooled | -15 to +15 | 140 | 26/140 (18.6%, 13.0 to 25.8) | 26/140 (18.6%, 13.0 to 25.8) | 32/140 (22.9%, 16.7 to 30.5) | 4/140 (2.9%, 1.1 to 7.1) | 0/140 (0.0%, 0.0 to 2.7) | 110/140 (78.6%, 71.1 to 84.6) | 72.1% (69.6 to 76.1; n 140) |
| 4 | pooled | +15 to +45 | 118 | 5/118 (4.2%, 1.8 to 9.5) | 5/118 (4.2%, 1.8 to 9.5) | 16/118 (13.6%, 8.5 to 20.9) | 3/118 (2.5%, 0.9 to 7.2) | 0/118 (0.0%, 0.0 to 3.2) | 110/118 (93.2%, 87.2 to 96.5) | 28.7% (24.9 to 35.8; n 118) |
| 4 | pooled | above +45 | 120 | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 10/120 (8.3%, 4.6 to 14.7) | 0/120 (0.0%, -0.0 to 3.1) | 110/120 (91.7%, 85.3 to 95.4) | -5.5% (-12.0 to 1.2; n 120) |
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 52.9% (45.6 to 62.6; n 11) |
| 4 | clean | -15 to +15 | 70 | 17/70 (24.3%, 15.8 to 35.5) | 17/70 (24.3%, 15.8 to 35.5) | 22/70 (31.4%, 21.8 to 43.0) | 1/70 (1.4%, 0.3 to 7.7) | 0/70 (0.0%, 0.0 to 5.2) | 52/70 (74.3%, 63.0 to 83.1) | 77.2% (74.0 to 80.0; n 70) |
| 4 | clean | +15 to +45 | 59 | 3/59 (5.1%, 1.7 to 13.9) | 3/59 (5.1%, 1.7 to 13.9) | 11/59 (18.6%, 10.7 to 30.4) | 1/59 (1.7%, 0.3 to 9.0) | 0/59 (0.0%, 0.0 to 6.1) | 55/59 (93.2%, 83.8 to 97.3) | 33.3% (27.6 to 37.4; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 4/60 (6.7%, 2.6 to 15.9) | 0/60 (0.0%, -0.0 to 6.0) | 56/60 (93.3%, 84.1 to 97.4) | -5.5% (-12.4 to 2.4; n 60) |
| 4 | L2 | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 2/11 (18.2%, 5.1 to 47.7) | 0/11 (0.0%, 0.0 to 25.9) | 9/11 (81.8%, 52.3 to 94.9) | 48.7% (36.9 to 54.8; n 11) |
| 4 | L2 | -15 to +15 | 70 | 9/70 (12.9%, 6.9 to 22.7) | 9/70 (12.9%, 6.9 to 22.7) | 10/70 (14.3%, 7.9 to 24.3) | 3/70 (4.3%, 1.5 to 11.9) | 0/70 (0.0%, 0.0 to 5.2) | 58/70 (82.9%, 72.4 to 89.9) | 65.7% (56.0 to 69.6; n 70) |
| 4 | L2 | +15 to +45 | 59 | 2/59 (3.4%, 0.9 to 11.5) | 2/59 (3.4%, 0.9 to 11.5) | 5/59 (8.5%, 3.7 to 18.4) | 2/59 (3.4%, 0.9 to 11.5) | 0/59 (0.0%, 0.0 to 6.1) | 55/59 (93.2%, 83.8 to 97.3) | 26.6% (18.7 to 36.2; n 59) |
| 4 | L2 | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 6/60 (10.0%, 4.7 to 20.1) | 0/60 (0.0%, -0.0 to 6.0) | 54/60 (90.0%, 79.9 to 95.3) | -7.6% (-14.8 to 3.6; n 60) |
| 5 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 4/20 (20.0%, 8.1 to 41.6) | 0/20 (0.0%, -0.0 to 16.1) | 16/20 (80.0%, 58.4 to 91.9) | 50.2% (36.8 to 58.3; n 20) |
| 5 | pooled | -15 to +15 | 138 | 25/138 (18.1%, 12.6 to 25.4) | 25/138 (18.1%, 12.6 to 25.4) | 28/138 (20.3%, 14.4 to 27.8) | 3/138 (2.2%, 0.7 to 6.2) | 0/138 (0.0%, 0.0 to 2.7) | 110/138 (79.7%, 72.2 to 85.6) | 72.9% (67.2 to 76.0; n 138) |
| 5 | pooled | +15 to +45 | 116 | 11/116 (9.5%, 5.4 to 16.2) | 11/116 (9.5%, 5.4 to 16.2) | 31/116 (26.7%, 19.5 to 35.4) | 8/116 (6.9%, 3.5 to 13.0) | 0/116 (0.0%, 0.0 to 3.2) | 97/116 (83.6%, 75.8 to 89.3) | 30.2% (23.8 to 36.9; n 116) |
| 5 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 14/126 (11.1%, 6.7 to 17.8) | 0/126 (0.0%, -0.0 to 3.0) | 112/126 (88.9%, 82.2 to 93.3) | -3.4% (-10.0 to 3.7; n 126) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 58.1% (49.6 to 61.3; n 10) |
| 5 | clean | -15 to +15 | 69 | 21/69 (30.4%, 20.8 to 42.1) | 21/69 (30.4%, 20.8 to 42.1) | 23/69 (33.3%, 23.4 to 45.1) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 48/69 (69.6%, 57.9 to 79.2) | 77.9% (75.1 to 81.8; n 69) |
| 5 | clean | +15 to +45 | 58 | 11/58 (19.0%, 10.9 to 30.9) | 11/58 (19.0%, 10.9 to 30.9) | 28/58 (48.3%, 35.9 to 60.8) | 4/58 (6.9%, 2.7 to 16.4) | 0/58 (0.0%, 0.0 to 6.2) | 43/58 (74.1%, 61.6 to 83.7) | 38.4% (33.4 to 48.0; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 7/63 (11.1%, 5.5 to 21.2) | 0/63 (0.0%, -0.0 to 5.7) | 56/63 (88.9%, 78.8 to 94.5) | -7.0% (-17.9 to -0.8; n 63) |
| 5 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 24.7% (13.7 to 52.3; n 10) |
| 5 | L2 | -15 to +15 | 69 | 4/69 (5.8%, 2.3 to 14.0) | 4/69 (5.8%, 2.3 to 14.0) | 5/69 (7.2%, 3.1 to 15.9) | 3/69 (4.3%, 1.5 to 12.0) | 0/69 (0.0%, 0.0 to 5.3) | 62/69 (89.9%, 80.5 to 95.0) | 55.6% (25.1 to 63.8; n 69) |
| 5 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 3/58 (5.2%, 1.8 to 14.1) | 4/58 (6.9%, 2.7 to 16.4) | 0/58 (0.0%, 0.0 to 6.2) | 54/58 (93.1%, 83.6 to 97.3) | 17.8% (16.5 to 21.4; n 58) |
| 5 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 7/63 (11.1%, 5.5 to 21.2) | 0/63 (0.0%, -0.0 to 5.7) | 56/63 (88.9%, 78.8 to 94.5) | 3.7% (-8.7 to 9.3; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | pooled | timeout, angle off 268, timeout, angle fine 82, success 31, fall 19 |
| 4 | clean | timeout, angle off 142, timeout, angle fine 32, success 20, fall 6 |
| 4 | L2 | timeout, angle off 126, timeout, angle fine 50, fall 13, success 11 |
| 5 | pooled | timeout, angle off 249, timeout, angle fine 86, success 36, fall 29 |
| 5 | clean | timeout, angle off 125, success 32, timeout, angle fine 32, fall 11 |
| 5 | L2 | timeout, angle off 124, timeout, angle fine 54, fall 18, success 4 |
