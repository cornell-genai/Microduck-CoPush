# g1 plan: 3 ducks with neighbour information (exploratory)

*Exploratory: 2 seeds, one short training run, check sets only. Written 2027-01-01 and 2027-01-02 in two parts,
each committed before its numbers were computed. Scope: 1, 2 and 3 ducks, push phase, ducks start docked, the
14 cm deep box (shape A) at 0.30 kg per duck with ducks 20 cm apart. Nothing at 4 or 5 ducks.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks; **n1 seed 1** is the Stage 2
per-duck policy, which sees only itself, the box and the target; **l1 seed 1 at 1M** is n1 seed 1 trained for 1M
more duck steps at 3 ducks; a **team stall** is every duck commanded to stand still for 5 s straight in an episode
still running at the step limit; **boxes A, E, W** are the three 3-duck boxes of the spacing tests (A: 0.48 m long,
ducks 20 cm apart; E: 0.68 m, 20 cm; W: 0.68 m, 30 cm).

**Known limit, stated up front:** starts that need more than 45 degrees of turn are not solved at 3 ducks by any
policy so far (0 of 63 on every box). They are reported in full but separately; the headline is straight pushes
and moderate turns (turn needed up to +45 degrees).

## Part 1: drift test (analysis of existing traces, no new runs)

**Hypothesis:** at 3 ducks the ducks drift toward the positions the 2-duck policy learned (about 10 cm either side
of the box centre), which would explain why neighbours close to about 15 cm.

**Rule, written before computing:** supported if, for n1 seed 1 and l1 seed 1 at 1M on boxes A, E and W, end
ducks' median distance from the box centre in their last 10 s is closer to 10 cm than to their starting position,
and the middle duck stays within 5 cm of the centre.

Made concrete before computing:

- Data: the per-step traces of the falls and spacing work (`runs/stage3-scaling/l1-a/falls/n3{a,e,w}_{start,s1}.json`,
  200 clean check starts each), rows up to the 444-step limit. Position is the duck's place along the box's long
  side, measured from the box centre.
- A duck is an end duck or the middle duck by its place at the first step. Distance from the centre is the
  absolute value of its position.
- "Last 10 s" is the last 50 steps of an episode within the limit (all of its steps if it has fewer). Each duck in
  each episode gives one number, its median distance over those steps; the figure scored is the median of those
  numbers over all 200 episodes (both end ducks pooled).
- "Closer to 10 cm than to the start" means that figure is below the midpoint: below 15 cm on boxes A and E (start
  20 cm), below 20 cm on box W (start 30 cm).
- "Within 5 cm" means the middle duck's figure is at most 5 cm.
- **Supported** only if all six cases (2 policies x 3 boxes) meet both conditions. Otherwise "not supported", with
  the cases that fail named.

Reported as well: the same medians in the first second (first 5 steps) and last 10 s, split by outcome (success,
fall, team stall) and by straight pushes against turns; n1 seed 1 at 2 ducks as the baseline (traces `n2_10.json`
and `n2_14.json`); and a figure of position against time for the three lowest start ids of each outcome.

If the drift test points clearly to a different cause that neighbour information would not help, the work stops
here.
