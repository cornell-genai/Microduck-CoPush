# Scripted push baseline: sign check

What this measures: the box's rotation in the first 5 s of a push under the scripted push baseline with each turn sign, counted positive when the box rotates in the direction of the turn needed at the start. It covers the first 6 starts of the check set at N = 2 and N = 3, with the ducks exactly on their spots (clean start noise), for 25 env steps. It is a mechanics check of the sign only: 6 starts per team size say nothing about performance, and no success rate was looked at to choose the sign. "cart" (the ducks turn opposite to the rotation the box needs) is the primary variant of the baseline; "toward" (the ducks turn the way the box has to turn) is the other variant; "no turn" is full forward speed with no turn command, for reference.

Made by `scripts/rl/scripted_sign_check.py` on 2026-12-31 22:13:11. Rotation toward: the box's rotation since the start, positive in the direction of the turn needed at the start, mean over the starts; in brackets, how many starts rotate toward.

| N | variant | step 10 (2 s) | step 25 (5 s) |
|---|---|---|---|
| 2 | cart | +2.3 deg (6 of 6) | +3.1 deg (4 of 6) |
| 2 | toward | -2.3 deg (2 of 6) | -2.9 deg (1 of 6) |
| 2 | no turn | -1.4 deg (4 of 6) | -0.7 deg (3 of 6) |
| 3 | cart | +1.5 deg (6 of 6) | +2.2 deg (5 of 6) |
| 3 | toward | -0.6 deg (2 of 6) | +0.1 deg (3 of 6) |
| 3 | no turn | +0.0 deg (3 of 6) | -0.5 deg (2 of 6) |

## Per start

| N | variant | start id | turn needed at the start | rotation toward at step 10 | at step 25 | change in the size of the turn needed at step 10 | at step 25 |
|---|---|---|---|---|---|---|---|
| 2 | cart | 0 | -28.0 | +3.7 | +14.1 | -2.1 | -9.6 |
| 2 | cart | 1 | +21.7 | +3.8 | -7.2 | -2.7 | +11.6 |
| 2 | cart | 2 | +30.1 | +0.4 | +2.7 | +1.1 | +2.8 |
| 2 | cart | 3 | +35.2 | +0.4 | -2.0 | +2.3 | +9.8 |
| 2 | cart | 4 | +18.2 | +4.3 | +4.5 | -3.4 | +0.7 |
| 2 | cart | 5 | -20.7 | +1.4 | +6.7 | +0.2 | -1.3 |
| 2 | toward | 0 | -28.0 | -5.9 | -7.6 | +7.8 | +13.2 |
| 2 | toward | 1 | +21.7 | -0.6 | -1.7 | +2.0 | +4.4 |
| 2 | toward | 2 | +30.1 | +0.2 | +3.5 | +1.4 | -0.3 |
| 2 | toward | 3 | +35.2 | +1.6 | -2.2 | +0.6 | +5.8 |
| 2 | toward | 4 | +18.2 | -1.7 | -1.6 | +2.8 | +3.4 |
| 2 | toward | 5 | -20.7 | -7.6 | -7.8 | +8.9 | +13.0 |
| 2 | no turn | 0 | -28.0 | -8.8 | -22.0 | +11.2 | +30.0 |
| 2 | no turn | 1 | +21.7 | +0.5 | +12.6 | +2.0 | -6.9 |
| 2 | no turn | 2 | +30.1 | +2.7 | +11.9 | +0.3 | -5.0 |
| 2 | no turn | 3 | +35.2 | +1.8 | +14.2 | +2.7 | -4.4 |
| 2 | no turn | 4 | +18.2 | +2.0 | -0.1 | +0.3 | +9.7 |
| 2 | no turn | 5 | -20.7 | -6.4 | -21.0 | +8.0 | +27.1 |
| 3 | cart | 0 | -28.0 | +1.5 | +1.8 | -0.5 | +1.7 |
| 3 | cart | 1 | +21.7 | +1.9 | +1.9 | -1.1 | +1.0 |
| 3 | cart | 2 | +30.1 | +1.5 | +0.5 | -0.1 | +4.3 |
| 3 | cart | 3 | +35.2 | +1.2 | -0.3 | +0.3 | +5.7 |
| 3 | cart | 4 | +18.2 | +0.2 | +2.0 | +0.7 | +2.3 |
| 3 | cart | 5 | -20.7 | +2.4 | +7.5 | -1.4 | -4.0 |
| 3 | toward | 0 | -28.0 | +0.0 | -2.6 | +1.5 | +7.0 |
| 3 | toward | 1 | +21.7 | -1.3 | -2.8 | +1.7 | +4.1 |
| 3 | toward | 2 | +30.1 | -0.3 | +0.9 | +0.9 | +1.3 |
| 3 | toward | 3 | +35.2 | +0.9 | +1.6 | +0.5 | +1.5 |
| 3 | toward | 4 | +18.2 | -0.6 | -1.0 | +1.2 | +2.4 |
| 3 | toward | 5 | -20.7 | -2.1 | +4.3 | +3.1 | +0.6 |
| 3 | no turn | 0 | -28.0 | -0.5 | +0.3 | +3.1 | +8.0 |
| 3 | no turn | 1 | +21.7 | -0.8 | -1.4 | +2.9 | +9.2 |
| 3 | no turn | 2 | +30.1 | -0.6 | -1.7 | +3.1 | +10.9 |
| 3 | no turn | 3 | +35.2 | +0.5 | -0.4 | +2.5 | +11.8 |
| 3 | no turn | 4 | +18.2 | +0.6 | -0.1 | +1.1 | +8.0 |
| 3 | no turn | 5 | -20.7 | +1.1 | +0.3 | +0.7 | +6.0 |
