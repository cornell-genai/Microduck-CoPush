# tip_eval physics: does the box tip before it slides?

Made by `scripts/rl/tip_eval.py physics` on 2027-01-01. Every number of the box is read from the simulator built at the config and reset once (the friction from the box's own contacts with the floor); the simulator is then closed. Statics only: nothing is simulated.

**The formula.** A rigid box of mass m rests on a floor with friction coefficient mu. Its centre of mass is a horizontal distance a behind its front bottom edge (half the depth for a uniform box) and a height c above the floor. A horizontal force F pushes slowly on the rear face at height h.

- It slides when F >= mu x m x g.
- It starts to roll about its front bottom edge when F x h >= m x g x a, so F_tip(h) = m x g x a / h.
- It tips before it slides when F_tip(h) < mu x m x g, that is when h > h* = a / mu (the critical height).
- Once tilted it falls over by itself past atan(a / c): the centre of mass is then over the front edge.

Left out: friction at the duck's contact, which can also lift or press down the rear of the box; several ducks pushing at different heights; anything dynamic (a kick, a rocking box).

## The boxes

| config | N | box (length x depth x height m) | mass (kg) | centre of mass height c (m) | a (m) | floor friction mu | slides at (N) | critical height h* (m) | h* as a share of the box height | tip force at the top edge (N) | falls over by itself past (deg) | inertia about the long axis (kg m2) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `experiments/stage3-scaling/configs/n2.yaml` | 2 | 0.280 x 0.100 x 0.090 | 0.600 | 0.0450 | 0.0500 | 1.000 | 5.89 | 0.0500 | 56% | 3.27 | 48.0 | 0.000905 |
| `experiments/stage3-scaling/configs/n3.yaml` | 3 | 0.480 x 0.100 x 0.090 | 0.900 | 0.0450 | 0.0500 | 1.000 | 8.83 | 0.0500 | 56% | 4.91 | 48.0 | 0.001358 |
| `experiments/stage3-scaling/configs/variants/n3-a.yaml` | 3 | 0.480 x 0.140 x 0.090 | 0.900 | 0.0450 | 0.0700 | 1.000 | 8.83 | 0.0700 | 78% | 6.87 | 57.3 | 0.002078 |
| `experiments/stage3-scaling/configs/variants/n3-b.yaml` | 3 | 0.480 x 0.100 x 0.090 | 0.900 | 0.0200 | 0.0500 | 1.000 | 8.83 | 0.0500 | 56% | 4.91 | 68.2 | 0.001200 |
| `experiments/stage3-scaling/configs/variants/n3-c.yaml` | 3 | 0.480 x 0.140 x 0.090 | 0.900 | 0.0200 | 0.0700 | 1.000 | 8.83 | 0.0700 | 78% | 6.87 | 74.1 | 0.001920 |

The friction is `experiments/stage3-scaling/configs/n2.yaml`: the box's floor contacts after a reset (4 contacts, geom rule 1.0); `experiments/stage3-scaling/configs/n3.yaml`: the box's floor contacts after a reset (4 contacts, geom rule 1.0); `experiments/stage3-scaling/configs/variants/n3-a.yaml`: the box's floor contacts after a reset (4 contacts, geom rule 1.0); `experiments/stage3-scaling/configs/variants/n3-b.yaml`: the box's floor contacts after a reset (4 contacts, geom rule 1.0); `experiments/stage3-scaling/configs/variants/n3-c.yaml`: the box's floor contacts after a reset (4 contacts, geom rule 1.0).
A critical height above the box height means a horizontal push anywhere on the face slides the box first.

## Tip force by push height

F_tip(h) in N, and in brackets its ratio to the sliding force (under 1: the box tips first).

`experiments/stage3-scaling/configs/n2.yaml` (slides at 5.89 N):

| push height h (m) | 0.010 | 0.020 | 0.030 | 0.040 | 0.050 | 0.060 | 0.070 | 0.080 | 0.090 |
|---|---|---|---|---|---|---|---|---|---|
| F_tip (ratio) | 29.43 (5.00) | 14.71 (2.50) | 9.81 (1.67) | 7.36 (1.25) | 5.89 (1.00) | 4.91 (0.83) | 4.20 (0.71) | 3.68 (0.62) | 3.27 (0.56) |

`experiments/stage3-scaling/configs/n3.yaml` (slides at 8.83 N):

| push height h (m) | 0.010 | 0.020 | 0.030 | 0.040 | 0.050 | 0.060 | 0.070 | 0.080 | 0.090 |
|---|---|---|---|---|---|---|---|---|---|
| F_tip (ratio) | 44.15 (5.00) | 22.07 (2.50) | 14.72 (1.67) | 11.04 (1.25) | 8.83 (1.00) | 7.36 (0.83) | 6.31 (0.71) | 5.52 (0.62) | 4.91 (0.56) |

`experiments/stage3-scaling/configs/variants/n3-a.yaml` (slides at 8.83 N):

| push height h (m) | 0.010 | 0.020 | 0.030 | 0.040 | 0.050 | 0.060 | 0.070 | 0.080 | 0.090 |
|---|---|---|---|---|---|---|---|---|---|
| F_tip (ratio) | 61.80 (7.00) | 30.90 (3.50) | 20.60 (2.33) | 15.45 (1.75) | 12.36 (1.40) | 10.30 (1.17) | 8.83 (1.00) | 7.73 (0.88) | 6.87 (0.78) |

`experiments/stage3-scaling/configs/variants/n3-b.yaml` (slides at 8.83 N):

| push height h (m) | 0.010 | 0.020 | 0.030 | 0.040 | 0.050 | 0.060 | 0.070 | 0.080 | 0.090 |
|---|---|---|---|---|---|---|---|---|---|
| F_tip (ratio) | 44.15 (5.00) | 22.07 (2.50) | 14.72 (1.67) | 11.04 (1.25) | 8.83 (1.00) | 7.36 (0.83) | 6.31 (0.71) | 5.52 (0.62) | 4.91 (0.56) |

`experiments/stage3-scaling/configs/variants/n3-c.yaml` (slides at 8.83 N):

| push height h (m) | 0.010 | 0.020 | 0.030 | 0.040 | 0.050 | 0.060 | 0.070 | 0.080 | 0.090 |
|---|---|---|---|---|---|---|---|---|---|
| F_tip (ratio) | 61.80 (7.00) | 30.90 (3.50) | 20.60 (2.33) | 15.45 (1.75) | 12.36 (1.40) | 10.30 (1.17) | 8.83 (1.00) | 7.73 (0.88) | 6.87 (0.78) |

## Next to the measured push heights

One row per measured run on that config (from a `tip_eval.py report` file). The typical push height is the median over ducks and episodes of each duck's force-weighted median contact height; "before tilt" uses only the contacts before the box first tilts above 5 degrees.

| config | run | N | controller | critical height h* (m) | typical push height before tilt (m) | F_tip there (N), ratio to sliding | which comes first there | typical push height, whole episode (m) | ratio to sliding | tipped or propped |
|---|---|---|---|---|---|---|---|---|---|---|
| `experiments/stage3-scaling/configs/n2.yaml` | n2_policy | 2 | policy | 0.0500 | 0.090 | 3.27, 0.55 | tipping | 0.090 | 0.55 | 7/200 (3.5%, 1.7 to 7.0) |
| `experiments/stage3-scaling/configs/n2.yaml` | n2_scripted_toward | 2 | scripted_toward | 0.0500 | 0.090 | 3.27, 0.56 | tipping | 0.090 | 0.56 | 2/200 (1.0%, 0.3 to 3.6) |
| `experiments/stage3-scaling/configs/n2.yaml` | n2_scripted_toward_365 | 2 | scripted_toward | 0.0500 | 0.090 | 3.27, 0.56 | tipping | 0.090 | 0.56 | 3/200 (1.5%, 0.5 to 4.3) |
| `experiments/stage3-scaling/configs/n3.yaml` | n3_policy | 3 | policy | 0.0500 | 0.090 | 4.91, 0.56 | tipping | 0.088 | 0.56 | 135/200 (67.5%, 60.7 to 73.6) |
| `experiments/stage3-scaling/configs/n3.yaml` | n3_scripted_toward | 3 | scripted_toward | 0.0500 | 0.090 | 4.91, 0.56 | tipping | 0.090 | 0.56 | 15/200 (7.5%, 4.6 to 12.0) |
| `experiments/stage3-scaling/configs/variants/n3-a.yaml` | no measured run on this config in the report file | | | | | | | | | |
| `experiments/stage3-scaling/configs/variants/n3-b.yaml` | no measured run on this config in the report file | | | | | | | | | |
| `experiments/stage3-scaling/configs/variants/n3-c.yaml` | no measured run on this config in the report file | | | | | | | | | |
