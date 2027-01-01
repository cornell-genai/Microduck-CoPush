# l1 plan: is the 3-duck task learnable on the 14 cm deep box?

*Written 2027-01-01, before launch. A short training run that gates everything else at 3 ducks. Nothing here changes
the tasks for 1, 2, 4 or 5 ducks.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the box; **PPO** is proximal policy
optimization, the training method; a **specialist** is a policy trained at one team size only; **n1 seed 1** is the
Stage 2 per-duck policy trained for 2 ducks, which each duck runs on its own view (itself, the box, the target);
a **duck step** is one duck's action, and 3 duck steps are 1 simulator step at N = 3; the **check set** is a fixed
list of 200 starts; **task success** is the 80% rule (at least 80% of the box in the target, angle within 15
degrees, every duck standing, held 1 s); **cooperative success** is a task success in which every duck did at least
1/(2N) = 1/6 of the pushing by contact impulse.

## Why

On the N = 3 box in use (0.90 kg, 0.48 m long, 10 cm deep, 9 cm tall) nothing learned: three fine-tunes and one
specialist stayed near the untrained 5% ([../f1-finetune/SUMMARY.md](../f1-finetune/SUMMARY.md)), and the box ends
tipped or propped up in 135 of 200 check episodes. The ducks push at the top rear edge of the box, which rolls it
before it slides. With the scripted controller a 14 cm deep box (shape A) never tipped or propped in 400 episodes
and did not lose progress, so A was chosen by a rule fixed beforehand
([../../box-design/TIPPING.md](../../box-design/TIPPING.md), part 2).

## The one change

The box is 14 cm deep instead of 10 (`box.size: [0.48, 0.14, 0.09]`), the ducks start the same 4.5 cm behind its
rear face (`env.contact_setback: 0.115`), and the step limit is the one measured on this box, 444 steps. Mass
(0.90 kg), length, target (0.60 by 0.20 m), reward and everything else are f1's. Training config:
[config-a.yaml](config-a.yaml), generated from f1's config by `scripts/rl/run_l1_learnable.py --stage config`.
**Same reward as n1; no reward for how the push is split between ducks.**

## What is run

The N = 3 specialist, warm-started from n1 seed 1 (`runs/stage2-nopartner-n1/s1/best.zip`, sha256
`dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e`), **2 seeds, 1,000,000 duck steps each (333,333
simulator steps)**, evaluated on the shape A check set (`experiments/test_sets/variants/stage3_n3a_checks.json`, 200
starts, all ducks active) at the start and at every 200,000 duck steps; every checkpoint is kept. One seed per pod,
on two RunPod `cpu5c` pods (16 vCPUs), one job per pod. The first 100,000 duck steps are timed and the projected
finish and cost are logged; a seed stops by itself if its projection is over 5 hours.

## The rule (fixed now, scored as written)

**The N = 3 task with this box is learnable if BOTH specialist seeds reach at least 30% cooperative success (60 of
200) on the N = 3 check set at their best checkpoint within 1M duck steps, AND the tip-over rate at that checkpoint
is under 10%.**

- **Best checkpoint:** per seed, the checkpoint (200k, 400k, 600k, 800k, 1M) with the most cooperative successes;
  ties go to the earliest. The start policy is not a checkpoint.
- **Tip-over rate:** the share of the 200 check episodes that are tipped or propped: the episode ended with the box
  tilted above 30 degrees, or the box tilt was at least 15 degrees for at least 10 consecutive steps (2 s). The
  plain "ended tipped" share is reported next to it.
- Exactly 10% fails; 60 of 200 passes. If a seed is missing, the rule is not scored.

## Known before launch (so the result is read fairly)

- **The start policy already gets 44 of 200 cooperative successes (22%) on this box with no training**, with 0
  tipped or propped and 78 falls. So the bar is 16 more successes of 200, and the tipping part of the rule starts
  satisfied. A pass would show the task can be learned a little further from here; it would not show how far.
- The bar is on the check set, which also picks the checkpoint, so the best-checkpoint number is an optimistic
  reading. No test set exists for this box yet and none is used.
- Two seeds, not three: this is a gate, not a result for a README headline.
- The shape was chosen with the scripted controller on the same check set's poses.

## What is reported

The learning curve per seed (cooperative success, task success, tipped, propped, falls, timeouts at every
checkpoint, with 95% intervals), the rule's score, duck steps and simulator steps, time and cost, and a figure with
every seed shown. Then the run stops: no full f1, no change to the N = 1 or 2 boxes, nothing at N = 4 or 5, until
the project lead chooses.
