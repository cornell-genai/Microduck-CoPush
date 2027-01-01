# z1: how far the box got (clean and L2 test sets pooled, 400 episodes per N)

Progress = the box centre's distance to the target centre at the start minus at the end of the episode. The scripted speed is what N ducks walking straight ahead (command 0.2, no steering) moved this box at when the task was sized (`experiments/stage3-scaling/results/limits_n{N}.json`), times the step limit: what steady straight pushing would cover.

| N | start distance, median | progress, median (10th to 90th percentile) | share of the start distance covered, median | scripted straight push over the step limit | mean final share of the box inside the target | episodes ending with 0% inside |
|---|---|---|---|---|---|---|
| 1 | 0.68 m | 0.55 m (0.37 to 0.63) | 78% | 0.88 m | 62% | 12/400 |
| 2 | 0.71 m | 0.63 m (0.42 to 0.74) | 92% | 1.00 m | 79% | 36/400 |
| 3 | 0.68 m | 0.18 m (0.08 to 0.36) | 28% | 0.88 m | 0% | 378/400 |
| 4 | 0.69 m | 0.15 m (0.06 to 0.30) | 22% | 0.88 m | 0% | 385/400 |
| 5 | 0.68 m | 0.10 m (0.04 to 0.17) | 14% | 0.87 m | 0% | 386/400 |
