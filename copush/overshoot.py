"""Did the box turn too far? The old "overshoot" label of z1 and the measures that replace it.

Everything here reads one episode's per-step push log (copush/pushlog.py, `env: {push_log: true}`) and nothing else.
Standard library only, so it also runs with /usr/bin/python3.

Two different angles are involved, and the old label mixed them up:

    heading error (`yaw_error_deg`)  the box's heading minus the TARGET'S heading, + = counter-clockwise. Task success
                                     needs it within 15 degrees once the box is in the target.
    aim error (`aim_deg`)            the rotation that would point the box's pushing face at the TARGET CENTRE,
                                     + = counter-clockwise. Minus the turn needed of copush/angles.py.

They differ by the bearing of the target centre seen from the box: heading error = bearing - aim error, where bearing
is measured from the target's own pushing direction. On the Stage 3 sets the target is ahead and to the right, so the
bearing is about -30 degrees at a big-turn start: a box whose face points straight at the target centre has a heading
error of about -30 degrees. It has to be turned PAST the target's heading to aim at the target.

The measures, all fixed on 2027-01-01 before any episode was counted with them:

1. Old label (`overshoot_step`), kept unchanged so earlier numbers reproduce: the heading error was within 15 degrees
   and is later below -15 degrees. It compares the box with the target's heading while the box is still travelling.

2. Aim overshoot (`aim_overshoot_step`), the main measure: on the approach, the pushing face points more than 15 degrees
   PAST the target centre, on the far side from where it started (so it came within 15 degrees of the target centre, or
   crossed it, and kept turning). This is the strict reading of "the box was turned too far".

3. Arc overshoot (`arc_overshoot_step`), the lenient bound: a box that arrives square to the target on one smooth arc
   must point past the target centre by as much as the bearing (its heading error is twice the bearing). An arc overshoot
   is the face pointing more than 15 degrees past even that. Every arc overshoot is an aim overshoot.

4. Heading past in the target (`end_state`): the episode ends with at least 80% of the box inside the target and the
   heading more than 15 degrees past the target's heading. This is the turned-too-far failure that costs task success.
   The same test at the first step with 80% of the box inside (the entry) is reported next to it.

"Past" always means further along the turn the start needed: the side is the sign of the first aim error (negative =
a clockwise turn, which is every big-turn start). Both angles are unwrapped before use, because the log folds them to
(-90, 90] (the box looks the same turned by 180 degrees) and a fold is not a turn.

The approach is the part of the episode before the box centre first comes within AIM_MIN_DIST of the target centre.
Closer than that the box centre is inside the target for certain (0.10 m is half the target's short side) and the
direction "toward the target centre" swings with every centimetre, so an aim error means nothing there; 15 degrees at
0.10 m is a 2.6 cm sideways miss.

That makes the aim overshoot sensitive: a box pushed dead straight at a point 6 cm beside the target centre, without
turning at all, shows an aim error above 15 degrees once it is within 23 cm. So every count is also made with the
approach ending at AIM_FAR_DIST = 0.27 m, where 15 degrees is a 7 cm sideways miss, the smallest miss the 80% rule
does not forgive for a square box (5 cm of room across the target's short side plus 20% of the box's 10 cm). How to
read the two, fixed beforehand: an aim overshoot at 0.27 m means the face was pointed clearly past the target while
the box was still on its way; one that shows only at 0.10 m happened in the last 27 cm and is a near miss in position.
No aim overshoot at 0.10 m means the box was not turned too far by either reading.

Timing of the log (checked against the z1 logs): `aim_deg` of a record is taken at the START of its step, that is from
the box pose at the end of the previous record; `yaw_error_deg`, `dist` and `overlap` are taken at the END of the step.
A step reported here is the `step` of the record that shows the event.
"""
from __future__ import annotations

from typing import Optional

TOL = 15.0                 # degrees: the angle tolerance of task success and of the old label
AIM_MIN_DIST = 0.10        # metres: the approach ends when the box centre is first this close to the target centre
AIM_FAR_DIST = 0.27        # metres: the second, less sensitive end of the approach (15 degrees there = a 7 cm miss)
IN_TARGET_OVERLAP = 0.80   # share of the box inside the target: the 80% rule of task success
DT = 0.2                   # seconds per env step (one push-log record)


# ── the old label ─────────────────────────────────────────────────────────────

def overshoot_step(plog: list, tol: float = TOL) -> Optional[int]:
    """The OLD label, unchanged from scripts/rl/run_z1_zeroshot.py: the step at which the box, having been within `tol`
    degrees of the target's heading, is more than `tol` past it on the clockwise side (heading error below -tol).
    None if that never happens. It does not say the box was turned too far: see the module text."""
    inside = False
    for r in plog:
        if abs(r["yaw_error_deg"]) <= tol:
            inside = True
        elif inside and r["yaw_error_deg"] < -tol:
            return r["step"]
    return None


# ── shared pieces ─────────────────────────────────────────────────────────────

def unwrap_deg(xs: list) -> list:
    """A series of angles folded to (-90, 90] made continuous: each step's change is taken as the smallest one (within
    90 degrees either way). The first value is kept."""
    out: list = []
    for x in xs:
        out.append(float(x) if not out else out[-1] + ((x - prev + 90.0) % 180.0 - 90.0))
        prev = x
    return out


def turn_side(plog: list) -> int:
    """-1 when the start needs a clockwise turn (first aim error below 0), +1 otherwise."""
    return -1 if plog[0]["aim_deg"] < 0 else 1


def _start_heading(plog: list, dt: float) -> list:
    """Unwrapped heading error at the START of each record's step: the previous record's end value, and for the first
    record its own end value minus what the box turned during it."""
    end = unwrap_deg([r["yaw_error_deg"] for r in plog])
    return [end[0] - plog[0]["yaw_rate_dps"] * dt] + end[:-1]


def _fold(a: float) -> float:
    a = (a + 90.0) % 180.0 - 90.0
    return a + 180.0 if a <= -90.0 else a


# ── aim overshoot and arc overshoot ───────────────────────────────────────────

def aim_track(plog: list, tol: float = TOL, min_dist: float = AIM_MIN_DIST, dt: float = DT) -> dict:
    """The pushing face against the target centre over the approach.

    Returns
        side              -1 = the start needs a clockwise turn, +1 = counter-clockwise
        approach_records  how many records the approach has (from the first record to the one before the box centre is
                          first within `min_dist` of the target centre)
        reached_target    whether the approach ended that way (False: the box never got that close)
        past_deg          per approach record: how far the face points PAST the target centre (negative = still short)
        allowed_deg       per approach record: how far past the single arc that arrives square would point (0 or more)
        reach_step        first step with the face within `tol` of the target centre or past it, None if never
        overshoot_step    first step with the face more than `tol` past the target centre (aim overshoot), None if never
        arc_overshoot_step  first step with the face more than `tol` past the arc's allowance, None if never
        peak_past_deg     the largest past_deg (negative: the closest the face came, still short by that much)
        end_past_deg      past_deg at the last approach record
        category          "short" (never within tol), "reached" (within tol at some step, never more than tol past),
                          "overshoot" (more than tol past at some step); None when the approach has no record
    """
    side = turn_side(plog)
    n = len(plog)
    start_dist = [plog[0]["dist"]] + [r["dist"] for r in plog[:-1]]
    m = next((i for i in range(n) if start_dist[i] < min_dist), n)
    aim = unwrap_deg([r["aim_deg"] for r in plog])
    head = _start_heading(plog, dt)
    bearing0 = _fold(head[0] + aim[0])
    shift = bearing0 - (head[0] + aim[0])              # a whole number of half turns: the bearing is kept continuous
    past = [-side * aim[i] for i in range(m)]
    allowed = [min(90.0, max(0.0, side * (head[i] + aim[i] + shift))) for i in range(m)]
    out = {"side": side, "approach_records": m, "reached_target": m < n, "past_deg": past, "allowed_deg": allowed,
           "reach_step": None, "overshoot_step": None, "arc_overshoot_step": None,
           "peak_past_deg": max(past) if past else None, "end_past_deg": past[-1] if past else None, "category": None}
    for i in range(m):
        if out["reach_step"] is None and past[i] >= -tol:
            out["reach_step"] = plog[i]["step"]
        if out["overshoot_step"] is None and past[i] > tol:
            out["overshoot_step"] = plog[i]["step"]
        if out["arc_overshoot_step"] is None and past[i] > allowed[i] + tol:
            out["arc_overshoot_step"] = plog[i]["step"]
    if m:
        out["category"] = "overshoot" if out["overshoot_step"] is not None else "reached" if out["reach_step"] is not None else "short"
    return out


def aim_overshoot_step(plog: list, tol: float = TOL, min_dist: float = AIM_MIN_DIST) -> Optional[int]:
    """Aim overshoot: the first step of the approach at which the pushing face points more than `tol` degrees past the
    target centre, on the far side from where it started. None if that never happens."""
    return aim_track(plog, tol, min_dist)["overshoot_step"]


def arc_overshoot_step(plog: list, tol: float = TOL, min_dist: float = AIM_MIN_DIST) -> Optional[int]:
    """Arc overshoot: the first step of the approach at which the pushing face points more than `tol` degrees past where
    the single arc that arrives square to the target would point it. None if that never happens."""
    return aim_track(plog, tol, min_dist)["arc_overshoot_step"]


# ── the heading when it matters: in the target, and at the end ─────────────────

def heading_class(past_deg: float, tol: float = TOL) -> str:
    """"past" (more than tol beyond the target's heading, along the turn), "short" (more than tol before it) or "within"."""
    return "past" if past_deg > tol else "short" if past_deg < -tol else "within"


def end_state(plog: list, tol: float = TOL, overlap: float = IN_TARGET_OVERLAP) -> dict:
    """The box's heading against the TARGET'S heading at the end of the episode and on entering the target.

    Returns
        heading_past_deg  per record (end of step): how far the heading is past the target's heading along the turn the
                          start needed (negative = not yet there)
        end_heading_past_deg, end_heading   the last record's value and its class ("short", "within", "past")
        end_in_target     the last record has at least `overlap` of the box inside the target
        end_past_in_target   both: in the target and the heading more than tol past (the failure that costs success)
        end_dist, end_overlap   the last record's distance to the target centre (m) and share inside
        entry_step        first step with at least `overlap` of the box inside, None if never
        entry_heading_past_deg, entry_heading   the heading at that step, None if never
        in_target_past_steps   steps with at least `overlap` inside and the heading more than tol past
    """
    side = turn_side(plog)
    past = [side * e for e in unwrap_deg([r["yaw_error_deg"] for r in plog])]
    last = plog[-1]
    k = next((i for i, r in enumerate(plog) if r["overlap"] >= overlap), None)
    return {"heading_past_deg": past, "end_heading_past_deg": past[-1], "end_heading": heading_class(past[-1], tol),
            "end_in_target": last["overlap"] >= overlap,
            "end_past_in_target": last["overlap"] >= overlap and past[-1] > tol,
            "end_dist": last["dist"], "end_overlap": last["overlap"],
            "entry_step": None if k is None else plog[k]["step"],
            "entry_heading_past_deg": None if k is None else past[k],
            "entry_heading": None if k is None else heading_class(past[k], tol),
            "in_target_past_steps": sum(r["overlap"] >= overlap and p > tol for r, p in zip(plog, past))}


def describe(plog: list, tol: float = TOL, min_dist: float = AIM_MIN_DIST, overlap: float = IN_TARGET_OVERLAP) -> dict:
    """Every measure for one episode, without the per-record lists: the old label's step (`old_step`), the aim track,
    the aim track with the approach ending at AIM_FAR_DIST (keys starting `far_`) and the end state."""
    a = aim_track(plog, tol, min_dist)
    f = aim_track(plog, tol, AIM_FAR_DIST)
    e = end_state(plog, tol, overlap)
    out = {"old_step": overshoot_step(plog, tol), "steps": len(plog)}
    out.update({k: v for k, v in a.items() if k not in ("past_deg", "allowed_deg")})
    out.update({"far_" + k: f[k] for k in ("approach_records", "reach_step", "overshoot_step", "arc_overshoot_step",
                                           "peak_past_deg", "category")})
    out.update({k: v for k, v in e.items() if k != "heading_past_deg"})
    return out
