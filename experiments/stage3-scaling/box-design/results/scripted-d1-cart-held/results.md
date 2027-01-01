# Scripted push baseline, steer cart: results (c-d1-cart-held)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 03:50:17 (`scripts/rl/run_scripted_baseline.py --tag c-d1-cart-held --ns 4 5 --noises clean --modes all held --workers 14 --steer cart --results-dir experiments/stage3-scaling/box-design/results/scripted-d1-cart-held`), commit `unknown`. Controller, steer `cart`: every duck forward action +1 (full speed), turn action +clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn opposite to the rotation the box needs); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | clean | 200 | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 6/200 (3.0%, 1.4 to 6.4) | 58/200 (29.0%, 23.2 to 35.6) | 0/200 (0.0%, 0.0 to 1.9) | 140/200 (70.0%, 63.3 to 75.9) | 24.7% (22.2 to 31.0; n 200) |
| 5 | clean | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 94/200 (47.0%, 40.2 to 53.9) | 0/200 (0.0%, 0.0 to 1.9) | 100/200 (50.0%, 43.1 to 56.9) | 18.9% (16.2 to 22.2; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 6/11 (54.5%, 28.0 to 78.7) | 0/11 (0.0%, 0.0 to 25.9) | 5/11 (45.5%, 21.3 to 72.0) | 27.9% (24.6 to 33.2; n 11) |
| 4 | clean | -15 to +15 | 70 | 2/70 (2.9%, 0.8 to 9.8) | 2/70 (2.9%, 0.8 to 9.8) | 6/70 (8.6%, 4.0 to 17.5) | 9/70 (12.9%, 6.9 to 22.7) | 0/70 (0.0%, 0.0 to 5.2) | 59/70 (84.3%, 74.0 to 91.0) | 53.7% (50.4 to 58.8; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 19/59 (32.2%, 21.7 to 44.9) | 0/59 (0.0%, 0.0 to 6.1) | 40/59 (67.8%, 55.1 to 78.3) | 24.1% (21.8 to 26.6; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 24/60 (40.0%, 28.6 to 52.6) | 0/60 (0.0%, -0.0 to 6.0) | 36/60 (60.0%, 47.4 to 71.4) | 8.0% (5.8 to 9.8; n 60) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 0/10 (0.0%, -0.0 to 27.8) | 2/10 (20.0%, 5.7 to 51.0) | 18.1% (14.8 to 22.0; n 10) |
| 5 | clean | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 23/69 (33.3%, 23.4 to 45.1) | 0/69 (0.0%, 0.0 to 5.3) | 45/69 (65.2%, 53.4 to 75.4) | 35.5% (33.3 to 39.0; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 31/58 (53.4%, 40.8 to 65.7) | 0/58 (0.0%, 0.0 to 6.2) | 24/58 (41.4%, 29.6 to 54.2) | 18.7% (17.4 to 21.0; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 34/63 (54.0%, 41.8 to 65.7) | 0/63 (0.0%, -0.0 to 5.7) | 29/63 (46.0%, 34.3 to 58.2) | 7.9% (6.2 to 9.9; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | clean | timeout, angle off 90, fall 58, timeout, angle fine 50, success 2 |
| 5 | clean | fall 94, timeout, angle off 60, timeout, angle fine 40, box_lost 6 |

## One duck held still

The team should fail without one duck. Per held duck: task successes, cooperative successes and median progress; last column: starts where at least one team missing one duck reaches task success.

| N | start noise | held duck | starts | task success | cooperative success | falls | median progress | starts where a team missing one duck succeeds |
|---|---|---|---|---|---|---|---|---|
| 4 | clean | A | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 63/200 (31.5%, 25.5 to 38.2) | 9.9% (8.3 to 12.2; n 200) | 0/200 |
| 4 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 75/200 (37.5%, 31.1 to 44.4) | 7.9% (6.9 to 10.3; n 200) |  |
| 4 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 65/200 (32.5%, 26.4 to 39.3) | 10.2% (8.6 to 12.8; n 200) |  |
| 4 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 43/200 (21.5%, 16.4 to 27.7) | 19.5% (18.0 to 21.6; n 200) |  |
| 5 | clean | A | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 110/200 (55.0%, 48.1 to 61.7) | 8.4% (7.1 to 10.0; n 200) | 0/200 |
| 5 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 98/200 (49.0%, 42.2 to 55.9) | 7.9% (6.9 to 10.0; n 200) |  |
| 5 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 98/200 (49.0%, 42.2 to 55.9) | 6.9% (5.9 to 8.4; n 200) |  |
| 5 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 92/200 (46.0%, 39.2 to 52.9) | 9.9% (8.6 to 11.1; n 200) |  |
| 5 | clean | E | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 90/200 (45.0%, 38.3 to 51.9) | 15.6% (14.2 to 16.9; n 200) |  |
