#!/usr/bin/env python3
"""Box design comparison for Stage 3: open-loop push speeds and step limits at N = 4 and N = 5 for two box masses.

    scripts/rl.sh scripts/rl/box_design.py openloop --workers 14            # the full measurement (a cloud pod)
    scripts/rl.sh scripts/rl/box_design.py openloop --dry-run --workers 1   # 2 runs per cell, N = 4, mechanics only

Design 1 (current): the mass in experiments/stage3-scaling/configs/n{N}.yaml (chosen so a team missing one duck moves
the box at most half as fast) with the step limit in that config.
Design 2 (constant load): 0.30 kg of box per duck (the two-duck heavy box is 0.60 kg), with the step limit the Stage 3
rule gives from the N-duck open-loop speed: ceil(1.3 x p90 entry distance / N-duck speed).

Every run uses a simulator BUILT at the run's box mass. scaling_setup's speed command builds the simulator once at the
config's mass and sets each run's mass at reset; that changes the box's mass and inertia but leaves MuJoCo's
compile-time weights (body_invweight0) at the build mass, and the same run then gives a different speed (see
experiments/stage3-scaling/box-design/results/speed_mismatch_cause.md). Here a worker builds its simulator at the mass
it runs, checks the compiled weight against that mass before and after every run, and records `built_at_mass_kg`.

The open-loop run itself is scaling_setup's (`_speed_job`): every duck at full forward command, no turn, for `--seconds`
(10 s = 50 control steps), from box pose s of the check pose pool with the ducks docked without noise (run s uses seed
s and pose s, as `scaling_setup.py speed`); travel is measured along the ducks' mean start heading. Mode "all" pushes
with every duck; "hold_a", "hold_b", ... force one duck to stand still (a team missing one duck).

This is a comparison only. It reads the Stage 3 configs, the pose pool and the recorded speeds and writes nothing
there: one cache record per run under runs/stage3-scaling/box-design/<tag>/ (a rerun skips finished runs) and two
output files, --out (JSON) and a Markdown table beside it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scaling_setup as S  # noqa: E402  (sets the repo root as the working directory and on sys.path)

LOAD_PER_DUCK_KG = 0.30                                    # Design 2: the two-duck heavy box, 0.60 kg / 2 ducks
HALF_RULE = 0.50                                           # Design 1's mass rule: (missing one) / (all) at most this
DEFAULT_NS = (4, 5)
# The box mass in each N config when the 2026-12-30 speeds (results/speeds_n{N}.json) were measured: the simulator was
# built at these, whatever mass a run then set. Found by reproduction (results/speed_mismatch_cause.md).
BUILD_MASS_2026_12_30 = {1: 0.30, 2: 0.60, 3: 1.00, 4: 1.40, 5: 1.80}
RUN_ROOT = f"{S.RUN}/box-design"
DEFAULT_OUT = f"{S.E}/box-design/results/openloop.json"
# nothing under these may be written (the Stage 3 setup's own results, configs and set files)
PROTECTED = (S.RES, f"{S.E}/configs", "experiments/test_sets")


# ── the two designs and the step-limit rule ──────────────────────────────────

# Design 1 is the Stage 3 box as it was when this comparison ran (2026-12-31). Since 2027-01-01 the N = 3 to 5 configs
# hold Design 2 (constant load), so Design 1's masses and step limits are written out here; its configs are in
# experiments/stage3-scaling/configs/superseded/.
DESIGN1_MASS_KG = {1: 0.45, 2: 0.60, 3: 1.20, 4: 1.80, 5: 2.70}
DESIGN1_STEP_LIMIT = {1: 115, 2: 130, 3: 117, 4: 135, 5: 198}


def design_masses(n: int) -> dict:
    """Box mass (kg) per design at N ducks: Design 1 as it was on 2026-12-31, Design 2 0.30 kg per duck."""
    return {"design1": DESIGN1_MASS_KG[n], "design2": round(LOAD_PER_DUCK_KG * n, 4)}


def config_step_limit(n: int) -> int:
    """Design 1's step limit (the config's on 2026-12-31)."""
    return DESIGN1_STEP_LIMIT[n]


def step_limit(speed_m_step: float, p90_entry_m: float):
    """ceil(1.3 x p90 entry distance / N-duck speed), as scaling_setup's `limits`; None when the box does not move."""
    return int(math.ceil(S.MARGIN_N * p90_entry_m / speed_m_step)) if speed_m_step > 0 else None


def window(speed_missing_one: float, limit, p10_entry_m: float) -> dict:
    """What the fastest team missing one duck covers within `limit` steps, against 0.7 x p10 entry distance."""
    allowed = S.MARGIN_N1 * p10_entry_m
    if limit is None:
        return {"step_limit": None, "missing_one_reach_m": None, "allowed_m": round(allowed, 4), "window_ok": False}
    reach = speed_missing_one * limit
    return {"step_limit": int(limit), "missing_one_reach_m": round(reach, 4), "allowed_m": round(allowed, 4),
            "window_ok": bool(reach <= allowed + 1e-9)}


def entry_quantiles(n: int) -> dict:
    d = S.entry_distances(n, "tests")[:200]
    return {"p10": S.quantile(d, 0.10), "p50": S.quantile(d, 0.50), "p90": S.quantile(d, 0.90), "n_poses": len(d)}


def modes_for(n: int) -> list:
    from copush.sim import duck_names
    return ["all"] + [f"hold_{d[-1]}" for d in duck_names(n)]


# ── where things are written ─────────────────────────────────────────────────

def plan(args) -> dict:
    """Everything a run of `openloop` does: which N, how many runs, and every path it writes."""
    dry = bool(args.dry_run)
    tag = f"{args.tag}-dry" if dry else args.tag
    cache = f"{RUN_ROOT}/{tag}"
    out = f"{cache}/openloop.json" if dry else args.out
    ns = list(args.ns) if args.ns else ([4] if dry else list(DEFAULT_NS))
    return {"dry_run": dry, "tag": tag, "ns": ns, "runs": 2 if dry else int(args.runs), "cache_dir": cache,
            "out_json": out, "out_md": os.path.splitext(out)[0] + ".md"}


def output_paths(pl: dict) -> list:
    return [pl["cache_dir"], pl["out_json"], pl["out_md"]]


def is_protected(path: str) -> bool:
    p = os.path.realpath(S.rp(path))
    for d in PROTECTED:
        root = os.path.realpath(S.rp(d))
        if p == root or p.startswith(root + os.sep):
            return True
    return False


def check_outputs(pl: dict) -> None:
    bad = [p for p in output_paths(pl) if is_protected(p)]
    if bad:
        sys.exit(f"refusing to write into the shared Stage 3 files: {bad}")


def run_file(cache_dir: str, n: int, mass: float, mode: str, seed: int, steps: int) -> str:
    """One record per run. The name carries the build mass, so a record made with another build is never reused."""
    return f"{cache_dir}/n{n}_m{mass:.3f}_built{mass:.3f}_{mode}_s{seed}_t{steps}.json"


def log(pl: dict, msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    os.makedirs(S.rp(pl["cache_dir"]), exist_ok=True)
    with open(S.rp(f"{pl['cache_dir']}/progress.log"), "a") as f:
        f.write(line + "\n")


# ── the runs ─────────────────────────────────────────────────────────────────

def _init(n, steps, mass):
    """A worker of the pool for one N and one mass."""
    S._speed_init(n, steps, "clean")
    S._W["built_at"] = None


def build_env(n: int, mass: float, steps: int):
    """The N-duck simulator compiled at this box mass (scaling_setup builds it at the config's mass)."""
    from copush.env import CoPushEnv
    return CoPushEnv(S.n_cfg(n, mass=float(mass), noise=S.CLEAN_NOISE, max_steps=steps), split="eval")


def box_weights(env) -> tuple:
    """(box mass now, the box's compile-time inverse weight). The second is 1 / mass only when the simulator was
    compiled at the mass it now has."""
    sim = env.sim
    return float(sim.m.body_mass[sim.box_body]), float(sim.m.body_invweight0[sim.box_body][0])


def check_built_at(env, mass: float) -> float:
    """Stop when the simulator's compiled weight is not the run's mass (the mixed setup of 2026-12-30)."""
    now, inv = box_weights(env)
    if abs(now - mass) > 1e-9 or abs(inv * mass - 1.0) > 1e-6:
        raise RuntimeError(f"box mass {now} kg with compiled inverse weight {inv} (1 / {1 / inv:.4f} kg): the simulator was "
                           f"not built at the run's mass {mass} kg")
    return inv


def _job(job):
    """One open-loop run in a worker, in a simulator built at the run's mass. The run is scaling_setup._speed_job, not a
    copy: it builds a simulator only when the worker has none, so the worker is handed one built at the right mass
    first (one simulator at a time; another mass closes it and builds again). A test checks that at the config mass
    this gives the identical record to S._speed_job alone."""
    mass, _mode, _seed, steps = job
    mass = float(mass)
    t0 = time.time()
    built = S._W.get("env") is None or S._W.get("built_at") != mass
    if built:
        if S._W.get("env") is not None:
            S._W["env"].close()
            S._W["env"] = None
        S._W["env"] = build_env(S._W["n"], mass, steps)
        S._W["poses"] = S.read_json(S.POOL_FILE)["pools"]["checks"]["starts"]
        S._W["built_at"] = mass
    env = S._W["env"]
    r = S._speed_job(job)
    if S._W["env"] is not env:
        raise RuntimeError("scaling_setup._speed_job built its own simulator; the run was not made at the build mass")
    r["box_invweight0"] = round(check_built_at(env, mass), 6)     # after the run: its reset set the run's mass
    r["built_at_mass_kg"] = mass
    r["wall_s"] = round(time.time() - t0, 2)
    r["built_env"] = built
    return r


def measure(pl: dict, n: int, masses: list, steps: int, workers: int) -> list:
    """Every (mass, mode, run) of one N: cached records are read, the rest run in one pool per mass, so a worker
    builds one simulator, at the mass it runs."""
    from copush.memguard import cap_workers
    done = []
    for m in masses:
        m = float(m)
        todo, cached = [], 0
        for md in modes_for(n):
            for s in range(pl["runs"]):
                r = S.read_json(run_file(pl["cache_dir"], n, m, md, s, steps))
                if r is not None and r.get("built_at_mass_kg") == m:
                    done.append(r)
                    cached += 1
                else:
                    todo.append((m, md, s, steps))
        log(pl, f"n={n} mass {m:.2f} kg (simulator built at {m:.2f} kg): {len(todo)} runs to do, {cached} cached "
                f"({len(modes_for(n))} modes, {pl['runs']} runs, {steps} steps)")
        t0 = time.time()
        if todo:
            w = max(1, min(cap_workers(workers), len(todo)))
            with Pool(w, initializer=_init, initargs=(n, steps, m)) as p:
                for i, r in enumerate(p.imap_unordered(_job, todo, chunksize=1), 1):
                    r["n"] = n
                    S.write_json(run_file(pl["cache_dir"], n, r["mass"], r["mode"], r["seed"], steps), r, indent=None)
                    done.append(r)
                    if i % 10 == 0 or i == len(todo):
                        log(pl, f"n={n} mass {m:.2f}: {i}/{len(todo)} runs, {time.time() - t0:.0f} s, last run {r['wall_s']:.1f} s")
    return done


# ── the summary ──────────────────────────────────────────────────────────────

def cell_stats(rs: list) -> dict:
    """One (mass, mode) cell, as scaling_setup's speed summary: mean and standard deviation of the speed over the runs."""
    v = [r["speed_m_step"] for r in rs]
    mean = sum(v) / len(v)
    sd = math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else 0.0
    ended = {}
    for r in rs:
        key = r["ended"] or "ran_all_steps"                # no episode end inside the run (the run's steps ended first)
        ended[key] = ended.get(key, 0) + 1
    return {"runs": len(v), "speed_m_step_mean": round(mean, 6), "speed_m_step_sd": round(sd, 6),
            "speed_mm_step_mean": round(mean * 1000, 3), "speed_mm_step_sd": round(sd * 1000, 3),
            "travel_m_mean": round(sum(r["travel_m"] for r in rs) / len(rs), 4),
            "falls": sum(any(r["fell"]) for r in rs), "ended": ended,
            "steps_mean": round(sum(r["steps"] for r in rs) / len(rs), 2)}


def previous_speeds(n: int, mass: float):
    """The speeds already recorded for this N and mass in results/speeds_n{N}.json (read only), or None."""
    doc = S.read_json(S.SPEED_FILE.format(n=n))
    if not doc:
        return None
    rows = {r["mode"]: r for r in doc["rows"] if abs(r["mass"] - mass) < 1e-9}
    if not rows:
        return None
    return {"file": S.SPEED_FILE.format(n=n), "created": doc.get("created"), "machine": doc.get("machine"),
            "runs_per_cell": doc.get("runs_per_cell"), "seconds": doc.get("seconds"),
            "speed_m_step_mean": {md: r["speed_m_step_mean"] for md, r in rows.items()},
            "speed_m_step_sd": {md: r["speed_m_step_sd"] for md, r in rows.items()}}


def design_summary(n: int, design: str, mass: float, cells: dict, entry: dict) -> dict:
    """One N and design: speeds, the missing-one ratio, the step limits and the window check."""
    v_all = cells["all"]["speed_m_step_mean"]
    held = {md: c["speed_m_step_mean"] for md, c in cells.items() if md != "all"}
    fastest = max(held, key=held.get)
    v_n1 = held[fastest]
    formula = step_limit(v_all, entry["p90"])
    out = {"n": n, "design": design, "mass_kg": mass, "mass_per_duck_kg": round(mass / n, 4),
           "speed_all_m_step": v_all, "speed_all_mm_step": round(v_all * 1000, 3),
           "speed_held_m_step": held, "missing_one_fastest_mode": fastest, "speed_missing_one_m_step": v_n1,
           "speed_missing_one_mm_step": round(v_n1 * 1000, 3),
           "ratio_missing_one_over_all": round(v_n1 / v_all, 4) if v_all > 0 else None,
           "ratio_at_most_half": bool(v_all > 0 and v_n1 / v_all <= HALF_RULE + 1e-9),
           "falls_all": cells["all"]["falls"], "falls_held": sum(c["falls"] for md, c in cells.items() if md != "all"),
           "step_limit_formula": formula, "step_limit_formula_s": round(formula * 0.2, 1) if formula else None,
           "window_formula_limit": window(v_n1, formula, entry["p10"])}
    if design == "design1":
        cfg_limit = config_step_limit(n)
        out["step_limit_config"] = cfg_limit
        out["step_limit_config_s"] = round(cfg_limit * 0.2, 1)
        out["window_config_limit"] = window(v_n1, cfg_limit, entry["p10"])
        out["all_reach_config_limit_m"] = round(v_all * cfg_limit, 4)
        out["all_reach_needed_m"] = round(S.MARGIN_N * entry["p90"], 4)
        out["step_limit_used"] = cfg_limit
    else:
        out["step_limit_used"] = formula
    prev = previous_speeds(n, mass)
    out["previous"] = prev
    if prev and "all" in prev["speed_m_step_mean"]:
        p_all = prev["speed_m_step_mean"]["all"]
        p_held = {md: v for md, v in prev["speed_m_step_mean"].items() if md != "all"}
        p_fast = max(p_held, key=p_held.get) if p_held else None
        out["previous_vs_new"] = {
            "speed_all_m_step": {"previous": p_all, "new": v_all, "new_minus_previous": round(v_all - p_all, 6),
                                 "percent": round(100 * (v_all - p_all) / p_all, 2) if p_all else None},
            "speed_missing_one_m_step": {"previous": p_held.get(p_fast), "previous_mode": p_fast, "new": v_n1, "new_mode": fastest,
                                         "new_minus_previous": round(v_n1 - p_held[p_fast], 6) if p_fast else None},
            "step_limit_formula": {"previous": step_limit(p_all, entry["p90"]), "new": formula}}
    if design == "design1":
        out["built_at_mass_kg_2026_12_30"] = BUILD_MASS_2026_12_30.get(n)
    return out


def remeasured_limits(summary: list) -> list:
    """Per N, at the config mass: the config's step limit, the speed and formula limit now, and the 2026-12-30 ones."""
    rows = []
    for s in summary:
        if s["design"] != "design1":
            continue
        c = s.get("previous_vs_new") or {}
        rows.append({"n": s["n"], "config_mass_kg": s["mass_kg"], "config_step_limit": s["step_limit_config"],
                     "speed_all_m_step_now": s["speed_all_m_step"], "step_limit_formula_now": s["step_limit_formula"],
                     "speed_all_m_step_2026_12_30": (c.get("speed_all_m_step") or {}).get("previous"),
                     "step_limit_formula_2026_12_30": (c.get("step_limit_formula") or {}).get("previous"),
                     "built_at_mass_kg_now": s["mass_kg"], "built_at_mass_kg_2026_12_30": BUILD_MASS_2026_12_30.get(s["n"])})
    return rows


def summarize(pl: dict, records: dict, steps: int, seconds: float, workers: int, wall_s: float) -> dict:
    doc = {"created": str(dt.date.today()), "dry_run": pl["dry_run"], "tag": pl["tag"], "machine": S.machine(),
           "workers": workers, "cpu_count": os.cpu_count(), "seconds": seconds, "steps": steps, "runs_per_cell": pl["runs"],
           "wall_s_this_invocation": round(wall_s, 1), "cache_dir": pl["cache_dir"],
           "designs": {"design1": "current: the mass and step limit in experiments/stage3-scaling/configs/n{N}.yaml",
                       "design2": f"constant load: {LOAD_PER_DUCK_KG:.2f} kg of box per duck, step limit from the formula"},
           "built_at_mass_kg": "every run's simulator is built at the run's mass (in each cell and each cached run); the "
                               "worker checks the box's compile-time weight (body_invweight0) against it before and after the run",
           "method": "scaling_setup._speed_job: every duck full forward, no turn; run s uses seed s and box pose s of the check "
                     "pose pool, ducks docked without noise; speed = travel along the ducks' mean start heading / steps run. "
                     "hold_x = duck x forced to stand still. Missing one = the fastest of the hold modes.",
           "rule": "step_limit = ceil(1.3 x p90 entry distance / N-duck speed); the window holds when the fastest team missing "
                   "one duck covers at most 0.7 x p10 entry distance within the step limit",
           "margins": {"n_ducks": S.MARGIN_N, "n_minus_1": S.MARGIN_N1, "half_rule": HALF_RULE},
           "per_n": {}, "cells": [], "summary": []}
    for n in pl["ns"]:
        entry = entry_quantiles(n)
        masses = design_masses(n)
        doc["per_n"][str(n)] = {"config": S.CFG[n], "masses_kg": masses, "config_step_limit": config_step_limit(n),
                                "entry_m": {k: (round(v, 4) if k != "n_poses" else v) for k, v in entry.items()},
                                "entry_m_from": "the first 200 poses of the test pose pool, for this N's target size"}
        walls = [r["wall_s"] for r in records[n] if "wall_s" in r and not r.get("built_env")]
        first = [r["wall_s"] for r in records[n] if r.get("built_env")]
        doc["per_n"][str(n)]["wall_s_per_run"] = {"mean": round(sum(walls) / len(walls), 2) if walls else None,
                                                  "max": max(walls) if walls else None,
                                                  "first_run_of_a_worker_mean": round(sum(first) / len(first), 2) if first else None}
        for design, mass in masses.items():
            cells = {}
            for md in modes_for(n):
                rs = [r for r in records[n] if abs(r["mass"] - mass) < 1e-9 and r["mode"] == md]
                cells[md] = cell_stats(rs)
                built = sorted({r.get("built_at_mass_kg") for r in rs})
                if built != [mass]:
                    raise RuntimeError(f"n={n} {mass} kg {md}: runs built at {built}, not at the run's mass")
                doc["cells"].append({"n": n, "design": design, "mass_kg": mass, "built_at_mass_kg": mass, "mode": md, **cells[md],
                                     "speed_m_step_runs": [r["speed_m_step"] for r in sorted(rs, key=lambda r: r["seed"])]})
            doc["summary"].append(design_summary(n, design, mass, cells, entry))
    doc["step_limits_remeasured"] = {
        "note": "The 2026-12-30 speeds were measured with the simulator built at an earlier config mass (0.30, 0.60, 1.00, 1.40, "
                "1.80 kg at N = 1 to 5) and the run's mass set at reset, which leaves MuJoCo's compile-time weights at the build "
                "mass; the speeds now are measured with the simulator built at the run's mass. See speed_mismatch_cause.md.",
        "rows": remeasured_limits(doc["summary"])}
    return doc


def _ok(flag) -> str:
    return "holds" if flag else "fails"


def markdown(doc: dict) -> str:
    """The tables a reader needs, from the JSON (speeds in mm per 0.2 s control step)."""
    m = doc["machine"]
    out = ["# Box design comparison: open-loop speeds and step limits", ""]
    if doc["dry_run"]:
        out += [f"**Dry run: {doc['runs_per_cell']} runs per cell. A mechanics check, not a result.**", ""]
    out += [f"Made {doc['created']} by `scripts/rl/box_design.py openloop` (tag `{doc['tag']}`), {doc['runs_per_cell']} runs per cell, "
            f"{doc['seconds']:g} s ({doc['steps']} control steps) per run, {doc['workers']} workers.",
            f"Machine: {m.get('system')} ({m.get('machine')}), python {m.get('python')}, mujoco {m.get('mujoco')}, "
            f"numpy {m.get('numpy')}, onnxruntime {m.get('onnxruntime')}, torch {m.get('torch')}.", "",
            "Every run's simulator is built at the run's box mass (`built_at_mass_kg` in the JSON), and the worker checks the "
            "compiled weight against it. The earlier output, built at the config's mass, is `openloop_mixed_build.md`.", "",
            "Design 1 is the current Stage 3 box (the mass and step limit in the N config). Design 2 is a constant load of "
            f"{LOAD_PER_DUCK_KG:.2f} kg of box per duck. Every duck is commanded full forward with no turn; \"missing one\" is the "
            "fastest of the runs with one duck held still. Speeds are in mm per control step (0.2 s).", "",
            "## Speeds and step limits", "",
            "| N | design | mass | kg per duck | all ducks | missing one (held duck) | ratio | at most half | step limit used | limit from the formula |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for s in doc["summary"]:
        used = (f"{s['step_limit_config']} (config)" if s["design"] == "design1" else f"{s['step_limit_formula']} (formula)")
        out.append(f"| {s['n']} | {s['design'][-1]} | {s['mass_kg']:.2f} kg | {s['mass_per_duck_kg']:.2f} | {s['speed_all_mm_step']:.2f} | "
                   f"{s['speed_missing_one_mm_step']:.2f} ({s['missing_one_fastest_mode'][-1].upper()}) | {s['ratio_missing_one_over_all']} | "
                   f"{'yes' if s['ratio_at_most_half'] else 'no'} | {used} | {s['step_limit_formula']} |")
    out += ["", "## The window: what the team missing one duck covers within the step limit", "",
            "The window holds when that distance is at most 0.7 x the 10th-percentile entry distance.", "",
            "| N | design | step limit | missing one covers | allowed (0.7 x p10) | window |", "|---|---|---|---|---|---|"]
    for s in doc["summary"]:
        rows = ([("config", s["window_config_limit"])] if s["design"] == "design1" else []) + [("formula", s["window_formula_limit"])]
        for name, w in rows:
            out.append(f"| {s['n']} | {s['design'][-1]} | {w['step_limit']} ({name}) | {w['missing_one_reach_m']} m | {w['allowed_m']} m | {_ok(w['window_ok'])} |")
    out += ["", "Entry distances (m) of the first 200 test poses: " +
            "; ".join(f"N = {n}: p10 {v['entry_m']['p10']}, p50 {v['entry_m']['p50']}, p90 {v['entry_m']['p90']}" for n, v in doc["per_n"].items()) + ".",
            "", "## Step limits from the re-measured speeds", "",
            "At each N's config mass: the step limit in the config, the all-duck speed measured now and the limit the formula "
            "gives from it, and the speed recorded on 2026-12-30 (`experiments/stage3-scaling/results/speeds_n{N}.json`) with the "
            "limit it gave.", "",
            "| N | config mass | config limit | all ducks now | formula limit now | all ducks 2026-12-30 | limit it gave | simulator built at, 2026-12-30 |",
            "|---|---|---|---|---|---|---|---|"]
    mm = lambda v: "-" if v is None else f"{v * 1000:.2f}"                    # noqa: E731
    dash = lambda v, f="{}": "-" if v is None else f.format(v)                # noqa: E731
    for r in doc["step_limits_remeasured"]["rows"]:
        out.append(f"| {r['n']} | {r['config_mass_kg']:.2f} kg | {r['config_step_limit']} | {mm(r['speed_all_m_step_now'])} | "
                   f"{r['step_limit_formula_now']} | {mm(r['speed_all_m_step_2026_12_30'])} | {dash(r['step_limit_formula_2026_12_30'])} | "
                   f"{dash(r['built_at_mass_kg_2026_12_30'], '{:.2f} kg')} |")
    out += ["", "Cause of the difference: the 2026-12-30 runs were made with the simulator built at an earlier config mass (0.30, "
            "0.60, 1.00, 1.40, 1.80 kg at N = 1 to 5) and the run's mass set at reset, which leaves MuJoCo's compile-time weights "
            "at the build mass. Now the simulator is built at the run's mass. The reproduction is in `speed_mismatch_cause.md`."]
    out += ["", "## Every cell", "",
            "| N | design | mass | mode | runs | speed mean (mm/step) | sd | speed mean (m/step) | sd | travel mean (m) | falls | how the runs ended |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in doc["cells"]:
        ends = ", ".join(f"{k} {v}" for k, v in sorted(c["ended"].items()))
        out.append(f"| {c['n']} | {c['design'][-1]} | {c['mass_kg']:.2f} kg | {c['mode']} | {c['runs']} | {c['speed_mm_step_mean']:.3f} | "
                   f"{c['speed_mm_step_sd']:.3f} | {c['speed_m_step_mean']:.6f} | {c['speed_m_step_sd']:.6f} | {c['travel_m_mean']:.4f} | "
                   f"{c['falls']} | {ends} |")
    out += ["", "\"timeout\" means the run reached its last step (the run's own step count is its limit); \"fell\" or \"box lost\" "
            "means it ended early, and the speed is then travel divided by the steps that ran.", ""]
    return "\n".join(out)


# ── the command ──────────────────────────────────────────────────────────────

def cmd_openloop(args) -> int:
    pl = plan(args)
    check_outputs(pl)
    steps = int(round(args.seconds / 0.2))
    pool_size = len(S.read_json(S.POOL_FILE)["pools"]["checks"]["starts"])
    if pl["runs"] > pool_size:
        sys.exit(f"--runs {pl['runs']} is more than the {pool_size} poses of the check pose pool")
    log(pl, f"openloop: N {pl['ns']}, {pl['runs']} runs per cell, {steps} steps, {args.workers} workers, cache {pl['cache_dir']}"
            f"{' (dry run)' if pl['dry_run'] else ''}")
    t0 = time.time()
    records = {}
    for n in pl["ns"]:
        records[n] = measure(pl, n, sorted(set(design_masses(n).values())), steps, args.workers)
    doc = summarize(pl, records, steps, args.seconds, args.workers, time.time() - t0)
    S.write_json(pl["out_json"], doc)
    with open(S.rp(pl["out_md"]), "w") as f:
        f.write(markdown(doc))
    for s in doc["summary"]:
        wf = s["window_formula_limit"]
        extra = ""
        if s["design"] == "design1":
            wc = s["window_config_limit"]
            extra = f", config limit {s['step_limit_config']} (missing one covers {wc['missing_one_reach_m']} of {wc['allowed_m']} m, window {_ok(wc['window_ok'])})"
        log(pl, f"  n={s['n']} {s['design']} {s['mass_kg']:.2f} kg: all {s['speed_all_mm_step']:.2f} mm/step, missing one "
                f"{s['speed_missing_one_mm_step']:.2f} ({s['missing_one_fastest_mode']}), ratio {s['ratio_missing_one_over_all']}, "
                f"formula limit {s['step_limit_formula']} (missing one covers {wf['missing_one_reach_m']} of {wf['allowed_m']} m, "
                f"window {_ok(wf['window_ok'])}){extra}")
    log(pl, f"wrote {pl['out_json']} and {pl['out_md']} ({time.time() - t0:.0f} s)")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("openloop",))
    p.add_argument("--ns", type=int, nargs="+", choices=(1, 2, 3, 4, 5), default=None,
                   help="team sizes (default 4 5; a dry run 4). 1 to 3 are for re-measuring the current speeds; at N = 2 both designs are 0.60 kg")
    p.add_argument("--runs", type=int, default=10, help="runs per (N, mass, mode) cell; run s uses seed s and pose s")
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--workers", type=int, default=1, help="worker processes, one simulator each (about 1 GB)")
    p.add_argument("--tag", default="built-at-mass", help="cache folder name under runs/stage3-scaling/box-design/")
    p.add_argument("--out", default=DEFAULT_OUT, help="the JSON output; a Markdown table is written beside it")
    p.add_argument("--dry-run", action="store_true", help="2 runs per cell, N = 4 unless --ns, tag suffixed -dry, output in the run folder")
    return p


def main() -> int:
    args = parser().parse_args()
    args.workers = max(1, args.workers)
    return cmd_openloop(args)


if __name__ == "__main__":
    sys.exit(main())
