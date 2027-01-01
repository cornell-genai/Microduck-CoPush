# Scripted baseline plan: a non-learned push controller at 2 and 3 ducks, and the gate for f1

*Written 2026-12-31, before the run. Front page: [../README.md](../README.md). The run it gates:
[../decentralized/f1-finetune/PLAN.md](../decentralized/f1-finetune/PLAN.md).*

Terms. A **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the box. **Task success** (80% rule):
at least 80% of the box ends inside the target, box angle within 15 degrees, every duck standing, held 1 s.
**Cooperative success:** task success where every duck did at least 1/(2N) of the pushing by contact impulse.
**Turn needed:** the clockwise rotation that points the box's pushing face at the target centre
(`copush.angles.turn_needed_deg`). **Progress:** the share of the start distance to the target that the box covered by
the end of the episode (the definition in `scripts/rl/z1_progress.py`). **Check set:** 200 fixed starts per N
(`experiments/test_sets/stage3_n{N}_checks.json`). **Clean** and **L2** are the two duck start-noise levels (none, and
the jitter used in training). **PPO** (proximal policy optimization) is the training method of the learned policies.

## Why

z1 found that the 2-duck learned policy gets 0 of 400 at 3 ducks, with the box barely moving and many falls. Before
spending a day of training on f1 (fine-tuning at 3 ducks), this asks a cheaper question with no learning: can 3 ducks
walking forward with simple steering move the N = 3 box without falling? If they cannot, the N = 3 task itself is
suspect and f1 should not launch.

## The controller (`copush/scripted_push.py`, fixed before any full run)

Every duck gets the same command every 0.2 s: forward speed at the maximum, and a turn rate proportional to the box's
turn needed, `clip(turn needed / 30 degrees, -1, 1)` times the turn limit (so it saturates at 30 degrees of error). No
learning, no memory, no stopping, no difference between ducks.

**The sign of the turn, decided 2026-12-31 before any 200-start result.** Ducks that all turn clockwise swing the back
of the box the other way at first, like pushing a cart from behind. A mechanics check on 6 starts
(`scripts/rl/scripted_sign_check.py`, output in `results/sign_check.md`; box rotation only, no success rate looked at)
showed that the ducks must turn opposite to the rotation the box needs for the box's angle error to shrink. So:

- **`cart` (primary, scores the gate):** ducks turn opposite to the rotation the box needs. This is the sign that makes
  the controller do what its description says (reduce the box's angle error).
- **`toward` (variant, reported next to it, cannot change the gate):** ducks turn the same way the box needs to turn.
  This was the first reading of the description.

Nothing else about the controller is tuned, now or after the results.

## What is run

On RunPod pod type `cpu5c` (16 virtual CPUs, 32 GB), the machine type of every Stage 3 number. Current box design
(N = 2: 0.28 m, 0.60 kg, 130 steps; N = 3: 0.48 m, 1.20 kg, 117 steps). The check sets at N = 2 and N = 3, each run
twice: with clean duck starts and with L2 start noise. 200 starts x 2 noise levels x 2 team sizes x 2 variants = 1,600
episodes, every duck active. Deterministic; episode seed = the set's seed base + start id.

The check sets are used, not the test sets, so the test sets stay unseen by anything that is not a final evaluation.
The check sets were built with clean starts; under L2 noise a few starts may begin with a duck not touching the box.

## The gate for f1 (set by the project lead on 2026-12-31, fixed, scored as written)

Scored on the `cart` variant, clean and L2 pooled (400 episodes per N).

**f1 launches only if both hold at N = 3:**
1. the fall rate (episodes where any duck falls) is no more than 10 points above the same controller's fall rate at
   N = 2, and
2. the median progress on straight pushes (turn needed from -15 to +15 degrees) is at least 80%.

If either fails, f1 does not launch. The point estimates decide; the 95% intervals are reported next to them. The same
two numbers for the `toward` variant and per noise level are reported for information and do not change the decision.

## What is reported

Per N, per noise level and pooled, overall and by turn needed in the four bins (below -15, -15 to +15, +15 to +45,
above +45 degrees): task success, cooperative success, the centre rule, falls, box tip-overs, timeouts (Wilson 95%
intervals), and median progress (95% interval from a bootstrap over episodes, 2,000 resamples, seed 0). A fresh
verifier rechecks every number in the summary against the per-episode file.
