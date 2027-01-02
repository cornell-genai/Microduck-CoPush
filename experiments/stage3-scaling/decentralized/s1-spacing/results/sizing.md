# Box-shape variants at N = 3: speed, turn rate and step limit

Made 2027-01-01 by `scripts/rl/box_variants.py size` (tag `mac`), 10 runs per cell, 10 s (50 control steps) per run, 2 workers.
Machine: macOS-27.2.1-arm64-arm-64bit (arm64), python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1.

Three ducks, 0.90 kg, 0.48 m long in every row. Every simulator is built from the variant's config; nothing is set at reset. `current` is the box in use, measured again as the control.

## The box of each variant (from the compiled model)

| variant | what | size (m): long, deep, tall | mass (kg) | centre of mass above the floor (m) | inertia about the long axis (kg m2) | about the depth axis | about the vertical | setback from the box centre (m) | duck start behind the rear face (m) | target (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| a | 14 cm deep | 0.48, 0.14, 0.09 | 0.90 | 0.045 | 0.00208 | 0.01789 | 0.01875 | 0.115 | 0.045 | 0.60 x 0.20 |
| w | 14 cm deep, ducks 30 cm apart, 0.68 m long | 0.68, 0.14, 0.09 | 0.90 | 0.045 | 0.00208 | 0.03529 | 0.03615 | 0.115 | 0.045 | 0.80 x 0.20 |

## Speed, turn rate and the step limit

`step_limit = ceil(1.3 x (p90 entry distance / speed + p90 turn needed / (turn rate x 0.2 s))), scaling_setup.turn_limit`, with p90 entry 0.6723 m and p90 turn needed 63.4 degrees (the inputs of the current N = 3 limit).

| variant | runs | speed (mm per step) | sd | turn rate (degrees per second) | sd | 95% interval | rotated toward | straight steps | turning steps | step limit | straight only | limit in the config now | open-loop endings | turn endings | falls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a | 10 + 10 | 11.10 | 0.82 | 0.96 | 0.54 | 0.58 to 1.35 | 10 of 10 | 60.6 | 328.7 | 507 | 79 | 444 | timeout 10 | ran_all_steps 10 | 0 |
| w | 10 + 10 | 10.99 | 0.62 | 0.04 | 0.63 | -0.41 to 0.49 | 6 of 10 | 61.2 | 7540.1 | 9882 | 80 | 365 | timeout 10 | ran_all_steps 10 | 0 |

## The control against the recorded runs

`current` was not measured under this tag.

## Hand statics per variant (formulas on the compiled numbers, not measurements)

| variant | force that slides the box (N) | level push at the top rear edge that starts it rolling (N) | push height above which it rolls before it slides (m) | restoring moment when flat (N m) | at 30 degrees (N m) | work to reach 30 degrees (J) | falls over past (degrees) |
|---|---|---|---|---|---|---|---|
| a | 8.83 | 6.87 | 0.070 | 0.618 | 0.337 | 0.256 | 57.3 |
| w | 8.83 | 6.87 | 0.070 | 0.618 | 0.337 | 0.256 | 57.3 |
