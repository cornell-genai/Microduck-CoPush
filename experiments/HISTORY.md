# History: older results

This file keeps the older result tables that used to be in the README, unchanged, so the README can stay short. The project trains a controller with reinforcement learning (RL, learning by trial and error from a score called the reward), using PPO (Proximal Policy Optimization, a standard RL algorithm). The "light box" is the original 0.15 kg box with a 100-step limit, which one duck can push alone; the "heavy box" is 0.60 kg with a 130-step limit and has been the official task since 2026-11-27. "Task success" means the box ends in the target, whoever pushed it, and it was the only metric until 2026-11-25. "Cooperative success" is task success AND each duck did at least 25% of the pushing (measured by contact impulse, the contact force on the box integrated over time), and it has been the headline since 2026-11-25. "D1" means each duck runs the same network on its own view only, "D2" adds the partner's position and heading, and a "95% interval" is the range that the true rate falls inside 95% of the time. Each section below says which box and which metric it used; older tables use task success unless they say "cooperative".

## Main result: trained from scratch, 10 seeds each

Box and metric: light box, old task-success metric, from before the cooperative metric existed.

Both start from random weights and train on the same fixed start. A seed is one training run with a
different random start. Each is then tested on 200 random box starts it never trained on (one episode
per start; the intervals are across the 10 seeds).

| setup | test starts won (mean) | 95% interval of the mean | range across the 10 seeds |
|---|---|---|---|
| central, from scratch | **45%** | 40% to 51% | 34% to 55% |
| decentralized (D2), from scratch | **40%** | 33% to 47% | 28% to 56% |

*50-start numbers, superseded: 46% and 40% (ranges 28% to 64% and 28% to 60%).*

**No measurable difference:** central minus decentralized is +5.3 points, with a 95% interval of -3.5 to
+14.0, and the two ranges overlap almost completely. The style differs: decentralized ducks idle more (29%
of steps against 10%) and over-turn the box on the long-turn starts (108 degrees of total turn against 18),
but share the pushing more evenly (1 lazy-duck episode in 2,000, against 35).

![Success on 200 new starts, one dot per training run: central from scratch (10 seeds, mean 45%), D2 from scratch (10 seeds, mean 40%) and D2 distilled (3 seeds, mean 52%). The dots overlap, so no measurable difference between one brain and two.](../docs/media/diagrams/seed_comparison.svg)

Each dot is one training run, tested on 200 random box starts it never trained on. Per-seed table, the
learning curves and all plots: [experiments/d2-from-scratch-comparison/](d2-from-scratch-comparison/README.md).
Old against new for every policy, and which earlier claims held:
[experiments/stage1-reevaluation/](stage1-reevaluation/README.md).

## Earlier result: decentralized ducks that copied the central brain

Box and metric: light box, old task-success metric. A cooperative re-score of D1 and D2 on these same starts is in d1-revisited/NOTES.md (2026-12-07).

Distillation (copying the central brain first, then training further on random starts) was first measured on
50 starts: D2 74%, D1 and central 60% (**50-start, superseded**). On 200 held-out starts:

| controller | success, 200 starts (95% interval) | old, 50 starts (superseded) | long-turn side (box turned > +15 deg) | both ducks pushing | lazy-duck episodes |
|---|---|---|---|---|---|
| central stage 1 (one controller for both ducks) | 58% (51 to 65) | 60% | 5% | 87% of steps | 6 of 200 |
| D1: own view only | 64% (57 to 70) | 60% | 9% | 93% | 0 |
| **D2: own view + partner** | **66%** (60 to 73) | 74% | 15% | 89% | 1 |
| central, same extra training (stage 1b A) | 70% (64 to 76) | 72% | 21% | 93% | 0 |

**Seeing the partner: no measurable difference.** D2 minus D1 is +2.5 points (95% interval -2.2 to +7.2), so
the 74% against 60% was noise. D1 and D2 beat the central stage 1 policy, but they had 1.4M more training
steps, and central with similar extra training (stage 1b A) does as well or better (70%): this says
"decentralized control costs nothing here", not "better". One seed each. We plan to use distillation again at
the end of the project.

[![central (left) vs D2 (right), box turned +32 degrees](../docs/media/decentral_stage1_vs_d2_hard_start.gif)](../docs/media/decentral_stage1_vs_d2_hard_start.mp4)

Box turned +32 degrees: central (left) runs out of time, D2 (right) finishes in 41 steps (one start, for
illustration). Full results: [experiments/decentralized-control/](decentralized-control/README.md).

## Behaviors we're teaching

Box and metric: every row is the light box and the old task-success metric EXCEPT the "Rendezvous, decentralized (D2)" row (light box, cooperative metric) and the "Heavy box" row (heavy box, cooperative metric). This table was the README's status board until 2026-12-07 and is now superseded by [ROADMAP.md](../ROADMAP.md).

One row per track. Each track updates its own row (rules in [AGENTS.md](../AGENTS.md)).

| behavior | status | where |
|---|---|---|
| **Stage 1: random box pose.** Push a box that starts at a random spot and angle. | done: on 200 held-out starts central 58% (51 to 65) and decentralized D2 66% (60 to 73), a difference the data cannot measure (50-start numbers, superseded: 60% and 74%) | [experiments/stage1-random-box-pose/](stage1-random-box-pose/README.md) |
| **Steering.** Turn the box on hard starts, then at wider angles. | stand-still wins 96 to 98.5% on clean starts (200 starts, 2 seeds); the same policies win 94% and 91% with small duck start noise. Further noisy training gives no measurable noisy-set gain; clean success is lower in these runs, mainly seed 2, with no equal-budget clean control to attribute the drop to noise. Keep the originals. | [central steering](steering/README.md), [noise result](steering/README.md#small-duck-start-noise), [ROADMAP.md](../ROADMAP.md#steering-anmol) |
| **Rendezvous.** The ducks start apart and meet at the box. | starting | [ROADMAP.md](../ROADMAP.md#rendezvous-winston) |
| **Decentralized pushing (D2).** Each duck runs the same network, starting from wider and wider random duck placements. | in progress: trained on wider duck start noise (L2: heading up to 30 degrees, spacing up to 8 cm), success on those starts rises from 81-82% to 88% overall and from 67% to 79-83% on the long-turn side, with nothing measurable lost on clean or noisy starts (200 held-out starts, 2 seeds). | [experiments/d2-steering/](d2-steering/README.md) |
| **Rendezvous, decentralized (D2).** Each duck walks from a random start 0.2 to 0.8 m away to its docking spot behind the box, then hands off to the frozen push policy. | done: on 200 held-out starts the whole rendezvous-then-push pipeline reaches **cooperative success** (box in the target and each duck doing at least 25% of the pushing, by contact impulse) 47.0% (40.2 to 53.9) and 46.0% (39.2 to 52.9) of the time (2 seeds) against 36.5% (30.1 to 43.4) for a scripted approach, measurably better (+10.0 points, +4.4 to +15.6). Task success (box in the target, whoever pushed) is 90.0% (85.1 to 93.4) and 85.5% (80.0 to 89.7) against 65.0% (58.2 to 71.3), and docking is 87.0% (81.6 to 91.0) and 75.0% (68.6 to 80.5) against 48.0% (41.2 to 54.9), both measurably better. **Known issue:** the box (0.15 kg) is light enough for one duck to push alone, so the task does not force cooperation, and the frozen push policy learned a pusher/steadier role split: one duck pushes, the other steadies the box and often does not push at all. The heavy box (next row) fixes this for the push policy. Official policy: `runs/d2-rendezvous-r6-dock-payout/s1/model.zip`. <br><img src="d2-rendezvous/r6-dock-payout/gifs/success_both_ducks_push_start021.gif" width="420" alt="Start 21: scripted rendezvous on the left, learned rendezvous on the right; in both, the two ducks dock and push the box into the target together"><br>Start 21, both ducks pushing (scripted left, learned right; the learned pair shares the pushing 50/50). | [experiments/d2-rendezvous/](d2-rendezvous/r6-dock-payout/SUMMARY.md) |
| **Heavy box: a push task that needs both ducks (D2).** The box is 0.60 kg instead of 0.15 kg, with a 130-step (26 s) push limit. This is the official push task from 2026-11-27 and the default config. | done: the push policy fine-tuned on the heavy box (h1, 3 seeds) reaches **cooperative success** (box in the target and each duck doing at least 25% of the pushing, by contact impulse) 69.0 to 71.0% on 200 held-out clean starts (seed 2: 71.0%, 64.4 to 76.8) and 60.5 to 65.0% with the widest duck start noise (L2), against 24.0% (18.6 to 30.4) and 26.5% (20.9 to 33.0) for the light-box policy run unchanged on this box: measurably better on all four test sets (+36.7 to +46.2 points, seeds averaged, paired). Task success is 61.5 to 71.5% against 31.5 to 35.5%. With one duck forced to stand still, the other alone succeeds at most 8.5% of the time, and in 94.8 to 100% of successes the duck doing less does 40 to 50% of the pushing. **Limits:** h1 is a heavy-box policy and forgot the light box (task success there fell from 97.5% to 24.5 to 56.5%), so it does not replace L2-s2 on the light box; the remaining failures are mostly timeouts (hitting the 130-step limit, 47 to 71 of 200 starts), and in about half of those one duck did under 10% of the pushing; two ducks' open-loop reach in 130 steps is only 16% more than the 90th-percentile distance to the target centre. Policy: `d2-push-heavy-h1-s2` (`runs/d2-heavybox-h1/s2/best.zip`). <br><img src="d2-heavybox/h1-heavy-finetune/gifs/cooperative_success_start001.gif" width="420" alt="Both ducks push the 0.60 kg box into the target together"><br>Heavy box, h1 seed 2: both ducks push (53% and 47% of the pushing). | [experiments/d2-heavybox/](d2-heavybox/h1-heavy-finetune/SUMMARY.md) |
| **Partner sensing by chirps.** Each duck hears a rough direction to its partner now and then, not its exact position. | tested: no measurable effect when the ducks start side by side (63% against 66% with exact info on 200 held-out starts) | [experiments/chirp-partner-sensing/](chirp-partner-sensing/README.md) |

## Progress

Box and metric: all light box, early milestones from 2026-11-11 to 2026-11-15, before any cooperative metric.

Clips play at 2x speed. Click one for the sharper video.

| | |
|---|---|
| [![two ducks pushing](../docs/media/two_duck_push.gif)](../docs/media/two_duck_push.mp4) | [![push_steer squaring](../docs/media/push_steer_squaring.gif)](../docs/media/push_steer_squaring.mp4) |
| **1. Two ducks and a box in the simulator.** A hand-written script pushes the box straight. | **2. The script gets a "stop" rule.** It straightens the box, then holds still. |
| [![PPO run A](../docs/media/ppo_run_a_final.gif)](../docs/media/ppo_run_a_final.mp4) | [![steer overshoot](../docs/media/steer_overshoot.gif)](../docs/media/steer_overshoot.mp4) |
| **3. First RL success.** The target is straight ahead, and the learned controller pushes it in faster than the script. | **4. A target to the side is out of reach.** The ducks can't turn the box in time. |
| [![pivot_push script](../docs/media/overnight_pivot_push_script.gif)](../docs/media/overnight_pivot_push_script.mp4) | [![PPO success](../docs/media/overnight_ppo_success.gif)](../docs/media/overnight_ppo_success.mp4) |
| **5. A pivot script makes it reachable.** One duck waits while the other turns the box, but it's almost a one-duck push. | **6. RL learns the side target.** Both ducks share the push and finish in 32 steps. |
| [![solo push](../docs/media/overnight_solo_push.gif)](../docs/media/overnight_solo_push.mp4) | [![box lost](../docs/media/overnight_box_lost.gif)](../docs/media/overnight_box_lost.mp4) |
| **Bug: one duck quits.** Allowed to stand still, duck B walks away and duck A pushes alone. | **Bug: crooked and lost.** Mid-training, the box reaches the target turned 65 degrees, then both ducks leave. |
| [![pivot_push vs stage 1](../docs/media/stage1_pivot_push_vs_ppo_hard_start.gif)](../docs/media/stage1_pivot_push_vs_ppo_hard_start.mp4) | |
| **7. Stage 1: random box starts.** On a hard start, the script (left) fails and the learned controller (right) succeeds. 58% on 200 held-out starts (60% on 50 starts, superseded). | |

## The reward function

Box and metric: these are the LIGHT-box values (reward version v1.1: time cost 0.03 per step, 100 steps). The heavy-box task uses reward version v1.1-t130 (time cost 3/130 = 0.023077 per step, 130 steps) and is otherwise the same. The current values are always in [configs/copush.yaml](../configs/copush.yaml).

Every step (0.2 s) the controller gets:

$$
r = w_{pos}\,(d_{before} - d_{after}) + w_{yaw}\,(\theta_{before} - \theta_{after}) - c_{time} + \text{(one-time events)}
$$

In words: points for moving the box closer to the target, points for turning it toward the right
angle, and a small cost for every step that passes. Because it rewards progress, not closeness,
standing next to the target earns nothing.

Current values (reward version v1.1, from [configs/copush.yaml](../configs/copush.yaml)):

| Symbol | Meaning | Current value |
|---|---|---|
| $d$ | distance from the box's center to the target's center | in meters |
| $\theta$ | angle between the box and the target (a box turned 180 degrees counts as lined up) | in radians |
| $w_{pos}$ | points per meter the box moves toward the target | 10 |
| $w_{yaw}$ | points per radian the box turns toward the target angle | 1 |
| $c_{time}$ | cost per step | 0.03 |
| $R_{success}$ | bonus for success | +10 |
| $R_{fall}$ | penalty when a duck falls | −10 |
| $R_{box}$ | penalty when the box tips over or is lost | −10 |

**What ends an episode:**
- **Success (+10):** the box's center is inside the 0.40 × 0.20 m target, its angle is within
  15 degrees, and both ducks are standing, all held for 1 s.
- **A duck falls (−10):** its body tilts more than 60 degrees or drops below 7 cm, and it stays down
  for 0.2 s. A quick stumble doesn't count.
- **Box tipped (−10):** the box tilts more than 30 degrees.
- **Box lost (−10):** the box is more than 0.40 m from both ducks.
- **Time runs out:** 100 steps (20 s) with no other ending. There's no extra penalty beyond the
  per-step cost.

Two optional terms exist, but both are off in v1.1:
- a cooperation bonus that pays for both ducks pushing equally
- a penalty for a duck that leaves the box (0.02 per step in v1.2)

Why each value is what it is: [docs/REWARD_LOG.md](../docs/REWARD_LOG.md).
