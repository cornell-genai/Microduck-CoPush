# Box-shape variants at N = 3: speed, turn rate and step limit

Made 2027-01-01 by `scripts/rl/box_variants.py size` (tag `pod`), 10 runs per cell, 10 s (50 control steps) per run, 14 workers.
Machine: Linux-6.8.0-147-generic-x86_64-with-glibc2.39 (x86_64), python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128.

Three ducks, 0.90 kg, 0.48 m long in every row. Every simulator is built from the variant's config; nothing is set at reset. `current` is the box in use, measured again as the control.

## The box of each variant (from the compiled model)

| variant | what | size (m): long, deep, tall | mass (kg) | centre of mass above the floor (m) | inertia about the long axis (kg m2) | about the depth axis | about the vertical | setback from the box centre (m) | duck start behind the rear face (m) | target (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| current | the box in use (the control) | 0.48, 0.10, 0.09 | 0.90 | 0.045 | 0.00136 | 0.01789 | 0.01803 | 0.095 | 0.045 | 0.60 x 0.20 |
| a | 14 cm deep | 0.48, 0.14, 0.09 | 0.90 | 0.045 | 0.00208 | 0.01789 | 0.01875 | 0.115 | 0.045 | 0.60 x 0.20 |
| b | centre of mass 2.5 cm lower | 0.48, 0.10, 0.09 | 0.90 | 0.020 | 0.00120 | 0.01773 | 0.01803 | 0.095 | 0.045 | 0.60 x 0.20 |
| c | 14 cm deep and centre of mass 2.5 cm lower | 0.48, 0.14, 0.09 | 0.90 | 0.020 | 0.00192 | 0.01773 | 0.01875 | 0.115 | 0.045 | 0.60 x 0.20 |

## Speed, turn rate and the step limit

`step_limit = ceil(1.3 x (p90 entry distance / speed + p90 turn needed / (turn rate x 0.2 s))), scaling_setup.turn_limit`, with p90 entry 0.6723 m and p90 turn needed 63.4 degrees (the inputs of the current N = 3 limit).

| variant | runs | speed (mm per step) | sd | turn rate (degrees per second) | sd | 95% interval | rotated toward | straight steps | turning steps | step limit | straight only | limit in the config now | open-loop endings | turn endings | falls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| current | 10 + 10 | 10.45 | 1.23 | 1.47 | 0.81 | 0.89 to 2.04 | 9 of 10 | 64.3 | 216.2 | 365 | 84 | 365 | timeout 10 | ran_all_steps 10 | 0 |
| a | 10 + 10 | 11.21 | 0.57 | 1.13 | 0.35 | 0.88 to 1.38 | 10 of 10 | 60.0 | 281.0 | 444 | 78 | 365 | timeout 10 | ran_all_steps 10 | 0 |
| b | 10 + 10 | 10.54 | 0.86 | 1.45 | 0.33 | 1.21 to 1.69 | 10 of 10 | 63.8 | 218.7 | 368 | 83 | 365 | timeout 10 | ran_all_steps 10 | 0 |
| c | 10 + 10 | 11.22 | 0.47 | 0.78 | 0.58 | 0.37 to 1.20 | 9 of 10 | 59.9 | 405.0 | 605 | 78 | 365 | timeout 10 | ran_all_steps 10 | 0 |

## The control against the recorded runs

Recorded (experiments/stage3-scaling/box-design/results/openloop.json, experiments/stage3-scaling/box-design/results/turn_rate.json; Linux-6.8.0-147-generic-x86_64-with-glibc2.39): speed 10.45 mm per step, turn rate 1.47 degrees per second, step limit 365.
Measured here: speed 10.45 mm per step, turn rate 1.47 degrees per second, step limit 365. Open-loop runs identical to the recorded ones: 10 of 10; turn runs: 10 of 10.
**The control reproduces the recorded runs exactly.**

## Hand statics per variant (formulas on the compiled numbers, not measurements)

| variant | force that slides the box (N) | level push at the top rear edge that starts it rolling (N) | push height above which it rolls before it slides (m) | restoring moment when flat (N m) | at 30 degrees (N m) | work to reach 30 degrees (J) | falls over past (degrees) |
|---|---|---|---|---|---|---|---|
| current | 8.83 | 4.91 | 0.050 | 0.441 | 0.184 | 0.167 | 48.0 |
| a | 8.83 | 6.87 | 0.070 | 0.618 | 0.337 | 0.256 | 57.3 |
| b | 8.83 | 4.91 | 0.050 | 0.441 | 0.294 | 0.197 | 68.2 |
| c | 8.83 | 6.87 | 0.070 | 0.618 | 0.447 | 0.285 | 74.1 |
