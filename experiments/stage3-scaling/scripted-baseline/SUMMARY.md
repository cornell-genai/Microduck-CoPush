# Scripted baseline summary: the gate for f1 fails, and the scripted controller is weak at 2 ducks too

*Run 2026-12-31 (evening, US Eastern) on a RunPod `cpu5c` pod. Plan and gate, written before the run:
[PLAN.md](PLAN.md). Tables: [results/results.md](results/results.md) (the `cart` variant, which scores the gate) and
[results-toward/results.md](results-toward/results.md). Per-episode files: `results/episodes.json`,
`results-toward/episodes.json`. Front page: [../README.md](../README.md).*

Terms are defined in the plan. In short: **N** is the number of ducks; **task success** is the 80% rule; **cooperative
success** adds that every duck did at least 1/(2N) of the pushing; **turn needed** is the clockwise rotation that points
the box's pushing face at the target; **progress** is the share of the start distance to the target that the box
covered; a **straight push** is a start with a turn needed from -15 to +15 degrees; **clean** and **L2** are the two
duck start-noise settings (none, and "level 2", the jitter used in training); the **centre rule** counts an episode
when only the box centre ends inside the target.

## The answer first

**The gate fails. f1 was not launched.**

| gate condition at N = 3 (`cart` variant, clean and L2 pooled) | needed | measured | result |
|---|---|---|---|
| fall rate at N = 3 minus fall rate at N = 2 | at most +10 points | 19.5% - 13.0% = **+6.5 points** | passes |
| median progress on straight pushes | at least 80% | **50.7%** (95% interval 48.5 to 59.1, 138 episodes) | **fails** |

Three things to read with it, all of them unfavourable to the baseline itself:

1. **The controller is weak at N = 2 as well.** Its task success is 4.0% at N = 2 and 3.5% at N = 3, and its median
   progress on straight pushes is 54.1% at N = 2. So the second condition would fail at N = 2 too: with this
   controller the gate could not have passed at any team size. With `cart`, 3 ducks do about as well as 2. With
   `toward`, the sign that does turn the box over a whole push (point 2), 3 ducks are clearly worse than 2: task
   success 16 of 400 against 36 of 400, median progress over all starts 21.1% against 43.8%.
2. **The `cart` sign was the wrong choice over a whole push.** It was chosen before the run from a 6-start check of the
   first 5 s ([results/sign_check.md](results/sign_check.md), run on the Mac), where it rotated the box toward the needed direction
   on average (at 5 s: 4 of 6 starts at N = 2, 5 of 6 at N = 3; at 2 s: 6 of 6 at both).
   The later turn-rate measurement ([../box-design/results/turn_rate.md](../box-design/results/turn_rate.md), 10
   big-turn starts per team size, 10 s) shows the opposite over 10 s: with `cart` the box ends rotated away in 10 of 10
   runs at every N, with `toward` it ends rotated toward in 10 of 10. The choice was not changed after seeing this, and
   the gate is scored on `cart` as written.
3. **The `toward` variant also fails the gate** (+4.8 points, 66.9%), so the sign does not change the decision. The
   gate also fails in each noise level taken alone:

   | variant, start noise | fall rate at N = 3 minus at N = 2 | median straight-push progress at N = 3 (69 episodes) |
   |---|---|---|
   | `cart`, clean | +7.5 points | 64.3% (59.2 to 68.5) |
   | `cart`, L2 | +5.5 points | 42.1% (32.3 to 47.0) |
   | `toward`, clean | +2.0 points | 70.2% (66.5 to 75.5) |
   | `toward`, L2 | +7.5 points | 62.3% (44.4 to 67.2) |

   The pooled 50.7% for `cart` mixes two noise levels 22 points apart.

## Results (check sets, 200 starts run with clean and with L2 duck start noise, 400 episodes per cell)

| variant | N | task success | cooperative success | centre rule | falls | box tipped | box lost | timeouts | median progress, all starts | median progress, straight pushes |
|---|---|---|---|---|---|---|---|---|---|---|
| cart | 2 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%) | 28/400 (7.0%) | 52/400 (13.0%, 10.1 to 16.7) | 2 | 2 | 328 | 19.6% (15.8 to 22.2) | 54.1% (48.2 to 57.0), n 144 |
| cart | 3 | 14/400 (3.5%, 2.1 to 5.8) | 14/400 (3.5%) | 21/400 (5.2%) | 78/400 (19.5%, 15.9 to 23.7) | 0 | 3 | 305 | 20.9% (17.3 to 23.9) | 50.7% (48.5 to 59.1), n 138 |
| toward | 2 | 36/400 (9.0%, 6.6 to 12.2) | 35/400 (8.8%) | 74/400 (18.5%) | 61/400 (15.2%, 12.1 to 19.1) | 2 | 6 | 295 | 43.8% (35.2 to 55.3) | 74.6% (70.1 to 78.5), n 144 |
| toward | 3 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%) | 20/400 (5.0%) | 80/400 (20.0%, 16.4 to 24.2) | 0 | 4 | 300 | 21.1% (18.2 to 25.3) | 66.9% (63.8 to 70.8), n 138 |

Every episode ends one way: success, a fall, box tipped, box lost (the box left the ducks' reach) or the step limit
(timeout); those five columns add to 400.

Rates carry 95% Wilson intervals; medians carry a 95% bootstrap interval over episodes (2,000 resamples, seed 0). The
400 episodes per cell are 200 starts run twice (clean and L2 noise), so they are not 400 independent starts.

By turn needed, clean and L2 pooled (task success; falls; median progress):

| variant | N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|---|
| cart | 2 | 0/22; 2 falls; 27.8% | 15/144; 11 falls; 54.1% | 1/108; 18 falls; 16.7% | 0/126; 21 falls; -10.0% |
| cart | 3 | 0/20; 8 falls; 28.1% | 14/138; 17 falls; 50.7% | 0/116; 27 falls; 21.6% | 0/126; 26 falls; 4.3% |
| toward | 2 | 5/22; 0 falls; 75.2% | 26/144; 7 falls; 74.6% | 5/108; 19 falls; 41.4% | 0/126; 35 falls; 17.3% |
| toward | 3 | 0/20; 0 falls; 56.0% | 16/138; 5 falls; 66.9% | 0/116; 38 falls; 18.8% | 0/126; 37 falls; 10.5% |

A negative progress means the box ended further from the target than it started.

What the two tables above show:

- **No variant at either team size succeeds on any start that needs a turn above +45 degrees** (0 of 126 in all four
  cells). Successes are mostly straight pushes: 15 of 16 and 14 of 14 for `cart` at N = 2 and 3, 26 of 36 and 16 of 16
  for `toward`.
- **Falls are more common at N = 3 than at N = 2** by +6.5 points for `cart` and +4.8 for `toward`. The point estimates
  are under the 10-point limit, and the gate is defined on point estimates. No interval for the difference was planned;
  the verifier's bootstrap over starts put the `cart` difference at about +1.5 to +11.5 points and the `toward`
  difference at about -1.2 to +10.7, so a true difference above 10 points is not ruled out.
- **On straight pushes, 3 ducks cover about as much of the distance as 2 ducks** with `cart` (50.7% against 54.1%), and
  less with `toward` (66.9% against 74.6%, a difference of -7.8 points, bootstrap interval about -12.8 to -2.1 from the
  verifier pass). Over all starts `toward` drops from 43.8% to 21.1%.
- **Start noise matters.** With `cart` on clean starts, N = 3 straight-push progress (64.3%) is above N = 2 (57.4%); on
  L2 starts it is 42.1% against 47.9%.
- **Most episodes end at the step limit** (74% to 82%), not in a fall.
- **The centre rule is easier than the 80% rule** for `toward` at N = 2 (18.5% against 9.0%) and close to it elsewhere.

For reference, the learned 2-duck policy (n1 seed 1) with no extra training, on the same check sets in z1: 136 of 200
cooperative successes at N = 2 and 1 of 200 at N = 3 ([../decentralized/z1-zeroshot/SUMMARY.md](../decentralized/z1-zeroshot/SUMMARY.md)).
z1's check-set run used clean starts only, so like for like (clean starts, 200 episodes, cooperative success): at
N = 2 the learned policy gets 136 and the scripted controller 11 (`cart`) or 14 (`toward`); at N = 3 the learned policy
gets 1 and the scripted controller 10 (either variant). The two runs were on pods of the same type with different
processors.

## What it might mean (guesses, not tested)

- The 80% progress bar may be out of reach for any controller this simple: even at N = 2, where the task is known to be
  solvable (the learned policy gets 68%), full speed with proportional steering covers about half to three quarters of
  the way on straight pushes. If so, the gate measures the baseline more than it measures the N = 3 task.
- The comparison inside the gate that does speak to the N = 3 task (3 ducks against 2 with the same controller) is
  mixed. With `cart` the cost of the third duck looks small (a few more falls, similar straight-push progress). With
  `toward` it is clear (less than half the task successes, half the median progress). Neither says anything about big
  turns, where this controller fails at both sizes.

## What was not checked

- No clip of the scripted controller was watched or labelled.
- No held-still runs of the scripted controller at N = 2 or 3.
- The code version is not recorded in the result files (they say commit `unknown` because the pod has no git
  checkout). The pod ran the `decentralized-scale` worktree as copied at commit `8f38bff`.
- The test sets were not used, on purpose.
- The pod's processor was an AMD EPYC 9575F (from the pod's setup log, which is not a tracked file); z1's pod of the
  same type had an EPYC 4564P. Single episodes are known not
  to repeat across machines, and the two processors were not compared.

## Machine

RunPod `cpu5c`, 16 virtual CPUs (central processing units), 32 GB (gigabytes) of memory by its listing (the pod itself
reports a 30 GB limit), $0.56 per hour, 14 workers. 800 episodes per variant, 34 to 61 s per 200-episode batch.
