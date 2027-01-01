#!/usr/bin/env python3
"""box_tip_probe: replay a few Stage 3 episodes and log, every 0.02 s, what the box and the ducks do, to find out why an
episode ends with `box_tipped`. A diagnosis tool: nothing is trained and no config, set or result file is written.

    /usr/bin/python3 scripts/rl/box_tip_probe.py pick --n 3 --set clean        # which starts (no simulator needed)
    scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 12 47 --gif --stills > runs/tip.log 2>&1
    scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --controller scripted_toward
    scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --controller openloop --vx 0.2
    scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --mass 1.20     # the simulator BUILT at 1.20 kg
    scripts/rl.sh scripts/rl/box_tip_probe.py model                              # box size, mass, inertia, contact settings per N
    /usr/bin/python3 scripts/rl/box_tip_probe.py report                          # every table of the findings, as Markdown

Words. A duck is a simulated MicroDuck robot; N is the number of ducks on the box. An env step is one controller action
(0.2 s); it is made of 10 control steps of 0.02 s, and this script logs one row per control step. Tilt is the angle
between the box's own up direction and the world's, the number `copush.sim` reports and `copush.rewards` compares with
`reward.box_tilt_deg` (30 degrees) at the end of every env step.

Which starts (`pick`, the rule fixed before any replay): on one set, the first starts by id whose z1 ending is
`box_tipped` and the first by id that are task successes, read from the z1 rerun's per-episode file.

Controllers (`--controller`):
    policy            the Stage 2 no-partner student, n1 seed 1 (the z1 policy), each duck on its own view
    scripted_toward   copush.scripted_push, steer "toward" (all ducks at full speed, the same turn command)
    scripted_cart     the same with steer "cart"
    openloop          every duck at `--vx` m/s forward, no turn, no stopping
`--hold a` (or b, c, ...) forces that duck to stand still, as the held-still test does.

`--mass` builds the simulator at that box mass (the mass goes into the config the simulator is compiled from; it is
never set at reset, see the mass-setting note in experiments/stage3-scaling/box-design/FINDINGS.md). The built mass is
read back from the compiled model and recorded.

Per control step the log holds: the box's height, tilt, and its lean split in two (forward = about the long axis, the
top moving in the push direction, away from the ducks; left = about the short axis, the top moving toward duck A's
end), its speed and turn rate, how many contacts it has with the floor and the floor's upward force; per duck the
command, the low-level policy, its own tilt, trunk height and whether it is down, the mean size of its contact force on
the box over the control step, and from the contacts at the end of the control step: the upward (lift) and forward
parts of its force on the box, its rolling moment about the box's long axis, the height of its lowest contact point,
which face of the box it touches and with which body part.

Output: one JSON per episode under runs/stage3-scaling/box-tip/<tag>/<batch>/ (a rerun skips finished episodes), with
`--gif` a GIF of the episode (as scripts/rl/run_z1_zeroshot.py's clip) and with `--stills` PNG frames around the tip.
One simulator per worker process; `--workers` above 1 is for a Linux pod.

`report` needs no simulator. It prints, and writes to runs/stage3-scaling/box-tip/<tag>/report.md: the `box_tipped`
counts of the two z1 runs (by N, set, turn needed and step, the same starts on the old and new boxes, the held-still
runs), one row per replay, the contacts and forces by how far the box is tilted, the commands of the controllers over
the same steps, and what the pod's own per-step push logs show before a tip.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]

RUN = "runs/stage3-scaling/box-tip"
Z1_EPISODES = "experiments/stage3-scaling/decentralized/z1-zeroshot-constant-load/results/episodes.json"
Z1_RESULTS = "experiments/stage3-scaling/decentralized/z1-zeroshot-constant-load/results/results.json"
Z1_OLD_EPISODES = "experiments/stage3-scaling/decentralized/z1-zeroshot/results/episodes.json"      # the earlier, heavier boxes
Z1_PUSHLOG = "runs/stage3-scaling/z1-constant-load/pushlog/n{n}__{key}__all.json"                   # from the pod, git-ignored
TILT_BANDS = ((0, 3), (3, 8), (8, 15), (15, 25), (25, 90))      # degrees, for the "by tilt" table
LOW_CONTACT_M = 0.006                     # a duck contact this close above the lifted rear bottom edge, or below it, is "low"
BOX_WIDTH_M = 0.10                        # every Stage 3 box (the rear edge is BOX_WIDTH_M x sin(tilt) above the floor)
SETS = {"checks": "experiments/test_sets/stage3_n{n}_checks.json",
        "clean": "experiments/test_sets/stage3_n{n}_clean_200.json",
        "L2": "experiments/test_sets/stage3_n{n}_L2_200.json"}
CONTROLLERS = ("policy", "scripted_toward", "scripted_cart", "openloop")
PICK_TIPPED, PICK_SUCCESS = 4, 2          # the rule: this many tipped starts and task successes, first by id
TILT_LIMIT_DEG = 30.0                     # reward.box_tilt_deg (read from the env at run time; this is the default)
TILT_MARKS = (5.0, 15.0, 25.0)            # stills are taken when the tilt first passes these
STILL_VX = 0.02                           # env.stand_still.vx_threshold: a command below it is the stand-still action
FACE_TOL_M = 0.004                        # a contact point this close to a face of the box counts as on that face
GRAVITY = 9.81
_W: dict = {}


def rp(p: str) -> str:
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def read_json(p: str):
    p = rp(p)
    return json.load(open(p)) if os.path.exists(p) else None


def write_json(p: str, doc, indent=None) -> None:
    os.makedirs(os.path.dirname(rp(p)), exist_ok=True)
    with open(rp(p), "w") as f:
        json.dump(doc, f, indent=indent)


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


# ── pure helpers (no simulator; tests/test_box_tip_probe.py) ─────────────────

def up_axis(quat) -> tuple:
    """The box's own up direction in the world, from its orientation (w, x, y, z): the third column of the rotation."""
    w, x, y, z = (float(v) for v in quat)
    return (2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y))


def tilt_deg(quat) -> float:
    """Angle between the box's up direction and the world's, degrees: the same number as copush.sim's box tilt_deg."""
    return math.degrees(math.acos(max(-1.0, min(1.0, up_axis(quat)[2]))))


def push_axes(box_xy, box_yaw: float, duck_xys) -> tuple:
    """(face, left): the horizontal push direction (the long-face normal pointing away from the ducks) and the unit
    vector along the box's long axis to its left (duck A's end at an in-contact start). As copush.pushlog.push_frame."""
    nx, ny = -math.sin(box_yaw), math.cos(box_yaw)
    s = sum((box_xy[0] - x) * nx + (box_xy[1] - y) * ny for x, y in duck_xys)
    side = 1.0 if s >= 0 else -1.0
    face = (side * nx, side * ny)
    return face, (-face[1], face[0])


def lean_deg(up, face, left) -> tuple:
    """The tilt split in two, degrees: (forward, left). forward > 0: the top of the box leans in the push direction,
    away from the ducks (a roll about the long axis that lifts the ducks' bottom edge). left > 0: the top leans toward
    the left end (a rotation about the short axis that lifts the right end)."""
    f = up[0] * face[0] + up[1] * face[1]
    s = up[0] * left[0] + up[1] * left[1]
    return (math.degrees(math.asin(max(-1.0, min(1.0, f)))), math.degrees(math.asin(max(-1.0, min(1.0, s)))))


def tip_label(forward: float, left: float) -> str:
    """Which way the box is tipping, in words, from its two lean angles."""
    if abs(forward) >= abs(left):
        return ("about the long axis, top away from the ducks (the ducks' edge lifts)" if forward > 0 else
                "about the long axis, top toward the ducks (the far edge lifts)")
    return ("about the short axis, right end up" if left > 0 else "about the short axis, left end up")


def contact_face(local, half, push_sign: float, tol: float = FACE_TOL_M) -> str:
    """The face (or faces, at an edge) of the box a contact point lies on. `local` is the point in the box's own frame
    (x along its length, y across, z up), `half` its half sizes, push_sign +1 when the push direction is the box's +y.
    Names: back = the long face the ducks stand at, front = the opposite one, bottom, top, end."""
    hx, hy, hz = half
    x, y, z = local
    out = []
    if -push_sign * y >= hy - tol:
        out.append("back")
    if push_sign * y >= hy - tol:
        out.append("front")
    if z <= -hz + tol:
        out.append("bottom")
    if z >= hz - tol:
        out.append("top")
    if abs(x) >= hx - tol:
        out.append("end")
    return "+".join(out) if out else "inside"


def first_over(values, threshold: float):
    """Index of the first value above the threshold, None if there is none."""
    for i, v in enumerate(values):
        if v > threshold:
            return i
    return None


def pick_ids(episodes: list, n: int, key: str, n_tipped: int = PICK_TIPPED, n_success: int = PICK_SUCCESS) -> dict:
    """The rule: among z1's episodes of one N and one set, the first n_tipped start ids (lowest id first) that ended
    `box_tipped` and the first n_success that are task successes."""
    eps = sorted((e for e in episodes if e["n"] == n and e["set"] == key), key=lambda e: e["id"])
    return {"tipped": [e["id"] for e in eps if e["reason"] == "box_tipped"][:n_tipped],
            "success": [e["id"] for e in eps if e["task"]][:n_success]}


def static_tip(width: float, height: float, mass: float, tilt_deg_: float = TILT_LIMIT_DEG) -> dict:
    """Statics of a uniform box rolling about one of its long bottom edges (its length does not enter): the tilt at
    which it would fall over by itself, how far its centre rises to reach tilt_deg_ and the work that takes, the moment
    needed to start lifting it off the floor, and the upward force at the opposite bottom edge that gives that moment."""
    a = math.radians(tilt_deg_)
    rise = (width / 2) * math.sin(a) + (height / 2) * math.cos(a) - height / 2
    return {"falls_over_alone_at_deg": math.degrees(math.atan2(width, height)),
            "centre_rise_m": rise, "work_j": mass * GRAVITY * rise,
            "moment_to_start_nm": mass * GRAVITY * width / 2, "lift_at_far_edge_n": mass * GRAVITY / 2}


def still_times(tilts: list, dt: float, marks=TILT_MARKS) -> list:
    """Times (s, from the episode start) of the still frames, a fixed rule. When the tilt passes the first mark: 1 s
    before that, each mark's first crossing, and the last control step. Otherwise: a quarter, half and three quarters of
    the way through, and the last control step. `tilts` holds one value per control step; row i is at (i + 1) x dt."""
    t_of = lambda i: round((i + 1) * dt, 4)             # noqa: E731
    last = len(tilts) - 1
    first = first_over(tilts, marks[0])
    if first is None:
        idx = [last // 4, last // 2, 3 * last // 4, last]
    else:
        idx = [max(0, first - int(round(1.0 / dt)))] + [i for i in (first_over(tilts, m) for m in marks) if i is not None] + [last]
    out = []
    for i in idx:
        if t_of(i) not in out:
            out.append(t_of(i))
    return out


def command_stats(steps: list, ducks: list, upto: int = None) -> dict:
    """What the controller asked for over the env steps 1..upto (all of them by default): per duck the mean forward
    command (m/s, after the stand-still rule), the mean size of the turn command (rad/s), the share of steps that are
    the stand-still action, and how often it changed between standing still and pushing."""
    rows = [s for s in steps if upto is None or s["step"] <= upto]
    out = {}
    for d in ducks:
        c = [s["ducks"][d] for s in rows]
        n = max(1, len(c))
        still = [bool(x["still"]) for x in c]
        out[d] = {"steps": len(c), "vx_mean": sum(x["vx"] for x in c) / n, "vyaw_abs_mean": sum(abs(x["vyaw"]) for x in c) / n,
                  "still_share": sum(still) / n, "still_switches": sum(a != b for a, b in zip(still, still[1:]))}
    return out


def summarize(rec: dict) -> dict:
    """The few numbers of one replay that the tables use, from its per-step log."""
    rows, ducks = rec["ctrl"], rec["ducks"]
    tilts = [r["box"]["tilt"] for r in rows]
    dt = rec["control_dt"]
    cross = {f"t_tilt_over_{int(m)}": (None if first_over(tilts, m) is None else round((first_over(tilts, m) + 1) * dt, 2))
             for m in (*TILT_MARKS, rec["tilt_limit_deg"])}
    i5 = first_over(tilts, TILT_MARKS[0])
    last = rows[-1]["box"]
    under = {d: sum(1 for r in rows if "bottom" in (r["ducks"][d].get("face") or "")) for d in ducks}
    lift = {d: max((r["ducks"][d].get("lift") or 0.0) for r in rows) for d in ducks}
    nofloor = sum(1 for r in rows if r["box"]["floor_contacts"] == 0)
    at5 = None
    if i5 is not None:
        r = rows[i5]
        at5 = {"t": round((i5 + 1) * dt, 2), "lean_forward": r["box"]["lean_fwd"], "lean_left": r["box"]["lean_left"],
               "floor_contacts": r["box"]["floor_contacts"], "box_z": r["box"]["z"],
               "ducks": {d: {k: r["ducks"][d].get(k) for k in ("policy", "vx", "vyaw", "force", "lift", "fwd", "roll", "zmin", "face", "part", "tilt")}
                         for d in ducks}}
    return {"reason": rec["reason"], "steps": rec["steps"], "tilt_max": round(max(tilts), 2), "tilt_end": last["tilt"],
            "lean_forward_end": last["lean_fwd"], "lean_left_end": last["lean_left"],
            "direction_end": tip_label(last["lean_fwd"], last["lean_left"]) if last["tilt"] > TILT_MARKS[0] else "not tilted",
            "box_z_end": last["z"], "box_z_max": round(max(r["box"]["z"] for r in rows), 4), **cross,
            "ctrl_steps_duck_under_box": under, "lift_max_n": {d: round(v, 2) for d, v in lift.items()},
            "ctrl_steps_box_off_floor": nofloor, "ctrl_steps": len(rows),
            "duck_tilt_max": {d: round(max(r["ducks"][d]["tilt"] for r in rows), 1) for d in ducks},
            "fell": rec["fell"], "box_speed_mean_m_s": round(sum(r["box"]["speed"] for r in rows) / len(rows), 4),
            "commands": command_stats(rec["env_steps"], ducks), "at_first_5_deg": at5}


def camera_views(face, left) -> dict:
    """{name: (azimuth, elevation, distance)} of the three close cameras, from the push direction and the box's left.
    side: from the right end looking along the box, ducks on the left of the picture pushing to the right (the view
    that shows the box rolling forward); rear: from behind and to the right of the ducks; front: from ahead of the box,
    low, looking back at the ducks. Degrees and metres, for a free camera looking at the box."""
    az_face, az_left = math.degrees(math.atan2(face[1], face[0])), math.degrees(math.atan2(left[1], left[0]))
    return {"side": (az_left, -8.0, 0.75), "rear": (az_face + 35.0, -25.0, 0.95), "front": (az_face + 180.0 - 25.0, -12.0, 0.85)}


def batch_name(n: int, key: str, controller: str, mass, hold: str, vx: float) -> str:
    c = controller + (f"{vx:.2f}" if controller == "openloop" else "")
    return f"n{n}__{key}__{c}__{'all' if not hold else 'hold_' + hold}__{'config' if mass is None else format(mass, '.2f') + 'kg'}"


# ── tables for the report (pure; they read records, never the simulator) ─────

CONFIG_MASS_KG = {1: 0.45, 2: 0.60, 3: 0.90, 4: 1.20, 5: 1.50}      # the box mass in each N config (constant load from N = 3)
TURN_BIN_NAMES = ("below -15", "-15 to +15", "+15 to +45", "above +45")


def turn_bin(turn: float) -> str:
    """The turn-needed bin of a start, as copush.angles.turn_bin (the edges belong to the inner bin)."""
    return TURN_BIN_NAMES[0] if turn < -15 else TURN_BIN_NAMES[1] if turn <= 15 else TURN_BIN_NAMES[2] if turn <= 45 else TURN_BIN_NAMES[3]


def quantiles(xs: list) -> dict:
    """min, p10, p25, median, p75, p90 and max of a list, each an element of it (the value at that share of the sorted list)."""
    s = sorted(xs)
    at = lambda q: s[min(len(s) - 1, int(q * len(s)))]                   # noqa: E731
    return {"n": len(s), "min": s[0], "p10": at(0.10), "p25": at(0.25), "median": at(0.50), "p75": at(0.75), "p90": at(0.90), "max": s[-1]}


def paired_tips(new: list, old: list) -> dict:
    """The starts two runs share (by id): how many ended box_tipped in both, in one only, in neither."""
    a, b = {e["id"]: e["reason"] == "box_tipped" for e in new}, {e["id"]: e["reason"] == "box_tipped" for e in old}
    ids = sorted(set(a) & set(b))
    return {"common": len(ids), "both": sum(a[i] and b[i] for i in ids), "new_only": sum(a[i] and not b[i] for i in ids),
            "old_only": sum(b[i] and not a[i] for i in ids), "neither": sum(not a[i] and not b[i] for i in ids)}


def low_contact(zmin, tilt: float, width: float = BOX_WIDTH_M) -> bool:
    """A duck's lowest contact point is at or under the box's lifted rear bottom edge (only asked once the box is tilted
    more than 3 degrees: on a flat box every low kick at the back face would count)."""
    return zmin is not None and tilt > 3.0 and zmin < width * math.sin(math.radians(tilt)) + LOW_CONTACT_M


def band_stats(rows: list, ducks: list, bands=TILT_BANDS) -> list:
    """Control-step rows grouped by the box's tilt: per band the mean number of ducks touching, of ducks with a low
    contact, the summed forward and upward force of the ducks on the box, and the box's speed."""
    out = []
    for lo, hi in bands:
        sel = [r for r in rows if lo <= r["box"]["tilt"] < hi]
        n = max(1, len(sel))
        out.append({"band": (lo, hi), "steps": len(sel),
                    "touching": sum(sum(1 for d in ducks if r["ducks"][d].get("n")) for r in sel) / n,
                    "low": sum(sum(1 for d in ducks if low_contact(r["ducks"][d].get("zmin"), r["box"]["tilt"])) for r in sel) / n,
                    "forward_n": sum(sum(r["ducks"][d].get("fwd") or 0.0 for d in ducks) for r in sel) / n,
                    "up_n": sum(sum(r["ducks"][d].get("lift") or 0.0 for d in ducks) for r in sel) / n,
                    "box_speed_m_s": sum(r["box"]["speed"] for r in sel) / n})
    return out


def replay_extras(rec: dict) -> dict:
    """More numbers of one replay: the share of the time the box is tilted, its mean speed per env step, how close two
    neighbouring ducks come along the box, and which body part makes each duck's strongest contact."""
    rows, ducks = rec["ctrl"], rec["ducks"]
    n = len(rows)
    parts = {}
    for r in rows:
        for d in ducks:
            k = r["ducks"][d].get("part") or "none"
            parts[k] = parts.get(k, 0) + 1
    gaps = [abs(r["ducks"][a]["along"] - r["ducks"][b]["along"]) for r in rows for a, b in zip(ducks, ducks[1:])]
    return {"tilt_over_5_share": sum(r["box"]["tilt"] > 5 for r in rows) / n, "tilt_over_15_share": sum(r["box"]["tilt"] > 15 for r in rows) / n,
            "box_mm_per_step": 1000 * rec["env_dt"] * sum(r["box"]["speed"] for r in rows) / n,
            "closest_neighbours_m": min(gaps) if gaps else float("nan"),
            "part_share": {k: v / (n * len(ducks)) for k, v in parts.items()}}


def replay_digest(rec: dict) -> dict:
    """One replay without its per-step rows and picture paths: small enough to keep next to the findings."""
    out = {k: v for k, v in rec.items() if k not in ("ctrl", "env_steps")}
    out["summary"] = {k: v for k, v in rec["summary"].items() if k != "stills"}
    out["extras"] = replay_extras(rec)
    return out


def pushlog_signature(eps: list, first: int = 30, window: int = 10) -> dict:
    """From push-log replays (copush.pushlog records): for the episodes that ended box_tipped and for all of them, each
    duck's mean forward command and stand-still share over the first steps and the box's speed then; for the tipped
    ones also the box's speed over the last steps before the tip, in how many it is slower than at the start, and the
    distance along the box between the two end ducks at the first and the last step."""
    ducks = list(eps[0]["push_log"][0]["ducks"])
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")          # noqa: E731

    def speeds(pl, lo, hi):
        return [math.hypot(pl[i]["box_x"] - pl[i - 1]["box_x"], pl[i]["box_y"] - pl[i - 1]["box_y"]) for i in range(max(1, lo), min(hi, len(pl)))]

    def part(sel):
        rows = [r for e in sel for r in e["push_log"][:first]]
        out = {"episodes": len(sel), "vx": [mean([r["ducks"][d]["vx"] for r in rows]) for d in ducks],
               "still": [mean([float(r["ducks"][d]["vx"] < STILL_VX and r["ducks"][d]["vyaw"] == 0.0) for r in rows]) for d in ducks],
               "speed_first": mean([v for e in sel for v in speeds(e["push_log"], 1, window + 1)])}
        early = [mean(speeds(e["push_log"], 1, window + 1)) for e in sel]
        late = [mean(speeds(e["push_log"], len(e["push_log"]) - window, len(e["push_log"]))) for e in sel]
        span = lambda r: abs(r["ducks"][ducks[0]]["pos"] - r["ducks"][ducks[-1]]["pos"])      # noqa: E731
        out.update(speed_last=mean(late), slower=sum(b < a for a, b in zip(early, late)),
                   span_first=mean([span(e["push_log"][0]) for e in sel]), span_last=mean([span(e["push_log"][-1]) for e in sel]))
        return out
    return {"tipped": part([e for e in eps if e["reason"] == "box_tipped"]), "all": part(eps)}


def z1_lines(new: list, old: list, res: dict) -> list:
    """The box_tipped tables of the two z1 runs: `new` the rerun on the constant-load boxes, `old` the first run."""
    tip = lambda eps: sum(e["reason"] == "box_tipped" for e in eps)      # noqa: E731
    sel = lambda eps, n, keys: [e for e in eps if e["n"] == n and e["set"] in keys]      # noqa: E731
    T = ("clean", "L2")
    L = ["### Episodes that ended `box_tipped`, per N and set (200 starts per set)", "",
         "| N | new box: mass | checks | clean | L2 | clean and L2 | old box: clean | L2 | clean and L2 |", "|---|---|---|---|---|---|---|---|---|"]
    for n in range(1, 6):
        c = [f"{tip(sel(new, n, (k,)))}/{len(sel(new, n, (k,)))}" for k in ("checks", "clean", "L2")]
        o = [f"{tip(sel(old, n, (k,)))}/{len(sel(old, n, (k,)))}" for k in T]
        L.append(f"| {n} | {CONFIG_MASS_KG[n]:.2f} kg | {' | '.join(c)} | {tip(sel(new, n, T))}/{len(sel(new, n, T))} | {' | '.join(o)} | "
                 f"{tip(sel(old, n, T))}/{len(sel(old, n, T))} |")
    L += ["", "### By turn needed (`box_tipped` of episodes in the bin)", "", "| N | box | set | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|---|---|"]
    for n in (3, 4, 5):
        for label, eps, keysets in (("new", new, ((("clean",), "clean"), (("L2",), "L2"), (T, "clean and L2"))), ("old", old, ((T, "clean and L2"),))):
            for keys, kname in keysets:
                cells = []
                for b in TURN_BIN_NAMES:
                    g = [e for e in sel(eps, n, keys) if turn_bin(e["turn"]) == b]
                    cells.append(f"{tip(g)}/{len(g)} ({100 * tip(g) / max(1, len(g)):.0f}%)")
                L.append(f"| {n} | {label} | {kname} | " + " | ".join(cells) + " |")
    L += ["", "### The env step at which the episode ended `box_tipped` (clean and L2 pooled)", "",
          "| N | box | tipped | earliest | 10% by | 25% by | median | 75% by | 90% by | latest | step limit |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in (3, 4, 5):
        for label, eps in (("new", new), ("old", old)):
            st = [e["steps"] for e in sel(eps, n, T) if e["reason"] == "box_tipped"]
            if st:
                q = quantiles(st)
                lim = max(e["steps"] for e in sel(eps, n, T))
                L.append(f"| {n} | {label} | {q['n']} | {q['min']} | {q['p10']} | {q['p25']} | {q['median']} | {q['p75']} | {q['p90']} | {q['max']} | {lim} |")
    L += ["", "### The same starts on the old and the new box (starts both runs hold, by id)", "",
          "| N | set | shared starts | tipped on both | on the new box only | on the old box only | on neither |", "|---|---|---|---|---|---|---|"]
    for n in (3, 4, 5):
        for k in ("checks", "clean", "L2"):
            p = paired_tips(sel(new, n, (k,)), sel(old, n, (k,)))
            L.append(f"| {n} | {k} | {p['common']} | {p['both']} | {p['new_only']} | {p['old_only']} | {p['neither']} |")
    if res:
        L += ["", "### One duck held still (new boxes, check set, 200 starts each): task success, `box_tipped`, falls", "",
              "| N | all ducks active | " + " | ".join(f"duck {d.upper()} held" for d in "abcde") + " |", "|---|---|---|---|---|---|---|"]
        for n in range(2, 6):
            r = res["n"][str(n)]
            a = r["sets"]["checks"]["all"]
            cell = lambda s: f"{s['task']['k']} / {s['reasons'].get('box_tipped', 0)} / {s['falls']['k']}"      # noqa: E731
            L.append(f"| {n} | {cell(a)} | " + " | ".join(cell(r["held_still_checks"][d]) if d in r["held_still_checks"] else "" for d in "abcde") + " |")
    return L


# ── the simulator side (one worker, one simulator) ───────────────────────────

def _init(cfg: dict) -> None:
    import torch
    torch.set_num_threads(1)
    os.chdir(ROOT)
    _W.clear()
    _W.update(cfg, env=None, act=None, doc=read_json(SETS[cfg["key"]].format(n=cfg["n"])))
    from multiprocessing.util import Finalize
    Finalize(None, _close, exitpriority=10)


def _close() -> None:
    env = _W.get("env")
    if env is not None:
        env.close()
        _W["env"] = None


def _env():
    """This worker's one simulator, built at the run's box mass, with the run's controller on it."""
    if _W["env"] is None:
        import scaling_setup as S
        from copush.env import CoPushEnv, cmd_to_action
        c = _W["controller"]
        extra = {"obs": {"history_steps": 4}} if c == "policy" else None       # the student stacks 4 views; physics unchanged
        cfg = S.n_cfg(_W["n"], mass=_W["mass"], noise=S.L2_NOISE if _W["key"] == "L2" else S.CLEAN_NOISE, extra=extra)
        env = _W["env"] = CoPushEnv(cfg, split="eval")
        if c == "policy":
            from stable_baselines3 import PPO
            from copush.decentral import decentral_action
            model = PPO.load(S.rp(S.STUDENT), device="cpu")
            _W["act"] = lambda obs: decentral_action(model, env.state, False)
        elif c in ("scripted_toward", "scripted_cart"):
            from copush.scripted_push import ScriptedPush
            _W["act"] = ScriptedPush(env, steer=c.split("_")[1])
        else:
            a = cmd_to_action(*([float(_W["vx"]), 0.0] * env.n_ducks))
            _W["act"] = lambda obs: a
    return _W["env"]


def _box_contacts(sim, face, left) -> dict:
    """The box's contacts right now (the end of a control step), summed per duck and for the floor. Per duck also
    `points`: one (height above the floor in m, normal force in N, body part) per contact, for scripts/rl/tip_eval.py."""
    import mujoco
    import numpy as np
    m, d = sim.m, sim.d
    pos, R = d.xpos[sim.box_body], d.xmat[sim.box_body].reshape(3, 3)
    ybody = R[:, 1]
    push_sign = 1.0 if ybody[0] * face[0] + ybody[1] * face[1] >= 0 else -1.0
    left3, face3 = np.array([left[0], left[1], 0.0]), np.array([face[0], face[1], 0.0])
    out = {"floor": {"n": 0, "up": 0.0}}
    f6 = np.zeros(6)
    for ci in range(d.ncon):
        g1, g2 = int(d.contact.geom[ci][0]), int(d.contact.geom[ci][1])
        if sim.box_geom not in (g1, g2):
            continue
        other = g2 if g1 == sim.box_geom else g1
        mujoco.mj_contactForce(m, d, ci, f6)
        f = d.contact.frame[ci].reshape(3, 3).T @ f6[:3]                 # the force geom1 puts on geom2, world frame
        f = f if g2 == sim.box_geom else -f                               # ... on the box
        owner = sim.geom_owner.get(other)
        if owner is None:
            out["floor"]["n"] += 1
            out["floor"]["up"] += float(f[2])
            continue
        duck, part = owner
        p = d.contact.pos[ci]
        r = p - pos
        c = out.setdefault(duck, {"n": 0, "lift": 0.0, "fwd": 0.0, "roll": 0.0, "zmin": None, "best": -1.0, "face": None, "part": None,
                                  "points": []})
        c["n"] += 1
        c["points"].append((float(p[2]), float(f6[0]), part))
        c["lift"] += float(f[2])
        c["fwd"] += float(f @ face3)
        c["roll"] += float(np.cross(r, f) @ left3)                       # + = rolls the top away from the ducks
        c["zmin"] = float(p[2]) if c["zmin"] is None else min(c["zmin"], float(p[2]))
        mag = float(np.linalg.norm(f))
        if mag > c["best"]:                                              # the face and body part of the strongest contact
            c["best"], c["face"], c["part"] = mag, contact_face(R.T @ r, sim.box_half, push_sign), part
    return out


def _ctrl_row(env, st: dict, step: int) -> dict:
    sim = env.sim
    d = sim.d
    qb, vb = sim._box
    quat = d.qpos[qb + 3:qb + 7]
    face, left = push_axes(st["box"]["position"], st["box"]["yaw"], [st[k]["position"] for k in env.ducks])
    fwd, lft = lean_deg(up_axis(quat), face, left)
    con = _box_contacts(sim, face, left)
    vx, vy = st["box"]["velocity"]
    row = {"t": round(st["t"], 3), "step": step,
           "box": {"z": round(st["box"]["z"], 4), "tilt": round(st["box"]["tilt_deg"], 2), "lean_fwd": round(fwd, 2), "lean_left": round(lft, 2),
                   "speed": round(math.hypot(vx, vy), 4), "vz": round(float(d.qvel[vb + 2]), 4),
                   "yaw_rate_dps": round(math.degrees(st["box"]["yaw_rate"]), 2),
                   "x": round(st["box"]["position"][0], 4), "y": round(st["box"]["position"][1], 4), "yaw": round(math.degrees(st["box"]["yaw"]), 2),
                   "floor_contacts": con["floor"]["n"], "floor_up": round(con["floor"]["up"], 2)},
           "ducks": {}}
    bx, by = st["box"]["position"]
    for k in env.ducks:
        s, c = st[k], con.get(k)
        x, y = s["position"]
        r = {"vx": round(float(s["cmd"][0]), 3), "vyaw": round(float(s["cmd"][2]), 3), "policy": s["policy"], "tilt": round(s["tilt_deg"], 1),
             "z": round(s["trunk_z"], 4), "down": bool(s["down"]), "force": round(st["contact"][k]["force"], 3),
             "along": round((x - bx) * left[0] + (y - by) * left[1], 4), "behind": round((bx - x) * face[0] + (by - y) * face[1], 4),
             "heading_off": round(math.degrees(math.atan2(math.sin(s["yaw"] - math.atan2(face[1], face[0])),
                                                           math.cos(s["yaw"] - math.atan2(face[1], face[0])))), 1)}
        if c:
            r.update(n=c["n"], lift=round(c["lift"], 3), fwd=round(c["fwd"], 3), roll=round(c["roll"], 4), zmin=round(c["zmin"], 4),
                     face=c["face"], part=c["part"])
        row["ducks"][k] = r
    return row


def _stills(env, qpos: list, times: list, base: str, dt: float) -> list:
    """PNG frames at the given times from three close cameras, re-rendered from the stored joint positions after the
    episode has ended (a scratch copy of the simulator's data; the episode is not touched)."""
    import mujoco
    import numpy as np
    from PIL import Image
    m = env.sim.m
    d2 = mujoco.MjData(m)
    ren = mujoco.Renderer(m, height=360, width=640)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    qb, _ = env.sim._box
    out = []
    os.makedirs(os.path.dirname(base), exist_ok=True)
    try:
        for t in times:
            i = max(0, min(len(qpos) - 1, int(round(t / dt)) - 1))
            d2.qpos[:] = qpos[i]
            mujoco.mj_forward(m, d2)
            bx, by, bz = (float(v) for v in d2.qpos[qb:qb + 3])
            q = d2.qpos[qb + 3:qb + 7]
            yaw = math.atan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] ** 2 + q[3] ** 2))
            ducks = [(float(d2.qpos[env.sim._free[k][0]]), float(d2.qpos[env.sim._free[k][0] + 1])) for k in env.ducks]
            face, left = push_axes((bx, by), yaw, ducks)
            for name, (az, el, dist) in camera_views(face, left).items():
                cam.lookat[:] = [bx, by, 0.05]
                cam.azimuth, cam.elevation, cam.distance = az, el, dist
                ren.update_scene(d2, cam)
                path = f"{base}_t{t:06.2f}_{name}.png"
                Image.fromarray(np.asarray(ren.render())).save(path)
                out.append(os.path.relpath(path, ROOT))
    finally:
        ren.close()
    return out


def _episode(job) -> dict:
    """One episode: the per-step log as JSON (cached), and the GIF and stills when asked. Returns the short summary."""
    import resource
    import subprocess
    import numpy as np
    import scaling_setup as S
    from copush.env import action_to_cmd
    from copush.sim import CONTROL_DT
    k, out_dir = job
    start = _W["doc"]["starts"][k]
    path = os.path.join(out_dir, f"id{start['id']:03d}.json")
    got = read_json(path)
    if got:
        return dict(got["summary"], id=start["id"], k=k, cached=True, file=path)
    env = _env()
    sim = env.sim
    seed = _W["doc"]["episode_seed0"] + start["id"]
    built = float(sim.m.body_mass[sim.box_body])
    want = float(env.box0["mass"])
    if abs(built - want) > 1e-9:
        raise SystemExit(f"the simulator's box is {built} kg but the config says {want} kg")
    rec_v, base = None, rp(os.path.join(out_dir, f"id{start['id']:03d}"))
    os.makedirs(rp(out_dir), exist_ok=True)
    if _W["gif"] or _W["stills"]:
        q = sim.m.vis
        q.quality.shadowsize, q.quality.offsamples, q.global_.offwidth, q.global_.offheight = 512, 0, 640, 360
    if _W["gif"]:
        from copush.video import VideoRecorder
        rec_v = VideoRecorder(sim.m, base + ".mp4", fps=5, width=480, height=270)
    every = max(1, round(0.4 / CONTROL_DT))
    ctrl, qpos, count, cur = [], [], [0], [0]
    text = f"{_W['controller']} on {env.n_ducks} ducks, start {start['id']}, box {built:.2f} kg"

    def hook(st, _):
        ctrl.append(_ctrl_row(env, st, cur[0]))
        if _W["stills"]:
            qpos.append(sim.d.qpos.copy())
        if rec_v is not None and count[0] % every == 0:
            rec_v.frame(sim.d, st, [text, f"step {cur[0]} of {env.max_steps}, {100 * st['overlap']:.0f}% inside, box tilt {st['box']['tilt_deg']:.0f} deg"])
        count[0] += 1

    held = [] if not _W["hold"] else [env.ducks.index("duck_" + _W["hold"])]
    obs, _ = env.reset(seed=seed, options={"box": start})
    invw = [float(v) for v in sim.m.body_invweight0[sim.box_body]]
    env.frame_hook = hook
    env_steps = []
    t0 = time.time()
    try:
        while True:
            a = np.array(_W["act"](obs), dtype="float32").reshape(-1)
            for h in held:
                a[2 * h], a[2 * h + 1] = -1.0, 0.0
            cur[0] = env.steps + 1
            cm = action_to_cmd(a)
            obs, _, te, tr, info = env.step(a)
            tilts = [r["box"]["tilt"] for r in ctrl[-env.n_ctrl:]]
            env_steps.append({"step": env.steps, "tilt_end": tilts[-1], "tilt_max": max(tilts),
                              "ducks": {d: {"vx": 0.0 if cm[L][0] < STILL_VX else round(float(cm[L][0]), 4),
                                            "vyaw": 0.0 if cm[L][0] < STILL_VX else round(float(cm[L][2]), 4),
                                            "still": bool(cm[L][0] < STILL_VX), "asked_vx": round(float(cm[L][0]), 4),
                                            "asked_vyaw": round(float(cm[L][2]), 4)} for d, L in zip(env.ducks, env.letters)}})
            if te or tr:
                es = info["episode_stats"]
                break
    finally:
        env.frame_hook = None
        if rec_v is not None:
            rec_v.close()
    r = S.record(es, start, k)
    rec = {"n": env.n_ducks, "set": _W["key"], "id": start["id"], "k": k, "seed": seed, "controller": _W["controller"],
           "hold": _W["hold"], "vx": _W["vx"] if _W["controller"] == "openloop" else None,
           "box": {"size": [2 * v for v in sim.box_half], "built_mass_kg": built, "config_mass_kg": want,
                   "invweight0_after_reset": invw, "inertia": [float(v) for v in sim.m.body_inertia[sim.box_body]]},
           "max_steps": int(env.max_steps), "tilt_limit_deg": float(env.rcfg["box_tilt_deg"]), "control_dt": CONTROL_DT,
           "env_dt": env.dt, "ducks": list(env.ducks), "reason": es["reason"], "steps": int(es["steps"]),
           "fell": {d: bool(v) for d, v in es["fell"].items()}, "record": r, "machine": S.machine(),
           "env_steps": env_steps, "ctrl": ctrl}
    z1 = None
    if _W["controller"] == "policy" and _W["mass"] is None and not _W["hold"]:
        z = [e for e in (read_json(Z1_EPISODES) or []) if e["n"] == env.n_ducks and e["set"] == _W["key"] and e["id"] == start["id"]]
        if z:
            z1 = {"reason": z[0]["reason"], "steps": z[0]["steps"], "final_overlap": z[0]["final_overlap"],
                  "same_reason_and_steps": (z[0]["reason"], z[0]["steps"]) == (es["reason"], int(es["steps"])),
                  "same_final_overlap": abs(z[0]["final_overlap"] - round(es["final_overlap"], 4)) < 1e-9}
    rec["z1"] = z1
    rec["summary"] = summarize(rec)
    rec["summary"].update(z1=z1, built_mass_kg=built, seconds=round(time.time() - t0, 1),
                          max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024)))
    if _W["stills"]:
        times = still_times([x["box"]["tilt"] for x in ctrl], CONTROL_DT)
        rec["summary"]["stills"] = _stills(env, qpos, times, rp(os.path.join(out_dir, "stills", f"id{start['id']:03d}")), CONTROL_DT)
    if rec_v is not None:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".mp4", "-filter_complex",
                        "fps=5,scale=360:-2,split[x][y];[x]palettegen=max_colors=32:stats_mode=diff[p];[y][p]paletteuse=dither=none:diff_mode=rectangle",
                        "-loop", "0", base + ".gif"], check=True)
        rec["summary"]["gif"] = os.path.relpath(base + ".gif", ROOT)
    write_json(path, rec)
    return dict(rec["summary"], id=start["id"], k=k, cached=False, file=path)


# ── commands ─────────────────────────────────────────────────────────────────

def cmd_pick(a) -> int:
    eps = read_json(Z1_EPISODES)
    p = pick_ids(eps, a.n, a.set)
    by = {e["id"]: e for e in eps if e["n"] == a.n and e["set"] == a.set}
    print(f"N = {a.n}, set {a.set}: first {PICK_TIPPED} starts by id that z1 ended box_tipped, first {PICK_SUCCESS} task successes")
    for kind in ("tipped", "success"):
        for i in p[kind]:
            e = by[i]
            print(f"  {kind:8} id {i:3d}  turn needed {e['turn']:+6.1f}  z1: {e['reason']} at step {e['steps']}")
    print("ids:", " ".join(str(i) for i in p["tipped"] + p["success"]))
    return 0


def cmd_run(a) -> int:
    from multiprocessing import Pool
    os.chdir(ROOT)
    doc = read_json(SETS[a.set].format(n=a.n))
    ks = {s["id"]: k for k, s in enumerate(doc["starts"])}
    missing = [i for i in a.ids if i not in ks]
    if missing:
        raise SystemExit(f"ids {missing} are not in {SETS[a.set].format(n=a.n)}")
    out_dir = os.path.join(RUN, a.tag, batch_name(a.n, a.set, a.controller, a.mass, a.hold, a.vx))
    cfg = {"n": a.n, "key": a.set, "controller": a.controller, "mass": a.mass, "hold": a.hold, "vx": a.vx, "gif": a.gif, "stills": a.stills}
    try:
        from copush.memguard import cap_workers
        workers = cap_workers(a.workers)
    except Exception:                                                     # noqa: BLE001
        workers = a.workers
    workers = max(1, min(workers, len(a.ids)))
    log(f"box_tip_probe run: N {a.n}, set {a.set}, ids {a.ids}, controller {a.controller}, box mass {a.mass or 'config'}, "
        f"hold {a.hold or 'none'}, {workers} worker(s), out {out_dir}")
    pool = Pool(workers, initializer=_init, initargs=(cfg,))
    try:
        for s in pool.imap(_episode, [(ks[i], out_dir) for i in a.ids], chunksize=1):
            z = s.get("z1")
            log(f"id {s['id']:3d}: {s['reason']} at step {s['steps']}, built {s['built_mass_kg']:.2f} kg, max tilt {s['tilt_max']:.1f}, "
                f"end lean forward {s['lean_forward_end']:+.1f} left {s['lean_left_end']:+.1f} ({s['direction_end']}), "
                + ("" if z is None else f"z1 {z['reason']} at {z['steps']}: {'SAME' if z['same_reason_and_steps'] else 'DIFFERENT'}, ")
                + f"{s['seconds']} s, max memory {s['max_rss_mb']} MB{' (cached)' if s['cached'] else ''}")
    finally:
        pool.close()
        pool.join()                                                       # workers exit normally and close their simulator
    log("FINISHED box_tip_probe run")
    return 0


def cmd_model(a) -> int:
    """Per N: the box as the built model holds it (no ducks stepped, no policy loaded, nothing simulated)."""
    import mujoco
    import scaling_setup as S
    from copush.experiments import load_stage
    from copush.sim import SIM_DT, build_spec, duck_names, fill_duck_entries
    os.chdir(ROOT)
    rows = []
    cases = [(n, "current", S.CFG[n]) for n in a.ns] + [(n, "superseded (design 1)", f"{S.E}/configs/superseded/n{n}.yaml") for n in a.ns
                                                       if os.path.exists(rp(f"{S.E}/configs/superseded/n{n}.yaml"))]
    for n, kind, path in cases:
        cfg = load_stage(path)[1]
        fill_duck_entries(cfg, duck_names(n))
        m = build_spec(cfg).compile()
        g = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "box_geom")
        b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "box")
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "box_free")
        dof = int(m.jnt_dofadr[j])
        fl = next(i for i in range(m.ngeom) if m.geom_type[i] == mujoco.mjtGeom.mjGEOM_PLANE)
        sx, sy, sz = (2 * float(v) for v in m.geom_size[g])
        mass = float(m.body_mass[b])
        ixx, iyy, izz = sorted((float(v) for v in m.body_inertia[b]))       # about the long axis, the short one, the vertical
        st = static_tip(sy, sz, mass)
        rows.append({"n": n, "config": kind, "file": path, "size_m": [sx, sy, sz], "mass_kg": mass, "kg_per_duck": mass / n,
                     "inertia_long_axis": ixx, "inertia_short_axis": iyy, "inertia_vertical": izz,
                     "box_friction": [float(v) for v in m.geom_friction[g]], "floor_friction": [float(v) for v in m.geom_friction[fl]],
                     "box_condim": int(m.geom_condim[g]), "floor_condim": int(m.geom_condim[fl]),
                     "box_solref": [float(v) for v in m.geom_solref[g]], "box_solimp": [float(v) for v in m.geom_solimp[g]],
                     "box_margin": float(m.geom_margin[g]), "box_priority": int(m.geom_priority[g]), "box_solmix": float(m.geom_solmix[g]),
                     "free_joint_damping": [float(v) for v in m.dof_damping[dof:dof + 6]],
                     "free_joint_armature": [float(v) for v in m.dof_armature[dof:dof + 6]],
                     "free_joint_frictionloss": [float(v) for v in m.dof_frictionloss[dof:dof + 6]],
                     "cone": int(m.opt.cone), "impratio": float(m.opt.impratio), "noslip_iterations": int(m.opt.noslip_iterations),
                     "compiled_timestep": float(m.opt.timestep), "run_timestep": SIM_DT, "gravity": [float(v) for v in m.opt.gravity],
                     "tilt_limit_deg": float(cfg["reward"].get("box_tilt_deg", TILT_LIMIT_DEG)), "max_steps": int(cfg["env"]["max_steps"]),
                     "static": {k: round(v, 5) for k, v in st.items()},
                     "static_per_duck": {"work_j": round(st["work_j"] / n, 5), "moment_to_start_nm": round(st["moment_to_start_nm"] / n, 5),
                                         "lift_at_far_edge_n": round(st["lift_at_far_edge_n"] / n, 5)}})
        r = rows[-1]
        print(f"N {n} {kind}: box {sx:.2f} x {sy:.2f} x {sz:.2f} m, {mass:.2f} kg ({mass / n:.3f} per duck), inertia long {ixx:.5f} short {iyy:.5f} "
              f"vertical {izz:.5f} kg m2, friction box {r['box_friction'][0]} floor {r['floor_friction'][0]}, condim {r['box_condim']}, "
              f"falls over alone at {st['falls_over_alone_at_deg']:.1f} deg, work to {TILT_LIMIT_DEG:.0f} deg {st['work_j']:.3f} J "
              f"({st['work_j'] / n:.3f} per duck), lift to start {st['lift_at_far_edge_n']:.2f} N ({st['lift_at_far_edge_n'] / n:.2f} per duck)")
    write_json(os.path.join(RUN, a.tag, "model.json"), {"created": time.strftime("%Y-%m-%d"), "machine": S.machine(), "rows": rows}, indent=1)
    print(f"wrote {os.path.join(RUN, a.tag, 'model.json')}")
    return 0


def replay_lines(tag: str) -> list:
    """The replay tables, from the cached per-episode JSON files under the tag."""
    import glob
    recs = [json.load(open(p)) for p in sorted(glob.glob(rp(os.path.join(RUN, tag, "*", "id*.json"))))]
    if not recs:
        return ["No replay found under " + os.path.join(RUN, tag) + "."]
    name = lambda r: batch_name(r["n"], r["set"], r["controller"], None if abs(r["box"]["built_mass_kg"] - CONFIG_MASS_KG[r["n"]]) < 1e-9   # noqa: E731
                                else r["box"]["built_mass_kg"], r["hold"], r["vx"] or 0.0)
    f = lambda v: "none" if v is None else f"{v:.1f}"                      # noqa: E731
    L = ["### One row per replay", "",
         "| batch | start | ended | step | built mass | max tilt | tilt first over 5 / 15 / 30 degrees at (s) | lean at the end: forward, left | "
         "highest box centre (m) | time tilted over 5 / 15 degrees | box speed (mm per step) | closest two neighbours (m) | "
         "strongest contact per duck: hips / feet / no contact | control steps with a duck part on the box's bottom face (per duck) | "
         "ducks fallen | same as the pod's z1 record |", "|" + "---|" * 16]
    for r in recs:
        s, x = r["summary"], replay_extras(r)
        z = s.get("z1")
        L.append(f"| {name(r)} | {r['id']} | {s['reason']} | {s['steps']} | {s['built_mass_kg']:.2f} kg | {s['tilt_max']:.1f} | "
                 f"{f(s['t_tilt_over_5'])} / {f(s['t_tilt_over_15'])} / {f(s['t_tilt_over_30'])} | {s['lean_forward_end']:+.1f}, {s['lean_left_end']:+.1f} | "
                 f"{s['box_z_max']:.3f} | {100 * x['tilt_over_5_share']:.0f}% / {100 * x['tilt_over_15_share']:.0f}% | {x['box_mm_per_step']:.1f} | "
                 f"{x['closest_neighbours_m']:.2f} | {100 * x['part_share'].get('hips', 0):.0f}% / {100 * x['part_share'].get('feet', 0):.0f}% / "
                 f"{100 * x['part_share'].get('none', 0):.0f}% | {', '.join(str(v) for v in s['ctrl_steps_duck_under_box'].values())} of {s['ctrl_steps']} | "
                 f"{', '.join(d[-1].upper() for d, v in s['fell'].items() if v) or 'none'} | "
                 f"{'n/a' if z is None else ('yes' if z['same_reason_and_steps'] else 'no (pod: ' + z['reason'] + ' at ' + str(z['steps']) + ')')} |")
    L += ["", "### Contacts and forces by how far the box is tilted (control steps of a batch pooled)", "",
          "Per control step: how many ducks touch the box, how many have a contact at or under the lifted rear bottom edge (`low`), the ducks' "
          "summed forward and upward force on the box at the end of the control step, and the box's speed.", "",
          "| batch | tilt band (degrees) | control steps | ducks touching | ducks with a low contact | forward force (N) | upward force (N) | box speed (m/s) |",
          "|---|---|---|---|---|---|---|---|"]
    groups = {}
    for r in recs:
        groups.setdefault(name(r), []).append(r)
    for g, rs in groups.items():
        rows = [x for r in rs for x in r["ctrl"]]
        for b in band_stats(rows, rs[0]["ducks"]):
            if b["steps"]:
                L.append(f"| {g} | {b['band'][0]} to {b['band'][1]} | {b['steps']} | {b['touching']:.2f} | {b['low']:.2f} | {b['forward_n']:.1f} | "
                         f"{b['up_n']:+.1f} | {b['box_speed_m_s']:.3f} |")
    L += ["", "### What each controller asked for over the same steps", "",
          "For each start, the env steps from 1 to the step at which the learned policy's replay ended; mean commands per duck (A, B, C).", "",
          "| N | start | controller | steps | forward command (m/s) | turn command, signed mean (rad/s, + = counter-clockwise) | stand-still share | "
          "box speed (mm per step) | max tilt |", "|---|---|---|---|---|---|---|---|---|"]
    ref = {(r["n"], r["set"], r["id"]): r for r in recs if r["controller"] == "policy" and not r["hold"]
           and abs(r["box"]["built_mass_kg"] - CONFIG_MASS_KG[r["n"]]) < 1e-9}
    for (n, key, i), pol in sorted(ref.items()):
        T = pol["steps"]
        for r in recs:
            if (r["n"], r["set"], r["id"]) != (n, key, i) or abs(r["box"]["built_mass_kg"] - CONFIG_MASS_KG[n]) > 1e-9 or r["hold"]:
                continue
            es = [e for e in r["env_steps"] if e["step"] <= T]
            c = command_stats(es, r["ducks"])
            sg = [sum(e["ducks"][d]["vyaw"] for e in es) / len(es) for d in r["ducks"]]
            rows = [x for x in r["ctrl"] if x["step"] <= T]
            L.append(f"| {n} | {i} | {r['controller']}{'' if r['controller'] != 'openloop' else ' ' + format(r['vx'], '.2f')} | {len(es)} | "
                     f"{', '.join(format(c[d]['vx_mean'], '.2f') for d in r['ducks'])} | {', '.join(format(v, '+.2f') for v in sg)} | "
                     f"{', '.join(format(100 * c[d]['still_share'], '.0f') + '%' for d in r['ducks'])} | "
                     f"{1000 * r['env_dt'] * sum(x['box']['speed'] for x in rows) / len(rows):.1f} | {max(x['box']['tilt'] for x in rows):.1f} |")
    return L


def pushlog_lines() -> list:
    """What the pod's per-step push logs of the z1 rerun show before a tip (the first 30 big-turn starts of each test set)."""
    L = ["| N | replays | ended box_tipped | forward command, first 30 steps (m/s, per duck) | stand-still share, first 30 steps | box speed, first 10 steps (mm per step) | "
         "box speed, last 10 steps before the tip | slower before the tip | distance between the two end ducks along the box: first step, last step (m) |",
         "|---|---|---|---|---|---|---|---|---|"]
    found = False
    for n in (2, 3, 4, 5):
        eps = [e for key in ("clean", "L2") for e in ((read_json(Z1_PUSHLOG.format(n=n, key=key)) or {}).get("episodes") or [])]
        if not eps:
            continue
        found = True
        s = pushlog_signature(eps)
        tip = s["tipped"]
        if not tip["episodes"]:
            L.append(f"| {n} | {len(eps)} | 0 | {', '.join(format(v, '.2f') for v in s['all']['vx'])} | "
                     f"{', '.join(format(100 * v, '.0f') + '%' for v in s['all']['still'])} | {1000 * s['all']['speed_first']:.1f} | n/a | n/a | n/a |")
            continue
        L.append(f"| {n} | {len(eps)} | {tip['episodes']} | {', '.join(format(v, '.2f') for v in tip['vx'])} | "
                 f"{', '.join(format(100 * v, '.0f') + '%' for v in tip['still'])} | {1000 * tip['speed_first']:.1f} | {1000 * tip['speed_last']:.1f} | "
                 f"{tip['slower']} of {tip['episodes']} | {tip['span_first']:.2f}, {tip['span_last']:.2f} |")
    return L if found else ["The pod's push logs (" + Z1_PUSHLOG.format(n="N", key="SET") + ") are not on this machine."]


def cmd_report(a) -> int:
    """Every table of the findings as Markdown (no simulator): printed and written under the tag, with `replays.json`."""
    L = ["# box_tip_probe report", "", f"Made by `scripts/rl/box_tip_probe.py report --tag {a.tag}` on {time.strftime('%Y-%m-%d')}.", "",
         "## 1. `box_tipped` in the two z1 runs (the pod's per-episode files)", ""]
    L += z1_lines(read_json(Z1_EPISODES), read_json(Z1_OLD_EPISODES), read_json(Z1_RESULTS))
    L += ["", "## 2. The replays on this machine", ""] + replay_lines(a.tag)
    import glob
    write_json(os.path.join(RUN, a.tag, "replays.json"),                   # one small record per replay, for the findings' results folder
               [replay_digest(json.load(open(p))) for p in sorted(glob.glob(rp(os.path.join(RUN, a.tag, "*", "id*.json"))))], indent=1)
    L += ["", "## 3. The pod's push logs before a tip", ""] + pushlog_lines()
    text = "\n".join(L) + "\n"
    os.makedirs(rp(os.path.join(RUN, a.tag)), exist_ok=True)
    with open(rp(os.path.join(RUN, a.tag, "report.md")), "w") as f:
        f.write(text)
    print(text)
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pick", help="the starts the rule picks, from z1's per-episode file (no simulator)")
    p.add_argument("--n", type=int, default=3, help="number of ducks")
    p.add_argument("--set", default="clean", choices=sorted(SETS), help="which fixed start set")
    p = sub.add_parser("run", help="replay episodes with the per-step log")
    p.add_argument("--n", type=int, default=3, help="number of ducks")
    p.add_argument("--set", default="clean", choices=sorted(SETS), help="which fixed start set (L2 adds the L2 duck start noise)")
    p.add_argument("--ids", type=int, nargs="+", required=True, help="start ids of that set")
    p.add_argument("--controller", default="policy", choices=CONTROLLERS)
    p.add_argument("--mass", type=float, default=None, help="build the simulator at this box mass in kg (default: the N config's)")
    p.add_argument("--hold", default="", choices=("", "a", "b", "c", "d", "e"), help="force this duck to stand still")
    p.add_argument("--vx", type=float, default=0.2, help="openloop: every duck's forward command in m/s")
    p.add_argument("--gif", action="store_true", help="also write a GIF of each episode")
    p.add_argument("--stills", action="store_true", help="also write PNG frames around the tip")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--tag", default="main", help="output folder under runs/stage3-scaling/box-tip/")
    p = sub.add_parser("model", help="box size, mass, inertia and contact settings per N from the built model")
    p.add_argument("--ns", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--tag", default="main")
    p = sub.add_parser("report", help="every table of the findings as Markdown (no simulator)")
    p.add_argument("--tag", default="main")
    return ap


def main() -> int:
    a = parser().parse_args()
    return {"pick": cmd_pick, "run": cmd_run, "model": cmd_model, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
