# n1 summary: a per-duck push policy that never sees its partner

*Run finished 2026-12-30 18:11. Plan: [PLAN.md](PLAN.md). Generated tables: [results/results.md](results/results.md),
per-episode records in [results/episodes.json](results/episodes.json). Written by `scripts/rl/run_n1_nopartner.py`.*

**Question.** Can a per-duck policy that sees only itself, the box and the target (no partner entries at all) push the
heavy box into the target as well as h3 seed 1, the official Stage 1 push policy, which sees its partner? Each duck runs
the same network on 4 stacked views of its own observations (`obs.history_steps: 4`), so it can feel the partner only
through how the box moves. The student was first distilled from h3 (copying its actions, with DAgger rounds), then
fine-tuned with PPO for 2M duck steps per seed, 3 seeds, with the h3 settings (0.60 kg box, 130-step limit, reward v1.1
plus 8.0 x the change in overlap, success under the 80% rule).

**Answer: n1 passes its decision rule.** On the check set the student does not just match the teacher, it beats it
by 5.5 points of cooperative success (95% interval +0.1 to +10.9; seeds +7.0, +6.0, +3.5; measurable), with the caveat
that the check set also chose each pick from 10 checkpoints, which favours the student there, and the lower end is only
+0.1. Every pick's solo tests on the check set are 0.0%: with either duck held still, no episode succeeds. On the four
200-start test sets there is no measurable difference between the student and the teacher on any set (on L2 and L1 the
interval reaches below -5 points, so "as good" is not proven there either; the plan applies its margin to the check set).

## Decision rule (check set, from PLAN.md)

1. n1 minus the teacher, cooperative success under the 80% rule, 3 seeds averaged per start, lower end of the 95%
   interval above -5 points: **yes**, +5.5 (+0.1 to +10.9).
2. Both solo tests under 10% task success for every pick: **yes**, 0.0% for every pick and both ducks.

## Cooperative success under the 80% rule (200 starts each, 95% Wilson intervals)

| policy | check set (L2 noise) | clean | L2 | noisy | L1 |
|---|---|---|---|---|---|
| h3 seed 1, the teacher (sees its partner) | 66.5% (59.7 to 72.7) | 74.5% (68.0 to 80.0) | 76.0% (69.6 to 81.4) | 70.5% (63.8 to 76.4) | 72.0% (65.4 to 77.8) |
| distilled student before PPO | 70.0% (63.3 to 75.9) | 76.0% (69.6 to 81.4) | 70.5% (63.8 to 76.4) | 69.0% (62.3 to 75.0) | 66.5% (59.7 to 72.7) |
| n1 seed 1 (pick, step 1201408) | 73.5% (67.0 to 79.1) | 73.5% (67.0 to 79.1) | 72.0% (65.4 to 77.8) | 70.0% (63.3 to 75.9) | 73.0% (66.5 to 78.7) |
| n1 seed 2 (pick, step 2002944) | 72.5% (65.9 to 78.2) | 78.0% (71.8 to 83.2) | 73.0% (66.5 to 78.7) | 78.0% (71.8 to 83.2) | 73.5% (67.0 to 79.1) |
| n1 seed 3 (pick, step 2002944) | 70.0% (63.3 to 75.9) | 75.5% (69.1 to 80.9) | 74.0% (67.5 to 79.6) | 76.0% (69.6 to 81.4) | 70.0% (63.3 to 75.9) |

Task success under the 80% rule equals cooperative success for every row above: every success had both ducks pushing.
In 97 to 100% of the successes (99 to 100% for the n1 picks and the teacher on the test sets) the duck doing less
still did at least 40% of the pushing (contact impulse).

Paired by start, n1 (3 seeds averaged) minus the teacher, cooperative success, percentage points:

| set | difference (95%) | seeds | verdict |
|---|---|---|---|
| check | +5.5 (+0.1 to +10.9) | +7.0, +6.0, +3.5 | measurable |
| clean | +1.2 (-3.7 to +6.1) | -1.0, +3.5, +1.0 | no measurable difference |
| L2 | -3.0 (-8.4 to +2.4) | -4.0, -3.0, -2.0 | no measurable difference |
| noisy | +4.2 (-1.4 to +9.7) | -0.5, +7.5, +5.5 | no measurable difference |
| L1 | +0.2 (-5.4 to +5.8) | +1.0, +1.5, -2.0 | no measurable difference |

The check-set gain does not reappear as a measurable gain on the test sets, so the honest reading is "as good as the
teacher", not "better". What PPO added over plain distillation: the distilled student alone was 5.5 points under the
teacher on L2 and on L1 (not measurable under the 80% rule, measurable under the centre rule); n1 minus the distilled
student is +5.7 (+0.0 to +11.3) on L1, measurable, and +5.7 (-0.1 to +11.4) on noisy.

## Where the student loses ground: the long clockwise turns

Cooperative success by **box start angle** (the `dyaw` of a start, how far the box starts rotated from the target's
heading; this is not the turn needed, see the addendum below) (clean test set; the other sets are in results.md):

| policy | turned < -15 deg (67 starts) | -15 to +15 deg (70) | turned > +15 deg (63) |
|---|---|---|---|
| teacher | 96% | 80% | 46% |
| n1 seed 1 | 100% | 86% | 32% |
| n1 seed 2 | 91% | 83% | 59% |
| n1 seed 3 | 100% | 81% | 43% |

Every policy, the teacher included, wins 81 to 100% of the starts on the counter-clockwise side and only 32 to 59% of
the starts that need a long clockwise turn (over 15 degrees). Seeds 1 and 3 are near-perfect on the easy side (94 to
100% on every test set). On the hard turns seed 1 is below the teacher on every test set (32 to 37% against 41 to 46%),
seed 3 is level with it (43, 44, 49 and 41% on clean, L2, noisy and L1 against 46, 41, 41 and 41%), and on the check set
both beat it (39% and 48% against 32%). Seed 2 is the best turner of all five policies (59% clean, 49% L2, 54% noisy,
54% L1) and pays for it on the easy side (91%, 81%, 93%, 88%). Target distance makes no consistent difference inside the
long-turn bin: pooled over the four test sets the three n1 seeds together win 45.5% of close starts, 43.1% of middle and
44.6% of far ones (teacher 46.5, 39.6 and 41.9%), and each cell holds only 17 to 34 starts. The one clear case is seed 1
on L2 and L1, where close starts are worst (18% and 29% against 45% far). The full distance-by-angle tables for every
policy are in [results/results.md](results/results.md#cooperative-success-by-target-distance-and-box-angle-test-sets).

## Addendum (2026-12-30): the same breakdown by turn needed

The table in "Where the student loses ground" above is by **box start angle**: how far the box starts rotated from the
target's heading (the `dyaw` of a start, at most 45 degrees). That is a task setting, not the size of the turn. The
angle that measures the turn is the **turn needed**: the clockwise rotation that points the box's pushing face at the
target centre (`copush.angles.turn_needed_deg`; both terms are defined in [AGENTS.md](../../../AGENTS.md)). On the heavy
test sets it runs from -24 to +79 degrees. The tables below redo the breakdown by turn needed from the same cached
episodes (nothing was re-run, and no other number in this summary changes). Cells are cooperative successes / starts,
80% rule; intervals, task success and the check set are in [results/by_turn_needed.md](results/by_turn_needed.md)
(made by `scripts/rl/turn_needed_table.py`).

Clean test set (200 starts):

| policy | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| teacher (h3 seed 1) | 6/8 (75%) | 64/68 (94%) | 60/68 (88%) | 19/56 (34%) |
| n1 seed 1 | 8/8 (100%) | 68/68 (100%) | 58/68 (85%) | 13/56 (23%) |
| n1 seed 2 | 6/8 (75%) | 63/68 (93%) | 55/68 (81%) | 32/56 (57%) |
| n1 seed 3 | 8/8 (100%) | 68/68 (100%) | 57/68 (84%) | 18/56 (32%) |

Four test sets pooled (800 episodes per policy):

| policy | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| teacher (h3 seed 1) | 28/33 (85%) | 250/264 (95%) | 227/274 (83%) | 81/229 (35%) |
| n1 seed 1 | 31/33 (94%) | 258/264 (98%) | 238/274 (87%) | 50/229 (22%) |
| n1 seed 2 | 22/33 (67%) | 237/264 (90%) | 242/274 (88%) | 104/229 (45%) |
| n1 seed 3 | 30/33 (91%) | 254/264 (96%) | 228/274 (83%) | 79/229 (34%) |

What it shows: the weak spot is narrower than the box-start-angle table suggests. Turns needed between +15 and +45
degrees are fine (83 to 88% pooled). The losses are in turns needed above +45 degrees, where every policy drops to
22 to 45% pooled (teacher 35%, n1 seeds 22, 45 and 34%). The old "turned > +15 deg" column mixed
these two groups, and its "turned < -15 deg" column is mostly starts whose turn needed is small.

## Failures, falls and the solo test

- Falls: n1 seeds 6 to 15 of 200 per set, the teacher 7 to 13. Tip-overs 0 to 2 for n1 and the teacher (the distilled
  student 3 on noisy), box never lost. Time-outs 35 to 50 of 200 for the n1 picks (teacher 40 to 49 on the test sets and
  58 on the check set; the distilled student up to 53): the failures are the box not getting in within 26 s, mostly on
  the long turns.
- Solo test (one duck's commands replaced by stand still) for every pick on every set: 0.0% task success under the 80%
  rule, except n1 seed 3 on the noisy set with duck B idle, 0.5% (1 of 200). The policy needs both ducks.
- The teacher's own solo tests are also 0 to 1%.
- Under the centre rule (box centre inside, not the headline), n1 seed 3 with duck B idle gets the box centre in alone on
  14 of 200 check starts and 18 to 27 of 200 test starts (up to 13.5%), more than the teacher's highest of 12 of 200.
  Under the 80% rule those episodes do not count, and the decision rule is on the 80% rule, but it is a sign that seed 3
  leans on duck A more than the other seeds do.

## Clips

- Success, both ducks pushing: [gifs/cooperative_success_start001.gif](gifs/cooperative_success_start001.gif) (73 steps,
  weaker duck 47% of the pushing) and start 3 (60 steps).
- Failure: [gifs/failure_start002.gif](gifs/failure_start002.gif) (time-out, box never enters).
- Solo test: [gifs/solo_test_duck_a_idle_start001.gif](gifs/solo_test_duck_a_idle_start001.gif) (duck A held still,
  time-out).

## Models and machine

| policy | file | sha256 |
|---|---|---|
| teacher, h3 seed 1 | `runs/d2-heavybox-h3/s1/best.zip` (`d2-push-heavy-h3-s1` on the release) | 2027c2ee4ee7... |
| distilled student | `runs/stage2-nopartner-n1/distill/n1.zip` | 8d4be79d96d5... |
| n1 seed 1 pick (step 1201408) | `runs/stage2-nopartner-n1/s1/best.zip` | dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e |
| n1 seed 2 pick (step 2002944) | `runs/stage2-nopartner-n1/s2/best.zip` | ce8efaeb81a718e9d30c78c24156efacd8f666e23d29364dfdf4d3f1a9f2da69 |
| n1 seed 3 pick (step 2002944) | `runs/stage2-nopartner-n1/s3/best.zip` | 9f164b361621b5f968253850ee3d5358b3931df1086b4541dcacf294e80212a9 |

The n1 picks are not yet on the policy release. Apple M3 (arm64), macOS 27.2.1, Python 3.12.4, MuJoCo 3.10.0,
stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1 (the versions installed when the run finished; the
run wrote no version record). Training 81, 108 and 69 min per seed; the run was stopped once and resumed from its
checkpoints. The evaluations are cached; the three picks' check-set evaluations ran twice with identical counts, which
also confirms the episodes are deterministic. Seed 2's first 200k steps took 25 min against 7 for the other seeds, and
the test-set evaluations between 17:00 and 17:50 took up to 622 s against about 100 s, while the machine was short of
memory (other apps; swap reached 24 GB). Slow evaluations give the same episodes.

## What it means and the next step

A duck that never sees its partner pushes the heavy box into the target with no measurable difference from one that
does, on every test set, and still needs its partner (the solo tests are 0 to 0.5% under the 80% rule). So the partner
slot in the observation can go. That is what Stage 3 needs: the same network can run on any number of ducks (a design
property, not tested in this run). The weak spot is unchanged from h3: long clockwise turns. The Stage 3 plan
(`experiments/stage3-scaling/PLAN.md` on main) decides the steering range from these per-angle tables. Proposed next step: evaluate n1 zero-shot on the Stage 3 per-N sets (no training), and put the three
picks on the policy release.
