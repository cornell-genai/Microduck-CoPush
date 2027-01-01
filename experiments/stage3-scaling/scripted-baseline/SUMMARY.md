# Scripted baseline summary: the gate for f1 fails, and the scripted controller is weak at 2 ducks too

*Run 2026-12-31 (evening, US Eastern) on a RunPod `cpu5c` pod. Plan and gate, written before the run:
[PLAN.md](PLAN.md). Tables: [results/results.md](results/results.md) (the `cart` variant, which scores the gate) and
[results-toward/results.md](results-toward/results.md). Per-episode files: `results/episodes.json`,
`results-toward/episodes.json`. Front page: [../README.md](../README.md).*

Terms are defined in the plan. In short: **N** is the number of ducks; **task success** is the 80% rule; **cooperative
success** adds that every duck did at least 1/(2N) of the pushing; **turn needed** is the clockwise rotation that points
the box's pushing face at the target; **progress** is the share of the start distance to the target that the box
covered; a **straight push** is a start with a turn needed from -15 to +15 degrees.

## The answer first

**The gate fails. f1 was not launched.**

| gate condition at N = 3 (`cart` variant, clean and L2 pooled) | needed | measured | result |
|---|---|---|---|
| fall rate at N = 3 minus fall rate at N = 2 | at most +10 points | 19.5% - 13.0% = **+6.5 points** | passes |
| median progress on straight pushes | at least 80% | **50.7%** (95% interval 48.5 to 59.1, 138 episodes) | **fails** |

Three things to read with it, all of them unfavourable to the baseline itself:

1. **The controller is weak at N = 2 as well.** Its task success is 4.0% at N = 2 and 3.5% at N = 3, and its median
   progress on straight pushes is 54.1% at N = 2. So the second condition would fail at N = 2 too. The gate failed
   because this scripted controller does not push well at any team size, not because 3 ducks are clearly worse than 2.
2. **The `cart` sign was the wrong choice over a whole push.** It was chosen before the run from a 6-start check of the
   first 5 s ([results/sign_check.md](results/sign_check.md)), where it rotated the box toward the needed direction.
   The later turn-rate measurement ([../box-design/results/turn_rate.md](../box-design/results/turn_rate.md), 10
   big-turn starts per team size, 10 s) shows the opposite over 10 s: with `cart` the box ends rotated away in 10 of 10
   runs at every N, with `toward` it ends rotated toward in 10 of 10. The choice was not changed after seeing this, and
   the gate is scored on `cart` as written.
3. **The `toward` variant also fails the gate** (+4.8 points, 66.9%), so the sign does not change the decision.

## Results (check sets, 200 starts run with clean and with L2 duck start noise, 400 episodes per cell)

| variant | N | task success | cooperative success | falls | box tipped | timeouts | median progress, all starts | median progress, straight pushes |
|---|---|---|---|---|---|---|---|---|
| cart | 2 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%) | 52/400 (13.0%, 10.1 to 16.7) | 2 | 328 | 19.6% (15.8 to 22.2) | 54.1% (48.2 to 57.0), n 144 |
| cart | 3 | 14/400 (3.5%, 2.1 to 5.8) | 14/400 (3.5%) | 78/400 (19.5%, 15.9 to 23.7) | 0 | 305 | 20.9% (17.3 to 23.9) | 50.7% (48.5 to 59.1), n 138 |
| toward | 2 | 36/400 (9.0%, 6.6 to 12.2) | 35/400 (8.8%) | 61/400 (15.2%, 12.1 to 19.1) | 2 | 295 | 43.8% (35.2 to 55.3) | 74.6% (70.1 to 78.5), n 144 |
| toward | 3 | 16/400 (4.0%, 2.5 to 6.4) | 16/400 (4.0%) | 80/400 (20.0%, 16.4 to 24.2) | 0 | 300 | 21.1% (18.2 to 25.3) | 66.9% (63.8 to 70.8), n 138 |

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
  cells), and nearly all successes are straight pushes.
- **Falls are a little more common at N = 3 than at N = 2** (+6.5 points for `cart`, +4.8 for `toward`), well under the
  10-point limit. The intervals overlap, and no paired test was planned.
- **On straight pushes, 3 ducks cover about as much of the distance as 2 ducks** with `cart` (50.7% against 54.1%), and
  somewhat less with `toward` (66.9% against 74.6%).
- **Most episodes end at the step limit** (73% to 82%), not in a fall.

For reference, the learned 2-duck policy (n1 seed 1) with no extra training, on the same check sets in z1: 136 of 200
cooperative successes at N = 2 and 1 of 200 at N = 3 ([../decentralized/z1-zeroshot/SUMMARY.md](../decentralized/z1-zeroshot/SUMMARY.md)).
So at N = 2 the learned policy is far better than this scripted controller, and at N = 3 the scripted controller,
weak as it is, succeeds more often (14 to 16 of 400) than the untrained-for-3 learned policy.

## What it might mean (guesses, not tested)

- The 80% progress bar may be out of reach for any controller this simple: even at N = 2, where the task is known to be
  solvable (the learned policy gets 68%), full speed with proportional steering covers about half to three quarters of
  the way on straight pushes. If so, the gate measures the baseline more than it measures the N = 3 task.
- The comparison inside the gate that does speak to the N = 3 task (3 ducks against 2 with the same controller) shows a
  small cost: a few more falls and similar straight-push progress. That is weak evidence that the N = 3 box is not
  broken for straight pushing. It says nothing about big turns, where this controller fails at both sizes.

## What was not checked

- No clip of the scripted controller was watched or labelled.
- No held-still runs at N = 2 or 3 (they are in the box-design runs at N = 4 and 5).
- The test sets were not used, on purpose.
- The pod's processor was an AMD EPYC 9575F; z1's pod of the same type had an EPYC 4564P. Single episodes are known not
  to repeat across machines, and the two processors were not compared.

## Machine

RunPod `cpu5c`, 16 virtual CPUs, 32 GB, $0.56 per hour, 14 workers. 800 episodes per variant, about 40 to 55 s per
200-episode batch.
