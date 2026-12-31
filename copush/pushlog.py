"""Per-step push log: who pushed how hard, and where each duck stood along the box (env.push_log, off by default).

With `env: {push_log: true}` the simulator also keeps each duck's SIGNED contact force on the box, and CoPushEnv appends
one record per env step (0.2 s) to `env.push_log` (a list, emptied at every reset). Nothing else changes: the extra
numbers are read-only sums over the same contact forces, so an episode with the log on is the episode with it off.

One record (step_record), forces averaged over the env step, in newtons:

    step, t                    1-based env step and episode time at its end (s)
    box_x, box_y, box_yaw_deg  the box at the end of the step
    yaw_rate_dps               how fast the box turned over the step, degrees per second, + = counter-clockwise
    yaw_error_deg              box yaw minus target yaw at the end of the step, folded to (-90, 90] (the box is symmetric)
    aim_deg                    at the start of the step: the rotation that would point the pushing face at the target
                               centre, + = counter-clockwise
    dist, overlap              box centre to target centre (m), share of the box inside the target, end of the step
    turn                       "cw", "ccw" or None: the box's own rotation this step, None under TURN_MIN_DPS
    ducks[duck]:
        force                  mean size of the contact force on the box (what cooperative success adds up)
        along                  its part along the box-to-target direction, signed (push is the same with negatives
                               clipped per physics step: the push_force every earlier log has)
        across                 its part across that direction, + = to the left of it
        torque                 its turning moment on the box about the box centre (N m), + = counter-clockwise
        pos                    where the duck stands along the box's long axis, from the box centre (m), + = to the LEFT
                               of the pushing direction (duck A's side at an in-contact start), at the start of the step
        pos_outer              pos with the sign of the turn: + = toward the OUTER end (the end that swings forward:
                               the left end in a clockwise turn, the right end in a counter-clockwise one), None when
                               the box is not turning
        contact_s, policy, vx, vyaw   time in contact this step, the low-level policy at its end, the command

The outer end is defined by the box's actual rotation, not by any reward or by where the target is.
"""
from __future__ import annotations

import math
from typing import Optional

from copush.angles import turn_needed_deg

TURN_MIN_DPS = 10.0            # a step counts as turning when the box rotates at least this fast (degrees per second)


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def fold(a: float) -> float:
    """An angle folded to (-pi/2, pi/2]: the box looks the same turned by 180 degrees."""
    a = (a + math.pi / 2) % math.pi - math.pi / 2
    return a + math.pi if a <= -math.pi / 2 else a


def aim_rad(box_xy, box_yaw: float, goal_xy) -> float:
    """The rotation (rad, + = counter-clockwise) that points the box's pushing face (the long-face normal nearest the
    bearing to the target) at the target centre."""
    bearing = math.atan2(goal_xy[1] - box_xy[1], goal_xy[0] - box_xy[0])
    return fold(wrap(bearing - (box_yaw + math.pi / 2)))


def start_turn_deg(start: dict, target: dict) -> float:
    """The turn angle of a test-set start ({"x", "y", "yaw" in degrees}): the rotation that points the pushing face at the
    target centre, in degrees, POSITIVE = CLOCKWISE (the long side on the heavy sets, whose target is ahead and to the
    right)."""
    return turn_needed_deg(start, target)          # "turn needed": the one shared definition, copush/angles.py


def push_frame(box_xy, box_yaw: float, duck_xys) -> tuple:
    """(face, left): the pushing direction (the long-face normal pointing away from the ducks) and the unit vector along
    the box's long axis to the left of it."""
    nx, ny = -math.sin(box_yaw), math.cos(box_yaw)
    s = sum((box_xy[0] - x) * nx + (box_xy[1] - y) * ny for x, y in duck_xys)
    side = 1.0 if s >= 0 else -1.0
    face = (side * nx, side * ny)
    return face, (-face[1], face[0])


def turn_of(yaw_rate_dps: float, min_dps: float = TURN_MIN_DPS) -> Optional[str]:
    if abs(yaw_rate_dps) < min_dps:
        return None
    return "ccw" if yaw_rate_dps > 0 else "cw"


def step_record(st0: dict, st: dict, ducks, step: int, dt: float, acc: dict, cmds: dict) -> dict:
    """One push-log record from the state before (st0) and after (st) an env step. acc[duck] = the step's mean force,
    along, across, push, torque and its contact time; cmds[duck] = (vx, vy, vyaw) as sent."""
    b0, b1, g = st0["box"], st["box"], st["goal"]
    rate = math.degrees(wrap(b1["yaw"] - b0["yaw"])) / dt
    turn = turn_of(rate)
    _, left = push_frame(b0["position"], b0["yaw"], [st0[d]["position"] for d in ducks])
    sign = {"cw": 1.0, "ccw": -1.0}.get(turn)
    out = {"step": int(step), "t": round(float(st["t"]), 3),
           "box_x": round(b1["position"][0], 5), "box_y": round(b1["position"][1], 5), "box_yaw_deg": round(math.degrees(b1["yaw"]), 3),
           "yaw_rate_dps": round(rate, 3), "yaw_error_deg": round(math.degrees(fold(wrap(b1["yaw"] - g["yaw"]))), 3),
           "aim_deg": round(math.degrees(aim_rad(b0["position"], b0["yaw"], g["position"])), 3),
           "dist": round(float(st["box_to_target"]), 5), "overlap": round(float(st["overlap"]), 5), "turn": turn, "ducks": {}}
    for d in ducks:
        x, y = st0[d]["position"]
        pos = (x - b0["position"][0]) * left[0] + (y - b0["position"][1]) * left[1]
        a = acc[d]
        out["ducks"][d] = {"force": round(a["force"], 5), "along": round(a["along"], 5), "across": round(a["across"], 5),
                           "push": round(a["push"], 5), "torque": round(a["torque"], 6), "pos": round(pos, 5),
                           "pos_outer": None if sign is None else round(sign * pos, 5),
                           "contact_s": round(a["contact_s"], 3), "policy": st[d]["policy"],
                           "vx": round(float(cmds[d][0]), 4), "vyaw": round(float(cmds[d][2]), 4)}
    return out


def by_position(log: list, dt: float = 0.2, key: str = "force") -> Optional[dict]:
    """Over an episode's TURNING steps: each duck's impulse (key x dt, summed), ordered from the outer end of the turn
    to the inner end (a duck's place is its mean pos_outer over those steps). Returns {"steps", "order" (ducks, outer
    first), "impulse" (same order), "share" (same order; None when the total is 0), "outer_share" (the outermost duck's
    share, None likewise)}, or None when the box never turned."""
    rows = [r for r in log if r["turn"] is not None]
    if not rows:
        return None
    ducks = list(rows[0]["ducks"])
    place = {d: sum(r["ducks"][d]["pos_outer"] for r in rows) / len(rows) for d in ducks}
    order = sorted(ducks, key=lambda d: -place[d])
    imp = [sum(abs(r["ducks"][d][key]) if key == "torque" else r["ducks"][d][key] for r in rows) * dt for d in order]
    tot = sum(imp)
    share = [v / tot for v in imp] if tot > 0 else None
    return {"steps": len(rows), "order": order, "impulse": imp, "share": share, "outer_share": None if share is None else share[0]}


def outer_inner(log: list, dt: float = 0.2, key: str = "force") -> Optional[dict]:
    """Two-end version that follows each step's own turn direction (a duck can be outer in one step and inner in the
    next, when the box swings back): the impulse of whichever duck stands farthest toward the outer end in that step,
    and of the one farthest toward the inner end, summed over the turning steps. None when the box never turned."""
    out, n = {"outer": 0.0, "inner": 0.0}, 0
    for r in log:
        if r["turn"] is None:
            continue
        ds = sorted(r["ducks"].values(), key=lambda v: -v["pos_outer"])
        val = (lambda v: abs(v[key])) if key == "torque" else (lambda v: v[key])
        out["outer"] += val(ds[0]) * dt
        out["inner"] += val(ds[-1]) * dt
        n += 1
    if not n:
        return None
    tot = out["outer"] + out["inner"]
    return {"steps": n, **out, "outer_share": out["outer"] / tot if tot > 0 else None}
