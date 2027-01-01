"""Recount the big-turn replays with the old overshoot label and the measures of copush/overshoot.py.

Read-only on the push logs. No simulation. Standard library only. Two kinds of push-log folder:

  z1 (one row per team size N; files n<N>__<set>__all.json as scripts/rl/run_z1_zeroshot.py writes them):
    /usr/bin/python3 scripts/rl/overshoot_recount.py --label "old box design" > runs/overshoot_recount.log 2>&1
    /usr/bin/python3 scripts/rl/overshoot_recount.py --pushlog-dir runs/<new run>/pushlog --ns 3 4 5 \
        --label "new box design" --out experiments/<...>/results/overshoot_recount.json

  f1 (one row per policy group; files <label>__<set>__all.json as scripts/rl/run_f1_finetune.py writes them, with
  label `start` for the starting policy and `s<seed>@<step>` for a pick, for example s1@200000__L2__all.json):
    /usr/bin/python3 scripts/rl/overshoot_recount.py --f1-run runs/stage3-scaling/f1 > runs/f1_overshoot_recount.log 2>&1
    /usr/bin/python3 scripts/rl/overshoot_recount.py --f1-run runs/stage3-scaling/f1-dry --out runs/stage3-scaling/f1-dry/results/overshoot_recount.json
  The groups: the starting policy, each fine-tune pick at the rule's budget (per seed and seeds pooled) and each
  specialist (per seed and seeds pooled). Which label is which pick comes from the run folder's s<seed>/picks.json, or
  from the report's results.json with --f1-results (then the old label's stand-still rows are also checked against it).

Writes <out>.json (every number and one row per episode) and a Markdown file of tables beside it. The definitions are in
copush/overshoot.py and were fixed before the first count
(experiments/stage3-scaling/decentralized/z1-zeroshot/results/overshoot_label.md).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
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
DEFAULT_PUSHLOG = "runs/stage3-scaling/z1/pushlog"
F1_OUT = "experiments/stage3-scaling/decentralized/f1-finetune/results/overshoot_recount.json"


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


# ── push-log file names and the f1 policy groups ──────────────────────────────

NAME_RE = re.compile(r"^(?P<label>[^_]+(?:_[^_]+)*?)__(?P<set>[^_]+)__(?P<mode>[A-Za-z0-9_]+)\.json$")
PICK_RE = re.compile(r"^s(\d+)@(\d+)$")
TEAM_RE = re.compile(r"^n(\d+)$")


def parse_name(filename: str):
    """A push-log file name `<label>__<set>__<mode>.json` taken apart, or None when it is not one. The label is
    `n<N>` (z1: the team size), `start` (f1: the starting policy) or `s<seed>@<step>` (f1: a pick, named by its seed and
    the plan's checkpoint step). Returns {"label", "set", "mode", "kind", "n", "seed", "step"} with kind "team", "start",
    "pick" or "other"; n, seed and step are None where the label does not carry them."""
    m = NAME_RE.match(os.path.basename(filename))
    if not m:
        return None
    label = m.group("label")
    out = {"label": label, "set": m.group("set"), "mode": m.group("mode"), "kind": "other", "n": None, "seed": None, "step": None}
    pick, team = PICK_RE.match(label), TEAM_RE.match(label)
    if label == "start":
        out["kind"] = "start"
    elif pick:
        out.update(kind="pick", seed=int(pick.group(1)), step=int(pick.group(2)))
    elif team:
        out.update(kind="team", n=int(team.group(1)))
    return out


def short_steps(steps: int) -> str:
    """200000 -> "200k", 1000000 -> "1M", 4000 -> "4k", 1536 -> "1,536"."""
    if steps >= 1000000 and steps % 100000 == 0:
        return ("%g" % (steps / 1e6)) + "M"
    if steps >= 1000 and steps % 1000 == 0:
        return "%dk" % (steps // 1000)
    return "{:,}".format(steps)


def f1_picks(run_dir: str, results_path: str = None) -> list:
    """The picks of an f1 run whose push log is replayed: [{"seed", "arm", "budget", "label", "step"}] in seed order.
    From the report's results.json when given, else from the run folder's s<seed>/picks.json files."""
    docs = []
    if results_path:
        res = json.load(open(rp(results_path)))
        docs = [{"seed": int(s), "arm": d["arm"], "picks": d["picks"]} for s, d in res["seeds"].items()]
    else:
        for path in glob.glob(os.path.join(rp(run_dir), "s*", "picks.json")):
            docs.append(json.load(open(path)))
    out = []
    for d in sorted(docs, key=lambda d: d["seed"]):
        for budget, row in sorted(d["picks"].items(), key=lambda kv: int(kv[0])):
            if row.get("push_log"):
                out.append({"seed": d["seed"], "arm": d["arm"], "budget": int(budget), "label": row["label"], "step": row.get("step")})
    return out


def f1_groups(labels: list, picks: list) -> list:
    """The policy groups of an f1 recount, in reporting order: the starting policy, then per arm (fine-tune, specialist)
    each seed's pick and the seeds pooled. `labels` are the labels that have a push-log file; a pick without a file is
    left out of its groups (the caller lists it as missing) and a label that is no pick gets a group of its own at the
    end, so nothing in the folder is dropped. Each group: {"name", "labels", "arm", "seeds", "budget", "steps", "pooled"}."""
    have, out, used = set(labels), [], set()
    if "start" in have:
        out.append({"name": "starting policy", "labels": ["start"], "arm": "start", "seeds": [], "budget": 0, "steps": [0], "pooled": False})
        used.add("start")
    for arm, word in (("finetune", "fine-tune"), ("specialist", "specialist")):
        rows = [p for p in picks if p["arm"] == arm and p["label"] in have]
        for budget in sorted({p["budget"] for p in rows}):
            at = [p for p in rows if p["budget"] == budget]
            head = "%s %s" % (word, short_steps(budget))
            for p in at:
                out.append({"name": "%s, seed %d" % (head, p["seed"]), "labels": [p["label"]], "arm": arm, "seeds": [p["seed"]],
                            "budget": budget, "steps": [p["step"]], "pooled": False})
            out.append({"name": "%s, seeds pooled" % head, "labels": [p["label"] for p in at], "arm": arm,
                        "seeds": [p["seed"] for p in at], "budget": budget, "steps": [p["step"] for p in at], "pooled": True})
            used.update(p["label"] for p in at)
    for label in sorted(have - used):
        out.append({"name": "other: %s" % label, "labels": [label], "arm": None, "seeds": [], "budget": None, "steps": [], "pooled": False})
    return out


def check_against_f1_results(out: dict, results_path: str) -> dict:
    """The old label's stand-still sums of each group against the same sums in the f1 report (results.json: a policy's
    `push`, an arm's `push_by_arm`), which the report makes from the same push logs with run_z1_zeroshot.push_and_still.
    Returns {"compared": k, "differences": [text]}; a group the report has no push block for is not compared."""
    res = json.load(open(rp(results_path)))
    by_label = {p.get("label", key): p for key, p in res["policies"].items()}
    by_label["start"] = res["policies"]["start"]
    arm_key = {}
    for key in res.get("push_by_arm", {}):
        arm_key[key.split("@")[0]] = key
    keys = ("episodes", "steps", "any_still_steps", "still_steps_by_position", "episodes_with_any_still")
    compared, diffs = 0, []
    for name in out["group_order"]:
        g = out["groups"][name]
        if g["pooled"]:
            ref = res["push_by_arm"].get(arm_key.get(g["arm"]))
        else:
            ref = (by_label.get(g["labels"][0]) or {}).get("push")
        if not ref:
            continue
        compared += 1
        mine = g["stand_still"]["old_label"]
        for theirs, ours, what in ((ref["stand_still"]["overshoot"]["whole_episode"], mine["fires"]["whole_episode"], "old label fires, whole episode"),
                                   (ref["stand_still"]["overshoot"]["from_overshoot_on"], mine["fires"]["from_the_step_on"], "old label fires, from its step on"),
                                   (ref["stand_still"]["no_overshoot"]["whole_episode"], mine["does_not_fire"]["whole_episode"], "old label does not fire")):
            for k in keys:
                if theirs[k] != ours[k]:
                    diffs.append("%s, %s, %s: results.json %s, recount %s" % (name, what, k, theirs[k], ours[k]))
    return {"results": results_path, "compared": compared, "differences": diffs}


# ── the tables ────────────────────────────────────────────────────────────────

def frac(k: int, n: int) -> str:
    return "n/a" if not n else "%d of %d" % (k, n)


def still_row(n, name: str, g: dict) -> str:
    """One stand-still row; `n` is the first column (the team size, or a policy group's name)."""
    if not g["episodes"]:
        return "| %s | %s | 0 | | | | |" % (n, name)
    anys = "n/a" if not g["steps"] else "%d (%.1f%%)" % (g["any_still_steps"], 100 * g["any_still_share"])
    pos = ", ".join("n/a" if not g["steps"] else "%d (%.1f%%)" % (k, 100 * k / g["steps"]) for k in g["still_steps_by_position"])
    return "| %s | %s | %d (%d) | %d | %s | %s | %d |" % (n, name, g["episodes"], g["successes"], g["steps"], anys, pos, g["episodes_with_any_still"])


def still_rows(first, s: dict) -> list:
    """The stand-still rows of one team size or policy group, in the order of the z1 recount."""
    L = [still_row(first, "old label fires, whole episode", s["old_label"]["fires"]["whole_episode"]),
         still_row(first, "old label fires, from its step on", s["old_label"]["fires"]["from_the_step_on"]),
         still_row(first, "old label does not fire, whole episode", s["old_label"]["does_not_fire"]["whole_episode"]),
         still_row(first, "aim overshoot, whole episode", s["aim_overshoot"]["fires"]["whole_episode"]),
         still_row(first, "aim overshoot, from its step on", s["aim_overshoot"]["fires"]["from_the_step_on"]),
         still_row(first, "no aim overshoot, whole episode", s["aim_overshoot"]["does_not_fire"]["whole_episode"])]
    return L + [still_row(first, "aim category %s, whole episode" % c, s["by_aim_category"][c]) for c in CATS]


def table_rows(out: dict) -> list:
    """(first column, summary) per table row: one per team size N (z1), or one per policy group (f1)."""
    if "groups" in out:
        return [(name, out["groups"][name]) for name in out["group_order"]]
    return [(str(n), out["n"][str(n)]) for n in out["ns"] if str(n) in out["n"]]


STILL_HEAD = ["| %s | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |",
              "|---|---|---|---|---|---|---|"]
GROUP_MEASURES = (("replays", lambda c: c["replays"]), ("task successes", lambda c: c["task_success"]),
                  ("old label", lambda c: c["old_label"]),
                  ("aim category: short", lambda c: c["aim_category"]["short"]),
                  ("aim category: reached", lambda c: c["aim_category"]["reached"]),
                  ("aim category: overshoot", lambda c: c["aim_category"]["overshoot"]),
                  ("no approach (the start is already within 0.10 m)", lambda c: c["no_approach"]),
                  ("aim overshoot (approach to 0.10 m)", lambda c: c["aim_overshoot"]),
                  ("aim overshoot (approach to 0.27 m)", lambda c: c["aim_overshoot_far"]),
                  ("arc overshoot", lambda c: c["arc_overshoot"]),
                  ("ends in the target, heading past", lambda c: c["past_in_target_at_end"]),
                  ("enters the target with the heading past", lambda c: c["past_in_target_at_entry"]))


def group_tables(out: dict) -> list:
    """f1: one section per policy group, with its counts (all replays, per set, per outcome) and its stand-still rows."""
    L = ["## One table per policy group", "",
         "Counts are replayed big-turn episodes. The stand-still tables count steps in which a duck's command is the stand-still action "
         "(forward command under 0.02 and no turn command); positions are outer end of the turn first. The old-label rows repeat the "
         "f1 report's own stand-still table.", ""]
    for name, r in table_rows(out):
        what = ", ".join("`%s`" % x for x in r["labels"])
        at = ""
        if r["arm"] in ("finetune", "specialist"):
            at = "; pick at budget %s duck steps, checkpoint%s %s duck steps" % (
                "{:,}".format(r["budget"]), "s" if len(r["steps"]) > 1 else "",
                ", ".join("n/a" if x is None else "{:,}".format(x) for x in r["steps"]))
        L += ["### %s" % name, "", "N = %d ducks. Push-log label%s: %s%s." % (r["n"], "s" if len(r["labels"]) > 1 else "", what, at), "",
              "| measure | all replays | clean set | L2 set | task successes | task failures |", "|---|---|---|---|---|---|"]
        cols = [r["all"], r["by_set"]["clean"], r["by_set"]["L2"], r["by_outcome"]["success"], r["by_outcome"]["failure"]]
        for label, f in GROUP_MEASURES:
            L.append("| %s | %s |" % (label, " | ".join(str(f(c)) for c in cols)))
        L += ["", STILL_HEAD[0] % "policy group", STILL_HEAD[1]] + still_rows(name, r["stand_still"]) + [""]
    return L


def write_md(path: str, out: dict) -> None:
    rows = table_rows(out)
    H = out.get("row_header", "N")
    L = ["# Overshoot recount: %s" % out["label"], "",
         "Made by `scripts/rl/overshoot_recount.py` on %s from `%s` (%s). Read-only on the push logs; no simulation. "
         "Definitions: `copush/overshoot.py`, fixed before the first count. Tolerance %.0f degrees; the approach ends when the box "
         "centre is first within %.2f m of the target centre (second column: %.2f m); \"in the target\" is at least %.0f%% of the box inside."
         % (out["created"], out["pushlog_dir"], out["label"], O.TOL, O.AIM_MIN_DIST, O.AIM_FAR_DIST, 100 * O.IN_TARGET_OVERLAP), ""]
    if out["missing"]:
        L += ["No push log in the folder for: " + ", ".join(out["missing"]) + ".", ""]
    if "groups" in out:
        L += ["Every table has one row per policy group: the starting policy (no training at this team size), each fine-tune pick at the "
              "rule's budget and each specialist, per seed and with the seeds pooled (a pooled row adds the seeds' replays up; the seeds "
              "replay the same starts). " + out.get("picks_from", ""), ""]
        chk = out.get("check_against_results_json")
        if chk:
            L += ["Check against the f1 report (`%s`): the old label's stand-still sums of %d group%s were compared; %s." % (
                chk["results"], chk["compared"], "" if chk["compared"] == 1 else "s",
                "all equal" if not chk["differences"] else "DIFFERENCES: " + "; ".join(chk["differences"])), ""]
        L += group_tables(out)
    L += ["## Counts per %s" % H, "",
          "| %s | replays | task successes | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | "
          "enters the target, heading past | aim category: short / reached / overshoot |" % H, "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        c = r["all"]
        L.append("| %s | %d | %d | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (
            n, c["replays"], c["task_success"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
            c["past_in_target_at_end"], c["past_in_target_at_entry"], *[c["aim_category"][x] for x in CATS]))
    L += ["", "## Split by set and by task success or failure", "",
          "| %s | set | outcome | replays | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | "
          "enters the target, heading past | short / reached / overshoot |" % H, "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        for name, c in ([(k.split(", ")[0] + " | " + k.split(", ")[1], v) for k, v in r["by_set_and_outcome"].items()]
                        + [("both | " + k, v) for k, v in r["by_outcome"].items()]):
            L.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (
                n, name, c["replays"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
                c["past_in_target_at_end"], c["past_in_target_at_entry"], *[c["aim_category"][x] for x in CATS]))
    L += ["", "## The old label against the aim category", "",
          "Short: the pushing face never came within 15 degrees of the target centre on the approach. Reached: it did and was "
          "never more than 15 degrees past. Overshoot: it was more than 15 degrees past.", "",
          "| %s | old label fires: short / reached / overshoot | old label does not fire: short / reached / overshoot |" % H, "|---|---|---|"]
    for n, r in rows:
        x = r["old_label_by_aim_category"]
        L.append("| %s | %d / %d / %d | %d / %d / %d |" % (n, *[x[c]["old_label"] for c in CATS], *[x[c]["no_old_label"] for c in CATS]))
    L += ["", "## Where the box is at the old label's step", "",
          "Median (25th to 75th percentile; range). Aim past: negative = the face still points short of the target centre by that much.", "",
          "| %s | episodes | time (s) | distance to the target centre (m) | any of the box inside the target | aim past (deg) | "
          "face short by more than 15 / within 15 / more than 15 past |" % H, "|---|---|---|---|---|---|---|"]
    for n, r in rows:
        a = r["at_old_label_step"]
        if not a["episodes"]:
            L.append("| %s | 0 | | | | | |" % n)
            continue
        L.append("| %s | %d | %s | %s | %s | %s | %d / %d / %d |" % (
            n, a["episodes"], sp(a["time_s"]), sp(a["dist_m"], 2), frac(a["overlap_above_0"], a["episodes"]), sp(a["aim_past_deg"]),
            a["face_still_short_by_more_than_15"], a["face_within_15"], a["face_more_than_15_past"]))
    L += ["", "## Where the box is at an aim overshoot", "",
          "At the first step with the face more than 15 degrees past the target centre. Median (25th to 75th percentile; range).", "",
          "| %s | episodes | which (set and start id; * = also with the approach ending at 0.27 m) | time (s) | distance to the target centre (m) | "
          "share of the box inside | heading past the target's heading (deg) | most the face got past the target centre (deg) |" % H,
          "|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        a = r["at_aim_overshoot_step"]
        if not a["episodes"]:
            L.append("| %s | 0 | | | | | | |" % n)
            continue
        L.append("| %s | %d | %s | %s | %s | %s | %s | %s |" % (
            n, a["episodes"], ", ".join(x + ("*" if x in a["ids_far"] else "") for x in a["ids"]), sp(a["time_s"]), sp(a["dist_m"], 2),
            sp(a["overlap"], 2), sp(a["heading_past_deg"]), sp(a["peak_aim_past_deg"])))
    L += ["", "## The aim over the approach, and how episodes end", "",
          "Peak aim past: the furthest the face got toward (negative) or past (positive) the target centre on the approach. "
          "Most heading past and end heading past are against the target's heading. Median (25th to 75th percentile; range).", "",
          "| %s | group | episodes | peak aim past (deg) | times the aim crosses the target centre | most heading past (deg) | end heading past (deg) | "
          "end distance (m) | end share inside |" % H, "|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        for name, g in r["aim_and_endings"].items():
            if g["episodes"]:
                L.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                    n, name, g["episodes"], sp(g["peak_aim_past_deg"]), sp(g["aim_sign_changes"], 0), sp(g["most_heading_past_deg"]),
                    sp(g["end_heading_past_deg"]), sp(g["end_dist_m"], 2), sp(g["end_overlap"], 2)))
    L += ["", "Aim heading at the start: how far past the target's heading the box must be for its face to point at the target centre "
          "from where it starts. Turned back: from the most heading past to the end. Turn-back rate: the box's mean turning rate over the "
          "last 2 s, + = back toward the target's heading.", "",
          "| %s | group | episodes | aim heading at the start, past the target's heading (deg) | most heading past (deg) | at time (s) | "
          "at distance (m) | turned back (deg) | end heading past (deg) | turn-back rate in the last 2 s (deg per s) |" % H, "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        for name, g in r["aim_and_endings"].items():
            if g["episodes"]:
                L.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
                    n, name, g["episodes"], sp(g["start_aim_heading_past_deg"]), sp(g["most_heading_past_deg"]), sp(g["most_heading_past_t"]),
                    sp(g["most_heading_past_dist_m"], 2), sp(g["turned_back_deg"]), sp(g["end_heading_past_deg"]), sp(g["end_turn_back_rate_dps"])))
    L += ["", "| %s | group | ended how | in the target at the end: heading short / within / past | not in the target at the end: heading short / within / past | "
          "never within 0.10 m: episodes | their face at the end: short by more than 15 / within 15 / more than 15 past | "
          "entered the target (80%% inside at some step) | heading at entry: short / within / past |" % H, "|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        for name, g in r["aim_and_endings"].items():
            if not g["episodes"]:
                continue
            bp, nv = g["end_heading_by_place"], g["never_within_gate"]
            L.append("| %s | %s | %s | %d / %d / %d | %d / %d / %d | %d | %d / %d / %d | %d | %d / %d / %d |" % (
                n, name, ", ".join("%s %d" % kv for kv in sorted(g["reasons"].items(), key=lambda x: -x[1])) + " (falls %d)" % g["falls"],
                *[bp["in target, heading " + c] for c in ("short", "within", "past")],
                *[bp["not in target, heading " + c] for c in ("short", "within", "past")],
                nv["episodes"], nv["end_face_short_by_more_than_15"], nv["end_face_within_15"], nv["end_face_more_than_15_past"],
                g["entered_target"], *[g["entry_heading"][c] for c in ("short", "within", "past")]))
    if "groups" not in out:                                 # f1: the stand-still rows are in each group's own section above
        L += ["", "## Stand-still use in each measure's groups", "",
              "Counts are steps in which a duck's command is the stand-still action (forward command under 0.02 and no turn command); "
              "positions are outer end of the turn first, as in the z1 tables. The old-label rows repeat z1's table.", "",
              STILL_HEAD[0] % H, STILL_HEAD[1]]
        for n, r in rows:
            L += still_rows(n, r["stand_still"])
    L += ["", "## Geometry of the replayed starts", "",
          "Aim heading: the heading error at which the pushing face points at the target centre from the start (negative = clockwise of "
          "the target's heading). Least heading: the same for the most favourable end point the 80% rule accepts for a square box. "
          "Median (25th to 75th percentile; range).", "",
          "| %s | replays | turn needed (deg) | heading error at the start (deg) | aim heading (deg) | more than 15 past the target's heading | "
          "least heading, any accepted end point (deg) | more than 15 past |" % H, "|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        g = r["geometry_from_logs"]
        least = "; ".join("%s: %s" % (k, sp(v["least_heading_any_accepted_end_deg"])) for k, v in r["set_geometry"].items() if v) or "set file not found"
        lb = "; ".join("%s: %d of %d" % (k, v["least_heading_beyond_15"], v["starts"]) for k, v in r["set_geometry"].items() if v) or "n/a"
        L.append("| %s | %d | %s | %s | %s | %s | %s | %s |" % (
            n, r["all"]["replays"], sp(g["turn_needed_deg"]), sp(g["start_heading_error_deg"]), sp(g["start_aim_heading_deg"]),
            frac(g["aim_heading_more_than_15_past"], r["all"]["replays"]), least, lb))
    L += ["", "## Does the box travel the way its face points?", "",
          "The least-heading column above assumes it does. The angle between the direction the box centre moved and its face normal: "
          "over every step (0.2 s) in which it moved at least 2 mm, unsigned, and over back-to-back 1 s windows in which it moved at "
          "least 1 cm, signed (+ = it moved to the left, counter-clockwise, of where the face pointed).", "",
          "| %s | steps | median (deg) | 75th percentile | 90th percentile | within 15 degrees | 1 s windows | signed median (25th to 75th) | "
          "unsigned median | 90th percentile | within 15 degrees |" % H, "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows:
        s = r["slip"]
        w = s["one_second"]
        if s["steps"] and w["windows"]:
            L.append("| %s | %d | %.1f | %.1f | %.1f | %d (%.0f%%) | %d | %.1f (%.1f to %.1f) | %.1f | %.1f | %d (%.0f%%) |" % (
                n, s["steps"], s["median_deg"], s["q75_deg"], s["q90_deg"], s["within_15_deg"], 100 * s["within_15_deg"] / s["steps"],
                w["windows"], w["median_signed_deg"], w["q25_signed_deg"], w["q75_signed_deg"], w["median_abs_deg"], w["q90_abs_deg"],
                w["within_15_deg"], 100 * w["within_15_deg"] / w["windows"]))
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")


# ── main ──────────────────────────────────────────────────────────────────────

def count_line(head: str, c: dict) -> str:
    return ("%s: %d replays, %d task successes | old label %d | aim overshoot %d (far %d) | arc overshoot %d | ends in the target "
            "with the heading past %d | aim category short %d, reached %d, overshoot %d" % (
                head, c["replays"], c["task_success"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"],
                c["past_in_target_at_end"], *[c["aim_category"][x] for x in CATS]))


def recount_teams(a, out: dict) -> None:
    """z1: one summary per team size N, from n<N>__<set>__all.json."""
    out.update(ns=a.ns, missing=[], definitions=out.pop("definitions"), n={}, episodes=[])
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
        print(count_line("N = %d (%s)" % (n, a.label), r["all"]))


def recount_f1(a, out: dict) -> None:
    """f1: one summary per policy group, from <label>__<set>__all.json (label `start` or `s<seed>@<step>`)."""
    folder = rp(a.pushlog_dir)
    files = {}                                              # label -> {set: path}
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        p = parse_name(fn)
        if p and p["mode"] == "all" and p["set"] in SETS and p["kind"] in ("start", "pick", "other"):
            files.setdefault(p["label"], {})[p["set"]] = os.path.join(folder, fn)
    picks = f1_picks(a.f1_run, a.f1_results)
    src = "the report's results.json (`%s`)" % a.f1_results if a.f1_results else "the run folder's `s<seed>/picks.json` files"
    out.update(kind="f1 policy groups", row_header="policy group", missing=[], definitions=out.pop("definitions"),
               picks_from="Which push-log label is which pick: from %s." % src, picks=picks, group_order=[], groups={}, episodes=[])
    for want in ["start"] + [p["label"] for p in picks]:
        for key in SETS:
            if key not in files.get(want, {}) and "%s %s" % (want, key) not in out["missing"]:
                out["missing"].append("%s %s" % (want, key))
    loaded = {}                                             # label -> {"pairs", "geo", "policy", "n"}
    for label, by_set in files.items():
        pairs, geo, policy, n = [], {}, None, None
        for key in SETS:
            if key not in by_set:
                continue
            doc = json.load(open(by_set[key]))
            policy, n = doc.get("policy"), doc.get("n", n)
            for e in doc["episodes"]:
                row, priv = episode_row(e, key)
                row["n"] = n if n is not None else row["n"]
                row["label"] = label
                pairs.append((row, priv))
            geo[key] = set_geometry(doc, [e["id"] for e in doc["episodes"]])
        loaded[label] = {"pairs": pairs, "geo": geo, "policy": policy, "n": n}
        out["episodes"] += [row for row, _ in pairs]
    for g in f1_groups([lb for lb, d in loaded.items() if d["pairs"]], picks):
        parts = [loaded[lb] for lb in g["labels"]]
        n = parts[0]["n"] if parts[0]["n"] is not None else parts[0]["pairs"][0][0]["n"]
        r = summarise(n, [p for part in parts for p in part["pairs"]])
        r.update({k: g[k] for k in ("labels", "arm", "seeds", "budget", "steps", "pooled")})
        r["policy"] = [part["policy"] for part in parts] if g["pooled"] else parts[0]["policy"]
        r["set_geometry"] = parts[0]["geo"]                 # the seeds replay the same starts
        out["group_order"].append(g["name"])
        out["groups"][g["name"]] = r
        print(count_line("%s (%s)" % (g["name"], a.label), r["all"]))
    if not out["groups"]:
        print("no f1 push log (start__<set>__all.json, s<seed>@<step>__<set>__all.json) in %s" % a.pushlog_dir)
    if a.f1_results:
        chk = check_against_f1_results(out, a.f1_results)
        out["check_against_results_json"] = chk
        print("old label's stand-still sums against %s: %d groups compared, %s" % (
            a.f1_results, chk["compared"], "all equal" if not chk["differences"] else "%d DIFFERENCES" % len(chk["differences"])))
        for d in chk["differences"]:
            print("  DIFFERENT: " + d)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pushlog-dir", default=None, help="default: %s, or <f1 run>/pushlog with --f1-run" % DEFAULT_PUSHLOG)
    ap.add_argument("--ns", type=int, nargs="*", default=[1, 2, 3, 4, 5])
    ap.add_argument("--label", default=None, help="text put in the output, for example the box design (default: old box design, "
                                                  "or with --f1-run the run folder)")
    ap.add_argument("--out", default=None, help="the JSON file; the Markdown table is written beside it (default: z1's results "
                                                "folder, or f1's with --f1-run)")
    ap.add_argument("--f1-run", default=None, help="an f1 run folder (runs/stage3-scaling/f1): recount per policy group, not per N")
    ap.add_argument("--f1-results", default=None, help="with --f1-run: the report's results.json, for which label is which pick "
                                                       "(default: <f1 run>/s<seed>/picks.json) and for the check of the old label's rows")
    a = ap.parse_args()
    f1 = a.f1_run is not None
    if a.f1_results and not f1:
        ap.error("--f1-results needs --f1-run")
    if a.pushlog_dir is None:
        a.pushlog_dir = os.path.join(a.f1_run, "pushlog") if f1 else DEFAULT_PUSHLOG
    if a.label is None:
        a.label = "f1 big-turn replays (%s)" % a.f1_run if f1 else "old box design"
    if a.out is None:
        a.out = F1_OUT if f1 else DEFAULT_OUT
    out = {"label": a.label, "pushlog_dir": a.pushlog_dir, "created": time.strftime("%Y-%m-%d"),
           "definitions": {"tolerance_deg": O.TOL, "approach_ends_within_m": O.AIM_MIN_DIST, "approach_ends_within_m_far": O.AIM_FAR_DIST,
                           "in_target_overlap": O.IN_TARGET_OVERLAP, "stand_still": "forward command under %.2f and turn command 0" % STILL_VX,
                           "module": "copush/overshoot.py"}}
    (recount_f1 if f1 else recount_teams)(a, out)
    os.makedirs(os.path.dirname(rp(a.out)), exist_ok=True)
    with open(rp(a.out), "w") as f:
        json.dump(out, f, indent=1)
    md = os.path.splitext(rp(a.out))[0] + ".md"
    write_md(md, out)
    print("wrote %s and %s" % (a.out, os.path.relpath(md, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
