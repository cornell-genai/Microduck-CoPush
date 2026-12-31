# n2: does practising big turns fix the big turns? (No.)

*Run 2026-12-31 on the `n2-turning` branch. Full numbers: [SUMMARY.md](SUMMARY.md). Plan written before the run:
[PLAN.md](PLAN.md).*

## What this run tested, and why

Two simulated MicroDuck robots (ducks) push a heavy box into a target. Each duck is steered by the same small network,
which sees only its own duck, the box and the target; it never sees its partner. That network is the Stage 2 policy,
called **n1**. It is good at straight pushes and poor at big turns.

"Big turn" has an exact meaning here. The **turn needed** is how far the box must rotate, clockwise, before its
pushing face points at the target. When the turn needed is above +45 degrees, n1 gets the box in only about one time
in five. This is different from the **box start angle** (how far the box starts rotated from the target's heading,
at most 45 degrees), which older tables used.

The idea tested: give the policy more practice. **n2** is n1 trained for 1 million more steps (one step is one
steering decision, 0.2 s) where 30% of practice starts were redrawn until they needed a big turn. That raised big
turns from about 30% to about 50% of practice. Nothing else changed: same reward, and no reward for how the two ducks
split the push. Three training runs with different random seeds.

**Success** is counted under the **80% rule**: at least 80% of the box ends inside the target, at the right angle
(within 15 degrees), both ducks standing, held for 1 second. **Cooperative success** also requires each duck to have
done at least 25% of the pushing. The **check set** is 200 fixed starts used to choose which saved copy of each run to
keep and to score the rule below. The four **test sets** are 200 fixed starts each that training never saw.

## The result

The plan fixed three conditions before the run. n2 fails two of them, so n1 stays the Stage 2 policy.

| condition (check set, n2 minus n1, three seeds averaged) | result | met? |
|---|---|---|
| Cooperative success on turns needed above 15 degrees (either direction) is measurably higher | -5.0 points (95% interval -10.6 to +0.7) | no |
| Cooperative success over all starts is not measurably worse | -4.3 points (-8.3 to -0.3), measurably worse | no |
| With one duck held still, success stays under 10% | 0% in every test | yes |

"Measurably" means the 95% interval excludes 0 and all three seeds are on the same side.

| | n1 (start) | n2 seed 1 | n2 seed 2 | n2 seed 3 |
|---|---|---|---|---|
| Check set, cooperative success, of 200 | 147 | 139 | 146 | 130 |
| Check set, big turns (above +45), of 59 | 16 | 17 | 17 | 10 |
| Four test sets pooled, cooperative success, of 800 | 577 | 573 | 567 | 592 |
| Four test sets pooled, big turns, of 229 | 50 | 62 | 61 | 65 |

On the test sets, which were never used for picking, there is no measurable difference overall. Big turns are a few
points higher on all four test sets, but each interval includes 0, so that is a hint and not a result. The second
condition is fragile: it depends on which of two near-identical saved copies of seed 3 was kept (SUMMARY.md explains).
The first condition fails either way.

## Figures

All figures are made by `scripts/viz/n2_turning.py` from the files in [results/](results/). One colour per policy in
every figure: blue is n1 seed 1, orange, aqua and yellow are n2 seeds 1, 2 and 3.

![Cooperative success by turn needed](figures/success_by_turn_needed.png)

**Cooperative success by turn needed.** Left: the check set, 200 starts, one bar per policy, error bars are 95%
Wilson intervals. Right: the four test sets pooled, 800 episodes per policy, no error bars because three of the four
sets use the same 200 box positions. Look at the right-most group: every policy collapses above +45 degrees, and n2 did not lift it on the check
set. The left-most group has only 7 starts on the check set, which is why its bars are so wide.

![Check-set score at every saved checkpoint](figures/check_set_by_checkpoint.png)

**Cooperative success on the check set at every saved checkpoint.** One line per n2 seed, 200 starts per point; the
circled point is the checkpoint kept for that seed. The dashed blue line is n1 seed 1, where every run started. The
dotted grey line is the control: n1 seed 1 simply trained on with no extra big turns. Look at how all four lines sit
below the start, the control included (the control is a single run). Training on from n1 seed 1 loses ground on this
set whether or not big turns are added. Seed 1 (orange) was still rising at 1 million steps; seeds 2 and 3 were not.

![How big-turn failures end](figures/big_turn_failure_endings.png)

**How big-turn failures end.** Episodes with a turn needed above +45 degrees, four test sets pooled, 229 per policy;
each bar is that policy's failures split by how the episode ended (counts, no error bars). Most failures are the red
part: time ran out with the box still more than 15 degrees off, for n1 and for every n2 seed. Falls (violet) are fewer
for two of the three n2 seeds; that difference was not tested.

![Outer duck's share of the push](figures/push_share_outer_duck.png)

**Who pushes during a turn.** n1 seed 1 and n2 seed 2 (the best n2 pick on the check set), 60 replayed episodes each
with a turn needed above +15 degrees (30 successes, 30 failures; 45 of the 60 are big turns above +45); bars are the mean share of push force from the outer duck, the one at the
end of the box that swings forward, while the box is turning; error bars are 95% intervals. Both policies sit just
above 50%, and n2 is no different from n1. Part of that small lean is mechanics (a box turns toward the side that
pushes less), so it does not show a learned split.

![Push force over one big turn](figures/push_force_one_big_turn.png)

**Push force over one big turn.** n2 seed 2, L1 test set, start 202, turn needed 52.7 degrees, a cooperative success
in 95 steps; one episode, so no error bars. It was chosen by a rule fixed in the figure script before the figure was drawn: the median-length success
among the 20 replayed big-turn successes. Top: each duck's push force. Bottom: the box's angle error, with the grey
band marking "within 15 degrees". Look at the bottom panel: the box comes within 15 degrees after about 2 seconds,
passes the right angle at about 4 seconds, swings 48 degrees past it, and only comes back within 15 degrees in the
last second. The two ducks push about equally throughout.

## Clips

Chosen by a rule in the run script, written before the run: n2 seed 2 on the L2 test set; the success with the largest
turn needed, the first big-turn failure in the set's order, and the success with the turn needed closest to 0.

| | |
|---|---|
| ![Big-turn success](gifs/long_turn_success_start004.gif) | **Success, big turn.** Start 4, turn needed 59 degrees, in the target after 102 steps. |
| ![Big-turn failure](gifs/long_turn_failure_start009.gif) | **Failure, big turn.** Start 9, turn needed 51 degrees, a duck falls at step 121. |
| ![Straight push](gifs/straight_push_start097.gif) | **Success, straight push.** Start 97, turn needed 0 degrees, in the target after 62 steps. |

## What it means

These three points are interpretation, not measurement.

- More practice on big turns gave no measurable gain. The policy already saw them in about 30% of practice. A real
  gain of a few points cannot be excluded by this run.
- The drop on the check set is most likely not damage from the change: n1 seed 1 was picked as the best of its own
  checkpoints on that same set, and the control (one run) drops by a similar amount. The rule was scored as written
  and n2 fails it.
- A longer time limit is the next idea on the list, with mixed evidence: most big-turn failures are the clock running
  out, but in the replays few of them were still improving at the end.

## Files

- [PLAN.md](PLAN.md): the decision rule, written before launch. [SUMMARY.md](SUMMARY.md): every number and caveat.
- [results/results.md](results/results.md): all tables for the check set and the four test sets.
- [diagnosis/](diagnosis/): where n1 fails, done before the run.
- `scripts/rl/run_n2_turning.py` ran it; `scripts/viz/n2_turning.py` makes the figures.
