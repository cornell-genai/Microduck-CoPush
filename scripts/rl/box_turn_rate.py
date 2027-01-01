#!/usr/bin/env python3
"""Box turn rate: how fast the scripted push controller rotates the box on big-turn starts, for the two box designs.

    scripts/rl.sh scripts/rl/box_turn_rate.py --tag pod --workers 14 > runs/box_turn_rate.log 2>&1     # a cloud pod
    scripts/rl.sh scripts/rl/box_turn_rate.py --dry-run --workers 1     # 2 runs per cell, N = 2 and 4, mechanics only

Why: a longer box is much harder to rotate (rotational inertia grows with mass times length squared) while the ducks'
turning leverage grows much less, so a step limit sized from straight travel alone may be too short for starts that
need a big turn.

Starts: per N, the first --runs starts by id of the N check set whose turn needed (copush.angles.turn_needed_deg at
the start, clockwise positive) is above +45 degrees, ducks exactly on their spots (clean start noise). The same starts
for both designs and both steer variants; episode seed = the set's episode_seed0 + start id. Designs as
scripts/rl/box_design.py: Design 1 is the mass in the N config, Design 2 is 0.30 kg of box per duck (the same 0.60 kg
at N = 2, run once and shown for both). The controller is copush/scripted_push.py with steer "cart" (the primary
variant, the headline) or "toward". Each run lasts --seconds (the env's step limit is set to that many steps, so the
env does not cut a run short); a run that ends early (a fall, the box tipped or lost, success) stops there.

Per run: the box's rotation since the start, positive in the direction of the turn needed at the start, after every
control step (0.2 s), and the turn needed now. Mean rate = rotation at the end / the run's duration (degrees per
second); peak rate = the largest rotation over any 1 s window (5 steps).

The step limit "straight travel plus turning time" (the formula is fixed):

    limit_with_turn = ceil(1.3 x (p90 entry distance / N-duck speed + turn_p90 / rate_step))

with the N-duck open-loop speed (m per step) of that N and design from experiments/stage3-scaling/box-design/results/
openloop.json, the p90 entry distance as box_design.py, turn_p90 the 90th percentile of the size of the turn needed
over the 200 starts of the N clean test set (the same quantile function), and rate_step the cell's mean rate in
degrees per control step (rate per second x 0.2). A mean rate of zero or below gives no finite limit.

This reads the Stage 3 configs, sets and the recorded speeds and writes nothing there: one cache record per run under
runs/stage3-scaling/box-design/turnrate-<tag>/ (a rerun skips finished runs) and --out (JSON) with a Markdown table
beside it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import re
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scaling_setup as S  # noqa: E402  (sets the repo root as the working directory and on sys.path)
import box_design as B  # noqa: E402
from copush.angles import turn_needed_deg  # noqa: E402
from scripted_sign_check import act_of, rotation_toward_deg  # noqa: E402

BIG_TURN_DEG = 45.0
DONE_DEG = 15.0                     # "the turn needed got below 15 degrees" (the straight-push bin's edge)
STEP_S = 0.2                        # one control step
WINDOW_STEPS = 5                    # the 1 s window of the peak rate
DEFAULT_NS = (2, 3, 4, 5)
DRY_NS = (2, 4)
STEERS = ("cart", "toward")
OPENLOOP = f"{S.E}/box-design/results/openloop.json"
DEFAULT_OUT = f"{S.E}/box-design/results/turn_rate.json"
NO_LIMIT = "no finite limit (the box does not rotate toward the target)"
# two-sided 95% t values by degrees of freedom (runs - 1)
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201,
       12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080,
       22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042}
_W: dict = {}


# ── the pieces the tests check (no simulator) ────────────────────────────────

def pick_starts(starts: list, target: dict, runs: int) -> list:
    """The first `runs` starts by id whose turn needed at the start is above +45 degrees."""
    big = [s for s in sorted(starts, key=lambda s: s["id"]) if turn_needed_deg(s, target) > BIG_TURN_DEG]
    return big[:runs]


def rates(rotation: list) -> dict:
    """From the rotation toward after each control step (degrees; the start, 0, is not in the list): the rotation at
    the end, the duration, the mean rate (degrees per second) and the peak rate over any 1 s window (None when the
    run is shorter than one window)."""
    k = len(rotation)
    if not k:
        return {"steps": 0, "duration_s": 0.0, "rotation_toward_deg": None, "mean_rate_deg_s": None, "peak_rate_deg_s": None}
    full = [0.0] + [float(x) for x in rotation]
    dur = k * STEP_S
    peak = (max(full[i + WINDOW_STEPS] - full[i] for i in range(k - WINDOW_STEPS + 1)) / (WINDOW_STEPS * STEP_S)
            if k >= WINDOW_STEPS else None)
    return {"steps": k, "duration_s": round(dur, 3), "rotation_toward_deg": full[-1], "mean_rate_deg_s": full[-1] / dur,
            "peak_rate_deg_s": peak}


def first_below(turn_now: list, level: float = DONE_DEG):
    """The first control step (1-based) after which the size of the turn needed is below `level`, or None."""
    return next((i for i, t in enumerate(turn_now, 1) if abs(t) < level), None)


def limit_with_turn(p90_entry_m: float, speed_m_step, turn_p90_deg: float, rate_deg_s) -> dict:
    """ceil(1.3 x (p90 entry / speed + turn_p90 / rate_step)), rate_step = rate_deg_s x 0.2. No finite limit when
    the mean rate is zero or negative (or unknown), or the box does not move."""
    if rate_deg_s is None or rate_deg_s <= 0 or speed_m_step is None or speed_m_step <= 0:
        return {"limit_with_turn": None, "turning_steps": None, "rate_deg_step": None if rate_deg_s is None else rate_deg_s * STEP_S,
                "note": NO_LIMIT if (rate_deg_s is not None and rate_deg_s <= 0) else "no rate or no open-loop speed"}
    rate_step = rate_deg_s * STEP_S
    turning = turn_p90_deg / rate_step
    return {"limit_with_turn": int(math.ceil(S.MARGIN_N * (p90_entry_m / speed_m_step + turning))),
            "turning_steps": turning, "rate_deg_step": rate_step, "note": None}


def inertia_uniform_box(mass_kg: float, length_m: float, width_m: float) -> float:
    """mass x (length^2 + width^2) / 12: the formula for a uniform box about its vertical axis (kg m^2), not a measurement."""
    return mass_kg * (length_m ** 2 + width_m ** 2) / 12.0


def box_length_width(n: int) -> tuple:
    from copush.sim import box_half
    h = box_half(S.n_cfg(n))
    return 2 * h[0], 2 * h[1]


def mean_sd_ci(xs: list) -> dict:
    """Mean, standard deviation and a 95% t interval over the runs."""
    k = len(xs)
    if not k:
        return {"n": 0, "mean": None, "sd": None, "lo": None, "hi": None}
    m = sum(xs) / k
    if k == 1:
        return {"n": 1, "mean": m, "sd": None, "lo": None, "hi": None}
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (k - 1))
    h = T95.get(k - 1, 1.96) * sd / math.sqrt(k)
    return {"n": k, "mean": m, "sd": sd, "lo": m - h, "hi": m + h}


def median(xs: list):
    s = sorted(xs)
    k = len(s)
    return None if not k else (s[k // 2] if k % 2 else (s[k // 2 - 1] + s[k // 2]) / 2)


def cell_stats(rs: list) -> dict:
    """One (N, mass, steer) cell over its runs."""
    v = [r["mean_rate_deg_s"] for r in rs if r["mean_rate_deg_s"] is not None]
    peaks = [r["peak_rate_deg_s"] for r in rs if r["peak_rate_deg_s"] is not None]
    ended = {}
    for r in rs:
        ended[r["ended"]] = ended.get(r["ended"], 0) + 1
    return {"runs": len(rs), "rate_deg_s": mean_sd_ci(v), "rate_deg_s_median": median(v),
            "peak_rate_deg_s_mean": sum(peaks) / len(peaks) if peaks else None,
            "runs_rotating_toward": sum((r["rotation_toward_deg"] or 0.0) > 0 for r in rs),
            "runs_below_15_deg": sum(r["below_15_deg_step"] is not None for r in rs),
            "ended": dict(sorted(ended.items())), "ended_early": sum(r["ended"] != "ran_all_steps" for r in rs),
            "falls": sum(bool(r["fell_ducks"]) for r in rs),
            "duration_s_mean": sum(r["duration_s"] for r in rs) / len(rs) if rs else None,
            "rate_deg_s_runs": [None if r["mean_rate_deg_s"] is None else round(r["mean_rate_deg_s"], 3) for r in rs]}


def openloop_speed(doc, n: int, design: str, mass: float):
    """The all-duck open-loop speed (m per control step) of an N and design in box_design.py's openloop.json
    (summary[].speed_all_m_step), or None when it is not there; the mass must be the design's."""
    for s in (doc or {}).get("summary", []):
        if s["n"] == n and s["design"] == design:
            if abs(s["mass_kg"] - mass) > 1e-9:
                sys.exit(f"{OPENLOOP}: N = {n} {design} was measured at {s['mass_kg']} kg, the design's mass is {mass} kg")
            return float(s["speed_all_m_step"])
    return None


# ── where things are written ─────────────────────────────────────────────────

def plan(args) -> dict:
    dry = bool(args.dry_run)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.tag) or ".." in args.tag:
        sys.exit(f"--tag is a folder name (letters, digits, _ . -), got {args.tag!r}")
    tag = f"{args.tag}-dry" if dry else args.tag
    cache = f"{B.RUN_ROOT}/turnrate-{tag}"
    out = f"{cache}/turn_rate.json" if dry else args.out
    ns = sorted(set(args.ns)) if args.ns else list(DRY_NS if dry else DEFAULT_NS)
    return {"dry_run": dry, "tag": tag, "ns": ns, "runs": 2 if dry else int(args.runs), "cache_dir": cache,
            "steers": [s for s in STEERS if s in args.steers], "out_json": out, "out_md": os.path.splitext(out)[0] + ".md"}


def run_file(cache_dir: str, n: int, mass: float, steer: str, start_id: int, steps: int) -> str:
    return f"{cache_dir}/n{n}_m{mass:.3f}_{steer}_id{start_id}_t{steps}.json"


# ── the runs ─────────────────────────────────────────────────────────────────

def _init(n, steps, mass):
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(n=n, steps=steps, mass=mass, env=None, doc=S.read_json(S.SETS["checks"].format(n=n)))


def _job(job):
    """One run in a worker: (mass, steer, start) -> the per-step rotation and what the tables need. One simulator per
    worker, BUILT AT THE RUN'S MASS at its first run and reused: setting a mass at reset on a simulator built at another
    mass changes body_mass but not MuJoCo's compile-time weights (the mixed setup of speed_mismatch_cause.md), so a pool
    holds one (N, mass) only."""
    from copush.scripted_push import turn_needed_now
    mass, steer, start = job
    n, steps = _W["n"], _W["steps"]
    if abs(mass - _W["mass"]) > 1e-9:
        raise RuntimeError(f"this worker's simulator is built at {_W['mass']} kg, the run asks for {mass} kg")
    first = _W["env"] is None
    t0 = time.time()
    if first:
        from copush.env import CoPushEnv
        _W["env"] = CoPushEnv(S.n_cfg(n, mass=mass, noise=S.CLEAN_NOISE, max_steps=steps), split="eval")
    env, act = _W["env"], act_of(steer, n)
    seed = _W["doc"]["episode_seed0"] + start["id"]
    env.reset(seed=seed, options={"box": start, "mass": mass, "max_steps": steps})
    tn0, yaw0 = turn_needed_now(env.state), env.state["box"]["yaw"]
    rot, tn, reason = [], [], None
    for _ in range(steps):
        _, _, te, tr, info = env.step(act(turn_needed_now(env.state)))
        rot.append(round(rotation_toward_deg(env.state["box"]["yaw"], yaw0, tn0), 3))
        tn.append(round(turn_needed_now(env.state), 3))
        if te or tr:
            reason = info["episode_stats"]["reason"]
            break
    k = len(rot)
    cut = reason is not None and not (reason == "timeout" and k == steps)       # the env's limit is the run's own length
    r = {"n": n, "mass": mass, "steer": steer, "id": start["id"], "seed": seed, "steps_asked": steps,
         "turn_needed_set_deg": round(turn_needed_deg(start, _W["doc"]["target"]), 3), "turn_needed_start_deg": round(tn0, 3),
         **rates(rot), "below_15_deg_step": first_below(tn), "ended": reason if cut else "ran_all_steps",
         "ended_step": k if cut else None, "fell_ducks": [d for d, v in env.fell.items() if v],
         "env_box_mass": round(float(env.sim.m.body_mass[env.sim.box_body]), 6), "env_max_steps": int(env.max_steps),
         "rotation_toward_by_step": rot, "turn_needed_by_step": tn, "wall_s": round(time.time() - t0, 2), "built_env": first,
         "built_at_mass": _W["mass"]}
    return r


def measure(pl: dict, n: int, masses: list, starts: list, steps: int, workers: int) -> list:
    """Every (mass, steer, start) of one N: cached records are read, the rest run in one pool for this N."""
    from copush.memguard import cap_workers
    done, todo = [], []
    for m in masses:
        for steer in pl["steers"]:
            for s in starts:
                r = S.read_json(run_file(pl["cache_dir"], n, m, steer, s["id"], steps))
                if r is None:
                    todo.append((m, steer, s))
                else:
                    done.append(r)
    B.log(pl, f"n={n}: {len(todo)} runs to do, {len(done)} cached (masses {masses}, steers {pl['steers']}, start ids "
              f"{[s['id'] for s in starts]}, {steps} steps)")
    t0 = time.time()
    i = 0
    for m in sorted({j[0] for j in todo}):                                       # one pool per (N, mass): built at that mass
        part = [j for j in todo if j[0] == m]
        w = max(1, min(cap_workers(workers), len(part)))
        with Pool(w, initializer=_init, initargs=(n, steps, m)) as p:
            for r in p.imap_unordered(_job, part, chunksize=1):
                i += 1
                S.write_json(run_file(pl["cache_dir"], n, r["mass"], r["steer"], r["id"], steps), r, indent=None)
                done.append(r)
                if i % 10 == 0 or i == len(todo):
                    B.log(pl, f"n={n}: {i}/{len(todo)} runs, {time.time() - t0:.0f} s, last run {r['wall_s']:.1f} s")
    return sorted(done, key=lambda r: (r["mass"], r["steer"], r["id"]))


# ── the summary ──────────────────────────────────────────────────────────────

def summarize(pl: dict, records: dict, picked: dict, steps: int, seconds: float, workers: int, wall_s: float) -> dict:
    from copush.scripted_push import params
    ol = S.read_json(OPENLOOP)
    l2, w2 = box_length_width(2)
    i2 = inertia_uniform_box(B.design_masses(2)["design1"], l2, w2)
    doc = {"created": str(dt.date.today()), "dry_run": pl["dry_run"], "tag": pl["tag"], "machine": S.machine(), "workers": workers,
           "cpu_count": os.cpu_count(), "seconds": seconds, "steps": steps, "runs_per_cell_asked": pl["runs"],
           "wall_s_this_invocation": round(wall_s, 1), "cache_dir": pl["cache_dir"], "steers": pl["steers"],
           "controller": {s: params(s) for s in pl["steers"]},
           "designs": {"design1": "current: the mass in experiments/stage3-scaling/configs/n{N}.yaml",
                       "design2": f"constant load: {B.LOAD_PER_DUCK_KG:.2f} kg of box per duck"},
           "method": f"the scripted push controller for {seconds:g} s from the first starts by id of the N check set with turn needed "
                     f"above +{BIG_TURN_DEG:g} degrees, clean duck starts, seed = episode_seed0 + id; rotation toward = the box's "
                     "rotation since the start, positive in the direction of the turn needed at the start; mean rate = rotation at the "
                     "end / the run's duration; peak rate = the largest rotation over any 1 s window (5 steps); a run that ends "
                     "early stops there and its rate is over the time it ran",
           "formula": "limit_with_turn = ceil(1.3 x (p90 entry distance / N-duck speed + turn_p90 / rate_step)); rate_step = mean rate "
                      "(degrees per second) x 0.2; straight only = ceil(1.3 x p90 entry distance / N-duck speed); " + NO_LIMIT
                      + " when the mean rate is zero or negative",
           "inertia_note": "mass x (length^2 + width^2) / 12, the formula for a uniform box about its vertical axis; not a measurement",
           "openloop_file": OPENLOOP, "openloop_created": (ol or {}).get("created"), "per_n": {}, "cells": [], "limits": [], "runs": []}
    for n in pl["ns"]:
        entry = B.entry_quantiles(n)
        masses = B.design_masses(n)
        clean = S.read_json(S.SETS["clean"].format(n=n))
        turn_p90 = S.quantile([abs(turn_needed_deg(s, clean["target"])) for s in clean["starts"]], 0.90)
        length, width = box_length_width(n)
        walls = [r["wall_s"] for r in records[n] if not r.get("built_env")]
        doc["per_n"][str(n)] = {"config": S.CFG[n], "masses_kg": masses, "config_step_limit": B.config_step_limit(n),
                                "check_set": S.SETS["checks"].format(n=n), "check_set_sha256": B_sha(S.SETS["checks"].format(n=n)),
                                "starts_above_45_in_check_set": picked[n]["available"], "start_ids": [s["id"] for s in picked[n]["starts"]],
                                "turn_needed_of_starts_deg": [round(turn_needed_deg(s, picked[n]["target"]), 2) for s in picked[n]["starts"]],
                                "entry_p90_m": round(entry["p90"], 4), "turn_p90_deg": round(turn_p90, 3),
                                "turn_p90_from": S.SETS["clean"].format(n=n), "box_length_m": length, "box_width_m": width,
                                "wall_s_per_run_mean": round(sum(walls) / len(walls), 2) if walls else None,
                                "wall_s_per_run_max": max(walls) if walls else None}
        for design, mass in masses.items():
            speed = openloop_speed(ol, n, design, mass)
            inertia = inertia_uniform_box(mass, length, width)
            row = {"n": n, "design": design, "mass_kg": mass, "speed_all_m_step": speed, "entry_p90_m": round(entry["p90"], 4),
                   "turn_p90_deg": round(turn_p90, 3), "step_limit_straight_only": B.step_limit(speed, entry["p90"]) if speed else None,
                   "step_limit_config": B.config_step_limit(n) if design == "design1" else None,
                   "inertia_uniform_box_kg_m2": inertia, "inertia_ratio_to_n2": inertia / i2, "by_steer": {}}
            for steer in pl["steers"]:
                rs = [r for r in records[n] if abs(r["mass"] - mass) < 1e-9 and r["steer"] == steer]
                c = cell_stats(rs)
                doc["cells"].append({"n": n, "design": design, "mass_kg": mass, "steer": steer, **c})
                row["by_steer"][steer] = {"rate_deg_s_mean": c["rate_deg_s"]["mean"],
                                          **limit_with_turn(entry["p90"], speed, turn_p90, c["rate_deg_s"]["mean"])}
            doc["limits"].append(row)
        doc["runs"] += [{k: v for k, v in r.items() if k not in ("rotation_toward_by_step", "turn_needed_by_step")} for r in records[n]]
    return doc


def B_sha(path: str) -> str:
    from run_z1_zeroshot import sha256
    return sha256(path)


def _f(x, fmt="{:.2f}", na="n/a") -> str:
    return na if x is None else fmt.format(x)


def _lim(b: dict) -> str:
    return str(b["limit_with_turn"]) if b["limit_with_turn"] is not None else (b["note"] or "n/a")


def markdown(doc: dict) -> str:
    m = doc["machine"]
    L = ["# Box turn rate: how fast the scripted controller rotates the box on big-turn starts", ""]
    if doc["dry_run"]:
        L += [f"**Dry run: {doc['runs_per_cell_asked']} runs per cell. A mechanics check, not a result.**", ""]
    L += [f"Made {doc['created']} by `scripts/rl/box_turn_rate.py` (tag `{doc['tag']}`), up to {doc['runs_per_cell_asked']} runs per cell, "
          f"{doc['seconds']:g} s ({doc['steps']} control steps) per run, {doc['workers']} workers.",
          f"Machine: {m.get('system')} ({m.get('machine')}), python {m.get('python')}, mujoco {m.get('mujoco')}, numpy {m.get('numpy')}, "
          f"onnxruntime {m.get('onnxruntime')}, torch {m.get('torch')}.", "",
          "Design 1 is the current Stage 3 box (the mass in the N config); Design 2 is a constant load of "
          f"{B.LOAD_PER_DUCK_KG:.2f} kg of box per duck (at N = 2 both are the same 0.60 kg box, run once). The scripted push "
          "controller (`copush/scripted_push.py`: every duck at full forward speed and the same turn command) runs from the first "
          f"starts by id of the N check set that need a turn above +{BIG_TURN_DEG:g} degrees, with the ducks exactly on their spots. "
          "`cart` (the ducks turn opposite to the rotation the box needs) is the primary variant; `toward` is shown beside it. "
          "Rotation toward is the box's rotation since the start, positive in the direction of the turn needed at the start. Mean "
          "rate = rotation at the end / the run's duration; a run that ends early stops there.", "",
          "## Step limit from straight travel plus turning time", "",
          "`limit_with_turn = ceil(1.3 x (p90 entry distance / N-duck speed + turn_p90 / rate_step))`, with the N-duck open-loop "
          f"speed from `{doc['openloop_file']}`, turn_p90 the 90th percentile of the size of the turn needed over the 200 clean "
          "test starts, and rate_step the mean rate in degrees per control step (0.2 s). Straight only is "
          "`ceil(1.3 x p90 entry distance / N-duck speed)`.", "",
          "| N | design | mass | N-duck speed (mm/step) | p90 entry (m) | p90 turn needed (deg) | cart: mean rate (deg/s) | turning steps alone | "
          "limit with turn (cart) | straight only | limit in the config | toward: mean rate (deg/s) | limit with turn (toward) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in doc["limits"]:
        c, t = r["by_steer"].get("cart"), r["by_steer"].get("toward")
        L.append(f"| {r['n']} | {r['design'][-1]} | {r['mass_kg']:.2f} kg | {_f(r['speed_all_m_step'] and r['speed_all_m_step'] * 1000)} | "
                 f"{r['entry_p90_m']} | {r['turn_p90_deg']:.1f} | {_f(c and c['rate_deg_s_mean'])} | {_f(c and c['turning_steps'], '{:.0f}')} | "
                 f"{_lim(c) if c else 'not run'} | {_f(r['step_limit_straight_only'], '{}')} | {_f(r['step_limit_config'], '{}', '')} | "
                 f"{_f(t and t['rate_deg_s_mean'])} | {_lim(t) if t else 'not run'} |")
    L += ["", "## Turn rate per cell", "",
          "Mean rate over the runs with its standard deviation and a 95% t interval; peak rate is the largest rotation over any 1 s "
          "window, averaged over the runs.", "",
          "| N | design | mass | steer | runs | mean rate (deg/s) | sd | 95% interval | median rate | mean peak rate (deg/s) | rotated toward | "
          "turn needed got below 15 deg | ended early | how the runs ended | falls |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in doc["cells"]:
        q = c["rate_deg_s"]
        ci = "n/a" if q["lo"] is None else f"{q['lo']:.2f} to {q['hi']:.2f}"
        ends = ", ".join(f"{k} {v}" for k, v in c["ended"].items())
        L.append(f"| {c['n']} | {c['design'][-1]} | {c['mass_kg']:.2f} kg | {c['steer']} | {c['runs']} | {_f(q['mean'])} | {_f(q['sd'])} | {ci} | "
                 f"{_f(c['rate_deg_s_median'])} | {_f(c['peak_rate_deg_s_mean'])} | {c['runs_rotating_toward']} of {c['runs']} | "
                 f"{c['runs_below_15_deg']} of {c['runs']} | {c['ended_early']} | {ends} | {c['falls']} |")
    L += ["", "## The starts", "", "| N | starts above +45 degrees in the check set | used (ids) | their turn needed (deg) | seconds per run (mean) |",
          "|---|---|---|---|---|"]
    for n, v in doc["per_n"].items():
        L.append(f"| {n} | {v['starts_above_45_in_check_set']} | {', '.join(map(str, v['start_ids']))} | "
                 f"{', '.join(f'{t:.0f}' for t in v['turn_needed_of_starts_deg'])} | {_f(v['wall_s_per_run_mean'])} |")
    L += ["", "## Rotational inertia of the box, for context", "",
          "mass x (length^2 + width^2) / 12: the formula for a uniform box about its vertical axis, not a measurement.", "",
          "| N | design | mass | length (m) | width (m) | inertia (kg m^2) | ratio to N = 2 |", "|---|---|---|---|---|---|---|"]
    for r in doc["limits"]:
        v = doc["per_n"][str(r["n"])]
        L.append(f"| {r['n']} | {r['design'][-1]} | {r['mass_kg']:.2f} kg | {v['box_length_m']:.2f} | {v['box_width_m']:.2f} | "
                 f"{r['inertia_uniform_box_kg_m2']:.5f} | {r['inertia_ratio_to_n2']:.1f} |")
    L.append("")
    return "\n".join(L)


# ── the command ──────────────────────────────────────────────────────────────

def run(args) -> int:
    pl = plan(args)
    B.check_outputs(pl)
    steps = int(round(args.seconds / STEP_S))
    B.log(pl, f"turn rate: N {pl['ns']}, up to {pl['runs']} runs per cell, steers {pl['steers']}, {steps} steps, {args.workers} workers, "
              f"cache {pl['cache_dir']}{' (dry run)' if pl['dry_run'] else ''}")
    t0 = time.time()
    records, picked = {}, {}
    for n in pl["ns"]:
        doc = S.read_json(S.SETS["checks"].format(n=n))
        every = pick_starts(doc["starts"], doc["target"], len(doc["starts"]))
        picked[n] = {"starts": every[:pl["runs"]], "available": len(every), "target": doc["target"]}
        if len(every) < pl["runs"]:
            B.log(pl, f"n={n}: only {len(every)} check starts need a turn above +{BIG_TURN_DEG:g} degrees; using those")
        records[n] = measure(pl, n, sorted(set(B.design_masses(n).values())), picked[n]["starts"], steps, args.workers)
    doc = summarize(pl, records, picked, steps, args.seconds, args.workers, time.time() - t0)
    S.write_json(pl["out_json"], doc)
    md = markdown(doc)
    with open(S.rp(pl["out_md"]), "w") as f:
        f.write(md)
    print(md, flush=True)
    B.log(pl, f"wrote {pl['out_json']} and {pl['out_md']} ({time.time() - t0:.0f} s)")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ns", type=int, nargs="+", choices=(2, 3, 4, 5), default=None, help="team sizes (default 2 3 4 5; a dry run 2 4)")
    p.add_argument("--runs", type=int, default=10, help="starts per cell: the first ones by id above +45 degrees of turn needed")
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--steers", nargs="+", choices=STEERS, default=list(STEERS))
    p.add_argument("--workers", type=int, default=1, help="worker processes, one simulator each (about 1 GB)")
    p.add_argument("--tag", default="turnrate", help="cache folder runs/stage3-scaling/box-design/turnrate-<tag>/")
    p.add_argument("--out", default=DEFAULT_OUT, help="the JSON output; a Markdown table is written beside it")
    p.add_argument("--dry-run", action="store_true", help="2 runs per cell, N = 2 and 4 unless --ns, tag suffixed -dry, output in the run folder")
    return p


def main() -> int:
    args = parser().parse_args()
    args.workers = max(1, args.workers)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
