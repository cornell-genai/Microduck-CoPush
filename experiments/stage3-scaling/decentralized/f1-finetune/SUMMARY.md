# f1 summary: stopped early, nothing learned at 3 ducks on the 0.90 kg box

*Run on 2027-01-01 on one RunPod `cpu5c` pod (16 vCPUs; a pod is a rented machine). Plan: [PLAN.md](PLAN.md). Every
number is from [results/check_curve.md](results/check_curve.md), made by `scripts/rl/f1_check_curve.py` from the
cached checkpoint evaluations in `runs/stage3-scaling/f1/evals/`.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks; **PPO** is proximal policy
optimization, the training method; a **fine-tune** continues training the 2-duck policy (n1 seed 1) at N = 3; a
**specialist** is the same start trained longer at N = 3 only; **cooperative success** is a task success (80% of the
box in the target, angle within 15 degrees, all ducks standing, held 1 s) in which every duck did at least 1/6 of the
pushing; the **check set** is 200 fixed starts used to pick checkpoints; a **duck step** is one duck's action, and 3
duck steps are 1 simulator step at N = 3.

## Answer

**f1 was stopped by the project lead before it finished, and its decision rule is not scored.** What ran: the three
fine-tune seeds (1M duck steps, 333k simulator steps each) and one of three specialist seeds (2M duck steps, 667k
simulator steps). No test set was evaluated. On the check set every run stays near the untrained policy's level:

| run | cooperative success on the check set (of 200), by checkpoint |
|---|---|
| untrained at N = 3 (n1 seed 1) | 10 |
| fine-tune seed 1 (50k, 100k, 200k, 400k, 600k, 800k, 1M duck steps) | 10, 11, 11, 10, 10, 15, 9 |
| fine-tune seed 2 | 16, 11, 8, 11, 8, 11, 21 |
| fine-tune seed 3 | 7, 12, 7, 6, 5, 12, 8 |
| specialist seed 4 (every 200k to 2M duck steps) | 8, 12, 13, 8, 7, 9, 8, 5, 4, 20 |

Pooled over the three fine-tune seeds: 33 of 600 (5.5%) at 50k, 26 of 600 (4.3%) at 200k, 38 of 600 (6.3%) at 1M;
the untrained policy is 10 of 200 (5.0%). The best single reading is 21 of 200 (10.5%, 95% interval 7.0 to 15.5).

**Had the run finished, the rule ("the 200k fine-tune is within 5 points of the specialist") would very likely have
held, and it would have meant nothing**: both arms sit near 5%, so the fine-tune matches a specialist that did not
learn the task either. This is not evidence that per-duck control scales.

**The task, not the transfer, looks like the problem.** In every evaluation the most common ending is the box tipping
forward past 30 degrees (74 to 120 of 200 per checkpoint; 107 for the untrained policy). A policy trained from the
same start for 2M duck steps at N = 3 only does no better, so the limit is not how much the 2-duck policy carries
over. Why the box tips: [../../box-design/TIPPING.md](../../box-design/TIPPING.md).

## What went wrong or looked off

1. **Nothing learned.** See the table. The two readings above the rest (21 for fine-tune seed 2 at 1M, 20 for the
   specialist at 2M) are each the last checkpoint of their run, with the box tipping somewhat less often there (74
   and 87 of 200). Whether more training would have continued that is not known; at most it is a hint.
2. **Box tipped is the main ending throughout**: 37% to 60% of the 200 check starts at every checkpoint of every
   seed. Fine-tune seeds 2 and 3 end with fewer tips (74 and 75) and more timeouts (76 and 88), not more successes.
3. **A mistake in running it (the coordinator's).** The command meant to stop the run once specialist seed 4 finished
   killed it at about 1.92M duck steps instead. Seed 4's last leg was rerun from its saved 1.8M checkpoint, the same
   resume the run does between every leg, so its 2M checkpoint exists, but that leg's training was done twice and
   the first attempt thrown away.
4. **Not run:** specialist seeds 5 and 6, checkpoint picking, all test-set evaluation, the held-still runs for the
   trained policies, push share by position, the corrected overshoot measure, the figures and the GIFs. The plan's
   report items are therefore missing, on purpose: the lead stopped the run once it was clear nothing was learning.
5. **The untrained policy's numbers in this run** (check set 10 cooperative and 15 task successes of 200; clean test
   set 10 and 13; L2 test set 10 and 21; one duck held still 38, 97 and 106 task successes of 200) match the z1
   rerun exactly, as they should: same policy, same sets, same pod type.

## Run conditions

- Start policy: `runs/stage2-nopartner-n1/s1/best.zip` (n1 seed 1). Same reward as n1, no reward for how the push is
  split. Box 0.90 kg, 0.48 m long, step limit 365. Config: [config.yaml](config.yaml).
- Speed: 330 s per 100,000 duck steps at the start (101 simulator steps per second); seed 4 trained 2M duck steps in
  103 minutes.
- Cost: the pod ran 5.83 hours at $0.56 per hour, about $3.26.
- Checkpoints and logs: `runs/stage3-scaling/f1/` (git-ignored), seeds `s1` to `s4`.

## Next step

Decided by the project lead on 2027-01-01: confirm the tipping cause, try box-shape fixes at N = 3 and check that
the N = 3 task is learnable before any full f1 ([../l1-learnable/](../l1-learnable/)).
