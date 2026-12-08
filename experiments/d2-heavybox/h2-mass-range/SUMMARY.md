# h2 summary: box mass drawn per episode (0.50 to 0.70 kg), push step limit scaled to the mass

*Written 2026-11-29, after the run. Plan and decision rule (written before the run): [PLAN.md](PLAN.md). Every table: [results/results.md](results/results.md). Per-episode data: [results/episodes.json](results/episodes.json). Config: [../h2-mass-range.yaml](../h2-mass-range.yaml). Run script: `scripts/rl/run_h2_mass_range.py`. Checkpoints and logs: `runs/d2-heavybox-h2/` (not in git).*

Terms. **Task success**: the box ends in the target (centre inside, angle within 15 degrees, both ducks standing, held 1 s). **Cooperative success**: task success and each duck did at least 25% of the pushing, measured by contact impulse. **Solo test**: one duck is forced to stand still for the whole episode. **Mass thirds**: light 0.50 to 0.567 kg, middle 0.567 to 0.633 kg, heavy 0.633 to 0.70 kg. **h1**: the policy trained on the fixed 0.60 kg box; "h1 best" is its seed 2. **L2**: the larger duck start noise. One step is 0.2 s. Overall rates are on 200 starts; per-third rates are on 66 or 67 starts. Intervals are 95%; where a rate is quoted without one it is in [results/results.md](results/results.md). Paired differences are h2 (3 seeds averaged per start) minus h1 best on the same starts, in percentage points.

## Answer to the plan's decision rule: h2 does NOT pass

The rule had two conditions on the check set and needed both.

1. **Cooperative success measurably above h1 across the mass range: yes, narrowly.** +5.7 points (+0.3 to +11.0); the three seeds are +4.0, +5.0, +8.0, all on the same side. h1 best 64.0% (128/200); h2 picks 68.0%, 69.0%, 72.0%. The rule names this measure (contact impulse). The other two on the check set point the same way but are not measurable: task success +5.0 (-0.5 to +10.5), cooperative success by the second measure (push along the line to the target) +5.2 (-0.2 to +10.5).
2. **Both solo tests under 10% task success in every mass third, for every seed's pick: no.** Seed 2 fails two of its six cells. Seeds 1 and 3 pass all six by count.

| pick | duck that pushes alone | light | middle | heavy |
|---|---|---|---|---|
| seed 1 | B (A idle) | 0/67 | 3/67 | 1/66 |
| seed 1 | A (B idle) | 6/67 (9.0%) | 2/67 | 5/66 (7.6%) |
| seed 2 | B (A idle) | 3/67 | **8/67 (11.9%)** | 0/66 |
| seed 2 | A (B idle) | 2/67 | 2/67 | **12/66 (18.2%)** |
| seed 3 | B (A idle) | 2/67 | 4/67 | 0/66 |
| seed 3 | A (B idle) | 1/67 | 2/67 | 3/66 |

A third has about 67 starts, so each cell's interval is wide (for example 12/66 is 10.7 to 29.1%, and 6/67 is 4.2 to 18.2%). The failure is on the count, as the rule was written.

The plan only spelled out what a light-third failure would mean (narrow the range from below). The two failing cells are elsewhere: the heavy third with duck A alone, and the middle third with duck B alone.

## What the test sets say (never used for picking)

The check set was also used to pick each seed's best of 10 checkpoints, so its h2 numbers lean optimistic. The test sets are the cleaner read.

| set | h1 best, cooperative | h2 seeds 1, 2, 3, cooperative | paired difference |
|---|---|---|---|
| mass range, clean starts | 65.0% (58.2 to 71.3) | 70.5%, 76.0%, 74.5% | +8.7 (+3.3 to +14.1), seeds +5.5, +11.0, +9.5: measurable |
| mass range, L2 starts | 63.0% (56.1 to 69.4) | 67.0%, 70.0%, 72.5% | +6.8 (+2.1 to +11.6), seeds +4.0, +7.0, +9.5: measurable |

Task success on the same sets: clean, h1 best 65.5% against h2 71.0%, 76.5%, 74.5%, paired +8.5 (+3.1 to +13.9), measurable; L2, 63.5% against 68.5%, 72.0%, 72.5%, paired +7.5 (+2.7 to +12.3), measurable. Cooperative success by the second measure (along the line) agrees: +8.7 (+3.3 to +14.1) and +6.7 (+2.0 to +11.4).

By mass third, cooperative success, paired:

| set | light | middle | heavy |
|---|---|---|---|
| clean | +13.9 (+3.3 to +24.5), measurable | +9.6 (+0.4 to +18.8), measurable | +2.5 (-5.4 to +10.4), no measurable difference |
| L2 | +11.4 (+2.1 to +20.8), measurable | +5.6 (-2.1 to +13.2), no measurable difference | +3.5 (-3.9 to +10.9), no measurable difference |

So the gain is at the light end and partly the middle. On the heavy third there is no measurable difference from h1 on either test set or on the check set (-0.5, -8.7 to +7.7).

**The solo problem is also on the test sets, and there it is one-sided** (on the check set one of the two failing cells was duck B alone). Duck A pushing alone (B idle), heavy third:

| set | h1 best | h2 seed 1 | h2 seed 2 | h2 seed 3 |
|---|---|---|---|---|
| clean | 4/67 (6.0%) | 9/67 (13.4%) | 11/67 (16.4%) | 8/67 (11.9%) |
| L2 | 2/67 (3.0%) | 12/67 (17.9%) | 7/67 (10.4%) | 4/67 (6.0%) |

Seed 2 is also over 10% in the light third with duck A alone (9/67 clean, 8/67 L2). Duck B alone stays at or under 4.5% in every third on both test sets for every seed, except h1's 6.0% on clean light.

Counting every solo-test episode on the check and both test sets together, by mass third:

| | light | middle | heavy |
|---|---|---|---|
| h1 best | 19/402 (4.7%) | 15/398 (3.8%) | 10/400 (2.5%) |
| h2, 3 seeds | 57/1206 (4.7%) | 44/1194 (3.7%) | 82/1200 (6.8%) |

The pooled rates are the same in the light and middle thirds and higher in the heavy third, where the step limit is longest (up to 173 steps). This pooling has no interval: it mixes the check set with the test sets and three seeds on the same starts. Per seed in the heavy third: h1 10/400, seed 1 28/400, seed 2 35/400, seed 3 19/400, so seed 3 is not clearly different from h1.

**Solo successes finish at the very end of the episode.** Of h2's 183 solo-test successes across the three sets, 180 finished after 85% of that episode's step limit; the earliest finished at 80%. Two-duck successes finish at 51 to 63% of the limit on average (by third), though the slowest use nearly all of it.

## Other measurements

- **Sharing in two-duck episodes is unchanged.** In 93 to 100% of task successes, in every set and third, the duck doing less did 40 to 50% of the pushing, for h1 and for every h2 seed.
- **Fixed 0.60 kg task with the official 130-step limit: no cost.** Cooperative success, clean: h2 71.0%, 78.0%, 76.0% against h1 best 71.0%. L2: 68.5%, 67.5%, 70.0% against 65.0%. Against h1 best the paired differences are +4.0 (-1.0 to +9.0) and +3.7 (-1.4 to +8.8): no measurable difference. Against the three h1 seeds averaged they are +4.8 (+1.4 to +8.3) and +5.5 (+2.2 to +8.8), measurable. The h2 picks had 0.6M to 1.4M more training steps than the h1 policy they started from, so this is not evidence that randomizing mass helps the fixed task.
- **Solo on the fixed task.** Duck A alone: h2 10.5%, 10.5%, 9.0% (clean) and 7.5%, 7.5%, 3.5% (L2), against h1's 3.0 to 8.5% and 4.0 to 4.5%.
- **Full pipeline** (the r6 rendezvous policy, then the push policy, a mass per start, 200 starts; one h2 seed only, seed 3): cooperative success 73.0% (66.5 to 78.7) against 62.0% (55.1 to 68.4) with h1 best; paired +11.0 (+5.5 to +16.5). By third: light +19.4 (+7.4 to +31.4), middle +6.1 (-1.1 to +13.2), heavy +7.5 (-1.2 to +16.1). Docked in 167/200 for both, as the rendezvous policy is the same. One seed, so preliminary.
- **Endings (falls / tip-overs / timeouts per 200; h1 best, then h2 seeds 1, 2, 3).** Check: 3/2/63; 0/3/57, 4/1/54, 3/1/51. Clean test: 6/4/59; 3/2/53, 3/1/43, 6/1/43. L2 test: 4/4/65; 6/1/56, 2/0/54, 0/0/55. Timeouts are most failures everywhere. Seed 3 fell 6 times in 67 on the clean heavy third against h1's 2.
- **Steps to success, mean (max).** Check: h1 74 (159); h2 76 (158), 75 (148), 73 (142). Clean: 73 (168); 73 (156), 73 (161), 71 (147). L2: 72 (166); 74 (162), 75 (161), 72 (146).
- **Training.** No seed stopped early (118 to 126 task successes of 200 at 400k steps). Picks: seed 1 at 1.40M steps, seed 2 at 1.20M, seed 3 at 0.60M. Check-set cooperative successes moved between 110 and 144 of 200 from checkpoint to checkpoint without a clear trend, so the pick is partly luck.
- **Code check.** h1 seed 2 re-run under the new code on 20 fixed-mass episodes gave 20 identical results.

## Clips

In [gifs/](gifs/): `cooperative_success_light_start252.gif` (0.505 kg, 57 of 102 steps), `cooperative_success_heavy_start205.gif` (0.685 kg, 110 of 168 steps), `failure_start004.gif` (0.634 kg, timeout, duck A did all the pushing), `solo_test_duck_a_idle_start205.gif` (0.685 kg, timeout). Videos: `runs/d2-heavybox-h2/gifs/`.

## What it means

- Training on the mass range gives a policy that pushes boxes across 0.50 to 0.70 kg together more often than h1 does, by about 7 to 9 points on held-out starts, with the gain at the light end.
- It also made a lone duck A better at finishing heavy boxes in the long heavy-end limit. That breaks the "needs both ducks" guarantee the plan set, for seed 2 on the check set and for all three seeds on the clean test set's heavy third.
- The plan sized the limit from open-loop speeds and said of its own design condition (one duck covers at most 70% of the distance) that it was "met, not comfortably met". The solo counts suggest a trained single duck gets further than the open-loop one-duck figure allows, most at the heavy end. That is an inference from success counts; no trained solo speed was measured.

## Proposed next step (not done)

Shorten the step limit at the heavy end and re-evaluate the existing picks before any retraining: almost all solo successes need more than 85% of the limit, while two-duck successes average 51 to 56% of it there. This is an evaluation-only change (about 15 minutes per pick), but it will also cut some slow two-duck successes, so both numbers have to be reported together. If one pick is needed now, seeds 1 and 3 both pass rule 2 on the check set and seed 3 is the higher of the two on cooperative success there. Neither is clean: on the clean test set's heavy third both are over 10% with duck A alone (9/67 and 8/67).

## Limits

- All three seeds start from one policy (h1 seed 2) and differ only in the training seed.
- The check set was used for both picking and the decision rule.
- Each mass third has 66 or 67 starts; per-third rates carry intervals of about 10 points either side.
- The policy cannot observe the mass or the steps left.
- The rendezvous policy was trained with the light box and is not retrained. The pipeline comparison uses one h2 seed.
- The noisy and L1 start sets were not run for h2.
- **No forgetting check was run.** The project asks for the new policy on earlier stages' test sets (at least stage 1, the light box). h2 was not evaluated there. h1 had already forgotten the light box, and h2 starts from h1.
- "Heavier episodes get fewer training episodes" follows from the longer limit; it was not counted. The 15-minute estimate comes from the evaluation times in the run log.
