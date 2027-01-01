# Falls and stalls at N = 3 on the 14 cm box: replay tables

Made by `scripts/rl/l1_falls.py report` from per-step replays on a Mac (Darwin 27.2.0 arm64): every start of each case's check set (200), clean starts, at twice the case's step limit. The policy does not see the time, so up to the normal limit an episode is what the normal evaluation gives on this machine; the pods' episodes differ start by start. "Before a fall" means the last 10 control steps (2 s). Nothing was trained and no config file was changed; the 2-duck 14 cm box is built in memory (box [0.28, 0.14, 0.09], ducks the same 4.5 cm behind the rear face).

## 1. Outcomes

| case | cooperative by the limit | falls by the limit | timeouts at the limit | of those, by twice the limit: success | fall | not done | timeouts where the whole team stood still 5 s |
|---|---|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 (limit 130) | 132/200 | 8 | 59 | 5 | 2 | 52 | 9 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 (limit 130) | 118/200 | 9 | 73 | 1 | 2 | 68 | 23 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) (limit 444) | 36/200 | 86 | 70 | 0 | 0 | 69 | 55 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M (limit 444) | 58/200 | 73 | 64 | 1 | 0 | 63 | 61 |

Falls by the limit, by turn needed (falls / starts):

| case | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 0/11 | 0/72 | 4/54 | 4/63 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 1/11 | 0/72 | 5/54 | 3/63 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 2/10 | 28/69 | 30/58 | 26/63 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 6/10 | 23/69 | 15/58 | 29/63 |

## 2. Which duck falls, and whether it touched a neighbour

Role: by the duck's place along the box at the start. On a turn (turn needed over 15 degrees either way) the end duck on the outside of the turn is outer and the other end inner; on a straight push the two ends are both "end". A fall can involve more than one duck.

| case | falls | ducks that fell | on turns: outer | middle | inner | on straight pushes: end | middle | median fall step | faller touched another duck before the fall | median steps of the 10 it was touching | median gap to its nearest neighbour before the fall (m) | smallest such gap (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 8 | 8 | 3 | 0 | 5 | 0 | 0 | 91 | 4 of 8 | 2 | 0.140 | 0.079 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 9 | 9 | 2 | 0 | 7 | 0 | 0 | 85 | 5 of 9 | 3 | 0.142 | 0.103 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 86 | 87 | 22 | 15 | 22 | 24 | 4 | 83 | 85 of 87 | 8 | 0.084 | 0.024 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 73 | 74 | 16 | 11 | 24 | 19 | 4 | 86 | 71 of 74 | 9 | 0.079 | 0.037 |

For scale, how often ducks touch each other when nobody falls (episodes that end in success by the limit): share of steps with any two ducks touching, and the median gap between neighbours.

| case | successes | share of steps with ducks touching | median gap between neighbours (m) | same share in episodes that end in a fall | share of steps by pair (left to right) |
|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 132 | 9% | 0.154 | 31% | 1-2: 10% |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 118 | 27% | 0.144 | 42% | 1-2: 28% |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 43 | 68% | 0.147 | 87% | 1-2: 42%, 1-3: 3%, 2-3: 61% |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 63 | 71% | 0.145 | 81% | 1-2: 40%, 1-3: 3%, 2-3: 55% |

## 3. What the box was doing before a fall

Over the 2 s before each fall, first match: the box was turning (median turning rate 3 degrees per second or more); it was moving (3 mm per step or more); it was stopped with hardly any push (all ducks together under 1 N); it was stopped with the ducks' turning moments on it opposed (one duck turning it each way and the net under half of the sum); it was stopped with the ducks pushing the same way. Thresholds are this script's choice.

| case | falls | box turning (3 deg/s or more) | box moving (3 mm per step or more) | box stopped, ducks turning it against each other | box stopped, ducks pushing the same way | hardly any push on the box (under 1 N in all) |
|---|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 8 | 2 | 1 | 0 | 5 | 0 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 9 | 1 | 0 | 1 | 7 | 0 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 86 | 3 | 49 | 7 | 26 | 1 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 73 | 4 | 25 | 15 | 29 | 0 |

Medians over falls, in the 2 s before the fall (in brackets: the same over the episode's earlier steps):

| case | box movement (mm per step) | box turning rate (deg/s, absolute) | ducks touching the box (of N) | total force on the box (N) | force toward the target (N) | distance to the target (m) | overlap | box angle error (deg) | faller touching the box (share of steps) | faller's heading off the box's push direction (deg) | faller's forward command (share of full) | faller's turn command (absolute, share of full) | faller beyond the end of the box |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 0.55 (8.02) | 0.60 (4.97) | 1.70 (1.99) | 3.49 (5.05) | 0.35 (2.88) | 0.08 (0.08) | 0.82 (0.86) | 19.62 (19.63) | 0.80 (1.00) | 18.52 (0.72) | 0.95 (1.00) | 0.72 (0.84) | 6 of 8 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 0.78 (9.56) | 0.90 (3.96) | 1.10 (2.00) | 4.61 (4.84) | 0.06 (2.92) | 0.12 (0.12) | 0.73 (0.76) | 15.65 (11.71) | 0.80 (1.00) | 23.05 (0.80) | 1.00 (1.00) | 0.79 (0.80) | 8 of 9 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 3.38 (6.64) | 1.05 (1.58) | 2.70 (3.00) | 8.24 (7.83) | 1.86 (4.38) | 0.39 (0.42) | 0.05 (0.03) | 11.10 (11.25) | 1.00 (1.00) | 13.92 (2.62) | 0.90 (1.00) | 0.70 (0.88) | 53 of 86 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 2.43 (6.67) | 1.26 (2.10) | 2.40 (2.99) | 7.35 (7.67) | 2.07 (4.18) | 0.29 (0.31) | 0.18 (0.11) | 21.17 (20.47) | 0.90 (1.00) | 14.00 (1.50) | 0.90 (1.00) | 0.66 (0.86) | 36 of 73 |

## 4. The team-stands-still timeouts

Episodes still running at the limit in which every duck was commanded to stand still (forward command under 0.02 m/s, which puts the duck on its standing policy) for 5 s straight. "Stopped for good": the step a duck began the stand-still run it was in when the whole team stalled.

| case | stalled timeouts | median step the team stall began | earliest | latest | median steps from the first duck stopping for good to the last | first to stop, on turns: outer | middle | inner | first to stop, straight: end | middle | some duck moves again before the limit | before twice the limit | median distance left (m) | median overlap | median angle error (deg) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | 9 | 83 | 70 | 104 | 9 | 8 | 0 | 1 | 0 | 0 | 0 | 0 | 0.152 | 0.51 | 7.2 |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | 23 | 87 | 40 | 105 | 11 | 15 | 0 | 7 | 1 | 0 | 1 | 1 | 0.185 | 0.41 | 9.9 |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | 55 | 151 | 22 | 417 | 57 | 16 | 18 | 19 | 4 | 0 | 5 | 7 | 0.299 | 0.22 | 13.7 |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | 61 | 141 | 78 | 306 | 43 | 33 | 18 | 10 | 3 | 0 | 2 | 3 | 0.230 | 0.40 | 16.5 |

How long each duck uses the stand-still action, in the stalled timeouts: median steps held up to the limit, then (in brackets) median steps held before the team stall began.

| case | turn | episodes | outer / end | middle | inner |
|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | turn | 9 | 49 (8) |  | 47 (0) |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | straight | 1 | 69 (11) |  |  |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | turn | 22 | 51 (6) |  | 48 (0) |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | straight | 4 | 355 (35) | 292 (0) |  |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | turn | 51 | 345 (8) | 350 (23) | 343 (7) |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | straight | 3 | 336 (10) | 327 (11) |  |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | turn | 58 | 344 (33) | 332 (22) | 318 (0) |

For scale, the same in episodes that end in success by the limit (median steps held, and as a share of the episode):

| case | turn | episodes | outer / end | middle | inner |
|---|---|---|---|---|---|
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | straight | 70 | 0 (0%) |  |  |
| N = 2, 10 cm deep box (the task in use), n1 seed 1 | turn | 62 | 3 (5%) |  | 0 (0%) |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | straight | 71 | 0 (0%) |  |  |
| N = 2, 14 cm deep box (built in memory), n1 seed 1 | turn | 47 | 1 (1%) |  | 0 (0%) |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | straight | 33 | 0 (0%) | 0 (0%) |  |
| N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3) | turn | 10 | 19 (22%) | 4 (5%) | 0 (0%) |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | straight | 42 | 0 (0%) | 0 (0%) |  |
| N = 3, 14 cm deep box, l1 seed 1 at 1M | turn | 21 | 12 (17%) | 0 (0%) | 0 (0%) |
