# z1: how far the box got (clean and L2 test sets pooled, 400 episodes per N)

Progress = the box centre's distance to the target centre at the start minus at the end of the episode. The scripted speed is what N ducks walking straight ahead (command 0.2, no steering) moved this box at when the task was sized (`experiments/stage3-scaling/results/limits_n{N}.json`), times the step limit: what steady straight pushing would cover.

| N | start distance, median | progress, median (10th to 90th percentile) | share of the start distance covered, median | scripted straight push over the step limit | mean final share of the box inside the target | episodes ending with 0% inside |
|---|---|---|---|---|---|---|
| 1 | 0.68 m | 0.55 m (0.37 to 0.63) | 78% | 0.88 m | 62% | 12/400 |
| 2 | 0.71 m | 0.63 m (0.42 to 0.74) | 92% | 1.00 m | 79% | 36/400 |
| 3 | 0.68 m | 0.23 m (0.09 to 0.57) | 36% | 3.81 m | 14% | 276/400 |
| 4 | 0.68 m | 0.14 m (0.06 to 0.46) | 22% | 4.73 m | 10% | 289/400 |
| 5 | 0.68 m | 0.13 m (0.05 to 0.44) | 21% | 7.26 m | 8% | 272/400 |

## Within the old step limit (clean and L2 test sets pooled, 400 episodes per N)

The rerun changed the box mass and the step limit together. This table counts the rerun's episodes that had already ended by the first z1's step limit for that N, next to the first z1's counts on the old boxes. The sets are not identical (the old sets dropped starts a team missing one duck could reach), so the two columns are a description, not a paired comparison. An episode still running at the old limit counts as not yet ended.

| N | old step limit | run | task success | cooperative success | falls | box tipped |
|---|---|---|---|---|---|---|
| 3 | 117 | first z1, old box | 0/400 | 0/400 | 109/400 | 53/400 |
| 3 | 117 | rerun, by the old limit | 22/400 | 12/400 | 52/400 | 206/400 |
| 3 | 117 | rerun, whole episode | 34/400 | 20/400 | 68/400 | 214/400 |
| 4 | 135 | first z1, old box | 0/400 | 0/400 | 157/400 | 13/400 |
| 4 | 135 | rerun, by the old limit | 7/400 | 5/400 | 63/400 | 224/400 |
| 4 | 135 | rerun, whole episode | 22/400 | 8/400 | 78/400 | 236/400 |
| 5 | 198 | first z1, old box | 0/400 | 0/400 | 262/400 | 0/400 |
| 5 | 198 | rerun, by the old limit | 0/400 | 0/400 | 89/400 | 225/400 |
| 5 | 198 | rerun, whole episode | 8/400 | 0/400 | 108/400 | 225/400 |
