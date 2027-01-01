# l1 summary: tipping is fixed, but training is flat; the rule passes only at each seed's best of five noisy checkpoints

*Run on 2027-01-01 on two RunPod `cpu5c` pods (16 virtual processors each; a pod is a rented machine), one seed per
pod. Plan and rule: [PLAN.md](PLAN.md). The l1 numbers are from [results/curve.md](results/curve.md) and
[results/episodes.json](results/episodes.json) (2,200 episodes: the start policy and 5 checkpoints of each seed, 200
check starts each), made by `scripts/rl/run_l1_learnable.py --stage report`; numbers for the 10 cm box and for 2
ducks are from the tipping runs ([../../box-design/TIPPING.md](../../box-design/TIPPING.md)). Words are explained in
the plan; a Wilson interval is the usual 95% interval for a rate. Check set only; no test set exists for this box.*

## Answer

**This is not a clean pass.** Three things are true:

- **Tipping is fixed.** Tipped or propped is 0 of 200 in every evaluation on the 14 cm deep box.
- **The 2-duck policy with no training at N = 3 now gets 44 of 200 (22.0%)** on this box, against 10 of 200 on the
  10 cm box.
- **Training is flat around 25 to 30%.** The ten trained checkpoints run from 42 to 65 of 200 with no steady climb.

**The rule's verdict, as written, is "pass"**, and it is reported as that. But it passed only because the rule
scores each seed's best of five noisy checkpoints:

| seed | best checkpoint | cooperative success | needed | tipped or propped | needed |
|---|---|---|---|---|---|
| 1 | 1M duck steps (331,776 simulator steps) | 65 of 200 (32.5%, 95% interval 26.4 to 39.3) | 60 | 0 of 200 | under 20 |
| 2 | 800k duck steps (266,240 simulator steps) | 63 of 200 (31.5%, 25.5 to 38.2) | 60 | 0 of 200 | under 20 |

**Why the pass says little:**

1. **The seeds clear the line by 5 and 3 episodes of 200, at one checkpoint each, and no other checkpoint of either
   seed reaches 60** (the next best are 54 and 56). Seed 2 fell back to 49 at its last checkpoint. The intervals of
   both best readings reach well below 30%.
2. **The best checkpoint is picked on the same 200 starts it is scored on** (the plan said so beforehand). Picking
   the highest of five noisy readings reads high. A fairer size of the gain: the two seeds at their last checkpoint
   average 28.5%, which is 6.5 points above the start policy on paired starts (95% interval 0.9 to 12.1; seed 2 alone
   is +2.5, -4.1 to 9.1); all ten trained checkpoints together average 26.5%, 4.5 points above (-0.2 to 9.2), which
   is no measurable difference.
3. **The start policy already had 44 of 200 (22.0%) with no training at N = 3.** Most of the distance from f1's 5%
   to here comes from the box shape, not from training.
4. **The curves do not climb.** Seed 1 is flat or falling through 800k (49) and jumps only at 1M; seed 2 peaks at
   800k and drops back to 49 at 1M. Readings move between 42 and 65.
5. **The same 200 starts were used three times:** to choose the box shape, to pick each seed's checkpoint and to
   score it.

What is solid: **the tipping is gone.** Tipped or propped is 0 of 200 in all 11 evaluations (2,200 episodes); the
largest peak tilt at the two best checkpoints is 3.4 degrees and the largest anywhere is 10.8 degrees (under the 15
degrees that counts as propped). On the 10 cm deep box the same start policy tipped or
propped the box in 135 of 200.

## The learning curve

Cooperative successes of 200 on the check set (tipped or propped is 0 everywhere):

| duck steps (simulator steps) | seed 1 | seed 2 | seed 1 falls | seed 2 falls |
|---|---|---|---|---|
| 0, the start policy | 44 | 44 | 78 | 78 |
| 200k (65,536) | 54 | 51 | 87 | 77 |
| 400k (133,120) | 53 | 42 | 88 | 78 |
| 600k (198,656) | 48 | 56 | 83 | 61 |
| 800k (266,240) | 49 | **63** | 93 | 64 |
| 1M (331,776) | **65** | 49 | 63 | 74 |

Step counts are the plan's; the real checkpoints are at 196,608, 399,360, 595,968, 798,720 and 995,328 duck steps.
Paired against the start policy on the same starts, only the two best readings are above it with an interval that
excludes 0: seed 1 at 1M by 10.5 points (3.9 to 17.1) and seed 2 at 800k by 9.5 points (1.8 to 17.2). The other
eight are not. That is 2 of 10 comparisons with no correction for making ten of them, and the start policy was
evaluated on seed 1's pod only, so seed 2's comparison crosses two machines.

![Learning curve, both seeds](figures/l1_learnable.png)

*Caption: [figures/captions.md](figures/captions.md). Policy: the N = 3 specialist from n1 seed 1, seeds 1 and 2,
both drawn. Set: the shape A check set, 200 starts per point. Bars: 95% Wilson intervals.*

## What is still wrong on this box

- **Falls.** A duck falls in 61 to 93 of 200 episodes (30% to 47%) at every trained checkpoint (78 for the start
  policy; 63 and 64 at the two best checkpoints; 38% over all ten). On the 10 cm box the start policy had 34 falls, but most of its episodes ended
  tipped first.
- **Turns.** At the best checkpoints almost all successes are on small turns. By turn needed (below -15, -15 to +15,
  +15 to +45, above +45 degrees; 10, 69, 58 and 63 starts): the start policy gets 1, 37, 6 and 0; seed 1 at 1M gets
  2, 41, 21 and 1; seed 2 at 800k gets 9, 42, 12 and 0. **Above +45 degrees (63 starts, a third of the set), the two
  best checkpoints together have 1 success in 126 episodes.**
- **Timeouts** are a third of episodes (66 and 67 of 200 at the best checkpoints) at a 444-step limit.
- Push split: at the best checkpoints 6 task successes of 71 and 6 of 69 are not cooperative (one duck under 1/6 of
  the push); 12 of 56 for the start policy.

## Run conditions

- Start policy `runs/stage2-nopartner-n1/s1/best.zip` (n1 seed 1), same reward as n1, no reward for how the push is
  split. Box 0.48 x 0.14 x 0.09 m, 0.90 kg, ducks 4.5 cm behind the rear face, 444 steps, target 0.60 x 0.20 m.
  Config: [config-a.yaml](config-a.yaml).
- 995,328 duck steps (331,776 simulator steps) per seed: seed 1 trained in 48.7 minutes, seed 2 in 36.0 minutes,
  plus five 200-start evaluations each. The first 98,304 duck steps took 260 s on seed 1's pod (264 s per 100k); the projection (under
  1 hour and about $0.50 per seed) was far under the 6-hour limit.
- The two pods report different kernel versions (same library versions), so the two seeds are not strictly one
  machine.
- Cost: the pods ran 2.06 and 1.90 hours at $0.56 per hour, $2.22. About $1 of that was idle time after the runs
  had finished, before the pods were deleted (the coordinator's delay).
- Not run: test sets (none exist for this box), the one-duck-held-still test, clips of the trained policies, a third
  seed. Checkpoints and logs: `runs/stage3-scaling/l1-a/` (git-ignored).

## What it means

The deeper box removes the tipping, and the 2-duck policy on it starts at 22% with 3 ducks. Training for 1M duck
steps did not clearly move it: the honest reading is "flat around 25 to 30%", with the pass coming from the best of
five noisy readings per seed. This is not evidence that 3 ducks can be trained to anything like the 2-duck level
(136 of 200, 68%, for the same policy on the 2-duck check set): big turns are unsolved and ducks fall in 30% to 47%
of episodes. Tipping is also not shown to be the only reason the earlier run (f1) did not learn, since training is
flat on the box that does not tip. What limits it is examined in the diagnosis section below.
