# Scripted push baseline, steer toward: results (c-d2-toward-held)

Made by `scripts/rl/run_scripted_baseline.py` on 2027-01-01 04:33:35 (`scripts/rl/run_scripted_baseline.py --tag c-d2-toward-held --ns 4 5 --noises clean --modes all held --workers 14 --steer toward --mass 4=1.20 5=1.50 --max-steps 4=75 5=75 --results-dir experiments/stage3-scaling/box-design/results/scripted-d2-toward-held`), commit `unknown`. Controller, steer `toward`: every duck forward action +1 (full speed), turn action -clip(turn_needed_deg / gain_deg, -1, 1) with gain_deg 30 (a negative turn action is a clockwise yaw rate, so the ducks turn the same way the box has to turn); nothing is learned. Set: `checks`; the start noise named in each row is applied to the ducks.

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
| 4 | clean | 200 | 8/200 (4.0%, 2.0 to 7.7) | 8/200 (4.0%, 2.0 to 7.7) | 16/200 (8.0%, 5.0 to 12.6) | 3/200 (1.5%, 0.5 to 4.3) | 0/200 (0.0%, 0.0 to 1.9) | 189/200 (94.5%, 90.4 to 96.9) | 41.5% (35.2 to 58.2; n 200) |
| 5 | clean | 200 | 7/200 (3.5%, 1.7 to 7.0) | 7/200 (3.5%, 1.7 to 7.0) | 23/200 (11.5%, 7.8 to 16.7) | 14/200 (7.0%, 4.2 to 11.4) | 0/200 (0.0%, 0.0 to 1.9) | 179/200 (89.5%, 84.5 to 93.0) | 39.8% (32.1 to 56.2; n 200) |

## All ducks active, by turn needed

| N | start noise | turn needed | starts | task success | cooperative success | centre rule | falls | box tipped | timeouts | median progress |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | clean | below -15 | 11 | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 1/11 (9.1%, 1.6 to 37.7) | 0/11 (0.0%, 0.0 to 25.9) | 0/11 (0.0%, 0.0 to 25.9) | 11/11 (100.0%, 74.1 to 100.0) | 64.2% (62.6 to 72.0; n 11) |
| 4 | clean | -15 to +15 | 70 | 8/70 (11.4%, 5.9 to 21.0) | 8/70 (11.4%, 5.9 to 21.0) | 13/70 (18.6%, 11.2 to 29.2) | 0/70 (0.0%, 0.0 to 5.2) | 0/70 (0.0%, 0.0 to 5.2) | 62/70 (88.6%, 79.0 to 94.1) | 80.1% (76.8 to 82.1; n 70) |
| 4 | clean | +15 to +45 | 59 | 0/59 (0.0%, 0.0 to 6.1) | 0/59 (0.0%, 0.0 to 6.1) | 2/59 (3.4%, 0.9 to 11.5) | 3/59 (5.1%, 1.7 to 13.9) | 0/59 (0.0%, 0.0 to 6.1) | 56/59 (94.9%, 86.1 to 98.3) | 38.6% (35.4 to 43.0; n 59) |
| 4 | clean | above +45 | 60 | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 0/60 (0.0%, -0.0 to 6.0) | 60/60 (100.0%, 94.0 to 100.0) | 14.0% (11.9 to 19.0; n 60) |
| 5 | clean | below -15 | 10 | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 0/10 (0.0%, -0.0 to 27.8) | 10/10 (100.0%, 72.2 to 100.0) | 64.0% (60.6 to 66.8; n 10) |
| 5 | clean | -15 to +15 | 69 | 7/69 (10.1%, 5.0 to 19.5) | 7/69 (10.1%, 5.0 to 19.5) | 12/69 (17.4%, 10.2 to 28.0) | 1/69 (1.4%, 0.3 to 7.8) | 0/69 (0.0%, 0.0 to 5.3) | 61/69 (88.4%, 78.8 to 94.0) | 78.0% (75.2 to 80.8; n 69) |
| 5 | clean | +15 to +45 | 58 | 0/58 (0.0%, 0.0 to 6.2) | 0/58 (0.0%, 0.0 to 6.2) | 10/58 (17.2%, 9.6 to 28.9) | 5/58 (8.6%, 3.7 to 18.6) | 0/58 (0.0%, 0.0 to 6.2) | 53/58 (91.4%, 81.4 to 96.3) | 35.9% (33.7 to 43.5; n 58) |
| 5 | clean | above +45 | 63 | 0/63 (0.0%, -0.0 to 5.7) | 0/63 (0.0%, -0.0 to 5.7) | 1/63 (1.6%, 0.3 to 8.5) | 8/63 (12.7%, 6.6 to 23.1) | 0/63 (0.0%, -0.0 to 5.7) | 55/63 (87.3%, 76.9 to 93.4) | 10.8% (9.3 to 14.6; n 63) |

## How episodes ended (all ducks active)

| N | start noise | endings |
|---|---|---|
| 4 | clean | timeout, angle fine 97, timeout, angle off 92, success 8, fall 3 |
| 5 | clean | timeout, angle off 97, timeout, angle fine 82, fall 14, success 7 |

## One duck held still

The team should fail without one duck. Per held duck: task successes, cooperative successes and median progress; last column: starts where at least one team missing one duck reaches task success.

| N | start noise | held duck | starts | task success | cooperative success | falls | median progress | starts where a team missing one duck succeeds |
|---|---|---|---|---|---|---|---|---|
| 4 | clean | A | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 38.1% (29.9 to 45.1; n 200) | 0/200 |
| 4 | clean | B | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 12/200 (6.0%, 3.5 to 10.2) | 27.8% (21.0 to 34.4; n 200) |  |
| 4 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 23/200 (11.5%, 7.8 to 16.7) | 21.6% (16.2 to 30.9; n 200) |  |
| 4 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 34/200 (17.0%, 12.4 to 22.8) | 28.3% (18.5 to 48.0; n 200) |  |
| 5 | clean | A | 200 | 8/200 (4.0%, 2.0 to 7.7) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 41.0% (34.0 to 54.4; n 200) | 8/200 |
| 5 | clean | B | 200 | 1/200 (0.5%, 0.1 to 2.8) | 0/200 (0.0%, 0.0 to 1.9) | 8/200 (4.0%, 2.0 to 7.7) | 33.5% (26.9 to 45.8; n 200) |  |
| 5 | clean | C | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 32/200 (16.0%, 11.6 to 21.7) | 28.4% (21.8 to 39.2; n 200) |  |
| 5 | clean | D | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 28/200 (14.0%, 9.9 to 19.5) | 33.0% (23.7 to 44.1; n 200) |  |
| 5 | clean | E | 200 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 16/200 (8.0%, 5.0 to 12.6) | 33.5% (25.8 to 55.1; n 200) |  |
