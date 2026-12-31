# Push by position during turns: n1_s1

Written by `scripts/rl/push_log.py report` from `runs/stage2-nopartner-n2/pushlog/n1_s1.json` (60 replayed episodes of `runs/stage2-nopartner-n1/s1/best.zip@own`, sample seed 0; 60 of 60 replays identical to the cached evaluation). The sample and every definition were fixed in the script before any log was read: a turning step is a 0.2 s step in which the box rotates at least 10 degrees per second; the outer duck is the one toward the end of the box that swings forward (the left duck in a clockwise turn); a duck's share is its contact impulse (force size x time) over those steps divided by both ducks'. 50% means the two pushed equally. Means with a normal 95% interval over episodes.

## Outer duck's share of the pushing during turning steps

| episodes | turning steps per episode (mean) | outer share, contact force | outer share, force along box-to-target | outer share, turning moment | episodes where the outer duck did more (contact force) |
|---|---|---|---|---|---|
| all replayed (60) | 17.1 | 53.8% (51.8 to 55.7), median 52.2%, n 60 | 54.5% (51.9 to 57.2), median 50.5%, n 60 | 75.8% (74.2 to 77.3), median 75.5%, n 60 | 36 of 60 |
| successes (30) | 15.8 | 52.4% (50.8 to 54.1), median 50.8%, n 30 | 52.3% (49.4 to 55.2), median 48.9%, n 30 | 75.4% (74.1 to 76.7), median 76.1%, n 30 | 17 of 30 |
| failures (30) | 18.3 | 55.1% (51.5 to 58.6), median 54.3%, n 30 | 56.8% (52.6 to 61.0), median 55.5%, n 30 | 76.1% (73.3 to 78.9), median 74.6%, n 30 | 19 of 30 |
| +15 to +45, successes (10) | 12.8 | 50.4% (48.2 to 52.5), median 50.1%, n 10 | 46.9% (45.6 to 48.3), median 47.4%, n 10 | 74.4% (71.7 to 77.2), median 75.0%, n 10 | 5 of 10 |
| +15 to +45, failures (5) | 15.0 | 51.7% (46.2 to 57.2), median 49.3%, n 5 | 48.9% (41.7 to 56.1), median 47.1%, n 5 | 71.8% (65.9 to 77.7), median 71.9%, n 5 | 2 of 5 |
| above +45, successes (20) | 17.2 | 53.5% (51.4 to 55.6), median 53.5%, n 20 | 55.0% (51.1 to 58.8), median 53.5%, n 20 | 75.9% (74.6 to 77.2), median 76.5%, n 20 | 12 of 20 |
| above +45, failures (25) | 19.0 | 55.7% (51.6 to 59.9), median 54.5%, n 25 | 58.4% (53.7 to 63.1), median 57.2%, n 25 | 77.0% (73.9 to 80.0), median 75.6%, n 25 | 17 of 25 |

## The same question per duck: duck A's share of the contact force by what the box is doing

Duck A stands on the left, so it is the outer duck in a clockwise turn and the inner duck in a counter-clockwise turn. If the outer duck pushes harder, duck A's share is higher in clockwise steps than in counter-clockwise steps.

| episodes | clockwise steps (A outer) | counter-clockwise steps (A inner) | steps with no turn | whole episode | clockwise minus counter-clockwise, same episode |
|---|---|---|---|---|---|
| all replayed (60) | 51.6% (49.5 to 53.7), median 50.7%, n 59 | 39.6% (34.8 to 44.4), median 47.9%, n 51 | 45.3% (43.0 to 47.5), median 44.7%, n 59 | 46.2% (44.0 to 48.3), median 45.6%, n 60 | +11.7 points (+6.2 to +17.2), n 50 |
| successes (30) | 51.1% (49.9 to 52.3), median 50.5%, n 30 | 41.0% (35.4 to 46.6), median 48.3%, n 30 | 46.2% (45.1 to 47.4), median 46.4%, n 30 | 46.9% (46.0 to 47.8), median 46.8%, n 30 | +10.1 points (+3.8 to +16.4), n 30 |
| failures (30) | 52.0% (47.9 to 56.1), median 51.2%, n 29 | 37.6% (29.0 to 46.2), median 47.9%, n 21 | 44.3% (39.9 to 48.7), median 43.6%, n 29 | 45.4% (41.3 to 49.6), median 44.6%, n 30 | +14.1 points (+3.9 to +24.3), n 20 |

## Added after the first read: the outer duck by the turn the task still needs

The first table calls a duck outer by the box's own rotation, and a box turns toward the side that pushes less, so that table is partly true by mechanics: it cannot by itself show a learned split. This second measure was added after the first table was read (so it is not pre-set). A step counts when the pushing face is at least 15 degrees off the bearing to the target; the outer duck is the one on the outside of the turn that would point the face at the target, whichever way the box is actually moving.

| episodes | such steps per episode (mean) | outer duck's share of the contact force | episodes where the outer duck did more |
|---|---|---|---|
| all replayed (60) | 88.1 | 51.4% (49.4 to 53.3), median 50.5%, n 60 | 37 of 60 |
| successes (30) | 77.0 | 50.7% (49.3 to 52.0), median 50.2%, n 30 | 17 of 30 |
| failures (30) | 99.2 | 52.1% (48.4 to 55.8), median 51.0%, n 30 | 20 of 30 |
| +15 to +45, successes (10) | 61.6 | 50.4% (49.0 to 51.8), median 50.4%, n 10 | 7 of 10 |
| +15 to +45, failures (5) | 90.4 | 53.7% (49.8 to 57.6), median 51.0%, n 5 | 5 of 5 |
| above +45, successes (20) | 84.7 | 50.8% (48.9 to 52.7), median 49.9%, n 20 | 10 of 20 |
| above +45, failures (25) | 101.0 | 51.7% (47.3 to 56.1), median 51.0%, n 25 | 15 of 25 |

## What the box angle did in the replayed failures

| turn angle | failures replayed | timeouts | falls | angle came within 15 degrees at some point | first step it did: median (10th to 90th) | then left the 15-degree band again | angle off at the last step | of those, still improving | share inside still rising at the end | net box rotation, deg: median (negative = clockwise) |
|---|---|---|---|---|---|---|---|---|---|---|
| +15 to +45 | 5 | 4 | 1 | 5 | 1 (1 to 1) | 5 of 5 | 1 of 4 timeouts | 0 of 1 | 0 of 4 timeouts | -17 |
| above +45 | 25 | 19 | 6 | 24 | 18 (1 to 30) | 24 of 24 | 16 of 19 timeouts | 7 of 16 | 7 of 19 timeouts | -54 |
| both bins | 30 | 23 | 7 | 29 | 17 (1 to 29) | 29 of 29 | 17 of 23 timeouts | 7 of 17 | 7 of 23 timeouts | -50 |

For comparison, the 30 replayed successes: the angle first came within 15 degrees at step 12 (median; 10th to 90th 1 to 22), 30 of 30 left the band again before succeeding, and they ended at step 88 (median).
