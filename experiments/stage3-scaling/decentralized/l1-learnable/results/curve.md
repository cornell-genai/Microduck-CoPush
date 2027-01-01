# l1 on the N = 3 check set, per checkpoint: box `a` (14 cm deep)

Written by `scripts/rl/run_l1_learnable.py --stage report` on 2027-01-01 from the evaluations in `runs/stage3-scaling/l1-a/evals/`. Task: 3 ducks, box 0.48 x 0.14 x 0.09 m, centre of mass +0 mm from the middle, 0.9 kg, ducks start 0.115 m behind the box centre, 444-step limit. Training config: `experiments/stage3-scaling/decentralized/l1-learnable/config-a.yaml`; evaluation on `experiments/stage3-scaling/configs/variants/n3-a.yaml` with `experiments/test_sets/variants/stage3_n3a_checks.json` (200 starts, all ducks active, clean starts). The policy is the N = 3 specialist of f1: n1 seed 1 (`runs/stage2-nopartner-n1/s1/best.zip`) trained on at N = 3 with the same reward as n1, no reward for how the push is split.

**Steps.** A duck step is one duck's action; at N = 3, 3 duck steps are 1 simulator step. Steps are steps added at N = 3. One PPO (proximal policy optimization) update is 6,144 duck steps, and each checkpoint is saved at the last update at or before the plan's step.

Counts are episodes of the evaluation with the rate and its 95% Wilson interval. Cooperative success: task success under the 80% rule with every duck at least 1/(2N) of the contact impulse. Tipped: the episode ended `box_tipped`. Propped: tilt at least 15 degrees for at least 10 consecutive steps (2 s). Falls: any duck counted as fallen. These are check-set numbers; no test set was run.

**Read first:**

- 2 different machines or library versions trained or evaluated: the same policy gives different episodes on different machines.

## The rule (fixed before the run, scored as written)

The N = 3 task with the chosen box is learnable if BOTH specialist seeds reach at least 30% cooperative success (60 of 200; task success under the 80% rule with each duck at least 1/(2N) of the contact impulse) on the N = 3 check set at their best checkpoint within 1M duck steps, AND the tip-over rate at that checkpoint is under 10%.

Tip-over rate: the share of the check episodes with `tipped_or_propped` true: the episode ended `box_tipped`, or the box tilt was at least 15 degrees for at least 10 consecutive control steps (2 s). Best checkpoint: the most cooperative successes; ties go to the earliest.

**PASS: learnable by the rule. seed 1: best checkpoint 1,000,000 duck steps (331,776 simulator steps), cooperative 65/200 (32.5%, at least 30%), tip-over 0/200 (0.0%, under 10%), box_tipped 0/200; seed 2: best checkpoint 800,000 duck steps (266,240 simulator steps), cooperative 63/200 (31.5%, at least 30%), tip-over 0/200 (0.0%, under 10%), box_tipped 0/200.**

| seed | scored | best checkpoint: duck steps (simulator steps) | cooperative success | at least 30% | tipped or propped | under 10% | box tipped | seed passes |
|---|---|---|---|---|---|---|---|---|
| 1 | yes | 1,000,000 (331,776) | 65/200 (32.5%, 26.4 to 39.3) | yes | 0/200 (0.0%, 0.0 to 1.9) | yes | 0/200 (0.0%, 0.0 to 1.9) | yes |
| 2 | yes | 800,000 (266,240) | 63/200 (31.5%, 25.5 to 38.2) | yes | 0/200 (0.0%, 0.0 to 1.9) | yes | 0/200 (0.0%, 0.0 to 1.9) | yes |

Overall: **pass**.

## Every checkpoint

| seed | duck steps (real step) | simulator steps | cooperative success | task success | tipped | propped | tipped or propped | falls | timeouts | mean final overlap |
|---|---|---|---|---|---|---|---|---|---|---|
| start policy (no training) | 0 (0) | 0 | 44/200 (22.0%, 16.8 to 28.2) | 56/200 (28.0%, 22.2 to 34.6) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 78/200 (39.0%, 32.5 to 45.9) | 64/200 (32.0%, 25.9 to 38.8) | 42.2% |
| 1 | 200,000 (196,608) | 65,536 | 54/200 (27.0%, 21.3 to 33.5) | 58/200 (29.0%, 23.2 to 35.6) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 87/200 (43.5%, 36.8 to 50.4) | 55/200 (27.5%, 21.8 to 34.1) | 40.5% |
| 1 | 400,000 (399,360) | 133,120 | 53/200 (26.5%, 20.9 to 33.0) | 62/200 (31.0%, 25.0 to 37.7) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 88/200 (44.0%, 37.3 to 50.9) | 50/200 (25.0%, 19.5 to 31.4) | 42.0% |
| 1 | 600,000 (595,968) | 198,656 | 48/200 (24.0%, 18.6 to 30.4) | 53/200 (26.5%, 20.9 to 33.0) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 83/200 (41.5%, 34.9 to 48.4) | 64/200 (32.0%, 25.9 to 38.8) | 46.4% |
| 1 | 800,000 (798,720) | 266,240 | 49/200 (24.5%, 19.1 to 30.9) | 53/200 (26.5%, 20.9 to 33.0) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 93/200 (46.5%, 39.7 to 53.4) | 54/200 (27.0%, 21.3 to 33.5) | 46.7% |
| 1 | 1,000,000 (995,328) | 331,776 | 65/200 (32.5%, 26.4 to 39.3) | 71/200 (35.5%, 29.2 to 42.3) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 63/200 (31.5%, 25.5 to 38.2) | 66/200 (33.0%, 26.9 to 39.8) | 53.7% |
| 2 | 200,000 (196,608) | 65,536 | 51/200 (25.5%, 20.0 to 32.0) | 58/200 (29.0%, 23.2 to 35.6) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 77/200 (38.5%, 32.0 to 45.4) | 64/200 (32.0%, 25.9 to 38.8) | 40.4% |
| 2 | 400,000 (399,360) | 133,120 | 42/200 (21.0%, 15.9 to 27.2) | 52/200 (26.0%, 20.4 to 32.5) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 78/200 (39.0%, 32.5 to 45.9) | 70/200 (35.0%, 28.7 to 41.8) | 45.5% |
| 2 | 600,000 (595,968) | 198,656 | 56/200 (28.0%, 22.2 to 34.6) | 62/200 (31.0%, 25.0 to 37.7) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 61/200 (30.5%, 24.5 to 37.2) | 76/200 (38.0%, 31.6 to 44.9) | 47.8% |
| 2 | 800,000 (798,720) | 266,240 | 63/200 (31.5%, 25.5 to 38.2) | 69/200 (34.5%, 28.3 to 41.3) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 64/200 (32.0%, 25.9 to 38.8) | 67/200 (33.5%, 27.3 to 40.3) | 52.2% |
| 2 | 1,000,000 (995,328) | 331,776 | 49/200 (24.5%, 19.1 to 30.9) | 58/200 (29.0%, 23.2 to 35.6) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 74/200 (37.0%, 30.6 to 43.9) | 68/200 (34.0%, 27.8 to 40.8) | 48.1% |

## Training time

- seed 1: 995,328 duck steps (331,776 simulator steps) trained in 48.7 min (340.4 duck steps/s, 113.5 simulator steps/s). Last projection (first evaluated checkpoint): 274 s per 100k duck steps, this process 0.94 h, about $0.52 at $0.56 per hour.
- seed 2: 995,328 duck steps (331,776 simulator steps) trained in 36.0 min (460.8 duck steps/s, 153.6 simulator steps/s). Last projection (first evaluated checkpoint): 218 s per 100k duck steps, this process 0.80 h, about $0.45 at $0.56 per hour.

Machines: x86_64 Linux-6.8.0-147-generic-x86_64-with-glibc2.39, Python 3.12.4, MuJoCo 3.10.0, stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128; x86_64 Linux-6.8.0-138-generic-x86_64-with-glibc2.39, Python 3.12.4, MuJoCo 3.10.0, stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1+cu128.
