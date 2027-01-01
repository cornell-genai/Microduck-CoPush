# Scripted push baseline, steer cart: results (a-cart)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 03:24:50 (`scripts/rl/run_scripted_baseline.py --tag a-cart --ns 2 3 --noises clean L2 --set checks --modes all --workers 14 --steer cart`), commit `unknown`. Controller, steer `cart`: every duck forward action +1 (full speed), turn action +clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn opposite to the rotation the box needs); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

Counts are episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Progress: the share of the start distance to the target that the box covered (definition of `scripts/rl/z1_progress.py`), median with a 95% bootstrap interval over episodes (2000 resamples, seed 0). Turn needed: at the start, clockwise positive (`copush.angles`). Pooled: clean and L2 start noise together.

## The task each N ran

| N | set file | sha256 | starts per batch | box mass in the simulator | step limit in the env | override asked for |
|---|---|---|---|---|---|---|
| 2 | `experiments/test_sets/stage3_n2_checks.json` | `822210e2ed63...` | 200 | 0.6 kg | 130 | none |
| 3 | `experiments/test_sets/stage3_n3_checks.json` | `9f7c4b7abe97...` | 200 | 1.2 kg | 117 | none |

## Launch-gate numbers (printed only; nothing is decided here)

| start noise | falls at N = 2 | falls at N = 3 | (a) fall rate at N = 3 minus at N = 2 | (b) median progress at N = 3, turn needed -15 to +15 |
|---|---|---|---|---|
| pooled | 52/400 (13.0%, 10.1 to 16.7) | 78/400 (19.5%, 15.9 to 23.7) | +6.5 points | 50.7% (48.5 to 59.1; n 138) |
| clean | 24/200 (12.0%, 8.2 to 17.2) | 39/200 (19.5%, 14.6 to 25.5) | +7.5 points | 64.3% (59.2 to 68.5; n 69) |
| L2 | 28/200 (14.0%, 9.9 to 19.5) | 39/200 (19.5%, 14.6 to 25.5) | +5.5 points | 42.1% (32.3 to 47.0; n 69) |

## All ducks active

| N | start noise | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|
| 2 | pooled | 400 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%, 2.5 to 6.4) | 28/400 (7.0%, 4.9 to 9.9) | 52/400 (13.0%, 10.1 to 16.7) | 2/400 (0.5%, 0.1 to 1.8) | 328/400 (82.0%, 77.9 to 85.5) | 19.6% (15.8 to 22.2; n 400) |
| 2 | clean | 200 | 11/200 (5.5%, 3.1 to 9.6) | 11/200 (5.5%, 3.1 to 9.6) | 17/200 (8.5%, 5.4 to 13.2) | 24/200 (12.0%, 8.2 to 17.2) | 2/200 (1.0%, 0.3 to 3.6) | 163/200 (81.5%, 75.5 to 86.3) | 20.6% (15.3 to 26.1; n 200) |
| 2 | L2 | 200 | 5/200 (2.5%, 1.1 to 5.7) | 5/200 (2.5%, 1.1 to 5.7) | 11/200 (5.5%, 3.1 to 9.6) | 28/200 (14.0%, 9.9 to 19.5) | 0/200 (0.0%, 0.0 to 1.9) | 165/200 (82.5%, 76.6 to 87.1) | 18.5% (14.8 to 22.2; n 200) |
| 3 | pooled | 400 | 14/400 (3.5%, 2.1 to 5.8) | 14/400 (3.5%, 2.1 to 5.8) | 21/400 (5.2%, 3.5 to 7.9) | 78/400 (19.5%, 15.9 to 23.7) | 0/400 (0.0%, 0.0 to 1.0) | 305/400 (76.2%, 71.8 to 80.2) | 20.9% (17.3 to 23.9; n 400) |
| 3 | clean | 200 | 10/200 (5.0%, 2.7 to 9.0) | 10/200 (5.0%, 2.7 to 9.0) | 13/200 (6.5%, 3.8 to 10.8) | 39/200 (19.5%, 14.6 to 25.5) | 0/200 (0.0%, 0.0 to 1.9) | 149/200 (74.5%, 68.0 to 80.0) | 25.7% (21.4 to 33.0; n 200) |
| 3 | L2 | 200 | 4/200 (2.0%, 0.8 to 5.0) | 4/200 (2.0%, 0.8 to 5.0) | 8/200 (4.0%, 2.0 to 7.7) | 39/200 (19.5%, 14.6 to 25.5) | 0/200 (0.0%, 0.0 to 1.9) | 156/200 (78.0%, 71.8 to 83.2) | 16.3% (13.2 to 20.1; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | pooled | below -15 | 22 | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 2/22 (9.1%, 2.5 to 27.8) | 0/22 (0.0%, 0.0 to 14.9) | 19/22 (86.4%, 66.7 to 95.3) | 27.8% (22.0 to 38.3; n 22) |
| 2 | pooled | -15 to +15 | 144 | 15/144 (10.4%, 6.4 to 16.5) | 15/144 (10.4%, 6.4 to 16.5) | 26/144 (18.1%, 12.6 to 25.1) | 11/144 (7.6%, 4.3 to 13.2) | 1/144 (0.7%, 0.1 to 3.8) | 117/144 (81.2%, 74.1 to 86.8) | 54.1% (48.2 to 57.0; n 144) |
| 2 | pooled | +15 to +45 | 108 | 1/108 (0.9%, 0.2 to 5.1) | 1/108 (0.9%, 0.2 to 5.1) | 2/108 (1.9%, 0.5 to 6.5) | 18/108 (16.7%, 10.8 to 24.8) | 0/108 (0.0%, 0.0 to 3.4) | 89/108 (82.4%, 74.2 to 88.4) | 16.7% (14.9 to 19.2; n 108) |
| 2 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 21/126 (16.7%, 11.2 to 24.1) | 1/126 (0.8%, 0.1 to 4.4) | 103/126 (81.7%, 74.1 to 87.5) | -10.0% (-14.6 to -6.3; n 126) |
| 2 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 1/11 (9.1%, 1.6 to 37.7) | 0/11 (0.0%, 0.0 to 25.9) | 10/11 (90.9%, 62.3 to 98.4) | 26.2% (21.3 to 45.3; n 11) |
| 2 | clean | -15 to +15 | 72 | 11/72 (15.3%, 8.8 to 25.3) | 11/72 (15.3%, 8.8 to 25.3) | 17/72 (23.6%, 15.3 to 34.6) | 3/72 (4.2%, 1.4 to 11.5) | 1/72 (1.4%, 0.2 to 7.5) | 57/72 (79.2%, 68.4 to 86.9) | 57.4% (54.2 to 60.9; n 72) |
| 2 | clean | +15 to +45 | 54 | 0/54 (0.0%, 0.0 to 6.6) | 0/54 (0.0%, 0.0 to 6.6) | 0/54 (0.0%, 0.0 to 6.6) | 10/54 (18.5%, 10.4 to 30.8) | 0/54 (0.0%, 0.0 to 6.6) | 44/54 (81.5%, 69.2 to 89.6) | 17.1% (14.9 to 20.2; n 54) |
| 2 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 10/63 (15.9%, 8.9 to 26.8) | 1/63 (1.6%, 0.3 to 8.5) | 52/63 (82.5%, 71.4 to 90.0) | -8.6% (-15.3 to -2.6; n 63) |
| 2 | L2 | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 1/11 (9.1%, 1.6 to 37.7) | 0/11 (0.0%, 0.0 to 25.9) | 9/11 (81.8%, 52.3 to 94.9) | 29.3% (20.2 to 39.7; n 11) |
| 2 | L2 | -15 to +15 | 72 | 4/72 (5.6%, 2.2 to 13.4) | 4/72 (5.6%, 2.2 to 13.4) | 9/72 (12.5%, 6.7 to 22.1) | 8/72 (11.1%, 5.7 to 20.4) | 0/72 (0.0%, 0.0 to 5.1) | 60/72 (83.3%, 73.1 to 90.2) | 47.9% (41.6 to 54.2; n 72) |
| 2 | L2 | +15 to +45 | 54 | 1/54 (1.9%, 0.3 to 9.8) | 1/54 (1.9%, 0.3 to 9.8) | 2/54 (3.7%, 1.0 to 12.5) | 8/54 (14.8%, 7.7 to 26.6) | 0/54 (0.0%, 0.0 to 6.6) | 45/54 (83.3%, 71.3 to 91.0) | 16.3% (10.7 to 19.1; n 54) |
| 2 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 11/63 (17.5%, 10.0 to 28.6) | 0/63 (0.0%, -0.0 to 5.7) | 51/63 (81.0%, 69.6 to 88.8) | -10.7% (-16.2 to -4.4; n 63) |
| 3 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 8/20 (40.0%, 21.9 to 61.3) | 0/20 (0.0%, -0.0 to 16.1) | 12/20 (60.0%, 38.7 to 78.1) | 28.1% (21.5 to 31.1; n 20) |
| 3 | pooled | -15 to +15 | 138 | 14/138 (10.1%, 6.1 to 16.3) | 14/138 (10.1%, 6.1 to 16.3) | 19/138 (13.8%, 9.0 to 20.5) | 17/138 (12.3%, 7.8 to 18.8) | 0/138 (0.0%, 0.0 to 2.7) | 106/138 (76.8%, 69.1 to 83.1) | 50.7% (48.5 to 59.1; n 138) |
| 3 | pooled | +15 to +45 | 116 | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 2/116 (1.7%, 0.5 to 6.1) | 27/116 (23.3%, 16.5 to 31.7) | 0/116 (0.0%, 0.0 to 3.2) | 87/116 (75.0%, 66.4 to 82.0) | 21.6% (20.8 to 24.1; n 116) |
| 3 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 26/126 (20.6%, 14.5 to 28.5) | 0/126 (0.0%, -0.0 to 3.0) | 100/126 (79.4%, 71.5 to 85.5) | 4.3% (3.4 to 5.7; n 126) |
| 3 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 28.6% (23.5 to 36.3; n 10) |
| 3 | clean | -15 to +15 | 69 | 10/69 (14.5%, 8.1 to 24.7) | 10/69 (14.5%, 8.1 to 24.7) | 13/69 (18.8%, 11.4 to 29.6) | 5/69 (7.2%, 3.1 to 15.9) | 0/69 (0.0%, 0.0 to 5.3) | 54/69 (78.3%, 67.2 to 86.4) | 64.3% (59.2 to 68.5; n 69) |
| 3 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 13/58 (22.4%, 13.6 to 34.7) | 0/58 (0.0%, 0.0 to 6.2) | 43/58 (74.1%, 61.6 to 83.7) | 23.6% (21.4 to 30.1; n 58) |
| 3 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 15/63 (23.8%, 15.0 to 35.6) | 0/63 (0.0%, -0.0 to 5.7) | 48/63 (76.2%, 64.4 to 85.0) | 3.9% (2.0 to 7.2; n 63) |
| 3 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 2/10 (20.0%, 5.7 to 51.0) | 0/10 (0.0%, -0.0 to 27.8) | 8/10 (80.0%, 49.0 to 94.3) | 24.8% (6.6 to 31.0; n 10) |
| 3 | L2 | -15 to +15 | 69 | 4/69 (5.8%, 2.3 to 14.0) | 4/69 (5.8%, 2.3 to 14.0) | 6/69 (8.7%, 4.0 to 17.7) | 12/69 (17.4%, 10.2 to 28.0) | 0/69 (0.0%, 0.0 to 5.3) | 52/69 (75.4%, 64.0 to 84.0) | 42.1% (32.3 to 47.0; n 69) |
| 3 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 2/58 (3.4%, 1.0 to 11.7) | 14/58 (24.1%, 15.0 to 36.5) | 0/58 (0.0%, 0.0 to 6.2) | 44/58 (75.9%, 63.5 to 85.0) | 17.7% (15.4 to 22.8; n 58) |
| 3 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 11/63 (17.5%, 10.0 to 28.6) | 0/63 (0.0%, -0.0 to 5.7) | 52/63 (82.5%, 71.4 to 90.0) | 4.6% (2.7 to 5.7; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 2 | pooled | timeout, angle off 235, timeout, angle fine 93, fall 52, success 16, box_lost 2, box_tipped 2 |
| 2 | clean | timeout, angle off 119, timeout, angle fine 44, fall 24, success 11, box_tipped 2 |
| 2 | L2 | timeout, angle off 116, timeout, angle fine 49, fall 28, success 5, box_lost 2 |
| 3 | pooled | timeout, angle off 245, fall 78, timeout, angle fine 60, success 14, box_lost 3 |
| 3 | clean | timeout, angle off 121, fall 39, timeout, angle fine 28, success 10, box_lost 2 |
| 3 | L2 | timeout, angle off 124, fall 39, timeout, angle fine 32, success 4, box_lost 1 |
