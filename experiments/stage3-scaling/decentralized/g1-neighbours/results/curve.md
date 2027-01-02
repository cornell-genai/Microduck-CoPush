# g1 learning curve (exploratory)

Each seed's checkpoints on the check sets (200 clean starts each, on the pod). Duck steps are 3 per simulator step at 3 ducks. Training was at 3 ducks only; the 1 and 2 duck columns are evaluations of the same checkpoint. Step 0 is the starting policy, which acts exactly as n1 seed 1 (shown from n1 seed 1's own evaluation).

**Seed 1**

| duck steps | simulator steps | 3 ducks: cooperative, turn up to +45 (of 137) | cooperative, all (of 200) | falls | team stalls | 2 ducks: cooperative (of 200) | falls | 1 duck: success (of 200) |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 44 | 44 | 78 | 49 | 120 | 8 | 48 |
| 196,608 | 65,536 | 37 | 37 | 84 | 56 | 87 | 25 | 109 |
| 399,360 | 133,120 | 59 | 59 | 70 | 51 | 88 | 20 | 88 |
| 595,968 | 198,656 | 54 | 54 | 76 | 61 | 83 | 21 | 130 |
| 798,720 | 266,240 | 60 | 60 | 58 | 66 | 46 | 14 | 62 |
| 995,328 | 331,776 | 52 | 52 | 60 | 68 | 19 | 11 | 79 |

Timing leg: 98,304 duck steps in 4.2 min (388 duck steps/s, 129 simulator steps/s); projected training for both seeds 1.42 h, $0.80 at $0.56 per hour, evaluations on top.
Trained 995,328 duck steps in 40.3 min of training.

**Seed 2**

| duck steps | simulator steps | 3 ducks: cooperative, turn up to +45 (of 137) | cooperative, all (of 200) | falls | team stalls | 2 ducks: cooperative (of 200) | falls | 1 duck: success (of 200) |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 44 | 44 | 78 | 49 | 120 | 8 | 48 |
| 196,608 | 65,536 | 26 | 26 | 76 | 83 | 36 | 15 | 30 |
| 399,360 | 133,120 | 37 | 37 | 93 | 57 | 72 | 12 | 47 |
| 595,968 | 198,656 | 38 | 38 | 86 | 59 | 56 | 30 | 59 |
| 798,720 | 266,240 | 30 | 30 | 94 | 54 | 65 | 28 | 55 |
| 995,328 | 331,776 | 44 | 44 | 90 | 52 | 65 | 21 | 38 |

Timing leg: 98,304 duck steps in 3.7 min (437 duck steps/s, 146 simulator steps/s); projected training for both seeds 1.27 h, $0.71 at $0.56 per hour, evaluations on top.
Trained 995,328 duck steps in 42.5 min of training.

