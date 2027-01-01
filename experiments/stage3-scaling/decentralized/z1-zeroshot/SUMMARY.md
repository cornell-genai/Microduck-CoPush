# z1 summary: the 2-duck no-partner policy on 1 to 5 ducks with no extra training

> **Old box design.** This run used the first Stage 3 boxes for 3, 4 and 5 ducks (1.20, 1.80 and 2.70 kg, with step
> limits of 117, 135 and 198). On 2027-01-01 those boxes were replaced by the constant-load boxes (0.90, 1.20 and 1.50 kg,
> with 365, 403 and 617 steps), and z1 was run again on them:
> [../z1-zeroshot-constant-load/](../z1-zeroshot-constant-load/README.md). The numbers below are kept as they were and
> describe the old boxes only. Its "overshoot" label is under review ([results/overshoot_label.md](results/overshoot_label.md)).

*Run 2026-12-31 on a rented RunPod machine. Plan: [PLAN.md](PLAN.md). The result numbers are from
[results/results.md](results/results.md), [results/progress.md](results/progress.md) and
[results/reproducibility_check.json](results/reproducibility_check.json); the few that are not (cost, run time, two
one-off readings of the push logs) say so where they appear. Plain-language overview: [README.md](README.md).*

## Answer

**The policy does not carry over to 3, 4 or 5 ducks at all: 0 cooperative successes in 400 test starts at each.** It
works at 2 ducks, the size it was trained on (271 of 400, 67.8%), and partly at 1 duck (60 of 400, 15.0%). z1 has no pass
or fail; the labels below are the descriptive ones fixed in the plan.

| N | cooperative success, clean and L2 pooled (95% interval) | task success | falls | timeouts | label |
|---|---|---|---|---|---|
| 1 | 60/400, 15.0% (11.8 to 18.8) | 60/400 | 0 | 340 | partial |
| 2 | 271/400, 67.8% (63.0 to 72.1) | 271/400 | 16 | 113 | transfers (the reference) |
| 3 | 0/400, 0.0% (0.0 to 1.0) | 0/400 | 109 | 238 | does not transfer |
| 4 | 0/400, 0.0% (0.0 to 1.0) | 0/400 | 157 | 230 | does not transfer |
| 5 | 0/400, 0.0% (0.0 to 1.0) | 0/400 | 262 | 138 | does not transfer |

One policy (n1 seed 1), one seed, 200 clean and 200 L2 starts per N, all on one machine type. **The clean and L2 sets
use the same box starts** (all 200 at N = 1 and 3, 199 of 200 at N = 2, 4 and 5), so the 400 are about 200 box starts
each run twice, with and without duck start noise. The intervals above treat them as 400 separate episodes; averaging
the two runs of each start first gives 10.6 to 19.4 at N = 1 and 61.8 to 73.4 at N = 2, a little wider, and changes no
label. The other rows of the table do not add up to 400 because tipped boxes are not shown (53 at N = 3, 13 at N = 4). The centre rule (only the
box centre inside the target) gives 168, 292, 0, 0 and 0 of 400. The check sets agree (34, 136, 1, 0, 0 of 200).

## What went wrong or looked off (read this first)

1. **At N = 3 to 5 the box hardly moves.** The median episode covers 28%, 22% and 14% of the distance to the target
   (0.18, 0.15 and 0.10 m of about 0.68 m), against 92% at N = 2. In 378, 385 and 386 of 400 episodes no part of the
   box is inside the target at the end. The boxes are movable: when the tasks were sized, ducks walking straight ahead
   with no steering moved the N = 3 box 0.38 m in 50 steps. At that speed the step limit would cover about 0.88 m; that
   figure is a projection (speed times step limit), not a run that was observed.
2. **Falls rise with team size:** 4%, 27%, 39% and 66% of episodes at N = 2, 3, 4 and 5 (none at N = 1). Separately
   from the falls, 53 of 400 episodes at N = 3 and 13 at N = 4 end with the box tipped over.
3. **The push-by-position question cannot be answered above N = 2 from this run.** The measure uses steps where the
   box rotates at least 10 degrees per second. That happened in 59 of 60 replays at N = 2, 8 of 60 at N = 3 and none
   at N = 4 or 5. The boxes do rotate there, only slower: the median net rotation per replay is 46, 27, 13 and 5
   degrees at N = 2 to 5, and the fastest step at N = 4 and 5 is 6.3 and 3.8 degrees per second (read from the push
   logs after the run; not in the results files).
4. **The overshoot question can only be answered at N = 2,** for the same reason: the box overshoots in 56 of 60
   replays at N = 2, 2 of 60 at N = 3 and none at N = 4 or 5 (it never gets near the target's angle and past it).
5. **Six Stage 3 set files were rebuilt before this run** (check and clean at N = 2, 4, 5): their "every duck touches
   the box" check had been run with L2 start noise and had dropped one or two starts each that pass with clean starts.
   Details in [README.md](README.md). The clean and L2 sets at N = 2, 4 and 5 now differ by one start each.
6. **Episodes are not the same on the pod as on the Mac** (see the reproducibility check). All z1 numbers are from the
   pod only.
7. **This N = 2 figure is not the Stage 2 figure.** On the Stage 3 N = 2 sets the policy gets 67.8%; on the Stage 1
   heavy sets it got 577 of 800 (72.1%) on the Mac. Different starts, so they are not comparable beyond "similar".

## By turn needed (cooperative success, clean and L2 pooled)

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 | 10/142 (7%) | 23/132 (17%) | 23/110 (21%) |
| 2 | 12/14 | 136/142 (96%) | 105/122 (86%) | 18/122 (15%) |
| 3 | 0/16 | 0/138 | 0/134 | 0/112 |
| 4 | 0/14 | 0/134 | 0/135 | 0/117 |
| 5 | 0/16 | 0/138 | 0/134 | 0/112 |

At N = 2 the pattern is the known one: straight pushes almost always work and big turns rarely do. At N = 1 it is the
other way round: straight pushes are the worst bin (7%). The "below -15" bin has 14 to 16 starts and is not interpreted.

How the big-turn episodes that fail end (turn needed above +45): at N = 2, 63 time out with the box angle more than 15
degrees off, 31 time out with the angle fine, 10 are falls. At N = 3: 73 time out with the angle fine, 27 falls, 9 angle
off, 3 box tipped. At N = 4: 46 falls, 42 angle off, 29 angle fine. At N = 5: 71 falls, 37 angle off, 4 angle fine.

## One duck held still (check set, 200 starts)

Task success is 0 of 200 in every one of the 15 held-still runs (each duck in turn at N = 1 to 5). At N = 2 that is the
expected result: the pair gets 136 of 200 and neither duck can do it alone. At N = 3 to 5 it says nothing, since the
full team also scores 0 or 1.

## Push share by position during big turns

60 replays per N with the per-step push log (the first 30 big-turn starts by id of the clean set and of the L2 set); all
240 replays ended exactly as their cached episodes.

| N | episodes with turning steps | share of the contact force, outer end to inner end (95% interval) | equal share |
|---|---|---|---|
| 2 | 59 of 60 | 51.5% (48.6 to 54.4), 48.5% (45.6 to 51.4) | 50% |
| 3 | 8 of 60 | 38.0% (31.4 to 44.7), 31.8% (26.8 to 36.8), 30.1% (20.0 to 40.3) | 33.3% |
| 4 | 0 of 60 | no data | 25% |
| 5 | 0 of 60 | no data | 20% |

At N = 2 the split is equal within the interval. At N = 3 the intervals all include an equal third, on 8 episodes.

## Stand-still use when the box overshoots

The stand-still action is the controller's "stop walking" choice. An episode overshoots when the box has been within 15
degrees of the target's angle and is later more than 15 degrees past it on the clockwise side.

- **N = 2, 56 overshoot episodes (8 of them task successes), 6,963 steps:** some duck is standing still in 1,849 steps
  (26.6%); the duck at the outer end in 1,337 (19.2%) and the duck at the inner end in 800 (11.5%). From the overshoot
  step on (4,172 steps): some duck in 1,668 (40.0%), outer 1,337 (32.0%), inner 619 (14.8%). 51 of the 56 episodes have
  at least one stand-still step. Every one of the outer duck's stand-still steps comes at or after the overshoot.
- **N = 2, the 4 episodes with no overshoot (380 steps):** some duck stands still in 260 steps (68.4%), in 2 of the 4
  episodes. Too few episodes to compare.
- **N = 3:** 2 overshoot episodes, with no stand-still steps. In the other 58 (6,184 steps) some duck stands still in
  1,751 steps (28.3%): outer 0.6%, middle 15.1%, inner 25.0%.
- **N = 4 and 5:** no overshoot episodes. Some duck stands still in 33.1% and 43.5% of steps, mostly not the duck at the
  outer end (2.5% and 5.9%).

## What it might mean (guesses, labelled)

- **Guess:** at N = 3 and up each duck sees a box of a length, and itself at a place along it, that it never met in
  training, and its steering is wrong for that. The ducks push (about 8.4 N in total at N = 3 against 4.9 N at N = 2,
  on a box twice as heavy, so 7.0 against 8.2 N per kg, in
  the 30 clean-set big-turn replays, medians) but the box nears the target at about a third of the N = 2 speed over
  the first 60 steps (0.0013 against 0.0040 m per step). This is a one-off reading of those push logs, not in the results
  files, and the cause was not tested.
- **Guess:** at N = 2, standing still after an overshoot looks like braking by the outer duck (its stand-still steps all
  come after the overshoot), but 8 of those 56 episodes succeed, so if it is braking it mostly does not rescue the push.
- **Not a guess:** zero-shot gives no starting advantage to read at N = 3. f1's question (does fine-tuning from this
  policy reach the N = 3 specialist, a policy trained at N = 3 with the full budget, cheaply) is fully open, and both of its arms start from a policy that scores 0.

## Reproducibility check (before z1)

The pod reran n1 seed 1 at 2 ducks on the sets cached on the Mac (Stage 1 heavy sets, 200 starts each).

| set | Mac | pod | difference (paired 95% interval) | identical episodes | same outcome |
|---|---|---|---|---|---|
| check set (the one asked for) | 147 | 137 | -5.0 points (-10.2 to +0.2) | 0 of 200 | 162 |
| four test sets pooled | 577 | 573 | -0.5 points (-3.0 to +2.0) | 2 of 800 | 664 |

No difference is measurable, so z1 went ahead. The check set gap is the largest and its interval only just includes 0.
The Mac's 147 is on the set this policy's checkpoint was picked on, which flatters it; that is why the four test sets
were added to the check. Per test set the differences are +1.5, -2.0, +1.5 and -3.0 points.

## Run conditions

- **Machine:** RunPod `cpu5c` (CPU5 Compute-Optimized), 16 vCPUs, 32 GB RAM, AMD EPYC 4564P, Linux 6.8, $0.56 per hour.
  One pod, 1.68 hours, about $0.94. Terminated afterwards; no pod or volume of ours is left.
- **Versions:** Python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4, torch 2.9.1, stable-baselines3 2.9.2,
  gymnasium 1.4.0, the same as the Mac. The full list is [results/pod_versions.txt](results/pod_versions.txt); it differs
  from the Mac's only by the Linux GPU support packages that torch pulls in (nvidia-*, triton), which are not used.
- **Workers:** 14 (cores minus 2); the plan said up to 8, written when the run was meant for the Mac. The memory guard
  is macOS-only and was off. Clips were rendered with EGL, a way for MuJoCo to draw frames on a machine with no screen.
- **Not in the plan:** the plan was written before the move to RunPod and does not mention a pod or a
  reproducibility check. Both were added on the day, before z1 ran. The six set files were also rebuilt after the plan
  was written and before z1 ran.
- **Policy:** `runs/stage2-nopartner-n1/s1/best.zip`, sha256 `dbf709ac...cbf3e`, checked after copying.
- 6,000 evaluation episodes and 240 replays, 73 minutes for z1 itself.

## Clips (chosen by the rule in the plan, all identical to their evaluation episodes)

[N = 1 big-turn success](gifs/n1_big_turn_success_start115.gif), [N = 2 big-turn success](gifs/n2_big_turn_success_start004.gif),
[N = 3 big-turn failure](gifs/n3_big_turn_failure_start196.gif), [N = 3 straight-push failure](gifs/n3_straight_push_failure_start126.gif),
[N = 4 big-turn failure](gifs/n4_big_turn_failure_start090.gif), [N = 5 big-turn failure](gifs/n5_big_turn_failure_start153.gif).
I have not watched them; nobody has labelled them in the review tool.

## Not done

Other n1 seeds. A scripted baseline on these sets (the "0.88 m" figure is projected from the sizing run's speed, straight
ahead only).
Any test of why the box stalls. Hand review of clips. A list of the account's network volumes (the API key cannot read
them; none was created by this run). f1 has not been started.

## Next step proposed

Run f1 as planned (fine-tune at N = 3 against the N = 3 specialist, on `cpu5c`). Before launch, add one thing to its
plan: a scripted straight-push baseline on the N = 3 sets, so "0%" has a reference that is not a learned policy.
