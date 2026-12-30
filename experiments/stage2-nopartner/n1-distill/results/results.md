# n1 (no partner in view): results

Written by `scripts/rl/run_n1_nopartner.py`. Box 0.6 kg, 130-step limit, reward v1.1-t130 + 8.0 x the change in overlap, episodes end on the overlap rule (overlap at least 0.8); the students see no partner entries and 4 stacked views, the teacher (h3 seed 1) its own full view. Deterministic, one episode per start. New rule = the 80% overlap rule (the headline); old rule = the box centre inside (held 1 s at some point). Cooperative = that rule's success and each duck at least 25% of the contact impulse; 95% Wilson intervals for rates, a normal 95% interval for mean overlap.

## Distillation

Teacher `runs/d2-heavybox-h3/s1/best.zip` (sha256 2027c2ee4ee7), student `runs/stage2-nopartner-n1/distill/n1.zip` (sha256 8d4be79d96d5, 60 inputs), 53671 teacher steps, then DAgger: round 0 107342 samples, R2 speed 0.958, turn 0.849; round 1 145274 samples, R2 speed 0.966, turn 0.868; round 2 182826 samples, R2 speed 0.966, turn 0.875; round 3 218504 samples, R2 speed 0.966, turn 0.871.

## Training

| seed | early check | pick (step) | check set at the pick: cooperative / task / mean overlap | wall time |
|---|---|---|---|---|
| 1 | 127/200 task successes at 400000 | 1201408 | 147/200 / 147 / 0.829 | 81 min |
| 2 | 121/200 task successes at 400000 | 2002944 | 145/200 / 145 / 0.772 | 108 min |
| 3 | 114/200 task successes at 400000 | 2002944 | 140/200 / 140 / 0.762 | 69 min |

Check set, every kept checkpoint (cooperative / task / mean final overlap):

- seed 1: 200k 70/70/0.38, 401k 130/130/0.78, 601k 121/121/0.71, 801k 121/121/0.71, 1001k 134/134/0.75, 1201k 147/147/0.83, 1401k 130/130/0.77, 1601k 126/126/0.75, 1801k 127/127/0.73, 2002k 136/136/0.74
- seed 2: 200k 83/83/0.51, 401k 123/123/0.72, 601k 128/128/0.73, 801k 124/124/0.74, 1001k 131/131/0.74, 1201k 132/132/0.73, 1401k 140/140/0.76, 1601k 136/136/0.75, 1801k 142/142/0.75, 2002k 145/145/0.77
- seed 3: 200k 84/84/0.52, 401k 117/117/0.72, 601k 129/129/0.75, 801k 123/123/0.75, 1001k 129/129/0.74, 1201k 123/123/0.75, 1401k 139/139/0.76, 1601k 127/127/0.73, 1801k 135/135/0.76, 2002k 140/140/0.76

## Results

### Check set (heavy box, L2 start noise; used for picking and for the decision rule)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 200 | 66.5% (59.7 to 72.7) | **66.5% (59.7 to 72.7)** | 72.5% (65.9 to 78.2) | 72.5% (65.9 to 78.2) | **0.726 (0.671 to 0.780)** | 0.00 / 0.95 / 1.00 | 50 / 11 / 139 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 8/200 | 1/200 | 0/200 | 58/200 | 78 (128) | 76 (128) |
| distilled student, no PPO (no partner in view) | 200 | 70.0% (63.3 to 75.9) | **70.0% (63.3 to 75.9)** | 74.5% (68.0 to 80.0) | 74.5% (68.0 to 80.0) | **0.746 (0.694 to 0.799)** | 0.00 / 0.98 / 1.00 | 47 / 12 / 141 | not run | not run | 9/200 | 1/200 | 0/200 | 50/200 | 79 (130) | 77 (130) |
| n1 seed 1 (pick, step 1201408; no partner in view) | 200 | 73.5% (67.0 to 79.1) | **73.5% (67.0 to 79.1)** | 77.5% (71.2 to 82.7) | 77.0% (70.7 to 82.3) | **0.829 (0.784 to 0.874)** | 0.09 / 1.00 / 1.00 | 31 / 15 / 154 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 9/200 | 0/200 | 0/200 | 44/200 | 72 (124) | 73 (124) |
| n1 seed 2 (pick, step 2002944; no partner in view) | 200 | 72.5% (65.9 to 78.2) | **72.5% (65.9 to 78.2)** | 76.5% (70.2 to 81.8) | 76.0% (69.6 to 81.4) | **0.772 (0.719 to 0.825)** | 0.00 / 1.00 / 1.00 | 43 / 10 / 147 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 14/200 | 0/200 | 0/200 | 41/200 | 79 (129) | 79 (130) |
| n1 seed 3 (pick, step 2002944; no partner in view) | 200 | 70.0% (63.3 to 75.9) | **70.0% (63.3 to 75.9)** | 75.5% (69.1 to 80.9) | 75.5% (69.1 to 80.9) | **0.762 (0.709 to 0.815)** | 0.00 / 1.00 / 1.00 | 46 / 12 / 142 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 13/200 | 0/200 | 0/200 | 47/200 | 75 (130) | 74 (123) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | new | 133 | 0 (0%) | 0 (0%) | 1 (1%) | 132 (99%) |
| h3 seed 1 (teacher, sees its partner) | old | 145 | 0 (0%) | 0 (0%) | 2 (1%) | 143 (99%) |
| distilled student, no PPO (no partner in view) | new | 140 | 0 (0%) | 0 (0%) | 0 (0%) | 140 (100%) |
| distilled student, no PPO (no partner in view) | old | 149 | 0 (0%) | 0 (0%) | 3 (2%) | 146 (98%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | new | 147 | 0 (0%) | 0 (0%) | 0 (0%) | 147 (100%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | old | 155 | 0 (0%) | 1 (1%) | 0 (0%) | 154 (99%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | new | 145 | 0 (0%) | 0 (0%) | 3 (2%) | 142 (98%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | old | 153 | 0 (0%) | 1 (1%) | 4 (3%) | 148 (97%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | new | 140 | 0 (0%) | 0 (0%) | 2 (1%) | 138 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | old | 151 | 0 (0%) | 0 (0%) | 5 (3%) | 146 (97%) |

Check set: cooperative success / task success (80% rule) by the box's start angle

| policy | turned < -15 deg | -15 to +15 deg | turned > +15 deg |
|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 61/69 (88%) / 61/69 | 50/62 (81%) / 50/62 | 22/69 (32%) / 22/69 |
| distilled student, no PPO (no partner in view) | 63/69 (91%) / 63/69 | 50/62 (81%) / 50/62 | 27/69 (39%) / 27/69 |
| n1 seed 1 (pick, step 1201408; no partner in view) | 66/69 (96%) / 66/69 | 54/62 (87%) / 54/62 | 27/69 (39%) / 27/69 |
| n1 seed 2 (pick, step 2002944; no partner in view) | 60/69 (87%) / 60/69 | 51/62 (82%) / 51/62 | 34/69 (49%) / 34/69 |
| n1 seed 3 (pick, step 2002944; no partner in view) | 65/69 (94%) / 65/69 | 42/62 (68%) / 42/62 | 33/69 (48%) / 33/69 |

n1 (the 3 seeds averaged per start) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +5.5 (+0.1 to +10.9); seeds +7.0, +6.0, +3.5; **measurable**. Cooperative success old rule +3.7 (-1.2 to +8.6); seeds +4.5, +3.5, +3.0; no measurable difference. Task success new rule +5.5 (+0.1 to +10.9); seeds +7.0, +6.0, +3.5; **measurable**. Task success old rule +4.0 (-0.9 to +8.9); seeds +5.0, +4.0, +3.0; no measurable difference. Final overlap (fraction of the box, x100) +6.2 (+1.7 to +10.7); seeds +10.4, +4.7, +3.7; **measurable**.

the distilled student (no PPO) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +3.5 (-2.9 to +9.9); seeds +3.5; no measurable difference. Cooperative success old rule +2.0 (-4.2 to +8.2); seeds +2.0; no measurable difference. Task success new rule +3.5 (-2.9 to +9.9); seeds +3.5; no measurable difference. Task success old rule +2.0 (-4.2 to +8.2); seeds +2.0; no measurable difference. Final overlap (fraction of the box, x100) +2.1 (-3.3 to +7.4); seeds +2.1; no measurable difference.

n1 (the 3 seeds averaged per start) minus the distilled student, same starts, percentage points unless stated: cooperative success new rule +2.0 (-3.3 to +7.3); seeds +3.5, +2.5, +0.0; no measurable difference. Cooperative success old rule +1.7 (-3.4 to +6.7); seeds +2.5, +1.5, +1.0; no measurable difference. Task success new rule +2.0 (-3.3 to +7.3); seeds +3.5, +2.5, +0.0; no measurable difference. Task success old rule +2.0 (-3.1 to +7.1); seeds +3.0, +2.0, +1.0; no measurable difference. Final overlap (fraction of the box, x100) +4.2 (-0.5 to +8.8); seeds +8.3, +2.6, +1.6; no measurable difference.

### Test set: clean, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_clean_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 200 | 74.5% (68.0 to 80.0) | **74.5% (68.0 to 80.0)** | 80.5% (74.5 to 85.4) | 80.5% (74.5 to 85.4) | **0.812 (0.767 to 0.857)** | 0.00 / 0.97 / 1.00 | 30 / 13 / 157 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 8/200 | 1/200 | 0/200 | 42/200 | 78 (129) | 77 (130) |
| distilled student, no PPO (no partner in view) | 200 | 76.0% (69.6 to 81.4) | **76.0% (69.6 to 81.4)** | 79.0% (72.8 to 84.1) | 79.0% (72.8 to 84.1) | **0.795 (0.748 to 0.842)** | 0.00 / 0.96 / 1.00 | 36 / 9 / 155 | not run | not run | 9/200 | 0/200 | 0/200 | 39/200 | 77 (130) | 74 (130) |
| n1 seed 1 (pick, step 1201408; no partner in view) | 200 | 73.5% (67.0 to 79.1) | **73.5% (67.0 to 79.1)** | 77.5% (71.2 to 82.7) | 77.5% (71.2 to 82.7) | **0.838 (0.797 to 0.880)** | 0.33 / 1.00 / 1.00 | 28 / 20 / 152 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 10/200 | 1/200 | 0/200 | 42/200 | 71 (120) | 72 (127) |
| n1 seed 2 (pick, step 2002944; no partner in view) | 200 | 78.0% (71.8 to 83.2) | **78.0% (71.8 to 83.2)** | 81.5% (75.5 to 86.3) | 81.0% (75.0 to 85.8) | **0.815 (0.766 to 0.864)** | 0.00 / 1.00 / 1.00 | 35 / 8 / 157 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 7/200 | 2/200 | 0/200 | 35/200 | 79 (126) | 79 (126) |
| n1 seed 3 (pick, step 2002944; no partner in view) | 200 | 75.5% (69.1 to 80.9) | **75.5% (69.1 to 80.9)** | 76.5% (70.2 to 81.8) | 76.5% (70.2 to 81.8) | **0.804 (0.754 to 0.854)** | 0.00 / 1.00 / 1.00 | 38 / 8 / 154 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 8/200 | 0/200 | 0/200 | 41/200 | 71 (124) | 70 (124) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | new | 149 | 0 (0%) | 0 (0%) | 0 (0%) | 149 (100%) |
| h3 seed 1 (teacher, sees its partner) | old | 161 | 0 (0%) | 0 (0%) | 2 (1%) | 159 (99%) |
| distilled student, no PPO (no partner in view) | new | 152 | 0 (0%) | 0 (0%) | 5 (3%) | 147 (97%) |
| distilled student, no PPO (no partner in view) | old | 158 | 0 (0%) | 0 (0%) | 6 (4%) | 152 (96%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | new | 147 | 0 (0%) | 0 (0%) | 1 (1%) | 146 (99%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | old | 155 | 0 (0%) | 0 (0%) | 2 (1%) | 153 (99%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | new | 156 | 0 (0%) | 0 (0%) | 0 (0%) | 156 (100%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | old | 163 | 0 (0%) | 1 (1%) | 1 (1%) | 161 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | new | 151 | 0 (0%) | 0 (0%) | 0 (0%) | 151 (100%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | old | 153 | 0 (0%) | 0 (0%) | 2 (1%) | 151 (99%) |

Test set: clean, heavy box, 200 starts: cooperative success / task success (80% rule) by the box's start angle

| policy | turned < -15 deg | -15 to +15 deg | turned > +15 deg |
|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 64/67 (96%) / 64/67 | 56/70 (80%) / 56/70 | 29/63 (46%) / 29/63 |
| distilled student, no PPO (no partner in view) | 66/67 (99%) / 66/67 | 62/70 (89%) / 62/70 | 24/63 (38%) / 24/63 |
| n1 seed 1 (pick, step 1201408; no partner in view) | 67/67 (100%) / 67/67 | 60/70 (86%) / 60/70 | 20/63 (32%) / 20/63 |
| n1 seed 2 (pick, step 2002944; no partner in view) | 61/67 (91%) / 61/67 | 58/70 (83%) / 58/70 | 37/63 (59%) / 37/63 |
| n1 seed 3 (pick, step 2002944; no partner in view) | 67/67 (100%) / 67/67 | 57/70 (81%) / 57/70 | 27/63 (43%) / 27/63 |

n1 (the 3 seeds averaged per start) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +1.2 (-3.7 to +6.1); seeds -1.0, +3.5, +1.0; no measurable difference. Cooperative success old rule -2.2 (-7.0 to +2.7); seeds -3.0, +0.5, -4.0; no measurable difference. Task success new rule +1.2 (-3.7 to +6.1); seeds -1.0, +3.5, +1.0; no measurable difference. Task success old rule -2.0 (-6.8 to +2.8); seeds -3.0, +1.0, -4.0; no measurable difference. Final overlap (fraction of the box, x100) +0.7 (-3.8 to +5.3); seeds +2.7, +0.4, -0.8; no measurable difference.

the distilled student (no PPO) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +1.5 (-4.3 to +7.3); seeds +1.5; no measurable difference. Cooperative success old rule -1.5 (-7.3 to +4.3); seeds -1.5; no measurable difference. Task success new rule +1.5 (-4.3 to +7.3); seeds +1.5; no measurable difference. Task success old rule -1.5 (-7.3 to +4.3); seeds -1.5; no measurable difference. Final overlap (fraction of the box, x100) -1.6 (-7.0 to +3.7); seeds -1.6; no measurable difference.

n1 (the 3 seeds averaged per start) minus the distilled student, same starts, percentage points unless stated: cooperative success new rule -0.3 (-5.2 to +4.5); seeds -2.5, +2.0, -0.5; no measurable difference. Cooperative success old rule -0.7 (-5.3 to +3.9); seeds -1.5, +2.0, -2.5; no measurable difference. Task success new rule -0.3 (-5.2 to +4.5); seeds -2.5, +2.0, -0.5; no measurable difference. Task success old rule -0.5 (-5.1 to +4.1); seeds -1.5, +2.5, -2.5; no measurable difference. Final overlap (fraction of the box, x100) +2.4 (-1.8 to +6.6); seeds +4.3, +2.0, +0.8; no measurable difference.

### Test set: L2, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L2_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 200 | 76.0% (69.6 to 81.4) | **76.0% (69.6 to 81.4)** | 81.5% (75.5 to 86.3) | 81.5% (75.5 to 86.3) | **0.813 (0.769 to 0.858)** | 0.09 / 0.99 / 1.00 | 31 / 14 / 155 | 0.0% (0.0 to 1.9) | 1.0% (0.3 to 3.6) | 7/200 | 1/200 | 0/200 | 40/200 | 79 (128) | 77 (129) |
| distilled student, no PPO (no partner in view) | 200 | 70.5% (63.8 to 76.4) | **70.5% (63.8 to 76.4)** | 75.5% (69.1 to 80.9) | 75.5% (69.1 to 80.9) | **0.775 (0.724 to 0.825)** | 0.00 / 0.98 / 1.00 | 41 / 10 / 149 | not run | not run | 9/200 | 2/200 | 0/200 | 48/200 | 80 (129) | 78 (129) |
| n1 seed 1 (pick, step 1201408; no partner in view) | 200 | 72.0% (65.4 to 77.8) | **72.0% (65.4 to 77.8)** | 76.5% (70.2 to 81.8) | 76.5% (70.2 to 81.8) | **0.796 (0.748 to 0.845)** | 0.01 / 1.00 / 1.00 | 37 / 12 / 151 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 11/200 | 1/200 | 0/200 | 44/200 | 73 (120) | 73 (122) |
| n1 seed 2 (pick, step 2002944; no partner in view) | 200 | 73.0% (66.5 to 78.7) | **73.0% (66.5 to 78.7)** | 75.0% (68.6 to 80.5) | 75.0% (68.6 to 80.5) | **0.775 (0.722 to 0.828)** | 0.00 / 1.00 / 1.00 | 44 / 6 / 150 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 12/200 | 2/200 | 0/200 | 40/200 | 80 (123) | 80 (126) |
| n1 seed 3 (pick, step 2002944; no partner in view) | 200 | 74.0% (67.5 to 79.6) | **74.0% (67.5 to 79.6)** | 80.0% (73.9 to 85.0) | 80.0% (73.9 to 85.0) | **0.785 (0.734 to 0.836)** | 0.00 / 1.00 / 1.00 | 40 / 11 / 149 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 14/200 | 0/200 | 0/200 | 38/200 | 72 (118) | 73 (118) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | new | 152 | 0 (0%) | 0 (0%) | 2 (1%) | 150 (99%) |
| h3 seed 1 (teacher, sees its partner) | old | 163 | 0 (0%) | 0 (0%) | 2 (1%) | 161 (99%) |
| distilled student, no PPO (no partner in view) | new | 141 | 0 (0%) | 0 (0%) | 1 (1%) | 140 (99%) |
| distilled student, no PPO (no partner in view) | old | 151 | 0 (0%) | 0 (0%) | 4 (3%) | 147 (97%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | new | 144 | 0 (0%) | 0 (0%) | 2 (1%) | 142 (99%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | old | 153 | 0 (0%) | 0 (0%) | 3 (2%) | 150 (98%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | new | 146 | 0 (0%) | 0 (0%) | 2 (1%) | 144 (99%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | old | 150 | 0 (0%) | 0 (0%) | 2 (1%) | 148 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | new | 148 | 0 (0%) | 0 (0%) | 2 (1%) | 146 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | old | 160 | 0 (0%) | 0 (0%) | 4 (2%) | 156 (98%) |

Test set: L2, heavy box, 200 starts: cooperative success / task success (80% rule) by the box's start angle

| policy | turned < -15 deg | -15 to +15 deg | turned > +15 deg |
|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 64/67 (96%) / 64/67 | 62/70 (89%) / 62/70 | 26/63 (41%) / 26/63 |
| distilled student, no PPO (no partner in view) | 60/67 (90%) / 60/67 | 56/70 (80%) / 56/70 | 25/63 (40%) / 25/63 |
| n1 seed 1 (pick, step 1201408; no partner in view) | 63/67 (94%) / 63/67 | 60/70 (86%) / 60/70 | 21/63 (33%) / 21/63 |
| n1 seed 2 (pick, step 2002944; no partner in view) | 54/67 (81%) / 54/67 | 61/70 (87%) / 61/70 | 31/63 (49%) / 31/63 |
| n1 seed 3 (pick, step 2002944; no partner in view) | 66/67 (99%) / 66/67 | 54/70 (77%) / 54/70 | 28/63 (44%) / 28/63 |

n1 (the 3 seeds averaged per start) minus the teacher, same starts, percentage points unless stated: cooperative success new rule -3.0 (-8.4 to +2.4); seeds -4.0, -3.0, -2.0; no measurable difference. Cooperative success old rule -4.3 (-9.2 to +0.6); seeds -5.0, -6.5, -1.5; no measurable difference. Task success new rule -3.0 (-8.4 to +2.4); seeds -4.0, -3.0, -2.0; no measurable difference. Task success old rule -4.3 (-9.2 to +0.6); seeds -5.0, -6.5, -1.5; no measurable difference. Final overlap (fraction of the box, x100) -2.8 (-6.9 to +1.3); seeds -1.7, -3.8, -2.8; no measurable difference.

the distilled student (no PPO) minus the teacher, same starts, percentage points unless stated: cooperative success new rule -5.5 (-12.2 to +1.2); seeds -5.5; no measurable difference. Cooperative success old rule -6.0 (-12.0 to -0.0); seeds -6.0; **measurable**. Task success new rule -5.5 (-12.2 to +1.2); seeds -5.5; no measurable difference. Task success old rule -6.0 (-12.0 to -0.0); seeds -6.0; **measurable**. Final overlap (fraction of the box, x100) -3.9 (-9.5 to +1.8); seeds -3.9; no measurable difference.

n1 (the 3 seeds averaged per start) minus the distilled student, same starts, percentage points unless stated: cooperative success new rule +2.5 (-2.6 to +7.6); seeds +1.5, +2.5, +3.5; no measurable difference. Cooperative success old rule +1.7 (-3.3 to +6.6); seeds +1.0, -0.5, +4.5; no measurable difference. Task success new rule +2.5 (-2.6 to +7.6); seeds +1.5, +2.5, +3.5; no measurable difference. Task success old rule +1.7 (-3.3 to +6.6); seeds +1.0, -0.5, +4.5; no measurable difference. Final overlap (fraction of the box, x100) +1.1 (-3.5 to +5.6); seeds +2.2, +0.1, +1.0; no measurable difference.

### Test set: noisy, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_noisy_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 200 | 70.5% (63.8 to 76.4) | **70.5% (63.8 to 76.4)** | 76.0% (69.6 to 81.4) | 76.0% (69.6 to 81.4) | **0.772 (0.722 to 0.822)** | 0.00 / 0.98 / 1.00 | 37 / 16 / 147 | 0.5% (0.1 to 2.8) | 0.5% (0.1 to 2.8) | 9/200 | 1/200 | 0/200 | 49/200 | 77 (130) | 75 (130) |
| distilled student, no PPO (no partner in view) | 200 | 69.0% (62.3 to 75.0) | **69.0% (62.3 to 75.0)** | 72.5% (65.9 to 78.2) | 72.5% (65.9 to 78.2) | **0.749 (0.697 to 0.802)** | 0.00 / 0.98 / 1.00 | 46 / 10 / 144 | not run | not run | 8/200 | 3/200 | 0/200 | 51/200 | 79 (130) | 77 (130) |
| n1 seed 1 (pick, step 1201408; no partner in view) | 200 | 70.0% (63.3 to 75.9) | **70.0% (63.3 to 75.9)** | 76.0% (69.6 to 81.4) | 76.0% (69.6 to 81.4) | **0.820 (0.777 to 0.863)** | 0.25 / 1.00 / 1.00 | 31 / 23 / 146 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 9/200 | 1/200 | 0/200 | 50/200 | 71 (130) | 72 (130) |
| n1 seed 2 (pick, step 2002944; no partner in view) | 200 | 78.0% (71.8 to 83.2) | **78.0% (71.8 to 83.2)** | 82.0% (76.1 to 86.7) | 82.0% (76.1 to 86.7) | **0.843 (0.797 to 0.888)** | 0.00 / 1.00 / 1.00 | 27 / 12 / 161 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 6/200 | 0/200 | 0/200 | 38/200 | 79 (127) | 79 (129) |
| n1 seed 3 (pick, step 2002944; no partner in view) | 200 | 76.0% (69.6 to 81.4) | **76.0% (69.6 to 81.4)** | 80.5% (74.5 to 85.4) | 80.5% (74.5 to 85.4) | **0.808 (0.759 to 0.858)** | 0.00 / 1.00 / 1.00 | 36 / 7 / 157 | 0.0% (0.0 to 1.9) | 0.5% (0.1 to 2.8) | 12/200 | 1/200 | 0/200 | 35/200 | 73 (128) | 72 (125) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | new | 141 | 0 (0%) | 0 (0%) | 1 (1%) | 140 (99%) |
| h3 seed 1 (teacher, sees its partner) | old | 152 | 0 (0%) | 0 (0%) | 2 (1%) | 150 (99%) |
| distilled student, no PPO (no partner in view) | new | 138 | 0 (0%) | 0 (0%) | 4 (3%) | 134 (97%) |
| distilled student, no PPO (no partner in view) | old | 145 | 0 (0%) | 0 (0%) | 4 (3%) | 141 (97%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | new | 140 | 0 (0%) | 0 (0%) | 1 (1%) | 139 (99%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | old | 152 | 0 (0%) | 0 (0%) | 4 (3%) | 148 (97%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | new | 156 | 0 (0%) | 0 (0%) | 2 (1%) | 154 (99%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | old | 164 | 0 (0%) | 0 (0%) | 4 (2%) | 160 (98%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | new | 152 | 0 (0%) | 0 (0%) | 1 (1%) | 151 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | old | 161 | 0 (0%) | 0 (0%) | 4 (2%) | 157 (98%) |

Test set: noisy, heavy box, 200 starts: cooperative success / task success (80% rule) by the box's start angle

| policy | turned < -15 deg | -15 to +15 deg | turned > +15 deg |
|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 65/67 (97%) / 65/67 | 46/59 (78%) / 46/59 | 30/74 (41%) / 30/74 |
| distilled student, no PPO (no partner in view) | 63/67 (94%) / 63/67 | 47/59 (80%) / 47/59 | 28/74 (38%) / 28/74 |
| n1 seed 1 (pick, step 1201408; no partner in view) | 66/67 (99%) / 66/67 | 48/59 (81%) / 48/59 | 26/74 (35%) / 26/74 |
| n1 seed 2 (pick, step 2002944; no partner in view) | 62/67 (93%) / 62/67 | 54/59 (92%) / 54/59 | 40/74 (54%) / 40/74 |
| n1 seed 3 (pick, step 2002944; no partner in view) | 64/67 (96%) / 64/67 | 52/59 (88%) / 52/59 | 36/74 (49%) / 36/74 |

n1 (the 3 seeds averaged per start) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +4.2 (-1.4 to +9.7); seeds -0.5, +7.5, +5.5; no measurable difference. Cooperative success old rule +3.5 (-1.5 to +8.5); seeds +0.0, +6.0, +4.5; no measurable difference. Task success new rule +4.2 (-1.4 to +9.7); seeds -0.5, +7.5, +5.5; no measurable difference. Task success old rule +3.5 (-1.5 to +8.5); seeds +0.0, +6.0, +4.5; no measurable difference. Final overlap (fraction of the box, x100) +5.2 (+0.5 to +9.9); seeds +4.8, +7.1, +3.6; **measurable**.

the distilled student (no PPO) minus the teacher, same starts, percentage points unless stated: cooperative success new rule -1.5 (-8.2 to +5.2); seeds -1.5; no measurable difference. Cooperative success old rule -3.5 (-10.1 to +3.1); seeds -3.5; no measurable difference. Task success new rule -1.5 (-8.2 to +5.2); seeds -1.5; no measurable difference. Task success old rule -3.5 (-10.1 to +3.1); seeds -3.5; no measurable difference. Final overlap (fraction of the box, x100) -2.3 (-8.1 to +3.6); seeds -2.3; no measurable difference.

n1 (the 3 seeds averaged per start) minus the distilled student, same starts, percentage points unless stated: cooperative success new rule +5.7 (-0.1 to +11.4); seeds +1.0, +9.0, +7.0; no measurable difference. Cooperative success old rule +7.0 (+1.6 to +12.4); seeds +3.5, +9.5, +8.0; **measurable**. Task success new rule +5.7 (-0.1 to +11.4); seeds +1.0, +9.0, +7.0; no measurable difference. Task success old rule +7.0 (+1.6 to +12.4); seeds +3.5, +9.5, +8.0; **measurable**. Final overlap (fraction of the box, x100) +7.4 (+2.4 to +12.4); seeds +7.1, +9.3, +5.9; **measurable**.

### Test set: L1, heavy box, 200 starts (`experiments/test_sets/stage1_heavy_L1_200.json`)

| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 200 | 72.0% (65.4 to 77.8) | **72.0% (65.4 to 77.8)** | 78.0% (71.8 to 83.2) | 78.0% (71.8 to 83.2) | **0.757 (0.705 to 0.809)** | 0.00 / 0.96 / 1.00 | 42 / 10 / 148 | 0.0% (0.0 to 1.9) | 0.5% (0.1 to 2.8) | 13/200 | 0/200 | 0/200 | 43/200 | 77 (129) | 75 (129) |
| distilled student, no PPO (no partner in view) | 200 | 66.5% (59.7 to 72.7) | **66.5% (59.7 to 72.7)** | 71.5% (64.9 to 77.3) | 71.5% (64.9 to 77.3) | **0.730 (0.676 to 0.784)** | 0.00 / 0.97 / 1.00 | 49 / 13 / 138 | not run | not run | 12/200 | 2/200 | 0/200 | 53/200 | 76 (129) | 73 (129) |
| n1 seed 1 (pick, step 1201408; no partner in view) | 200 | 73.0% (66.5 to 78.7) | **73.0% (66.5 to 78.7)** | 77.5% (71.2 to 82.7) | 77.5% (71.2 to 82.7) | **0.828 (0.786 to 0.871)** | 0.26 / 1.00 / 1.00 | 30 / 17 / 153 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 7/200 | 0/200 | 0/200 | 47/200 | 72 (124) | 72 (129) |
| n1 seed 2 (pick, step 2002944; no partner in view) | 200 | 73.5% (67.0 to 79.1) | **73.5% (67.0 to 79.1)** | 76.5% (70.2 to 81.8) | 76.0% (69.6 to 81.4) | **0.778 (0.724 to 0.831)** | 0.00 / 1.00 / 1.00 | 41 / 11 / 148 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 15/200 | 1/200 | 0/200 | 37/200 | 79 (128) | 79 (128) |
| n1 seed 3 (pick, step 2002944; no partner in view) | 200 | 70.0% (63.3 to 75.9) | **70.0% (63.3 to 75.9)** | 74.5% (68.0 to 80.0) | 74.5% (68.0 to 80.0) | **0.757 (0.702 to 0.811)** | 0.00 / 1.00 / 1.00 | 46 / 10 / 144 | 0.0% (0.0 to 1.9) | 0.0% (0.0 to 1.9) | 10/200 | 1/200 | 0/200 | 49/200 | 72 (128) | 72 (128) |

Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:

| policy | rule | successes | 0-10% | 10-25% | 25-40% | 40-50% |
|---|---|---|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | new | 144 | 0 (0%) | 0 (0%) | 0 (0%) | 144 (100%) |
| h3 seed 1 (teacher, sees its partner) | old | 156 | 0 (0%) | 0 (0%) | 1 (1%) | 155 (99%) |
| distilled student, no PPO (no partner in view) | new | 133 | 0 (0%) | 0 (0%) | 0 (0%) | 133 (100%) |
| distilled student, no PPO (no partner in view) | old | 143 | 0 (0%) | 0 (0%) | 3 (2%) | 140 (98%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | new | 146 | 0 (0%) | 0 (0%) | 1 (1%) | 145 (99%) |
| n1 seed 1 (pick, step 1201408; no partner in view) | old | 155 | 0 (0%) | 0 (0%) | 4 (3%) | 151 (97%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | new | 147 | 0 (0%) | 0 (0%) | 0 (0%) | 147 (100%) |
| n1 seed 2 (pick, step 2002944; no partner in view) | old | 153 | 0 (0%) | 1 (1%) | 2 (1%) | 150 (98%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | new | 140 | 0 (0%) | 0 (0%) | 1 (1%) | 139 (99%) |
| n1 seed 3 (pick, step 2002944; no partner in view) | old | 149 | 0 (0%) | 0 (0%) | 3 (2%) | 146 (98%) |

Test set: L1, heavy box, 200 starts: cooperative success / task success (80% rule) by the box's start angle

| policy | turned < -15 deg | -15 to +15 deg | turned > +15 deg |
|---|---|---|---|
| h3 seed 1 (teacher, sees its partner) | 63/67 (94%) / 63/67 | 55/70 (79%) / 55/70 | 26/63 (41%) / 26/63 |
| distilled student, no PPO (no partner in view) | 62/67 (93%) / 62/67 | 48/70 (69%) / 48/70 | 23/63 (37%) / 23/63 |
| n1 seed 1 (pick, step 1201408; no partner in view) | 65/67 (97%) / 65/67 | 58/70 (83%) / 58/70 | 23/63 (37%) / 23/63 |
| n1 seed 2 (pick, step 2002944; no partner in view) | 59/67 (88%) / 59/67 | 54/70 (77%) / 54/70 | 34/63 (54%) / 34/63 |
| n1 seed 3 (pick, step 2002944; no partner in view) | 65/67 (97%) / 65/67 | 49/70 (70%) / 49/70 | 26/63 (41%) / 26/63 |

n1 (the 3 seeds averaged per start) minus the teacher, same starts, percentage points unless stated: cooperative success new rule +0.2 (-5.4 to +5.8); seeds +1.0, +1.5, -2.0; no measurable difference. Cooperative success old rule -2.0 (-7.3 to +3.3); seeds -0.5, -2.0, -3.5; no measurable difference. Task success new rule +0.2 (-5.4 to +5.8); seeds +1.0, +1.5, -2.0; no measurable difference. Task success old rule -1.8 (-7.1 to +3.5); seeds -0.5, -1.5, -3.5; no measurable difference. Final overlap (fraction of the box, x100) +3.1 (-1.8 to +7.9); seeds +7.1, +2.1, +0.0; no measurable difference.

the distilled student (no PPO) minus the teacher, same starts, percentage points unless stated: cooperative success new rule -5.5 (-12.0 to +1.0); seeds -5.5; no measurable difference. Cooperative success old rule -6.5 (-12.7 to -0.3); seeds -6.5; **measurable**. Task success new rule -5.5 (-12.0 to +1.0); seeds -5.5; no measurable difference. Task success old rule -6.5 (-12.7 to -0.3); seeds -6.5; **measurable**. Final overlap (fraction of the box, x100) -2.7 (-8.4 to +3.0); seeds -2.7; no measurable difference.

n1 (the 3 seeds averaged per start) minus the distilled student, same starts, percentage points unless stated: cooperative success new rule +5.7 (+0.0 to +11.3); seeds +6.5, +7.0, +3.5; **measurable**. Cooperative success old rule +4.5 (-0.9 to +9.9); seeds +6.0, +4.5, +3.0; no measurable difference. Task success new rule +5.7 (+0.0 to +11.3); seeds +6.5, +7.0, +3.5; **measurable**. Task success old rule +4.7 (-0.7 to +10.0); seeds +6.0, +5.0, +3.0; no measurable difference. Final overlap (fraction of the box, x100) +5.8 (+1.0 to +10.6); seeds +9.9, +4.8, +2.7; **measurable**.

## Cooperative success by target distance and box angle (test sets)

**h3 seed 1 (teacher, sees its partner)**: cooperative success (80% rule) by target distance within each box-angle bin. Close, middle and far are the thirds of that set's box-centre-to-target distances (the cut-offs are in metres).

| test set | box angle | close | middle | far |
|---|---|---|---|---|
| clean (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 20/21 (95%) | 17/19 (89%) |
| clean (< 0.69 / >= 0.74 m) | -15 to +15 deg | 15/22 (68%) | 20/22 (91%) | 21/26 (81%) |
| clean (< 0.69 / >= 0.74 m) | turned > +15 deg | 9/17 (53%) | 10/24 (42%) | 10/22 (45%) |
| L2 (< 0.69 / >= 0.74 m) | turned < -15 deg | 26/27 (96%) | 20/21 (95%) | 18/19 (95%) |
| L2 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 17/22 (77%) | 21/22 (95%) | 24/26 (92%) |
| L2 (< 0.69 / >= 0.74 m) | turned > +15 deg | 7/17 (41%) | 10/24 (42%) | 9/22 (41%) |
| noisy (< 0.68 / >= 0.75 m) | turned < -15 deg | 29/30 (97%) | 12/12 (100%) | 24/25 (96%) |
| noisy (< 0.68 / >= 0.75 m) | -15 to +15 deg | 10/16 (62%) | 18/21 (86%) | 18/22 (82%) |
| noisy (< 0.68 / >= 0.75 m) | turned > +15 deg | 10/20 (50%) | 13/34 (38%) | 7/20 (35%) |
| L1 (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 18/21 (86%) | 18/19 (95%) |
| L1 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 16/22 (73%) | 21/22 (95%) | 18/26 (69%) |
| L1 (< 0.69 / >= 0.74 m) | turned > +15 deg | 7/17 (41%) | 9/24 (38%) | 10/22 (45%) |

**n1 seed 1 (pick, step 1201408; no partner in view)**: cooperative success (80% rule) by target distance within each box-angle bin. Close, middle and far are the thirds of that set's box-centre-to-target distances (the cut-offs are in metres).

| test set | box angle | close | middle | far |
|---|---|---|---|---|
| clean (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 21/21 (100%) | 19/19 (100%) |
| clean (< 0.69 / >= 0.74 m) | -15 to +15 deg | 18/22 (82%) | 19/22 (86%) | 23/26 (88%) |
| clean (< 0.69 / >= 0.74 m) | turned > +15 deg | 8/17 (47%) | 5/24 (21%) | 7/22 (32%) |
| L2 (< 0.69 / >= 0.74 m) | turned < -15 deg | 26/27 (96%) | 20/21 (95%) | 17/19 (89%) |
| L2 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 15/22 (68%) | 21/22 (95%) | 24/26 (92%) |
| L2 (< 0.69 / >= 0.74 m) | turned > +15 deg | 3/17 (18%) | 8/24 (33%) | 10/22 (45%) |
| noisy (< 0.68 / >= 0.75 m) | turned < -15 deg | 30/30 (100%) | 12/12 (100%) | 24/25 (96%) |
| noisy (< 0.68 / >= 0.75 m) | -15 to +15 deg | 11/16 (69%) | 18/21 (86%) | 19/22 (86%) |
| noisy (< 0.68 / >= 0.75 m) | turned > +15 deg | 7/20 (35%) | 14/34 (41%) | 5/20 (25%) |
| L1 (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 20/21 (95%) | 18/19 (95%) |
| L1 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 17/22 (77%) | 21/22 (95%) | 20/26 (77%) |
| L1 (< 0.69 / >= 0.74 m) | turned > +15 deg | 5/17 (29%) | 8/24 (33%) | 10/22 (45%) |

**n1 seed 2 (pick, step 2002944; no partner in view)**: cooperative success (80% rule) by target distance within each box-angle bin. Close, middle and far are the thirds of that set's box-centre-to-target distances (the cut-offs are in metres).

| test set | box angle | close | middle | far |
|---|---|---|---|---|
| clean (< 0.69 / >= 0.74 m) | turned < -15 deg | 24/27 (89%) | 20/21 (95%) | 17/19 (89%) |
| clean (< 0.69 / >= 0.74 m) | -15 to +15 deg | 21/22 (95%) | 18/22 (82%) | 19/26 (73%) |
| clean (< 0.69 / >= 0.74 m) | turned > +15 deg | 9/17 (53%) | 14/24 (58%) | 14/22 (64%) |
| L2 (< 0.69 / >= 0.74 m) | turned < -15 deg | 22/27 (81%) | 16/21 (76%) | 16/19 (84%) |
| L2 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 17/22 (77%) | 20/22 (91%) | 24/26 (92%) |
| L2 (< 0.69 / >= 0.74 m) | turned > +15 deg | 11/17 (65%) | 10/24 (42%) | 10/22 (45%) |
| noisy (< 0.68 / >= 0.75 m) | turned < -15 deg | 30/30 (100%) | 11/12 (92%) | 21/25 (84%) |
| noisy (< 0.68 / >= 0.75 m) | -15 to +15 deg | 15/16 (94%) | 20/21 (95%) | 19/22 (86%) |
| noisy (< 0.68 / >= 0.75 m) | turned > +15 deg | 9/20 (45%) | 18/34 (53%) | 13/20 (65%) |
| L1 (< 0.69 / >= 0.74 m) | turned < -15 deg | 25/27 (93%) | 17/21 (81%) | 17/19 (89%) |
| L1 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 15/22 (68%) | 20/22 (91%) | 19/26 (73%) |
| L1 (< 0.69 / >= 0.74 m) | turned > +15 deg | 9/17 (53%) | 17/24 (71%) | 8/22 (36%) |

**n1 seed 3 (pick, step 2002944; no partner in view)**: cooperative success (80% rule) by target distance within each box-angle bin. Close, middle and far are the thirds of that set's box-centre-to-target distances (the cut-offs are in metres).

| test set | box angle | close | middle | far |
|---|---|---|---|---|
| clean (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 21/21 (100%) | 19/19 (100%) |
| clean (< 0.69 / >= 0.74 m) | -15 to +15 deg | 19/22 (86%) | 21/22 (95%) | 17/26 (65%) |
| clean (< 0.69 / >= 0.74 m) | turned > +15 deg | 8/17 (47%) | 10/24 (42%) | 9/22 (41%) |
| L2 (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 20/21 (95%) | 19/19 (100%) |
| L2 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 16/22 (73%) | 20/22 (91%) | 18/26 (69%) |
| L2 (< 0.69 / >= 0.74 m) | turned > +15 deg | 9/17 (53%) | 7/24 (29%) | 12/22 (55%) |
| noisy (< 0.68 / >= 0.75 m) | turned < -15 deg | 30/30 (100%) | 11/12 (92%) | 23/25 (92%) |
| noisy (< 0.68 / >= 0.75 m) | -15 to +15 deg | 14/16 (88%) | 18/21 (86%) | 20/22 (91%) |
| noisy (< 0.68 / >= 0.75 m) | turned > +15 deg | 11/20 (55%) | 17/34 (50%) | 8/20 (40%) |
| L1 (< 0.69 / >= 0.74 m) | turned < -15 deg | 27/27 (100%) | 20/21 (95%) | 18/19 (95%) |
| L1 (< 0.69 / >= 0.74 m) | -15 to +15 deg | 13/22 (59%) | 15/22 (68%) | 21/26 (81%) |
| L1 (< 0.69 / >= 0.74 m) | turned > +15 deg | 8/17 (47%) | 9/24 (38%) | 9/22 (41%) |

## Decision rule (check set, from PLAN.md)

- (1) n1 minus the teacher, cooperative success under the 80% rule, the 95% interval's lower end above -5 points: **yes** (+5.5 (+0.1 to +10.9); seeds +7.0, +6.0, +3.5; **measurable**).
- (2) Every pick's solo tests under 10% task success: **yes** (n1 seed 1 (pick, step 1201408; no partner in view): A idle 0.0%, B idle 0.0%; n1 seed 2 (pick, step 2002944; no partner in view): A idle 0.0%, B idle 0.0%; n1 seed 3 (pick, step 2002944; no partner in view): A idle 0.0%, B idle 0.0%).
- **n1 passes: yes.**

## Clips

- `cooperative_success_start001.gif`: cooperative success, start 1, ended success in 73 steps, final overlap 1.00, weaker duck's share 0.4717
- `cooperative_success_start003.gif`: cooperative success, start 3, ended success in 60 steps, final overlap 1.00, weaker duck's share 0.47940000000000005
- `failure_start002.gif`: failure, start 2, ended timeout in 130 steps, final overlap 0.00, weaker duck's share 0.484
- `solo_test_duck_a_idle_start001.gif`: solo test duck a idle, start 1, ended timeout in 130 steps, final overlap 0.00, weaker duck's share 0.0
