*Added 2026-12-31, after z1 was written up, for the box-design findings ([../../../box-design/FINDINGS.md](../../../box-design/FINDINGS.md)). Made by `scripts/rl/z1_overshoot_lag.py` and `scripts/rl/z1_overshoot_lag_post.py` from z1's N = 2 push logs (60 big-turn replays of n1 seed 1). N m is newton metres; dps is degrees per second; IQR is the interquartile range (25th to 75th percentile). The 1.0 s smoothing and the 0.02 N m threshold were chosen by the analysis and other values were not tried.*

# Overshoot lag check, z1 N = 2 push logs (60 big-turn replays, clean + L2)

Verdict: NOT SUPPORTED as box lag (coasting). The ducks are still applying clockwise torque when the box overshoots.

Counts: 60 replays; 56 overshoot (48 task failures, 8 task successes); 4 no overshoot (0 successes; 2 falls, 2 timeouts;
one of the 4 never comes within 15 degrees). All 8 successes among the 60 are overshoot episodes.

Definitions
- Overshoot step: `overshoot_step` from run_z1_zeroshot.py, TOL 15. Arrival = first step with |yaw error| <= 15;
  zero = first step from arrival on with error <= 0.
- Sign: error > 0 at step 1 in 60 of 60; error change = yaw_rate x 0.2 s in 7,283 of 7,283 steps; negative rate = clockwise.
- Rate: raw 1-step value and centred 5-step (1.0 s) mean (the raw rate swings step to step with the gait).
- Turn drive: net torque = sum of the two ducks' `torque`, centred 1.0 s mean; "clockwise drive on" when below -0.02 N m.
  Justification: pooled correlation of net torque with box rate is highest at lag 0 (r 0.70 raw, 0.82 on 1 s means).
- Window: arrival step to overshoot step. Sustained stop: drive off at the overshoot step (start of the final off run).
- Command change: first window step with a duck standing still (vx < 0.02 and vyaw 0) or 1 s mean of the two vyaw > 0.

Key numbers, 56 overshoot episodes (median, IQR)
- 1 s rate at arrival -6.0 dps (-7.3 to -4.6); at zero -5.5 (-6.7 to -4.2); at overshoot -5.9 (-7.1 to -4.4).
- Net torque at arrival -0.095 N m; at zero -0.140; at overshoot -0.157 (range -0.266 to -0.048).
- Clockwise drive on at the overshoot step: 56 of 56. Never off anywhere in the window: 38 of 56. Sustained stop: 0 of 56.
- Ducks standing still at the overshoot step: none in 53, one in 3.
- Command change in the window: 28 of 56 (25 by vyaw sign, 3 by stand-still), at error -1.1 deg (-6.1 to 5.1);
  from there 14 steps (11 to 25) and 14.8 deg (10.3 to 20.7) more to the overshoot; torque stays clockwise throughout.
- After the overshoot step: drive first off after 22 steps (19 to 29), 30.1 deg later (18.0 to 40.8);
  1 s rate reaches 0, 3 steps (0 to 6) after that, 0.2 deg (0.0 to 3.8) of coasting.
- aim_deg at the overshoot step: -41.3 (-45.3 to -35.2): the face still points about 41 deg left of the target centre.
- Wrong-way start: counter-clockwise excursion above 0.5 deg in the first 2 s in 0 of 60; largest 0.47 deg.

Full output: run the two scripts (they print every group and a per-episode table).
The logs hold no duck heading and no duck speed, only position along the box and the commands.
