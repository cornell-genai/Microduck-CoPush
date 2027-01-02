# s1 spacing test: ducks 30 cm apart against 20 cm at N = 3

Made by `scripts/rl/l1_falls.py spacing` from per-step replays on a Mac: 200 clean check starts per case (the same box and target poses for both boxes), every duck active, both boxes with a 444-step limit. 20 cm: the 0.48 m long, 14 cm deep box. 30 cm: the 0.68 m long, 14 cm deep box. Both 0.90 kg. Nothing was trained.

## The rule (fixed before the runs)

Crowding is confirmed as the main cause if falls drop by at least half and touching drops below 30% of steps (both policies, falls within the step limit, touching in episodes that end in success).

| policy | falls, 20 cm | falls, 30 cm | at most half | touching in successes, 20 cm | 30 cm | below 30% | both met |
|---|---|---|---|---|---|---|---|
| n1 seed 1, no training at N = 3 | 86/200 | 34/200 | yes | 68% | 68% | no | no |
| l1 seed 1 at 1M | 73/200 | 39/200 | no | 71% | 52% | no | no |

**NOT CONFIRMED by the rule: not every policy meets both conditions.**

## Side by side

**n1 seed 1, no training at N = 3**

| | 20 cm | 30 cm |
|---|---|---|
| cooperative success (of 200) | 36 | 66 |
| task success | 43 | 69 |
| falls within 444 steps | 86 | 34 |
| falls within the first 130 steps | 77 | 32 |
| timeouts at 444 steps | 70 | 97 |
| team stalls (every duck standing still 5 s straight) | 55 | 93 |
| median step the team stall began | 151 | 150 |
| steps with two ducks touching, in successes | 68% | 68% |
| steps with two ducks touching, every episode, before any team stall | 60% | 49% |
| median gap between neighbours in successes (m) | 0.147 | 0.154 |
| ducks that fell | 87 | 35 |
| end ducks that fell, and of those past the end of the box in the last 2 s | 68, 51 | 20, 4 |
| end ducks ever past the end of the box (of 400) | 123 (31%) | 17 (4%) |
| first to stand still in team stalls, on turns: outer, middle, inner | 16, 18, 19 | 13, 35, 41 |
| first to stand still, straight pushes: end, middle | 4, 0 | 6, 1 |
| turn needed below -15: cooperative, falls (of 10) | 1, 2 | 4, 3 |
| turn needed -15 to +15: cooperative, falls (of 69) | 30, 28 | 54, 7 |
| turn needed +15 to +45: cooperative, falls (of 58) | 5, 30 | 8, 14 |
| turn needed above +45: cooperative, falls (of 63) | 0, 26 | 0, 10 |

Paired on the same 200 starts, 30 cm minus 20 cm: falls -26.0 points (95% interval -34.6 to -17.4); cooperative success +15.0 points (8.4 to 21.6).

**l1 seed 1 at 1M**

| | 20 cm | 30 cm |
|---|---|---|
| cooperative success (of 200) | 58 | 76 |
| task success | 63 | 78 |
| falls within 444 steps | 73 | 39 |
| falls within the first 130 steps | 65 | 31 |
| timeouts at 444 steps | 64 | 82 |
| team stalls (every duck standing still 5 s straight) | 61 | 73 |
| median step the team stall began | 141 | 157 |
| steps with two ducks touching, in successes | 71% | 52% |
| steps with two ducks touching, every episode, before any team stall | 70% | 52% |
| median gap between neighbours in successes (m) | 0.145 | 0.201 |
| ducks that fell | 74 | 39 |
| end ducks that fell, and of those past the end of the box in the last 2 s | 59, 34 | 18, 3 |
| end ducks ever past the end of the box (of 400) | 91 (23%) | 41 (10%) |
| first to stand still in team stalls, on turns: outer, middle, inner | 33, 18, 10 | 20, 12, 42 |
| first to stand still, straight pushes: end, middle | 3, 0 | 2, 0 |
| turn needed below -15: cooperative, falls (of 10) | 2, 6 | 2, 3 |
| turn needed -15 to +15: cooperative, falls (of 69) | 39, 23 | 59, 7 |
| turn needed +15 to +45: cooperative, falls (of 58) | 17, 15 | 15, 15 |
| turn needed above +45: cooperative, falls (of 63) | 0, 29 | 0, 14 |

Paired on the same 200 starts, 30 cm minus 20 cm: falls -17.0 points (95% interval -25.6 to -8.4); cooperative success +9.0 points (2.5 to 15.5).

