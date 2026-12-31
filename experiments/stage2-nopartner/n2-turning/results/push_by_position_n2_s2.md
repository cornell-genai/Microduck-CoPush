# Push by position during turns: n2_s2

Written by `scripts/rl/push_log.py report` from `runs/stage2-nopartner-n2/pushlog/n2_s2.json` (60 replayed episodes of `runs/stage2-nopartner-n2/s2/best.zip@own`, sample seed 0; 60 of 60 replays identical to the cached evaluation). The sample and every definition were fixed in the script before any log was read: a turning step is a 0.2 s step in which the box rotates at least 10 degrees per second; the outer duck is the one toward the end of the box that swings forward (the left duck in a clockwise turn); a duck's share is its contact impulse (force size x time) over those steps divided by both ducks'. 50% means the two pushed equally. Means with a normal 95% interval over episodes.

## Outer duck's share of the pushing during turning steps

| episodes | turning steps per episode (mean) | outer share, contact force | outer share, force along box-to-target | outer share, turning moment | episodes where the outer duck did more (contact force) |
|---|---|---|---|---|---|
| all replayed (60) | 19.1 | 53.2% (52.1 to 54.4), median 51.9%, n 59 | 54.0% (51.8 to 56.3), median 50.2%, n 59 | 74.5% (72.8 to 76.1), median 74.4%, n 59 | 46 of 59 |
| successes (30) | 18.1 | 52.6% (51.2 to 54.1), median 51.3%, n 29 | 50.7% (48.7 to 52.8), median 48.5%, n 29 | 73.4% (71.6 to 75.3), median 73.9%, n 29 | 22 of 29 |
| failures (30) | 20.1 | 53.8% (52.0 to 55.6), median 52.5%, n 30 | 57.2% (53.6 to 60.8), median 54.9%, n 30 | 75.4% (72.8 to 78.0), median 76.5%, n 30 | 24 of 30 |
| +15 to +45, successes (10) | 9.2 | 51.9% (49.7 to 54.1), median 51.8%, n 9 | 51.7% (47.6 to 55.7), median 49.7%, n 9 | 68.8% (66.4 to 71.3), median 67.7%, n 9 | 7 of 9 |
| +15 to +45, failures (5) | 16.0 | 57.3% (54.3 to 60.2), median 56.8%, n 5 | 61.4% (49.6 to 73.2), median 56.6%, n 5 | 68.1% (56.4 to 79.8), median 72.9%, n 5 | 5 of 5 |
| above +45, successes (20) | 22.5 | 52.9% (51.1 to 54.8), median 51.2%, n 20 | 50.3% (48.0 to 52.7), median 48.1%, n 20 | 75.5% (73.8 to 77.3), median 74.3%, n 20 | 15 of 20 |
| above +45, failures (25) | 20.9 | 53.1% (51.1 to 55.0), median 51.6%, n 25 | 56.4% (52.6 to 60.1), median 53.8%, n 25 | 76.9% (75.0 to 78.7), median 76.7%, n 25 | 19 of 25 |

## The same question per duck: duck A's share of the contact force by what the box is doing

Duck A stands on the left, so it is the outer duck in a clockwise turn and the inner duck in a counter-clockwise turn. If the outer duck pushes harder, duck A's share is higher in clockwise steps than in counter-clockwise steps.

| episodes | clockwise steps (A outer) | counter-clockwise steps (A inner) | steps with no turn | whole episode | clockwise minus counter-clockwise, same episode |
|---|---|---|---|---|---|
| all replayed (60) | 50.7% (49.4 to 52.0), median 51.0%, n 59 | 39.7% (36.0 to 43.4), median 44.8%, n 51 | 44.5% (43.1 to 46.0), median 45.5%, n 60 | 45.1% (43.7 to 46.5), median 46.2%, n 60 | +11.6 points (+7.7 to +15.5), n 51 |
| successes (30) | 50.8% (49.6 to 52.0), median 51.0%, n 29 | 43.1% (38.5 to 47.7), median 46.9%, n 28 | 46.7% (45.6 to 47.8), median 47.4%, n 30 | 47.1% (46.0 to 48.2), median 47.9%, n 30 | +7.6 points (+2.6 to +12.5), n 28 |
| failures (30) | 50.7% (48.4 to 53.0), median 51.4%, n 30 | 35.6% (29.9 to 41.2), median 41.0%, n 23 | 42.3% (39.9 to 44.8), median 43.7%, n 30 | 43.1% (40.8 to 45.5), median 44.8%, n 30 | +16.5 points (+10.8 to +22.3), n 23 |

## Added after the first read: the outer duck by the turn the task still needs

The first table calls a duck outer by the box's own rotation, and a box turns toward the side that pushes less, so that table is partly true by mechanics: it cannot by itself show a learned split. This second measure was added after the first table was read (so it is not pre-set). A step counts when the pushing face is at least 15 degrees off the bearing to the target; the outer duck is the one on the outside of the turn that would point the face at the target, whichever way the box is actually moving.

| episodes | such steps per episode (mean) | outer duck's share of the contact force | episodes where the outer duck did more |
|---|---|---|---|
| all replayed (60) | 89.2 | 49.2% (48.1 to 50.4), median 49.5%, n 60 | 26 of 60 |
| successes (30) | 69.7 | 49.6% (48.7 to 50.4), median 49.0%, n 30 | 12 of 30 |
| failures (30) | 108.7 | 48.9% (46.8 to 51.1), median 49.8%, n 30 | 14 of 30 |
| +15 to +45, successes (10) | 41.9 | 49.1% (47.5 to 50.7), median 48.7%, n 10 | 4 of 10 |
| +15 to +45, failures (5) | 100.4 | 52.0% (50.2 to 53.8), median 52.2%, n 5 | 4 of 5 |
| above +45, successes (20) | 83.5 | 49.8% (48.8 to 50.7), median 49.1%, n 20 | 8 of 20 |
| above +45, failures (25) | 110.3 | 48.3% (45.8 to 50.8), median 48.0%, n 25 | 10 of 25 |

## What the box angle did in the replayed failures

| turn angle | failures replayed | timeouts | falls | angle came within 15 degrees at some point | first step it did: median (10th to 90th) | then left the 15-degree band again | angle off at the last step | of those, still improving | share inside still rising at the end | net box rotation, deg: median (negative = clockwise) |
|---|---|---|---|---|---|---|---|---|---|---|
| +15 to +45 | 5 | 5 | 0 | 5 | 1 (1 to 10) | 5 of 5 | 0 of 5 timeouts | 0 of 0 | 0 of 5 timeouts | -6 |
| above +45 | 25 | 20 | 4 | 25 | 25 (1 to 29) | 24 of 25 | 13 of 20 timeouts | 6 of 13 | 5 of 20 timeouts | -52 |
| both bins | 30 | 25 | 4 | 30 | 22 (1 to 28) | 29 of 30 | 13 of 25 timeouts | 6 of 13 | 5 of 25 timeouts | -47 |

For comparison, the 30 replayed successes: the angle first came within 15 degrees at step 9 (median; 10th to 90th 1 to 27), 30 of 30 left the band again before succeeding, and they ended at step 92 (median).
