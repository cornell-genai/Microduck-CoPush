# g1: 3 ducks with neighbour information (exploratory)

*Summary of the run, written 2027-01-02. Exploratory: 2 seeds, one short training run, check sets only, so nothing
here is a headline result. Plan and rules: [PLAN.md](PLAN.md). Design: [DESIGN.md](DESIGN.md). Full tables:
[results/results.md](results/results.md), [results/curve.md](results/curve.md), [results/drift.md](results/drift.md).*

## The answer

**Neighbour information is not shown to help at 3 ducks, by the rule fixed before training.** Neither seed passes,
and no part of the rule is passed by both seeds.

The rule: on the 3-duck check set, the final checkpoint (995,328 duck steps) of both seeds has more cooperative
successes than both l1 seeds at 1M on the starts that need at most +45 degrees of turn (137 of 200), with fewer
falls and fewer team stalls over all 200 starts; and at 2 ducks it loses at most 10 cooperative successes of 200
against n1 seed 1.

| part of the rule | g1 seed 1 | g1 seed 2 | l1 seed 1, l1 seed 2 (the bar) | met |
|---|---|---|---|---|
| 3 ducks, cooperative successes, turn needed up to +45 (of 137) | 52 | 44 | 64, 49 | no, no |
| 3 ducks, falls (of 200) | 60 | 90 | 63, 74 | yes, no |
| 3 ducks, team stalls (of 200) | 68 | 52 | 63, 60 | no, yes |
| 2 ducks, cooperative successes (of 200); n1 seed 1 has 120, so at least 110 | 19 | 65 | (l1: 48, 83) | no, no |

Things that are off, said first:

- **The new policy did worse at 2 ducks than it started, by a lot.** It starts as n1 (120 of 200) and after 1M duck
  steps at 3 ducks it is at 19 and 65 of 200. The policies with no teammate information trained the same way (l1)
  also drop, to 48 and 83, so training at 3 ducks only is enough to cause a large loss. g1's drop is larger on
  average, but with 2 seeds each and a new optimizer this run cannot say whether neighbour information made it
  worse. Seed 1 held 83 to 88 of 200 until 595,968 steps and fell in the last 400,000.
- **Training did not move 3-duck cooperative success in a steady direction.** Seed 1 goes 44, 37, 59, 54, 60, 52 of
  200 over its six checkpoints; seed 2 goes 44, 26, 37, 38, 30, 44. Seed 2 ends on the same count it started with (only 20 of the 44 starts are the same). This is
  the same flat, noisy picture as l1.
- Paired on the same 200 starts, g1 seed 2 has fewer cooperative successes than l1 seed 1 (-10.5 points, 95%
  interval -17.8 to -3.2) and more falls (+13.5, 4.0 to 23.0); g1 seed 1 has fewer cooperative successes than l1
  seed 1 (-6.5, -12.7 to -0.3; borderline: on the 137 headline starts alone the interval includes 0). The other comparisons have intervals that include 0. With 2 seeds on each side and
  seeds that differ this much, "no measurable difference between the two kinds of policy" is the fair reading, not
  "neighbour information hurts".
- **Ducks crowd at least as much** (shares of pooled steps in each policy's own successes, no intervals). In successes at 3 ducks two ducks touch in 78% and 84% of steps (l1: 72% and 72%)
  and the median distance between neighbours is 13.8 cm for both seeds (l1: 14.5 and 14.1 cm; they start 20 cm
  apart). Knowing where the neighbours are did not make the ducks keep their distance.
- **Known limit, as stated in the plan:** starts that need more than +45 degrees of turn are 0 of 63 for both new
  seeds at 3 ducks (l1: 1 and 0 of 63; n1: 0 of 63).

## What was tested

n1 seed 1 is the Stage 2 per-duck policy: each duck sees only itself, the box and the target. At 3 ducks it falls
often, the team often stands still short of the target, and the ducks close up until they touch. g1 gives each duck
a small extra input about its 2 nearest teammates, as if shared over radio, and asks whether a short training run
at 3 ducks then does better than the same run without it (l1).

Scope: 1, 2 and 3 ducks, push phase, ducks start docked, the 14 cm deep box (shape A) at 0.30 kg per duck, ducks
20 cm apart.

## Part 1: the drift test (no new runs)

Hypothesis: at 3 ducks the ducks drift toward the places the 2-duck policy learned, about 10 cm either side of the
box centre. **Not supported by the rule as written**: all six cases (2 policies on 3 boxes) fail, every one on the
middle duck, which ends 5.6 to 7.6 cm from the centre where the rule asked for at most 5 cm. The end ducks do move
inward, from 20 cm (30 cm on the wide-spacing box) to between 13.6 and 17.0 cm, and for n1 on all three boxes that is
closer to 10 cm than to the start; for l1 on the two boxes with 20 cm spacing it is not (15.3 cm). At 2 ducks n1's
ducks end 7.9 cm (10 cm deep box) and 7.5 cm (14 cm deep box) from the centre.

So the ducks do close inward whatever their start, and the whole team often slides to one side, but they do not settle
at the 2-duck places. That did not point to a cause neighbour information could not help with, so the work went
on. Tables by outcome and by straight pushes against turns: [results/drift.md](results/drift.md). Figures of
position against time: `figures/drift_*.png`, for example
[figures/drift_n3a_start.png](figures/drift_n3a_start.png).

## Part 2: the design as built

- **What each duck receives:** for each of its 2 nearest teammates, 8 numbers: present or not, position along the
  box and forward or back relative to itself, relative heading (sine and cosine), velocity along and forward, and
  whether the teammate touches the box. All zeros when there is no teammate (so 1 duck, 2 ducks and 3 ducks have
  the same input size, 60 own numbers plus 16). No teammate actions or commands.
- **Radio model:** what a duck hears is one step (0.2 s) old, with 2 cm of position noise and 5 degrees of heading
  noise.
- **Network:** each teammate's 8 numbers go through the same small network (8 to 32 to 16), the results are pooled
  by mean and by max, and a linear layer adds the pooled result into the first hidden layer of n1's actor and
  critic. 4,912 new numbers. The own-view inputs and the 4-step history are unchanged.
- **Starts exactly as n1:** the two added linear layers start at zero. Checked before training: on 20, 10 and 10
  episodes at 3, 2 and 1 ducks the new policy's actions are bit for bit n1's at every step (4,641, 857 and 998
  steps on the pod; [results/warm_start_check_pod.json](results/warm_start_check_pod.json), and the same check on
  the Mac in [results/warm_start_check.json](results/warm_start_check.json)). On the full 3-duck check set the
  starting policy gives exactly n1's counts (44 cooperative, 78 falls, 49 team stalls).
- **Off by default** (`obs.neighbours.enabled: false`), so old configs are unchanged.
- **Training:** l1's config with neighbour information on: the same reward as n1 and l1, no reward for how the push
  is split, 3 ducks only, 2 seeds, 995,328 duck steps each (331,776 simulator steps). One difference from l1: the
  new policy has a new optimizer (l1 carried n1's).

## Results

All numbers are from one RunPod `cpu5c` pod, 200 clean check starts per team size, final checkpoints. Cooperative
success with 95% intervals; the full tables with every row are in [results/results.md](results/results.md).

**3 ducks**

| | n1 seed 1 | l1 seed 1 | l1 seed 2 | g1 seed 1 | g1 seed 2 |
|---|---|---|---|---|---|
| cooperative, straight pushes (turn needed -15 to +15, 69 starts) | 37 (54%) | 41 (59%) | 40 (58%) | 43 (62%) | 35 (51%) |
| cooperative, moderate turns (+15 to +45, 58 starts) | 6 (10%) | 21 (36%) | 5 (9%) | 9 (16%) | 5 (9%) |
| cooperative, turn needed up to +45 (137 starts), the headline group | 44 (32%, 25 to 40) | 64 (47%, 39 to 55) | 49 (36%, 28 to 44) | 52 (38%, 30 to 46) | 44 (32%, 25 to 40) |
| cooperative, big turns (above +45, 63 starts), known limit | 0 | 1 | 0 | 0 | 0 |
| task success, 80% rule (of 200) | 56 | 71 | 58 | 53 | 52 |
| falls (of 200) | 78 | 63 | 74 | 60 | 90 |
| team stalls (of 200) | 49 | 63 | 60 | 68 | 52 |
| steps with two ducks touching, in successes | 76% | 72% | 72% | 78% | 84% |
| median distance between neighbours, in successes | 14.1 cm | 14.5 cm | 14.1 cm | 13.8 cm | 13.8 cm |
| push share on turns, median: outer, middle, inner duck | 37, 28, 35% | 31, 31, 38% | 34, 31, 35% | 34, 30, 35% | 36, 31, 35% |

The headline group also holds the 10 starts with turn needed below -15 degrees. Median push shares are close to even for
every policy, and the outer duck's median share on turns is no higher with neighbour information than without.
Medians do not show that every episode is shared evenly: the verifier's own per-episode count on the 131 turn
starts found some duck under one sixth of the push in 39 and 34 episodes for g1, against 15 and 19 for l1 (that
count is the verifier's, not in the results files).

**2 ducks and 1 duck (evaluation only, nothing was trained there)**

| | n1 seed 1 | l1 seed 1 | l1 seed 2 | g1 seed 1 | g1 seed 2 |
|---|---|---|---|---|---|
| 2 ducks, cooperative (of 200) | 120 (60%, 53 to 67) | 48 (24%, 19 to 30) | 83 (42%, 35 to 48) | 19 (10%, 6 to 14) | 65 (32%, 26 to 39) |
| 2 ducks, falls | 8 | 26 | 12 | 11 | 21 |
| 2 ducks, team stalls | 28 | 22 | 45 | 49 | 52 |
| 1 duck, success (of 200) | 48 (24%, 19 to 30) | 53 (26%, 21 to 33) | 72 (36%, 30 to 43) | 79 (40%, 33 to 46) | 38 (19%, 14 to 25) |

The 1-duck numbers are low for every policy, n1 included, and almost every failure is the duck standing still
before the target. This 1-duck task is not the one in use: it is the 14 cm box at 0.30 kg with a 115-step limit
that was measured on the 0.45 kg, 10 cm deep box, and n1 was never trained on it. 1-duck success also swings widely between checkpoints (30 to 130 of 200) and
between seeds, so read this column as unstable on a task nobody trained on, not as a result about neighbour
information.

## Learning curve

Cooperative successes of 200 at each checkpoint (3 ducks: the 137 headline starts give the same counts, because no
checkpoint solved a big turn). Step 0 is the starting policy, which acts exactly as n1 seed 1.

| duck steps | simulator steps | seed 1: 3 ducks | 2 ducks | 1 duck | seed 2: 3 ducks | 2 ducks | 1 duck |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 44 | 120 | 48 | 44 | 120 | 48 |
| 196,608 | 65,536 | 37 | 87 | 109 | 26 | 36 | 30 |
| 399,360 | 133,120 | 59 | 88 | 88 | 37 | 72 | 47 |
| 595,968 | 198,656 | 54 | 83 | 130 | 38 | 56 | 59 |
| 798,720 | 266,240 | 60 | 46 | 62 | 30 | 65 | 55 |
| 995,328 | 331,776 | 52 | 19 | 79 | 44 | 65 | 38 |

Falls and team stalls at every checkpoint: [results/curve.md](results/curve.md).

## Figures

- ![learning curve](figures/g1_curve.png)
  Cooperative success against training steps at 3 ducks (left), with 2 ducks and 1 duck alongside: neither seed
  rises above the two l1 lines at 3 ducks, and 2-duck success falls from n1's 60%.
- ![results at 3 ducks](figures/g1_results_n3.png)
  Final checkpoints by turn needed, and falls and team stalls: the five policies overlap on straight pushes, l1
  seed 1 stands alone on moderate turns, and nobody solves big turns.
- ![crowding](figures/g1_crowding.png)
  How often two ducks touch and how far apart neighbours are, in successes: at 3 ducks every policy ends about
  14 cm apart, with or without neighbour information.

## Demo clips

**Read this first: the clips are not evidence.** Three of the four 3-duck clips were picked, as planned, from starts
where the neighbour-aware policy succeeds and the blind one does not. Such starts exist for any two policies, and
here there are more the other way round: on the Mac replays the clips come from, the neighbour-aware policy alone
cooperates on 20 starts and the blind policy alone on 29 (on the pod: 14 and 27). The numbers come from the full
check set above.

Left: blind (l1 seed 1 at 1M). Right: neighbour-aware (g1 seed 1 at 1M, the seed with more cooperative successes on
the headline starts). Same start on both sides, ducks coloured blue, green and pink, live push force on the box
under each side. Replayed on the Mac.

| clip | how it was chosen | blind | neighbour-aware |
|---|---|---|---|
| ![start 6](gifs/g1_n3_1_picked_start6.gif) | **picked** to show a difference: lowest start id where the blind policy falls on a straight push and the other cooperates | a duck falls at step 57 | cooperative success at step 88 |
| ![start 144](gifs/g1_n3_2_picked_start144.gif) | **picked**: lowest start id where the blind team stands still short of the target and the other cooperates | stands still to the limit (444 steps) | cooperative success at step 81 |
| ![start 28](gifs/g1_n3_3_picked_start28.gif) | **picked**: lowest start id on a moderate turn where the blind policy fails and the other cooperates | a duck falls at step 98 | cooperative success at step 127 |
| ![start 59](gifs/g1_n3_4_random_start59.gif) | **at random** (`random.Random(20270102).choice` over the 200 start ids); it happens to be a big-turn start (69 degrees), the known limit | a duck falls at step 84 | times out, no success |
| ![2 ducks, start 0](gifs/g1_n2_start0.gif) | 2 ducks, start 0, fixed before looking. Left side is n1 seed 1 here. | n1: cooperative success at step 80 | times out: **it does not still work at 2 ducks** |

The 2-duck clip was meant to show the new policy still working at 2 ducks. It shows the opposite, in line with the
numbers (19 of 200 against n1's 120). Clip details: [gifs/clips.json](gifs/clips.json).

## Limits

- Exploratory: 2 seeds, one short run, check sets only (no test-set numbers, no forgetting check on the Stage 1
  sets, no solo test). l1's own two seeds differ by 15 cooperative successes on the headline starts, so 2 seeds
  cannot separate a small effect from noise in either direction.
- One design was tried, with one way of feeding it in (added into the first hidden layer, starting at zero) and the
  same reward as before. The result says this run did not help; it does not say teammate information cannot help.
  In particular, nothing in the reward makes a duck use the new inputs, and 1M duck steps may be too short for
  inputs that start with no effect.
- Every number comes from the pod; the clips are replays on the Mac, where episodes differ start by start.
- The 1 and 2 duck check sets reuse the existing poses on the 14 cm box and were not re-filtered for it.
- One older test (`tests/test_overlap.py::test_old_configs_give_identical_episodes`) fails on this machine by a
  last-digit difference in one number, with or without this work's changes; it is left out of the test run. A new
  test checks that switching neighbour information on does not change the episode itself.

## Files and cost

- Policies (git-ignored, in the main checkout): `runs/stage3-scaling/g1/start.zip` (SHA-256
  `3a8387beb450ffaf619e778399c1e58d88f9efc67b6ccb00505842e297524e91`), `runs/stage3-scaling/g1/s1/checkpoints/ckpt_995328.zip`
  (`df4fcaacc0a2bc39d68da0af5899c9fcb41b53a9d3ff9f50f7740329d277c50e`), `runs/stage3-scaling/g1/s2/checkpoints/ckpt_995328.zip`
  (`f50d22b418f37a0d5213e75d2778872d999b92f04490fb980b1aa157a20bf1f7`). Not on the policy release: no result to keep
  depends on them.
- Per-episode results: [results/episodes.json](results/episodes.json); the pod's evaluation files are in
  `runs/stage3-scaling/g1/evals/`; the training log is `runs/stage3-scaling/g1/g1.log`.
- Machine: RunPod `cpu5c`, 16 virtual CPUs (AMD EPYC 4564P), Linux 6.8.0 x86_64, 14 evaluation workers.
- Time: 40.3 and 42.5 minutes of training per seed (about 410 and 390 duck steps per second over the whole run); the whole job with
  evaluations took about 2 hours 25 minutes.
- Cost: about $4.80 of the $10 limit by hourly price times runtime (at most $5.26 if the second pod was billed up
  to its deletion and not to its automatic stop; billing was not checked). The job itself used about $1.40. A first pod on an overloaded host
  was replaced after 0.52 hours ($0.29). The second pod then sat idle for about 5.5 hours after the job ended, until
  its 8-hour automatic stop, because the session on the Mac was not running to delete it; that idle time cost
  about $3.10. Both pods are deleted.
