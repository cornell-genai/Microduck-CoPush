# h1 successes: how much of the box ends up inside the target

Replay of every h1 task success (centre rule: the box CENTRE inside, yaw within 15 degrees, both ducks up, held 1 s) of the three picks (runs/d2-heavybox-h1/s{1,2,3}/best.zip) on the 200-start heavy sets clean, noisy, L1, L2, deterministic, h1's own config, one worker. 1623 episodes replayed; reason and step count differ from `h1-heavy-finetune/results/episodes_200.json` in 0 of them. Overlap = share of the box footprint inside the target at the END of the episode (the moment the success hold finished), by `copush/overlap.py`. 'At entry' = at the moment the centre first came inside.

| group | n | min | p10 | median | p90 | mean | under 50% | 50 to 80% | over 80% | median at entry | mean final yaw error (deg) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| seed 1, clean | 143 | 33% | 57% | 85% | 99% | 82% | 4 | 57 | 82 | 47% | 7.5 |
| seed 2, clean | 142 | 41% | 67% | 92% | 100% | 86% | 2 | 38 | 102 | 47% | 7.6 |
| seed 3, clean | 139 | 42% | 66% | 88% | 98% | 85% | 4 | 35 | 100 | 47% | 8.6 |
| seed 1, noisy | 139 | 33% | 60% | 87% | 99% | 83% | 3 | 52 | 84 | 46% | 7.0 |
| seed 2, noisy | 142 | 39% | 67% | 94% | 100% | 88% | 2 | 32 | 108 | 50% | 7.4 |
| seed 3, noisy | 129 | 32% | 66% | 92% | 99% | 86% | 2 | 36 | 91 | 48% | 8.4 |
| seed 1, L1 | 134 | 34% | 55% | 85% | 100% | 80% | 8 | 53 | 73 | 44% | 7.0 |
| seed 2, L1 | 143 | 31% | 65% | 92% | 100% | 87% | 5 | 33 | 105 | 49% | 7.6 |
| seed 3, L1 | 125 | 39% | 63% | 92% | 98% | 85% | 3 | 35 | 87 | 48% | 8.4 |
| seed 1, L2 | 131 | 40% | 55% | 86% | 100% | 81% | 6 | 53 | 72 | 49% | 7.1 |
| seed 2, L2 | 133 | 37% | 59% | 95% | 100% | 86% | 4 | 36 | 93 | 50% | 7.3 |
| seed 3, L2 | 123 | 33% | 61% | 89% | 99% | 84% | 4 | 35 | 84 | 47% | 8.5 |
| **pooled** | | | | | | | | | | | |
| ALL (pooled) | 1623 | 31% | 60% | 90% | 100% | 84% | 47 | 495 | 1081 | 48% | 7.7 |
| seed 1 (pooled) | 547 | 33% | 56% | 85% | 100% | 81% | 21 | 215 | 311 | 47% | 7.2 |
| seed 2 (pooled) | 560 | 31% | 64% | 93% | 100% | 87% | 13 | 139 | 408 | 49% | 7.5 |
| seed 3 (pooled) | 516 | 32% | 63% | 90% | 98% | 85% | 13 | 141 | 362 | 48% | 8.5 |
| clean (pooled) | 424 | 33% | 61% | 88% | 99% | 84% | 10 | 130 | 284 | 47% | 7.9 |
| noisy (pooled) | 410 | 32% | 64% | 91% | 99% | 85% | 7 | 120 | 283 | 48% | 7.6 |
| L1 (pooled) | 402 | 31% | 60% | 89% | 100% | 84% | 16 | 121 | 265 | 48% | 7.6 |
| L2 (pooled) | 387 | 33% | 57% | 90% | 100% | 83% | 14 | 124 | 249 | 49% | 7.6 |

## Geometry (box 28 x 10 cm, target 40 x 20 cm)

The target's long side (40 cm) is along world y and its short side (20 cm) along world x; the box starts with its long axis near world y. On every start of every set a straight push toward the target centre crosses a SHORT (20 cm) edge first, so the zone's depth, 20 cm, is the dimension along the push, and the box is 10 cm deep along it when it is square to the zone. The push direction is 12 to 41 degrees off the depth axis (median about 26).

How far inside the zone edge the box centre must be (cm, entering across the depth, centred along the length) for a share of the box to be inside:

| share of the box inside | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---|---|---|---|---|---|
| square to the zone | 0.0 | 1.0 | 2.0 | 3.0 | 4.0 | 5.0 |
| turned 15 degrees | 0.0 | 1.0 | 2.0 | 3.2 | 4.7 | 8.5 |

Region of centre positions that give at least 80% inside (the 'centre window'; the centre rule accepts the whole 800 cm2 zone):

| box | depth, centre within (cm of the zone centre) | length, centre within (cm) | area (cm2) | share of the zone |
|---|---|---|---|---|
| square to the zone | +-7.0 | +-11.6 | 306 | 38% |
| turned 15 degrees | +-6.8 | +-11.8 | 292 | 36% |

The lowest overlap a box with its centre just inside can have: 25% square to the zone (a corner), 17% turned 15 degrees.
