# m1 plan: training on 2 and 3 ducks mixed (exploratory)

*Written 2027-01-02, committed before anything is trained or evaluated. Exploratory: 2 seeds, one short run, check
sets only. Scope: 2 and 3 ducks in training, 1 duck evaluated only; push phase, ducks start docked; the 14 cm deep
box at 0.30 kg per duck, ducks 20 cm apart. Nothing at 4 or 5 ducks.*

Words: a **duck** is a simulated MicroDuck robot; **n1 seed 1** is the Stage 2 per-duck policy (each duck sees
only itself, the box and the target); **l1** is n1 seed 1 trained 1M duck steps at 3 ducks only; **g1** is the same
with neighbour information; a **duck step** is one duck's action in one 0.2 s simulator step; **PPO** is proximal
policy optimization, the training method; a **team stall** is an episode that runs to the step limit in which every
duck was commanded to stand still for 5 s straight.

## Why

Training at 3 ducks only breaks the 2-duck skill the policy starts with: on the 2-duck 14 cm check set n1 seed 1 has
120 of 200 cooperative successes, l1's two seeds have 48 and 83, g1's have 19 and 65. A per-duck policy is only
worth scaling if one policy can serve several team sizes, so the first question is whether that loss is avoidable by
simply training on both sizes at once.

## What is run

The l1 run with one change: **half of the training simulators hold 2 ducks.**

- Start: n1 seed 1 (`runs/stage2-nopartner-n1/s1/best.zip`), as l1, with its optimizer, as l1.
- 8 simulators per seed, as l1: 4 with 3 ducks on the 3-duck box (0.48 m long, 0.90 kg, 444-step limit: l1's
  config) and 4 with 2 ducks on the 2-duck 14 cm box (0.28 m long, 0.60 kg, 130-step limit:
  `experiments/stage3-scaling/configs/variants/n2-a.yaml`). They step together, so of every 20 duck steps 12 are at
  3 ducks and 8 at 2 ducks.
- Budget: the same total as l1, about 1M duck steps per seed: 195 updates of 5,120 duck steps = **998,400 duck
  steps** (599,040 at 3 ducks, 399,360 at 2 ducks), which is **399,360 simulator steps** (l1: 995,328 duck steps,
  331,776 simulator steps, all at 3 ducks).
- The same reward as n1, l1 and g1 at each team size, the same PPO settings, the same observation (no neighbour
  information, 4-step history). **No reward for how the push is split, and no reward change of any kind**: the
  reward check (r1) did not support "the reward favours stopping" by its rule, so nothing is changed there.
- 2 seeds. Checkpoints at 199,680, 399,360, 599,040, 798,720 and 998,400 duck steps, each evaluated at 3, 2 and 1
  ducks. The first 102,400 duck steps are timed and the projected finish and cost are logged.
- One RunPod `cpu5c` pod, one job, stop time 5 hours, deleted when the job ends (`scripts/cloud/run_remote.sh` now
  does that by itself). Expected: about 2.5 hours, about $1.50.

**Evaluations.** All on this run's pod: 200 clean starts of the check set per team size
(`experiments/test_sets/variants/stage3_n{1,2,3}a_checks.json`), every duck active, to the step limit (444, 130,
115). The earlier policies are run again on the same pod (n1 seed 1, l1 seed 1 and seed 2 at 1M), so every number in
the comparison comes from one machine; the bars below are taken from that rerun, not from the g1 pod.

## The rule (fixed now, scored as written)

Scored on the **final checkpoint (998,400 duck steps) of each seed**, not the best one.

- **(a) 2 ducks held:** on the 2-duck check set, each seed has at most 10 fewer cooperative successes of 200 than n1
  seed 1 on this pod (on the g1 pod n1 had 120, so 110 or more).
- **(b) 3 ducks not given up:** on the 3-duck check set, on the 137 starts with turn needed at most +45 degrees,
  each seed has at least as many cooperative successes as the lower of l1's two seeds on this pod (on the g1 pod:
  49; n1 with no training at 3 ducks had 44). Equal counts pass here: the claim is "not worse than l1", and the
  mixed run has 40% less 3-duck experience than l1.

The answer:
- (a) and (b) for both seeds: **"mixing holds 2 ducks at l1's 3-duck level."**
- (a) for both seeds but not (b): **"mixing holds 2 ducks, but 3 ducks is below l1."**
- (a) not met by both seeds: **"the 2-duck loss is not avoided by mixing,"** with the seeds' numbers.

Not part of the rule, reported next to it: whether 3 ducks is above l1 (more than the higher l1 seed, both seeds).
Nothing in this plan expects that.

**Reported whatever the answer:** the learning curve at 3, 2 and 1 ducks, every seed shown; cooperative success by
turn needed, task success, falls and team stalls for both final checkpoints, n1 and both l1 seeds at 3, 2 and 1
ducks; big turns (over +45 degrees) in full, separately (known limit: 0 or 1 of 63 for every policy so far); duck
steps and simulator steps; time and cost.

## If it holds

A second arm with neighbour information on (the g1 network, same mixed training) is the next step, and only if (a)
holds. It is not part of this run and needs the lead's go-ahead.

## Known before launch

- Exploratory: 2 seeds, check sets only, one short run. l1's own seeds differ by 15 cooperative successes at 3
  ducks and by 35 at 2 ducks, so 2 seeds cannot show a small effect either way.
- Equal total duck steps means less 3-duck experience than l1 (599,040 against 995,328). If 3 ducks comes out below
  l1, less experience is one possible reason and the run cannot separate it from the mixing itself.
- n1 was trained on the 10 cm deep 2-duck box; the 2-duck training here is on the 14 cm deep one, so the 2-duck
  part is not pure rehearsal of what n1 already knew (n1 has 120 of 200 there, not its usual level).
- The 1-duck numbers were unstable in g1 (30 to 130 of 200 across checkpoints) on a variant nobody trained on;
  they are reported and carry no weight.
- The 3-duck task itself is still mostly unsolved (about a third of the headline starts, no big turns). This run
  asks about keeping 2 ducks, not about fixing 3.
