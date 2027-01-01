# Box design: equal-window falls and measurement ranges

Made by `scripts/rl/box_design_equal_window.py` and `scripts/rl/box_design_intervals.py` from the per-episode files and `openloop.json` (first written by the independent verifier, 2027-01-01). Design 2 episodes last 75 steps, Design 1 episodes 135 and 198, so falls are also counted in the first 75 steps only.

```
cart 4 falls by step 75: Design 1 34/400 (8.5%), Design 2 19/400 (4.8%); D2-D1 -3.8 points, 95% -7.0 to -0.2
cart 5 falls by step 75: Design 1 44/400 (11.0%), Design 2 29/400 (7.2%); D2-D1 -3.8 points, 95% -7.5 to 0.0
toward 4 falls by step 75: Design 1 50/400 (12.5%), Design 2 18/400 (4.5%); D2-D1 -8.0 points, 95% -11.8 to -4.2
toward 5 falls by step 75: Design 1 58/400 (14.5%), Design 2 27/400 (6.8%); D2-D1 -7.8 points, 95% -11.8 to -3.8
== rule step limit over the 95% t interval of the all-duck mean (10 runs)
1 mean 6.869 +- 0.349 mm limit 128 range 122 to 135 config 115
2 mean 7.638 +- 1.108 mm limit 115 range 100 to 134 config 130
3 mean 7.759 +- 0.302 mm limit 113 range 109 to 118 config 117
4 mean 6.183 +- 0.713 mm limit 142 range 127 to 160 config 135
5 mean 3.707 +- 0.809 mm limit 236 range 194 to 302 config 198
4 design2 mean 11.746 +- 0.433 limit 75 range 72 to 78
5 design2 mean 11.766 +- 0.477 limit 75 range 72 to 78
== ratio fastest-missing-one / all, bootstrap over the 10 runs (paired by run index)
4 design1 ratio 0.514 95% 0.469 to 0.555 share of resamples above 0.5: 0.74
5 design1 ratio 0.460 95% 0.368 to 0.560 share of resamples above 0.5: 0.21
4 design2 ratio 0.660 95% 0.618 to 0.696 share of resamples above 0.5: 1.00
5 design2 ratio 0.766 95% 0.730 to 0.797 share of resamples above 0.5: 1.00
== paired Design 2 minus Design 1, same starts (bootstrap over the 200 start ids, clean and L2 kept together)
cart 4 falls D2-D1 -24.8 points, 95% -30.0 to -19.5
cart 4 task success D2-D1 7.2 points, 95% 4.2 to 10.5
cart 5 falls D2-D1 -42.8 points, 95% -48.0 to -37.2
cart 5 task success D2-D1 9.0 points, 95% 6.2 to 12.0
toward 4 falls D2-D1 -22.2 points, 95% -27.5 to -17.2
toward 4 task success D2-D1 2.2 points, 95% 0.2 to 4.2
toward 5 falls D2-D1 -33.8 points, 95% -39.0 to -29.0
toward 5 task success D2-D1 2.5 points, 95% 0.8 to 4.5
```

The 2-duck team (scripted-baseline, 130 steps) in its first 75 steps: `cart` 17/400 falls (4.2%), `toward` 42/400 (10.5%).
