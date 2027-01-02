# s1 spacing test: summary

One evaluation-only test of whether crowding is the main cause of the falls at 3 ducks. Ducks start 30 cm apart
instead of 20 cm, on a box that grows to match (0.68 m long, 14 cm deep, 0.90 kg, which is 0.30 kg per duck).
Nothing was trained and no task in use was changed. The plan and its rule are in [PLAN.md](PLAN.md), committed
before any policy ran on the wider box.

## Answer

**Not confirmed by the rule.** The rule: crowding is confirmed as the main cause if falls drop by at least half
and touching drops below 30% of steps, for both policies.

| policy | falls, 20 cm | falls, 30 cm | at most half? | touching in successes, 20 cm | 30 cm | below 30%? |
|---|---|---|---|---|---|---|
| n1 seed 1, no training at 3 ducks | 86/200 | 34/200 | yes (at most 43) | 68% | 68% | no |
| l1 seed 1 at 1M steps | 73/200 | 39/200 | no (at most 36 needed) | 71% | 52% | no |

Three of the four conditions fail, or come close and fail. Touching did not drop below 30% for either policy, and
for the policy with no training at 3 ducks it did not drop at all. The trained policy's falls fell by 47%, three
short of half.

What did happen, stated without stretching it:

- **Falls dropped on the wider box for both policies**, measurably on the same 200 starts: -26.0 points (95%
  interval -34.6 to -17.4) and -17.0 points (-25.6 to -8.4). One seed of each policy, so this is preliminary.
- **Cooperative success rose**: 36 to 66 of 200 (+15.0 points, 8.4 to 21.6) and 58 to 76 (+9.0 points, 2.5 to
  15.5). Almost all of the gain is on straight pushes (turn needed between -15 and +15 degrees): 30 to 54 and 39
  to 59 of 69. On starts needing more than 45 degrees of turn it stays 0 of 63 on both boxes.
- **The ducks still crowd.** They start 30 cm apart and close up on their own: the median distance between
  neighbours in successes is 0.154 m (no training) and 0.201 m (trained), against 0.147 and 0.145 m on the 20 cm
  box. So starting them further apart did not keep them apart, and this test did not remove crowding. It cannot
  say what happens when ducks do not touch.
- **End ducks stopped walking off the end of the box.** End ducks ever past the box end: 123 of 400 (31%) down to
  17 (4%), and 91 (23%) down to 41 (10%). Among end ducks that fell, those past the end in the last 2 s: 51 of 68
  down to 4 of 20, and 34 of 59 down to 3 of 18. The falls that went away are mostly this kind. Both things
  changed together (more room at the ends, and a longer box), so this test cannot separate them.
- **Team stalls went up, not down**: 55 to 93 and 61 to 73 of 200. Timeouts went from 70 to 97 and 64 to 82. Fewer
  falls turned partly into more stalls, mostly on turns.

## Side by side (200 clean check starts each, Mac replays, both boxes with a 444-step limit)

| | no training: 20 cm | 30 cm | trained: 20 cm | 30 cm |
|---|---|---|---|---|
| cooperative success | 36 | 66 | 58 | 76 |
| task success (80% rule) | 43 | 69 | 63 | 78 |
| falls within 444 steps | 86 | 34 | 73 | 39 |
| falls within the first 130 steps | 77 | 32 | 65 | 31 |
| timeouts at 444 steps | 70 | 97 | 64 | 82 |
| team stalls (every duck standing still 5 s straight) | 55 | 93 | 61 | 73 |
| steps with two ducks touching, in successes | 68% | 68% | 71% | 52% |
| the same, every episode, before any team stall | 60% | 49% | 70% | 52% |
| median distance between neighbours in successes | 0.147 m | 0.154 m | 0.145 m | 0.201 m |
| end ducks that fell; of those, past the box end in the last 2 s | 68; 51 | 20; 4 | 59; 34 | 18; 3 |
| end ducks ever past the box end (of 400) | 123 | 17 | 91 | 41 |
| first to stand still in team stalls, on turns: outer, middle, inner | 16, 18, 19 | 13, 35, 41 | 33, 18, 10 | 20, 12, 42 |
| first to stand still, straight pushes: end, middle | 4, 0 | 6, 1 | 3, 0 | 2, 0 |

"No training" is n1 seed 1 (the Stage 2 no-partner policy, never trained at 3 ducks). "Trained" is l1 seed 1 at
1M steps (995,328). The first-to-stand-still counts can add up to more than the number of stalls, because ducks
that stop on the same step are all counted. Per turn-needed bin, and the paired intervals, are in
[results/spacing.md](results/spacing.md).

**Which duck stands still first.** On the 20 cm box it was spread out with no training (16 outer, 18 middle, 19
inner) and mostly the outer duck after training (33, 18, 10). On the 30 cm box it is mostly the inner duck for
both policies (41 of the turn stalls' first-stoppers with no training, 42 trained), with the middle duck next for
the policy with no training (35).

## What was different from the plan, and limits

- **Step limit.** The usual rule could not be used on the wider box: the scripted controller turns the 0.68 m box
  at 0.04 degrees per second (95% interval -0.41 to 0.49), so the rule gives 9,882 steps. Both boxes were run at
  444 steps, recorded in PLAN.md before any policy ran. That the scripted controller cannot turn the wider box is
  a finding of its own: 0 of 63 cooperative on the hardest turns fits it.
- **A mistake of mine, fixed.** Commit fc64f46 committed the 30 cm config as an empty file (a write truncated it
  before reading) and its message wrongly says the limit was written. Commit 09e55b5 restored it. No run used
  the empty file.
- **Three starts seen early.** A 3-start smoke test of the trained policy on the wider box (2 falls, 1 success)
  ran before the report code was committed, but after the plan and rule were committed.
- **Neither policy ever saw 30 cm spacing or this box** in training. One seed of each. Check set only (200 starts,
  the same box and target poses as the 20 cm check set), not a test set. Mac replays only; pod episodes differ
  start by start. No clips were rendered or watched for the wider box.
- The touching measure counts a step when any two ducks are in contact. It does not say how hard.

## What it suggests (not tested)

Crowding as measured by touching is not shown to be the main cause. The part of the falls that did go away lines
up with end ducks no longer walking past the end of the box. A cleaner next test would separate the two: keep the
20 cm spacing and lengthen only the box ends, or keep ducks from closing up. Turning the longer box remains
unsolved and gets worse with length. No change has been made; this is for Ashwin to decide.

## Files

- Rule scored and full tables: [results/spacing.md](results/spacing.md), [results/spacing.json](results/spacing.json)
- Config: `experiments/stage3-scaling/configs/variants/n3-w.yaml`; check set: `experiments/test_sets/variants/stage3_n3w_checks.json`
- Sizing on the Mac: [results/sizing.md](results/sizing.md)
- Per-step traces (git-ignored): `runs/stage3-scaling/l1-a/falls/{n3a_start,n3a_s1,n3w_start,n3w_s1}.json`
- Code: `scripts/rl/l1_falls.py` (`replay --case n3w_start|n3w_s1`, `spacing --out ...`), `scripts/rl/l1_falls_report.py`, `scripts/rl/spacing_variant.py`
