# s2 plan: is it the room at the box ends, or the spacing, that removed the falls? (evaluation only)

*Written 2027-01-01, before any run on this box. Approved by the project lead as the follow-up to the spacing test
([../s1-spacing/SUMMARY.md](../s1-spacing/SUMMARY.md)). Nothing is trained and the tasks in use do not change.*

Words as in [../s1-spacing/PLAN.md](../s1-spacing/PLAN.md): a **duck** is a simulated MicroDuck robot; **N** is the
number of ducks; **n1 seed 1** is the Stage 2 per-duck policy (no training at 3 ducks); **l1 seed 1 at 1M** is that
policy trained for 1M more duck steps at N = 3; **cooperative success** is a task success in which every duck did
at least 1/6 of the pushing; a **team stall** is every duck commanded to stand still for 5 s straight in an episode
still running at the step limit.

## Why

The spacing test changed two things at once: the ducks started 30 cm apart instead of 20, and the box grew from
0.48 to 0.68 m. Falls dropped (86 to 34 and 73 to 39 of 200), and the net drop was almost all end ducks that had
been past the end of the box. That test cannot say whether the wider spacing or the longer box did it.

## The one change

The 0.68 m long box of the spacing test with the ducks back at 20 cm apart. So against the box in use for this
work (A: 0.48 m, 20 cm) only the box length changes, and an end duck starts 14 cm inside the end of the box instead
of 4 cm; against the spacing test's box (W: 0.68 m, 30 cm) only the spacing changes. The same on all three: 0.90 kg,
14 cm deep, ducks 4.5 cm behind the rear face, target 0.12 m longer than the box, 444-step limit (set equal on
purpose; the usual rule gives no usable limit on a 0.68 m box, as recorded in the spacing test). Config:
`experiments/stage3-scaling/configs/variants/n3-e.yaml`. Check set: a new file built for this box from the shared
check pose pool, `experiments/test_sets/variants/stage3_n3e_checks.json`.

## What is run

On the Mac, as the numbers it is compared with: n1 seed 1 with no training at N = 3, and l1 seed 1 at 1M, each on
all 200 starts of the new check set, clean starts, every duck active, with the per-step replay of
`scripts/rl/l1_falls.py` (cases `n3e_start`, `n3e_s1`; run to twice the limit, outcomes read at 444 steps). The
scripted speed and turn rate on this box are measured too, for information only.

## The rule (fixed before results)

Falls are episodes ending in a fall within 444 steps, of 200. Known already: box A 86 and 73, box W 34 and 39, so
the spacing test's drop is 52 (n1 seed 1) and 34 (l1 seed 1 at 1M).

- **The longer box explains the drop** if, for both policies, this box recovers at least two thirds of that drop:
  at most 51 falls (n1 seed 1) and at most 50 falls (l1 seed 1 at 1M).
- **The spacing explains the drop** if, for both policies, this box recovers at most one third of it: at least 69
  falls and at least 62 falls.
- **Anything else is "both, or not settled"** and is reported as that, including the case where the two policies
  land on different sides.

The thresholds are counts, so nothing is rounded after the fact. The paired difference in falls against box A and
against box W on the same 200 starts is reported with its 95% interval, but the rule is the counts above.

## Reported next to boxes A and W

Cooperative success, task success, falls (within 444 and within the first 130 steps), timeouts, team stalls, how
often ducks touch (in successes, and over every step before any team stall), the median distance between
neighbours, end ducks past the end of the box (among end ducks that fall, and among all end ducks), which duck
stands still first in stalls, and the turn-needed bins.

## Known before the runs

- "Past the end of the box" means beyond half the box length. On this box an end duck must drift 14 cm outward to
  get there, against 4 cm on boxes A and W, so that count is not like for like; falls and success are.
- Both policies have only seen the 0.48 m box (or the 2-duck box). One seed each, one machine, check set only.
- The ducks push the middle 40 cm of a 68 cm box, so turning may be even harder than on box W. If success drops
  while falls drop, that is said.
- Three starts of l1 seed 1 on box W were seen in a smoke test in s1; nothing on this box has been run.
