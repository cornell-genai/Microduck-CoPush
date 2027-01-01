# Box design comparison: open-loop speeds and step limits (mixed build, superseded)

**Superseded by `openloop.json` and `openloop.md`. Kept for the record.** These numbers were measured with the simulator
built at the config's mass and the run's mass set at reset, which leaves MuJoCo's compile-time weights (the box's
`body_invweight0`) at the build mass. Design 1 rows (run at the config mass) are unaffected. Design 2 rows are affected:
they ran 0.30 kg per duck in a simulator built at the Design 1 mass (at N = 2 both designs are 0.60 kg, so that row is
unaffected). `openloop_mixed_build.json` is the same measurement, unchanged. The cause is written up in
`speed_mismatch_cause.md`.

Made 2027-01-01 by `scripts/rl/box_design.py openloop` (tag `pod`), 10 runs per cell, 10 s (50 control steps) per run, 14 workers.
Machine: Linux-6.8.0-147-generic-x86_64-with-glibc2.39 (x86_64), python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128.

Design 1 is the current Stage 3 box (the mass and step limit in the N config). Design 2 is a constant load of 0.30 kg of box per duck. Every duck is commanded full forward with no turn; "missing one" is the fastest of the runs with one duck held still. Speeds are in mm per control step (0.2 s).

## Speeds and step limits

| N | design | mass | kg per duck | all ducks | missing one (held duck) | ratio | at most half | step limit used | limit from the formula |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.45 kg | 0.45 | 6.87 | 0.00 (A) | 0.0 | yes | 115 (config) | 128 |
| 1 | 2 | 0.30 kg | 0.30 | 10.97 | 0.00 (A) | 0.0 | yes | 80 (formula) | 80 |
| 2 | 1 | 0.60 kg | 0.30 | 7.64 | 3.53 (B) | 0.4623 | yes | 130 (config) | 115 |
| 2 | 2 | 0.60 kg | 0.30 | 7.64 | 3.53 (B) | 0.4623 | yes | 115 (formula) | 115 |
| 3 | 1 | 1.20 kg | 0.40 | 7.76 | 3.24 (A) | 0.418 | yes | 117 (config) | 113 |
| 3 | 2 | 0.90 kg | 0.30 | 10.38 | 6.04 (A) | 0.5814 | no | 85 (formula) | 85 |
| 4 | 1 | 1.80 kg | 0.45 | 6.18 | 3.18 (D) | 0.514 | no | 135 (config) | 142 |
| 4 | 2 | 1.20 kg | 0.30 | 11.22 | 7.53 (A) | 0.6711 | no | 78 (formula) | 78 |
| 5 | 1 | 2.70 kg | 0.54 | 3.71 | 1.71 (E) | 0.4602 | yes | 198 (config) | 236 |
| 5 | 2 | 1.50 kg | 0.30 | 11.21 | 8.46 (E) | 0.7545 | no | 78 (formula) | 78 |

## The window: what the team missing one duck covers within the step limit

The window holds when that distance is at most 0.7 x the 10th-percentile entry distance.

| N | design | step limit | missing one covers | allowed (0.7 x p10) | window |
|---|---|---|---|---|---|
| 1 | 1 | 115 (config) | 0.0 m | 0.3104 m | holds |
| 1 | 1 | 128 (formula) | 0.0 m | 0.3104 m | holds |
| 1 | 2 | 80 (formula) | 0.0 m | 0.3104 m | holds |
| 2 | 1 | 130 (config) | 0.459 m | 0.3104 m | fails |
| 2 | 1 | 115 (formula) | 0.4061 m | 0.3104 m | fails |
| 2 | 2 | 115 (formula) | 0.4061 m | 0.3104 m | fails |
| 3 | 1 | 117 (config) | 0.3794 m | 0.3104 m | fails |
| 3 | 1 | 113 (formula) | 0.3665 m | 0.3104 m | fails |
| 3 | 2 | 85 (formula) | 0.5131 m | 0.3104 m | fails |
| 4 | 1 | 135 (config) | 0.429 m | 0.3104 m | fails |
| 4 | 1 | 142 (formula) | 0.4513 m | 0.3104 m | fails |
| 4 | 2 | 78 (formula) | 0.5873 m | 0.3104 m | fails |
| 5 | 1 | 198 (config) | 0.3378 m | 0.3104 m | fails |
| 5 | 1 | 236 (formula) | 0.4026 m | 0.3104 m | fails |
| 5 | 2 | 78 (formula) | 0.6598 m | 0.3104 m | fails |

Entry distances (m) of the first 200 test poses: N = 1: p10 0.4435, p50 0.5623, p90 0.6723; N = 2: p10 0.4435, p50 0.5623, p90 0.6723; N = 3: p10 0.4435, p50 0.5623, p90 0.6723; N = 4: p10 0.4435, p50 0.5623, p90 0.6723; N = 5: p10 0.4435, p50 0.5623, p90 0.6723.

## Design 1 against the speeds recorded before

The earlier speeds (`experiments/stage3-scaling/results/speeds_n{N}.json`, 2026-12-30) were measured on macOS-27.2.1-arm64-arm-64bit (arm64); the new ones on the machine above.

| N | mass | all ducks: before | now | change | missing one: before | now | formula limit: before | now |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.45 kg | 7.64 | 6.87 | -10.1% | 0.00 (A) | 0.00 (A) | 115 | 128 |
| 1 | 0.30 kg | 11.59 | 10.97 | -5.3% | 0.00 (A) | 0.00 (A) | 76 | 80 |
| 2 | 0.60 kg | 7.66 | 7.64 | -0.3% | 3.61 (B) | 3.53 (B) | 115 | 115 |
| 2 | 0.60 kg | 7.66 | 7.64 | -0.3% | 3.61 (B) | 3.53 (B) | 115 | 115 |
| 3 | 1.20 kg | 7.52 | 7.76 | +3.1% | 3.34 (A) | 3.24 (A) | 117 | 113 |
| 3 | 0.90 kg | 10.44 | 10.38 | -0.6% | 6.12 (A) | 6.04 (A) | 84 | 85 |
| 4 | 1.80 kg | 6.52 | 6.18 | -5.2% | 3.26 (D) | 3.18 (D) | 135 | 142 |
| 5 | 2.70 kg | 4.42 | 3.71 | -16.1% | 1.98 (E) | 1.71 (E) | 198 | 236 |

## Every cell

| N | design | mass | mode | runs | speed mean (mm/step) | sd | speed mean (m/step) | sd | travel mean (m) | falls | how the runs ended |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.45 kg | all | 10 | 6.869 | 0.487 | 0.006869 | 0.000487 | 0.3435 | 0 | timeout 10 |
| 1 | 1 | 0.45 kg | hold_a | 10 | 0.000 | 0.000 | 0.000000 | 0.000000 | 0.0000 | 0 | timeout 10 |
| 1 | 2 | 0.30 kg | all | 10 | 10.968 | 0.821 | 0.010968 | 0.000821 | 0.5484 | 0 | timeout 10 |
| 1 | 2 | 0.30 kg | hold_a | 10 | 0.000 | 0.000 | 0.000000 | 0.000000 | 0.0000 | 0 | timeout 10 |
| 2 | 1 | 0.60 kg | all | 10 | 7.638 | 1.548 | 0.007638 | 0.001548 | 0.3819 | 0 | timeout 10 |
| 2 | 1 | 0.60 kg | hold_a | 10 | 3.459 | 0.220 | 0.003459 | 0.000220 | 0.1730 | 0 | timeout 10 |
| 2 | 1 | 0.60 kg | hold_b | 10 | 3.531 | 0.138 | 0.003531 | 0.000138 | 0.1765 | 0 | timeout 10 |
| 2 | 2 | 0.60 kg | all | 10 | 7.638 | 1.548 | 0.007638 | 0.001548 | 0.3819 | 0 | timeout 10 |
| 2 | 2 | 0.60 kg | hold_a | 10 | 3.459 | 0.220 | 0.003459 | 0.000220 | 0.1730 | 0 | timeout 10 |
| 2 | 2 | 0.60 kg | hold_b | 10 | 3.531 | 0.138 | 0.003531 | 0.000138 | 0.1765 | 0 | timeout 10 |
| 3 | 1 | 1.20 kg | all | 10 | 7.759 | 0.422 | 0.007759 | 0.000422 | 0.3879 | 0 | timeout 10 |
| 3 | 1 | 1.20 kg | hold_a | 10 | 3.243 | 0.638 | 0.003243 | 0.000638 | 0.1622 | 0 | timeout 10 |
| 3 | 1 | 1.20 kg | hold_b | 10 | 3.171 | 0.848 | 0.003171 | 0.000848 | 0.1585 | 0 | timeout 10 |
| 3 | 1 | 1.20 kg | hold_c | 10 | 3.062 | 0.732 | 0.003062 | 0.000732 | 0.1531 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | all | 10 | 10.381 | 2.325 | 0.010381 | 0.002325 | 0.5191 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_a | 10 | 6.036 | 0.418 | 0.006036 | 0.000418 | 0.3018 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_b | 10 | 5.221 | 1.307 | 0.005221 | 0.001307 | 0.2610 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_c | 10 | 6.002 | 0.147 | 0.006002 | 0.000147 | 0.3001 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | all | 10 | 6.183 | 0.997 | 0.006183 | 0.000997 | 0.3091 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_a | 10 | 3.042 | 0.671 | 0.003042 | 0.000671 | 0.1521 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_b | 10 | 2.522 | 1.192 | 0.002522 | 0.001192 | 0.1261 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_c | 10 | 2.728 | 1.111 | 0.002729 | 0.001111 | 0.1364 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_d | 10 | 3.178 | 0.685 | 0.003178 | 0.000685 | 0.1589 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | all | 10 | 11.221 | 1.223 | 0.011221 | 0.001223 | 0.5611 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_a | 10 | 7.530 | 0.509 | 0.007530 | 0.000509 | 0.3765 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_b | 10 | 7.225 | 0.909 | 0.007225 | 0.000909 | 0.3612 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_c | 10 | 7.459 | 0.705 | 0.007459 | 0.000705 | 0.3729 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_d | 10 | 7.451 | 0.931 | 0.007451 | 0.000931 | 0.3726 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | all | 10 | 3.707 | 1.131 | 0.003707 | 0.001131 | 0.1854 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_a | 10 | 1.693 | 0.586 | 0.001693 | 0.000586 | 0.0847 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_b | 10 | 1.542 | 0.599 | 0.001542 | 0.000599 | 0.0771 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_c | 10 | 1.496 | 0.628 | 0.001496 | 0.000628 | 0.0748 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_d | 10 | 1.514 | 0.678 | 0.001514 | 0.000678 | 0.0757 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_e | 10 | 1.706 | 0.568 | 0.001706 | 0.000568 | 0.0853 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | all | 10 | 11.212 | 1.467 | 0.011212 | 0.001467 | 0.5606 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_a | 10 | 8.397 | 0.739 | 0.008397 | 0.000739 | 0.4199 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_b | 10 | 8.011 | 0.778 | 0.008011 | 0.000778 | 0.4005 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_c | 10 | 8.092 | 1.002 | 0.008092 | 0.001002 | 0.4046 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_d | 10 | 7.881 | 2.351 | 0.007881 | 0.002351 | 0.3940 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_e | 10 | 8.459 | 0.941 | 0.008459 | 0.000941 | 0.4229 | 0 | timeout 10 |

"timeout" means the run reached its last step (the run's own step count is its limit); "fell" or "box lost" means it ended early, and the speed is then travel divided by the steps that ran.
