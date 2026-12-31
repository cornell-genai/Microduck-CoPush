# n2 summary: more big turns in training did not fix the weak spot

*Run 2026-12-31. Plan and decision rule: [PLAN.md](PLAN.md). The numbers below come from
[results/results.md](results/results.md) (written by `scripts/rl/run_n2_turning.py`), except four computed from
`results/episodes.json` and the run log and marked where they appear: the failure-ending table, the centre-rule solo
maximum, the run time, and the seed 3 "what if" figures. A first-time reader should start with [README.md](README.md).*

Terms are defined in [PLAN.md](PLAN.md). In short: **cooperative success** is a success under the **80% rule** (at
least 80% of the box inside the target, box angle within 15 degrees, both ducks standing, held 1 s) where each duck did
at least 25% of the pushing. **Turn needed** is the clockwise rotation that points the box's pushing face at the target
centre (`copush.angles.turn_needed_deg`; PLAN.md calls it "turn angle", the same thing). **n1 seed 1** is the Stage 2
no-partner policy this run starts from. **n2** is n1 seed 1 trained for 1M more steps with 30% of training starts
redrawn until the turn needed is above +45 degrees, 3 seeds. A difference is **measurable** when its paired 95%
interval excludes 0 and every seed is on the same side. PPO is proximal policy optimization, the training method.

## The answer to the plan's rule: n2 does not work

Scored as written, on the check set (200 starts), n2's three picks averaged per start, minus n1 seed 1:

| condition | result | met? |
|---|---|---|
| 1. Cooperative success on turns needed above 15 degrees (both signs pooled) measurably above n1's | -5.0 points (-10.6 to +0.7); seeds -5.2, -0.7, -9.0; no measurable difference, every seed below n1 | **no** |
| 2. Cooperative success over all starts not measurably worse | -4.3 points (-8.3 to -0.3); seeds -4.0, -0.5, -8.5; measurably worse | **no** |
| 3. Both solo tests under 10% for every pick | 0.0% (0 of 200) in all six tests | yes |

No seed stopped early. n2 fails two of the three conditions, so by the plan it does not replace n1.

**The test sets do not show the overall loss the check set shows.** On the check set n2 is measurably worse overall;
on the four test sets, which were never used for picking, there is no measurable difference overall on any of them
(details below). The rule is on the check set and is scored there. Condition 2 is also fragile: it depends on which of
two near-identical seed 3 checkpoints the picking procedure kept (see "Things to know"). Condition 1 fails either way.

**One curve was still rising at 1M steps.** Seed 1's check-set score rose at every checkpoint after 401k (128, 131,
132, 139) and its pick is its last checkpoint. Seeds 2 and 3 were not rising.

## The measurements (from results/results.md)

**Check set, cooperative success by turn needed** (count of starts in brackets):

| policy | all (200) | below -15 (7) | -15 to +15 (66) | +15 to +45 (68) | above +45 (59) |
|---|---|---|---|---|---|
| n1 seed 1 (the start) | 147 (73.5%, 67.0 to 79.1) | 6 | 63 | 62 | 16 (27.1%) |
| n2 seed 1 (pick at 1,003,520 steps) | 139 (69.5%, 62.8 to 75.5) | 5 | 62 | 55 | 17 (28.8%) |
| n2 seed 2 (pick at 801,408) | 146 (73.0%, 66.5 to 78.7) | 3 | 63 | 63 | 17 (28.8%) |
| n2 seed 3 (pick at 200,000) | 130 (65.0%, 58.2 to 71.3) | 6 | 58 | 56 | 10 (16.9%) |

The bin the change aimed at, above +45 degrees, shows no measurable change on the check set: 16 of 59 before, 17, 17
and 10 after (paired -2.3 points, -11.8 to +7.3; seed 3 lost 6). Most of the overall loss is in the other bins: of the
8.7 successes lost on average, 1.3 are in this bin.

**The four test sets** (200 starts each, never trained on), n2 minus n1 seed 1, cooperative success, 80% rule:

| test set | all starts | turns needed above +45 | turns needed above 15, both signs |
|---|---|---|---|
| clean | +2.7 (-1.5 to +6.9); seeds +4.0, +2.0, +2.0 | +3.6 (-5.6 to +12.8) | +4.8 (-1.5 to +11.1) |
| L2 | -2.2 (-6.9 to +2.6); seeds -4.5, -3.0, +1.0 | +5.4 (-5.1 to +15.9) | -1.3 (-7.9 to +5.3) |
| noisy | +0.5 (-4.0 to +5.0); seeds -3.0, -1.0, +5.5 | +7.1 (-2.6 to +16.8) | +2.1 (-4.2 to +8.5) |
| L1 | -0.8 (-5.0 to +3.4); seeds +1.5, -3.0, -1.0 | +6.0 (-4.2 to +16.1) | +1.0 (-5.0 to +7.1) |

No measurable difference overall on any test set. Above +45 degrees the difference is positive on all four sets and
measurable on none. Pooled over the four sets (counts only, since the clean, L2 and L1 sets use the same 200 box
poses; the noisy set has its own): n1 seed 1 wins 50 of 229
big turns (21.8%); the n2 picks win 62, 61 and 65 (27.1%, 26.6%, 28.4%). Overall pooled: 577 of 800 for n1 against
573, 567 and 592.

**What got worse.** On the small "below -15" bin (8 or 9 starts per set) n2 is measurably worse by the rule on the
clean set (-12.5 points, every seed) and on L1 (-20.8). These are tiny counts: on clean it is one lost start of 8 per
seed, a different start each time; on L1 it is 1 or 2 of 8 per seed. On the noisy set n2 is measurably worse on straight pushes (-15 to +15:
-3.3 points, -6.3 to -0.3, every seed below).

**Control: training on without the change gives a similar drop.** n1 seed 1's own later checkpoints, trained with
uniform starts, score 130, 126, 127 and 136 of 200 on the check set at 200k, 400k, 600k and 800k steps after its pick.
The n2 seeds average 132, 128, 130 and 133 at the same points. So the check-set drop from 147 appears with or without
the extra big turns. The control is one training run (one seed), so it has no interval of its own.

**Falls, tip-overs, solo tests.** Check set: falls 9 for n1 seed 1, then 9, 4 and 13 for the n2 picks; tip-overs 0, then
1, 1, 0; box lost 0, then 1, 1, 0. Timeouts 44, then 50, 48, 57. Every solo test of every pick on every set is 0 of 200
under the 80% rule. Under the centre rule a lone duck gets the box centre in on up to 11 of 200 (n2 seed 2 with duck B
idle, on each of L2, noisy and L1; computed from `results/episodes.json`); that is not the headline rule.

**How big-turn failures end** (turn needed above +45, four test sets pooled, 229 episodes per policy; computed from
`results/episodes.json`):

| policy | failed | timeout, box angle more than 15 degrees off | timeout, angle within 15 degrees | fall | tip-over or box lost |
|---|---|---|---|---|---|
| n1 seed 1 | 179 | 107 | 38 | 33 | 1 |
| n2 seed 1 | 167 | 105 | 44 | 17 | 1 |
| n2 seed 2 | 168 | 95 | 44 | 26 | 3 |
| n2 seed 3 | 164 | 104 | 27 | 32 | 1 |

Most big-turn failures are still timeouts with the box at the wrong angle (57% to 63% of failures for every policy).
Falls are fewer for n2 seeds 1 and 2 (17 and 26 against 33) and the same for seed 3 (32); no test was run on that
difference.

**Push by position** (60 replayed episodes per policy with the per-step push log: 30 successes and 30 failures, all
with a turn needed above +15 degrees. 45 of the 60 are big turns above +45: 20 successes and 25 failures. The other 15
are +15 to +45. 60 of 60 replays are identical to the cached evaluations for both policies). The outer duck is the one
at the end of the box that swings forward in the turn. An episode counts only if the box turned in it, so some cells
rest on fewer episodes: for n2 seed 2, 59 of 60 and 29 of 30 successes; the last row uses 50 episodes for n1 and 51
for n2.

| measure | n1 seed 1 | n2 seed 2 (the best pick on the check set) |
|---|---|---|
| outer duck's share of the contact force while the box turns, all replayed | 53.8% (51.8 to 55.7) | 53.2% (52.1 to 54.4) |
| the same, successes | 52.4% (50.8 to 54.1) | 52.6% (51.2 to 54.1) |
| the same, failures | 55.1% (51.5 to 58.6) | 53.8% (52.0 to 55.6) |
| the same, only turns above +45: successes / failures (means) | 53.5% / 55.7% | 52.9% / 53.1% |
| outer duck by the turn the task still needs (added after the first read, not pre-set) | 51.4% (49.4 to 53.3) | 49.2% (48.1 to 50.4) |
| duck A's share, clockwise steps minus counter-clockwise steps | +11.7 points (+6.2 to +17.2) | +11.6 points (+7.7 to +15.5) |

No measurable change between n1 and n2 (every pair of intervals overlaps). The first three rows define "outer" by the box's own rotation, which is partly true by
mechanics (a box turns toward the side that pushes less), so they cannot show a learned split by themselves. By the
turn the task still needs, the outer duck pushes about half in both policies. Full tables:
[results/push_by_position_n1_s1.md](results/push_by_position_n1_s1.md) and
[results/push_by_position_n2_s2.md](results/push_by_position_n2_s2.md).

## What it might mean (interpretation, not measurement)

- **The check-set drop is probably a selection effect, not damage from the change.** n1 seed 1 was chosen as the best of
  its own checkpoints on this same check set, so its 147 is partly luck that later checkpoints do not keep. PLAN.md
  flagged that bias before launch; its control was set up to separate "more big turns" from "1M more training steps".
  The control dropping a similar amount, and the test sets showing no overall difference, both fit the selection
  reading. The control cannot rule out the other reading, that training on from n1 seed 1 does real damage with or
  without the change. The rule is still scored as written: n2 fails.
- **Big turns may have improved a little, but this run cannot show it.** The above +45 difference is positive on all
  four test sets, by 3.6 to 7.1 points, and each interval includes 0. That is a hint for a later run to test, not a
  result.
- **More practice on big turns gave no measurable gain.** Training already had 29.5% of starts above +45 degrees;
  raising that to about 50.6% produced no measurable change in big-turn success or in how the push is split. This run
  cannot exclude a real gain of several points: the test-set intervals above +45 reach +12.8 to +16.8. My guess is that the limit is
  in what the policy can do during the turn (the box swings past the target angle and time runs out), not in how often
  it sees one.

## Things to know about this run

- **Checkpoint noise is large.** For seed 3, the checkpoint at 400,000 steps scored 140 of 200 and the one at 401,408
  steps (one policy update later) scored 130. The picking procedure, fixed before launch and the same as n1's, drops
  one of two checkpoints closer than 3,000 steps and kept 401,408, so seed 3's pick is the 200,000 checkpoint at 130.
  I did not re-pick. For transparency (computed from the run's evaluation files, not part of the scored rule): with the
  400,000 checkpoint, seed 3 would be -3.5 instead of -8.5 overall. Condition 1 would still fail (-3.0, -9.0 to +3.1).
  Condition 2 would then be met (-2.7, -7.0 to +1.7; seeds -4.0, -0.5, -3.5; not measurably worse). So "fails two of
  three" rests on that tie-break; "n2 does not work" does not.
- **1 evaluation worker instead of 8.** The machine was short of memory, so evaluations ran one at a time. Results do
  not depend on the worker count; the run took 5 hours 47 minutes by the launcher log, instead of about 4.
- **A first attempt on 2026-12-30 died** at 400,000 steps of seed 1. Its log just stops; the laptop was on battery and sleeping at the time, which is the
  likely cause. It was discarded
  whole (`runs/stage2-nopartner-n2-aborted-20261230`) and the run restarted from the beginning.
- **The turn needed stored in `results/episodes.json` is rounded to 0.01 degree.** The figure script checks every
  stored value against `copush.angles.turn_needed_deg` and that no episode changes bin.
- **Clips were chosen by a rule in the run script, written before the run:** the best pick (n2 seed 2) on the L2 test
  set; the success with the largest turn needed, the first big-turn failure in set order, and the success with the
  turn needed nearest 0.

## Clips

- Big-turn success: [gifs/long_turn_success_start004.gif](gifs/long_turn_success_start004.gif) (turn needed 58.8
  degrees, 102 steps, duck A 47.5% of the contact impulse).
- Big-turn failure: [gifs/long_turn_failure_start009.gif](gifs/long_turn_failure_start009.gif) (turn needed 50.8
  degrees, a duck falls at step 121).
- Straight push: [gifs/straight_push_start097.gif](gifs/straight_push_start097.gif) (turn needed 0 degrees, 62 steps).

## Models and machine

| policy | file | sha256 |
|---|---|---|
| n1 seed 1 (the start) | `runs/stage2-nopartner-n1/s1/best.zip` (`d2-push-nopartner-n1-s1` on the release) | dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e |
| n2 seed 1 pick | `runs/stage2-nopartner-n2/s1/best.zip` | 07feb0ebe6bf2264f86a9c393a37e8c0766e573b31a1ef5697ca1304b830c01c |
| n2 seed 2 pick | `runs/stage2-nopartner-n2/s2/best.zip` | 90293942a82f0f98777e594965eb86532a42c2e5e5342504cdd5e7c06c20be78 |
| n2 seed 3 pick | `runs/stage2-nopartner-n2/s3/best.zip` | 3ffe2a030853eebe4bbf0fc87aaa6dbdc0ac7525be3bff71c6a1ceba098df257 |

The n2 picks are not on the policy release: the run failed its rule and nothing depends on them. Machine: arm64 Darwin
27.2.1, Python 3.12.4, MuJoCo 3.10.0, stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1.

## Next step

n1 seed 1 stays the Stage 2 policy and is the starting policy for the Stage 3 per-duck work. For the big turns,
PLAN.md named a longer step limit as the next test and called it a guess. The evidence for it is mixed: most big-turn
failures are timeouts, but in the replays few of them were still improving when time ran out (7 of 30 failures for n1
seed 1, 6 of 30 for n2 seed 2), which is the reason PLAN.md did not choose it first. It needs its own PLAN.md. A run that wants to compare against n1 seed 1 on the check set should use the later
n1 checkpoints as its baseline too, as the control here did.
