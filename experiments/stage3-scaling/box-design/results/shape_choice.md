# Box shapes at N = 3: the comparison and the choice

Made by `scripts/rl/box_shape_choice.py` from the `tip_eval.py` run folders. Every run: the shape's N = 3 check set (the same 200 box and target poses), all three ducks active, a 365-step limit, one RunPod `cpu5c` pod. Tipped: the episode ended with the box tilted above 30 degrees. Propped: tilt of at least 15 degrees for at least 2 s. Rates carry 95% Wilson intervals.

## Scripted controller, both steering signs pooled (400 episodes per shape): what the choice uses

| shape | tipped or propped | tipped | propped | peak tilt, median (90th percentile), degrees | falls | task success | median progress, straight pushes (episodes) | median progress, all |
|---|---|---|---|---|---|---|---|---|
| the box in use: 10 cm deep | 32/400 (8.0%, 5.7 to 11.1) | 3 | 31 | 5.3 (18.7) | 149/400 (37.2%, 32.7 to 42.1) | 52/400 (13.0%, 10.1 to 16.7) | 35.8% (138) | 18.0% |
| A: 14 cm deep | 0/400 (0.0%, 0.0 to 1.0) | 0 | 0 | 1.5 (2.2) | 169/400 (42.2%, 37.5 to 47.1) | 43/400 (10.8%, 8.1 to 14.2) | 47.1% (138) | 18.7% |
| B: centre of mass 2.5 cm lower | 5/400 (1.2%, 0.5 to 2.9) | 0 | 5 | 4.4 (9.0) | 149/400 (37.2%, 32.7 to 42.1) | 53/400 (13.2%, 10.3 to 16.9) | 20.6% (138) | 16.0% |
| C: both | 0/400 (0.0%, 0.0 to 1.0) | 0 | 0 | 1.5 (2.1) | 170/400 (42.5%, 37.7 to 47.4) | 35/400 (8.8%, 6.4 to 11.9) | 39.9% (138) | 17.6% |

## Each controller on its own (200 episodes per cell)

| shape | controller | tipped or propped | tipped | propped | peak tilt, median | falls | task success | cooperative success | median progress, straight pushes |
|---|---|---|---|---|---|---|---|---|---|
| the box in use: 10 cm deep | scripted, `toward` | 15/200 (7.5%, 4.6 to 12.0) | 2 | 14 | 4.6 | 57/200 | 36/200 (18.0%, 13.3 to 23.9) | 34/200 (17.0%, 12.4 to 22.8) | 78.1% |
| the box in use: 10 cm deep | scripted, `cart` | 17/200 (8.5%, 5.4 to 13.2) | 1 | 17 | 6.1 | 92/200 | 16/200 (8.0%, 5.0 to 12.6) | 16/200 (8.0%, 5.0 to 12.6) | 22.4% |
| the box in use: 10 cm deep | n1 seed 1, untrained at N = 3 (not part of the choice) | 135/200 (67.5%, 60.7 to 73.6) | 107 | 102 | 30.2 | 34/200 | 15/200 (7.5%, 4.6 to 12.0) | 10/200 (5.0%, 2.7 to 9.0) | 47.5% |
| A: 14 cm deep | scripted, `toward` | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.5 | 72/200 | 32/200 (16.0%, 11.6 to 21.7) | 23/200 (11.5%, 7.8 to 16.7) | 69.4% |
| A: 14 cm deep | scripted, `cart` | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.5 | 97/200 | 11/200 (5.5%, 3.1 to 9.6) | 11/200 (5.5%, 3.1 to 9.6) | 28.7% |
| A: 14 cm deep | n1 seed 1, untrained at N = 3 (not part of the choice) | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.4 | 78/200 | 56/200 (28.0%, 22.2 to 34.6) | 44/200 (22.0%, 16.8 to 28.2) | 85.0% |
| B: centre of mass 2.5 cm lower | scripted, `toward` | 2/200 (1.0%, 0.3 to 3.6) | 0 | 2 | 4.1 | 62/200 | 35/200 (17.5%, 12.9 to 23.4) | 31/200 (15.5%, 11.1 to 21.2) | 7.5% |
| B: centre of mass 2.5 cm lower | scripted, `cart` | 3/200 (1.5%, 0.5 to 4.3) | 0 | 3 | 4.8 | 87/200 | 18/200 (9.0%, 5.8 to 13.8) | 18/200 (9.0%, 5.8 to 13.8) | 27.8% |
| B: centre of mass 2.5 cm lower | n1 seed 1, untrained at N = 3 (not part of the choice) | 65/200 (32.5%, 26.4 to 39.3) | 28 | 64 | 10.2 | 61/200 | 50/200 (25.0%, 19.5 to 31.4) | 37/200 (18.5%, 13.7 to 24.5) | 82.3% |
| C: both | scripted, `toward` | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.5 | 66/200 | 29/200 (14.5%, 10.3 to 20.0) | 21/200 (10.5%, 7.0 to 15.5) | 79.1% |
| C: both | scripted, `cart` | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.5 | 104/200 | 6/200 (3.0%, 1.4 to 6.4) | 6/200 (3.0%, 1.4 to 6.4) | 29.4% |
| C: both | n1 seed 1, untrained at N = 3 (not part of the choice) | 0/200 (0.0%, 0.0 to 1.9) | 0 | 0 | 1.4 | 78/200 | 52/200 (26.0%, 20.4 to 32.5) | 39/200 (19.5%, 14.6 to 25.5) | 86.0% |

## Paired differences in the tipping rate, scripted controller (same starts and steering sign, 400 pairs)

| pair | difference (points) | 95% interval | includes 0 |
|---|---|---|---|
| A minus current | -8.00 | -10.66 to -5.34 | no |
| B minus current | -6.75 | -9.66 to -3.84 | no |
| C minus current | -8.00 | -10.66 to -5.34 | no |
| A minus B | -1.25 | -2.34 to -0.16 | no |
| A minus C | +0.00 | +0.00 to +0.00 | yes |
| B minus C | +1.25 | +0.16 to +2.34 | no |

## n1 seed 1 on each shape against the current box (same 200 starts; extra information, not part of the choice)

| shape | tipping rate difference (points) | task success difference | cooperative success difference |
|---|---|---|---|
| A: 14 cm deep | -67.5 (-74.0 to -61.0) | +20.5 (+13.9 to +27.1) | +17.0 (+11.1 to +22.9) |
| B: centre of mass 2.5 cm lower | -35.0 (-43.0 to -27.0) | +17.5 (+11.1 to +23.9) | +13.5 (+7.8 to +19.2) |
| C: both | -67.5 (-74.0 to -61.0) | +18.5 (+12.3 to +24.7) | +14.5 (+8.9 to +20.1) |

## The rule applied

- Median progress on straight pushes, current box: 35.8%. Hurts progress (more than 5 points below): A no (47.1%), B yes (20.6%), C no (39.9%).
- Result: **A**. A has the lowest tipping rate among the shapes that do not hurt progress. Its tipping rate is lower than the current box's.
