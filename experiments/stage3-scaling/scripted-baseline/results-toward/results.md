# Scripted push baseline, steer toward: results (a-toward)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 03:28:07 (`scripts/rl/run_scripted_baseline.py --tag a-toward --ns 2 3 --noises clean L2 --set checks --modes all --workers 14 --steer toward`), commit `unknown`. Controller, steer `toward`: every duck forward action +1 (full speed), turn action -clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn the same way the box has to turn); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

Counts are episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Progress: the share of the start distance to the target that the box covered (definition of `scripts/rl/z1_progress.py`), median with a 95% bootstrap interval over episodes (2000 resamples, seed 0). Turn needed: at the start, clockwise positive (`copush.angles`). Pooled: clean and L2 start noise together.

## The task each N ran

| N | set file | sha256 | starts per batch | box mass in the simulator | step limit in the env | override asked for |
|---|---|---|---|---|---|---|
| 2 | `experiments/test_sets/stage3_n2_checks.json` | `822210e2ed63...` | 200 | 0.6 kg | 130 | none |
| 3 | `experiments/test_sets/stage3_n3_checks.json` | `9f7c4b7abe97...` | 200 | 1.2 kg | 117 | none |

## Launch-gate numbers (printed only; nothing is decided here)

| start noise | falls at N = 2 | falls at N = 3 | (a) fall rate at N = 3 minus at N = 2 | (b) median progress at N = 3, turn needed -15 to +15 |
|---|---|---|---|---|
| pooled | 61/400 (15.2%, 12.1 to 19.1) | 80/400 (20.0%, 16.4 to 24.2) | +4.8 points | 66.9% (63.8 to 70.8; n 138) |
| clean | 34/200 (17.0%, 12.4 to 22.8) | 38/200 (19.0%, 14.2 to 25.0) | +2.0 points | 70.2% (66.5 to 75.5; n 69) |
| L2 | 27/200 (13.5%, 9.4 to 18.9) | 42/200 (21.0%, 15.9 to 27.2) | +7.5 points | 62.3% (44.4 to 67.2; n 69) |

## All ducks active

| N | start noise | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|
| 2 | pooled | 400 | 36/400 (9.0%, 6.6 to 12.2) | 35/400 (8.8%, 6.4 to 11.9) | 74/400 (18.5%, 15.0 to 22.6) | 61/400 (15.2%, 12.1 to 19.1) | 2/400 (0.5%, 0.1 to 1.8) | 295/400 (73.8%, 69.2 to 77.8) | 43.8% (35.2 to 55.3; n 400) |
| 2 | clean | 200 | 15/200 (7.5%, 4.6 to 12.0) | 14/200 (7.0%, 4.2 to 11.4) | 39/200 (19.5%, 14.6 to 25.5) | 34/200 (17.0%, 12.4 to 22.8) | 2/200 (1.0%, 0.3 to 3.6) | 146/200 (73.0%, 66.5 to 78.7) | 48.9% (35.4 to 61.0; n 200) |
| 2 | L2 | 200 | 21/200 (10.5%, 7.0 to 15.5) | 21/200 (10.5%, 7.0 to 15.5) | 35/200 (17.5%, 12.9 to 23.4) | 27/200 (13.5%, 9.4 to 18.9) | 0/200 (0.0%, 0.0 to 1.9) | 149/200 (74.5%, 68.0 to 80.0) | 39.4% (31.1 to 57.5; n 200) |
| 3 | pooled | 400 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%, 2.5 to 6.4) | 20/400 (5.0%, 3.3 to 7.6) | 80/400 (20.0%, 16.4 to 24.2) | 0/400 (0.0%, 0.0 to 1.0) | 300/400 (75.0%, 70.5 to 79.0) | 21.1% (18.2 to 25.3; n 400) |
| 3 | clean | 200 | 10/200 (5.0%, 2.7 to 9.0) | 10/200 (5.0%, 2.7 to 9.0) | 11/200 (5.5%, 3.1 to 9.6) | 38/200 (19.0%, 14.2 to 25.0) | 0/200 (0.0%, 0.0 to 1.9) | 151/200 (75.5%, 69.1 to 80.9) | 25.0% (18.1 to 35.8; n 200) |
| 3 | L2 | 200 | 6/200 (3.0%, 1.4 to 6.4) | 6/200 (3.0%, 1.4 to 6.4) | 9/200 (4.5%, 2.4 to 8.3) | 42/200 (21.0%, 15.9 to 27.2) | 0/200 (0.0%, 0.0 to 1.9) | 149/200 (74.5%, 68.0 to 80.0) | 19.9% (17.0 to 23.1; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | pooled | below -15 | 22 | 5/22 (22.7%, 10.1 to 43.4) | 5/22 (22.7%, 10.1 to 43.4) | 14/22 (63.6%, 43.0 to 80.3) | 0/22 (0.0%, 0.0 to 14.9) | 0/22 (0.0%, 0.0 to 14.9) | 17/22 (77.3%, 56.6 to 89.9) | 75.2% (71.9 to 81.7; n 22) |
| 2 | pooled | -15 to +15 | 144 | 26/144 (18.1%, 12.6 to 25.1) | 26/144 (18.1%, 12.6 to 25.1) | 54/144 (37.5%, 30.0 to 45.6) | 7/144 (4.9%, 2.4 to 9.7) | 0/144 (0.0%, 0.0 to 2.6) | 111/144 (77.1%, 69.6 to 83.2) | 74.6% (70.1 to 78.5; n 144) |
| 2 | pooled | +15 to +45 | 108 | 5/108 (4.6%, 2.0 to 10.4) | 4/108 (3.7%, 1.4 to 9.1) | 6/108 (5.6%, 2.6 to 11.6) | 19/108 (17.6%, 11.6 to 25.8) | 1/108 (0.9%, 0.2 to 5.1) | 82/108 (75.9%, 67.1 to 83.0) | 41.4% (31.9 to 61.0; n 108) |
| 2 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 35/126 (27.8%, 20.7 to 36.2) | 1/126 (0.8%, 0.1 to 4.4) | 85/126 (67.5%, 58.9 to 75.0) | 17.3% (14.6 to 19.3; n 126) |
| 2 | clean | below -15 | 11 | 1/11 (9.1%, 1.6 to 37.7) | 1/11 (9.1%, 1.6 to 37.7) | 7/11 (63.6%, 35.4 to 84.8) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 10/11 (90.9%, 62.3 to 98.4) | 73.3% (47.6 to 79.1; n 11) |
| 2 | clean | -15 to +15 | 72 | 10/72 (13.9%, 7.7 to 23.7) | 10/72 (13.9%, 7.7 to 23.7) | 27/72 (37.5%, 27.2 to 49.0) | 3/72 (4.2%, 1.4 to 11.5) | 0/72 (0.0%, 0.0 to 5.1) | 59/72 (81.9%, 71.5 to 89.1) | 76.4% (71.3 to 80.6; n 72) |
| 2 | clean | +15 to +45 | 54 | 4/54 (7.4%, 2.9 to 17.6) | 3/54 (5.6%, 1.9 to 15.1) | 5/54 (9.3%, 4.0 to 19.9) | 11/54 (20.4%, 11.8 to 32.9) | 1/54 (1.9%, 0.3 to 9.8) | 38/54 (70.4%, 57.2 to 80.9) | 50.8% (31.8 to 68.6; n 54) |
| 2 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 20/63 (31.7%, 21.6 to 44.0) | 1/63 (1.6%, 0.3 to 8.5) | 39/63 (61.9%, 49.6 to 72.9) | 19.1% (14.0 to 20.8; n 63) |
| 2 | L2 | below -15 | 11 | 4/11 (36.4%, 15.2 to 64.6) | 4/11 (36.4%, 15.2 to 64.6) | 7/11 (63.6%, 35.4 to 84.8) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 7/11 (63.6%, 35.4 to 84.8) | 77.0% (67.2 to 87.2; n 11) |
| 2 | L2 | -15 to +15 | 72 | 16/72 (22.2%, 14.2 to 33.1) | 16/72 (22.2%, 14.2 to 33.1) | 27/72 (37.5%, 27.2 to 49.0) | 4/72 (5.6%, 2.2 to 13.4) | 0/72 (0.0%, 0.0 to 5.1) | 52/72 (72.2%, 61.0 to 81.2) | 71.8% (65.3 to 80.5; n 72) |
| 2 | L2 | +15 to +45 | 54 | 1/54 (1.9%, 0.3 to 9.8) | 1/54 (1.9%, 0.3 to 9.8) | 1/54 (1.9%, 0.3 to 9.8) | 8/54 (14.8%, 7.7 to 26.6) | 0/54 (0.0%, 0.0 to 6.6) | 44/54 (81.5%, 69.2 to 89.6) | 36.6% (27.0 to 64.3; n 54) |
| 2 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 15/63 (23.8%, 15.0 to 35.6) | 0/63 (0.0%, -0.0 to 5.7) | 46/63 (73.0%, 61.0 to 82.4) | 15.1% (14.2 to 18.3; n 63) |
| 3 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 1/20 (5.0%, 0.9 to 23.6) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 20/20 (100.0%, 83.9 to 100.0) | 56.0% (52.9 to 60.6; n 20) |
| 3 | pooled | -15 to +15 | 138 | 16/138 (11.6%, 7.3 to 18.0) | 16/138 (11.6%, 7.3 to 18.0) | 19/138 (13.8%, 9.0 to 20.5) | 5/138 (3.6%, 1.6 to 8.2) | 0/138 (0.0%, 0.0 to 2.7) | 117/138 (84.8%, 77.9 to 89.8) | 66.9% (63.8 to 70.8; n 138) |
| 3 | pooled | +15 to +45 | 116 | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 38/116 (32.8%, 24.9 to 41.7) | 0/116 (0.0%, 0.0 to 3.2) | 77/116 (66.4%, 57.4 to 74.3) | 18.8% (17.0 to 21.7; n 116) |
| 3 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 37/126 (29.4%, 22.1 to 37.8) | 0/126 (0.0%, -0.0 to 3.0) | 86/126 (68.3%, 59.7 to 75.7) | 10.5% (10.0 to 11.6; n 126) |
| 3 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 54.6% (50.0 to 66.1; n 10) |
| 3 | clean | -15 to +15 | 69 | 10/69 (14.5%, 8.1 to 24.7) | 10/69 (14.5%, 8.1 to 24.7) | 11/69 (15.9%, 9.1 to 26.3) | 1/69 (1.4%, 0.3 to 7.8) | 0/69 (0.0%, 0.0 to 5.3) | 58/69 (84.1%, 73.7 to 90.9) | 70.2% (66.5 to 75.5; n 69) |
| 3 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 17/58 (29.3%, 19.2 to 42.0) | 0/58 (0.0%, 0.0 to 6.2) | 41/58 (70.7%, 58.0 to 80.8) | 21.0% (17.4 to 25.0; n 58) |
| 3 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 20/63 (31.7%, 21.6 to 44.0) | 0/63 (0.0%, -0.0 to 5.7) | 42/63 (66.7%, 54.4 to 77.1) | 11.1% (10.1 to 12.3; n 63) |
| 3 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 1/10 (10.0%, 1.8 to 40.4) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 57.1% (49.6 to 62.9; n 10) |
| 3 | L2 | -15 to +15 | 69 | 6/69 (8.7%, 4.0 to 17.7) | 6/69 (8.7%, 4.0 to 17.7) | 8/69 (11.6%, 6.0 to 21.2) | 4/69 (5.8%, 2.3 to 14.0) | 0/69 (0.0%, 0.0 to 5.3) | 59/69 (85.5%, 75.3 to 91.9) | 62.3% (44.4 to 67.2; n 69) |
| 3 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 21/58 (36.2%, 25.1 to 49.1) | 0/58 (0.0%, 0.0 to 6.2) | 36/58 (62.1%, 49.2 to 73.4) | 17.4% (15.5 to 21.1; n 58) |
| 3 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 17/63 (27.0%, 17.6 to 39.0) | 0/63 (0.0%, -0.0 to 5.7) | 44/63 (69.8%, 57.6 to 79.8) | 10.0% (8.8 to 11.8; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 2 | pooled | timeout, angle off 179, timeout, angle fine 116, fall 61, success 36, box_lost 6, box_tipped 2 |
| 2 | clean | timeout, angle off 87, timeout, angle fine 59, fall 34, success 15, box_lost 3, box_tipped 2 |
| 2 | L2 | timeout, angle off 92, timeout, angle fine 57, fall 27, success 21, box_lost 3 |
| 3 | pooled | timeout, angle off 157, timeout, angle fine 143, fall 80, success 16, box_lost 4 |
| 3 | clean | timeout, angle off 76, timeout, angle fine 75, fall 38, success 10, box_lost 1 |
| 3 | L2 | timeout, angle off 81, timeout, angle fine 68, fall 42, success 6, box_lost 3 |
