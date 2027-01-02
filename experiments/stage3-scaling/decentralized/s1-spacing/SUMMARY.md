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

Three of the four conditions fail, one of them narrowly. Touching did not drop below 30% for either policy, and
for the policy with no training at 3 ducks it did not drop at all in successes (68% and 68%; over every episode it
went from 60% to 49%). The trained policy's falls fell by 47% (39, against the 36 needed).

What did happen, stated without stretching it:

- **Falls dropped on the wider box for both policies.** Paired on the same 200 starts: -26.0 points (95%
  interval -34.6 to -17.4) and -17.0 points (-25.6 to -8.4). Both intervals exclude 0, but there is one seed of
  each policy, so by the project's rule this is preliminary, not yet "measurable".
- **Cooperative success rose**: 36 to 66 of 200 (+15.0 points, 8.4 to 21.6) and 58 to 76 (+9.0 points, 2.5 to
  15.5). The gain is on straight pushes (turn needed between -15 and +15 degrees): 30 to 54 of 69 with no
  training (24 of the 30 gained) and 39 to 59 of 69 trained (all of the net gain). On starts needing more than 45
  degrees of turn it stays 0 of 63 on both boxes.
- **The ducks still crowd.** They start 30 cm apart and close up on their own: the median distance between
  neighbours in successes is 0.154 m (no training) and 0.201 m (trained), against 0.147 and 0.145 m on the 20 cm
  box. So starting them further apart did not keep them apart, and this test did not remove crowding. It cannot
  say what happens when ducks do not touch.
- **End ducks were past the end of the box far less often.** End ducks ever past the box end: 123 of 400 (31%)
  down to 17 (4%), and 91 (23%) down to 41 (10%). Among end ducks that fell, those past the end in the last 2 s:
  51 of 68 down to 4 of 20, and 34 of 59 down to 3 of 18. The net drop in falls is almost all of this kind; falls
  of other end ducks went 17 to 16 and 25 to 15, and falls of middle ducks did not drop (19 to 15, and 15 to 21).
  Paired by start, 61% (43 of 71) and 50% (29 of 58) of the starts that fell only on the 20 cm box were of this
  kind, and 19 and 24 starts fell only on the 30 cm box. "Past the end" means the duck's position along the box
  is beyond half the box length (4 cm outward of its start on both boxes); it is read from positions, not from
  clips. "End" and "middle" are starting places: the ducks change order along the box in some episodes.
- **Team stalls went up, not down**: 55 to 93 of 200 with no training (paired +19.0 points, 10.6 to 27.4) and
  61 to 73 trained (+6.0 points, -1.6 to 13.6, which is no measurable difference). Timeouts went from 70 to 97
  and 64 to 82. Many of the falls that went away became stalls: of the 71 starts that fell only on the 20 cm box
  with no training, 43 stalled and 27 succeeded on the 30 cm box; of the 58 for the trained policy, 29 stalled,
  23 succeeded, 5 timed out without a stall and 1 lost the box. The extra stalls are on turns.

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
the trained policy (42, against 20 outer and 12 middle, over 71 turn stalls). With no training it is most often
the inner duck but not a majority (41 inner, 35 middle, 13 outer, over 86 turn stalls).

## What was different from the plan, and limits

- **Step limit.** The usual rule could not be used on the wider box: the scripted controller turns the 0.68 m box
  at 0.04 degrees per second (95% interval -0.41 to 0.49), so the rule gives 9,882 steps. Both boxes were run at
  444 steps, recorded in PLAN.md before any policy ran. That the scripted controller barely turns the wider box
  is a finding of its own.
- **A mistake of mine, fixed.** Commit fc64f46 committed the 30 cm config as an empty file (a write truncated it
  before reading) and its message wrongly says the limit was written. Commit 09e55b5 restored it. No run used
  the empty file.
- **Three starts seen early.** A 3-start smoke test of the trained policy on the wider box (2 falls, 1 success)
  ran before the report code was committed, but after the plan and rule were committed.
- **Neither policy ever saw 30 cm spacing or this box** in training. One seed of each. Check set only (200 starts,
  the same box and target poses as the 20 cm check set), not a test set. Mac replays only; pod episodes differ
  start by start. No clips were rendered or watched for the wider box.
- The touching measure counts a step when any two ducks are in contact. It does not say how hard. The touching
  share in successes is over different episodes on the two boxes (43 and 69 successes, 63 and 78), so it is not a
  paired figure.
- The outcome rows add up to 199 in two cases: one episode ends with the box lost within the limit (20 cm with no
  training, and 30 cm trained).

## What it suggests (not tested)

Crowding as measured by touching is not shown to be the main cause. The part of the falls that did go away lines
up with end ducks no longer walking past the end of the box. A cleaner next test would separate the two: keep the
20 cm spacing and lengthen only the box ends, or keep ducks from closing up. Turning remains unsolved: the
scripted controller barely turns the longer box, stalls on turns rose, and cooperative success on turns did not
change (5 to 8 and 17 to 15 of 58 for +15 to +45 degrees; 0 of 63 above +45 on both boxes). No change has been
made; this is for Ashwin to decide.

## Files

- Rule scored and full tables: [results/spacing.md](results/spacing.md), [results/spacing.json](results/spacing.json)
- Config: `experiments/stage3-scaling/configs/variants/n3-w.yaml`; check set: `experiments/test_sets/variants/stage3_n3w_checks.json`
- Sizing on the Mac: [results/sizing.md](results/sizing.md) (its generated header says "0.48 m long in every row" and shows a 365 limit for the wider box; both are leftover template text, the table rows are right: row w is 0.68 m and the limit used is 444)
- Per-step traces (git-ignored): `runs/stage3-scaling/l1-a/falls/{n3a_start,n3a_s1,n3w_start,n3w_s1}.json`
- Code: `scripts/rl/l1_falls.py` (`replay --case n3w_start|n3w_s1`, `spacing --out ...`), `scripts/rl/l1_falls_report.py`, `scripts/rl/spacing_variant.py`
