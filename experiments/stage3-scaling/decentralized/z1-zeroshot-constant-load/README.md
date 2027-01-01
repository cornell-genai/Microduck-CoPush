# z1 rerun: the 2-duck policy on 1 to 5 ducks, on the new (constant-load) boxes

**Short answer: still no.** With no extra training, the policy trained for 2 ducks reaches 5.0% cooperative success
with 3 ducks, 2.0% with 4 and 0.0% with 5 (400 test starts each), against 67.8% with 2. On the old boxes it was 0 at
all three (not a paired comparison: the mass and the step limit changed together and the sets differ a little). The most common ending is now the box tipping over. Full tables and caveats: [SUMMARY.md](SUMMARY.md). The
plan written before the run: [PLAN.md](PLAN.md). The first run, on the old boxes: [../z1-zeroshot/](../z1-zeroshot/README.md).

![Success against team size](figures/success_vs_team_size.png)

*Cooperative success (blue) and task success (orange) of n1 seed 1 at each team size on the constant-load boxes, clean
and L2 test sets pooled, 400 starts per N, 95% Wilson intervals. Small triangles are the clean and L2 sets on their own.
One policy, one seed, no training at any N.*

## Words used

**N** is the number of ducks (simulated MicroDuck robots) on the box. **n1 seed 1** is the Stage 2 per-duck policy
trained for 2 ducks; **zero-shot** means using it at another team size with no training there. **Task success** (the
80% rule): at least 80% of the box ends in the target, angle within 15 degrees, every duck standing, held 1 s.
**Cooperative success:** a task success in which every duck did at least 1/(2N) of the pushing. The **clean** and
**L2** test sets are 200 fixed starts each; clean puts every duck exactly on its spot, L2 shifts and rotates each duck
a little. **Turn needed:** the clockwise rotation that points the box's pushing face at the target centre. **f1** is
the training run at 3 ducks that follows this one.

## What changed from the first z1

The box for 3, 4 and 5 ducks is lighter (0.30 kg per duck: 0.90, 1.20, 1.50 kg instead of 1.20, 1.80, 2.70 kg) and the
step limit now allows time to turn the box (365, 403, 617 steps instead of 117, 135, 198). One duck and two ducks are
the same tasks as before and gave the same episodes.

## Key numbers

| ducks (N) | cooperative success (of 400) | 95% interval | task success | box tipped | falls | on the old box |
|---|---|---|---|---|---|---|
| 1 | 60 (15.0%) | 11.8 to 18.8 | 60 | 0 | 0 | same task |
| 2 | 271 (67.8%) | 63.0 to 72.1 | 271 | 0 | 16 | same task |
| 3 | 20 (5.0%) | 3.3 to 7.6 | 34 | 214 | 68 | 0 |
| 4 | 8 (2.0%) | 1.0 to 3.9 | 22 | 236 | 78 | 0 |
| 5 | 0 (0.0%) | 0.0 to 1.0 | 8 | 225 | 108 | 0 |

Two things to know before using these numbers:

- **The box tips over** (tilts more than 30 degrees, which ends the episode) in 54%, 59% and 56% of the episodes at
  N = 3, 4 and 5. A look at why: [../../box-design/TIPPING.md](../../box-design/TIPPING.md).
- **With one duck held still, the 3-duck team does better**, not worse: 38, 97 and 106 task successes of 200 on the
  check set, against 15 with all three ducks pushing.

## The figures

![Cooperative success by turn needed](figures/success_by_turn_needed.png)

*Cooperative success by turn needed, per team size (n1 seed 1, constant-load boxes, clean and L2 pooled, 95% intervals;
the leftmost bin has only 14 to 16 starts). Most of the success at N = 3 and 4 is on straight pushes (16 of 20 and 6 of 8 cooperative successes).*

![How big-turn episodes end](figures/big_turn_endings.png)

*How the big-turn episodes end (turn needed above +45 degrees, clean and L2 pooled, 109 to 122 episodes per N; counts
on the bars, so no error bars). "Other" is the box tipping over.*

![Push share by position](figures/push_share_by_position.png)

*Share of the pushing force by where the duck stands during fast turning (60 replayed big-turn episodes per N, mean and
95% interval). Only 24 episodes at N = 3, 1 at N = 4 and none at N = 5 have any fast turning, so read N = 3 with care
and ignore N = 4.*

Two more figures are in [figures/](figures/): `stand_still_on_overshoot.png` (uses the first z1's overshoot label,
which is under review) and `overshoot_measures.png` (the corrected measures; counts in
[results/overshoot_recount.md](results/overshoot_recount.md)).

## Clips

[gifs/](gifs/), chosen by the rule in the plan before looking: one big-turn success at N = 1 and N = 2, one straight
push success and one big-turn failure at N = 3, one big-turn failure at N = 4 and at N = 5.

## Reproduce

```
scripts/rl.sh scripts/rl/run_z1_zeroshot.py --tag constant-load --workers 14     # on a 16 vCPU Linux pod, about 65 minutes
/usr/bin/python3 scripts/rl/z1_progress.py constant-load
scripts/rl.sh scripts/viz/z1_zeroshot.py experiments/stage3-scaling/decentralized/z1-zeroshot-constant-load/results experiments/stage3-scaling/decentralized/z1-zeroshot-constant-load/figures
```
