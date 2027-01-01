# f1 plan: does the 2-duck no-partner policy reach 3 ducks cheaply?

*Written 2026-12-31, before launch. Stage 3 plan and rule: [../../PLAN.md](../../PLAN.md), section 4. The N = 3 task:
[../../configs/n3.yaml](../../configs/n3.yaml). Run before this one: [../z1-zeroshot/PLAN.md](../z1-zeroshot/PLAN.md).*

Terms. A **duck** is a simulated MicroDuck robot. **N** is the number of ducks on the box; here N = 3 (box 0.48 m long,
1.20 kg, 117-step limit). **PPO** (proximal policy optimization) is the training method. **Fine-tuning** is more PPO
training starting from an existing policy. The **specialist** is the reference: the same starting policy trained at
N = 3 with the full budget. **Cooperative success** is a success under the **80% rule** (at least 80% of the box inside
the target, box angle within 15 degrees, every duck standing, held 1 s) where every duck did at least 1/(2N) = about 17%
of the pushing by contact impulse. The **check set** (200 fixed starts) picks checkpoints; the **clean** and **L2** test
sets (200 fixed starts each, never trained on) give every reported number. **Turn needed** is the clockwise rotation that
points the box's pushing face at the target centre; a **big turn** needs more than +45 degrees.

## Status: not launched (gate failed, 2026-12-31)

The project lead set a gate for this run: it launches only if a scripted, non-learned controller at N = 3 falls no more
than 10 points more often than at N = 2 and covers at least 80% of the distance on straight pushes (median). The gate
failed on the second condition (falls +6.5 points, median straight-push progress 50.7%), so f1 has not been run. The
same controller is weak at N = 2 as well (54.1% on straight pushes), so the gate could not
have passed at any team size with this controller; whether that makes the failure about the controller and not the
N = 3 task is a guess, and the `toward` variant does show 3 ducks doing clearly worse than 2. Details:
[../../scripted-baseline/SUMMARY.md](../../scripted-baseline/SUMMARY.md). Nothing below was changed; the decision rule
stands as written for when the run is approved.

The non-learned reference at N = 3, for the day f1 runs: the scripted controller on the N = 3 check set (clean and L2
start noise pooled, 400 episodes) gets 14 of 400 task successes (`cart` variant) or 16 of 400 (`toward` variant), all of
them cooperative, with no success on any start that needs a turn above +15 degrees.

## Starting policy

**n1 seed 1** (`runs/stage2-nopartner-n1/s1/best.zip`, step 1,201,408, sha256
`dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e`). n2 did not pass its rule, so by the brief the
starting policy is n1 seed 1, not an n2 pick. Both arms below start from this same file.

## The one change

The team size: `env.n_ducks: 3` with the N = 3 task from `configs/n3.yaml`. Everything else is as n1: the same view
(own view only, last 4 views, no partner), the same reward (v1.1 terms plus 8 x the change in overlap, a full episode
costs 3 in time penalty), the 80% rule, L2 start noise in training, uniform box starts (no `turn_frac`).
**No reward for how the push is split between ducks.**

## What is run

| arm | seeds | budget | points read off |
|---|---|---|---|
| Fine-tune | PPO seeds 1, 2, 3 | 1,000,000 steps each | 50k, 200k, 1M |
| Specialist | PPO seeds 4, 5, 6 | 2,000,000 steps each | 2M |

- **A "step" here is one duck's action** (a duck entry), the unit n1 and n2 used. At N = 3, 3 duck steps are 1
  simulator step, so 50k / 200k / 1M / 2M duck steps are about 16.7k / 66.7k / 333k / 667k simulator steps. Both units
  are reported everywhere. Any comparison with the central track uses simulator steps, the common unit.
- **One run per fine-tune seed, read at three budgets.** The learning rate is constant (0.0003, no schedule), so the
  first 50k steps of a 1M run are the same training a 50k run would do. The point at budget B is the checkpoint with
  the most cooperative successes on the check set among checkpoints at or before B (ties: task successes, mean final
  overlap, earlier step). The specialist's pick is the same rule over its whole 2M.
- **Checkpoints,** all kept and each evaluated on the check set: fine-tune at 50k, 100k, 200k, 400k, 600k, 800k, 1M;
  specialist at 200k, 400k and so on to 2M. Checkpoints closer than 3,000 steps count once (the later one), as in n2.
- **Order:** fine-tune seeds 1 to 3, then specialist seeds 4 to 6, one at a time, through `scripts/rl.sh` with output
  redirected to a file. N = 3 only.
- **Machine (decided 2026-12-31):** every arm, the specialists included, runs on RunPod pod type `cpu5c` with 16 vCPUs,
  the type z1 ran on, so all scaling results come from one machine type (`scripts/cloud/`, SETUP.md "Running on
  RunPod"). The starting policy's N = 3 numbers are z1's, from the same pod type (0 of 400 on the test sets).
- **Then, for each pick** (3 seeds x 3 budgets, 3 specialists, and the starting policy with no training): the clean and
  L2 test sets with all ducks active; the held-still test for each of the 3 ducks on the check set; the per-step push
  log on the first 30 big-turn starts by id of each test set, for the starting policy, the 200k picks and the
  specialists.

Estimated compute (a guess from n2's speed, not measured at N = 3): 9M duck steps is 3M simulator steps, about twice
n2's simulator steps at about 1.5 times the cost per step, so roughly 17 to 22 hours of training, plus evaluation. The
first seed's first 100k steps will be timed and the estimate corrected in the log before the rest runs.

## Decision rule (the Stage 3 rule, fixed before launch, scored as written)

Scored on cooperative success under the 80% rule on the N = 3 clean and L2 test sets pooled (400 starts), 3 seeds
averaged per start, fine-tune minus specialist, with a paired 95% interval.

**Per-duck control "scales" if the fine-tune at 200k steps (10% of the specialist's 2M, under the 20% the rule allows)
is within 5 points of the specialist: the difference is -5.0 points or better.** The 50k point is scored the same way
and reported next to it. The 1M point is reported but cannot satisfy the rule (it is 50% of the specialist's steps).

How the answer is worded:
- **Scales, clearly:** the lower end of the interval is at or above -5.0.
- **Scales on the point estimate:** the difference is at or above -5.0 but the interval reaches below -5.0. This is
  said in those words, not as a plain pass.
- **Does not scale:** the difference is below -5.0.
- **Empty pass:** if the specialist's own cooperative success is below 20%, the rule can be met with neither policy
  working. In that case the summary says "neither works at N = 3" first and does not claim scaling.

Caveats stated now. The fine-tune and specialist arms are the same recipe with different seeds and budgets, so this
measures how much of the 2M-step result arrives by 200k steps. Picks are chosen on the check set, scored on the test
sets. The specialist picks from 10 checkpoints and the 200k point from 3, which favours the specialist slightly. Six
runs give 3 seeds per arm; seed-to-seed spread in n1 and n2 was several points, so a gap near 5 points will not be
resolved.

## What is reported

For the starting policy and every pick: cooperative success (headline), task success, the centre rule, falls,
timeouts, steps to success, overall and by turn needed in the four bins, 95% intervals, paired differences against the
specialist and against the starting policy. Each held-still test. The check-set curve of every seed (all plotted).
Push share by position (outer end, middle, inner end) during big turns. Whether any curve is still rising at its last
checkpoint.

Figures (`scripts/viz/f1_finetune.py`): the fine-tune curve at N = 3 with the specialist band; cooperative success by
turn needed; push share by position during big turns; how big-turn failures end; push force over time for one big-turn
episode (the 200k pick's big-turn cooperative success of median length among replays, lower middle, ties to the lowest
start id). GIFs by the same rule for one big-turn success, plus the big-turn failure with the most box inside at the
end, and one straight push.

## Not done in this run

N = 4 and N = 5 fine-tunes and specialists (the brief says N = 3 only if the total passes about 24 hours, and the
estimate is close to that). The central track. Any change to the reward, the view or the step limit.
