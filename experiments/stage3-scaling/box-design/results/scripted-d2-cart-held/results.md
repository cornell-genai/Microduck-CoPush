# Scripted push baseline, steer cart: results (c-d2-cart-held)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:20:30 (`scripts/rl/run_scripted_baseline.py --tag c-d2-cart-held --ns 4 5 --noises clean --modes all held --workers 14 --steer cart --mass 4=1.20 5=1.50 --max-steps 4=75 5=75 --results-dir experiments/stage3-scaling/box-design/results/scripted-d2-cart-held`), commit `unknown`. Controller, steer `cart`: every duck forward action +1 (full speed), turn action +clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn opposite to the rotation the box needs); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | clean | 200 | 20/200 (10.0%, 6.6 to 14.9) | 20/200 (10.0%, 6.6 to 14.9) | 33/200 (16.5%, 12.0 to 22.3) | 6/200 (3.0%, 1.4 to 6.4) | 0/200 (0.0%, 0.0 to 1.9) | 174/200 (87.0%, 81.6 to 91.0) | 40.7% (31.9 to 51.2; n 200) |
| 5 | clean | 200 | 32/200 (16.0%, 11.6 to 21.7) | 32/200 (16.0%, 11.6 to 21.7) | 51/200 (25.5%, 20.0 to 32.0) | 11/200 (5.5%, 3.1 to 9.6) | 0/200 (0.0%, 0.0 to 1.9) | 157/200 (78.5%, 72.3 to 83.6) | 42.3% (35.0 to 52.6; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 52.9% (45.6 to 62.6; n 11) |
| 4 | clean | -15 to +15 | 70 | 17/70 (24.3%, 15.8 to 35.5) | 17/70 (24.3%, 15.8 to 35.5) | 22/70 (31.4%, 21.8 to 43.0) | 1/70 (1.4%, 0.3 to 7.7) | 0/70 (0.0%, 0.0 to 5.2) | 52/70 (74.3%, 63.0 to 83.1) | 77.2% (74.0 to 80.0; n 70) |
| 4 | clean | +15 to +45 | 59 | 3/59 (5.1%, 1.7 to 13.9) | 3/59 (5.1%, 1.7 to 13.9) | 11/59 (18.6%, 10.7 to 30.4) | 1/59 (1.7%, 0.3 to 9.0) | 0/59 (0.0%, 0.0 to 6.1) | 55/59 (93.2%, 83.8 to 97.3) | 33.3% (27.6 to 37.4; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 4/60 (6.7%, 2.6 to 15.9) | 0/60 (0.0%, -0.0 to 6.0) | 56/60 (93.3%, 84.1 to 97.4) | -5.5% (-12.4 to 2.4; n 60) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 58.1% (49.6 to 61.3; n 10) |
| 5 | clean | -15 to +15 | 69 | 21/69 (30.4%, 20.8 to 42.1) | 21/69 (30.4%, 20.8 to 42.1) | 23/69 (33.3%, 23.4 to 45.1) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 48/69 (69.6%, 57.9 to 79.2) | 77.9% (75.1 to 81.8; n 69) |
| 5 | clean | +15 to +45 | 58 | 11/58 (19.0%, 10.9 to 30.9) | 11/58 (19.0%, 10.9 to 30.9) | 28/58 (48.3%, 35.9 to 60.8) | 4/58 (6.9%, 2.7 to 16.4) | 0/58 (0.0%, 0.0 to 6.2) | 43/58 (74.1%, 61.6 to 83.7) | 38.4% (33.4 to 48.0; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 7/63 (11.1%, 5.5 to 21.2) | 0/63 (0.0%, -0.0 to 5.7) | 56/63 (88.9%, 78.8 to 94.5) | -7.0% (-17.9 to -0.8; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | clean | timeout, angle off 142, timeout, angle fine 32, success 20, fall 6 |
| 5 | clean | timeout, angle off 125, success 32, timeout, angle fine 32, fall 11 |

## One duck held still

The team should fail without one duck. Per held duck: task successes, cooperative successes and median progress; last column: starts where at least one team missing one duck reaches task success.

| N | start noise | held duck | starts | task success | cooperative success | falls | median progress | starts where a team missing one duck succeeds |
|---|---|---|---|---|---|---|---|---|
| 4 | clean | A | 200 | 1/200 (0.5%, 0.1 to 2.8) | 0/200 (0.0%, 0.0 to 1.9) | 17/200 (8.5%, 5.4 to 13.2) | 26.0% (18.5 to 33.1; n 200) | 11/200 |
| 4 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 12/200 (6.0%, 3.5 to 10.2) | 26.4% (20.8 to 31.9; n 200) |  |
| 4 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 9/200 (4.5%, 2.4 to 8.3) | 27.8% (24.4 to 32.7; n 200) |  |
| 4 | clean | D | 200 | 10/200 (5.0%, 2.7 to 9.0) | 0/200 (0.0%, 0.0 to 1.9) | 7/200 (3.5%, 1.7 to 7.0) | 40.3% (34.8 to 44.6; n 200) |  |
| 5 | clean | A | 200 | 12/200 (6.0%, 3.5 to 10.2) | 0/200 (0.0%, 0.0 to 1.9) | 6/200 (3.0%, 1.4 to 6.4) | 35.7% (24.3 to 45.0; n 200) | 28/200 |
| 5 | clean | B | 200 | 3/200 (1.5%, 0.5 to 4.3) | 0/200 (0.0%, 0.0 to 1.9) | 7/200 (3.5%, 1.7 to 7.0) | 38.3% (28.8 to 49.4; n 200) |  |
| 5 | clean | C | 200 | 3/200 (1.5%, 0.5 to 4.3) | 0/200 (0.0%, 0.0 to 1.9) | 10/200 (5.0%, 2.7 to 9.0) | 36.9% (31.7 to 47.0; n 200) |  |
| 5 | clean | D | 200 | 1/200 (0.5%, 0.1 to 2.8) | 0/200 (0.0%, 0.0 to 1.9) | 1/200 (0.5%, 0.1 to 2.8) | 39.2% (35.5 to 46.1; n 200) |  |
| 5 | clean | E | 200 | 16/200 (8.0%, 5.0 to 12.6) | 0/200 (0.0%, 0.0 to 1.9) | 5/200 (2.5%, 1.1 to 5.7) | 47.3% (41.2 to 51.4; n 200) |  |
