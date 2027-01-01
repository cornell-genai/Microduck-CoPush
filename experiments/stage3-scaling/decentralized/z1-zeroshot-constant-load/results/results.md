# z1 results: n1 seed 1 on 1 to 5 ducks with no extra training

Policy `runs/stage2-nopartner-n1/s1/best.zip` (sha256 `dbf709acd617...`). Made by `scripts/rl/run_z1_zeroshot.py` on 2027-01-01. Counts are successes of episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least 1/(2N) of the contact impulse. Turn needed: clockwise positive (`copush.angles`).

## Clean and L2 test sets pooled (400 starts per N)

| N | cooperative success | task success | centre rule | falls | timeouts | tipped or lost | mean steps to success | label (descriptive) |
|---|---|---|---|---|---|---|---|---|
| 1 | 60/400 (15.0%, 11.8 to 18.8) | 60/400 (15.0%, 11.8 to 18.8) | 168/400 (42.0%, 37.3 to 46.9) | 0/400 (0%) | 340/400 (85%) | 0/400 (0%) | 100 of 115 | partial |
| 2 | 271/400 (67.8%, 63.0 to 72.1) | 271/400 (67.8%, 63.0 to 72.1) | 292/400 (73.0%, 68.4 to 77.1) | 16/400 (4%) | 113/400 (28%) | 0/400 (0%) | 70 of 130 | transfers |
| 3 | 20/400 (5.0%, 3.3 to 7.6) | 34/400 (8.5%, 6.1 to 11.6) | 51/400 (12.8%, 9.8 to 16.4) | 68/400 (17%) | 84/400 (21%) | 214/400 (54%) | 121 of 365 | does not transfer |
| 4 | 8/400 (2.0%, 1.0 to 3.9) | 22/400 (5.5%, 3.7 to 8.2) | 34/400 (8.5%, 6.1 to 11.6) | 78/400 (20%) | 64/400 (16%) | 236/400 (59%) | 198 of 403 | does not transfer |
| 5 | 0/400 (0.0%, 0.0 to 1.0) | 8/400 (2.0%, 1.0 to 3.9) | 20/400 (5.0%, 3.3 to 7.6) | 108/400 (27%) | 59/400 (15%) | 225/400 (56%) | 427 of 617 | does not transfer |

## Per set

| N | set | cooperative success | task success | centre rule | falls | timeouts |
|---|---|---|---|---|---|---|
| 1 | checks | 34/200 (17.0%, 12.4 to 22.8) | 34/200 (17.0%, 12.4 to 22.8) | 94/200 (47.0%, 40.2 to 53.9) | 0/200 (0%) | 166/200 (83%) |
| 1 | clean | 32/200 (16.0%, 11.6 to 21.7) | 32/200 (16.0%, 11.6 to 21.7) | 86/200 (43.0%, 36.3 to 49.9) | 0/200 (0%) | 168/200 (84%) |
| 1 | L2 | 28/200 (14.0%, 9.9 to 19.5) | 28/200 (14.0%, 9.9 to 19.5) | 82/200 (41.0%, 34.4 to 47.9) | 0/200 (0%) | 172/200 (86%) |
| 2 | checks | 136/200 (68.0%, 61.2 to 74.1) | 136/200 (68.0%, 61.2 to 74.1) | 148/200 (74.0%, 67.5 to 79.6) | 12/200 (6%) | 51/200 (26%) |
| 2 | clean | 140/200 (70.0%, 63.3 to 75.9) | 140/200 (70.0%, 63.3 to 75.9) | 151/200 (75.5%, 69.1 to 80.9) | 4/200 (2%) | 56/200 (28%) |
| 2 | L2 | 131/200 (65.5%, 58.7 to 71.7) | 131/200 (65.5%, 58.7 to 71.7) | 141/200 (70.5%, 63.8 to 76.4) | 12/200 (6%) | 57/200 (28%) |
| 3 | checks | 10/200 (5.0%, 2.7 to 9.0) | 15/200 (7.5%, 4.6 to 12.0) | 18/200 (9.0%, 5.8 to 13.8) | 34/200 (17%) | 44/200 (22%) |
| 3 | clean | 10/200 (5.0%, 2.7 to 9.0) | 13/200 (6.5%, 3.8 to 10.8) | 18/200 (9.0%, 5.8 to 13.8) | 31/200 (16%) | 42/200 (21%) |
| 3 | L2 | 10/200 (5.0%, 2.7 to 9.0) | 21/200 (10.5%, 7.0 to 15.5) | 33/200 (16.5%, 12.0 to 22.3) | 37/200 (18%) | 42/200 (21%) |
| 4 | checks | 1/200 (0.5%, 0.1 to 2.8) | 6/200 (3.0%, 1.4 to 6.4) | 14/200 (7.0%, 4.2 to 11.4) | 33/200 (16%) | 44/200 (22%) |
| 4 | clean | 4/200 (2.0%, 0.8 to 5.0) | 12/200 (6.0%, 3.5 to 10.2) | 17/200 (8.5%, 5.4 to 13.2) | 33/200 (16%) | 33/200 (16%) |
| 4 | L2 | 4/200 (2.0%, 0.8 to 5.0) | 10/200 (5.0%, 2.7 to 9.0) | 17/200 (8.5%, 5.4 to 13.2) | 45/200 (22%) | 31/200 (16%) |
| 5 | checks | 0/200 (0.0%, 0.0 to 1.9) | 2/200 (1.0%, 0.3 to 3.6) | 13/200 (6.5%, 3.8 to 10.8) | 55/200 (28%) | 22/200 (11%) |
| 5 | clean | 0/200 (0.0%, 0.0 to 1.9) | 4/200 (2.0%, 0.8 to 5.0) | 10/200 (5.0%, 2.7 to 9.0) | 57/200 (28%) | 30/200 (15%) |
| 5 | L2 | 0/200 (0.0%, 0.0 to 1.9) | 4/200 (2.0%, 0.8 to 5.0) | 10/200 (5.0%, 2.7 to 9.0) | 51/200 (26%) | 29/200 (14%) |

## Cooperative success by turn needed (clean and L2 pooled)

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 (25%) | 10/142 (7%) | 23/132 (17%) | 23/110 (21%) |
| 2 | 12/14 (86%) | 136/142 (96%) | 105/122 (86%) | 18/122 (15%) |
| 3 | 1/16 (6%) | 16/142 (11%) | 3/132 (2%) | 0/110 (0%) |
| 4 | 2/16 (12%) | 6/142 (4%) | 0/132 (0%) | 0/110 (0%) |
| 5 | 0/16 (0%) | 0/142 (0%) | 0/133 (0%) | 0/109 (0%) |

Task success by turn needed (same episodes):

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 (25%) | 10/142 (7%) | 23/132 (17%) | 23/110 (21%) |
| 2 | 12/14 (86%) | 136/142 (96%) | 105/122 (86%) | 18/122 (15%) |
| 3 | 1/16 (6%) | 28/142 (20%) | 4/132 (3%) | 1/110 (1%) |
| 4 | 2/16 (12%) | 19/142 (13%) | 1/132 (1%) | 0/110 (0%) |
| 5 | 0/16 (0%) | 6/142 (4%) | 2/133 (2%) | 0/109 (0%) |

## How big-turn failures end (turn needed above +45, clean and L2 pooled)

| N | big-turn episodes | not a task success | endings |
|---|---|---|---|
| 1 | 110 | 87 | timeout, angle off 47, timeout, angle fine 40 |
| 2 | 122 | 104 | timeout, angle off 63, timeout, angle fine 31, fall 10 |
| 3 | 110 | 109 | timeout, angle off 41, box_tipped 33, fall 25, timeout, angle fine 10 |
| 4 | 110 | 110 | fall 37, box_tipped 29, timeout, angle off 26, timeout, angle fine 18 |
| 5 | 109 | 109 | fall 38, box_tipped 34, timeout, angle off 32, timeout, angle fine 5 |

## One duck held still (check set, task success; the team should fail)

| N | all ducks active | duck A held | duck B held | duck C held | duck D held | duck E held |
|---|---|---|---|---|---|---|
| 1 | 34/200 (17%) | 0/200 (0%) |  |  |  |  |
| 2 | 136/200 (68%) | 0/200 (0%) | 0/200 (0%) |  |  |  |
| 3 | 15/200 (8%) | 38/200 (19%) | 97/200 (48%) | 106/200 (53%) |  |  |
| 4 | 6/200 (3%) | 6/200 (3%) | 22/200 (11%) | 35/200 (18%) | 32/200 (16%) |  |
| 5 | 2/200 (1%) | 2/200 (1%) | 13/200 (6%) | 23/200 (12%) | 17/200 (8%) | 2/200 (1%) |

## Push share by position during big turns (replays with the per-step push log)

Share of the contact force in steps where the box rotates at least 10 degrees per second, by where the duck stands (outer end of the turn first), mean over episodes with a 95% interval. Equal pushing would be 1/N each.

| N | replays (not identical to the cache) | episodes with turning steps | share by position, outer end to inner end |
|---|---|---|---|
| 2 | 60 (0) | 59 | 51.5% (48.6 to 54.4); 48.5% (45.6 to 51.4) |
| 3 | 60 (0) | 24 | 51.4% (45.9 to 56.8); 35.7% (29.3 to 42.1); 13.0% (6.3 to 19.6) |
| 4 | 60 (0) | 1 | 42.6% (42.6 to 42.6); 28.5% (28.5 to 28.5); 28.9% (28.9 to 28.9); 0.0% (0.0 to 0.0) |
| 5 | 60 (0) | 0 |  |

## Stand-still use when the box overshoots (same replays)

An episode overshoots if the box was within 15 degrees of the target's angle and is later more than 15 degrees past it on the clockwise side. Counts are steps in which a duck's command is the stand-still action; positions are outer end first.

| N | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |
|---|---|---|---|---|---|---|
| 2 | overshoot, whole episode | 56 (8) | 6963 | 1849 (26.6%) | 1337 (19.2%), 800 (11.5%) | 51 |
| 2 | overshoot, from the overshoot step on | 56 (8) | 4172 | 1668 (40.0%) | 1337 (32.0%), 619 (14.8%) | 51 |
| 2 | no overshoot, whole episode | 4 (0) | 380 | 260 (68.4%) | 130 (34.2%), 260 (68.4%) | 2 |
| 3 | overshoot, whole episode | 27 (1) | 9322 | 7983 (85.6%) | 1276 (13.7%), 5135 (55.1%), 7659 (82.2%) | 26 |
| 3 | overshoot, from the overshoot step on | 27 (1) | 5135 | 5015 (97.7%) | 1276 (24.8%), 3171 (61.8%), 4868 (94.8%) | 26 |
| 3 | no overshoot, whole episode | 33 (0) | 4014 | 2423 (60.4%) | 1967 (49.0%), 2101 (52.3%), 2356 (58.7%) | 16 |
| 4 | overshoot, whole episode | 7 (0) | 2323 | 2017 (86.8%) | 178 (7.7%), 592 (25.5%), 586 (25.2%), 1792 (77.1%) | 7 |
| 4 | overshoot, from the overshoot step on | 7 (0) | 935 | 934 (99.9%) | 178 (19.0%), 392 (41.9%), 185 (19.8%), 869 (92.9%) | 7 |
| 4 | no overshoot, whole episode | 53 (0) | 8804 | 7032 (79.9%) | 3529 (40.1%), 6027 (68.5%), 6414 (72.9%), 6627 (75.3%) | 39 |
| 5 | overshoot, whole episode | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a, n/a | 0 |
| 5 | overshoot, from the overshoot step on | 0 (0) | 0 | n/a | n/a, n/a, n/a, n/a, n/a | 0 |
| 5 | no overshoot, whole episode | 60 (0) | 13693 | 11823 (86.3%) | 8798 (64.3%), 10225 (74.7%), 10443 (76.3%), 10093 (73.7%), 10936 (79.9%) | 47 |

## Clips

| file | N | kind | start | turn needed | ended | steps | same as the evaluation |
|---|---|---|---|---|---|---|---|
| n1_big_turn_success_start115.gif | 1 | big turn success | 115 | 52.8 | success | 102 | yes |
| n2_big_turn_success_start004.gif | 2 | big turn success | 4 | 47.3 | success | 99 | yes |
| n3_big_turn_failure_start168.gif | 3 | big turn failure | 168 | 67.4 | timeout | 365 | yes |
| n3_straight_push_success_start119.gif | 3 | straight push success | 119 | 0.2 | success | 111 | yes |
| n4_big_turn_failure_start115.gif | 4 | big turn failure | 115 | 52.8 | timeout | 403 | yes |
| n5_big_turn_failure_start153.gif | 5 | big turn failure | 153 | 62.1 | timeout | 617 | yes |
