"""The two angles of a box start. They are different things and must not be mixed.

Box start angle (`box_start_angle_deg`, the `dyaw` of a test-set start, `env.box_start.dyaw` in a config): how far the
box starts rotated from the target's heading, in degrees, + = counter-clockwise. It is a task setting: the heavy-box
sets and training draw it from -45 to +45 degrees. It says how the box was placed, not how hard the turn is.

Turn needed (`turn_needed_deg`): the clockwise rotation that points the box's pushing face at the target centre, in
degrees. The pushing face is the long face whose outward direction is nearest the direction from the box to the target.
It depends on the box start angle AND on where the box sits relative to the target, so it reaches further than 45
degrees (to about 89 in training and 79 on the heavy-box test sets, whose target is ahead and to the right of the box). Positive = clockwise,
seen from above; on the heavy-box sets that is the long side. Every per-angle breakdown uses turn needed, in the four
bins of TURN_BINS.

Both take poses as {"x", "y", "yaw"} with yaw in degrees, as in experiments/test_sets/*.json.
"""
from __future__ import annotations

import math

# (name, test) in reporting order; the edges -15, +15 and +45 belong to the inner bin
TURN_BINS = (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15),
             ("+15 to +45", lambda t: 15 < t <= 45), ("above +45", lambda t: t > 45))
TURN_BIN_NAMES = tuple(n for n, _ in TURN_BINS)


def wrap(a: float) -> float:
    """An angle in radians wrapped to [-pi, pi)."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def fold(a: float) -> float:
    """An angle in radians folded to (-pi/2, pi/2]: the box looks the same turned by 180 degrees."""
    a = (a + math.pi / 2) % math.pi - math.pi / 2
    return a + math.pi if a <= -math.pi / 2 else a


def turn_needed_deg(box: dict, target: dict) -> float:
    """Turn needed: the rotation (degrees, POSITIVE = CLOCKWISE) that points the box's pushing face at the target
    centre. `box` and `target` are {"x", "y", "yaw"}, yaw in degrees; only the target's position is used."""
    bearing = math.atan2(target["y"] - box["y"], target["x"] - box["x"])
    return -math.degrees(fold(wrap(bearing - math.radians(box["yaw"] - 90.0))))


def box_start_angle_deg(box: dict, target: dict) -> float:
    """Box start angle: the box's yaw minus the target's yaw (degrees, + = counter-clockwise), folded to [-90, 90)
    because the box is symmetric. Equal to a test-set start's `dyaw` when the nominal box is aligned with the target."""
    return (box["yaw"] - target["yaw"] + 90.0) % 180.0 - 90.0


def turn_bin(turn_deg: float) -> str:
    """The name of the TURN_BINS bin a turn needed falls in."""
    return next(n for n, test in TURN_BINS if test(turn_deg))


def by_turn_needed(episodes: list, starts: list, target: dict, counters: dict) -> dict:
    """Counts per turn-needed bin. `episodes` carry "k", the index of their start in `starts`; `counters` maps a name
    to a function of an episode that returns true or false. Returns {bin: {"n": .., name: count, ..}} in bin order."""
    out = {n: {"n": 0, **{c: 0 for c in counters}} for n in TURN_BIN_NAMES}
    for e in episodes:
        cell = out[turn_bin(turn_needed_deg(starts[e["k"]], target))]
        cell["n"] += 1
        for c, f in counters.items():
            cell[c] += bool(f(e))
    return out
