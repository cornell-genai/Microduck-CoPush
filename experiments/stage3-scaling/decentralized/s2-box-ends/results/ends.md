# s2 box-ends test: the 0.68 m box with ducks 20 cm apart, next to boxes A and W

Made by `scripts/rl/l1_falls.py ends` from per-step replays on a Mac: 200 clean check starts per case (the same box and target poses for all three boxes), every duck active, 444-step limit. A: 0.48 m long, ducks 20 cm apart. E: 0.68 m long, 20 cm apart. W: 0.68 m long, 30 cm apart. All 14 cm deep, 0.90 kg. Nothing was trained.

## The rule (fixed before the runs)

The longer box explains the drop in falls if box E has at most 51 (n1 seed 1) and at most 50 (l1 seed 1 at 1M) falls; the spacing explains it if box E has at least 69 and at least 62; anything else is both, or not settled.

| policy | falls, A | falls, E | falls, W | longer box if at most | spacing if at least |
|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | 86/200 | 66/200 | 34/200 | 51 | 69 |
| l1 seed 1 at 1M | 73/200 | 51/200 | 39/200 | 50 | 62 |

**Both, or not settled.**

## Side by side

**n1 seed 1, no training at N = 3**

| | A: 0.48 m, 20 cm | E: 0.68 m, 20 cm | W: 0.68 m, 30 cm |
|---|---|---|---|
| cooperative success (of 200) | 36 | 51 | 66 |
| task success | 43 | 55 | 69 |
| falls within 444 steps | 86 | 66 | 34 |
| falls within the first 130 steps | 77 | 54 | 32 |
| timeouts at 444 steps | 70 | 79 | 97 |
| team stalls (every duck standing still 5 s straight) | 55 | 70 | 93 |
| median step the team stall began | 151 | 162 | 150 |
| steps with two ducks touching, in successes | 68% | 84% | 68% |
| steps with two ducks touching, every episode, before any team stall | 60% | 60% | 49% |
| median distance between neighbours in successes (m) | 0.147 | 0.136 | 0.154 |
| ducks that fell | 87 | 68 | 35 |
| end ducks that fell; of those, past the end of the box in the last 2 s | 68; 51 | 46; 8 | 20; 4 |
| middle ducks that fell | 19 | 22 | 15 |
| end ducks ever past the end of the box (of 400) | 123 (31%) | 33 (8%) | 17 (4%) |
| first to stand still in team stalls, on turns: outer, middle, inner | 16, 18, 19 | 19, 19, 32 | 13, 35, 41 |
| first to stand still, straight pushes: end, middle | 4, 0 | 2, 1 | 6, 1 |
| turn needed below -15: cooperative, falls (of 10) | 1, 2 | 1, 4 | 4, 3 |
| turn needed -15 to +15: cooperative, falls (of 69) | 30, 28 | 41, 20 | 54, 7 |
| turn needed +15 to +45: cooperative, falls (of 58) | 5, 30 | 9, 25 | 8, 14 |
| turn needed above +45: cooperative, falls (of 63) | 0, 26 | 0, 17 | 0, 10 |

Paired on the same 200 starts, in points with 95% intervals. E minus A: falls -10.0 (-18.8 to -1.2), cooperative success +7.5 (0.8 to 14.2). E minus W: falls +16.0 (7.8 to 24.2), cooperative success -7.5 (-13.7 to -1.3).

**l1 seed 1 at 1M**

| | A: 0.48 m, 20 cm | E: 0.68 m, 20 cm | W: 0.68 m, 30 cm |
|---|---|---|---|
| cooperative success (of 200) | 58 | 61 | 76 |
| task success | 63 | 71 | 78 |
| falls within 444 steps | 73 | 51 | 39 |
| falls within the first 130 steps | 65 | 42 | 31 |
| timeouts at 444 steps | 64 | 78 | 82 |
| team stalls (every duck standing still 5 s straight) | 61 | 72 | 73 |
| median step the team stall began | 141 | 156 | 157 |
| steps with two ducks touching, in successes | 71% | 73% | 52% |
| steps with two ducks touching, every episode, before any team stall | 70% | 66% | 52% |
| median distance between neighbours in successes (m) | 0.145 | 0.144 | 0.201 |
| ducks that fell | 74 | 52 | 39 |
| end ducks that fell; of those, past the end of the box in the last 2 s | 59; 34 | 27; 10 | 18; 3 |
| middle ducks that fell | 15 | 25 | 21 |
| end ducks ever past the end of the box (of 400) | 91 (23%) | 35 (9%) | 41 (10%) |
| first to stand still in team stalls, on turns: outer, middle, inner | 33, 18, 10 | 31, 14, 27 | 20, 12, 42 |
| first to stand still, straight pushes: end, middle | 3, 0 | 3, 0 | 2, 0 |
| turn needed below -15: cooperative, falls (of 10) | 2, 6 | 1, 4 | 2, 3 |
| turn needed -15 to +15: cooperative, falls (of 69) | 39, 23 | 42, 16 | 59, 7 |
| turn needed +15 to +45: cooperative, falls (of 58) | 17, 15 | 18, 13 | 15, 15 |
| turn needed above +45: cooperative, falls (of 63) | 0, 29 | 0, 18 | 0, 14 |

Paired on the same 200 starts, in points with 95% intervals. E minus A: falls -11.0 (-19.7 to -2.3), cooperative success +1.5 (-4.8 to 7.8). E minus W: falls +6.0 (-1.7 to 13.7), cooperative success -7.5 (-13.0 to -2.0).

