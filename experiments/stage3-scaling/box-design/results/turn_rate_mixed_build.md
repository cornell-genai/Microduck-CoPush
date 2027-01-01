**SUPERSEDED (2027-01-01).** The Design 2 rows here were measured on a simulator built at the Design 1 mass with the mass set at reset (the mixed setup of speed_mismatch_cause.md). The Design 1 and N = 2 rows are unaffected and repeat exactly in [turn_rate.md](turn_rate.md), which replaces this file.

# Box turn rate: how fast the scripted controller rotates the box on big-turn starts

Made 2027-01-01 by `scripts/rl/box_turn_rate.py` (tag `pod`), up to 10 runs per cell, 10 s (50 control steps) per run, 14 workers.
Machine: Linux-6.8.0-147-generic-x86_64-with-glibc2.39 (x86_64), python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128.

Design 1 is the current Stage 3 box (the mass in the N config); Design 2 is a constant load of 0.30 kg of box per duck (at N = 2 both are the same 0.60 kg box, run once). The scripted push controller (`copush/scripted_push.py`: every duck at full forward speed and the same turn command) runs from the first starts by id of the N check set that need a turn above +45 degrees, with the ducks exactly on their spots. `cart` (the ducks turn opposite to the rotation the box needs) is the primary variant; `toward` is shown beside it. Rotation toward is the box's rotation since the start, positive in the direction of the turn needed at the start. Mean rate = rotation at the end / the run's duration; a run that ends early stops there.

## Step limit from straight travel plus turning time

`limit_with_turn = ceil(1.3 x (p90 entry distance / N-duck speed + turn_p90 / rate_step))`, with the N-duck open-loop speed from `experiments/stage3-scaling/box-design/results/openloop.json`, turn_p90 the 90th percentile of the size of the turn needed over the 200 clean test starts, and rate_step the mean rate in degrees per control step (0.2 s). Straight only is `ceil(1.3 x p90 entry distance / N-duck speed)`.

| N | design | mass | N-duck speed (mm/step) | p90 entry (m) | p90 turn needed (deg) | cart: mean rate (deg/s) | turning steps alone | limit with turn (cart) | straight only | limit in the config | toward: mean rate (deg/s) | limit with turn (toward) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 1 | 0.60 kg | 7.64 | 0.6723 | 64.3 | -3.07 | n/a | no finite limit (the box does not rotate toward the target) | 115 | 130 | 2.16 | 309 |
| 2 | 2 | 0.60 kg | 7.64 | 0.6723 | 64.3 | -3.07 | n/a | no finite limit (the box does not rotate toward the target) | 115 |  | 2.16 | 309 |
| 3 | 1 | 1.20 kg | 7.76 | 0.6723 | 63.4 | -0.87 | n/a | no finite limit (the box does not rotate toward the target) | 113 | 117 | 0.72 | 689 |
| 3 | 2 | 0.90 kg | 10.45 | 0.6723 | 63.4 | -1.65 | n/a | no finite limit (the box does not rotate toward the target) | 84 |  | 1.55 | 351 |
| 4 | 1 | 1.80 kg | 6.18 | 0.6723 | 63.7 | -0.40 | n/a | no finite limit (the box does not rotate toward the target) | 142 | 135 | 0.35 | 1311 |
| 4 | 2 | 1.20 kg | 11.75 | 0.6723 | 63.7 | -0.92 | n/a | no finite limit (the box does not rotate toward the target) | 75 |  | 1.14 | 438 |
| 5 | 1 | 2.70 kg | 3.71 | 0.6723 | 63.4 | -0.20 | n/a | no finite limit (the box does not rotate toward the target) | 236 | 198 | 0.10 | 4479 |
| 5 | 2 | 1.50 kg | 11.77 | 0.6723 | 63.4 | -0.54 | n/a | no finite limit (the box does not rotate toward the target) | 75 |  | 0.80 | 588 |

## Turn rate per cell

Mean rate over the runs with its standard deviation and a 95% t interval; peak rate is the largest rotation over any 1 s window, averaged over the runs.

| N | design | mass | steer | runs | mean rate (deg/s) | sd | 95% interval | median rate | mean peak rate (deg/s) | rotated toward | turn needed got below 15 deg | ended early | how the runs ended | falls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 1 | 0.60 kg | cart | 10 | -3.07 | 1.20 | -3.93 to -2.22 | -2.79 | 3.76 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 2 | 1 | 0.60 kg | toward | 10 | 2.16 | 0.44 | 1.85 to 2.47 | 2.27 | 6.56 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 2 | 2 | 0.60 kg | cart | 10 | -3.07 | 1.20 | -3.93 to -2.22 | -2.79 | 3.76 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 2 | 2 | 0.60 kg | toward | 10 | 2.16 | 0.44 | 1.85 to 2.47 | 2.27 | 6.56 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 3 | 1 | 1.20 kg | cart | 10 | -0.87 | 0.34 | -1.11 to -0.62 | -0.90 | 1.73 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 3 | 1 | 1.20 kg | toward | 10 | 0.72 | 0.21 | 0.56 to 0.87 | 0.73 | 2.49 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 3 | 2 | 0.90 kg | cart | 10 | -1.65 | 0.71 | -2.15 to -1.14 | -1.34 | 1.99 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 3 | 2 | 0.90 kg | toward | 10 | 1.55 | 0.55 | 1.15 to 1.94 | 1.74 | 4.27 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 4 | 1 | 1.80 kg | cart | 10 | -0.40 | 0.16 | -0.51 to -0.29 | -0.36 | 0.82 | 0 of 10 | 0 of 10 | 1 | fall 1, ran_all_steps 9 | 1 |
| 4 | 1 | 1.80 kg | toward | 10 | 0.35 | 0.16 | 0.24 to 0.47 | 0.33 | 1.30 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 4 | 2 | 1.20 kg | cart | 10 | -0.92 | 0.46 | -1.25 to -0.59 | -0.76 | 0.98 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 4 | 2 | 1.20 kg | toward | 10 | 1.14 | 0.31 | 0.92 to 1.37 | 1.11 | 3.15 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 5 | 1 | 2.70 kg | cart | 10 | -0.20 | 0.11 | -0.27 to -0.12 | -0.17 | 0.48 | 0 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 5 | 1 | 2.70 kg | toward | 10 | 0.10 | 0.07 | 0.05 to 0.15 | 0.09 | 0.45 | 10 of 10 | 0 of 10 | 0 | ran_all_steps 10 | 0 |
| 5 | 2 | 1.50 kg | cart | 10 | -0.54 | 0.29 | -0.74 to -0.33 | -0.55 | 0.72 | 0 of 10 | 0 of 10 | 1 | fall 1, ran_all_steps 9 | 1 |
| 5 | 2 | 1.50 kg | toward | 10 | 0.80 | 0.38 | 0.53 to 1.07 | 0.77 | 2.49 | 10 of 10 | 0 of 10 | 1 | fall 1, ran_all_steps 9 | 1 |

## The starts

| N | starts above +45 degrees in the check set | used (ids) | their turn needed (deg) | seconds per run (mean) |
|---|---|---|---|---|
| 2 | 63 | 11, 22, 27, 31, 33, 34, 35, 37, 41, 44 | 59, 52, 49, 48, 52, 59, 64, 45, 46, 48 | 0.85 |
| 3 | 63 | 11, 19, 22, 27, 30, 31, 33, 34, 35, 37 | 59, 56, 52, 49, 76, 48, 52, 59, 64, 45 | 1.26 |
| 4 | 60 | 11, 19, 22, 27, 31, 33, 34, 35, 37, 41 | 59, 56, 52, 49, 48, 52, 59, 64, 45, 46 | 1.68 |
| 5 | 63 | 11, 19, 22, 27, 30, 31, 33, 34, 35, 37 | 59, 56, 52, 49, 76, 48, 52, 59, 64, 45 | 2.38 |

## Rotational inertia of the box, for context

mass x (length^2 + width^2) / 12: the formula for a uniform box about its vertical axis, not a measurement.

| N | design | mass | length (m) | width (m) | inertia (kg m^2) | ratio to N = 2 |
|---|---|---|---|---|---|---|
| 2 | 1 | 0.60 kg | 0.28 | 0.10 | 0.00442 | 1.0 |
| 2 | 2 | 0.60 kg | 0.28 | 0.10 | 0.00442 | 1.0 |
| 3 | 1 | 1.20 kg | 0.48 | 0.10 | 0.02404 | 5.4 |
| 3 | 2 | 0.90 kg | 0.48 | 0.10 | 0.01803 | 4.1 |
| 4 | 1 | 1.80 kg | 0.68 | 0.10 | 0.07086 | 16.0 |
| 4 | 2 | 1.20 kg | 0.68 | 0.10 | 0.04724 | 10.7 |
| 5 | 1 | 2.70 kg | 0.88 | 0.10 | 0.17649 | 39.9 |
| 5 | 2 | 1.50 kg | 0.88 | 0.10 | 0.09805 | 22.2 |
