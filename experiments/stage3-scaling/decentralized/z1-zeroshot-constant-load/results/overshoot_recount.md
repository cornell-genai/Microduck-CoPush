# Overshoot recount: constant-load box

Made by `scripts/rl/overshoot_recount.py` on 2027-01-01 from `runs/stage3-scaling/z1-constant-load/pushlog` (constant-load box). Read-only on the push logs; no simulation. Definitions: `copush/overshoot.py`, fixed before the first count. Tolerance 15 degrees; the approach ends when the box centre is first within 0.10 m of the target centre (second column: 0.27 m); "in the target" is at least 80% of the box inside.

No push log in the folder for: N = 1 clean, N = 1 L2.

## Counts per N

| N | replays | task successes | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | enters the target, heading past | aim category: short / reached / overshoot |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 60 | 8 | 56 | 6 | 2 | 0 | 10 | 27 | 32 / 22 / 6 |
| 3 | 60 | 1 | 27 | 2 | 1 | 1 | 0 | 3 | 53 / 5 / 2 |
| 4 | 60 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 |
| 5 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 |

## Split by set and by task success or failure

| N | set | outcome | replays | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | enters the target, heading past | short / reached / overshoot |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | clean | success | 3 | 3 | 0 | 0 | 0 | 0 | 3 | 1 / 2 / 0 |
| 2 | clean | failure | 27 | 26 | 2 | 0 | 0 | 5 | 12 | 15 / 10 / 2 |
| 2 | L2 | success | 5 | 5 | 0 | 0 | 0 | 0 | 4 | 1 / 4 / 0 |
| 2 | L2 | failure | 25 | 22 | 4 | 2 | 0 | 5 | 8 | 15 / 6 / 4 |
| 2 | both | success | 8 | 8 | 0 | 0 | 0 | 0 | 7 | 2 / 6 / 0 |
| 2 | both | failure | 52 | 48 | 6 | 2 | 0 | 10 | 20 | 30 / 16 / 6 |
| 3 | clean | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 3 | clean | failure | 30 | 11 | 0 | 0 | 0 | 0 | 0 | 29 / 1 / 0 |
| 3 | L2 | success | 1 | 1 | 1 | 0 | 1 | 0 | 1 | 0 / 0 / 1 |
| 3 | L2 | failure | 29 | 15 | 1 | 1 | 0 | 0 | 2 | 24 / 4 / 1 |
| 3 | both | success | 1 | 1 | 1 | 0 | 1 | 0 | 1 | 0 / 0 / 1 |
| 3 | both | failure | 59 | 26 | 1 | 1 | 0 | 0 | 2 | 53 / 5 / 1 |
| 4 | clean | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 4 | clean | failure | 30 | 2 | 0 | 0 | 0 | 0 | 0 | 30 / 0 / 0 |
| 4 | L2 | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 4 | L2 | failure | 30 | 5 | 0 | 0 | 0 | 0 | 0 | 30 / 0 / 0 |
| 4 | both | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 4 | both | failure | 60 | 7 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 |
| 5 | clean | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 5 | clean | failure | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 30 / 0 / 0 |
| 5 | L2 | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 5 | L2 | failure | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 30 / 0 / 0 |
| 5 | both | success | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| 5 | both | failure | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 |

## The old label against the aim category

Short: the pushing face never came within 15 degrees of the target centre on the approach. Reached: it did and was never more than 15 degrees past. Overshoot: it was more than 15 degrees past.

| N | old label fires: short / reached / overshoot | old label does not fire: short / reached / overshoot |
|---|---|---|
| 2 | 28 / 22 / 6 | 4 / 0 / 0 |
| 3 | 20 / 5 / 2 | 33 / 0 / 0 |
| 4 | 7 / 0 / 0 | 53 / 0 / 0 |
| 5 | 0 / 0 / 0 | 60 / 0 / 0 |

## Where the box is at the old label's step

Median (25th to 75th percentile; range). Aim past: negative = the face still points short of the target centre by that much.

| N | episodes | time (s) | distance to the target centre (m) | any of the box inside the target | aim past (deg) | face short by more than 15 / within 15 / more than 15 past |
|---|---|---|---|---|---|---|
| 2 | 56 | 10.2 (8.6 to 11.2; range 4.8 to 19.6) | 0.52 (0.46 to 0.59; range 0.26 to 0.73) | 0 of 56 | -41.3 (-45.3 to -35.2; range -64.0 to -18.3) | 56 / 0 / 0 |
| 3 | 27 | 28.0 (23.4 to 35.9; range 11.2 to 71.8) | 0.52 (0.51 to 0.57; range 0.40 to 0.68) | 4 of 27 | -52.5 (-63.7 to -41.8; range -78.5 to -15.2) | 27 / 0 / 0 |
| 4 | 7 | 42.4 (35.0 to 48.5; range 13.6 to 56.0) | 0.52 (0.40 to 0.54; range 0.25 to 0.57) | 3 of 7 | -54.5 (-63.8 to -45.9; range -71.0 to -31.8) | 7 / 0 / 0 |
| 5 | 0 | | | | | |

## Where the box is at an aim overshoot

At the first step with the face more than 15 degrees past the target centre. Median (25th to 75th percentile; range).

| N | episodes | which (set and start id; * = also with the approach ending at 0.27 m) | time (s) | distance to the target centre (m) | share of the box inside | heading past the target's heading (deg) | most the face got past the target centre (deg) |
|---|---|---|---|---|---|---|---|
| 2 | 6 | clean 72, clean 122, L2 9*, L2 69*, L2 116, L2 117 | 17.6 (16.4 to 19.8; range 15.2 to 23.4) | 0.23 (0.19 to 0.38; range 0.14 to 0.43) | 0.14 (0.00 to 0.35; range 0.00 to 0.41) | 64.3 (52.1 to 70.0; range 46.3 to 78.9) | 21.6 (17.6 to 25.5; range 16.3 to 38.4) |
| 3 | 2 | L2 51, L2 94* | 23.6 (20.9 to 26.3; range 18.2 to 29.0) | 0.26 (0.26 to 0.27; range 0.25 to 0.27) | 0.20 (0.17 to 0.24; range 0.13 to 0.28) | 57.6 (51.2 to 64.0; range 44.8 to 70.4) | 36.1 (34.1 to 38.2; range 32.1 to 40.2) |
| 4 | 0 | | | | | | |
| 5 | 0 | | | | | | |

## The aim over the approach, and how episodes end

Peak aim past: the furthest the face got toward (negative) or past (positive) the target centre on the approach. Most heading past and end heading past are against the target's heading. Median (25th to 75th percentile; range).

| N | group | episodes | peak aim past (deg) | times the aim crosses the target centre | most heading past (deg) | end heading past (deg) | end distance (m) | end share inside |
|---|---|---|---|---|---|---|---|---|
| 2 | all | 60 | -21.8 (-33.8 to -1.2; range -65.4 to 38.4) | 0 (0 to 0; range 0 to 4) | 51.2 (36.0 to 62.0; range -33.7 to 79.8) | 16.9 (9.4 to 25.5; range -33.8 to 58.1) | 0.12 (0.07 to 0.18; range 0.03 to 0.84) | 0.57 (0.28 to 0.85; range 0.00 to 1.00) |
| 2 | success | 8 | -9.7 (-18.5 to -1.3; range -31.7 to 1.6) | 0 (0 to 0; range 0 to 4) | 40.3 (32.2 to 45.6; range 21.6 to 62.0) | 7.6 (6.9 to 9.2; range 5.8 to 13.1) | 0.06 (0.05 to 0.07; range 0.03 to 0.10) | 0.95 (0.93 to 0.98; range 0.88 to 1.00) |
| 2 | failure | 52 | -24.9 (-36.4 to -1.0; range -65.4 to 38.4) | 0 (0 to 0; range 0 to 4) | 52.1 (37.1 to 63.2; range -33.7 to 79.8) | 18.8 (11.5 to 26.7; range -33.8 to 58.1) | 0.13 (0.09 to 0.18; range 0.03 to 0.84) | 0.43 (0.26 to 0.76; range 0.00 to 1.00) |
| 2 | aim short | 32 | -32.6 (-41.1 to -28.4; range -65.4 to -19.2) | 0 (0 to 0; range 0 to 0) | 39.5 (28.6 to 52.3; range -33.7 to 66.9) | 12.4 (8.2 to 22.3; range -33.8 to 58.1) | 0.17 (0.12 to 0.22; range 0.05 to 0.84) | 0.33 (0.18 to 0.66; range 0.00 to 0.96) |
| 2 | aim reached | 22 | -2.2 (-12.1 to 1.5; range -14.7 to 13.0) | 0 (0 to 2; range 0 to 4) | 61.3 (50.3 to 67.0; range 21.6 to 78.8) | 18.5 (12.1 to 23.5; range 5.8 to 55.3) | 0.08 (0.05 to 0.10; range 0.03 to 0.19) | 0.85 (0.58 to 0.96; range 0.30 to 1.00) |
| 2 | aim overshoot | 6 | 21.6 (17.6 to 25.5; range 16.3 to 38.4) | 1 (1 to 1; range 1 to 2) | 65.5 (54.3 to 73.6; range 50.0 to 79.8) | 31.6 (23.2 to 42.8; range 10.1 to 49.4) | 0.10 (0.07 to 0.19; range 0.07 to 0.37) | 0.55 (0.11 to 0.74; range 0.00 to 0.79) |
| 2 | ends in the target, heading past | 10 | 1.4 (-18.4 to 4.8; range -38.1 to 13.0) | 2 (0 to 2; range 0 to 4) | 64.7 (58.6 to 69.5; range 36.1 to 78.8) | 24.0 (19.6 to 27.2; range 17.3 to 55.3) | 0.05 (0.04 to 0.07; range 0.03 to 0.09) | 0.88 (0.85 to 0.95; range 0.81 to 1.00) |
| 3 | all | 60 | -51.0 (-57.7 to -29.9; range -76.6 to 40.2) | 0 (0 to 0; range 0 to 2) | 1.1 (-11.8 to 49.0; range -25.0 to 96.0) | -1.3 (-11.8 to 24.5; range -26.1 to 96.0) | 0.51 (0.36 to 0.62; range 0.05 to 0.76) | 0.00 (0.00 to 0.05; range 0.00 to 0.92) |
| 3 | success | 1 | 40.2 (40.2 to 40.2; range 40.2 to 40.2) | 1 (1 to 1; range 1 to 1) | 48.2 (48.2 to 48.2; range 48.2 to 48.2) | 12.7 (12.7 to 12.7; range 12.7 to 12.7) | 0.10 (0.10 to 0.10; range 0.10 to 0.10) | 0.92 (0.92 to 0.92; range 0.92 to 0.92) |
| 3 | failure | 59 | -51.0 (-57.8 to -31.3; range -76.6 to 32.1) | 0 (0 to 0; range 0 to 2) | -0.2 (-12.1 to 48.4; range -25.0 to 96.0) | -1.4 (-12.1 to 24.7; range -26.1 to 96.0) | 0.51 (0.37 to 0.62; range 0.05 to 0.76) | 0.00 (0.00 to 0.02; range 0.00 to 0.64) |
| 3 | aim short | 53 | -52.9 (-58.1 to -42.1; range -76.6 to -19.3) | 0 (0 to 0; range 0 to 0) | -3.6 (-13.0 to 34.0; range -25.0 to 96.0) | -3.6 (-13.1 to 21.3; range -26.1 to 96.0) | 0.55 (0.42 to 0.63; range 0.15 to 0.76) | 0.00 (0.00 to 0.01; range 0.00 to 0.39) |
| 3 | aim reached | 5 | -3.1 (-11.1 to 1.9; range -15.0 to 14.5) | 0 (0 to 1; range 0 to 2) | 76.3 (64.4 to 77.2; range 51.8 to 77.3) | 49.5 (38.8 to 50.2; range -2.1 to 64.4) | 0.18 (0.12 to 0.37; range 0.05 to 0.44) | 0.00 (0.00 to 0.45; range 0.00 to 0.64) |
| 3 | aim overshoot | 2 | 36.1 (34.1 to 38.2; range 32.1 to 40.2) | 1 (1 to 1; range 1 to 1) | 60.8 (54.5 to 67.1; range 48.2 to 73.4) | 1.2 (-4.6 to 6.9; range -10.4 to 12.7) | 0.17 (0.13 to 0.21; range 0.10 to 0.24) | 0.46 (0.23 to 0.69; range 0.00 to 0.92) |
| 4 | all | 60 | -56.4 (-65.9 to -52.8; range -78.5 to -15.8) | 0 (0 to 0; range 0 to 0) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | 0.58 (0.51 to 0.66; range 0.10 to 0.77) | 0.00 (0.00 to 0.03; range 0.00 to 0.66) |
| 4 | failure | 60 | -56.4 (-65.9 to -52.8; range -78.5 to -15.8) | 0 (0 to 0; range 0 to 0) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | 0.58 (0.51 to 0.66; range 0.10 to 0.77) | 0.00 (0.00 to 0.03; range 0.00 to 0.66) |
| 4 | aim short | 60 | -56.4 (-65.9 to -52.8; range -78.5 to -15.8) | 0 (0 to 0; range 0 to 0) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | 0.58 (0.51 to 0.66; range 0.10 to 0.77) | 0.00 (0.00 to 0.03; range 0.00 to 0.66) |
| 5 | all | 60 | -57.2 (-65.1 to -52.9; range -78.7 to -45.0) | 0 (0 to 0; range 0 to 0) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | 0.60 (0.56 to 0.67; range 0.47 to 0.78) | 0.00 (0.00 to 0.03; range 0.00 to 0.24) |
| 5 | failure | 60 | -57.2 (-65.1 to -52.9; range -78.7 to -45.0) | 0 (0 to 0; range 0 to 0) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | 0.60 (0.56 to 0.67; range 0.47 to 0.78) | 0.00 (0.00 to 0.03; range 0.00 to 0.24) |
| 5 | aim short | 60 | -57.2 (-65.1 to -52.9; range -78.7 to -45.0) | 0 (0 to 0; range 0 to 0) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | 0.60 (0.56 to 0.67; range 0.47 to 0.78) | 0.00 (0.00 to 0.03; range 0.00 to 0.24) |

Aim heading at the start: how far past the target's heading the box must be for its face to point at the target centre from where it starts. Turned back: from the most heading past to the end. Turn-back rate: the box's mean turning rate over the last 2 s, + = back toward the target's heading.

| N | group | episodes | aim heading at the start, past the target's heading (deg) | most heading past (deg) | at time (s) | at distance (m) | turned back (deg) | end heading past (deg) | turn-back rate in the last 2 s (deg per s) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | all | 60 | 29.6 (24.2 to 33.8; range 14.6 to 42.2) | 51.2 (36.0 to 62.0; range -33.7 to 79.8) | 16.2 (13.5 to 18.2; range 0.2 to 25.6) | 0.26 (0.18 to 0.33; range 0.06 to 0.84) | 31.7 (20.6 to 39.4; range 0.0 to 54.4) | 16.9 (9.4 to 25.5; range -33.8 to 58.1) | 1.6 (0.0 to 3.9; range -6.2 to 12.9) |
| 2 | success | 8 | 27.6 (23.4 to 29.6; range 16.5 to 29.7) | 40.3 (32.2 to 45.6; range 21.6 to 62.0) | 13.4 (12.8 to 14.8; range 11.6 to 17.0) | 0.20 (0.11 to 0.40; range 0.06 to 0.40) | 28.2 (23.6 to 39.3; range 14.6 to 54.4) | 7.6 (6.9 to 9.2; range 5.8 to 13.1) | 6.3 (4.1 to 7.6; range 2.1 to 8.8) |
| 2 | failure | 52 | 31.2 (24.2 to 34.5; range 14.6 to 42.2) | 52.1 (37.1 to 63.2; range -33.7 to 79.8) | 16.5 (13.9 to 18.2; range 0.2 to 25.6) | 0.27 (0.19 to 0.33; range 0.10 to 0.84) | 32.0 (19.1 to 39.4; range 0.0 to 50.9) | 18.8 (11.5 to 26.7; range -33.8 to 58.1) | 1.2 (0.0 to 2.5; range -6.2 to 12.9) |
| 2 | aim short | 32 | 32.0 (24.0 to 35.5; range 14.6 to 42.2) | 39.5 (28.6 to 52.3; range -33.7 to 66.9) | 15.6 (12.3 to 17.1; range 0.2 to 25.6) | 0.26 (0.15 to 0.35; range 0.06 to 0.84) | 25.0 (17.0 to 31.8; range 0.0 to 42.9) | 12.4 (8.2 to 22.3; range -33.8 to 58.1) | 0.1 (0.0 to 2.3; range -6.2 to 7.3) |
| 2 | aim reached | 22 | 28.7 (25.4 to 31.2; range 16.5 to 36.7) | 61.3 (50.3 to 67.0; range 21.6 to 78.8) | 16.8 (13.9 to 18.3; range 11.6 to 22.0) | 0.27 (0.22 to 0.32; range 0.11 to 0.44) | 40.1 (33.9 to 42.7; range 14.6 to 54.4) | 18.5 (12.1 to 23.5; range 5.8 to 55.3) | 2.6 (1.7 to 5.9; range -0.1 to 12.9) |
| 2 | aim overshoot | 6 | 31.2 (28.7 to 35.4; range 22.4 to 37.9) | 65.5 (54.3 to 73.6; range 50.0 to 79.8) | 17.2 (16.2 to 20.0; range 16.2 to 24.2) | 0.20 (0.18 to 0.36; range 0.17 to 0.41) | 36.9 (29.9 to 41.5; range 2.7 to 50.9) | 31.6 (23.2 to 42.8; range 10.1 to 49.4) | 0.8 (0.4 to 3.7; range 0.0 to 8.1) |
| 2 | ends in the target, heading past | 10 | 31.9 (27.0 to 33.0; range 22.4 to 36.7) | 64.7 (58.6 to 69.5; range 36.1 to 78.8) | 18.3 (17.8 to 19.7; range 16.4 to 22.0) | 0.15 (0.14 to 0.22; range 0.10 to 0.33) | 36.6 (33.7 to 42.6; range 18.8 to 45.4) | 24.0 (19.6 to 27.2; range 17.3 to 55.3) | 1.7 (1.2 to 3.0; range 0.0 to 12.9) |
| 3 | all | 60 | 29.6 (24.2 to 33.8; range 14.6 to 42.2) | 1.1 (-11.8 to 49.0; range -25.0 to 96.0) | 19.2 (9.8 to 56.6; range 0.8 to 73.0) | 0.51 (0.37 to 0.62; range 0.16 to 0.76) | 0.0 (0.0 to 1.4; range 0.0 to 83.8) | -1.3 (-11.8 to 24.5; range -26.1 to 96.0) | -0.2 (-0.7 to 0.0; range -4.3 to 2.4) |
| 3 | success | 1 | 14.6 (14.6 to 14.6; range 14.6 to 14.6) | 48.2 (48.2 to 48.2; range 48.2 to 48.2) | 19.8 (19.8 to 19.8; range 19.8 to 19.8) | 0.19 (0.19 to 0.19; range 0.19 to 0.19) | 35.5 (35.5 to 35.5; range 35.5 to 35.5) | 12.7 (12.7 to 12.7; range 12.7 to 12.7) | 2.4 (2.4 to 2.4; range 2.4 to 2.4) |
| 3 | failure | 59 | 29.7 (24.8 to 33.8; range 14.6 to 42.2) | -0.2 (-12.1 to 48.4; range -25.0 to 96.0) | 18.8 (9.7 to 57.6; range 0.8 to 73.0) | 0.51 (0.38 to 0.62; range 0.16 to 0.76) | 0.0 (0.0 to 1.2; range 0.0 to 83.8) | -1.4 (-12.1 to 24.7; range -26.1 to 96.0) | -0.2 (-0.7 to 0.0; range -4.3 to 2.1) |
| 3 | aim short | 53 | 29.7 (24.2 to 33.8; range 14.6 to 42.2) | -3.6 (-13.0 to 34.0; range -25.0 to 96.0) | 17.0 (9.6 to 53.6; range 0.8 to 73.0) | 0.55 (0.44 to 0.63; range 0.16 to 0.76) | 0.0 (0.0 to 0.1; range 0.0 to 41.4) | -3.6 (-13.1 to 21.3; range -26.1 to 96.0) | -0.3 (-0.7 to 0.0; range -4.3 to 0.9) |
| 3 | aim reached | 5 | 32.9 (29.6 to 32.9; range 25.8 to 34.5) | 76.3 (64.4 to 77.2; range 51.8 to 77.3) | 55.6 (51.0 to 66.2; range 33.2 to 73.0) | 0.20 (0.18 to 0.37; range 0.18 to 0.47) | 26.1 (2.3 to 38.4; range 0.0 to 79.4) | 49.5 (38.8 to 50.2; range -2.1 to 64.4) | 0.4 (0.2 to 0.7; range -0.7 to 2.1) |
| 3 | aim overshoot | 2 | 21.3 (18.0 to 24.6; range 14.6 to 27.9) | 60.8 (54.5 to 67.1; range 48.2 to 73.4) | 25.8 (22.8 to 28.8; range 19.8 to 31.8) | 0.20 (0.20 to 0.21; range 0.19 to 0.21) | 59.6 (47.6 to 71.7; range 35.5 to 83.8) | 1.2 (-4.6 to 6.9; range -10.4 to 12.7) | 1.2 (0.6 to 1.8; range 0.0 to 2.4) |
| 4 | all | 60 | 29.6 (24.2 to 33.8; range 14.6 to 42.2) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | 12.1 (7.8 to 28.9; range 0.4 to 80.6) | 0.58 (0.51 to 0.66; range 0.19 to 0.78) | 0.0 (0.0 to 0.2; range 0.0 to 22.9) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | -0.1 (-0.3 to 0.0; range -2.6 to 1.4) |
| 4 | failure | 60 | 29.6 (24.2 to 33.8; range 14.6 to 42.2) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | 12.1 (7.8 to 28.9; range 0.4 to 80.6) | 0.58 (0.51 to 0.66; range 0.19 to 0.78) | 0.0 (0.0 to 0.2; range 0.0 to 22.9) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | -0.1 (-0.3 to 0.0; range -2.6 to 1.4) |
| 4 | aim short | 60 | 29.6 (24.2 to 33.8; range 14.6 to 42.2) | -18.8 (-24.3 to -7.9; range -35.6 to 48.7) | 12.1 (7.8 to 28.9; range 0.4 to 80.6) | 0.58 (0.51 to 0.66; range 0.19 to 0.78) | 0.0 (0.0 to 0.2; range 0.0 to 22.9) | -18.8 (-25.0 to -7.9; range -46.5 to 37.8) | -0.1 (-0.3 to 0.0; range -2.6 to 1.4) |
| 5 | all | 60 | 29.7 (24.2 to 33.8; range 14.6 to 42.2) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | 13.5 (8.4 to 24.9; range 2.0 to 123.4) | 0.62 (0.56 to 0.68; range 0.47 to 0.78) | 0.0 (0.0 to 0.0; range 0.0 to 1.1) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | -0.1 (-0.2 to 0.0; range -0.7 to 0.2) |
| 5 | failure | 60 | 29.7 (24.2 to 33.8; range 14.6 to 42.2) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | 13.5 (8.4 to 24.9; range 2.0 to 123.4) | 0.62 (0.56 to 0.68; range 0.47 to 0.78) | 0.0 (0.0 to 0.0; range 0.0 to 1.1) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | -0.1 (-0.2 to 0.0; range -0.7 to 0.2) |
| 5 | aim short | 60 | 29.7 (24.2 to 33.8; range 14.6 to 42.2) | -23.0 (-28.5 to -18.9; range -40.2 to -4.0) | 13.5 (8.4 to 24.9; range 2.0 to 123.4) | 0.62 (0.56 to 0.68; range 0.47 to 0.78) | 0.0 (0.0 to 0.0; range 0.0 to 1.1) | -23.1 (-28.5 to -19.0; range -41.3 to -4.0) | -0.1 (-0.2 to 0.0; range -0.7 to 0.2) |

| N | group | ended how | in the target at the end: heading short / within / past | not in the target at the end: heading short / within / past | never within 0.10 m: episodes | their face at the end: short by more than 15 / within 15 / more than 15 past | entered the target (80% inside at some step) | heading at entry: short / within / past |
|---|---|---|---|---|---|---|---|---|
| 2 | all | timeout 48, success 8, fall 4 (falls 4) | 0 / 8 / 10 | 1 / 20 / 21 | 33 | 31 / 0 / 2 | 28 | 0 / 1 / 27 |
| 2 | success | success 8 (falls 0) | 0 / 8 / 0 | 0 / 0 / 0 | 1 | 1 / 0 / 0 | 8 | 0 / 1 / 7 |
| 2 | failure | timeout 48, fall 4 (falls 4) | 0 / 0 / 10 | 1 / 20 / 21 | 32 | 30 / 0 / 2 | 20 | 0 / 0 / 20 |
| 2 | aim short | timeout 26, fall 4, success 2 (falls 4) | 0 / 2 / 3 | 1 / 17 / 9 | 25 | 25 / 0 / 0 | 8 | 0 / 0 / 8 |
| 2 | aim reached | timeout 16, success 6 (falls 0) | 0 / 6 / 7 | 0 / 2 / 7 | 5 | 5 / 0 / 0 | 20 | 0 / 1 / 19 |
| 2 | aim overshoot | timeout 6 (falls 0) | 0 / 0 / 0 | 0 / 1 / 5 | 3 | 1 / 0 / 2 | 0 | 0 / 0 / 0 |
| 2 | ends in the target, heading past | timeout 10 (falls 0) | 0 / 0 / 10 | 0 / 0 / 0 | 0 | 0 / 0 / 0 | 10 | 0 / 0 / 10 |
| 3 | all | timeout 31, box_tipped 18, fall 10, success 1 (falls 10) | 0 / 1 / 0 | 12 / 25 / 22 | 55 | 53 / 2 / 0 | 3 | 0 / 0 / 3 |
| 3 | success | success 1 (falls 0) | 0 / 1 / 0 | 0 / 0 / 0 | 0 | 0 / 0 / 0 | 1 | 0 / 0 / 1 |
| 3 | failure | timeout 31, box_tipped 18, fall 10 (falls 10) | 0 / 0 / 0 | 12 / 25 / 22 | 55 | 53 / 2 / 0 | 2 | 0 / 0 / 2 |
| 3 | aim short | timeout 26, box_tipped 18, fall 9 (falls 9) | 0 / 0 / 0 | 12 / 23 / 18 | 53 | 53 / 0 / 0 | 2 | 0 / 0 / 2 |
| 3 | aim reached | timeout 4, fall 1 (falls 1) | 0 / 0 / 0 | 0 / 1 / 4 | 2 | 0 / 2 / 0 | 0 | 0 / 0 / 0 |
| 3 | aim overshoot | success 1, timeout 1 (falls 0) | 0 / 1 / 0 | 0 / 1 / 0 | 0 | 0 / 0 / 0 | 1 | 0 / 0 / 1 |
| 4 | all | fall 25, timeout 21, box_tipped 14 (falls 25) | 0 / 0 / 0 | 38 / 15 / 7 | 59 | 59 / 0 / 0 | 0 | 0 / 0 / 0 |
| 4 | failure | fall 25, timeout 21, box_tipped 14 (falls 25) | 0 / 0 / 0 | 38 / 15 / 7 | 59 | 59 / 0 / 0 | 0 | 0 / 0 / 0 |
| 4 | aim short | fall 25, timeout 21, box_tipped 14 (falls 25) | 0 / 0 / 0 | 38 / 15 / 7 | 59 | 59 / 0 / 0 | 0 | 0 / 0 / 0 |
| 5 | all | fall 23, box_tipped 20, timeout 17 (falls 23) | 0 / 0 / 0 | 55 / 5 / 0 | 60 | 60 / 0 / 0 | 0 | 0 / 0 / 0 |
| 5 | failure | fall 23, box_tipped 20, timeout 17 (falls 23) | 0 / 0 / 0 | 55 / 5 / 0 | 60 | 60 / 0 / 0 | 0 | 0 / 0 / 0 |
| 5 | aim short | fall 23, box_tipped 20, timeout 17 (falls 23) | 0 / 0 / 0 | 55 / 5 / 0 | 60 | 60 / 0 / 0 | 0 | 0 / 0 / 0 |

## Stand-still use in each measure's groups

Counts are steps in which a duck's command is the stand-still action (forward command under 0.02 and no turn command); positions are outer end of the turn first, as in the z1 tables. The old-label rows repeat z1's table.

| N | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |
|---|---|---|---|---|---|---|
| 2 | old label fires, whole episode | 56 (8) | 6963 | 1849 (26.6%) | 1337 (19.2%), 800 (11.5%) | 51 |
| 2 | old label fires, from its step on | 56 (8) | 4172 | 1668 (40.0%) | 1337 (32.0%), 619 (14.8%) | 51 |
| 2 | old label does not fire, whole episode | 4 (0) | 380 | 260 (68.4%) | 130 (34.2%), 260 (68.4%) | 2 |
| 2 | aim overshoot, whole episode | 6 (0) | 780 | 411 (52.7%) | 161 (20.6%), 250 (32.1%) | 6 |
| 2 | aim overshoot, from its step on | 6 (0) | 235 | 225 (95.7%) | 160 (68.1%), 65 (27.7%) | 6 |
| 2 | no aim overshoot, whole episode | 54 (8) | 6563 | 1698 (25.9%) | 1306 (19.9%), 810 (12.3%) | 47 |
| 2 | aim category short, whole episode | 32 (2) | 3880 | 1294 (33.4%) | 1002 (25.8%), 710 (18.3%) | 28 |
| 2 | aim category reached, whole episode | 22 (6) | 2683 | 404 (15.1%) | 304 (11.3%), 100 (3.7%) | 19 |
| 2 | aim category overshoot, whole episode | 6 (0) | 780 | 411 (52.7%) | 161 (20.6%), 250 (32.1%) | 6 |
| 3 | old label fires, whole episode | 27 (1) | 9322 | 7983 (85.6%) | 1276 (13.7%), 5135 (55.1%), 7659 (82.2%) | 26 |
| 3 | old label fires, from its step on | 27 (1) | 5135 | 5015 (97.7%) | 1276 (24.8%), 3171 (61.8%), 4868 (94.8%) | 26 |
| 3 | old label does not fire, whole episode | 33 (0) | 4014 | 2423 (60.4%) | 1967 (49.0%), 2101 (52.3%), 2356 (58.7%) | 16 |
| 3 | aim overshoot, whole episode | 2 (1) | 511 | 492 (96.3%) | 167 (32.7%), 84 (16.4%), 492 (96.3%) | 2 |
| 3 | aim overshoot, from its step on | 2 (1) | 277 | 277 (100.0%) | 167 (60.3%), 84 (30.3%), 277 (100.0%) | 2 |
| 3 | no aim overshoot, whole episode | 58 (0) | 12825 | 9914 (77.3%) | 3076 (24.0%), 7152 (55.8%), 9523 (74.3%) | 40 |
| 3 | aim category short, whole episode | 53 (0) | 11006 | 8329 (75.7%) | 2733 (24.8%), 6414 (58.3%), 7945 (72.2%) | 35 |
| 3 | aim category reached, whole episode | 5 (0) | 1819 | 1585 (87.1%) | 343 (18.9%), 738 (40.6%), 1578 (86.8%) | 5 |
| 3 | aim category overshoot, whole episode | 2 (1) | 511 | 492 (96.3%) | 167 (32.7%), 84 (16.4%), 492 (96.3%) | 2 |
| 4 | old label fires, whole episode | 7 (0) | 2323 | 2017 (86.8%) | 178 (7.7%), 592 (25.5%), 586 (25.2%), 1792 (77.1%) | 7 |
| 4 | old label fires, from its step on | 7 (0) | 935 | 934 (99.9%) | 178 (19.0%), 392 (41.9%), 185 (19.8%), 869 (92.9%) | 7 |
| 4 | old label does not fire, whole episode | 53 (0) | 8804 | 7032 (79.9%) | 3529 (40.1%), 6027 (68.5%), 6414 (72.9%), 6627 (75.3%) | 39 |
| 4 | aim overshoot, whole episode | 0 | | | | |
| 4 | aim overshoot, from its step on | 0 | | | | |
| 4 | no aim overshoot, whole episode | 60 (0) | 11127 | 9049 (81.3%) | 3707 (33.3%), 6619 (59.5%), 7000 (62.9%), 8419 (75.7%) | 46 |
| 4 | aim category short, whole episode | 60 (0) | 11127 | 9049 (81.3%) | 3707 (33.3%), 6619 (59.5%), 7000 (62.9%), 8419 (75.7%) | 46 |
| 4 | aim category reached, whole episode | 0 | | | | |
| 4 | aim category overshoot, whole episode | 0 | | | | |
| 5 | old label fires, whole episode | 0 | | | | |
| 5 | old label fires, from its step on | 0 | | | | |
| 5 | old label does not fire, whole episode | 60 (0) | 13693 | 11823 (86.3%) | 8798 (64.3%), 10225 (74.7%), 10443 (76.3%), 10093 (73.7%), 10936 (79.9%) | 47 |
| 5 | aim overshoot, whole episode | 0 | | | | |
| 5 | aim overshoot, from its step on | 0 | | | | |
| 5 | no aim overshoot, whole episode | 60 (0) | 13693 | 11823 (86.3%) | 8798 (64.3%), 10225 (74.7%), 10443 (76.3%), 10093 (73.7%), 10936 (79.9%) | 47 |
| 5 | aim category short, whole episode | 60 (0) | 13693 | 11823 (86.3%) | 8798 (64.3%), 10225 (74.7%), 10443 (76.3%), 10093 (73.7%), 10936 (79.9%) | 47 |
| 5 | aim category reached, whole episode | 0 | | | | |
| 5 | aim category overshoot, whole episode | 0 | | | | |

## Geometry of the replayed starts

Aim heading: the heading error at which the pushing face points at the target centre from the start (negative = clockwise of the target's heading). Least heading: the same for the most favourable end point the 80% rule accepts for a square box. Median (25th to 75th percentile; range).

| N | replays | turn needed (deg) | heading error at the start (deg) | aim heading (deg) | more than 15 past the target's heading | least heading, any accepted end point (deg) | more than 15 past |
|---|---|---|---|---|---|---|---|
| 2 | 60 | 57.9 (53.4 to 64.4; range 45.4 to 78.7) | 30.8 (24.2 to 38.2; range 5.8 to 44.2) | -29.6 (-33.8 to -24.2; range -42.2 to -14.6) | 58 of 60 | clean: -19.4 (-22.9 to -14.2; range -30.2 to -4.1); L2: -19.4 (-22.9 to -14.2; range -30.2 to -4.1) | clean: 21 of 30; L2: 21 of 30 |
| 3 | 60 | 57.0 (53.0 to 65.9; range 45.4 to 78.8) | 31.1 (24.2 to 39.7; range 5.8 to 44.3) | -29.6 (-33.8 to -24.2; range -42.2 to -14.6) | 58 of 60 | clean: -15.5 (-19.0 to -11.4; range -27.1 to -0.9); L2: -15.5 (-19.0 to -11.4; range -27.1 to -0.9) | clean: 15 of 30; L2: 15 of 30 |
| 4 | 60 | 57.0 (52.9 to 66.0; range 45.4 to 78.7) | 31.1 (24.2 to 39.7; range 5.8 to 44.2) | -29.6 (-33.8 to -24.2; range -42.2 to -14.6) | 58 of 60 | clean: -12.1 (-15.5 to -8.5; range -23.7 to 0.0); L2: -12.1 (-15.5 to -8.5; range -23.7 to 0.0) | clean: 10 of 30; L2: 10 of 30 |
| 5 | 60 | 57.2 (52.9 to 65.1; range 45.4 to 78.7) | 31.1 (24.4 to 39.7; range 5.8 to 44.2) | -29.7 (-33.8 to -24.2; range -42.2 to -14.6) | 58 of 60 | clean: -8.5 (-12.7 to -4.9; range -20.1 to 0.0); L2: -8.5 (-12.7 to -4.9; range -20.1 to 0.0) | clean: 2 of 30; L2: 2 of 30 |

## Does the box travel the way its face points?

The least-heading column above assumes it does. The angle between the direction the box centre moved and its face normal: over every step (0.2 s) in which it moved at least 2 mm, unsigned, and over back-to-back 1 s windows in which it moved at least 1 cm, signed (+ = it moved to the left, counter-clockwise, of where the face pointed).

| N | steps | median (deg) | 75th percentile | 90th percentile | within 15 degrees | 1 s windows | signed median (25th to 75th) | unsigned median | 90th percentile | within 15 degrees |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 5893 | 14.5 | 23.0 | 32.0 | 3033 (51%) | 1188 | 1.1 (-11.6 to 10.1) | 10.8 | 21.7 | 819 (69%) |
| 3 | 4995 | 11.2 | 18.6 | 25.3 | 3168 (63%) | 910 | 7.3 (1.6 to 11.1) | 8.8 | 15.2 | 811 (89%) |
| 4 | 3392 | 8.2 | 13.6 | 20.1 | 2677 (79%) | 651 | 6.8 (3.3 to 9.6) | 7.6 | 12.7 | 615 (94%) |
| 5 | 2297 | 6.8 | 11.5 | 16.1 | 1995 (87%) | 435 | 6.1 (3.3 to 8.2) | 6.3 | 10.1 | 431 (99%) |
