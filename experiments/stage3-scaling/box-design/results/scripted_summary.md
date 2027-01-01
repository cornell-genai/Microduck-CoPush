# Scripted controller at N = 4 and 5, both box designs (collected from the per-run result files)

Made by `scripts/rl/box_design_scripted_table.py` from the `scripted-d*/results.json` files in this folder. Design 1 is the current box (1.80 kg and 135 steps at N = 4, 2.70 kg and 198 steps at N = 5). Design 2 is 0.30 kg of box per duck with the step limit the rule gives from the measured speed. Check sets, 200 starts, run with clean and with L2 duck start noise (pooled = both, 400 episodes over the same 200 starts). Rates carry 95% Wilson intervals; medians a 95% bootstrap interval. Straight pushes are starts with a turn needed from -15 to +15 degrees.

## All ducks active

| design | steer | N | mass | step limit | start noise | task success | cooperative success | falls | box tipped | timeouts | median progress | median progress, straight pushes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cart | 4 | 1.80 kg | 135 | pooled | 2/400 (0.5%, 0.1 to 1.8) | 2/400 (0.5%, 0.1 to 1.8) | 118/400 (29.5%, 25.2 to 34.1) | 0 | 280/400 (70.0%, 65.3 to 74.3) | 21.5% (19.7 to 23.3; n 400) | 46.8% (41.7 to 51.1; n 140) |
| 1 | cart | 4 | 1.80 kg | 135 | clean | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 58/200 (29.0%, 23.2 to 35.6) | 0 | 140/200 (70.0%, 63.3 to 75.9) | 24.7% (22.2 to 31.0; n 200) | 53.7% (50.4 to 58.8; n 70) |
| 1 | cart | 4 | 1.80 kg | 135 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 60/200 (30.0%, 24.1 to 36.7) | 0 | 140/200 (70.0%, 63.3 to 75.9) | 18.9% (16.5 to 21.1; n 200) | 34.2% (28.6 to 41.7; n 70) |
| 1 | cart | 5 | 2.70 kg | 198 | pooled | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 200/400 (50.0%, 45.1 to 54.9) | 0 | 187/400 (46.8%, 41.9 to 51.6) | 16.8% (15.7 to 17.8; n 400) | 32.0% (30.4 to 35.1; n 138) |
| 1 | cart | 5 | 2.70 kg | 198 | clean | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 94/200 (47.0%, 40.2 to 53.9) | 0 | 100/200 (50.0%, 43.1 to 56.9) | 18.9% (16.2 to 22.2; n 200) | 35.5% (33.3 to 39.0; n 69) |
| 1 | cart | 5 | 2.70 kg | 198 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 106/200 (53.0%, 46.1 to 59.8) | 0 | 87/200 (43.5%, 36.8 to 50.4) | 16.1% (13.9 to 16.9; n 200) | 28.4% (22.0 to 31.1; n 69) |
| 1 | toward | 4 | 1.80 kg | 135 | pooled | 5/400 (1.2%, 0.5 to 2.9) | 5/400 (1.2%, 0.5 to 2.9) | 107/400 (26.8%, 22.6 to 31.3) | 0 | 285/400 (71.2%, 66.6 to 75.5) | 18.3% (15.5 to 20.4; n 400) | 60.4% (56.6 to 64.6; n 140) |
| 1 | toward | 4 | 1.80 kg | 135 | clean | 2/200 (1.0%, 0.3 to 3.6) | 2/200 (1.0%, 0.3 to 3.6) | 51/200 (25.5%, 20.0 to 32.0) | 0 | 145/200 (72.5%, 65.9 to 78.2) | 22.9% (17.1 to 33.8; n 200) | 65.1% (60.4 to 69.7; n 70) |
| 1 | toward | 4 | 1.80 kg | 135 | L2 | 3/200 (1.5%, 0.5 to 4.3) | 3/200 (1.5%, 0.5 to 4.3) | 56/200 (28.0%, 22.2 to 34.6) | 0 | 140/200 (70.0%, 63.3 to 75.9) | 15.1% (13.0 to 18.5; n 200) | 47.1% (35.8 to 61.0; n 70) |
| 1 | toward | 5 | 2.70 kg | 198 | pooled | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 162/400 (40.5%, 35.8 to 45.4) | 0 | 224/400 (56.0%, 51.1 to 60.8) | 13.4% (10.8 to 16.4; n 400) | 46.2% (42.0 to 50.5; n 138) |
| 1 | toward | 5 | 2.70 kg | 198 | clean | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 79/200 (39.5%, 33.0 to 46.4) | 0 | 114/200 (57.0%, 50.1 to 63.7) | 15.3% (11.7 to 21.6; n 200) | 52.6% (46.7 to 58.5; n 69) |
| 1 | toward | 5 | 2.70 kg | 198 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 83/200 (41.5%, 34.9 to 48.4) | 0 | 110/200 (55.0%, 48.1 to 61.7) | 10.8% (9.1 to 15.5; n 200) | 33.8% (28.7 to 46.0; n 69) |
| 2 | cart | 4 | 1.20 kg | 75 | pooled | 31/400 (7.8%, 5.5 to 10.8) | 31/400 (7.8%, 5.5 to 10.8) | 19/400 (4.8%, 3.1 to 7.3) | 0 | 350/400 (87.5%, 83.9 to 90.4) | 34.2% (25.3 to 41.4; n 400) | 72.1% (69.6 to 76.1; n 140) |
| 2 | cart | 4 | 1.20 kg | 75 | clean | 20/200 (10.0%, 6.6 to 14.9) | 20/200 (10.0%, 6.6 to 14.9) | 6/200 (3.0%, 1.4 to 6.4) | 0 | 174/200 (87.0%, 81.6 to 91.0) | 40.7% (31.9 to 51.2; n 200) | 77.2% (74.0 to 80.0; n 70) |
| 2 | cart | 4 | 1.20 kg | 75 | L2 | 11/200 (5.5%, 3.1 to 9.6) | 11/200 (5.5%, 3.1 to 9.6) | 13/200 (6.5%, 3.8 to 10.8) | 0 | 176/200 (88.0%, 82.8 to 91.8) | 25.9% (19.1 to 36.7; n 200) | 65.7% (56.0 to 69.6; n 70) |
| 2 | cart | 5 | 1.50 kg | 75 | pooled | 36/400 (9.0%, 6.6 to 12.2) | 36/400 (9.0%, 6.6 to 12.2) | 29/400 (7.2%, 5.1 to 10.2) | 0 | 335/400 (83.8%, 79.8 to 87.0) | 22.8% (18.6 to 30.7; n 400) | 72.9% (67.2 to 76.0; n 138) |
| 2 | cart | 5 | 1.50 kg | 75 | clean | 32/200 (16.0%, 11.6 to 21.7) | 32/200 (16.0%, 11.6 to 21.7) | 11/200 (5.5%, 3.1 to 9.6) | 0 | 157/200 (78.5%, 72.3 to 83.6) | 42.3% (35.0 to 52.6; n 200) | 77.9% (75.1 to 81.8; n 69) |
| 2 | cart | 5 | 1.50 kg | 75 | L2 | 4/200 (2.0%, 0.8 to 5.0) | 4/200 (2.0%, 0.8 to 5.0) | 18/200 (9.0%, 5.8 to 13.8) | 0 | 178/200 (89.0%, 83.9 to 92.6) | 16.9% (15.3 to 19.0; n 200) | 55.6% (25.1 to 63.8; n 69) |

## One duck held still (clean starts, 200 per held duck)

| design | steer | N | mass | step limit | all ducks: task success | task successes with each duck held | median progress with each duck held | falls with each duck held | starts where some team missing one duck succeeds |
|---|---|---|---|---|---|---|---|---|---|
| 1 | cart | 4 | 1.80 kg | 135 | 2/200 | A 0, B 0, C 0, D 0 | A 10%, B 8%, C 10%, D 19% | A 63, B 75, C 65, D 43 | 0/200 |
| 1 | cart | 5 | 2.70 kg | 198 | 0/200 | A 0, B 0, C 0, D 0, E 0 | A 8%, B 8%, C 7%, D 10%, E 16% | A 110, B 98, C 98, D 92, E 90 | 0/200 |
| 2 | cart | 4 | 1.20 kg | 75 | 20/200 | A 1, B 0, C 0, D 10 | A 26%, B 26%, C 28%, D 40% | A 17, B 12, C 9, D 7 | 11/200 |
| 2 | cart | 5 | 1.50 kg | 75 | 32/200 | A 12, B 3, C 3, D 1, E 16 | A 36%, B 38%, C 37%, D 39%, E 47% | A 6, B 7, C 10, D 1, E 5 | 28/200 |
