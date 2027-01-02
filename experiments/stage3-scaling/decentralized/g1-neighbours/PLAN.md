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

## Part 2: one short training run with neighbour information (written 2027-01-02, before launch)

The drift test did not point to a cause that neighbour information could not help with (see
[DESIGN.md](DESIGN.md)), so the work continues. Design: [DESIGN.md](DESIGN.md).

**What is run.** Training at 3 ducks only, on the 14 cm deep box (0.90 kg, 0.48 m long, ducks 20 cm apart, 444-step
limit), from n1 seed 1 copied into the neighbour policy so that it starts exactly as n1. 2 seeds, 1,000,000 duck
steps each (995,328 in whole updates, which is 331,776 simulator steps, as l1), checkpoints at about every 200,000.
The config is l1's with neighbour information switched on ([config.yaml](config.yaml)): the same reward as n1 and
l1, the same PPO settings, and **no reward for how the push is split between ducks**. At every checkpoint the
policy is also evaluated at 1 and 2 ducks (evaluation only; nothing is trained there). One RunPod `cpu5c` pod, one
job. The first 98,304 duck steps are timed and the projected finish and cost are logged.

**Evaluations.** All on the pod, so every number in the comparison comes from one machine: 200 clean starts of the
check set for each team size, every duck active, up to the step limit (444, 130 and 115 steps for 3, 2 and 1
ducks). Sets: `experiments/test_sets/variants/stage3_n{1,2,3}a_checks.json`. The earlier policies are run the same
way: n1 seed 1, and both l1 seeds at 1M.

**The rule (fixed now, scored as written).** Neighbour information helps at 3 ducks if, on the 3-duck check set,
the final checkpoint of both seeds beats l1 at 1M on cooperative success (straight pushes and moderate turns
pooled), with falls and team stalls both lower; and 2-duck cooperative success is not more than 5 points below
n1's on the 2-duck 14 cm check set.

Made concrete:

- **Final checkpoint:** the one at 995,328 duck steps, for each seed. Not the best checkpoint.
- **Straight and moderate turns pooled:** the starts whose turn needed is at most +45 degrees (137 of the 200).
- **Beats l1 at 1M:** each of the two new seeds has more cooperative successes on those starts than l1 seed 1 at
  1M and more than l1 seed 2 at 1M.
- **Falls and team stalls both lower:** counted over all 200 starts; each new seed has fewer falls than both l1
  seeds and fewer team stalls than both l1 seeds. (A team stall: the episode is still running at the step limit and
  every duck was commanded to stand still for 5 s straight.)
- **2 ducks:** each new seed's final checkpoint has at most 10 fewer cooperative successes of 200 than n1 seed 1 on
  the 2-duck set.
- Every part must hold for the answer to be "helps". Otherwise the answer is "not shown to help", with the parts
  that failed named. Ties fail.

**Reported whatever the answer:** the learning curve at 3 ducks with 1 and 2 ducks alongside, every seed shown;
cooperative success by turn needed, falls, team stalls, how often ducks touch, the median distance between
neighbours, and push share by place on turns, for both seeds' final checkpoints, n1 and l1, at 1, 2 and 3 ducks;
big turns (over +45 degrees) in full, separately; duck steps and simulator steps; time and cost.

**Known before launch.**
- Exploratory: 2 seeds, check sets only (the sets that would also pick a checkpoint, though none is picked here),
  one short run. A "helps" here is a reason to run it properly, not a result for the README headline.
- l1's own two seeds differ a lot at 1M (65 and 49 of 200 cooperative on the pod), so beating both is a real bar
  and a near miss is possible by noise alone.
- The 1-duck box here is 0.30 kg on the 14 cm box (0.30 kg per duck); the 1-duck task in use is 0.45 kg on the
  10 cm box, and the 115-step limit was measured there. The 1 and 2 duck sets reuse the existing check poses.
- The new policy has a new optimizer (l1 carried n1's); everything else in training is l1's.
- Demo clips: three starts picked to show the difference and one picked at random with a fixed seed, labelled as
  such; the numbers come from the full check set, never from the clips.
