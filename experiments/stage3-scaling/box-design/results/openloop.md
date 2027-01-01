# Box design comparison: open-loop speeds and step limits

Made 2027-01-01 by `scripts/rl/box_design.py openloop` (tag `pod-built`), 10 runs per cell, 10 s (50 control steps) per run, 14 workers.
Machine: Linux-6.8.0-147-generic-x86_64-with-glibc2.39 (x86_64), python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128.

Every run's simulator is built at the run's box mass (`built_at_mass_kg` in the JSON), and the worker checks the compiled weight against it. The earlier output, built at the config's mass, is `openloop_mixed_build.md`.

Design 1 is the current Stage 3 box (the mass and step limit in the N config). Design 2 is a constant load of 0.30 kg of box per duck. Every duck is commanded full forward with no turn; "missing one" is the fastest of the runs with one duck held still. Speeds are in mm per control step (0.2 s).

## Speeds and step limits

| N | design | mass | kg per duck | all ducks | missing one (held duck) | ratio | at most half | step limit used | limit from the formula |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.45 kg | 0.45 | 6.87 | 0.00 (A) | 0.0 | yes | 115 (config) | 128 |
| 1 | 2 | 0.30 kg | 0.30 | 11.62 | 0.00 (A) | 0.0 | yes | 76 (formula) | 76 |
| 2 | 1 | 0.60 kg | 0.30 | 7.64 | 3.53 (B) | 0.4623 | yes | 130 (config) | 115 |
| 2 | 2 | 0.60 kg | 0.30 | 7.64 | 3.53 (B) | 0.4623 | yes | 115 (formula) | 115 |
| 3 | 1 | 1.20 kg | 0.40 | 7.76 | 3.24 (A) | 0.418 | yes | 117 (config) | 113 |
| 3 | 2 | 0.90 kg | 0.30 | 10.45 | 6.17 (C) | 0.59 | no | 84 (formula) | 84 |
| 4 | 1 | 1.80 kg | 0.45 | 6.18 | 3.18 (D) | 0.514 | no | 135 (config) | 142 |
| 4 | 2 | 1.20 kg | 0.30 | 11.75 | 7.76 (A) | 0.6603 | no | 75 (formula) | 75 |
| 5 | 1 | 2.70 kg | 0.54 | 3.71 | 1.71 (E) | 0.4602 | yes | 198 (config) | 236 |
| 5 | 2 | 1.50 kg | 0.30 | 11.77 | 9.01 (E) | 0.7655 | no | 75 (formula) | 75 |

## The window: what the team missing one duck covers within the step limit

The window holds when that distance is at most 0.7 x the 10th-percentile entry distance.

| N | design | step limit | missing one covers | allowed (0.7 x p10) | window |
|---|---|---|---|---|---|
| 1 | 1 | 115 (config) | 0.0 m | 0.3104 m | holds |
| 1 | 1 | 128 (formula) | 0.0 m | 0.3104 m | holds |
| 1 | 2 | 76 (formula) | 0.0 m | 0.3104 m | holds |
| 2 | 1 | 130 (config) | 0.459 m | 0.3104 m | fails |
| 2 | 1 | 115 (formula) | 0.4061 m | 0.3104 m | fails |
| 2 | 2 | 115 (formula) | 0.4061 m | 0.3104 m | fails |
| 3 | 1 | 117 (config) | 0.3794 m | 0.3104 m | fails |
| 3 | 1 | 113 (formula) | 0.3665 m | 0.3104 m | fails |
| 3 | 2 | 84 (formula) | 0.5179 m | 0.3104 m | fails |
| 4 | 1 | 135 (config) | 0.429 m | 0.3104 m | fails |
| 4 | 1 | 142 (formula) | 0.4513 m | 0.3104 m | fails |
| 4 | 2 | 75 (formula) | 0.5817 m | 0.3104 m | fails |
| 5 | 1 | 198 (config) | 0.3378 m | 0.3104 m | fails |
| 5 | 1 | 236 (formula) | 0.4026 m | 0.3104 m | fails |
| 5 | 2 | 75 (formula) | 0.6755 m | 0.3104 m | fails |

Entry distances (m) of the first 200 test poses: N = 1: p10 0.4435, p50 0.5623, p90 0.6723; N = 2: p10 0.4435, p50 0.5623, p90 0.6723; N = 3: p10 0.4435, p50 0.5623, p90 0.6723; N = 4: p10 0.4435, p50 0.5623, p90 0.6723; N = 5: p10 0.4435, p50 0.5623, p90 0.6723.

## Step limits from the re-measured speeds

At each N's config mass: the step limit in the config, the all-duck speed measured now and the limit the formula gives from it, and the speed recorded on 2026-12-30 (`experiments/stage3-scaling/results/speeds_n{N}.json`) with the limit it gave.

| N | config mass | config limit | all ducks now | formula limit now | all ducks 2026-12-30 | limit it gave | simulator built at, 2026-12-30 |
|---|---|---|---|---|---|---|---|
| 1 | 0.45 kg | 115 | 6.87 | 128 | 7.64 | 115 | 0.30 kg |
| 2 | 0.60 kg | 130 | 7.64 | 115 | 7.66 | 115 | 0.60 kg |
| 3 | 1.20 kg | 117 | 7.76 | 113 | 7.52 | 117 | 1.00 kg |
| 4 | 1.80 kg | 135 | 6.18 | 142 | 6.52 | 135 | 1.40 kg |
| 5 | 2.70 kg | 198 | 3.71 | 236 | 4.42 | 198 | 1.80 kg |

Cause of the difference: the 2026-12-30 runs were made with the simulator built at an earlier config mass (0.30, 0.60, 1.00, 1.40, 1.80 kg at N = 1 to 5) and the run's mass set at reset, which leaves MuJoCo's compile-time weights at the build mass. Now the simulator is built at the run's mass. The reproduction is in `speed_mismatch_cause.md`.

## Every cell

| N | design | mass | mode | runs | speed mean (mm/step) | sd | speed mean (m/step) | sd | travel mean (m) | falls | how the runs ended |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.45 kg | all | 10 | 6.869 | 0.487 | 0.006869 | 0.000487 | 0.3435 | 0 | timeout 10 |
| 1 | 1 | 0.45 kg | hold_a | 10 | 0.000 | 0.000 | 0.000000 | 0.000000 | 0.0000 | 0 | timeout 10 |
| 1 | 2 | 0.30 kg | all | 10 | 11.625 | 0.896 | 0.011625 | 0.000896 | 0.5813 | 0 | timeout 10 |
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
| 3 | 2 | 0.90 kg | all | 10 | 10.450 | 1.230 | 0.010450 | 0.001230 | 0.5225 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_a | 10 | 6.065 | 0.398 | 0.006065 | 0.000398 | 0.3032 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_b | 10 | 5.415 | 1.045 | 0.005415 | 0.001045 | 0.2707 | 0 | timeout 10 |
| 3 | 2 | 0.90 kg | hold_c | 10 | 6.166 | 0.311 | 0.006166 | 0.000311 | 0.3083 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | all | 10 | 6.183 | 0.997 | 0.006183 | 0.000997 | 0.3091 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_a | 10 | 3.042 | 0.671 | 0.003042 | 0.000671 | 0.1521 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_b | 10 | 2.522 | 1.192 | 0.002522 | 0.001192 | 0.1261 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_c | 10 | 2.728 | 1.111 | 0.002729 | 0.001111 | 0.1364 | 0 | timeout 10 |
| 4 | 1 | 1.80 kg | hold_d | 10 | 3.178 | 0.685 | 0.003178 | 0.000685 | 0.1589 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | all | 10 | 11.746 | 0.605 | 0.011746 | 0.000605 | 0.5873 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_a | 10 | 7.756 | 0.398 | 0.007756 | 0.000398 | 0.3878 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_b | 10 | 7.504 | 0.855 | 0.007504 | 0.000855 | 0.3752 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_c | 10 | 7.435 | 0.980 | 0.007435 | 0.000980 | 0.3718 | 0 | timeout 10 |
| 4 | 2 | 1.20 kg | hold_d | 10 | 7.706 | 0.858 | 0.007706 | 0.000858 | 0.3853 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | all | 10 | 3.707 | 1.131 | 0.003707 | 0.001131 | 0.1854 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_a | 10 | 1.693 | 0.586 | 0.001693 | 0.000586 | 0.0847 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_b | 10 | 1.542 | 0.599 | 0.001542 | 0.000599 | 0.0771 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_c | 10 | 1.496 | 0.628 | 0.001496 | 0.000628 | 0.0748 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_d | 10 | 1.514 | 0.678 | 0.001514 | 0.000678 | 0.0757 | 0 | timeout 10 |
| 5 | 1 | 2.70 kg | hold_e | 10 | 1.706 | 0.568 | 0.001706 | 0.000568 | 0.0853 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | all | 10 | 11.766 | 0.667 | 0.011766 | 0.000667 | 0.5883 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_a | 10 | 8.549 | 0.468 | 0.008549 | 0.000468 | 0.4275 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_b | 10 | 8.670 | 0.408 | 0.008670 | 0.000408 | 0.4335 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_c | 10 | 8.714 | 0.771 | 0.008714 | 0.000771 | 0.4357 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_d | 10 | 8.944 | 0.345 | 0.008944 | 0.000345 | 0.4472 | 0 | timeout 10 |
| 5 | 2 | 1.50 kg | hold_e | 10 | 9.008 | 0.276 | 0.009007 | 0.000276 | 0.4504 | 0 | timeout 10 |

"timeout" means the run reached its last step (the run's own step count is its limit); "fell" or "box lost" means it ended early, and the speed is then travel divided by the steps that ran.
