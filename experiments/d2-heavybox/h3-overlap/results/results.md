# h3 overlap: results

Written by `scripts/rl/run_h3_overlap.py`. Box 0.6 kg, 130-step limit, reward v1.1-t130 + 8.0 x the change in overlap, episodes end on the overlap rule (overlap at least 0.8). Every policy, h1 included, is evaluated in this environment, so an h1 episode continues after its box centre is inside, until 80% of the box is inside or time runs out. Deterministic, one episode per start. New rule = the overlap rule; old rule = the box centre inside (held 1 s at some point in the episode). Cooperative = that rule's success and each duck at least 25% of the contact impulse over the whole episode; 95% Wilson intervals for rates, normal 95% interval for mean overlap.

## Training

| seed | early check | pick (step) | check set at the pick: cooperative new / task new / mean overlap | wall time |
|---|---|---|---|---|
| 1 | 108/200 new-rule successes at 400000 | 2002944 | 133/200 / 133 / 0.726 | 81 min |
| 2 | 104/200 new-rule successes at 400000 | 1401408 | 121/200 / 122 / 0.706 | 74 min |
| 3 | 111/200 new-rule successes at 400000 | 1001408 | 127/200 / 128 / 0.721 | 68 min |

Check set, every kept checkpoint (cooperative new / task new / mean final overlap):

- seed 1: 200k 106/106/0.62, 401k 110/111/0.62, 601k 106/106/0.60, 801k 117/117/0.65, 1001k 105/105/0.59, 1201k 126/126/0.71, 1401k 119/119/0.68, 1601k 124/124/0.68, 1801k 123/123/0.69, 2002k 133/133/0.73
- seed 2: 200k 101/101/0.55, 401k 108/110/0.61, 601k 112/114/0.65, 801k 97/98/0.58, 1001k 113/114/0.65, 1201k 96/98/0.62, 1401k 121/122/0.71, 1601k 118/118/0.69, 1801k 105/106/0.67, 2002k 115/116/0.70
- seed 3: 200k 112/112/0.60, 401k 116/116/0.65, 601k 95/95/0.55, 801k 98/98/0.58, 1001k 127/128/0.72, 1201k 114/114/0.68, 1401k 118/119/0.73, 1601k 96/96/0.62, 1801k 101/102/0.63, 2002k 116/116/0.68

## Results

### Check set (heavy box, L2 start noise; used for picking and for the decision rule)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h1 seed 1 | 200 | 48.0% (41.2 to 54.9) | **48.0% (41.2 to 54.9)** | 64.5% (57.7 to 70.8) | 62.0% (55.1 to 68.4) | **0.572 (0.515 to 0.630)** | 0.00 / 0.75 / 1.00 | 88 / 14 / 98 | not run | not run | 4/200 | 2/200 | 1/200 | 97/200 | 74 (129) | 73 (130) |
| h1 seed 2 (h1 best) | 200 | 51.5% (44.6 to 58.3) | **51.5% (44.6 to 58.3)** | 66.5% (59.7 to 72.7) | 65.0% (58.2 to 71.3) | **0.581 (0.521 to 0.642)** | 0.00 / 0.84 / 1.00 | 84 / 9 / 107 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 6/200 | 2/200 | 1/200 | 88/200 | 74 (117) | 74 (130) |
| h1 seed 3 | 200 | 44.0% (37.3 to 50.9) | **43.5% (36.8 to 50.4)** | 60.0% (53.1 to 66.5) | 59.0% (52.1 to 65.6) | **0.462 (0.398 to 0.526)** | 0.00 / 0.25 / 1.00 | 110 / 1 / 89 | not run | not run | 6/200 | 3/200 | 1/200 | 102/200 | 74 (129) | 73 (129) |
| h3 seed 1 (pick, step 2002944) | 200 | 66.5% (59.7 to 72.7) | **66.5% (59.7 to 72.7)** | 72.5% (65.9 to 78.2) | 72.5% (65.9 to 78.2) | **0.726 (0.671 to 0.780)** | 0.00 / 0.95 / 1.00 | 50 / 11 / 139 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 8/200 | 1/200 | 0/200 | 58/200 | 78 (128) | 76 (128) |
| h3 seed 2 (pick, step 1401408) | 200 | 61.0% (54.1 to 67.5) | **60.5% (53.6 to 67.0)** | 68.0% (61.2 to 74.1) | 67.5% (60.7 to 73.6) | **0.706 (0.654 to 0.758)** | 0.00 / 0.92 / 1.00 | 56 / 17 / 127 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 6/200 | 0/200 | 0/200 | 72/200 | 77 (129) | 73 (127) |
| h3 seed 3 (pick, step 1001408) | 200 | 64.0% (57.1 to 70.3) | **63.5% (56.6 to 69.9)** | 66.5% (59.7 to 72.7) | 66.0% (59.2 to 72.2) | **0.721 (0.668 to 0.773)** | 0.00 / 0.94 / 1.00 | 51 / 15 / 134 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 4/200 | 0/200 | 0/200 | 68/200 | 76 (127) | 73 (128) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h1 seed 1 | new | 96 | 0 (0%) | 0 (0%) | 0 (0%) | 96 (100%) |
| h1 seed 1 | old | 129 | 4 (3%) | 1 (1%) | 2 (2%) | 122 (95%) |
| h1 seed 2 (h1 best) | new | 103 | 0 (0%) | 0 (0%) | 0 (0%) | 103 (100%) |
| h1 seed 2 (h1 best) | old | 133 | 2 (2%) | 1 (1%) | 2 (2%) | 128 (96%) |
| h1 seed 3 | new | 88 | 0 (0%) | 1 (1%) | 1 (1%) | 86 (98%) |
| h1 seed 3 | old | 120 | 1 (1%) | 1 (1%) | 6 (5%) | 112 (93%) |
| h3 seed 1 (pick, step 2002944) | new | 133 | 0 (0%) | 0 (0%) | 1 (1%) | 132 (99%) |
| h3 seed 1 (pick, step 2002944) | old | 145 | 0 (0%) | 0 (0%) | 2 (1%) | 143 (99%) |
| h3 seed 2 (pick, step 1401408) | new | 122 | 0 (0%) | 1 (1%) | 3 (2%) | 118 (97%) |
| h3 seed 2 (pick, step 1401408) | old | 136 | 0 (0%) | 1 (1%) | 8 (6%) | 127 (93%) |
| h3 seed 3 (pick, step 1001408) | new | 128 | 0 (0%) | 1 (1%) | 0 (0%) | 127 (99%) |
| h3 seed 3 (pick, step 1001408) | old | 133 | 0 (0%) | 1 (1%) | 0 (0%) | 132 (99%) |

h3 (the 3 seeds averaged per start) minus h1 (its 3 seeds averaged per start), same starts, percentage points unless stated: cooperative success new rule +15.8 (+12.0 to +19.7); seeds +18.5, +9.0, +20.0; **measurable**. Cooperative success old rule +6.7 (+3.3 to +10.1); seeds +10.5, +2.5, +7.0; **measurable**. Task success new rule +16.0 (+12.2 to +19.8); seeds +18.5, +9.5, +20.0; **measurable**. Task success old rule +5.3 (+1.9 to +8.8); seeds +8.0, +1.5, +6.5; **measurable**. Final overlap (fraction of the box, x100) +17.9 (+14.8 to +21.0); seeds +15.3, +12.4, +25.9; **measurable**.

h3 (the 3 seeds averaged per start) minus h1 best (seed 2), same starts, percentage points unless stated: cooperative success new rule +12.0 (+6.8 to +17.2); seeds +15.0, +9.0, +12.0; **measurable**. Cooperative success old rule +3.7 (-1.4 to +8.7); seeds +7.5, +2.5, +1.0; no measurable difference. Task success new rule +12.3 (+7.1 to +17.6); seeds +15.0, +9.5, +12.5; **measurable**. Task success old rule +2.5 (-2.6 to +7.6); seeds +6.0, +1.5, +0.0; no measurable difference. Final overlap (fraction of the box, x100) +13.6 (+9.3 to +17.9); seeds +14.4, +12.4, +13.9; **measurable**.

### Test set: clean, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_clean_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h1 seed 1 | 200 | 51.0% (44.1 to 57.8) | **51.0% (44.1 to 57.8)** | 71.5% (64.9 to 77.3) | 70.5% (63.8 to 76.4) | **0.594 (0.539 to 0.649)** | 0.00 / 0.81 / 1.00 | 84 / 13 / 103 | not run | not run | 5/200 | 0/200 | 0/200 | 93/200 | 74 (129) | 72 (129) |
| h1 seed 2 (h1 best) | 200 | 55.0% (48.1 to 61.7) | **55.0% (48.1 to 61.7)** | 71.0% (64.4 to 76.8) | 71.0% (64.4 to 76.8) | **0.603 (0.545 to 0.661)** | 0.00 / 0.85 / 1.00 | 81 / 7 / 112 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 3/200 | 0/200 | 1/200 | 86/200 | 72 (124) | 71 (126) |
| h1 seed 3 | 200 | 52.5% (45.6 to 59.3) | **52.5% (45.6 to 59.3)** | 69.5% (62.8 to 75.5) | 69.0% (62.3 to 75.0) | **0.533 (0.471 to 0.596)** | 0.00 / 0.83 / 1.00 | 89 / 4 / 107 | not run | not run | 10/200 | 1/200 | 0/200 | 84/200 | 73 (122) | 71 (128) |
| h3 seed 1 (pick, step 2002944) | 200 | 74.5% (68.0 to 80.0) | **74.5% (68.0 to 80.0)** | 80.5% (74.5 to 85.4) | 80.5% (74.5 to 85.4) | **0.812 (0.767 to 0.857)** | 0.00 / 0.97 / 1.00 | 30 / 13 / 157 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 8/200 | 1/200 | 0/200 | 42/200 | 78 (129) | 77 (130) |
| h3 seed 2 (pick, step 1401408) | 200 | 67.5% (60.7 to 73.6) | **67.5% (60.7 to 73.6)** | 73.0% (66.5 to 78.7) | 73.0% (66.5 to 78.7) | **0.759 (0.710 to 0.807)** | 0.09 / 0.95 / 1.00 | 44 / 14 / 142 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 6/200 | 0/200 | 0/200 | 59/200 | 74 (127) | 72 (125) |
| h3 seed 3 (pick, step 1001408) | 200 | 63.0% (56.1 to 69.4) | **63.0% (56.1 to 69.4)** | 70.5% (63.8 to 76.4) | 70.5% (63.8 to 76.4) | **0.724 (0.675 to 0.773)** | 0.07 / 0.91 / 1.00 | 52 / 20 / 128 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 2/200 | 1/200 | 0/200 | 71/200 | 74 (130) | 73 (129) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h1 seed 1 | new | 102 | 0 (0%) | 0 (0%) | 0 (0%) | 102 (100%) |
| h1 seed 1 | old | 143 | 2 (1%) | 0 (0%) | 1 (1%) | 140 (98%) |
| h1 seed 2 (h1 best) | new | 110 | 0 (0%) | 0 (0%) | 0 (0%) | 110 (100%) |
| h1 seed 2 (h1 best) | old | 142 | 0 (0%) | 0 (0%) | 0 (0%) | 142 (100%) |
| h1 seed 3 | new | 105 | 0 (0%) | 0 (0%) | 0 (0%) | 105 (100%) |
| h1 seed 3 | old | 139 | 1 (1%) | 0 (0%) | 9 (6%) | 129 (93%) |
| h3 seed 1 (pick, step 2002944) | new | 149 | 0 (0%) | 0 (0%) | 0 (0%) | 149 (100%) |
| h3 seed 1 (pick, step 2002944) | old | 161 | 0 (0%) | 0 (0%) | 2 (1%) | 159 (99%) |
| h3 seed 2 (pick, step 1401408) | new | 135 | 0 (0%) | 0 (0%) | 1 (1%) | 134 (99%) |
| h3 seed 2 (pick, step 1401408) | old | 146 | 0 (0%) | 0 (0%) | 1 (1%) | 145 (99%) |
| h3 seed 3 (pick, step 1001408) | new | 126 | 0 (0%) | 0 (0%) | 0 (0%) | 126 (100%) |
| h3 seed 3 (pick, step 1001408) | old | 141 | 0 (0%) | 0 (0%) | 2 (1%) | 139 (99%) |

h3 (the 3 seeds averaged per start) minus h1 (its 3 seeds averaged per start), same starts, percentage points unless stated: cooperative success new rule +15.5 (+11.5 to +19.5); seeds +23.5, +12.5, +10.5; **measurable**. Cooperative success old rule +4.5 (+1.0 to +8.0); seeds +10.0, +2.0, +1.5; **measurable**. Task success new rule +15.5 (+11.5 to +19.5); seeds +23.5, +12.5, +10.5; **measurable**. Task success old rule +4.0 (+0.5 to +7.5); seeds +9.0, +2.0, +1.0; **measurable**. Final overlap (fraction of the box, x100) +18.8 (+15.3 to +22.3); seeds +21.8, +15.6, +19.1; **measurable**.

h3 (the 3 seeds averaged per start) minus h1 best (seed 2), same starts, percentage points unless stated: cooperative success new rule +13.3 (+7.8 to +18.8); seeds +19.5, +12.5, +8.0; **measurable**. Cooperative success old rule +3.7 (-1.6 to +8.9); seeds +9.5, +2.0, -0.5; no measurable difference. Task success new rule +13.3 (+7.8 to +18.8); seeds +19.5, +12.5, +8.0; **measurable**. Task success old rule +3.7 (-1.6 to +8.9); seeds +9.5, +2.0, -0.5; no measurable difference. Final overlap (fraction of the box, x100) +16.2 (+11.4 to +21.0); seeds +20.9, +15.6, +12.1; **measurable**.

### Test set: L2, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L2_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h1 seed 1 | 200 | 45.0% (38.3 to 51.9) | **45.0% (38.3 to 51.9)** | 65.5% (58.7 to 71.7) | 64.0% (57.1 to 70.3) | **0.589 (0.534 to 0.643)** | 0.00 / 0.70 / 1.00 | 84 / 21 / 95 | not run | not run | 0/200 | 0/200 | 0/200 | 110/200 | 74 (127) | 73 (130) |
| h1 seed 2 (h1 best) | 200 | 50.0% (43.1 to 56.9) | **50.0% (43.1 to 56.9)** | 66.5% (59.7 to 72.7) | 64.5% (57.7 to 70.8) | **0.575 (0.516 to 0.635)** | 0.00 / 0.84 / 1.00 | 89 / 7 / 104 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 6/200 | 2/200 | 0/200 | 92/200 | 73 (129) | 72 (130) |
| h1 seed 3 | 200 | 41.0% (34.4 to 47.9) | **41.0% (34.4 to 47.9)** | 61.5% (54.6 to 68.0) | 60.0% (53.1 to 66.5) | **0.455 (0.393 to 0.517)** | 0.00 / 0.26 / 1.00 | 110 / 8 / 82 | not run | not run | 6/200 | 2/200 | 0/200 | 110/200 | 70 (95) | 72 (128) |
| h3 seed 1 (pick, step 2002944) | 200 | 76.0% (69.6 to 81.4) | **76.0% (69.6 to 81.4)** | 81.5% (75.5 to 86.3) | 81.5% (75.5 to 86.3) | **0.813 (0.769 to 0.858)** | 0.09 / 0.99 / 1.00 | 31 / 14 / 155 | 0.0% (0.0 to 1.9) | 1.0% (0.3 to 3.6) | 7/200 | 1/200 | 0/200 | 40/200 | 79 (128) | 77 (129) |
| h3 seed 2 (pick, step 1401408) | 200 | 58.0% (51.1 to 64.6) | **56.5% (49.6 to 63.2)** | 65.0% (58.2 to 71.3) | 63.0% (56.1 to 69.4) | **0.694 (0.642 to 0.747)** | 0.00 / 0.92 / 1.00 | 59 / 18 / 123 | 0.0% (0.0 to 1.9) | 0.5% (0.1 to 2.8) | 3/200 | 1/200 | 0/200 | 80/200 | 75 (129) | 73 (129) |
| h3 seed 3 (pick, step 1001408) | 200 | 60.0% (53.1 to 66.5) | **60.0% (53.1 to 66.5)** | 67.0% (60.2 to 73.1) | 66.5% (59.7 to 72.7) | **0.728 (0.678 to 0.779)** | 0.00 / 0.92 / 1.00 | 45 / 24 / 131 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 0/200 | 0/200 | 0/200 | 80/200 | 74 (130) | 73 (128) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h1 seed 1 | new | 90 | 0 (0%) | 0 (0%) | 0 (0%) | 90 (100%) |
| h1 seed 1 | old | 131 | 3 (2%) | 0 (0%) | 3 (2%) | 125 (95%) |
| h1 seed 2 (h1 best) | new | 100 | 0 (0%) | 0 (0%) | 0 (0%) | 100 (100%) |
| h1 seed 2 (h1 best) | old | 133 | 1 (1%) | 3 (2%) | 2 (2%) | 127 (95%) |
| h1 seed 3 | new | 82 | 0 (0%) | 0 (0%) | 0 (0%) | 82 (100%) |
| h1 seed 3 | old | 123 | 2 (2%) | 1 (1%) | 8 (7%) | 112 (91%) |
| h3 seed 1 (pick, step 2002944) | new | 152 | 0 (0%) | 0 (0%) | 2 (1%) | 150 (99%) |
| h3 seed 1 (pick, step 2002944) | old | 163 | 0 (0%) | 0 (0%) | 2 (1%) | 161 (99%) |
| h3 seed 2 (pick, step 1401408) | new | 116 | 1 (1%) | 2 (2%) | 1 (1%) | 112 (97%) |
| h3 seed 2 (pick, step 1401408) | old | 130 | 1 (1%) | 3 (2%) | 1 (1%) | 125 (96%) |
| h3 seed 3 (pick, step 1001408) | new | 120 | 0 (0%) | 0 (0%) | 0 (0%) | 120 (100%) |
| h3 seed 3 (pick, step 1001408) | old | 134 | 1 (1%) | 0 (0%) | 1 (1%) | 132 (99%) |

h3 (the 3 seeds averaged per start) minus h1 (its 3 seeds averaged per start), same starts, percentage points unless stated: cooperative success new rule +18.8 (+14.9 to +22.7); seeds +31.0, +6.5, +19.0; **measurable**. Cooperative success old rule +7.5 (+4.0 to +11.0); seeds +17.5, -1.5, +6.5; no measurable difference. Task success new rule +19.3 (+15.4 to +23.2); seeds +31.0, +8.0, +19.0; **measurable**. Task success old rule +6.7 (+3.0 to +10.4); seeds +16.0, -1.5, +5.5; no measurable difference. Final overlap (fraction of the box, x100) +20.6 (+17.2 to +24.0); seeds +22.5, +11.9, +27.4; **measurable**.

h3 (the 3 seeds averaged per start) minus h1 best (seed 2), same starts, percentage points unless stated: cooperative success new rule +14.2 (+8.7 to +19.6); seeds +26.0, +6.5, +10.0; **measurable**. Cooperative success old rule +5.8 (+0.4 to +11.2); seeds +17.0, -1.5, +2.0; no measurable difference. Task success new rule +14.7 (+9.2 to +20.1); seeds +26.0, +8.0, +10.0; **measurable**. Task success old rule +4.7 (-0.8 to +10.1); seeds +15.0, -1.5, +0.5; no measurable difference. Final overlap (fraction of the box, x100) +17.0 (+12.2 to +21.8); seeds +23.8, +11.9, +15.3; **measurable**.

### Test set: noisy, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_noisy_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h1 seed 1 | 200 | 50.0% (43.1 to 56.9) | **50.0% (43.1 to 56.9)** | 69.5% (62.8 to 75.5) | 69.5% (62.8 to 75.5) | **0.607 (0.554 to 0.661)** | 0.00 / 0.81 / 1.00 | 81 / 18 / 101 | not run | not run | 1/200 | 2/200 | 0/200 | 97/200 | 72 (124) | 70 (123) |
| h1 seed 2 (h1 best) | 200 | 56.5% (49.6 to 63.2) | **56.5% (49.6 to 63.2)** | 71.0% (64.4 to 76.8) | 70.5% (63.8 to 76.4) | **0.628 (0.570 to 0.686)** | 0.00 / 0.88 / 1.00 | 75 / 11 / 114 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 3/200 | 2/200 | 0/200 | 82/200 | 73 (125) | 72 (124) |
| h1 seed 3 | 200 | 46.0% (39.2 to 52.9) | **46.0% (39.2 to 52.9)** | 64.5% (57.7 to 70.8) | 64.0% (57.1 to 70.3) | **0.493 (0.429 to 0.556)** | 0.00 / 0.41 / 1.00 | 102 / 6 / 92 | not run | not run | 4/200 | 1/200 | 0/200 | 103/200 | 70 (119) | 70 (129) |
| h3 seed 1 (pick, step 2002944) | 200 | 70.5% (63.8 to 76.4) | **70.5% (63.8 to 76.4)** | 76.0% (69.6 to 81.4) | 76.0% (69.6 to 81.4) | **0.772 (0.722 to 0.822)** | 0.00 / 0.98 / 1.00 | 37 / 16 / 147 | 0.5% (0.1 to 2.8) | 0.5% (0.1 to 2.8) | 9/200 | 1/200 | 0/200 | 49/200 | 77 (130) | 75 (130) |
| h3 seed 2 (pick, step 1401408) | 200 | 63.5% (56.6 to 69.9) | **63.5% (56.6 to 69.9)** | 72.0% (65.4 to 77.8) | 72.0% (65.4 to 77.8) | **0.738 (0.689 to 0.787)** | 0.06 / 0.95 / 1.00 | 48 / 22 / 130 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 4/200 | 1/200 | 0/200 | 68/200 | 74 (128) | 73 (125) |
| h3 seed 3 (pick, step 1001408) | 200 | 59.0% (52.1 to 65.6) | **59.0% (52.1 to 65.6)** | 66.5% (59.7 to 72.7) | 66.5% (59.7 to 72.7) | **0.711 (0.659 to 0.763)** | 0.03 / 0.93 / 1.00 | 55 / 21 / 124 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 2/200 | 1/200 | 0/200 | 79/200 | 74 (125) | 73 (130) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h1 seed 1 | new | 100 | 0 (0%) | 0 (0%) | 0 (0%) | 100 (100%) |
| h1 seed 1 | old | 139 | 0 (0%) | 0 (0%) | 4 (3%) | 135 (97%) |
| h1 seed 2 (h1 best) | new | 113 | 0 (0%) | 0 (0%) | 1 (1%) | 112 (99%) |
| h1 seed 2 (h1 best) | old | 142 | 0 (0%) | 1 (1%) | 2 (1%) | 139 (98%) |
| h1 seed 3 | new | 92 | 0 (0%) | 0 (0%) | 0 (0%) | 92 (100%) |
| h1 seed 3 | old | 129 | 1 (1%) | 0 (0%) | 6 (5%) | 122 (95%) |
| h3 seed 1 (pick, step 2002944) | new | 141 | 0 (0%) | 0 (0%) | 1 (1%) | 140 (99%) |
| h3 seed 1 (pick, step 2002944) | old | 152 | 0 (0%) | 0 (0%) | 2 (1%) | 150 (99%) |
| h3 seed 2 (pick, step 1401408) | new | 127 | 0 (0%) | 0 (0%) | 4 (3%) | 123 (97%) |
| h3 seed 2 (pick, step 1401408) | old | 144 | 0 (0%) | 0 (0%) | 6 (4%) | 138 (96%) |
| h3 seed 3 (pick, step 1001408) | new | 118 | 0 (0%) | 0 (0%) | 1 (1%) | 117 (99%) |
| h3 seed 3 (pick, step 1001408) | old | 133 | 0 (0%) | 0 (0%) | 2 (2%) | 131 (98%) |

h3 (the 3 seeds averaged per start) minus h1 (its 3 seeds averaged per start), same starts, percentage points unless stated: cooperative success new rule +13.5 (+9.5 to +17.5); seeds +20.5, +7.0, +13.0; **measurable**. Cooperative success old rule +3.5 (+0.3 to +6.7); seeds +6.5, +1.5, +2.5; **measurable**. Task success new rule +13.5 (+9.5 to +17.5); seeds +20.5, +7.0, +13.0; **measurable**. Task success old rule +3.2 (-0.1 to +6.4); seeds +6.5, +1.0, +2.0; no measurable difference. Final overlap (fraction of the box, x100) +16.4 (+13.3 to +19.6); seeds +16.5, +11.0, +21.9; **measurable**.

h3 (the 3 seeds averaged per start) minus h1 best (seed 2), same starts, percentage points unless stated: cooperative success new rule +7.8 (+2.3 to +13.4); seeds +14.0, +7.0, +2.5; **measurable**. Cooperative success old rule +1.0 (-4.2 to +6.2); seeds +5.5, +1.5, -4.0; no measurable difference. Task success new rule +7.8 (+2.3 to +13.4); seeds +14.0, +7.0, +2.5; **measurable**. Task success old rule +0.5 (-4.7 to +5.7); seeds +5.0, +1.0, -4.5; no measurable difference. Final overlap (fraction of the box, x100) +11.2 (+6.6 to +15.8); seeds +14.4, +11.0, +8.3; **measurable**.

### Test set: L1, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L1_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h1 seed 1 | 200 | 44.5% (37.8 to 51.4) | **44.5% (37.8 to 51.4)** | 67.0% (60.2 to 73.1) | 63.5% (56.6 to 69.9) | **0.543 (0.487 to 0.599)** | 0.00 / 0.54 / 1.00 | 97 / 12 / 91 | not run | not run | 4/200 | 4/200 | 0/200 | 103/200 | 74 (127) | 73 (130) |
| h1 seed 2 (h1 best) | 200 | 55.0% (48.1 to 61.7) | **55.0% (48.1 to 61.7)** | 71.5% (64.9 to 77.3) | 69.5% (62.8 to 75.5) | **0.615 (0.558 to 0.673)** | 0.00 / 0.86 / 1.00 | 77 / 11 / 112 | 0.0% (0.0 to 1.9) | 0.5% (0.1 to 2.8) | 11/200 | 1/200 | 0/200 | 78/200 | 70 (126) | 72 (130) |
| h1 seed 3 | 200 | 45.5% (38.7 to 52.4) | **45.5% (38.7 to 52.4)** | 62.5% (55.6 to 68.9) | 61.0% (54.1 to 67.5) | **0.493 (0.430 to 0.557)** | 0.00 / 0.43 / 1.00 | 101 / 4 / 95 | not run | not run | 8/200 | 3/200 | 0/200 | 98/200 | 73 (125) | 72 (130) |
| h3 seed 1 (pick, step 2002944) | 200 | 72.0% (65.4 to 77.8) | **72.0% (65.4 to 77.8)** | 78.0% (71.8 to 83.2) | 78.0% (71.8 to 83.2) | **0.757 (0.705 to 0.809)** | 0.00 / 0.96 / 1.00 | 42 / 10 / 148 | 0.0% (0.0 to 1.9) | 0.5% (0.1 to 2.8) | 13/200 | 0/200 | 0/200 | 43/200 | 77 (129) | 75 (129) |
| h3 seed 2 (pick, step 1401408) | 200 | 56.0% (49.1 to 62.7) | **56.0% (49.1 to 62.7)** | 62.0% (55.1 to 68.4) | 61.5% (54.6 to 68.0) | **0.668 (0.613 to 0.723)** | 0.00 / 0.89 / 1.00 | 66 / 16 / 118 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 7/200 | 1/200 | 1/200 | 79/200 | 73 (129) | 70 (123) |
| h3 seed 3 (pick, step 1001408) | 200 | 62.5% (55.6 to 68.9) | **62.5% (55.6 to 68.9)** | 70.0% (63.3 to 75.9) | 68.0% (61.2 to 74.1) | **0.722 (0.670 to 0.774)** | 0.00 / 0.95 / 1.00 | 52 / 18 / 130 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 11/200 | 1/200 | 0/200 | 63/200 | 74 (121) | 73 (130) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h1 seed 1 | new | 89 | 0 (0%) | 0 (0%) | 0 (0%) | 89 (100%) |
| h1 seed 1 | old | 134 | 7 (5%) | 0 (0%) | 0 (0%) | 127 (95%) |
| h1 seed 2 (h1 best) | new | 110 | 0 (0%) | 0 (0%) | 0 (0%) | 110 (100%) |
| h1 seed 2 (h1 best) | old | 143 | 3 (2%) | 1 (1%) | 0 (0%) | 139 (97%) |
| h1 seed 3 | new | 91 | 0 (0%) | 0 (0%) | 1 (1%) | 90 (99%) |
| h1 seed 3 | old | 125 | 2 (2%) | 1 (1%) | 10 (8%) | 112 (90%) |
| h3 seed 1 (pick, step 2002944) | new | 144 | 0 (0%) | 0 (0%) | 0 (0%) | 144 (100%) |
| h3 seed 1 (pick, step 2002944) | old | 156 | 0 (0%) | 0 (0%) | 1 (1%) | 155 (99%) |
| h3 seed 2 (pick, step 1401408) | new | 112 | 0 (0%) | 0 (0%) | 1 (1%) | 111 (99%) |
| h3 seed 2 (pick, step 1401408) | old | 124 | 0 (0%) | 1 (1%) | 1 (1%) | 122 (98%) |
| h3 seed 3 (pick, step 1001408) | new | 125 | 0 (0%) | 0 (0%) | 0 (0%) | 125 (100%) |
| h3 seed 3 (pick, step 1001408) | old | 140 | 4 (3%) | 0 (0%) | 2 (1%) | 134 (96%) |

h3 (the 3 seeds averaged per start) minus h1 (its 3 seeds averaged per start), same starts, percentage points unless stated: cooperative success new rule +15.2 (+11.3 to +19.0); seeds +27.5, +1.0, +17.0; **measurable**. Cooperative success old rule +4.5 (+0.7 to +8.3); seeds +14.5, -8.0, +7.0; no measurable difference. Task success new rule +15.2 (+11.3 to +19.0); seeds +27.5, +1.0, +17.0; **measurable**. Task success old rule +3.0 (-1.1 to +7.1); seeds +11.0, -9.5, +7.5; no measurable difference. Final overlap (fraction of the box, x100) +16.5 (+12.9 to +20.1); seeds +21.4, +5.3, +22.9; **measurable**.

h3 (the 3 seeds averaged per start) minus h1 best (seed 2), same starts, percentage points unless stated: cooperative success new rule +8.5 (+3.2 to +13.8); seeds +17.0, +1.0, +7.5; **measurable**. Cooperative success old rule -0.3 (-5.3 to +4.7); seeds +8.5, -8.0, -1.5; no measurable difference. Task success new rule +8.5 (+3.2 to +13.8); seeds +17.0, +1.0, +7.5; **measurable**. Task success old rule -1.5 (-6.8 to +3.8); seeds +6.5, -9.5, -1.5; no measurable difference. Final overlap (fraction of the box, x100) +10.0 (+5.3 to +14.8); seeds +14.1, +5.3, +10.7; **measurable**.

## Decision rule (check set)

- (1) Cooperative success under the NEW rule measurably above h1's: **yes** (+15.8 (+12.0 to +19.7); seeds +18.5, +9.0, +20.0; **measurable**).
- (2) Mean final overlap measurably higher than h1's: **yes** (+17.9 (+14.8 to +21.0); seeds +15.3, +12.4, +25.9; **measurable**, in overlap points).
- (3) Cooperative success under the OLD rule not measurably worse (interval of h3 minus h1 not entirely below 0): **yes** (+6.7 (+3.3 to +10.1); seeds +10.5, +2.5, +7.0; **measurable**).
- **h3 works: yes.**

## Full pipeline (r6 rendezvous, then the push policy; h3 box task; `experiments/test_sets/rendezvous_large.json`)

| push policy | n | docked | task new | **cooperative new** | task old | cooperative old | mean final overlap (95%) | under 50 / 50-80 / over 80% | push endings |
|---|---|---|---|---|---|---|---|---|---|
| h1 seed 2 (h1 best) | 200 | 168/200 | 51.0% (44.1 to 57.8) | **51.0% (44.1 to 57.8)** | 69.5% (62.8 to 75.5) | 64.0% (57.1 to 70.3) | 0.612 (0.556 to 0.669) | 82 / 12 / 106 | fall 9, success 102, timeout 89 |
| h3 seed 1 (pick, step 2002944) | 200 | 168/200 | 65.0% (58.2 to 71.3) | **65.0% (58.2 to 71.3)** | 75.0% (68.6 to 80.5) | 75.0% (68.6 to 80.5) | 0.744 (0.693 to 0.795) | 42 / 21 / 137 | box_lost 1, box_tipped 1, fall 10, success 130, timeout 58 |

h3 seed 1 (pick, step 2002944) minus h1 best, same starts (one seed each, so no seed rule): cooperative new +14.0 (+7.3 to +20.7); seeds +14.0; **measurable**. Cooperative old +11.0 (+5.1 to +16.9); seeds +11.0; **measurable**. Final overlap +13.1 (+7.6 to +18.7); seeds +13.1; **measurable**.

## Clips

- `deep_placement_start001.gif`: deep placement, start 1, ended success in 77 steps, final overlap 1.00, weaker duck's share 0.4599
- `deep_placement_start002.gif`: deep placement, start 2, ended success in 67 steps, final overlap 1.00, weaker duck's share 0.49850000000000005
- `failure_start004.gif`: failure, start 4, ended timeout in 130 steps, final overlap 0.00, weaker duck's share 0.2717
- `solo_test_duck_a_idle_start001.gif`: solo test duck a idle, start 1, ended timeout in 130 steps, final overlap 0.00, weaker duck's share 0.0
