# h3 close-out: light-box forgetting check and the full pipeline with all three push seeds

Written by `scripts/rl/h3_closeout.py`. Deterministic, one episode per start, 95% Wilson intervals for rates. Paired differences: the seeds averaged per start, in percentage points; measurable = the interval excludes 0 and every seed is on the same side.

## Forgetting check: light box (0.15 kg, 100 steps, centre rule), `experiments/test_sets/stage1_large.json`

| policy | n | task success | cooperative success | timeouts | falls |
|---|---|---|---|---|---|
| frozen | 200 | 97.5% (94.3 to 98.9) | 50.5% (43.6 to 57.4) | 5 | 0 |
| h1_s1 | 200 | 43.5% (36.8 to 50.4) | 40.0% (33.5 to 46.9) | 110 | 2 |
| h1_s2 | 200 | 56.5% (49.6 to 63.2) | 43.0% (36.3 to 49.9) | 82 | 4 |
| h1_s3 | 200 | 24.5% (19.1 to 30.9) | 17.5% (12.9 to 23.4) | 138 | 10 |
| h3_s1 | 200 | 46.0% (39.2 to 52.9) | 46.0% (39.2 to 52.9) | 107 | 1 |
| h3_s2 | 200 | 50.5% (43.6 to 57.4) | 47.0% (40.2 to 53.9) | 96 | 1 |
| h3_s3 | 200 | 37.5% (31.1 to 44.4) | 33.5% (27.3 to 40.3) | 118 | 6 |

- h3 minus frozen: task -52.8 (-58.9 to -46.8); seeds -51.5, -47.0, -60.0; **measurable**. Cooperative -8.3 (-12.4 to -4.3); seeds -4.5, -3.5, -17.0; **measurable**.
- h3 minus h1: task +3.2 (-1.0 to +7.3); seeds +2.5, -6.0, +13.0; no measurable difference. Cooperative +8.7 (+5.6 to +11.7); seeds +6.0, +4.0, +16.0; **measurable**.

## Full pipeline: r6 rendezvous, then the push policy (h3 box task), `experiments/test_sets/rendezvous_large.json`

| push policy | n | docked | cooperative, 80% rule | task, 80% rule | cooperative, centre rule | task, centre rule | mean final overlap | push endings |
|---|---|---|---|---|---|---|---|---|
| h1_s1 | 200 | 168/200 | **42.5% (35.9 to 49.4)** | 42.5% (35.9 to 49.4) | 62.5% (55.6 to 68.9) | 65.0% (58.2 to 71.3) | 0.550 (0.495 to 0.606) | box_lost 1, box_tipped 2, fall 9, success 85, timeout 103 |
| h1_s2 | 200 | 168/200 | **51.0% (44.1 to 57.8)** | 51.0% (44.1 to 57.8) | 64.0% (57.1 to 70.3) | 69.5% (62.8 to 75.5) | 0.612 (0.556 to 0.669) | fall 9, success 102, timeout 89 |
| h1_s3 | 200 | 168/200 | **41.5% (34.9 to 48.4)** | 41.5% (34.9 to 48.4) | 60.0% (53.1 to 66.5) | 64.5% (57.7 to 70.8) | 0.471 (0.408 to 0.533) | fall 10, success 83, timeout 107 |
| h3_s1 | 200 | 168/200 | **65.0% (58.2 to 71.3)** | 65.0% (58.2 to 71.3) | 75.0% (68.6 to 80.5) | 75.0% (68.6 to 80.5) | 0.744 (0.693 to 0.795) | box_lost 1, box_tipped 1, fall 10, success 130, timeout 58 |
| h3_s2 | 200 | 168/200 | **58.5% (51.6 to 65.1)** | 60.5% (53.6 to 67.0) | 65.0% (58.2 to 71.3) | 67.0% (60.2 to 73.1) | 0.723 (0.671 to 0.774) | box_lost 1, box_tipped 1, fall 6, success 121, timeout 71 |
| h3_s3 | 200 | 168/200 | **56.0% (49.1 to 62.7)** | 56.5% (49.6 to 63.2) | 64.0% (57.1 to 70.3) | 64.5% (57.7 to 70.8) | 0.708 (0.657 to 0.758) | fall 8, success 113, timeout 79 |

- h3 minus h1: cooperative 80% rule +14.8 (+10.7 to +19.0); seeds +22.5, +7.5, +14.5; **measurable**. Cooperative centre rule +5.8 (+2.4 to +9.3); seeds +12.5, +1.0, +4.0; **measurable**. Final overlap x100 +18.0 (+14.6 to +21.5); seeds +19.4, +11.0, +23.7; **measurable**.
- h3 minus h1 s2: cooperative 80% rule +8.8 (+3.4 to +14.2); seeds +14.0, +7.5, +5.0; **measurable**. Cooperative centre rule +4.0 (-0.8 to +8.8); seeds +11.0, +1.0, +0.0; no measurable difference. Final overlap x100 +11.2 (+7.0 to +15.4); seeds +13.1, +11.0, +9.5; **measurable**.
