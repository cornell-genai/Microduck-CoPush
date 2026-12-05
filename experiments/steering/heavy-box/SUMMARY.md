# Central regular steering: heavy box

Two matching warm-start seeds; final checkpoint after 1M additional simulator steps. Heavy: 0.60 kg, 130 steps, ±45° box angles; clean duck starts during training. Frozen policies evaluated on the identical task. Cooperative success requires each duck to contribute at least 25% of contact impulse. This compares adaptation with frozen policies, not an equal-budget continuation control.

## Central versus decentralized D2 on identical test sets

The central and D2 per-episode reports name the same held-out files, `stage1_heavy_clean_200.json`
and `stage1_heavy_noisy_200.json` (200 starts each). These are paired comparisons across starts;
the 95% intervals below describe start variation for the observed training seeds, not uncertainty
over all possible training seeds. Central has two seeds; D2 has three. The metric is cooperative
success: task success and each duck contributing at least 25% of contact impulse.

| set / difficulty | central seed rates | D2 seed rates | central minus D2, paired mean (95% CI) | verdict |
|---|---:|---:|---:|---|
| clean, overall | 77.5%, 72.0% | 70.5%, 71.0%, 69.0% | +4.6 (+0.8 to +8.3) | measurable central advantage; seed ranges do not overlap |
| clean, < −15° | 95.5%, 94.0% | 100.0%, 95.5%, 94.0% | −1.7 (−6.9 to +3.4) | no measurable difference |
| clean, −15° to +15° | 90.0%, 87.1% | 75.7%, 78.6%, 84.3% | +9.0 (+2.8 to +15.3) | measurable central advantage |
| clean, > +15° | 44.4%, 31.7% | 33.3%, 36.5%, 25.4% | +6.3 (−1.3 to +14.0) | no measurable difference |
| noisy, overall | 72.0%, 68.5% | 69.5%, 71.0%, 64.0% | +2.1 (−1.8 to +6.0) | no measurable difference |
| noisy, < −15° | 94.0%, 89.6% | 95.5%, 97.0%, 98.5% | −5.2 (−10.8 to +0.4) | no measurable difference |
| noisy, −15° to +15° | 86.4%, 86.4% | 81.4%, 76.3%, 79.7% | +7.3 (+0.4 to +14.2) | measurable central advantage |
| noisy, > +15° | 40.5%, 35.1% | 36.5%, 43.2%, 20.3% | +4.5 (−2.8 to +11.8) | no measurable difference |

This suggests central is ahead on clean overall, while clean long-turn and noisy overall results do
not establish a winner. D2 has one additional training seed, and this comparison does not isolate
controller architecture from the policies' different training histories. D2 episode data and
protocol: [h1 heavy-box summary](../../d2-heavybox/h1-heavy-finetune/SUMMARY.md).

## heavy_clean: overall

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 200 | 27.0% (21.3 to 33.5) | **25.5% (20.0 to 32.0)** | 25.5% (20.0 to 32.0) | 3 of 54 (5.6%) |
| frozen_s2 | 200 | 13.5% (9.4 to 18.9) | **13.5% (9.4 to 18.9)** | 13.5% (9.4 to 18.9) | 0 of 27 (0.0%) |
| heavy_s1 | 200 | 78.0% (71.8 to 83.2) | **77.5% (71.2 to 82.7)** | 77.5% (71.2 to 82.7) | 1 of 156 (0.6%) |
| heavy_s2 | 200 | 72.5% (65.9 to 78.2) | **72.0% (65.4 to 77.8)** | 72.0% (65.4 to 77.8) | 1 of 145 (0.7%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 54 (27.0%) | 51 (25.5%) | 51 (25.5%) | 50 (25.0%) | 49 (24.5%) |
| frozen_s2 | 27 (13.5%) | 27 (13.5%) | 27 (13.5%) | 27 (13.5%) | 25 (12.5%) |
| heavy_s1 | 155 (77.5%) | 155 (77.5%) | 155 (77.5%) | 155 (77.5%) | 143 (71.5%) |
| heavy_s2 | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 136 (68.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 54 (27.0%) | 51 (25.5%) | 51 (25.5%) | 50 (25.0%) | 40 (20.0%) |
| frozen_s2 | 27 (13.5%) | 27 (13.5%) | 27 (13.5%) | 27 (13.5%) | 25 (12.5%) |
| heavy_s1 | 155 (77.5%) | 155 (77.5%) | 155 (77.5%) | 153 (76.5%) | 136 (68.0%) |
| heavy_s2 | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 142 (71.0%) | 136 (68.0%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 54 successes | 0 | 0 |
| frozen_s2 | 0 of 27 successes | 0 | 0 |
| heavy_s1 | 0 of 156 successes | 0 | 0 |
| heavy_s2 | 0 of 145 successes | 0 | 0 |

Paired two-seed task change: +55.00 points (95% CI +49.06 to +60.94).

Paired two-seed cooperative change: +55.25 points (95% CI +49.30 to +61.20).

## heavy_clean: < -15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 67 | 40.3% (29.4 to 52.3) | **35.8% (25.4 to 47.8)** | 35.8% (25.4 to 47.8) | 3 of 27 (11.1%) |
| frozen_s2 | 67 | 14.9% (8.3 to 25.3) | **14.9% (8.3 to 25.3)** | 14.9% (8.3 to 25.3) | 0 of 10 (0.0%) |
| heavy_s1 | 67 | 95.5% (87.6 to 98.5) | **95.5% (87.6 to 98.5)** | 95.5% (87.6 to 98.5) | 0 of 64 (0.0%) |
| heavy_s2 | 67 | 94.0% (85.6 to 97.7) | **94.0% (85.6 to 97.7)** | 94.0% (85.6 to 97.7) | 0 of 63 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 27 (40.3%) | 24 (35.8%) | 24 (35.8%) | 23 (34.3%) | 22 (32.8%) |
| frozen_s2 | 10 (14.9%) | 10 (14.9%) | 10 (14.9%) | 10 (14.9%) | 9 (13.4%) |
| heavy_s1 | 64 (95.5%) | 64 (95.5%) | 64 (95.5%) | 64 (95.5%) | 54 (80.6%) |
| heavy_s2 | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 59 (88.1%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 27 (40.3%) | 24 (35.8%) | 24 (35.8%) | 23 (34.3%) | 20 (29.9%) |
| frozen_s2 | 10 (14.9%) | 10 (14.9%) | 10 (14.9%) | 10 (14.9%) | 9 (13.4%) |
| heavy_s1 | 64 (95.5%) | 64 (95.5%) | 64 (95.5%) | 62 (92.5%) | 48 (71.6%) |
| heavy_s2 | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 61 (91.0%) | 58 (86.6%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 27 successes | 0 | 0 |
| frozen_s2 | 0 of 10 successes | 0 | 0 |
| heavy_s1 | 0 of 64 successes | 0 | 0 |
| heavy_s2 | 0 of 63 successes | 0 | 0 |

Paired two-seed task change: +67.16 points (95% CI +58.19 to +76.14).

Paired two-seed cooperative change: +69.40 points (95% CI +60.57 to +78.23).

## heavy_clean: -15° to +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 70 | 38.6% (28.0 to 50.3) | **38.6% (28.0 to 50.3)** | 38.6% (28.0 to 50.3) | 0 of 27 (0.0%) |
| frozen_s2 | 70 | 24.3% (15.8 to 35.5) | **24.3% (15.8 to 35.5)** | 24.3% (15.8 to 35.5) | 0 of 17 (0.0%) |
| heavy_s1 | 70 | 90.0% (80.8 to 95.1) | **90.0% (80.8 to 95.1)** | 90.0% (80.8 to 95.1) | 0 of 63 (0.0%) |
| heavy_s2 | 70 | 87.1% (77.3 to 93.1) | **87.1% (77.3 to 93.1)** | 87.1% (77.3 to 93.1) | 0 of 61 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 27 (38.6%) | 27 (38.6%) | 27 (38.6%) | 27 (38.6%) | 27 (38.6%) |
| frozen_s2 | 17 (24.3%) | 17 (24.3%) | 17 (24.3%) | 17 (24.3%) | 16 (22.9%) |
| heavy_s1 | 63 (90.0%) | 63 (90.0%) | 63 (90.0%) | 63 (90.0%) | 62 (88.6%) |
| heavy_s2 | 61 (87.1%) | 61 (87.1%) | 61 (87.1%) | 61 (87.1%) | 59 (84.3%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 27 (38.6%) | 27 (38.6%) | 27 (38.6%) | 27 (38.6%) | 20 (28.6%) |
| frozen_s2 | 17 (24.3%) | 17 (24.3%) | 17 (24.3%) | 17 (24.3%) | 16 (22.9%) |
| heavy_s1 | 63 (90.0%) | 63 (90.0%) | 63 (90.0%) | 63 (90.0%) | 60 (85.7%) |
| heavy_s2 | 61 (87.1%) | 61 (87.1%) | 61 (87.1%) | 61 (87.1%) | 59 (84.3%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 27 successes | 0 | 0 |
| frozen_s2 | 0 of 17 successes | 0 | 0 |
| heavy_s1 | 0 of 63 successes | 0 | 0 |
| heavy_s2 | 0 of 61 successes | 0 | 0 |

Paired two-seed task change: +57.14 points (95% CI +47.12 to +67.17).

Paired two-seed cooperative change: +57.14 points (95% CI +47.12 to +67.17).

## heavy_clean: > +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 63 | 0.0% (-0.0 to 5.7) | **0.0% (-0.0 to 5.7)** | 0.0% (-0.0 to 5.7) | n/a |
| frozen_s2 | 63 | 0.0% (-0.0 to 5.7) | **0.0% (-0.0 to 5.7)** | 0.0% (-0.0 to 5.7) | n/a |
| heavy_s1 | 63 | 46.0% (34.3 to 58.2) | **44.4% (32.8 to 56.7)** | 44.4% (32.8 to 56.7) | 1 of 29 (3.4%) |
| heavy_s2 | 63 | 33.3% (22.9 to 45.6) | **31.7% (21.6 to 44.0)** | 31.7% (21.6 to 44.0) | 1 of 21 (4.8%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 28 (44.4%) | 28 (44.4%) | 28 (44.4%) | 28 (44.4%) | 27 (42.9%) |
| heavy_s2 | 20 (31.7%) | 20 (31.7%) | 20 (31.7%) | 20 (31.7%) | 18 (28.6%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 28 (44.4%) | 28 (44.4%) | 28 (44.4%) | 28 (44.4%) | 28 (44.4%) |
| heavy_s2 | 20 (31.7%) | 20 (31.7%) | 20 (31.7%) | 20 (31.7%) | 19 (30.2%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 0 successes | 0 | 0 |
| frozen_s2 | 0 of 0 successes | 0 | 0 |
| heavy_s1 | 0 of 29 successes | 0 | 0 |
| heavy_s2 | 0 of 21 successes | 0 | 0 |

Paired two-seed task change: +39.68 points (95% CI +28.78 to +50.58).

Paired two-seed cooperative change: +38.10 points (95% CI +27.30 to +48.89).

| policy | falls | lost/tipped | timeouts | overshoots | mean push share A |
|---|---|---|---|---|---|
| frozen_s1 | 8 | 0 | 138 | 0 | 80.1% |
| frozen_s2 | 9 | 2 | 162 | 0 | 88.6% |
| heavy_s1 | 1 | 0 | 43 | 0 | 61.0% |
| heavy_s2 | 0 | 3 | 52 | 0 | 62.2% |

## heavy_noisy: overall

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 200 | 20.0% (15.0 to 26.1) | **19.5% (14.6 to 25.5)** | 18.5% (13.7 to 24.5) | 1 of 40 (2.5%) |
| frozen_s2 | 200 | 13.0% (9.0 to 18.4) | **12.0% (8.2 to 17.2)** | 12.0% (8.2 to 17.2) | 2 of 26 (7.7%) |
| heavy_s1 | 200 | 72.5% (65.9 to 78.2) | **72.0% (65.4 to 77.8)** | 72.0% (65.4 to 77.8) | 1 of 145 (0.7%) |
| heavy_s2 | 200 | 68.5% (61.8 to 74.5) | **68.5% (61.8 to 74.5)** | 68.5% (61.8 to 74.5) | 0 of 137 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 40 (20.0%) | 39 (19.5%) | 39 (19.5%) | 37 (18.5%) | 33 (16.5%) |
| frozen_s2 | 26 (13.0%) | 26 (13.0%) | 24 (12.0%) | 24 (12.0%) | 22 (11.0%) |
| heavy_s1 | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 136 (68.0%) |
| heavy_s2 | 137 (68.5%) | 137 (68.5%) | 137 (68.5%) | 137 (68.5%) | 132 (66.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 40 (20.0%) | 39 (19.5%) | 37 (18.5%) | 37 (18.5%) | 29 (14.5%) |
| frozen_s2 | 26 (13.0%) | 25 (12.5%) | 24 (12.0%) | 24 (12.0%) | 20 (10.0%) |
| heavy_s1 | 144 (72.0%) | 144 (72.0%) | 144 (72.0%) | 143 (71.5%) | 136 (68.0%) |
| heavy_s2 | 137 (68.5%) | 137 (68.5%) | 137 (68.5%) | 136 (68.0%) | 133 (66.5%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 2 of 40 successes | 2 | 0 |
| frozen_s2 | 0 of 26 successes | 0 | 0 |
| heavy_s1 | 0 of 145 successes | 0 | 0 |
| heavy_s2 | 0 of 137 successes | 0 | 0 |

Paired two-seed task change: +54.00 points (95% CI +48.34 to +59.66).

Paired two-seed cooperative change: +54.50 points (95% CI +48.81 to +60.19).

## heavy_noisy: < -15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 67 | 35.8% (25.4 to 47.8) | **34.3% (24.1 to 46.3)** | 31.3% (21.5 to 43.2) | 1 of 24 (4.2%) |
| frozen_s2 | 67 | 20.9% (12.9 to 32.1) | **19.4% (11.7 to 30.4)** | 19.4% (11.7 to 30.4) | 1 of 14 (7.1%) |
| heavy_s1 | 67 | 94.0% (85.6 to 97.7) | **94.0% (85.6 to 97.7)** | 94.0% (85.6 to 97.7) | 0 of 63 (0.0%) |
| heavy_s2 | 67 | 89.6% (80.0 to 94.8) | **89.6% (80.0 to 94.8)** | 89.6% (80.0 to 94.8) | 0 of 60 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 24 (35.8%) | 23 (34.3%) | 23 (34.3%) | 21 (31.3%) | 18 (26.9%) |
| frozen_s2 | 14 (20.9%) | 14 (20.9%) | 13 (19.4%) | 13 (19.4%) | 12 (17.9%) |
| heavy_s1 | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 56 (83.6%) |
| heavy_s2 | 60 (89.6%) | 60 (89.6%) | 60 (89.6%) | 60 (89.6%) | 59 (88.1%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 24 (35.8%) | 23 (34.3%) | 21 (31.3%) | 21 (31.3%) | 15 (22.4%) |
| frozen_s2 | 14 (20.9%) | 13 (19.4%) | 13 (19.4%) | 13 (19.4%) | 11 (16.4%) |
| heavy_s1 | 63 (94.0%) | 63 (94.0%) | 63 (94.0%) | 62 (92.5%) | 56 (83.6%) |
| heavy_s2 | 60 (89.6%) | 60 (89.6%) | 60 (89.6%) | 59 (88.1%) | 59 (88.1%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 2 of 24 successes | 2 | 0 |
| frozen_s2 | 0 of 14 successes | 0 | 0 |
| heavy_s1 | 0 of 63 successes | 0 | 0 |
| heavy_s2 | 0 of 60 successes | 0 | 0 |

Paired two-seed task change: +63.43 points (95% CI +53.98 to +72.89).

Paired two-seed cooperative change: +64.93 points (95% CI +55.60 to +74.25).

## heavy_noisy: -15° to +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 59 | 27.1% (17.4 to 39.6) | **27.1% (17.4 to 39.6)** | 27.1% (17.4 to 39.6) | 0 of 16 (0.0%) |
| frozen_s2 | 59 | 20.3% (12.0 to 32.3) | **18.6% (10.7 to 30.4)** | 18.6% (10.7 to 30.4) | 1 of 12 (8.3%) |
| heavy_s1 | 59 | 86.4% (75.5 to 93.0) | **86.4% (75.5 to 93.0)** | 86.4% (75.5 to 93.0) | 0 of 51 (0.0%) |
| heavy_s2 | 59 | 86.4% (75.5 to 93.0) | **86.4% (75.5 to 93.0)** | 86.4% (75.5 to 93.0) | 0 of 51 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 16 (27.1%) | 16 (27.1%) | 16 (27.1%) | 16 (27.1%) | 15 (25.4%) |
| frozen_s2 | 12 (20.3%) | 12 (20.3%) | 11 (18.6%) | 11 (18.6%) | 10 (16.9%) |
| heavy_s1 | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 50 (84.7%) |
| heavy_s2 | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 50 (84.7%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 16 (27.1%) | 16 (27.1%) | 16 (27.1%) | 16 (27.1%) | 14 (23.7%) |
| frozen_s2 | 12 (20.3%) | 12 (20.3%) | 11 (18.6%) | 11 (18.6%) | 9 (15.3%) |
| heavy_s1 | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 50 (84.7%) |
| heavy_s2 | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 51 (86.4%) | 50 (84.7%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 16 successes | 0 | 0 |
| frozen_s2 | 0 of 12 successes | 0 | 0 |
| heavy_s1 | 0 of 51 successes | 0 | 0 |
| heavy_s2 | 0 of 51 successes | 0 | 0 |

Paired two-seed task change: +62.71 points (95% CI +53.06 to +72.36).

Paired two-seed cooperative change: +63.56 points (95% CI +53.84 to +73.28).

## heavy_noisy: > +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 74 | 0.0% (0.0 to 4.9) | **0.0% (0.0 to 4.9)** | 0.0% (0.0 to 4.9) | n/a |
| frozen_s2 | 74 | 0.0% (0.0 to 4.9) | **0.0% (0.0 to 4.9)** | 0.0% (0.0 to 4.9) | n/a |
| heavy_s1 | 74 | 41.9% (31.3 to 53.3) | **40.5% (30.1 to 51.9)** | 40.5% (30.1 to 51.9) | 1 of 31 (3.2%) |
| heavy_s2 | 74 | 35.1% (25.2 to 46.5) | **35.1% (25.2 to 46.5)** | 35.1% (25.2 to 46.5) | 0 of 26 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) |
| heavy_s2 | 26 (35.1%) | 26 (35.1%) | 26 (35.1%) | 26 (35.1%) | 23 (31.1%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) | 30 (40.5%) |
| heavy_s2 | 26 (35.1%) | 26 (35.1%) | 26 (35.1%) | 26 (35.1%) | 24 (32.4%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 0 successes | 0 | 0 |
| frozen_s2 | 0 of 0 successes | 0 | 0 |
| heavy_s1 | 0 of 31 successes | 0 | 0 |
| heavy_s2 | 0 of 26 successes | 0 | 0 |

Paired two-seed task change: +38.51 points (95% CI +29.36 to +47.66).

Paired two-seed cooperative change: +37.84 points (95% CI +28.64 to +47.04).

| policy | falls | lost/tipped | timeouts | overshoots | mean push share A |
|---|---|---|---|---|---|
| frozen_s1 | 8 | 3 | 149 | 0 | 82.5% |
| frozen_s2 | 6 | 1 | 167 | 0 | 90.1% |
| heavy_s1 | 3 | 0 | 52 | 0 | 60.3% |
| heavy_s2 | 0 | 4 | 59 | 0 | 63.4% |

## light_clean: overall

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 200 | 96.0% (92.3 to 98.0) | **50.5% (43.6 to 57.4)** | 50.5% (43.6 to 57.4) | 91 of 192 (47.4%) |
| frozen_s2 | 200 | 98.5% (95.7 to 99.5) | **44.0% (37.3 to 50.9)** | 44.0% (37.3 to 50.9) | 109 of 197 (55.3%) |
| heavy_s1 | 200 | 25.5% (20.0 to 32.0) | **22.0% (16.8 to 28.2)** | 22.0% (16.8 to 28.2) | 7 of 51 (13.7%) |
| heavy_s2 | 200 | 28.0% (22.2 to 34.6) | **19.5% (14.6 to 25.5)** | 19.5% (14.6 to 25.5) | 17 of 56 (30.4%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 101 (50.5%) | 101 (50.5%) | 101 (50.5%) | 101 (50.5%) | 100 (50.0%) |
| frozen_s2 | 88 (44.0%) | 88 (44.0%) | 88 (44.0%) | 88 (44.0%) | 84 (42.0%) |
| heavy_s1 | 46 (23.0%) | 44 (22.0%) | 44 (22.0%) | 44 (22.0%) | 39 (19.5%) |
| heavy_s2 | 40 (20.0%) | 39 (19.5%) | 39 (19.5%) | 39 (19.5%) | 36 (18.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 101 (50.5%) | 101 (50.5%) | 101 (50.5%) | 101 (50.5%) | 74 (37.0%) |
| frozen_s2 | 88 (44.0%) | 88 (44.0%) | 88 (44.0%) | 87 (43.5%) | 63 (31.5%) |
| heavy_s1 | 45 (22.5%) | 44 (22.0%) | 44 (22.0%) | 44 (22.0%) | 38 (19.0%) |
| heavy_s2 | 40 (20.0%) | 39 (19.5%) | 39 (19.5%) | 39 (19.5%) | 33 (16.5%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 192 successes | 0 | 0 |
| frozen_s2 | 0 of 197 successes | 0 | 0 |
| heavy_s1 | 0 of 51 successes | 0 | 0 |
| heavy_s2 | 0 of 56 successes | 0 | 0 |

Paired two-seed task change: -70.50 points (95% CI -75.61 to -65.39).

Paired two-seed cooperative change: -26.50 points (95% CI -32.67 to -20.33).

## light_clean: < -15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 67 | 97.0% (89.8 to 99.2) | **97.0% (89.8 to 99.2)** | 97.0% (89.8 to 99.2) | 0 of 65 (0.0%) |
| frozen_s2 | 67 | 98.5% (92.0 to 99.7) | **98.5% (92.0 to 99.7)** | 98.5% (92.0 to 99.7) | 0 of 66 (0.0%) |
| heavy_s1 | 67 | 29.9% (20.2 to 41.7) | **28.4% (19.0 to 40.1)** | 28.4% (19.0 to 40.1) | 1 of 20 (5.0%) |
| heavy_s2 | 67 | 22.4% (14.1 to 33.7) | **22.4% (14.1 to 33.7)** | 22.4% (14.1 to 33.7) | 0 of 15 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 65 (97.0%) | 65 (97.0%) | 65 (97.0%) | 65 (97.0%) | 64 (95.5%) |
| frozen_s2 | 66 (98.5%) | 66 (98.5%) | 66 (98.5%) | 66 (98.5%) | 63 (94.0%) |
| heavy_s1 | 20 (29.9%) | 19 (28.4%) | 19 (28.4%) | 19 (28.4%) | 14 (20.9%) |
| heavy_s2 | 15 (22.4%) | 15 (22.4%) | 15 (22.4%) | 15 (22.4%) | 13 (19.4%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 65 (97.0%) | 65 (97.0%) | 65 (97.0%) | 65 (97.0%) | 45 (67.2%) |
| frozen_s2 | 66 (98.5%) | 66 (98.5%) | 66 (98.5%) | 66 (98.5%) | 46 (68.7%) |
| heavy_s1 | 20 (29.9%) | 19 (28.4%) | 19 (28.4%) | 19 (28.4%) | 14 (20.9%) |
| heavy_s2 | 15 (22.4%) | 15 (22.4%) | 15 (22.4%) | 15 (22.4%) | 11 (16.4%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 65 successes | 0 | 0 |
| frozen_s2 | 0 of 66 successes | 0 | 0 |
| heavy_s1 | 0 of 20 successes | 0 | 0 |
| heavy_s2 | 0 of 15 successes | 0 | 0 |

Paired two-seed task change: -71.64 points (95% CI -79.50 to -63.78).

Paired two-seed cooperative change: -72.39 points (95% CI -80.26 to -64.51).

## light_clean: -15° to +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 67 | 98.5% (92.0 to 99.7) | **53.7% (41.9 to 65.1)** | 53.7% (41.9 to 65.1) | 30 of 66 (45.5%) |
| frozen_s2 | 67 | 100.0% (94.6 to 100.0) | **32.8% (22.8 to 44.7)** | 32.8% (22.8 to 44.7) | 45 of 67 (67.2%) |
| heavy_s1 | 67 | 37.3% (26.7 to 49.3) | **37.3% (26.7 to 49.3)** | 37.3% (26.7 to 49.3) | 0 of 25 (0.0%) |
| heavy_s2 | 67 | 38.8% (28.0 to 50.8) | **35.8% (25.4 to 47.8)** | 35.8% (25.4 to 47.8) | 2 of 26 (7.7%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 36 (53.7%) | 36 (53.7%) | 36 (53.7%) | 36 (53.7%) | 36 (53.7%) |
| frozen_s2 | 22 (32.8%) | 22 (32.8%) | 22 (32.8%) | 22 (32.8%) | 21 (31.3%) |
| heavy_s1 | 25 (37.3%) | 25 (37.3%) | 25 (37.3%) | 25 (37.3%) | 25 (37.3%) |
| heavy_s2 | 25 (37.3%) | 24 (35.8%) | 24 (35.8%) | 24 (35.8%) | 23 (34.3%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 36 (53.7%) | 36 (53.7%) | 36 (53.7%) | 36 (53.7%) | 29 (43.3%) |
| frozen_s2 | 22 (32.8%) | 22 (32.8%) | 22 (32.8%) | 21 (31.3%) | 17 (25.4%) |
| heavy_s1 | 25 (37.3%) | 25 (37.3%) | 25 (37.3%) | 25 (37.3%) | 24 (35.8%) |
| heavy_s2 | 25 (37.3%) | 24 (35.8%) | 24 (35.8%) | 24 (35.8%) | 22 (32.8%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 66 successes | 0 | 0 |
| frozen_s2 | 0 of 67 successes | 0 | 0 |
| heavy_s1 | 0 of 25 successes | 0 | 0 |
| heavy_s2 | 0 of 26 successes | 0 | 0 |

Paired two-seed task change: -61.19 points (95% CI -70.70 to -51.68).

Paired two-seed cooperative change: -6.72 points (95% CI -16.47 to +3.04).

## light_clean: > +15°

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| frozen_s1 | 66 | 92.4% (83.5 to 96.7) | **0.0% (0.0 to 5.5)** | 0.0% (0.0 to 5.5) | 61 of 61 (100.0%) |
| frozen_s2 | 66 | 97.0% (89.6 to 99.2) | **0.0% (0.0 to 5.5)** | 0.0% (0.0 to 5.5) | 64 of 64 (100.0%) |
| heavy_s1 | 66 | 9.1% (4.2 to 18.4) | **0.0% (0.0 to 5.5)** | 0.0% (0.0 to 5.5) | 6 of 6 (100.0%) |
| heavy_s2 | 66 | 22.7% (14.3 to 34.2) | **0.0% (0.0 to 5.5)** | 0.0% (0.0 to 5.5) | 15 of 15 (100.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 1 (1.5%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| frozen_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| frozen_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s1 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_s2 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| frozen_s1 | 0 of 61 successes | 0 | 0 |
| frozen_s2 | 0 of 64 successes | 0 | 0 |
| heavy_s1 | 0 of 6 successes | 0 | 0 |
| heavy_s2 | 0 of 15 successes | 0 | 0 |

Paired two-seed task change: -78.79 points (95% CI -87.53 to -70.05).

Paired two-seed cooperative change: +0.00 points (95% CI +0.00 to +0.00).

| policy | falls | lost/tipped | timeouts | overshoots | mean push share A |
|---|---|---|---|---|---|
| frozen_s1 | 1 | 0 | 7 | 0 | 77.3% |
| frozen_s2 | 0 | 0 | 3 | 0 | 80.2% |
| heavy_s1 | 4 | 0 | 145 | 1 | 68.2% |
| heavy_s2 | 3 | 1 | 140 | 1 | 70.7% |

## Solo diagnostics: one duck held idle

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| heavy_clean__frozen_s2__A_idle | 200 | 0.0% (0.0 to 1.9) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | n/a |
| heavy_clean__heavy_s1__A_idle | 200 | 1.5% (0.5 to 4.3) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | 3 of 3 (100.0%) |
| heavy_clean__heavy_s2__A_idle | 200 | 0.0% (0.0 to 1.9) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | n/a |
| heavy_clean__frozen_s1__A_idle | 200 | 0.0% (0.0 to 1.9) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | n/a |
| heavy_clean__frozen_s1__B_idle | 200 | 0.0% (0.0 to 1.9) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | n/a |
| heavy_clean__heavy_s2__B_idle | 200 | 1.0% (0.3 to 3.6) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | 2 of 2 (100.0%) |
| heavy_clean__heavy_s1__B_idle | 200 | 4.5% (2.4 to 8.3) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | 9 of 9 (100.0%) |
| heavy_clean__frozen_s2__B_idle | 200 | 0.0% (0.0 to 1.9) | **0.0% (0.0 to 1.9)** | 0.0% (0.0 to 1.9) | n/a |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| heavy_clean__frozen_s2__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s1__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s2__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s1__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s1__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s2__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s1__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s2__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| heavy_clean__frozen_s2__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s1__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s2__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s1__A_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s1__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s2__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__heavy_s1__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| heavy_clean__frozen_s2__B_idle | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| heavy_clean__frozen_s2__A_idle | 0 of 0 successes | 0 | 0 |
| heavy_clean__heavy_s1__A_idle | 0 of 3 successes | 0 | 0 |
| heavy_clean__heavy_s2__A_idle | 0 of 0 successes | 0 | 0 |
| heavy_clean__frozen_s1__A_idle | 0 of 0 successes | 0 | 0 |
| heavy_clean__frozen_s1__B_idle | 0 of 0 successes | 0 | 0 |
| heavy_clean__heavy_s2__B_idle | 0 of 2 successes | 0 | 0 |
| heavy_clean__heavy_s1__B_idle | 0 of 9 successes | 0 | 0 |
| heavy_clean__frozen_s2__B_idle | 0 of 0 successes | 0 | 0 |

## Clips (local ignored runs directory)

- [s1_cooperative_success_start45.mp4](../../../runs/steering-heavy/videos/s1_cooperative_success_start45.mp4)
- [s1_failure_start186.mp4](../../../runs/steering-heavy/videos/s1_failure_start186.mp4)
- [s2_cooperative_success_start253.mp4](../../../runs/steering-heavy/videos/s2_cooperative_success_start253.mp4)
- [s2_failure_start186.mp4](../../../runs/steering-heavy/videos/s2_failure_start186.mp4)
