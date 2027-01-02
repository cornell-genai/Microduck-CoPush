# g1 part 1: the drift test (exploratory)

Made by `scripts/rl/g1_drift.py` from the existing per-step Mac replays (200 clean check starts per case, rows up to the step limit). Distances are from the box centre along the box's long side, in cm. Each duck in each episode gives its median over the first second (5 steps) and over its last 10 s (50 steps); the table shows the median of those over ducks and episodes.

## The rule

Supported if, in all six 3-duck cases, the end ducks' figure for the last 10 s is closer to 10 cm than to their start (below 15 cm on boxes A and E, below 20 cm on box W) and the middle duck's is at most 5 cm.

| box | policy | end ducks start | end ducks, last 10 s | closer to 10 cm? | middle duck, last 10 s | within 5 cm? | both |
|---|---|---|---|---|---|---|---|
| A | n1 seed 1 | 20.0 | 14.1 | yes | 5.6 | no | no |
| A | l1 seed 1 at 1M | 20.0 | 15.3 | no | 5.7 | no | no |
| E | n1 seed 1 | 20.0 | 13.6 | yes | 6.0 | no | no |
| E | l1 seed 1 at 1M | 20.0 | 15.3 | no | 6.0 | no | no |
| W | n1 seed 1 | 30.0 | 14.5 | yes | 6.7 | no | no |
| W | l1 seed 1 at 1M | 30.0 | 17.0 | yes | 7.6 | no | no |

**NOT SUPPORTED by the rule. Cases that fail: box A, n1 seed 1; box A, l1 seed 1 at 1M; box E, n1 seed 1; box E, l1 seed 1 at 1M; box W, n1 seed 1; box W, l1 seed 1 at 1M.**

## By outcome, and straight pushes against turns

"Team stall" is an episode still running at the step limit in which every duck stood still for 5 s straight; "other" is a timeout without a stall, or the box lost. Straight is a turn needed within 15 degrees either way.

**Box A, n1 seed 1** (ducks start 20.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 19.2 | 14.1 | 0.6 | 5.6 |
| success, straight | 33 | 19.2 | 14.3 | 0.8 | 7.2 |
| success, turns | 10 | 19.3 | 14.6 | 0.5 | 6.8 |
| fall, straight | 28 | 19.2 | 13.0 | 0.7 | 6.2 |
| fall, turns | 58 | 19.2 | 13.5 | 0.6 | 4.0 |
| team stall, straight | 4 | 19.3 | 25.4 | 0.8 | 12.3 |
| team stall, turns | 51 | 19.2 | 14.4 | 0.5 | 4.5 |
| other, straight | 4 | 19.3 | 40.8 | 0.8 | 131.1 |
| other, turns | 12 | 19.2 | 24.2 | 0.6 | 52.6 |

**Box A, l1 seed 1 at 1M** (ducks start 20.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 19.4 | 15.3 | 0.5 | 5.7 |
| success, straight | 42 | 19.4 | 14.6 | 0.5 | 6.3 |
| success, turns | 21 | 19.5 | 16.0 | 0.5 | 5.1 |
| fall, straight | 23 | 19.4 | 13.5 | 0.7 | 5.3 |
| fall, turns | 50 | 19.4 | 12.9 | 0.5 | 5.3 |
| team stall, straight | 3 | 19.4 | 15.8 | 0.7 | 4.3 |
| team stall, turns | 58 | 19.4 | 16.6 | 0.5 | 6.5 |
| other, straight | 1 | 19.4 | 431.7 | 0.8 | 22.1 |
| other, turns | 2 | 19.4 | 32.4 | 0.4 | 6.9 |

**Box E, n1 seed 1** (ducks start 20.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 19.2 | 13.6 | 0.6 | 6.0 |
| success, straight | 45 | 19.2 | 12.2 | 0.7 | 7.9 |
| success, turns | 10 | 19.3 | 13.9 | 0.5 | 5.5 |
| fall, straight | 20 | 19.2 | 14.3 | 0.8 | 6.6 |
| fall, turns | 46 | 19.2 | 12.5 | 0.6 | 4.1 |
| team stall, straight | 3 | 19.3 | 26.7 | 0.7 | 21.8 |
| team stall, turns | 67 | 19.2 | 14.6 | 0.6 | 4.1 |
| other, straight | 1 | 19.3 | 406.5 | 0.8 | 19.0 |
| other, turns | 8 | 19.2 | 40.9 | 0.7 | 29.3 |

**Box E, l1 seed 1 at 1M** (ducks start 20.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 19.4 | 15.3 | 0.6 | 6.0 |
| success, straight | 49 | 19.4 | 15.8 | 0.6 | 7.1 |
| success, turns | 22 | 19.5 | 15.4 | 0.5 | 5.9 |
| fall, straight | 16 | 19.3 | 13.6 | 0.8 | 6.7 |
| fall, turns | 35 | 19.4 | 13.2 | 0.6 | 5.3 |
| team stall, straight | 3 | 19.2 | 22.4 | 0.8 | 10.3 |
| team stall, turns | 69 | 19.4 | 15.8 | 0.5 | 4.4 |
| other, straight | 1 | 19.2 | 307.8 | 0.8 | 23.4 |
| other, turns | 5 | 19.4 | 39.5 | 0.7 | 66.2 |

**Box W, n1 seed 1** (ducks start 30.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 29.2 | 14.5 | 0.6 | 6.7 |
| success, straight | 55 | 29.2 | 14.5 | 0.8 | 8.0 |
| success, turns | 14 | 29.3 | 15.8 | 0.5 | 5.8 |
| fall, straight | 7 | 29.2 | 20.0 | 0.8 | 7.4 |
| fall, turns | 27 | 29.2 | 14.7 | 0.6 | 5.5 |
| team stall, straight | 7 | 29.2 | 16.0 | 0.8 | 10.8 |
| team stall, turns | 86 | 29.2 | 13.4 | 0.5 | 4.7 |
| other, turns | 4 | 29.1 | 36.5 | 0.5 | 40.8 |

**Box W, l1 seed 1 at 1M** (ducks start 30.0 cm from the centre, middle duck at 0)

| outcome | episodes | end ducks: first second | last 10 s | middle duck: first second | last 10 s |
|---|---|---|---|---|---|
| all episodes | 200 | 29.3 | 17.0 | 0.6 | 7.6 |
| success, straight | 60 | 29.3 | 18.8 | 0.7 | 8.3 |
| success, turns | 18 | 29.4 | 18.0 | 0.5 | 7.5 |
| fall, straight | 7 | 29.2 | 17.3 | 0.8 | 8.7 |
| fall, turns | 32 | 29.3 | 13.8 | 0.6 | 4.3 |
| team stall, straight | 2 | 29.4 | 20.7 | 0.8 | 5.8 |
| team stall, turns | 71 | 29.2 | 15.6 | 0.5 | 6.6 |
| other, turns | 10 | 29.2 | 46.6 | 0.6 | 36.1 |

**2 ducks, 10 cm deep box, n1 seed 1** (ducks start 10.0 cm from the centre)

| outcome | episodes | end ducks: first second | last 10 s |
|---|---|---|---|
| all episodes | 200 | 9.5 | 7.9 |
| success, straight | 70 | 9.3 | 7.8 |
| success, turns | 62 | 9.6 | 7.7 |
| fall, turns | 8 | 9.9 | 8.2 |
| team stall, turns | 9 | 9.6 | 10.0 |
| other, straight | 2 | 9.2 | 7.2 |
| other, turns | 49 | 9.6 | 9.9 |

**2 ducks, 14 cm deep box, n1 seed 1** (ducks start 10.0 cm from the centre)

| outcome | episodes | end ducks: first second | last 10 s |
|---|---|---|---|
| all episodes | 200 | 9.5 | 7.5 |
| success, straight | 71 | 9.2 | 7.3 |
| success, turns | 47 | 9.5 | 7.2 |
| fall, turns | 9 | 9.6 | 7.0 |
| team stall, straight | 1 | 9.2 | 10.1 |
| team stall, turns | 22 | 9.7 | 9.4 |
| other, turns | 50 | 9.7 | 10.4 |

## Figures

Three episodes per outcome, the three lowest start ids of that outcome (fixed before looking): `figures/drift_n3a_start.png`; `figures/drift_n3a_s1.png`; `figures/drift_n3e_start.png`; `figures/drift_n3e_s1.png`; `figures/drift_n3w_start.png`; `figures/drift_n3w_s1.png`; `figures/drift_n2_10.png`; `figures/drift_n2_14.png`.
