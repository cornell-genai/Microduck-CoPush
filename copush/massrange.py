"""Per-episode box mass and the push step limit that scales with it (experiments/d2-heavybox/h2-mass-range).

    limit_for_mass(points, 0.58)        # ceil of the linear interpolation through [[mass, steps], ...]; clamped at both ends
    stratified_masses(200, 0.5, 0.7, seed)   # n masses covering [lo, hi] evenly, in a seeded random order

The env uses limit_for_mass when `env.max_steps_by_mass` is set (copush.env.CoPushEnv.reset).
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

# The h2 table: steps at which the mean two-duck open-loop box displacement reaches 1.04 m (1.3 x the 0.797 m 90th percentile
# centre distance), rounded up: experiments/d2-heavybox/h2-mass-range/results/speeds_perturbed.json, field N2.mean_reach_1.04.
H2_POINTS = [[0.50, 101], [0.55, 109], [0.60, 126], [0.65, 156], [0.70, 173]]


def check_points(points: Sequence) -> list:
    pts = [(float(m), float(s)) for m, s in points]
    if len(pts) < 1 or any(b[0] <= a[0] for a, b in zip(pts, pts[1:])):
        raise ValueError(f"env.max_steps_by_mass needs [mass, steps] points with increasing masses, got {points!r}")
    if any(s < 1 for _, s in pts):
        raise ValueError(f"env.max_steps_by_mass steps must be at least 1, got {points!r}")
    return pts


def limit_for_mass(points: Sequence, mass: float) -> int:
    """Episode step limit for a box mass: the linear interpolation through the (mass, steps) points, rounded UP to a whole
    number of steps (a small epsilon guards against float noise at the points themselves); outside the range the end values."""
    pts = check_points(points)
    mass = float(mass)
    if mass <= pts[0][0]:
        v = pts[0][1]
    elif mass >= pts[-1][0]:
        v = pts[-1][1]
    else:
        v = pts[-1][1]
        for (m0, s0), (m1, s1) in zip(pts, pts[1:]):
            if m0 <= mass <= m1:
                v = s0 + (s1 - s0) * (mass - m0) / (m1 - m0)
                break
    return int(math.ceil(v - 1e-9))


def stratified_masses(n: int, lo: float, hi: float, seed: int, decimals: int = 3) -> list:
    """mass_i = lo + (hi - lo) * (perm[i] + u_i) / n: one mass in each of n equal slices of [lo, hi], seeded jitter and order."""
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    u = rng.uniform(size=n)
    return [round(float(lo + (hi - lo) * (perm[i] + u[i]) / n), decimals) for i in range(n)]
