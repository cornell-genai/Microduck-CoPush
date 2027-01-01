# f1 summary: stopped early, no measurable gain in success at 3 ducks on the 0.90 kg box

*Run on 2027-01-01 on one RunPod `cpu5c` pod (16 virtual processors; a pod is a rented machine). Plan:
[PLAN.md](PLAN.md). The check-set numbers are from [results/check_curve.md](results/check_curve.md), made by
`scripts/rl/f1_check_curve.py` from the cached evaluations in `runs/stage3-scaling/f1/evals/`; the test-set and
held-still numbers for the untrained policy are from the same folder, and timing and cost from the run's logs and
pod record. Step counts such as "1M" and "2M" are nominal: the checkpoints are at 995,328 and 1,996,800 duck steps.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks; **PPO** is proximal policy
optimization, the training method; a **fine-tune** continues training the 2-duck policy (n1 seed 1) at N = 3; a
**specialist** is the same start trained longer at N = 3 only; **cooperative success** is a task success (80% of the
box in the target, angle within 15 degrees, all ducks standing, held 1 s) in which every duck did at least 1/6 of the
pushing; the **check set** is 200 fixed starts used to pick checkpoints; a **duck step** is one duck's action, and 3
duck steps are 1 simulator step at N = 3; the **clean** and **L2** test sets are the two fixed 200-start test sets
(clean puts every duck exactly on its spot; L2 shifts and rotates each duck off its spot); the **z1 rerun** is the earlier evaluation of the untrained 2-duck policy at N = 3 on
this box.

## Answer

**f1 was stopped by the project lead before it finished, and its decision rule is not scored.** What ran: the three
fine-tune seeds (1M duck steps, 333k simulator steps each) and one of three specialist seeds (2M duck steps, 667k
simulator steps). No trained checkpoint was evaluated on a test set (only the untrained policy was). On the check
set no run is measurably above the untrained policy when its seeds are pooled:

| run | cooperative success on the check set (of 200), by checkpoint |
|---|---|
| untrained at N = 3 (n1 seed 1) | 10 |
| fine-tune seed 1 (50k, 100k, 200k, 400k, 600k, 800k, 1M duck steps) | 10, 11, 11, 10, 10, 15, 9 |
| fine-tune seed 2 | 16, 11, 8, 11, 8, 11, 21 |
| fine-tune seed 3 | 7, 12, 7, 6, 5, 12, 8 |
| specialist seed 4 (every 200k to 2M duck steps) | 8, 12, 13, 8, 7, 9, 8, 5, 4, 20 |

Pooled over the three fine-tune seeds: 33 of 600 (5.5%) at 50k, 26 of 600 (4.3%) at 200k, 38 of 600 (6.3%) at 1M;
the untrained policy is 10 of 200 (5.0%). The best single reading is 21 of 200 (10.5%, 95% interval 7.0 to 15.5).

**Whether the rule would have held is not known, and either way it would have meant nothing.** The rule in the plan
compares the fine-tune with the specialist on the two test sets pooled (cooperative success, three seeds averaged per
start, fine-tune at most 5.0 points below). Nothing like that was run. On the check set, with one specialist seed
instead of three, the fine-tune picked by the plan's rule is 6.5% against the specialist's 10.0% (paired difference
-3.5 points, 95% interval -7.4 to 0.4); with the plain 200k checkpoints it is -5.7 points (-9.3 to -2.0), which
would fail. The plan also says a pass is empty if the specialist is below 20%, and it is: averaged over its ten
checkpoints the specialist is at 4.7%, and 10.0% at its best. So this run is not evidence for or against per-duck
control scaling.

**The task, not the transfer, looks like the problem, but this run cannot prove it.** In 29 of the 32 check-set
evaluations the most common ending is the box tipping forward past 30 degrees (74 to 120 of 200 per checkpoint; 107
for the untrained policy); in the other three (fine-tune seed 2 at 800k and 1M, seed 3 at 1M) timeouts are slightly
more common. Training for 2M duck steps at N = 3 only does not reach 20% either. Both arms start from the same
2-duck policy, so nothing here separates "the task is too hard" from "this is a bad start", and the specialist is
one seed. Why the box tips: [../../box-design/TIPPING.md](../../box-design/TIPPING.md).

## What went wrong or looked off

1. **No measurable gain in success, though behaviour did change.** Pooled over the three fine-tune seeds at 1M,
   cooperative success is +1.3 points over the untrained policy (95% interval -1.6 to 4.2): no measurable
   difference. Two single readings are above the untrained policy on paired starts: fine-tune seed 2 at 1M (21
   cooperative and 27 task successes against 10 and 15; cooperative +5.5 points, 1.1 to 9.9) and the specialist at
   2M (20; +5.0 points, 0.4 to 9.6). Each is the last checkpoint of one seed, read on the set that picks
   checkpoints, so at most a hint. The box does tip less by the end: by 16.5 points for seed 2 (-24.6 to -8.4),
   16.0 for seed 3 (-23.8 to -8.2) and 10.0 for the specialist (-18.6 to -1.4).
2. **Box tipped is the main ending in 29 of 32 evaluations**: 37% to 60% of the 200 check starts at every checkpoint
   of every seed. Fine-tune seeds 2 and 3 end with fewer tips (74 and 75) and more timeouts (76 and 88); for seed 3
   that came with no more successes (8 cooperative), for seed 2 with the 21 above.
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
