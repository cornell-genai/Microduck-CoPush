# Scripted push baseline, steer toward: results (c-d2-toward)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:29:58 (`scripts/rl/run_scripted_baseline.py --tag c-d2-toward --ns 4 5 --noises clean L2 --modes all --workers 14 --steer toward --mass 4=1.20 5=1.50 --max-steps 4=75 5=75 --results-dir experiments/stage3-scaling/box-design/results/scripted-d2-toward`), commit `unknown`. Controller, steer `toward`: every duck forward action +1 (full speed), turn action -clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn the same way the box has to turn); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | pooled | 400 | 14/400 (3.5%, 2.1 to 5.8) | 14/400 (3.5%, 2.1 to 5.8) | 26/400 (6.5%, 4.5 to 9.4) | 18/400 (4.5%, 2.9 to 7.0) | 3/400 (0.8%, 0.3 to 2.2) | 365/400 (91.2%, 88.1 to 93.6) | 32.8% (29.2 to 35.7; n 400) |
| 4 | clean | 200 | 8/200 (4.0%, 2.0 to 7.7) | 8/200 (4.0%, 2.0 to 7.7) | 16/200 (8.0%, 5.0 to 12.6) | 3/200 (1.5%, 0.5 to 4.3) | 0/200 (0.0%, 0.0 to 1.9) | 189/200 (94.5%, 90.4 to 96.9) | 41.5% (35.2 to 58.2; n 200) |
| 4 | L2 | 200 | 6/200 (3.0%, 1.4 to 6.4) | 6/200 (3.0%, 1.4 to 6.4) | 10/200 (5.0%, 2.7 to 9.0) | 15/200 (7.5%, 4.6 to 12.0) | 3/200 (1.5%, 0.5 to 4.3) | 176/200 (88.0%, 82.8 to 91.8) | 24.9% (20.1 to 30.3; n 200) |
| 5 | pooled | 400 | 10/400 (2.5%, 1.4 to 4.5) | 10/400 (2.5%, 1.4 to 4.5) | 34/400 (8.5%, 6.1 to 11.6) | 27/400 (6.8%, 4.7 to 9.6) | 0/400 (0.0%, 0.0 to 1.0) | 363/400 (90.8%, 87.5 to 93.2) | 24.8% (21.8 to 31.5; n 400) |
| 5 | clean | 200 | 7/200 (3.5%, 1.7 to 7.0) | 7/200 (3.5%, 1.7 to 7.0) | 23/200 (11.5%, 7.8 to 16.7) | 14/200 (7.0%, 4.2 to 11.4) | 0/200 (0.0%, 0.0 to 1.9) | 179/200 (89.5%, 84.5 to 93.0) | 39.8% (32.1 to 56.2; n 200) |
| 5 | L2 | 200 | 3/200 (1.5%, 0.5 to 4.3) | 3/200 (1.5%, 0.5 to 4.3) | 11/200 (5.5%, 3.1 to 9.6) | 13/200 (6.5%, 3.8 to 10.8) | 0/200 (0.0%, 0.0 to 1.9) | 184/200 (92.0%, 87.4 to 95.0) | 17.2% (15.1 to 21.1; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | pooled | below -15 | 22 | 1/22 (4.5%, 0.8 to 21.8) | 1/22 (4.5%, 0.8 to 21.8) | 2/22 (9.1%, 2.5 to 27.8) | 1/22 (4.5%, 0.8 to 21.8) | 0/22 (0.0%, 0.0 to 14.9) | 20/22 (90.9%, 72.2 to 97.5) | 66.6% (63.5 to 70.6; n 22) |
| 4 | pooled | -15 to +15 | 140 | 13/140 (9.3%, 5.5 to 15.2) | 13/140 (9.3%, 5.5 to 15.2) | 21/140 (15.0%, 10.0 to 21.8) | 1/140 (0.7%, 0.1 to 3.9) | 0/140 (0.0%, 0.0 to 2.7) | 126/140 (90.0%, 83.9 to 93.9) | 75.5% (72.8 to 78.3; n 140) |
| 4 | pooled | +15 to +45 | 118 | 0/118 (0.0%, 0.0 to 3.2) | 0/118 (0.0%, 0.0 to 3.2) | 3/118 (2.5%, 0.9 to 7.2) | 9/118 (7.6%, 4.1 to 13.9) | 2/118 (1.7%, 0.5 to 6.0) | 107/118 (90.7%, 84.1 to 94.7) | 33.7% (30.5 to 35.5; n 118) |
| 4 | pooled | above +45 | 120 | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 0/120 (0.0%, -0.0 to 3.1) | 7/120 (5.8%, 2.9 to 11.6) | 1/120 (0.8%, 0.1 to 4.6) | 112/120 (93.3%, 87.4 to 96.6) | 12.8% (11.7 to 15.2; n 120) |
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 1/11 (9.1%, 1.6 to 37.7) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 64.2% (62.6 to 72.0; n 11) |
| 4 | clean | -15 to +15 | 70 | 8/70 (11.4%, 5.9 to 21.0) | 8/70 (11.4%, 5.9 to 21.0) | 13/70 (18.6%, 11.2 to 29.2) | 0/70 (0.0%, 0.0 to 5.2) | 0/70 (0.0%, 0.0 to 5.2) | 62/70 (88.6%, 79.0 to 94.1) | 80.1% (76.8 to 82.1; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 2/59 (3.4%, 0.9 to 11.5) | 3/59 (5.1%, 1.7 to 13.9) | 0/59 (0.0%, 0.0 to 6.1) | 56/59 (94.9%, 86.1 to 98.3) | 38.6% (35.4 to 43.0; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 60/60 (100.0%, 94.0 to 100.0) | 14.0% (11.9 to 19.0; n 60) |
| 4 | L2 | below -15 | 11 | 1/11 (9.1%, 1.6 to 37.7) | 1/11 (9.1%, 1.6 to 37.7) | 1/11 (9.1%, 1.6 to 37.7) | 1/11 (9.1%, 1.6 to 37.7) | 0/11 (0.0%, 0.0 to 25.9) | 9/11 (81.8%, 52.3 to 94.9) | 67.4% (62.5 to 71.8; n 11) |
| 4 | L2 | -15 to +15 | 70 | 5/70 (7.1%, 3.1 to 15.7) | 5/70 (7.1%, 3.1 to 15.7) | 8/70 (11.4%, 5.9 to 21.0) | 1/70 (1.4%, 0.3 to 7.7) | 0/70 (0.0%, 0.0 to 5.2) | 64/70 (91.4%, 82.5 to 96.0) | 65.9% (53.3 to 73.8; n 70) |
| 4 | L2 | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 1/59 (1.7%, 0.3 to 9.0) | 6/59 (10.2%, 4.7 to 20.5) | 2/59 (3.4%, 0.9 to 11.5) | 51/59 (86.4%, 75.5 to 93.0) | 24.2% (20.1 to 30.1; n 59) |
| 4 | L2 | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 7/60 (11.7%, 5.8 to 22.2) | 1/60 (1.7%, 0.3 to 8.9) | 52/60 (86.7%, 75.8 to 93.1) | 12.2% (8.6 to 13.8; n 60) |
| 5 | pooled | below -15 | 20 | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 0/20 (0.0%, -0.0 to 16.1) | 1/20 (5.0%, 0.9 to 23.6) | 0/20 (0.0%, -0.0 to 16.1) | 19/20 (95.0%, 76.4 to 99.1) | 61.5% (57.4 to 65.0; n 20) |
| 5 | pooled | -15 to +15 | 138 | 10/138 (7.2%, 4.0 to 12.8) | 10/138 (7.2%, 4.0 to 12.8) | 18/138 (13.0%, 8.4 to 19.7) | 1/138 (0.7%, 0.1 to 4.0) | 0/138 (0.0%, 0.0 to 2.7) | 127/138 (92.0%, 86.3 to 95.5) | 76.4% (73.7 to 77.8; n 138) |
| 5 | pooled | +15 to +45 | 116 | 0/116 (0.0%, 0.0 to 3.2) | 0/116 (0.0%, 0.0 to 3.2) | 14/116 (12.1%, 7.3 to 19.2) | 9/116 (7.8%, 4.1 to 14.1) | 0/116 (0.0%, 0.0 to 3.2) | 107/116 (92.2%, 85.9 to 95.9) | 27.9% (24.3 to 31.8; n 116) |
| 5 | pooled | above +45 | 126 | 0/126 (0.0%, -0.0 to 3.0) | 0/126 (0.0%, -0.0 to 3.0) | 2/126 (1.6%, 0.4 to 5.6) | 16/126 (12.7%, 8.0 to 19.6) | 0/126 (0.0%, -0.0 to 3.0) | 110/126 (87.3%, 80.4 to 92.0) | 9.7% (8.7 to 11.2; n 126) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 64.0% (60.6 to 66.8; n 10) |
| 5 | clean | -15 to +15 | 69 | 7/69 (10.1%, 5.0 to 19.5) | 7/69 (10.1%, 5.0 to 19.5) | 12/69 (17.4%, 10.2 to 28.0) | 1/69 (1.4%, 0.3 to 7.8) | 0/69 (0.0%, 0.0 to 5.3) | 61/69 (88.4%, 78.8 to 94.0) | 78.0% (75.2 to 80.8; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 10/58 (17.2%, 9.6 to 28.9) | 5/58 (8.6%, 3.7 to 18.6) | 0/58 (0.0%, 0.0 to 6.2) | 53/58 (91.4%, 81.4 to 96.3) | 35.9% (33.7 to 43.5; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 1/63 (1.6%, 0.3 to 8.5) | 8/63 (12.7%, 6.6 to 23.1) | 0/63 (0.0%, -0.0 to 5.7) | 55/63 (87.3%, 76.9 to 93.4) | 10.8% (9.3 to 14.6; n 63) |
| 5 | L2 | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 1/10 (10.0%, 1.8 to 40.4) | 0/10 (0.0%, -0.0 to 27.8) | 9/10 (90.0%, 59.6 to 98.2) | 50.7% (28.7 to 63.1; n 10) |
| 5 | L2 | -15 to +15 | 69 | 3/69 (4.3%, 1.5 to 12.0) | 3/69 (4.3%, 1.5 to 12.0) | 6/69 (8.7%, 4.0 to 17.7) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 66/69 (95.7%, 88.0 to 98.5) | 72.0% (60.1 to 76.5; n 69) |
| 5 | L2 | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 4/58 (6.9%, 2.7 to 16.4) | 4/58 (6.9%, 2.7 to 16.4) | 0/58 (0.0%, 0.0 to 6.2) | 54/58 (93.1%, 83.6 to 97.3) | 15.9% (13.1 to 22.0; n 58) |
| 5 | L2 | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 1/63 (1.6%, 0.3 to 8.5) | 8/63 (12.7%, 6.6 to 23.1) | 0/63 (0.0%, -0.0 to 5.7) | 55/63 (87.3%, 76.9 to 93.4) | 8.8% (7.0 to 10.5; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | pooled | timeout, angle fine 195, timeout, angle off 170, fall 18, success 14, box_tipped 3 |
| 4 | clean | timeout, angle fine 97, timeout, angle off 92, success 8, fall 3 |
| 4 | L2 | timeout, angle fine 98, timeout, angle off 78, fall 15, success 6, box_tipped 3 |
| 5 | pooled | timeout, angle off 194, timeout, angle fine 169, fall 27, success 10 |
| 5 | clean | timeout, angle off 97, timeout, angle fine 82, fall 14, success 7 |
| 5 | L2 | timeout, angle off 97, timeout, angle fine 87, fall 13, success 3 |
