# z1: does a 2-duck policy work on other team sizes with no extra training?

> **Old box design.** This run used the first Stage 3 boxes for 3, 4 and 5 ducks (1.20, 1.80 and 2.70 kg, with step
> limits of 117, 135 and 198). On 2027-01-01 those boxes were replaced by the constant-load boxes (0.90, 1.20 and 1.50 kg,
> with 365, 403 and 617 steps), and z1 was run again on them:
> [../z1-zeroshot-constant-load/](../z1-zeroshot-constant-load/README.md). The numbers below are kept as they were and
> describe the old boxes only. Its "overshoot" label is under review ([results/overshoot_label.md](results/overshoot_label.md)).

**Short answer: no.** The policy trained for 2 ducks scores 0 out of 400 with 3, 4 or 5 ducks. It works with 2 ducks
(68%) and a little with 1 duck (15%). Full details and caveats: [SUMMARY.md](SUMMARY.md). The plan written before the
run: [PLAN.md](PLAN.md).

![Success against team size](figures/success_vs_team_size.png)

*Cooperative success (blue) and task success (orange) of n1 seed 1 at each team size, clean and L2 test sets pooled, 400
starts per N, 95% intervals. Small triangles are the clean and L2 sets on their own. One policy, one seed, no training at
any N. The two lines coincide because every task success was also cooperative.*

## What this run is and why

Stage 3 asks whether simulated MicroDuck robots can share the work of pushing and turning a box as the team grows. The
per-duck policy from Stage 2 (called **n1 seed 1**) lets each duck see only itself, the box and the target, never its
teammates, so the same network can be copied onto any number of ducks. z1 checks the cheapest possible outcome: does it
already work on 1, 3, 4 or 5 ducks **zero-shot**, meaning with no training at that team size? Nothing is trained here;
6,000 episodes are evaluated.

## Words used

- **N:** the number of ducks on the box. The box gets longer and heavier with N (0.28 m and 0.60 kg at N = 2, 0.48 m and
  1.20 kg at N = 3, up to 0.88 m and 2.70 kg at N = 5).
- **Step:** one controller decision, 0.2 s. Each N has a step limit (115, 130, 117, 135, 198 steps).
- **Task success (80% rule):** at least 80% of the box ends inside the target, the box angle is within 15 degrees of the
  target's, every duck is standing, held 1 s.
- **Cooperative success:** a task success where every duck did at least 1/(2N) of the pushing, measured by contact
  impulse (push force added up over time). The headline number.
- **Centre rule:** an older, easier rule: only the box centre inside the target.
- **Clean / L2 test sets:** 200 fixed starts each, never trained on. Clean puts every duck exactly on its spot; L2
  shifts and rotates each duck a little. The **check set** is a third list of 200 starts.
- **Turn needed:** the clockwise rotation that points the box's pushing face at the target centre. A **big turn** needs
  more than +45 degrees; a **straight push** needs 15 degrees or less either way.
- **Held-still test:** one duck is made to stand still for the whole episode; the team should then fail.
- **Stand-still action:** the controller's own choice to make a duck stop walking for a step.
- **Overshoot:** the box got within 15 degrees of the target's angle and then turned more than 15 degrees past it.
- **Push log:** a per-step record of how hard each duck pushed and where it stood along the box.
- **RunPod:** a service that rents computers by the hour. A **pod** is one rented machine.

## Key numbers

| ducks (N) | cooperative success (of 400) | 95% interval | falls | box distance covered, median | label |
|---|---|---|---|---|---|
| 1 | 60 (15.0%) | 11.8 to 18.8 | 0 | 78% | partial |
| 2 | 271 (67.8%) | 63.0 to 72.1 | 16 | 92% | transfers (the trained size) |
| 3 | 0 (0.0%) | 0.0 to 1.0 | 109 | 28% | does not transfer |
| 4 | 0 (0.0%) | 0.0 to 1.0 | 157 | 22% | does not transfer |
| 5 | 0 (0.0%) | 0.0 to 1.0 | 262 | 14% | does not transfer |

The labels are descriptions fixed in the plan, not a pass or fail test. "Box distance covered" is how much of the way to
the target the box got in the median episode ([results/progress.md](results/progress.md)).

## The figures

![Cooperative success by turn needed](figures/success_by_turn_needed.png)

*Cooperative success by how much the box has to turn, per team size (n1 seed 1, clean and L2 pooled, 95% intervals; the
leftmost bin has only 14 to 16 starts). With 2 ducks, straight pushes nearly always work (96%) and big turns rarely do
(15%). With 1 duck the straight pushes are the worst bin. With 3 or more ducks every bin is 0.*

![How big-turn episodes end](figures/big_turn_endings.png)

*What happens to the big-turn episodes (turn needed above +45 degrees; 110 to 122 per N, clean and L2 pooled). "Angle
off" means the episode ran out of time with the box more than 15 degrees from the target's angle; "angle fine" means it
ran out of time with the angle right but without a success (usually under 80% of the box inside, sometimes not held
long enough). Falls take over as the team grows: 71 of 112 at N = 5.*

![Push share by position](figures/push_share_by_position.png)

*Who pushes while the box turns, by where the duck stands (outer end of the turn on the left), from 60 replayed big-turn
episodes per N with 95% intervals over episodes. The dashed line is an equal split. With 2 ducks the split is equal
within the interval (52% and 48%, 59 episodes). The measure only counts steps where the box turns at 10 degrees per
second or faster. With 3 ducks that happened in only 8 episodes and with 4 or 5 ducks in none: the box does rotate
there (27, 13 and 5 degrees in the median replay) but too slowly to count, so there is nothing to measure.*

![Stand-still use](figures/stand_still_on_overshoot.png)

*How often some duck is standing still, in replayed big-turn episodes where the box overshoots (orange) and where it does
not (grey); the label on each bar is the number of episodes. Only N = 2 has overshoots to speak of (56 of 60). There,
some duck stands still in 27% of steps, rising to 40% from the overshoot onward, and it is mostly the duck at the outer
end (32% of those steps against 15% for the inner duck). The grey bar at N = 2 is 4 episodes and should not be read.*

## Clips

Chosen by a rule written in the plan before the run (the big-turn cooperative success of median length per N, or, where
there is none, the big-turn failure that got the most of the box inside). All from the clean test set.

| N = 1, big turn, success | N = 2, big turn, success |
|---|---|
| ![N = 1 big-turn success](gifs/n1_big_turn_success_start115.gif) | ![N = 2 big-turn success](gifs/n2_big_turn_success_start004.gif) |
| start 115, turn needed 53 degrees, 102 steps | start 4, turn needed 47 degrees, 99 steps |

| N = 3, big turn, failure | N = 3, straight push, failure |
|---|---|
| ![N = 3 big-turn failure](gifs/n3_big_turn_failure_start196.gif) | ![N = 3 straight-push failure](gifs/n3_straight_push_failure_start126.gif) |
| start 196, turn needed 48 degrees, timeout | start 126, turn needed -9 degrees, timeout |

| N = 4, big turn, failure | N = 5, big turn, failure |
|---|---|
| ![N = 4 big-turn failure](gifs/n4_big_turn_failure_start090.gif) | ![N = 5 big-turn failure](gifs/n5_big_turn_failure_start153.gif) |
| start 90, turn needed 75 degrees, timeout | start 153, turn needed 62 degrees, timeout |

## Things to know before trusting this

- **One policy and one seed.** The other two n1 seeds were not run.
- **The boxes at N = 3 to 5 can be moved.** When the tasks were sized, ducks walking straight ahead moved the N = 3 box
  0.38 m in 50 steps, a speed that would cover about 0.88 m in the step limit (a projection, not an observed run). Why
  this policy stalls them was not tested; the summary gives a guess, marked as one.
- **"400 starts" is about 200 box positions run twice.** The clean and L2 sets share their box starts and differ in
  where the ducks begin. The intervals treat them as 400 episodes; counting each box start once widens them slightly
  (N = 2: 61.8 to 73.4 instead of 63.0 to 72.1) and changes nothing else.
- **Held-still tests are all 0 of 200.** That is meaningful only at N = 2, where the full team succeeds.
- **Set files were fixed first.** Six Stage 3 sets (check and clean at N = 2, 4 and 5) had been built with a check that
  used the wrong start noise; each lost one or two starts it should have kept. They were rebuilt before z1
  (`experiments/stage3-scaling/results/rebuilt_sets.json`; old files in `experiments/test_sets/superseded/`). N = 1 and
  N = 3 were unaffected.
- **Ran on RunPod, not the Mac:** pod type `cpu5c` (16 vCPUs, 32 GB RAM, AMD EPYC 4564P), $0.56 per hour, about $0.94
  in total. Library versions match the Mac's (Python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1,
  stable-baselines3 2.9.2; full list in [results/pod_versions.txt](results/pod_versions.txt)).
- **Reproducibility check:** before z1 the pod reran this policy on 1,000 starts cached on the Mac. Only 2 episodes were
  identical in every field, 826 ended the same way, and cooperative success differed by -0.5 points (-3.0 to +2.0) on the
  four test sets pooled and by -5.0 points (-10.2 to +0.2) on the check set. Neither is a measurable difference, but
  single episodes do not reproduce across machines, so every Stage 3 scaling run uses this one pod type.

## Files

- [results/results.md](results/results.md): every table. [results/episodes.json](results/episodes.json): one row per
  episode. [results/progress.md](results/progress.md): how far the box got.
- `scripts/rl/run_z1_zeroshot.py` ran it; `scripts/viz/z1_zeroshot.py` makes the figures from the episode file;
  `scripts/cloud/` holds the RunPod scripts (see SETUP.md).
- Large outputs (every cached episode and the push logs) are in the git-ignored `runs/stage3-scaling/z1/`.
