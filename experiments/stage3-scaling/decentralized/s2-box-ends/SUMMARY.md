# s2 box-ends test: summary

The follow-up to the spacing test ([../s1-spacing/SUMMARY.md](../s1-spacing/SUMMARY.md)), evaluation only. That
test changed two things at once (ducks 30 cm apart, and a box 0.68 m long instead of 0.48). This one runs the
0.68 m box with the ducks back at 20 cm apart, so the three boxes can be read in a line. Nothing was trained and no
task in use was changed. The plan and rule are in [PLAN.md](PLAN.md), committed before any run on this box.

- **A:** 0.48 m long, ducks 20 cm apart (the 14 cm deep box this work has used).
- **E:** 0.68 m long, ducks 20 cm apart (this test). Against A, only the box length changes.
- **W:** 0.68 m long, ducks 30 cm apart (the spacing test). Against E, only the spacing changes.

## Answer

**Both, or not settled, by the rule.** The rule: the longer box explains the drop in falls if box E has at most 51
falls (n1 seed 1) and at most 50 (l1 seed 1 at 1M); the spacing explains it if E has at least 69 and at least 62.

| policy | falls, A | falls, E | falls, W | longer box if at most | spacing if at least |
|---|---|---|---|---|---|
| n1 seed 1, no training at 3 ducks | 86/200 | 66/200 | 34/200 | 51 | 69 |
| l1 seed 1 at 1M steps | 73/200 | 51/200 | 39/200 | 50 | 62 |

Neither policy lands on either side. The longer box alone gives back 20 of the 52 falls that went away for the
policy with no training (38%), and 22 of 34 for the trained policy (65%, one fall short of the "longer box"
line). So my guess in the spacing test's summary, that room at the ends was what removed the falls, is not
supported as the whole story: the longer box removes part of the falls and the wider spacing removes more on top.

## Side by side (200 clean check starts each, Mac replays, 444-step limit)

| | no training: A | E | W | trained: A | E | W |
|---|---|---|---|---|---|---|
| cooperative success | 36 | 51 | 66 | 58 | 61 | 76 |
| task success (80% rule) | 43 | 55 | 69 | 63 | 71 | 78 |
| falls within 444 steps | 86 | 66 | 34 | 73 | 51 | 39 |
| falls within the first 130 steps | 77 | 54 | 32 | 65 | 42 | 31 |
| timeouts at 444 steps | 70 | 79 | 97 | 64 | 78 | 82 |
| team stalls | 55 | 70 | 93 | 61 | 72 | 73 |
| steps with two ducks touching, in successes | 68% | 84% | 68% | 71% | 73% | 52% |
| the same, every episode, before any team stall | 60% | 60% | 49% | 70% | 66% | 52% |
| median distance between neighbours in successes (m) | 0.147 | 0.136 | 0.154 | 0.145 | 0.144 | 0.201 |
| end ducks that fell; of those, past the box end in the last 2 s | 68; 51 | 46; 8 | 20; 4 | 59; 34 | 27; 10 | 18; 3 |
| middle ducks that fell | 19 | 22 | 15 | 15 | 25 | 21 |
| end ducks ever past the box end (of 400) | 123 | 33 | 17 | 91 | 35 | 41 |
| first to stand still in team stalls, on turns: outer, middle, inner | 16, 18, 19 | 19, 19, 32 | 13, 35, 41 | 33, 18, 10 | 31, 14, 27 | 20, 12, 42 |

Paired on the same 200 starts, in points with 95% intervals (one seed of each policy, so preliminary):

| | falls, E minus A | falls, E minus W | cooperative, E minus A | cooperative, E minus W |
|---|---|---|---|---|
| no training | -10.0 (-18.8 to -1.2) | +16.0 (7.8 to 24.2) | +7.5 (0.8 to 14.2) | -7.5 (-13.7 to -1.3) |
| trained | -11.0 (-19.7 to -2.3) | +6.0 (-1.7 to 13.7) | +1.5 (-4.8 to 7.8) | -7.5 (-13.0 to -2.0) |

What the numbers say, without stretching them:

- **The longer box alone lowers falls by about 10 points for both policies** (intervals exclude 0). End ducks that
  fell drop from 68 to 46 and from 59 to 27. Falls of middle ducks do not drop (19 to 22, and 15 to 25).
- **The wider spacing lowers falls further for the policy with no training** (+16.0 points more falls on E than on
  W). For the trained policy the difference between E and W is not measurable (+6.0, -1.7 to 13.7).
- **Cooperative success is higher on W than on E for both policies** (7.5 points, intervals exclude 0). The longer
  box alone raises it for the policy with no training (36 to 51) and not measurably for the trained one (58 to 61).
- **Touching does not go down on the longer box.** In successes it is 84% and 73% on E against 68% and 71% on A.
  Fewer falls with the same or more touching means touching by itself does not predict falling here.
- **Team stalls rise with each step** for the policy with no training (55, 70, 93) and rise once for the trained
  one (61, 72, 73). As in the spacing test, fewer falls come with more stalls.
- **Turns stay unsolved on all three boxes:** 0 of 63 cooperative on starts needing more than 45 degrees.
- **The scripted controller turns box E well:** 2.11 degrees per second (95% interval 1.78 to 2.44, 10 runs),
  against 0.96 on box A on the same Mac and 0.04 on box W. So it is the 30 cm spacing, not the box length, that the
  scripted controller cannot turn. This corrects the impression in the spacing test that the longer box was the
  problem. It is a statement about the scripted controller only.

## Limits

- "Past the end of the box" is not like for like: on E an end duck must drift 14 cm outward to get there, against
  4 cm on A and W (said in the plan before the runs). Falls and success are like for like.
- "End" and "middle" are starting places; the ducks change order along the box in some episodes.
- Neither policy has seen a 0.68 m box. One seed of each. Check set only (200 starts, the same box and target
  poses on all three boxes). Mac replays only. No clips were rendered or watched for boxes E and W.
- The rule's thresholds are thirds of a drop measured on one seed; the trained policy misses the "longer box" line
  by one fall, which is inside the noise of 200 starts.
- The step limit is 444 on all three boxes by choice, not by the usual rule (which would give 266 steps on E from
  the Mac sizing, 507 on A and no usable number on W).

## What it suggests (not tested)

Both more room at the ends and more room between ducks reduce falls, and neither removes the stalls or solves
turns. At 2 ducks the same policy falls in 8 or 9 of 200 episodes, so 34 to 39 falls on the best of these boxes is
still four times that. Changing the box is a partial fix at best; the remaining falls, the stalls and the turns
look like things the policy has to learn at 3 ducks. Whether to adopt a longer or wider box for training is
Ashwin's decision; nothing has been changed.

## Files

- Rule scored and full tables: [results/ends.md](results/ends.md), [results/ends.json](results/ends.json)
- Config: `experiments/stage3-scaling/configs/variants/n3-e.yaml`; check set: `experiments/test_sets/variants/stage3_n3e_checks.json`
- Scripted speed and turn rate on the Mac: [results/sizing.md](results/sizing.md)
- Per-step traces (git-ignored): `runs/stage3-scaling/l1-a/falls/{n3a,n3e,n3w}_{start,s1}.json`
- Code: `scripts/rl/l1_falls.py` (`replay --case n3e_start|n3e_s1`, `ends --out ...`), `scripts/rl/l1_falls_report.py`, `scripts/rl/ends_variant.py`
