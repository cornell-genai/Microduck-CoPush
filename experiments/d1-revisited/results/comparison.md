# Policy comparison on experiments/test_sets/stage1_large.json

One deterministic episode per start, env from `experiments/stage1-random-box-pose/config.yaml`. Success is compared, not return.

## Success by box angle side

| policy | overall | < -15 deg | -15 to +15 deg | > +15 deg |
|---|---|---|---|---|
| d1 | 64% (128/200) | 64/67 | 58/67 | 6/66 |
| d2 | 66% (133/200) | 65/67 | 58/67 | 10/66 |

## Long-turn starts (> +15 deg): turning

Turn before push = rotation toward the needed direction before the box has made 0.20 m of progress (the whole episode if it never does). Needed = rotation that aims the push face at the target.

| policy | needed (mean) | turn before push (mean, min to max) | total turn (mean) | reached the push | success |
|---|---|---|---|---|---|
| d1 | 57 | 80 (15 to 236) | 177 | 56/66 | 6/66 |
| d2 | 57 | 57 (11 to 225) | 123 | 60/66 | 10/66 |

## Failure modes and idling (all 200 starts)

Idle = steps where both ducks are commanded below 0.05 m/s. Still = the box ends less than 0.1 m from where it started.

Both touch = steps where both ducks touch the box. Lazy = episodes where one duck has under 20% of the box contact time.

| policy | falls | box lost | overshoot | timeouts | push share A (mean) | both touch | lazy duck | idle steps | box path (m, mean) | still | mean steps | monitor flags (episodes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| d1 | 8/200 | 3/200 | 25/200 | 61/200 | 47% | 93% | 0/200 | 21.3% | 1.12 | 0/200 | 57 | bad_part_duck_a 18, bad_part_duck_b 5, contact_share 53, fall_duck_a 13, fall_duck_b 4, reward_vs_dist 31 |
| d2 | 16/200 | 8/200 | 18/200 | 43/200 | 49% | 89% | 1/200 | 14.7% | 0.97 | 0/200 | 51 | bad_part_duck_a 29, bad_part_duck_b 15, contact_share 69, edge 2, fall_duck_a 23, fall_duck_b 8, reward_vs_dist 17 |

## Cooperative success

Cooperative success = task success and each duck's share of the pushing at least 25%. Contact impulse (contact force on the box, integrated over the push) is the headline measure; the along-the-line measure counts only force toward the target. 95% Wilson intervals over all starts.

| | n | task success | **cooperative success (contact impulse, 25%)** | cooperative success (along the line, 25%) | successes with one duck under 25% (contact impulse) |
|---|---|---|---|---|---|
| d1 | 200 | 64.0% (57.1 to 70.3) | **64.0% (57.1 to 70.3)** | 63.0% (56.1 to 69.4) | 0 of 128 (0.0%) |
| d2 | 200 | 66.5% (59.7 to 72.7) | **66.5% (59.7 to 72.7)** | 66.5% (59.7 to 72.7) | 0 of 133 (0.0%) |

Threshold sweep, contact impulse (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| d1 | 128 (64.0%) | 128 (64.0%) | 128 (64.0%) | 127 (63.5%) | 111 (55.5%) |
| d2 | 133 (66.5%) | 133 (66.5%) | 133 (66.5%) | 133 (66.5%) | 130 (65.0%) |

Threshold sweep, along the line (cooperative successes of n, each duck's share at least the threshold):

| | 10% | 20% | 25% | 30% | 40% |
|---|---|---|---|---|---|
| d1 | 128 (64.0%) | 127 (63.5%) | 126 (63.0%) | 121 (60.5%) | 65 (32.5%) |
| d2 | 133 (66.5%) | 133 (66.5%) | 133 (66.5%) | 133 (66.5%) | 81 (40.5%) |

The two measures disagree at 25% (task successes that only one of them calls cooperative):

| | disagree | cooperative by contact impulse only | cooperative along the line only |
|---|---|---|---|
| d1 | 2 of 128 successes | 2 | 0 |
| d2 | 0 of 133 successes | 0 | 0 |
