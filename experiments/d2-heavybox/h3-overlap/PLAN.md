# h3 plan: reward how much of the box is in the target, and count success only when most of it is

*Written 2026-11-30, before launching. Config: [../h3-overlap.yaml](../h3-overlap.yaml). Run script: `scripts/rl/run_h3_overlap.py`. Measurements: [results/h1_overlap.md](results/h1_overlap.md), [results/geometry.json](results/geometry.json), [results/targets.json](results/targets.json) (made by `scripts/rl/h3_measure.py`). Background: [h1 summary](../h1-heavy-finetune/SUMMARY.md).*

One step is one controller action, 0.2 s. **Overlap** is the share of the box footprint (28 x 10 cm) inside the target zone (40 x 20 cm), computed exactly from the two rectangles (`copush/overlap.py`).

## Why

Today a success needs only the box CENTRE inside the target (plus angle within 15 degrees, both ducks standing, held 1 s). The moment the centre crosses the edge, half the box is outside, and in review clips many "successes" look half in. h3 rewards pushing the box in and counts success only when most of it is in.

## What was measured (h1, before any change)

Every task success of the three h1 picks on the four 200-start heavy sets was replayed (1,623 episodes; reason and step count matched h1's saved results in all of them), and the overlap read at the end:

| | n | min | p10 | median | p90 | mean | under 50% | 50 to 80% | over 80% |
|---|---|---|---|---|---|---|---|---|---|
| h1, 3 seeds, 4 sets | 1623 | 31% | 60% | 90% | 100% | 84% | 47 (3%) | 495 (30%) | 1081 (67%) |

- When the centre first enters, the median overlap is 48%. The 1 s hold and the push carry most boxes further in, so two thirds of h1's successes already end over 80% inside and a third do not.
- Geometry: on every start the box enters across the zone's 20 cm depth with its 10 cm side leading (push direction 12 to 41 degrees off that axis). Square to the zone, 80% inside needs the centre 3 cm past the edge, 100% needs 5 cm. Turned 15 degrees: 3.2 and 8.5 cm.

## Choices

- **Threshold: 80%.** The centre window that gives at least 80% is about ±7 cm deep by ±11.6 cm long (36 to 38% of the zone), so it does not demand placement to within a couple of centimetres. No reason to lower it.
- **Reward: k = 8**, as 8 x (overlap this step minus overlap last step). Pushing a box from outside to fully inside is worth 8, a little under the +10 success bonus. A box that sits still earns nothing; pushing it back out costs what pushing it in paid.
- **Success rule:** overlap ≥ 80% AND angle within 15 degrees AND both ducks standing, held 1 s. The old centre rule is kept, is the default, and is stated in every existing config (a test checks that each resolves to `centre` and k = 0).
- **Both rules are recorded in every episode**, whichever one ends it: success under each, final and maximum overlap, overlap when the centre first entered. h1 "scored under the new rule" means h1 run in h3's environment, where its episode does not end when the centre enters.
- **Step limit: stays at 130** (time penalty 3/130, as h1). The requirement was that two ducks can reach full placement for the 90th-percentile start with at least 30% margin. The p90 distance to 100% overlap is 0.740 m (0.738 to 0.742 across sets). With the 20-run open-loop two-duck speed on 0.60 kg (0.00831 m/step, the measurement h2 used) the reach in 130 steps is 1.08 m, **+46%**. With h1's older single-run speed (0.00714) it is 0.93 m, +25%, which would need 135 steps. The 20-run mean is used because single open-loop runs proved chaotic (h2 plan). Keeping 130 also keeps the one change per run.
- **Solo re-check:** one duck reaches 0.51 m in 130 steps at the faster measured speed. Every start needs at least 0.51 m just to enter and 0.56 m for 100% (minimum over all sets), so no start is reachable alone even on the old rule. **No set needs re-filtering.**

## What changes from h1 (one change: the overlap reward and the success rule that goes with it)

| setting | h1 | h3 |
|---|---|---|
| `reward.w_overlap` | 0 | 8.0 |
| `reward.success_rule` | centre | overlap (≥ 0.80) |
| warm start | L2-s2 | h1's best pick (seed 2) |

Unchanged: 0.60 kg box, 130 steps, reward v1.1-t130 terms, L2 duck start noise, stage 1 box range, stand-still action, PPO (proximal policy optimization) settings, 2M duck steps.

## Training

- 3 seeds (PPO seeds 1, 2, 3), all warm-started from h1 seed 2. 2M duck steps each, a checkpoint every 200k, every one kept and evaluated on the check set (`stage1_heavy_checks.json`, 200 starts).
- **Early stop:** a seed with 0 task successes under the new rule on the check set at 400k stops there and is reported.
- **Pick per seed:** most cooperative successes under the new rule on the check set; ties go to more new-rule task successes, then higher mean final overlap, then the earlier checkpoint.

## Decision rule (written before the run)

Cooperative success = task success and each duck did at least 25% of the pushing (contact impulse). "Measurably" = paired on the same 200 starts, h3's three picks averaged per start minus h1, the 95% interval excludes 0 and every seed is on the same side. h1 is scored in h3's environment.

**h3 works if, on the check set, all three hold:**
1. Cooperative success under the NEW rule is measurably above h1's.
2. Average final overlap is measurably higher than h1's.
3. Cooperative success under the OLD rule is not measurably worse than h1's.

h1 is compared as its three seeds averaged per start (the run script also prints the comparison against h1 seed 2 alone).

If 1 and 2 hold but 3 fails, the policy places the box deeper but loses episodes it used to win. If 2 holds without 1, it pushes deeper but not reliably past 80% within the hold.

## Evaluation after training (test sets)

h1 (each seed) and each h3 pick on the four 200-start heavy sets (clean, noisy, L1, L2), under both rules: task and cooperative success, average final overlap and its distribution (under 50, 50 to 80, over 80%), solo tests, push share, falls, tip-overs, timeouts, steps to success; 95% intervals; paired comparisons, 3 seeds averaged. Full pipeline: the r6 rendezvous policy, then h1, then the best h3 pick. Four clips: two deep placements, one failure, one solo test. A forgetting check on the light-box stage 1 set is not part of the run script and will be stated as not done if it is not run.

## Known limits

- All three seeds start from one policy and differ only in the PPO seed.
- The speeds behind the step limit are open-loop averages with a large spread.
- The old-rule success in h3's environment means "held 1 s at some point"; the episode then continues, so the push shares cover a longer episode than h1's own runs.
- The observation does not include overlap directly; the policy sees the box and target poses, as before.

Estimated wall time: about 6.5 hours (6 to 7.3).
