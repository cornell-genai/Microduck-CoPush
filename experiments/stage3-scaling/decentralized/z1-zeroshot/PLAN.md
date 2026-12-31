# z1 plan: the 2-duck no-partner policy on 1 to 5 ducks with no extra training (zero-shot)

*Written 2026-12-31, before any evaluation. Stage 3 plan: [../../PLAN.md](../../PLAN.md). The per-N tasks:
[../../SETUP.md](../../SETUP.md). Next run: [../f1-finetune/PLAN.md](../f1-finetune/PLAN.md).*

Terms. A **duck** is a simulated MicroDuck robot. **N** is the number of ducks on the box. One **step** is one
controller action, 0.2 s. **Zero-shot** means the policy is used as it is, with no training at the new team size.
**Task success** is the **80% rule**: at least 80% of the box inside the target, box angle within 15 degrees of the
target's, every duck standing, held 1 s. **Cooperative success** is a task success where every duck did at least 1/(2N)
of the pushing by contact impulse (the push force summed over time): 25% at N = 2, about 17% at N = 3, 12.5% at N = 4,
10% at N = 5. At N = 1 the two are the same thing. The **held-still test** replaces one duck's commands with "stand
still" for the whole episode. **Turn needed** is the clockwise rotation that points the box's pushing face at the target
centre (`copush.angles.turn_needed_deg`); a **big turn** needs more than +45 degrees. The **check set** and the **clean**
and **L2** test sets are 200 fixed starts each per N; L2 shifts and rotates each duck off its spot.

## The policy, and why this one

**n1 seed 1**, the Stage 2 no-partner policy (`runs/stage2-nopartner-n1/s1/best.zip`, step 1,201,408, sha256
`dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e`, `d2-push-nopartner-n1-s1` on the policy release).
Each duck sees only itself, the box and the target, with its last 4 views, so it runs at any N unchanged.

Why not n2: the brief said to start from n2's best pick only if n2 passed. n2 did not pass its rule
([n2 summary](../../../stage2-nopartner/n2-turning/SUMMARY.md)), so the starting policy is the one n2 started from.

## What is run (evaluation only, nothing is trained)

For each N from 1 to 5, with `experiments/stage3-scaling/configs/n{N}.yaml` plus
`controller: {mode: decentral, include_partner: false}` and `obs: {history_steps: 4}`:

1. All ducks active on the check set, the clean test set and the L2 test set: 600 episodes per N.
2. The held-still test for each duck in turn on the check set: 200 x N episodes per N. (Check set only, as the n1 and
   n2 solo tests were. At N = 1 it is one run with the only duck held still, a sanity check that should score 0.)
3. Per-step push log on big turns for N = 2 to 5: the first 30 starts by id with a turn needed above +45 degrees in the
   clean test set and the first 30 in the L2 test set, replayed with `env.push_log` on. Chosen by start id, not by
   outcome. Each replay must match the cached episode; mismatches are counted and reported.

4. Stand-still use when the box overshoots, from the same replays (added 2026-12-31, before any run). The
   **stand-still action** is the controller's "stop walking" choice (`env.stand_still`: a forward command under 0.02
   becomes stand still). A replayed big-turn episode **overshoots** if the box's angle to the target's angle comes
   within 15 degrees and then leaves that band on the far side (the box has turned past the target's angle). In those
   episodes, count the steps in which each duck uses the stand-still action, over the whole episode and from the
   overshoot step on, per duck position (outer end to inner end) and per N. Reported next to the push-by-position
   numbers, with the number of overshoot episodes; the same counts for big-turn episodes that do not overshoot are
   given for comparison.

Nothing is trained, so there are no training steps to report in z1. Where steps appear (the starting policy's
1,201,408), they are duck steps; at N = 2 that is 600,704 simulator steps.

Total 6,000 evaluation episodes plus 240 replays. Evaluation workers: as many as the memory guard gives, up to 8.

## How the result is described (labels fixed now; descriptive, not a pass/fail test)

Scored on the clean and L2 test sets pooled (400 starts) per N, all ducks active, cooperative success with its 95%
interval. The reference is this policy's own rate on the Stage 3 N = 2 sets, measured in this run.

- **Transfers zero-shot at N:** the lower end of the interval is above half of the N = 2 rate.
- **Does not transfer at N:** the upper end of the interval is below 10%.
- **Partial:** anything else.

These three words are labels for describing the result. z1 has no pass or fail and decides nothing.

The f1 fine-tune run happens at N = 3 whatever this run finds; this run's result does not change f1's plan.

## What is reported

Per N, on each set: cooperative success (headline), task success, the centre rule, falls, timeouts, box tipped or lost,
steps to success, 95% intervals; each split by turn needed in the four bins (below -15, -15 to +15, +15 to +45, above
+45). Each held-still test's task success. From the push logs: each duck's share of the contact force in steps where
the box rotates at least 10 degrees per second, by position from the outer end of the turn to the inner end, with 95%
intervals over episodes. Starts per bin are small in places (7 to 11 starts below -15 per set); those cells are
reported with their counts and not interpreted.

Figures (`scripts/viz/z1_zeroshot.py`, from the per-episode results): success against N; cooperative success by turn
needed per N; push share by position during big turns per N; how big-turn failures end per N.

GIFs, chosen by this rule: per N, from the clean test set, the big-turn cooperative success of median length (lower
middle, ties to the lowest start id); if there is none at that N, the big-turn failure with the most of the box inside
the target at the end. Plus one straight push (turn needed within 15 degrees) at N = 3: the cooperative success of
median length, or the failure with the most box inside if none.

## Known limits, stated now

- One policy, one seed of Stage 2. The other two n1 seeds are not evaluated here.
- N = 1 and N = 3 to 5 are tasks this policy never trained on (different box length, mass and step limit). A low score
  says the policy does not carry over as is, not that per-duck control cannot do the task.
- The cooperative threshold gets easier per duck as N grows (1/(2N)), so cooperative success is not the same bar at
  every N. Task success is reported next to it for that reason.
