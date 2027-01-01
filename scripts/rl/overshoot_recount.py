"""Recount the big-turn replays with the old overshoot label and the measures of copush/overshoot.py.

Read-only on the push logs (files n<N>__<set>__all.json as scripts/rl/run_z1_zeroshot.py writes them). No simulation.
Standard library only:

    /usr/bin/python3 scripts/rl/overshoot_recount.py --label "old box design" > runs/overshoot_recount.log 2>&1
    /usr/bin/python3 scripts/rl/overshoot_recount.py --pushlog-dir runs/<new run>/pushlog --ns 3 4 5 \
        --label "new box design" --out experiments/<...>/results/overshoot_recount.json

Writes <out>.json (every number and one row per episode) and a Markdown file of tables beside it. The definitions are in
copush/overshoot.py and were fixed before the first count
(experiments/stage3-scaling/decentralized/z1-zeroshot/results/overshoot_label.md).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from copush import overshoot as O  # noqa: E402
from copush.pushlog import by_position  # noqa: E402

SETS = ("clean", "L2")
STILL_VX = 0.02            # the same stand-still test as run_z1_zeroshot.py: forward command under 0.02 and no turn command
MOVE_MIN = 0.002           # metres: a step counts for the slip check when the box centre moved at least this far
WINDOW = 5                 # steps (1 s): the slip check is also made over windows this long, which average out the gait
WINDOW_MOVE_MIN = 0.01     # metres: a window counts when the box centre moved at least this far
END_STEPS = 10             # steps (2 s): the stretch at the end over which the box's turning rate is averaged
DEFAULT_OUT = "experiments/stage3-scaling/decentralized/z1-zeroshot/results/overshoot_recount.json"


def rp(path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def fold(a: float) -> float:
    a = (a + 90.0) % 180.0 - 90.0
    return a + 180.0 if a <= -90.0 else a


def quant(xs: list, p: float):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def spread(xs: list) -> dict:
    xs = [x for x in xs if x is not None]
    return {"n": len(xs), "median": quant(xs, 0.5), "q25": quant(xs, 0.25), "q75": quant(xs, 0.75),
            "min": min(xs) if xs else None, "max": max(xs) if xs else None}


def sp(s: dict, nd: int = 1) -> str:
    if not s["n"]:
        return "n/a"
    f = "%." + str(nd) + "f"
    return (f + " (" + f + " to " + f + "; range " + f + " to " + f + ")") % (s["median"], s["q25"], s["q75"], s["min"], s["max"])


# ── one episode ───────────────────────────────────────────────────────────────

def still(r: dict, d: str) -> bool:
    return r["ducks"][d]["vx"] < STILL_VX and r["ducks"][d]["vyaw"] == 0.0


def position_order(pl: list) -> list:
    """Ducks from the outer end of the turn to the inner end, as run_z1_zeroshot.push_and_still orders them."""
    bp = by_position(pl)
    if bp is not None and bp["share"] is not None:
        return bp["order"]
    ds = list(pl[0]["ducks"])
    return sorted(ds, key=lambda d: -sum(r["ducks"][d]["pos"] for r in pl))


def slip_angles(pl: list) -> list:
    """Per step in which the box centre moved at least MOVE_MIN: the angle between the way it moved and the way its
    pushing face points (degrees, folded, unsigned). 0 = the box travels along its face normal."""
    out = []
    for a, b in zip(pl, pl[1:]):
        dx, dy = b["box_x"] - a["box_x"], b["box_y"] - a["box_y"]
        if math.hypot(dx, dy) < MOVE_MIN:
            continue
        mid = a["box_yaw_deg"] + fold(b["box_yaw_deg"] - a["box_yaw_deg"]) / 2
        out.append(abs(fold(math.degrees(math.atan2(dy, dx)) - (mid - 90.0))))
    return out


def slip_windows(pl: list) -> list:
    """The same over back-to-back windows of WINDOW steps in which the box centre moved at least WINDOW_MOVE_MIN, signed:
    + = the box moved to the left (counter-clockwise) of the way its face pointed at the middle of the window."""
    out = []
    for i in range(0, len(pl) - WINDOW, WINDOW):
        a, b = pl[i], pl[i + WINDOW]
        dx, dy = b["box_x"] - a["box_x"], b["box_y"] - a["box_y"]
        if math.hypot(dx, dy) < WINDOW_MOVE_MIN:
            continue
        yaw = O.unwrap_deg([r["box_yaw_deg"] for r in pl[i:i + WINDOW + 1]])
        out.append(fold(math.degrees(math.atan2(dy, dx)) - (sum(yaw) / len(yaw) - 90.0)))
    return out


def episode_row(e: dict, key: str) -> tuple:
    """(row for the JSON, private data for the stand-still sums)."""
    pl = e["push_log"]
    d = O.describe(pl)
    whole = O.aim_track(pl, min_dist=0.0)                   # the aim track over every record, for the values at a step
    past, allowed = whole["past_deg"], whole["allowed_deg"]
    head = O.end_state(pl)["heading_past_deg"]
    side = d["side"]
    start_head = pl[0]["yaw_error_deg"] - pl[0]["yaw_rate_dps"] * O.DT
    gate = d["approach_records"]
    row = {"n": e.get("n_ducks"), "set": key, "id": e["id"], "k": e.get("k"), "success": bool(e["success"]),
           "cooperative": bool(e["cooperative"]), "reason": e["reason"], "fell": bool(any(e["fell"])),
           "turn_needed_deg": round(-pl[0]["aim_deg"], 3), "start_heading_error_deg": round(start_head, 3),
           "start_aim_heading_deg": round(fold(start_head + pl[0]["aim_deg"]), 3),
           "start_dist": pl[0]["dist"]}
    row.update({k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()})
    row["aim_sign_changes"] = sum(1 for a, b in zip(past[:gate], past[1:gate]) if (a < 0) != (b < 0))
    row["most_heading_past_deg"] = round(max(head), 3)
    ipk = head.index(max(head))
    row["most_heading_past_t"], row["most_heading_past_dist"] = pl[ipk]["t"], pl[ipk]["dist"]
    row["turned_back_deg"] = round(max(head) - head[-1], 3)          # from the most past to the end
    tail = pl[-END_STEPS:]
    row["end_turn_back_rate_dps"] = round(-side * sum(r["yaw_rate_dps"] for r in tail) / len(tail), 3)   # + = turning back
    row["end_aim_past_deg"] = round(past[-1], 3)            # only meaningful when the box never came within the gate
    row["end_raw_aim_deg"] = pl[-1]["aim_deg"]
    if d["old_step"] is not None:
        i = next(j for j, r in enumerate(pl) if r["step"] == d["old_step"])
        row["at_old_step"] = {"dist": pl[i]["dist"], "overlap": pl[i]["overlap"], "aim_past_deg": round(past[i], 3),
                              "heading_past_deg": round(head[i], 3), "arc_allowed_deg": round(allowed[i], 3),
                              "in_approach": i < gate, "t": pl[i]["t"]}
    if d["overshoot_step"] is not None:
        i = next(j for j, r in enumerate(pl) if r["step"] == d["overshoot_step"])
        row["at_aim_overshoot_step"] = {"t": pl[i]["t"], "dist": pl[max(0, i - 1)]["dist"], "overlap": pl[max(0, i - 1)]["overlap"],
                                        "heading_past_deg": round(head[max(0, i - 1)], 3), "aim_past_deg": round(past[i], 3)}
    sl = slip_angles(pl)
    row["slip_steps"], row["slip_median_deg"] = len(sl), (round(quant(sl, 0.5), 2) if sl else None)
    order = position_order(pl)
    priv = {"still": [[still(r, dk) for dk in order] for r in pl], "steps": [r["step"] for r in pl], "slip": sl,
            "slip_windows": slip_windows(pl)}
    return row, priv


# ── sums over episodes ────────────────────────────────────────────────────────

def still_sum(pairs: list, n: int, from_key: str = None) -> dict:
    """Stand-still use over a group of episodes, as run_z1_zeroshot.push_and_still reports it. pairs = [(row, priv)];
    with from_key, only the steps from row[from_key] on."""
    tot, anyc, with_any = 0, 0, 0
    by = [0] * n
    for row, priv in pairs:
        s0 = row[from_key] if from_key else None
        recs = [st for st, k in zip(priv["still"], priv["steps"]) if s0 is None or k >= s0]
        tot += len(recs)
        a = sum(any(st) for st in recs)
        anyc += a
        with_any += a > 0
        for i in range(n):
            by[i] += sum(st[i] for st in recs)
    return {"episodes": len(pairs), "successes": sum(r["success"] for r, _ in pairs), "steps": tot, "any_still_steps": anyc,
            "any_still_share": anyc / tot if tot else None, "still_steps_by_position": by,
            "still_share_by_position": [b / tot if tot else None for b in by], "episodes_with_any_still": with_any}


MEASURES = (("old_label", "old label", lambda r: r["old_step"] is not None),
            ("aim_overshoot", "aim overshoot (approach to 0.10 m)", lambda r: r["overshoot_step"] is not None),
            ("aim_overshoot_far", "aim overshoot (approach to 0.27 m)", lambda r: r["far_overshoot_step"] is not None),
            ("arc_overshoot", "arc overshoot", lambda r: r["arc_overshoot_step"] is not None),
            ("past_in_target_at_end", "ends in the target, heading past", lambda r: r["end_past_in_target"]),
            ("past_in_target_at_entry", "enters the target with the heading past", lambda r: r["entry_heading"] == "past"))
CATS = ("short", "reached", "overshoot")


def counts(rows: list) -> dict:
    out = {"replays": len(rows), "task_success": sum(r["success"] for r in rows)}
    for key, _, f in MEASURES:
        out[key] = sum(bool(f(r)) for r in rows)
    out["aim_category"] = {c: sum(r["category"] == c for r in rows) for c in CATS}
    out["aim_category_far"] = {c: sum(r["far_category"] == c for r in rows) for c in CATS}
    out["no_approach"] = sum(r["category"] is None for r in rows)
    return out


def summarise(n: int, pairs: list) -> dict:
    rows = [r for r, _ in pairs]
    out = {"n": n, "all": counts(rows), "by_outcome": {}, "by_set": {}, "by_set_and_outcome": {}}
    for name, ok in (("success", True), ("failure", False)):
        out["by_outcome"][name] = counts([r for r in rows if r["success"] == ok])
    for key in SETS:
        out["by_set"][key] = counts([r for r in rows if r["set"] == key])
        for name, ok in (("success", True), ("failure", False)):
            out["by_set_and_outcome"][key + ", " + name] = counts([r for r in rows if r["set"] == key and r["success"] == ok])
    out["old_label_by_aim_category"] = {c: {"old_label": sum(r["old_step"] is not None and r["category"] == c for r in rows),
                                            "no_old_label": sum(r["old_step"] is None and r["category"] == c for r in rows)} for c in CATS}
    old = [r for r in rows if r["old_step"] is not None]
    out["at_old_label_step"] = {
        "episodes": len(old), "time_s": spread([r["at_old_step"]["t"] for r in old]),
        "dist_m": spread([r["at_old_step"]["dist"] for r in old]), "overlap": spread([r["at_old_step"]["overlap"] for r in old]),
        "overlap_above_0": sum(r["at_old_step"]["overlap"] > 0 for r in old),
        "aim_past_deg": spread([r["at_old_step"]["aim_past_deg"] for r in old]),
        "face_still_short_by_more_than_15": sum(r["at_old_step"]["aim_past_deg"] < -O.TOL for r in old),
        "face_within_15": sum(abs(r["at_old_step"]["aim_past_deg"]) <= O.TOL for r in old),
        "face_more_than_15_past": sum(r["at_old_step"]["aim_past_deg"] > O.TOL for r in old),
        "in_approach": sum(r["at_old_step"]["in_approach"] for r in old)}
    out["geometry_from_logs"] = {
        "turn_needed_deg": spread([r["turn_needed_deg"] for r in rows]),
        "start_heading_error_deg": spread([r["start_heading_error_deg"] for r in rows]),
        "start_aim_heading_deg": spread([r["start_aim_heading_deg"] for r in rows]),
        "aim_heading_more_than_15_past": sum(r["side"] * r["start_aim_heading_deg"] > O.TOL for r in rows),
        "start_dist_m": spread([r["start_dist"] for r in rows])}
    aos = [r for r in rows if r["overshoot_step"] is not None]
    out["at_aim_overshoot_step"] = {
        "episodes": len(aos), "time_s": spread([r["at_aim_overshoot_step"]["t"] for r in aos]),
        "dist_m": spread([r["at_aim_overshoot_step"]["dist"] for r in aos]),
        "overlap": spread([r["at_aim_overshoot_step"]["overlap"] for r in aos]),
        "heading_past_deg": spread([r["at_aim_overshoot_step"]["heading_past_deg"] for r in aos]),
        "peak_aim_past_deg": spread([r["peak_past_deg"] for r in aos]),
        "ids": ["%s %d" % (r["set"], r["id"]) for r in aos],
        "ids_far": ["%s %d" % (r["set"], r["id"]) for r in aos if r["far_overshoot_step"] is not None]}
    groups = {"all": rows, "success": [r for r in rows if r["success"]], "failure": [r for r in rows if not r["success"]],
              "aim short": [r for r in rows if r["category"] == "short"], "aim reached": [r for r in rows if r["category"] == "reached"],
              "aim overshoot": [r for r in rows if r["category"] == "overshoot"],
              "ends in the target, heading past": [r for r in rows if r["end_past_in_target"]]}
    out["aim_and_endings"] = {}
    for name, g in groups.items():
        free = [r for r in g if not r["reached_target"]]      # the box never came within 0.10 m: the end aim is meaningful
        out["aim_and_endings"][name] = {
            "episodes": len(g), "peak_aim_past_deg": spread([r["peak_past_deg"] for r in g]),
            "start_aim_heading_past_deg": spread([r["side"] * r["start_aim_heading_deg"] for r in g]),
            "most_heading_past_t": spread([r["most_heading_past_t"] for r in g]),
            "most_heading_past_dist_m": spread([r["most_heading_past_dist"] for r in g]),
            "turned_back_deg": spread([r["turned_back_deg"] for r in g]),
            "end_turn_back_rate_dps": spread([r["end_turn_back_rate_dps"] for r in g]),
            "aim_sign_changes": spread([r["aim_sign_changes"] for r in g]),
            "most_heading_past_deg": spread([r["most_heading_past_deg"] for r in g]),
            "end_heading_past_deg": spread([r["end_heading_past_deg"] for r in g]),
            "end_dist_m": spread([r["end_dist"] for r in g]), "end_overlap": spread([r["end_overlap"] for r in g]),
            "end_heading": {c: sum(r["end_heading"] == c for r in g) for c in ("short", "within", "past")},
            "end_in_target": sum(r["end_in_target"] for r in g),
            "end_heading_by_place": {("in target" if it else "not in target") + ", heading " + c:
                                     sum(r["end_in_target"] == it and r["end_heading"] == c for r in g)
                                     for it in (True, False) for c in ("short", "within", "past")},
            "came_within_gate": sum(r["reached_target"] for r in g),
            "never_within_gate": {"episodes": len(free), "end_aim_past_deg": spread([r["end_aim_past_deg"] for r in free]),
                                  "end_face_short_by_more_than_15": sum(r["end_aim_past_deg"] < -O.TOL for r in free),
                                  "end_face_within_15": sum(abs(r["end_aim_past_deg"]) <= O.TOL for r in free),
                                  "end_face_more_than_15_past": sum(r["end_aim_past_deg"] > O.TOL for r in free)},
            "reasons": {x: sum(r["reason"] == x for r in g) for x in sorted({r["reason"] for r in g})},
            "falls": sum(r["fell"] for r in g),
            "entered_target": sum(r["entry_step"] is not None for r in g),
            "entry_heading": {c: sum(r["entry_heading"] == c for r in g) for c in ("short", "within", "past")},
            "entry_heading_past_deg": spread([r["entry_heading_past_deg"] for r in g])}
    slips = [s for _, p in pairs for s in p["slip"]]
    wins = [s for _, p in pairs for s in p["slip_windows"]]
    out["slip"] = {"steps": len(slips), "median_deg": quant(slips, 0.5), "q75_deg": quant(slips, 0.75), "q90_deg": quant(slips, 0.9),
                   "within_15_deg": sum(s <= 15 for s in slips),
                   "one_second": {"windows": len(wins), "median_signed_deg": quant(wins, 0.5), "q25_signed_deg": quant(wins, 0.25),
                                  "q75_signed_deg": quant(wins, 0.75), "median_abs_deg": quant([abs(w) for w in wins], 0.5),
                                  "q90_abs_deg": quant([abs(w) for w in wins], 0.9), "within_15_deg": sum(abs(w) <= 15 for w in wins)}}
    st = {}
    for key, label, f in (("old_label", "old label", lambda r: r["old_step"] is not None),
                          ("aim_overshoot", "aim overshoot", lambda r: r["overshoot_step"] is not None)):
        yes, no = [p for p in pairs if f(p[0])], [p for p in pairs if not f(p[0])]
        st[key] = {"fires": {"whole_episode": still_sum(yes, n),
                             "from_the_step_on": still_sum(yes, n, "old_step" if key == "old_label" else "overshoot_step")},
                   "does_not_fire": {"whole_episode": still_sum(no, n)}}
    st["by_aim_category"] = {c: still_sum([p for p in pairs if p[0]["category"] == c], n) for c in CATS}
    out["stand_still"] = st
    return out


def set_geometry(doc: dict, ids: list):
    """From the set file, when it is there: for the replayed starts, the heading error that points the face at the target
    centre, and the least such heading over every end point the 80% rule accepts for a square box (so: the least the box
    must be turned past the target's heading on any path along which it travels the way its face points)."""
    path = rp(doc.get("set", ""))
    if not os.path.isfile(path):
        return None
    S = json.load(open(path))
    T, B = S["target"], S["box"]["size"]
    slack_long = (T["size"][0] - B[0]) / 2 + 0.2 * B[0]
    slack_short = (T["size"][1] - B[1]) / 2 + 0.2 * B[1]
    ty = math.radians(T["yaw"])
    along, across = (math.cos(ty), math.sin(ty)), (-math.sin(ty), math.cos(ty))
    want = set(ids)
    centre, least = [], []
    for s in S["starts"]:
        if s["id"] not in want:
            continue
        def bearing(px, py):
            return fold(math.degrees(math.atan2(py - s["y"], px - s["x"])) - (T["yaw"] - 90.0))
        c = bearing(T["x"], T["y"])
        corners = [bearing(T["x"] + a * slack_long * along[0] + b * slack_short * across[0],
                           T["y"] + a * slack_long * along[1] + b * slack_short * across[1]) for a in (-1, 1) for b in (-1, 1)]
        centre.append(c)
        least.append(0.0 if min(corners) <= 0.0 <= max(corners) else min(corners, key=abs))
    return {"set": doc.get("set"), "target": T, "box_size": B, "slack_along_long_side_m": round(slack_long, 4),
            "slack_along_short_side_m": round(slack_short, 4), "starts": len(centre),
            "aim_heading_deg": spread(centre), "aim_heading_beyond_15": sum(abs(c) > O.TOL for c in centre),
            "least_heading_any_accepted_end_deg": spread(least), "least_heading_beyond_15": sum(abs(x) > O.TOL for x in least)}


# ── the tables ────────────────────────────────────────────────────────────────

def frac(k: int, n: int) -> str:
    return "n/a" if not n else "%d of %d" % (k, n)


def still_row(n: int, name: str, g: dict) -> str:
    if not g["episodes"]:
        return "| %d | %s | 0 | | | | |" % (n, name)
    anys = "n/a" if not g["steps"] else "%d (%.1f%%)" % (g["any_still_steps"], 100 * g["any_still_share"])
    pos = ", ".join("n/a" if not g["steps"] else "%d (%.1f%%)" % (k, 100 * k / g["steps"]) for k in g["still_steps_by_position"])
    return "| %d | %s | %d (%d) | %d | %s | %s | %d |" % (n, name, g["episodes"], g["successes"], g["steps"], anys, pos, g["episodes_with_any_still"])


def write_md(path: str, out: dict) -> None:
    ns = [n for n in out["ns"] if str(n) in out["n"]]
    L = ["# Overshoot recount: %s" % out["label"], "",
         "Made by `scripts/rl/overshoot_recount.py` on %s from `%s` (%s). Read-only on the push logs; no simulation. "
         "Definitions: `copush/overshoot.py`, fixed before the first count. Tolerance %.0f degrees; the approach ends when the box "
         "centre is first within %.2f m of the target centre (second column: %.2f m); \"in the target\" is at least %.0f%% of the box inside."
         % (out["created"], out["pushlog_dir"], out["label"], O.TOL, O.AIM_MIN_DIST, O.AIM_FAR_DIST, 100 * O.IN_TARGET_OVERLAP), ""]
    if out["missing"]:
        L += ["No push log in the folder for: " + ", ".join(out["missing"]) + ".", ""]
    L += ["## Counts per N", "",
          "| N | replays | task successes | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | "
          "enters the target, heading past | aim category: short / reached / overshoot |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        c = out["n"][str(n)]["all"]
        L.append("| %d | %d | %d | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (
            n, c["replays"], c["task_success"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
            c["past_in_target_at_end"], c["past_in_target_at_entry"], *[c["aim_category"][x] for x in CATS]))
    L += ["", "## Split by set and by task success or failure", "",
          "| N | set | outcome | replays | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | "
          "enters the target, heading past | short / reached / overshoot |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        for name, c in ([(k.split(", ")[0] + " | " + k.split(", ")[1], v) for k, v in r["by_set_and_outcome"].items()]
                        + [("both | " + k, v) for k, v in r["by_outcome"].items()]):
            L.append("| %d | %s | %d | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (
                n, name, c["replays"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
                c["past_in_target_at_end"], c["past_in_target_at_entry"], *[c["aim_category"][x] for x in CATS]))
    L += ["", "## The old label against the aim category", "",
          "Short: the pushing face never came within 15 degrees of the target centre on the approach. Reached: it did and was "
          "never more than 15 degrees past. Overshoot: it was more than 15 degrees past.", "",
          "| N | old label fires: short / reached / overshoot | old label does not fire: short / reached / overshoot |", "|---|---|---|"]
    for n in ns:
        x = out["n"][str(n)]["old_label_by_aim_category"]
        L.append("| %d | %d / %d / %d | %d / %d / %d |" % (n, *[x[c]["old_label"] for c in CATS], *[x[c]["no_old_label"] for c in CATS]))
    L += ["", "## Where the box is at the old label's step", "",
          "Median (25th to 75th percentile; range). Aim past: negative = the face still points short of the target centre by that much.", "",
          "| N | episodes | time (s) | distance to the target centre (m) | any of the box inside the target | aim past (deg) | "
          "face short by more than 15 / within 15 / more than 15 past |", "|---|---|---|---|---|---|---|"]
    for n in ns:
        a = out["n"][str(n)]["at_old_label_step"]
        if not a["episodes"]:
            L.append("| %d | 0 | | | | | |" % n)
            continue
        L.append("| %d | %d | %s | %s | %s | %s | %d / %d / %d |" % (
            n, a["episodes"], sp(a["time_s"]), sp(a["dist_m"], 2), frac(a["overlap_above_0"], a["episodes"]), sp(a["aim_past_deg"]),
            a["face_still_short_by_more_than_15"], a["face_within_15"], a["face_more_than_15_past"]))
    L += ["", "## Where the box is at an aim overshoot", "",
          "At the first step with the face more than 15 degrees past the target centre. Median (25th to 75th percentile; range).", "",
          "| N | episodes | which (set and start id; * = also with the approach ending at 0.27 m) | time (s) | distance to the target centre (m) | "
          "share of the box inside | heading past the target's heading (deg) | most the face got past the target centre (deg) |",
          "|---|---|---|---|---|---|---|---|"]
    for n in ns:
        a = out["n"][str(n)]["at_aim_overshoot_step"]
        if not a["episodes"]:
            L.append("| %d | 0 | | | | | | |" % n)
            continue
        L.append("| %d | %d | %s | %s | %s | %s | %s | %s |" % (
            n, a["episodes"], ", ".join(x + ("*" if x in a["ids_far"] else "") for x in a["ids"]), sp(a["time_s"]), sp(a["dist_m"], 2),
            sp(a["overlap"], 2), sp(a["heading_past_deg"]), sp(a["peak_aim_past_deg"])))
    L += ["", "## The aim over the approach, and how episodes end", "",
          "Peak aim past: the furthest the face got toward (negative) or past (positive) the target centre on the approach. "
          "Most heading past and end heading past are against the target's heading. Median (25th to 75th percentile; range).", "",
          "| N | group | episodes | peak aim past (deg) | times the aim crosses the target centre | most heading past (deg) | end heading past (deg) | "
          "end distance (m) | end share inside |", "|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        for name, g in out["n"][str(n)]["aim_and_endings"].items():
            if g["episodes"]:
                L.append("| %d | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                    n, name, g["episodes"], sp(g["peak_aim_past_deg"]), sp(g["aim_sign_changes"], 0), sp(g["most_heading_past_deg"]),
                    sp(g["end_heading_past_deg"]), sp(g["end_dist_m"], 2), sp(g["end_overlap"], 2)))
    L += ["", "Aim heading at the start: how far past the target's heading the box must be for its face to point at the target centre "
          "from where it starts. Turned back: from the most heading past to the end. Turn-back rate: the box's mean turning rate over the "
          "last 2 s, + = back toward the target's heading.", "",
          "| N | group | episodes | aim heading at the start, past the target's heading (deg) | most heading past (deg) | at time (s) | "
          "at distance (m) | turned back (deg) | end heading past (deg) | turn-back rate in the last 2 s (deg per s) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        for name, g in out["n"][str(n)]["aim_and_endings"].items():
            if g["episodes"]:
                L.append("| %d | %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
                    n, name, g["episodes"], sp(g["start_aim_heading_past_deg"]), sp(g["most_heading_past_deg"]), sp(g["most_heading_past_t"]),
                    sp(g["most_heading_past_dist_m"], 2), sp(g["turned_back_deg"]), sp(g["end_heading_past_deg"]), sp(g["end_turn_back_rate_dps"])))
    L += ["", "| N | group | ended how | in the target at the end: heading short / within / past | not in the target at the end: heading short / within / past | "
          "never within 0.10 m: episodes | their face at the end: short by more than 15 / within 15 / more than 15 past | "
          "entered the target (80% inside at some step) | heading at entry: short / within / past |", "|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        for name, g in out["n"][str(n)]["aim_and_endings"].items():
            if not g["episodes"]:
                continue
            bp, nv = g["end_heading_by_place"], g["never_within_gate"]
            L.append("| %d | %s | %s | %d / %d / %d | %d / %d / %d | %d | %d / %d / %d | %d | %d / %d / %d |" % (
                n, name, ", ".join("%s %d" % kv for kv in sorted(g["reasons"].items(), key=lambda x: -x[1])) + " (falls %d)" % g["falls"],
                *[bp["in target, heading " + c] for c in ("short", "within", "past")],
                *[bp["not in target, heading " + c] for c in ("short", "within", "past")],
                nv["episodes"], nv["end_face_short_by_more_than_15"], nv["end_face_within_15"], nv["end_face_more_than_15_past"],
                g["entered_target"], *[g["entry_heading"][c] for c in ("short", "within", "past")]))
    L += ["", "## Stand-still use in each measure's groups", "",
          "Counts are steps in which a duck's command is the stand-still action (forward command under 0.02 and no turn command); "
          "positions are outer end of the turn first, as in the z1 tables. The old-label rows repeat z1's table.", "",
          "| N | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |",
          "|---|---|---|---|---|---|---|"]
    for n in ns:
        s = out["n"][str(n)]["stand_still"]
        L.append(still_row(n, "old label fires, whole episode", s["old_label"]["fires"]["whole_episode"]))
        L.append(still_row(n, "old label fires, from its step on", s["old_label"]["fires"]["from_the_step_on"]))
        L.append(still_row(n, "old label does not fire, whole episode", s["old_label"]["does_not_fire"]["whole_episode"]))
        L.append(still_row(n, "aim overshoot, whole episode", s["aim_overshoot"]["fires"]["whole_episode"]))
        L.append(still_row(n, "aim overshoot, from its step on", s["aim_overshoot"]["fires"]["from_the_step_on"]))
        L.append(still_row(n, "no aim overshoot, whole episode", s["aim_overshoot"]["does_not_fire"]["whole_episode"]))
        for c in CATS:
            L.append(still_row(n, "aim category %s, whole episode" % c, s["by_aim_category"][c]))
    L += ["", "## Geometry of the replayed starts", "",
          "Aim heading: the heading error at which the pushing face points at the target centre from the start (negative = clockwise of "
          "the target's heading). Least heading: the same for the most favourable end point the 80% rule accepts for a square box. "
          "Median (25th to 75th percentile; range).", "",
          "| N | replays | turn needed (deg) | heading error at the start (deg) | aim heading (deg) | more than 15 past the target's heading | "
          "least heading, any accepted end point (deg) | more than 15 past |", "|---|---|---|---|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        g = r["geometry_from_logs"]
        least = "; ".join("%s: %s" % (k, sp(v["least_heading_any_accepted_end_deg"])) for k, v in r["set_geometry"].items() if v) or "set file not found"
        lb = "; ".join("%s: %d of %d" % (k, v["least_heading_beyond_15"], v["starts"]) for k, v in r["set_geometry"].items() if v) or "n/a"
        L.append("| %d | %d | %s | %s | %s | %s | %s | %s |" % (
            n, r["all"]["replays"], sp(g["turn_needed_deg"]), sp(g["start_heading_error_deg"]), sp(g["start_aim_heading_deg"]),
            frac(g["aim_heading_more_than_15_past"], r["all"]["replays"]), least, lb))
    L += ["", "## Does the box travel the way its face points?", "",
          "The least-heading column above assumes it does. The angle between the direction the box centre moved and its face normal: "
          "over every step (0.2 s) in which it moved at least 2 mm, unsigned, and over back-to-back 1 s windows in which it moved at "
          "least 1 cm, signed (+ = it moved to the left, counter-clockwise, of where the face pointed).", "",
          "| N | steps | median (deg) | 75th percentile | 90th percentile | within 15 degrees | 1 s windows | signed median (25th to 75th) | "
          "unsigned median | 90th percentile | within 15 degrees |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        s = out["n"][str(n)]["slip"]
        w = s["one_second"]
        if s["steps"] and w["windows"]:
            L.append("| %d | %d | %.1f | %.1f | %.1f | %d (%.0f%%) | %d | %.1f (%.1f to %.1f) | %.1f | %.1f | %d (%.0f%%) |" % (
                n, s["steps"], s["median_deg"], s["q75_deg"], s["q90_deg"], s["within_15_deg"], 100 * s["within_15_deg"] / s["steps"],
                w["windows"], w["median_signed_deg"], w["q25_signed_deg"], w["q75_signed_deg"], w["median_abs_deg"], w["q90_abs_deg"],
                w["within_15_deg"], 100 * w["within_15_deg"] / w["windows"]))
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")


# ── main ──────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pushlog-dir", default="runs/stage3-scaling/z1/pushlog")
    ap.add_argument("--ns", type=int, nargs="*", default=[1, 2, 3, 4, 5])
    ap.add_argument("--label", default="old box design", help="text put in the output, for example the box design")
    ap.add_argument("--out", default=DEFAULT_OUT, help="the JSON file; the Markdown table is written beside it")
    a = ap.parse_args()
    out = {"label": a.label, "pushlog_dir": a.pushlog_dir, "created": time.strftime("%Y-%m-%d"), "ns": a.ns, "missing": [],
           "definitions": {"tolerance_deg": O.TOL, "approach_ends_within_m": O.AIM_MIN_DIST, "approach_ends_within_m_far": O.AIM_FAR_DIST,
                           "in_target_overlap": O.IN_TARGET_OVERLAP, "stand_still": "forward command under %.2f and turn command 0" % STILL_VX,
                           "module": "copush/overshoot.py"},
           "n": {}, "episodes": []}
    for n in a.ns:
        pairs, geo, policy = [], {}, None
        for key in SETS:
            path = os.path.join(rp(a.pushlog_dir), "n%d__%s__all.json" % (n, key))
            if not os.path.isfile(path):
                out["missing"].append("N = %d %s" % (n, key))
                continue
            doc = json.load(open(path))
            policy = doc.get("policy")
            for e in doc["episodes"]:
                row, priv = episode_row(e, key)
                row["n"] = n
                pairs.append((row, priv))
            geo[key] = set_geometry(doc, [e["id"] for e in doc["episodes"]])
        if not pairs:
            print("N = %d: no push log in %s" % (n, a.pushlog_dir))
            continue
        r = summarise(n, pairs)
        r["policy"], r["set_geometry"] = policy, geo
        out["n"][str(n)] = r
        out["episodes"] += [row for row, _ in pairs]
        c = r["all"]
        print("N = %d (%s): %d replays, %d task successes | old label %d | aim overshoot %d (far %d) | arc overshoot %d | ends in the target "
              "with the heading past %d | aim category short %d, reached %d, overshoot %d" % (
                  n, a.label, c["replays"], c["task_success"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
                  c["past_in_target_at_end"], *[c["aim_category"][x] for x in CATS]))
    os.makedirs(os.path.dirname(rp(a.out)), exist_ok=True)
    with open(rp(a.out), "w") as f:
        json.dump(out, f, indent=1)
    md = os.path.splitext(rp(a.out))[0] + ".md"
    write_md(md, out)
    print("wrote %s and %s" % (a.out, os.path.relpath(md, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
