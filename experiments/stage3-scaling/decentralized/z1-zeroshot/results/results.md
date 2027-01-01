# z1 results: n1 seed 1 on 1 to 5 ducks with no extra training

Policy `runs/stage2-nopartner-n1/s1/best.zip` (sha256 `dbf709acd617...`). Made by `scripts/rl/run_z1_zeroshot.py` on 2026-12-31. Counts are successes of episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Turn needed: clockwise positive (`copush.angles`).

## Clean and L2 test sets pooled (400 starts per N)

| N | cooperative success | task success | centre rule | falls | timeouts | tipped or lost | mean steps to success | label (descriptive) |
|---|---|---|---|---|---|---|---|---|
| 1 | 60/400 (15.0%, 11.8 to 18.8) | 60/400 (15.0%, 11.8 to 18.8) | 168/400 (42.0%, 37.3 to 46.9) | 0/400 (0%) | 340/400 (85%) | 0/400 (0%) | 100 of 115 | partial |
| 2 | 271/400 (67.8%, 63.0 to 72.1) | 271/400 (67.8%, 63.0 to 72.1) | 292/400 (73.0%, 68.4 to 77.1) | 16/400 (4%) | 113/400 (28%) | 0/400 (0%) | 70 of 130 | transfers |
| 3 | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 109/400 (27%) | 238/400 (60%) | 53/400 (13%) | n/a | does not transfer |
| 4 | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 157/400 (39%) | 230/400 (57%) | 13/400 (3%) | n/a | does not transfer |
| 5 | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 0/400 (0.0%, 0.0 to 1.0) | 262/400 (66%) | 138/400 (34%) | 0/400 (0%) | n/a | does not transfer |

## Per set

| N | set | cooperative success | task success | centre rule | falls | timeouts |
|---|---|---|---|---|---|---|
| 1 | checks | 34/200 (17.0%, 12.4 to 22.8) | 34/200 (17.0%, 12.4 to 22.8) | 94/200 (47.0%, 40.2 to 53.9) | 0/200 (0%) | 166/200 (83%) |
| 1 | clean | 32/200 (16.0%, 11.6 to 21.7) | 32/200 (16.0%, 11.6 to 21.7) | 86/200 (43.0%, 36.3 to 49.9) | 0/200 (0%) | 168/200 (84%) |
| 1 | L2 | 28/200 (14.0%, 9.9 to 19.5) | 28/200 (14.0%, 9.9 to 19.5) | 82/200 (41.0%, 34.4 to 47.9) | 0/200 (0%) | 172/200 (86%) |
| 2 | checks | 136/200 (68.0%, 61.2 to 74.1) | 136/200 (68.0%, 61.2 to 74.1) | 148/200 (74.0%, 67.5 to 79.6) | 12/200 (6%) | 51/200 (26%) |
| 2 | clean | 140/200 (70.0%, 63.3 to 75.9) | 140/200 (70.0%, 63.3 to 75.9) | 151/200 (75.5%, 69.1 to 80.9) | 4/200 (2%) | 56/200 (28%) |
| 2 | L2 | 131/200 (65.5%, 58.7 to 71.7) | 131/200 (65.5%, 58.7 to 71.7) | 141/200 (70.5%, 63.8 to 76.4) | 12/200 (6%) | 57/200 (28%) |
| 3 | checks | 1/200 (0.5%, 0.1 to 2.8) | 1/200 (0.5%, 0.1 to 2.8) | 1/200 (0.5%, 0.1 to 2.8) | 49/200 (24%) | 124/200 (62%) |
| 3 | clean | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 56/200 (28%) | 118/200 (59%) |
| 3 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 53/200 (26%) | 120/200 (60%) |
| 4 | checks | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 91/200 (46%) | 100/200 (50%) |
| 4 | clean | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 81/200 (40%) | 113/200 (56%) |
| 4 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 76/200 (38%) | 117/200 (58%) |
| 5 | checks | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 146/200 (73%) | 54/200 (27%) |
| 5 | clean | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 138/200 (69%) | 62/200 (31%) |
| 5 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 0/200 (0.0%, 0.0 to 1.9) | 124/200 (62%) | 76/200 (38%) |

## Cooperative success by turn needed (clean and L2 pooled)

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 (25%) | 10/142 (7%) | 23/132 (17%) | 23/110 (21%) |
| 2 | 12/14 (86%) | 136/142 (96%) | 105/122 (86%) | 18/122 (15%) |
| 3 | 0/16 (0%) | 0/138 (0%) | 0/134 (0%) | 0/112 (0%) |
| 4 | 0/14 (0%) | 0/134 (0%) | 0/135 (0%) | 0/117 (0%) |
| 5 | 0/16 (0%) | 0/138 (0%) | 0/134 (0%) | 0/112 (0%) |

Task success by turn needed (same episodes):

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 (25%) | 10/142 (7%) | 23/132 (17%) | 23/110 (21%) |
| 2 | 12/14 (86%) | 136/142 (96%) | 105/122 (86%) | 18/122 (15%) |
| 3 | 0/16 (0%) | 0/138 (0%) | 0/134 (0%) | 0/112 (0%) |
| 4 | 0/14 (0%) | 0/134 (0%) | 0/135 (0%) | 0/117 (0%) |
| 5 | 0/16 (0%) | 0/138 (0%) | 0/134 (0%) | 0/112 (0%) |

## How big-turn failures end (turn needed above +45, clean and L2 pooled)

| N | big-turn episodes | not a task success | endings |
|---|---|---|---|
| 1 | 110 | 87 | timeout, angle off 47, timeout, angle fine 40 |
| 2 | 122 | 104 | timeout, angle off 63, timeout, angle fine 31, fall 10 |
| 3 | 112 | 112 | timeout, angle fine 73, fall 27, timeout, angle off 9, box_tipped 3 |
| 4 | 117 | 117 | fall 46, timeout, angle off 42, timeout, angle fine 29 |
| 5 | 112 | 112 | fall 71, timeout, angle off 37, timeout, angle fine 4 |

## One duck held still (check set, task success; the team should fail)

| N | all ducks active | duck A held | duck B held | duck C held | duck D held | duck E held |
|---|---|---|---|---|---|---|
| 1 | 34/200 (17%) | 0/200 (0%) |  |  |  |  |
| 2 | 136/200 (68%) | 0/200 (0%) | 0/200 (0%) |  |  |  |
| 3 | 1/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) |  |  |
| 4 | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) |  |
| 5 | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) | 0/200 (0%) |

## Push share by position during big turns (replays with the per-step push log)

Share of the contact force in steps where the box rotates at least 10 degrees per second, by where the duck stands (outer end of the turn first), mean over episodes with a 95% interval. Equal pushing would be 1/N each.

| N | replays (not identical to the cache) | episodes with turning steps | share by position, outer end to inner end |
|---|---|---|---|
| 2 | 60 (0) | 59 | 51.5% (48.6 to 54.4); 48.5% (45.6 to 51.4) |
| 3 | 60 (0) | 8 | 38.0% (31.4 to 44.7); 31.8% (26.8 to 36.8); 30.1% (20.0 to 40.3) |
| 4 | 60 (0) | 0 |  |
| 5 | 60 (0) | 0 |  |

## Stand-still use when the box overshoots (same replays)

An episode overshoots if the box was within 15 degrees of the target's angle and is later more than 15 degrees past it on the clockwise side. Counts are steps in which a duck's command is the stand-still action; positions are outer end first.

| N | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |
|---|---|---|---|---|---|---|
| 2 | overshoot, whole episode | 56 (8) | 6963 | 1849 (26.6%) | 1337 (19.2%), 800 (11.5%) | 51 |
| 2 | overshoot, from the overshoot step on | 56 (8) | 4172 | 1668 (40.0%) | 1337 (32.0%), 619 (14.8%) | 51 |
| 2 | no overshoot, whole episode | 4 (0) | 380 | 260 (68.4%) | 130 (34.2%), 260 (68.4%) | 2 |
| 3 | overshoot, whole episode | 2 (0) | 234 | 0 (0.0%) | 0 (0.0%), 0 (0.0%), 0 (0.0%) | 0 |
| 3 | overshoot, from the overshoot step on | 2 (0) | 36 | 0 (0.0%) | 0 (0.0%), 0 (0.0%), 0 (0.0%) | 0 |
| 3 | no overshoot, whole episode | 58 (0) | 6184 | 1751 (28.3%) | 40 (0.6%), 932 (15.1%), 1545 (25.0%) | 27 |
| 4 | overshoot, whole episode | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a | 0 |
| 4 | overshoot, from the overshoot step on | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a | 0 |
| 4 | no overshoot, whole episode | 60 (0) | 7075 | 2342 (33.1%) | 175 (2.5%), 1289 (18.2%), 806 (11.4%), 1193 (16.9%) | 46 |
| 5 | overshoot, whole episode | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a, n/a | 0 |
| 5 | overshoot, from the overshoot step on | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a, n/a | 0 |
| 5 | no overshoot, whole episode | 60 (0) | 8866 | 3854 (43.5%) | 520 (5.9%), 1692 (19.1%), 980 (11.1%), 707 (8.0%), 1937 (21.8%) | 54 |

## Clips

| file | N | kind | start | turn needed | ended | steps | same as the evaluation |
|---|---|---|---|---|---|---|---|
| n1_big_turn_success_start115.gif | 1 | big turn success | 115 | 52.8 | success | 102 | yes |
| n2_big_turn_success_start004.gif | 2 | big turn success | 4 | 47.3 | success | 99 | yes |
| n3_big_turn_failure_start196.gif | 3 | big turn failure | 196 | 48.1 | timeout | 117 | yes |
| n3_straight_push_failure_start126.gif | 3 | straight push failure | 126 | -8.8 | timeout | 117 | yes |
| n4_big_turn_failure_start090.gif | 4 | big turn failure | 90 | 75.2 | timeout | 135 | yes |
| n5_big_turn_failure_start153.gif | 5 | big turn failure | 153 | 62.1 | timeout | 198 | yes |
