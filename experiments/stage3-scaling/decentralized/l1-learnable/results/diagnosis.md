# l1 diagnosis tables: what limits the 3-duck policy on the 14 cm box

Made by `scripts/rl/l1_diagnose.py tables` from the cached check-set evaluations (200 starts each, all ducks active; each N has its own check set, drawn the same way, so runs at different N are compared as rates, not start by start, run on RunPod `cpu5c` pods). No simulator was run. Rates carry 95% Wilson intervals; section 5 is from small replays on a Mac. Runs: N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) = `runs/stage3-scaling/tip-eval/n2_policy`; N = 3, 10 cm deep, n1 seed 1, no training (365 steps) = `runs/stage3-scaling/tip-eval/n3_policy`; N = 3, 14 cm deep, n1 seed 1, no training (444 steps) = `runs/stage3-scaling/l1-a/evals/start`; N = 3, 14 cm deep, l1 seed 1 at 1M (its best) = `runs/stage3-scaling/l1-a/evals/s1@1000000`; N = 3, 14 cm deep, l1 seed 2 at 1M = `runs/stage3-scaling/l1-a/evals/s2@1000000`; N = 3, 14 cm deep, l1 seed 2 at 800k (its best) = `runs/stage3-scaling/l1-a/evals/s2@800000`.

## 1. Cooperative success by turn needed

| run | all | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|---|
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | 136/200 (68%, 61 to 74) | 11/11 (100%, 74 to 100) | 68/72 (94%, 87 to 98) | 43/54 (80%, 67 to 88) | 14/63 (22%, 14 to 34) |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | 10/200 (5%, 3 to 9) | 0/10 (0%, -0 to 28) | 10/69 (14%, 8 to 25) | 0/58 (0%, 0 to 6) | 0/63 (0%, -0 to 6) |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | 44/200 (22%, 17 to 28) | 1/10 (10%, 2 to 40) | 37/69 (54%, 42 to 65) | 6/58 (10%, 5 to 21) | 0/63 (0%, -0 to 6) |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | 65/200 (32%, 26 to 39) | 2/10 (20%, 6 to 51) | 41/69 (59%, 48 to 70) | 21/58 (36%, 25 to 49) | 1/63 (2%, 0 to 8) |
| N = 3, 14 cm deep, l1 seed 2 at 1M | 49/200 (24%, 19 to 31) | 4/10 (40%, 17 to 69) | 40/69 (58%, 46 to 69) | 5/58 (9%, 4 to 19) | 0/63 (0%, -0 to 6) |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | 63/200 (32%, 25 to 38) | 9/10 (90%, 60 to 98) | 42/69 (61%, 49 to 72) | 12/58 (21%, 12 to 33) | 0/63 (0%, -0 to 6) |

Where the gap to N = 2 sits: the successes this run would gain if its rate in a bin matched N = 2's rate in that bin (rate difference times this run's starts in the bin), and that bin's part of the total:

| run | all | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|---|
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | 125 | 10 (8%) | 55 (44%) | 46 (37%) | 14 (11%) |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | 91 | 9 (10%) | 28 (31%) | 40 (44%) | 14 (15%) |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | 70 | 8 (11%) | 24 (34%) | 25 (36%) | 13 (18%) |
| N = 3, 14 cm deep, l1 seed 2 at 1M | 86 | 6 (7%) | 25 (29%) | 41 (48%) | 14 (16%) |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | 72 | 1 (1%) | 23 (32%) | 34 (47%) | 14 (19%) |

## 2. How episodes end

One ending per episode, first match in this order. Angle fine: final box angle within 15 degrees of the target's. 80% in: final overlap at least 0.80.

| ending | N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | N = 3, 14 cm deep, l1 seed 2 at 1M | N = 3, 14 cm deep, l1 seed 2 at 800k (its best) |
|---|---|---|---|---|---|---|
| cooperative success | 136 | 10 | 44 | 65 | 49 | 63 |
| task success, a duck under its share | 0 | 5 | 12 | 6 | 9 | 6 |
| a duck fell | 12 | 34 | 78 | 63 | 74 | 64 |
| box tipped | 1 | 107 | 0 | 0 | 0 | 0 |
| box lost | 0 | 0 | 2 | 0 | 0 | 0 |
| timeout: in and straight at the end, not held 1 s | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout: 80% in, angle off | 3 | 1 | 0 | 0 | 0 | 0 |
| timeout: angle fine, under 80% in | 24 | 14 | 36 | 28 | 23 | 22 |
| timeout: under 80% in and angle off | 24 | 29 | 28 | 38 | 45 | 45 |

The same endings by turn needed, for the two best l1 checkpoints and N = 2:

**N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps)**

| ending | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| cooperative success | 11 | 68 | 43 | 14 |
| a duck fell | 0 | 1 | 2 | 9 |
| box tipped | 0 | 0 | 1 | 0 |
| timeout: 80% in, angle off | 0 | 0 | 0 | 3 |
| timeout: angle fine, under 80% in | 0 | 2 | 6 | 16 |
| timeout: under 80% in and angle off | 0 | 1 | 2 | 21 |

**N = 3, 14 cm deep, l1 seed 1 at 1M (its best)**

| ending | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| cooperative success | 2 | 41 | 21 | 1 |
| task success, a duck under its share | 0 | 4 | 0 | 2 |
| a duck fell | 3 | 21 | 15 | 24 |
| timeout: angle fine, under 80% in | 0 | 0 | 21 | 7 |
| timeout: under 80% in and angle off | 5 | 3 | 1 | 29 |

**N = 3, 14 cm deep, l1 seed 2 at 800k (its best)**

| ending | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| cooperative success | 9 | 42 | 12 | 0 |
| task success, a duck under its share | 0 | 5 | 1 | 0 |
| a duck fell | 1 | 21 | 23 | 19 |
| timeout: angle fine, under 80% in | 0 | 0 | 14 | 8 |
| timeout: under 80% in and angle off | 0 | 1 | 8 | 36 |

## 3. Timeouts: how far the box got

Progress: the share of the start distance to the target that the box centre covered. Final distance: box centre to target centre at the end. Final angle: absolute box angle error at the end.

| run | timeouts | median progress | progress 90% or more | median final distance (m) | median final overlap | median final angle error (deg) | angle within 15 deg | 80% in |
|---|---|---|---|---|---|---|---|---|
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | 51 | 75% | 2 | 0.172 | 0.27 | 17.4 | 24 | 3 |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | 44 | 47% | 1 | 0.334 | 0.06 | 21.2 | 14 | 1 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | 64 | 53% | 1 | 0.313 | 0.22 | 12.0 | 36 | 0 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | 66 | 67% | 4 | 0.236 | 0.37 | 17.1 | 28 | 0 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | 68 | 63% | 0 | 0.248 | 0.35 | 19.2 | 23 | 0 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | 67 | 56% | 0 | 0.303 | 0.23 | 19.8 | 22 | 0 |

Timeouts by turn needed (count, median final angle error in degrees, median final overlap):

| run | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | 0 | 3, 13 deg, 0.00 | 8, 8 deg, 0.25 | 40, 22 deg, 0.29 |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | 0 | 3, 17 deg, 0.42 | 12, 15 deg, 0.06 | 29, 27 deg, 0.06 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | 1, 36 deg, 0.60 | 5, 21 deg, 0.41 | 24, 6 deg, 0.40 | 34, 19 deg, 0.12 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | 5, 31 deg, 0.65 | 3, 38 deg, 0.63 | 22, 6 deg, 0.52 | 36, 26 deg, 0.21 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | 0 | 6, 11 deg, 0.18 | 27, 16 deg, 0.53 | 35, 30 deg, 0.24 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | 0 | 1, 39 deg, 0.25 | 22, 12 deg, 0.45 | 44, 26 deg, 0.16 |

## 4. Push share by position, and falls by position

Share of the contact impulse by duck position along the box (A is the left end seen from behind the ducks, then B, C), mean over episodes with any contact. Turn needed is positive clockwise.

| run | turn needed | episodes | share A | share B | share C | falls A | falls B | falls C |
|---|---|---|---|---|---|---|---|---|
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | below -15 | 11 | 0.52 | 0.48 |  | 0 | 0 |  |
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | -15 to +15 | 72 | 0.52 | 0.48 |  | 1 | 0 |  |
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | +15 to +45 | 54 | 0.48 | 0.52 |  | 0 | 2 |  |
| N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps) | above +45 | 63 | 0.45 | 0.55 |  | 3 | 6 |  |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | below -15 | 10 | 0.41 | 0.30 | 0.29 | 3 | 1 | 1 |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | -15 to +15 | 69 | 0.37 | 0.31 | 0.31 | 5 | 4 | 2 |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | +15 to +45 | 58 | 0.36 | 0.27 | 0.37 | 2 | 1 | 1 |
| N = 3, 10 cm deep, n1 seed 1, no training (365 steps) | above +45 | 63 | 0.45 | 0.24 | 0.30 | 1 | 9 | 5 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | below -15 | 10 | 0.34 | 0.38 | 0.28 | 3 | 1 | 4 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | -15 to +15 | 69 | 0.38 | 0.33 | 0.29 | 4 | 5 | 8 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | +15 to +45 | 58 | 0.36 | 0.27 | 0.37 | 11 | 6 | 9 |
| N = 3, 14 cm deep, n1 seed 1, no training (444 steps) | above +45 | 63 | 0.47 | 0.23 | 0.30 | 10 | 8 | 9 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | below -15 | 10 | 0.39 | 0.35 | 0.26 | 0 | 2 | 1 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | -15 to +15 | 69 | 0.38 | 0.33 | 0.29 | 4 | 7 | 10 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | +15 to +45 | 58 | 0.31 | 0.30 | 0.39 | 8 | 3 | 4 |
| N = 3, 14 cm deep, l1 seed 1 at 1M (its best) | above +45 | 63 | 0.33 | 0.32 | 0.35 | 6 | 11 | 7 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | below -15 | 10 | 0.38 | 0.28 | 0.34 | 2 | 1 | 2 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | -15 to +15 | 69 | 0.36 | 0.31 | 0.33 | 4 | 8 | 8 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | +15 to +45 | 58 | 0.32 | 0.31 | 0.37 | 4 | 4 | 15 |
| N = 3, 14 cm deep, l1 seed 2 at 1M | above +45 | 63 | 0.38 | 0.32 | 0.29 | 5 | 7 | 16 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | below -15 | 10 | 0.38 | 0.34 | 0.28 | 0 | 1 | 0 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | -15 to +15 | 69 | 0.37 | 0.32 | 0.31 | 9 | 6 | 7 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | +15 to +45 | 58 | 0.32 | 0.31 | 0.37 | 12 | 5 | 6 |
| N = 3, 14 cm deep, l1 seed 2 at 800k (its best) | above +45 | 63 | 0.41 | 0.30 | 0.29 | 4 | 7 | 8 |

## 5. Replays at twice the step limit (60 starts per policy, this Mac)

The first 60 starts of the shape A check set by position in the file (fixed before looking), replayed with an 888-step limit and a per-step trace. The policy does not see the time, so up to step 444 an episode here is what the 444-step evaluation would give on this machine; the pod's episodes differ start by start.

| policy | cooperative by step 444 | falls by 444 | timeouts at 444 | of those, by step 888: success | fall | still not done |
|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | 10/60 | 18 | 27 | 0 | 0 | 27 |
| l1 seed 1 at 1M | 20/60 | 16 | 20 | 0 | 0 | 20 |
| l1 seed 2 at 1M | 16/60 | 17 | 22 | 0 | 0 | 22 |

What the timeouts at step 444 look like. Moving: in the last 5 s before step 444 the box centre moved more than 1 cm toward or away from the target, or its angle changed by more than 2 degrees. Stalled: every duck was commanded to stand still for 5 s straight at some point before step 444.

| policy | timeouts at 444 | box still moving | stalled | median step the stall began | no duck touching the box in the last 5 s | median distance left (m) | median angle error (deg) | median overlap |
|---|---|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | 27 | 0 | 26 | 161 | 26 | 0.241 | 7.8 | 0.30 |
| l1 seed 1 at 1M | 20 | 0 | 20 | 144 | 19 | 0.256 | 10.1 | 0.38 |
| l1 seed 2 at 1M | 22 | 2 | 19 | 125 | 20 | 0.227 | 14.7 | 0.46 |

Where the stalled episodes stopped (state at the step the stall began), by turn needed:

| policy | turn needed | stalled | median distance left (m) | median angle error (deg) | median overlap |
|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | -15 to +15 | 1 | 0.241 | 0.0 | 0.62 |
| n1 seed 1, no training at N = 3 | +15 to +45 | 10 | 0.235 | 4.3 | 0.59 |
| n1 seed 1, no training at N = 3 | above +45 | 15 | 0.252 | 11.8 | 0.17 |
| l1 seed 1 at 1M | below -15 | 2 | 0.249 | 26.2 | 0.18 |
| l1 seed 1 at 1M | -15 to +15 | 1 | 0.151 | 12.8 | 0.64 |
| l1 seed 1 at 1M | +15 to +45 | 6 | 0.221 | 8.3 | 0.50 |
| l1 seed 1 at 1M | above +45 | 11 | 0.272 | 15.9 | 0.20 |
| l1 seed 2 at 1M | +15 to +45 | 9 | 0.175 | 12.5 | 0.54 |
| l1 seed 2 at 1M | above +45 | 10 | 0.346 | 19.5 | 0.30 |

Stand-still and full-speed commands by position (share of an episode's steps up to step 444, mean over episodes). A is the left end seen from behind the ducks. Stand still: commanded forward speed below 0.02 m/s. Full speed: above 0.29 m/s (the maximum is 0.30).

| policy | turn needed | episodes | stand still A | B | C | full speed A | B | C |
|---|---|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | below -15 | 3 | 0.01 | 0.00 | 0.08 | 0.99 | 1.00 | 0.92 |
| n1 seed 1, no training at N = 3 | -15 to +15 | 12 | 0.12 | 0.14 | 0.19 | 0.87 | 0.86 | 0.80 |
| n1 seed 1, no training at N = 3 | +15 to +45 | 26 | 0.33 | 0.36 | 0.27 | 0.66 | 0.64 | 0.72 |
| n1 seed 1, no training at N = 3 | above +45 | 19 | 0.51 | 0.53 | 0.67 | 0.48 | 0.46 | 0.33 |
| l1 seed 1 at 1M | below -15 | 3 | 0.57 | 0.33 | 0.48 | 0.43 | 0.67 | 0.51 |
| l1 seed 1 at 1M | -15 to +15 | 12 | 0.05 | 0.08 | 0.11 | 0.95 | 0.92 | 0.89 |
| l1 seed 1 at 1M | +15 to +45 | 26 | 0.28 | 0.28 | 0.18 | 0.71 | 0.71 | 0.81 |
| l1 seed 1 at 1M | above +45 | 19 | 0.40 | 0.41 | 0.54 | 0.59 | 0.59 | 0.46 |
| l1 seed 2 at 1M | below -15 | 3 | 0.00 | 0.05 | 0.00 | 1.00 | 0.95 | 1.00 |
| l1 seed 2 at 1M | -15 to +15 | 12 | 0.00 | 0.11 | 0.15 | 1.00 | 0.89 | 0.84 |
| l1 seed 2 at 1M | +15 to +45 | 26 | 0.32 | 0.31 | 0.29 | 0.68 | 0.69 | 0.71 |
| l1 seed 2 at 1M | above +45 | 19 | 0.43 | 0.51 | 0.58 | 0.57 | 0.49 | 0.41 |

The same two shares counted only up to the step a stall began (the whole episode up to step 444 if it never stalled), so the stall itself is left out:

| policy | turn needed | episodes | stand still A | B | C | full speed A | B | C |
|---|---|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | below -15 | 3 | 0.01 | 0.00 | 0.08 | 0.99 | 1.00 | 0.92 |
| n1 seed 1, no training at N = 3 | -15 to +15 | 12 | 0.08 | 0.09 | 0.13 | 0.92 | 0.90 | 0.86 |
| n1 seed 1, no training at N = 3 | +15 to +45 | 26 | 0.14 | 0.17 | 0.09 | 0.85 | 0.82 | 0.91 |
| n1 seed 1, no training at N = 3 | above +45 | 19 | 0.24 | 0.21 | 0.44 | 0.75 | 0.78 | 0.55 |
| l1 seed 1 at 1M | below -15 | 3 | 0.43 | 0.02 | 0.21 | 0.57 | 0.98 | 0.77 |
| l1 seed 1 at 1M | -15 to +15 | 12 | 0.03 | 0.08 | 0.11 | 0.97 | 0.92 | 0.89 |
| l1 seed 1 at 1M | +15 to +45 | 26 | 0.15 | 0.14 | 0.02 | 0.84 | 0.85 | 0.98 |
| l1 seed 1 at 1M | above +45 | 19 | 0.11 | 0.12 | 0.37 | 0.88 | 0.87 | 0.63 |
| l1 seed 2 at 1M | below -15 | 3 | 0.00 | 0.05 | 0.00 | 1.00 | 0.95 | 1.00 |
| l1 seed 2 at 1M | -15 to +15 | 12 | 0.00 | 0.11 | 0.15 | 1.00 | 0.89 | 0.84 |
| l1 seed 2 at 1M | +15 to +45 | 26 | 0.10 | 0.10 | 0.05 | 0.89 | 0.90 | 0.95 |
| l1 seed 2 at 1M | above +45 | 19 | 0.13 | 0.21 | 0.36 | 0.87 | 0.78 | 0.64 |

The 2 s before a fall (falls by step 444). Command: the mean commanded forward speed as a share of the maximum.

| policy | falls | median fall step | ducks that fell: A | B | C | faller's command | the others' command | fallers at over 80% of full speed | median box speed toward the target in those 2 s (mm/step) | median over the whole episode |
|---|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | 18 | 84.0 | 0 | 6 | 13 | 0.82 | 0.67 | 11 of 19 | 1.1 | 4.4 |
| l1 seed 1 at 1M | 16 | 88.5 | 6 | 1 | 9 | 0.70 | 0.73 | 8 of 16 | 1.6 | 3.4 |
| l1 seed 2 at 1M | 17 | 85 | 6 | 6 | 5 | 0.77 | 0.75 | 10 of 17 | 2.0 | 4.4 |
