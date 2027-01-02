# s1 plan: does wider spacing stop the falls at 3 ducks? (evaluation only)

*Written 2027-01-01, before any run on the wider box. One test asked for by the project lead. Nothing is trained and
the tasks in use (1 to 5 ducks) do not change.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks; **n1 seed 1** is the Stage 2 per-duck
policy trained for 2 ducks; **l1 seed 1 at 1M** is that policy trained for 1M more duck steps at N = 3 on the 14 cm
deep box; **cooperative success** is a task success (80% of the box in the target, angle within 15 degrees, every
duck standing, held 1 s) in which every duck did at least 1/6 of the pushing; a **team stall** is an episode still
running at the step limit in which every duck was commanded to stand still for 5 s straight.

## Why

On the 14 cm deep 3-duck box (ducks 20 cm apart, the 2-duck spacing) a duck falls in 73 to 86 of 200 episodes, two
ducks are touching in about 70% of steps even in successes, and the duck that falls is usually an end duck that is
turned and past the end of the box ([../l1-learnable/SUMMARY.md](../l1-learnable/SUMMARY.md), "Falls
investigation"). Box depth is not the cause. The guess to test: the ducks are too close together.

## The one change

Duck spacing 30 cm instead of 20 cm at N = 3. The box grows to match: 0.68 m long instead of 0.48 (spacing x 2 +
0.08 m, so an end duck stands the same 4 cm inside the end of the box), and the target with it (0.80 by 0.20 m, box
length + 0.12, the existing rule). The same: 0.90 kg (0.30 kg per duck), 14 cm deep, ducks 4.5 cm behind the rear
face, everything else. Config: `experiments/stage3-scaling/configs/variants/n3-w.yaml`. The step limit is measured
on this box the usual way (open-loop speed and scripted turn rate, 10 runs each, 30% margin), on the Mac, with the
20 cm box measured beside it on the same machine. The check set is a new file built for this box from the shared
check pose pool: `experiments/test_sets/variants/stage3_n3w_checks.json`.

## What is run

On the Mac (the machine the 20 cm numbers it is compared with were made on): n1 seed 1 with no training at N = 3,
and l1 seed 1 at 1M, each on all 200 starts of the new check set, clean starts, every duck active, with the per-step
replay of `scripts/rl/l1_falls.py` (run to twice the step limit; outcomes are read at the limit).

## The rule (the lead's, fixed before results)

**Crowding is confirmed as the main cause if falls drop by at least half and touching drops below 30% of steps.**

Made concrete before any run:

- **Falls:** episodes that end in a fall within the box's own step limit, of 200. The 20 cm numbers are 86 (n1
  seed 1) and 73 (l1 seed 1 at 1M), so "at least half" means at most 43 and at most 36.
- **Touching:** the share of steps in which any two ducks touch each other, in episodes that end in success by the
  limit (the figure reported for 20 cm: 68% and 71%). It must be below 30%.
- **Confirmed** only if both policies meet both conditions. If one policy does and the other does not, or one
  condition holds and the other does not, that is reported as it is and called "not confirmed".

## Reported next to the 20 cm numbers

Cooperative success, falls, how often ducks touch (in successes, and over every step before any team stall), end
ducks past the end of the box (among end ducks that fall, and among all end ducks), team stalls, and which duck
stands still first in stalls. Because the step limits differ, falls within the first 130 steps and within the first
444 steps are reported for both boxes too.

## Known before the runs

- Both policies have only ever seen ducks 20 cm apart (and 10 cm from the box centre for n1), so the wider box is
  new to both. A drop in falls with a drop in success would still count for the rule, and would be said.
- The longer box is harder to turn, so the step limit will be longer and big turns may get worse.
- One policy seed each, one machine, check set only. The Mac's episodes are not the pods'.

## Change to the plan, made before any policy run (2027-01-01)

The step limit could not be set "the usual way". Measured on the Mac, 10 runs each
([results/sizing.md](results/sizing.md)): the wider box moves straight at 10.99 mm per step (11.10 for the 20 cm
box), but the scripted controller turns it at 0.04 degrees per second (95% interval -0.41 to 0.49, toward the
target in only 6 of 10 runs), against 0.96 for the 20 cm box. The rule would give 9,882 steps, which is not a
usable limit. (On this Mac the rule gives 507 steps for the 20 cm box; its 444 was measured on a pod.)

**So both boxes are run with the same 444-step limit**, the one the 20 cm numbers were made with. That keeps the
comparison on equal time. It is known from the 20 cm box that time is not what limits success there (the median
success takes 78 to 97 steps and no team stall finishes with twice the time). The rule's other parts are unchanged.
That the scripted controller cannot turn the longer box is itself a result and is reported.
