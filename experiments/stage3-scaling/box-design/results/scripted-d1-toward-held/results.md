# Scripted push baseline, steer toward: results (c-d1-toward-held)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:43:04 (`scripts/rl/run_scripted_baseline.py --tag c-d1-toward-held --ns 4 5 --noises clean --modes all held --workers 14 --steer toward --results-dir experiments/stage3-scaling/box-design/results/scripted-d1-toward-held`), commit `unknown`. Controller, steer `toward`: every duck forward action +1 (full speed), turn action -clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn the same way the box has to turn); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | clean | 200 | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 5/200 (2.5%, 1.1 to 5.7) | 51/200 (25.5%, 20.0 to 32.0) | 0/200 (0.0%, 0.0 to 1.9) | 145/200 (72.5%, 65.9 to 78.2) | 22.9% (17.1 to 33.8; n 200) |
| 5 | clean | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 79/200 (39.5%, 33.0 to 46.4) | 0/200 (0.0%, 0.0 to 1.9) | 114/200 (57.0%, 50.1 to 63.7) | 15.3% (11.7 to 21.6; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 50.0% (45.3 to 51.1; n 11) |
| 4 | clean | -15 to +15 | 70 | 2/70 (2.9%, 0.8 to 9.8) | 2/70 (2.9%, 0.8 to 9.8) | 5/70 (7.1%, 3.1 to 15.7) | 3/70 (4.3%, 1.5 to 11.9) | 0/70 (0.0%, 0.0 to 5.2) | 65/70 (92.9%, 84.3 to 96.9) | 65.1% (60.4 to 69.7; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 22/59 (37.3%, 26.1 to 50.0) | 0/59 (0.0%, 0.0 to 6.1) | 37/59 (62.7%, 50.0 to 73.9) | 18.4% (15.6 to 21.2; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 26/60 (43.3%, 31.6 to 55.9) | 0/60 (0.0%, -0.0 to 6.0) | 32/60 (53.3%, 40.9 to 65.4) | 9.9% (9.2 to 11.0; n 60) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 4/10 (40.0%, 16.8 to 68.7) | 0/10 (0.0%, -0.0 to 27.8) | 6/10 (60.0%, 31.3 to 83.2) | 35.0% (28.1 to 44.4; n 10) |
| 5 | clean | -15 to +15 | 69 | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 0/69 (0.0%, 0.0 to 5.3) | 4/69 (5.8%, 2.3 to 14.0) | 0/69 (0.0%, 0.0 to 5.3) | 65/69 (94.2%, 86.0 to 97.7) | 52.6% (46.7 to 58.5; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 31/58 (53.4%, 40.8 to 65.7) | 0/58 (0.0%, 0.0 to 6.2) | 22/58 (37.9%, 26.6 to 50.8) | 12.4% (10.3 to 15.5; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 40/63 (63.5%, 51.1 to 74.3) | 0/63 (0.0%, -0.0 to 5.7) | 21/63 (33.3%, 22.9 to 45.6) | 7.3% (6.8 to 8.6; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | clean | timeout, angle off 84, timeout, angle fine 61, fall 51, box_lost 2, success 2 |
| 5 | clean | timeout, angle off 83, fall 79, timeout, angle fine 31, box_lost 7 |

## One duck held still

The team should fail without one duck. Per held duck: task successes, cooperative successes and median progress; last column: starts where at least one team missing one duck reaches task success.

| N | start noise | held duck | starts | task success | cooperative success | falls | median progress | starts where a team missing one duck succeeds |
|---|---|---|---|---|---|---|---|---|
| 4 | clean | A | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 28/200 (14.0%, 9.9 to 19.5) | 18.1% (14.3 to 22.1; n 200) | 0/200 |
| 4 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 32/200 (16.0%, 11.6 to 21.7) | 9.6% (7.8 to 12.1; n 200) |  |
| 4 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 60/200 (30.0%, 24.1 to 36.7) | 6.4% (5.5 to 8.4; n 200) |  |
| 4 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 51/200 (25.5%, 20.0 to 32.0) | 10.4% (7.3 to 16.1; n 200) |  |
| 5 | clean | A | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 59/200 (29.5%, 23.6 to 36.2) | 15.2% (12.3 to 18.7; n 200) | 0/200 |
| 5 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 49/200 (24.5%, 19.1 to 30.9) | 8.1% (7.0 to 10.4; n 200) |  |
| 5 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 79/200 (39.5%, 33.0 to 46.4) | 7.7% (5.6 to 9.1; n 200) |  |
| 5 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 84/200 (42.0%, 35.4 to 48.9) | 5.7% (4.9 to 7.8; n 200) |  |
| 5 | clean | E | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 59/200 (29.5%, 23.6 to 36.2) | 8.2% (5.6 to 11.3; n 200) |  |
