# Starts within straight-line reach at open-loop speed (a geometric count, not a run)

    scripts/rl.sh scripts/rl/box_design_reach.py        # no simulation; reads openloop.json and the clean test sets

| N | design | mass | step limit | full team covers | starts within reach, full team | fastest team missing one covers | starts within reach, missing one |
|---|---|---|---|---|---|---|---|
| 2 | 1 | 0.60 kg | 130 (config) | 0.993 m | 200/200 | 0.459 m (duck B held) | 0/200 |
| 2 | 1 | 0.60 kg | 115 (formula) | 0.878 m | 200/200 | 0.406 m (duck B held) | 0/200 |
| 2 | 2 | 0.60 kg | 115 (formula) | 0.878 m | 200/200 | 0.406 m (duck B held) | 0/200 |
| 3 | 1 | 1.20 kg | 117 (config) | 0.908 m | 200/200 | 0.379 m (duck A held) | 0/200 |
| 3 | 1 | 1.20 kg | 113 (formula) | 0.877 m | 200/200 | 0.366 m (duck A held) | 0/200 |
| 3 | 2 | 0.90 kg | 84 (formula) | 0.878 m | 200/200 | 0.518 m (duck C held) | 69/200 |
| 4 | 1 | 1.80 kg | 135 (config) | 0.835 m | 200/200 | 0.429 m (duck D held) | 0/200 |
| 4 | 1 | 1.80 kg | 142 (formula) | 0.878 m | 200/200 | 0.451 m (duck D held) | 9/200 |
| 4 | 2 | 1.20 kg | 75 (formula) | 0.881 m | 200/200 | 0.582 m (duck A held) | 105/200 |
| 5 | 1 | 2.70 kg | 198 (config) | 0.734 m | 198/200 | 0.338 m (duck E held) | 0/200 |
| 5 | 1 | 2.70 kg | 236 (formula) | 0.875 m | 200/200 | 0.403 m (duck E held) | 2/200 |
| 5 | 2 | 1.50 kg | 75 (formula) | 0.882 m | 200/200 | 0.675 m (duck E held) | 182/200 |
