#!/usr/bin/env python3
"""Stage 3 shared setup: N ducks on one box. Measurements, per-N check and test sets, smoke tests (no training).

    scripts/rl.sh scripts/rl/scaling_setup.py spacing                      # two ducks: duck-duck contacts vs spacing
    scripts/rl.sh scripts/rl/scaling_setup.py speed --n 3 --masses 0.8 0.9 1.0 --runs 10 --workers 2
    scripts/rl.sh scripts/rl/scaling_setup.py poses                        # the shared pool of box poses (once)
    scripts/rl.sh scripts/rl/scaling_setup.py limits --n 3                 # step limit and the N vs N-1 window per mass
    scripts/rl.sh scripts/rl/scaling_setup.py sets --n 3                   # the N-duck check and test sets (filtered)
    /usr/bin/python3 scripts/rl/scaling_setup.py turnlimit                 # N = 3 to 5 (constant load): limit with turning time
    scripts/rl.sh scripts/rl/scaling_setup.py replay2                      # N = 2 reproduces h3 s1 episodes exactly
    scripts/rl.sh scripts/rl/scaling_setup.py smoke --n 3                  # 5 random + 5 student episodes, a GIF
    scripts/rl.sh scripts/rl/scaling_setup.py nminus1 --n 3 --policy P     # the N-1 test on the check set (any policy)

Every number this writes goes to experiments/stage3-scaling/results/ (small JSON); per-run caches go to
runs/stage3-scaling/. The per-N configs are experiments/stage3-scaling/configs/n{N}.yaml; their `scaling` block holds
the chosen spacing, box size, mass and step limit, and the tests check that the config resolves to them.

Open-loop speed: every duck at full forward command (action +1 = 0.30 m/s, no turn) from the nominal in-contact start
with L2 duck start noise (one seed per run), for `seconds` (10 s = 50 env steps); the box's travel along its start
push direction divided by the steps is the speed in m per env step (as h1 / h2 / h3 measured it). "N-1 ducks" = the
same with one duck held still (stand-still action on velstand), each duck in turn; the fastest held-duck choice is
the one the step-limit rule and the start filter use (the most favourable case for N-1 ducks).

Step limit per N (the two-duck rule of h1 / h3, generalized): the smallest number of steps in which N ducks at their
open-loop speed cover 1.3 x the 90th-percentile entry distance of the test poses, AND N-1 ducks cover at most 0.7 x
the 10th-percentile entry distance in that time. A mass has a usable window when both hold.

Since 2027-01-01 N = 3, 4 and 5 use the constant-load box (0.30 kg of box per duck, as N = 2; the configs say
`scaling.design: constant_load`): no N-1 window and no N-1 start filter (a team missing one duck can sometimes finish;
held-still results are reported as a cost), and the step limit counts turning time too (`turnlimit`):
ceil(1.3 x (p90 entry distance / N-duck speed + p90 turn needed / turn rate)), speeds and turn rates measured with the
simulator built at the mass (experiments/stage3-scaling/box-design/results/openloop.json and turn_rate.json). The
earlier boxes are in experiments/stage3-scaling/configs/superseded/ and experiments/test_sets/superseded/design1/.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import math
import os
import platform
import subprocess
import sys
import time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

from copush.config import load_config  # noqa: E402
from copush.experiments import load_stage, load_test_set, make_test_set, target_entry_m  # noqa: E402

E = "experiments/stage3-scaling"
RES = f"{E}/results"
RUN = "runs/stage3-scaling"
CFG = {n: f"{E}/configs/n{n}.yaml" for n in range(1, 6)}
POOL_FILE = f"{RES}/pose_pool.json"
SPEED_FILE = f"{RES}/speeds_n{{n}}.json"
LIMITS_FILE = f"{RES}/limits_n{{n}}.json"
TURN_LIMITS_FILE = f"{RES}/limits_constant_load.json"
OPENLOOP_FILE = f"{E}/box-design/results/openloop.json"     # speeds with the simulator built at each mass (box_design.py)
TURN_RATE_FILE = f"{E}/box-design/results/turn_rate.json"   # turn rates with the simulator built at each mass (box_turn_rate.py)
LOAD_PER_DUCK_KG = 0.30
TURN_STEER = "toward"                                       # the steering sign that rotates the box toward the target
SETS = {"checks": f"experiments/test_sets/stage3_n{{n}}_checks.json",
        "clean": f"experiments/test_sets/stage3_n{{n}}_clean_200.json",
        "L2": f"experiments/test_sets/stage3_n{{n}}_L2_200.json"}
STUDENT = "runs/stage2-nopartner-n1/s1/best.zip"          # the Stage 2 student checkpoint that exists now (own view, history 4)
H3_S1 = "runs/d2-heavybox-h3/s1/best.zip"
CLEAN_NOISE = {"duck_heading_std_deg": 0.0, "duck_spacing_std_m": 0.0, "duck_setback_std_m": 0.0}
L2_NOISE = {"duck_heading_std_deg": 15, "duck_heading_limit_deg": 30, "duck_spacing_std_m": 0.04, "duck_spacing_limit_m": 0.08,
            "duck_setback_std_m": 0.02, "duck_setback_back_limit_m": 0.06, "duck_setback_forward_limit_m": 0.01}
STAGE1_RANGE = {"enabled": True, "dx": 0.15, "dy": 0.15, "dyaw": 45.0, "scale": 1.0, "hard_frac": 0.0, "hard_min_dyaw": 15.0}
NOMINAL_BOX = {"x": 0.35, "y": 0.0, "yaw": 90.0}
POOL_SEEDS = {"checks": 20261230, "tests": 20261231}
POOL_SIZE = 320
EPISODE_SEED0 = {"checks": 20000, "clean": 10000, "L2": 10000}
MARGIN_N, MARGIN_N1 = 1.30, 0.70
_W: dict = {}


def rp(p: str) -> str:
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def read_json(p):
    p = rp(p)
    return json.load(open(p)) if os.path.exists(p) else None


def write_json(p, doc, indent=1):
    os.makedirs(os.path.dirname(rp(p)), exist_ok=True)
    with open(rp(p), "w") as f:
        json.dump(doc, f, indent=indent)


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    os.makedirs(rp(RUN), exist_ok=True)
    open(rp(os.path.join(RUN, "progress.log")), "a").write(line + "\n")


def machine() -> dict:
    out = {"machine": platform.machine(), "system": platform.platform(), "python": platform.python_version()}
    for mod in ("mujoco", "stable_baselines3", "numpy", "onnxruntime", "torch"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:                                                  # noqa: BLE001
            out[mod] = None
    return out


def swap_status() -> dict:
    """macOS swap and disk: refuse simulation when the machine is about to run out (a Stage 2 run may be training)."""
    try:
        txt = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
        used = float(txt.split("used = ")[1].split("M")[0]) / 1024
        total = float(txt.split("total = ")[1].split("M")[0]) / 1024
    except Exception:                                                      # noqa: BLE001
        used = total = float("nan")
    st = os.statvfs(ROOT)
    return {"swap_used_gb": used, "swap_total_gb": total, "disk_free_gb": st.f_bavail * st.f_frsize / 1e9}


def guard(args) -> None:
    s = swap_status()
    log(f"memory: swap {s['swap_used_gb']:.1f} of {s['swap_total_gb']:.1f} GB used, disk free {s['disk_free_gb']:.1f} GB")
    if not args.force and s["disk_free_gb"] < args.min_disk_gb:
        sys.exit(f"disk free {s['disk_free_gb']:.1f} GB is under {args.min_disk_gb} GB; swap cannot grow. --force to run anyway")


# ── configs ──────────────────────────────────────────────────────────────────

def n_cfg(n: int, mass=None, noise=None, max_steps=None, extra=None, config=None) -> dict:
    """The resolved N-duck config (experiments/stage3-scaling/configs/nN.yaml), optionally at another mass, with the
    L2 duck start noise (noise=L2_NOISE) or none (noise=None keeps the config's), another step limit, more overrides.
    config: another stage file to load instead of nN.yaml (a box-shape variant, configs/variants/n3-a.yaml); it must
    be an N-duck config."""
    _, cfg = load_stage(config or CFG[n])
    if cfg["env"]["n_ducks"] != n:
        raise ValueError(f"{config or CFG[n]} is a {cfg['env']['n_ducks']}-duck config, not {n}")
    if mass is not None:
        cfg["box"]["mass"] = float(mass)
    if noise is not None:
        cfg["start_noise"].update(noise)
    if max_steps is not None:
        cfg["env"]["max_steps"] = int(max_steps)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    cfg["env"]["stand_still"] = {**cfg["env"]["stand_still"], "enabled": True}
    return cfg


def scaling_block(n: int, config=None) -> dict:
    return load_stage(config or CFG[n])[0]["scaling"]


# ── one episode, any N, any mode ──────────────────────────────────────────────

def held_pairs(env, mode: str) -> list:
    """Which action pairs are forced to stand still: "all" none, "hold_a" duck A, ..."""
    if mode == "all":
        return []
    d = "duck_" + mode.split("_")[1]
    return [env.ducks.index(d)]


def run_episode(env, act, start, seed, mode="all", options_extra=None):
    opts = {"box": start, **(options_extra or {})}
    obs, _ = env.reset(seed=seed, options=opts)
    held = held_pairs(env, mode)
    while True:
        a = __import__("numpy").array(act(obs), dtype="float32").reshape(-1)
        for k in held:
            a[2 * k], a[2 * k + 1] = -1.0, 0.0                              # stand-still action: vx 0, no turn
        obs, _, te, tr, info = env.step(a)
        if te or tr:
            return info["episode_stats"]


def record(es: dict, start: dict, k: int) -> dict:
    nn = lambda x: None if x is None or x != x else round(float(x), 4)      # noqa: E731
    return {"k": k, "id": start["id"], "reason": es["reason"], "success": es["reason"] == "success",
            "success_overlap": bool(es["success_overlap"]), "success_centre": bool(es["success_centre"]),
            "steps": int(es["steps"]), "final_overlap": round(es["final_overlap"], 4),
            "contact_share": [nn(es["contact_share"][d]) for d in es["contact_share"]],
            "min_contact_share": nn(es["min_contact_share"]), "cooperative": bool(es["cooperative"]),
            "cooperative_threshold": es["cooperative_threshold"],
            "contact_impulse": [round(v, 3) for v in es["contact_impulse"].values()],
            "fell": [bool(v) for v in es["fell"].values()], "final_dist": round(es["final_dist"], 4),
            "final_yaw_deg": round(es["final_yaw_deg"], 3), "mass": es["mass"], "max_steps": es["max_steps"],
            "n_ducks": es["n_ducks"]}


# ── spacing ──────────────────────────────────────────────────────────────────

def duck_duck_contacts(sim) -> int:
    """Contacts right now between geoms of two different ducks."""
    d, n = sim.d, 0
    for ci in range(d.ncon):
        g1, g2 = int(d.contact.geom[ci][0]), int(d.contact.geom[ci][1])
        o1, o2 = sim.geom_owner.get(g1), sim.geom_owner.get(g2)
        if o1 and o2 and o1[0] != o2[0]:
            n += 1
    return n


def cmd_spacing(args) -> int:
    """Two ducks on the standard box, push_forward for 4 s at each spacing, clean and with L2 noise (10 seeds):
    control steps with any duck-duck contact, and falls. Writes results/spacing.json."""
    from copush.env import CoPushEnv, cmd_to_action
    guard(args)
    out = {"created": str(dt.date.today()), "machine": machine(), "seconds": 4.0, "noise": "clean and L2", "rows": []}
    for sp in args.spacings:
        for noise_name, noise, seeds in (("clean", {}, [0]), ("L2", L2_NOISE, list(range(10)))):
            cfg = load_config(overrides={"env": {"contact_spacing": float(sp), "layout": "overnight",
                                                 "stand_still": {"enabled": True, "vx_threshold": 0.02}},
                                         "layouts": {"overnight": {"start_mode": "in_contact", "target": {"x": 0.95, "y": -0.3, "yaw": 90}}},
                                         "start_noise": noise})
            env = CoPushEnv(cfg, split="eval")
            hits, falls, steps_hit, gaps = 0, 0, 0, []
            for seed in seeds:
                env.reset(seed=10000 + seed, options={"box": NOMINAL_BOX})
                st = env.state
                gaps.append(math.dist(st["duck_a"]["position"], st["duck_b"]["position"]))
                cnt = [0, 0]
                env.frame_hook = lambda st_, _r, cnt=cnt: cnt.__setitem__(0, cnt[0] + (duck_duck_contacts(env.sim) > 0)) or cnt.__setitem__(1, cnt[1] + 1)
                a = cmd_to_action(0.3, 0.0, 0.3, 0.0)
                for _ in range(int(round(4.0 / env.dt))):
                    _, _, te, tr, info = env.step(a)
                    if te or tr:
                        break
                env.frame_hook = None
                hits += int(cnt[0] > 0)
                steps_hit += cnt[0]
                falls += int(any(env.fell.values()))  # episode_stats only exists at episode end; 4 s stops early
            row = {"spacing_m": float(sp), "noise": noise_name, "runs": len(seeds), "runs_with_duck_contact": hits,
                   "control_steps_with_duck_contact": steps_hit, "falls": falls, "start_gap_m": [round(g, 4) for g in gaps]}
            out["rows"].append(row)
            log(f"spacing {sp:.2f} {noise_name}: {hits}/{len(seeds)} runs with duck-duck contact ({steps_hit} control steps), {falls} falls")
            env.close()
    write_json(f"{RES}/spacing.json", out)
    return 0


# ── open-loop speed ───────────────────────────────────────────────────────────

def _speed_init(n, mass_steps, noise="clean"):
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(n=n, env=None, mass_steps=mass_steps, noise=noise)


def _speed_job(job):
    """One open-loop run: (mass, mode, seed) -> travel along the push direction per step, over `steps` env steps."""
    import numpy as np
    from copush.env import CoPushEnv
    mass, mode, seed, steps = job
    n = _W["n"]
    noisy = _W["noise"] == "L2"
    if _W["env"] is None:
        _W["env"] = CoPushEnv(n_cfg(n, noise=(L2_NOISE if noisy else CLEAN_NOISE), max_steps=steps), split="eval")
        _W["poses"] = read_json(POOL_FILE)["pools"]["checks"]["starts"]
    env = _W["env"]
    # clean: run k pushes from box pose k of the check pool (ducks docked without noise); L2: the nominal box pose with
    # the L2 start noise drawn from the run's seed (the 2026-12-30 first pass; open-loop pushing with heading noise
    # stalls after about 2 s in most runs, so it measures how soon the ducks lose the box, not their speed)
    pose = NOMINAL_BOX if noisy else {k: _W["poses"][seed][k] for k in ("x", "y", "yaw")}
    obs, _ = env.reset(seed=seed, options={"box": pose, "mass": mass, "max_steps": steps})
    st = env.state
    bx, by = st["box"]["position"]
    # travel is measured along the ducks' mean facing direction at the start (the push direction), not toward the goal
    yaws = [st[d]["yaw"] for d in env.ducks]
    u = np.array([sum(math.cos(y) for y in yaws), sum(math.sin(y) for y in yaws)])
    u /= np.linalg.norm(u)
    p0 = np.array([bx, by])
    held = held_pairs(env, mode)
    travel, reason = [], None
    a = np.ones(2 * n, dtype=np.float32)
    a[1::2] = 0.0
    for k in held:
        a[2 * k], a[2 * k + 1] = -1.0, 0.0
    for _ in range(steps):
        obs, _, te, tr, info = env.step(a)
        p = np.array(env.state["box"]["position"])
        travel.append(float((p - p0) @ u))
        if te or tr:
            reason = info["episode_stats"]["reason"]
            break
    k = len(travel)
    return {"mass": mass, "mode": mode, "seed": seed, "steps": k, "travel_m": round(travel[-1], 5),
            "speed_m_step": round(travel[-1] / k, 6), "ended": reason, "fell": [bool(v) for v in env.fell.values()],
            "travel_by_step": [round(x, 4) for x in travel]}


def cmd_speed(args) -> int:
    n = args.n
    guard(args)
    steps = int(round(args.seconds / 0.2))
    modes = ["all"] + [f"hold_{d[-1]}" for d in __import__("copush.sim", fromlist=["duck_names"]).duck_names(n)]
    tag = "" if args.noise == "clean" else f"_{args.noise}"
    cache = rp(f"{RUN}/speed_n{n}{tag}.json")
    done = read_json(cache) or {}
    jobs = [(float(m), md, s, steps) for m in args.masses for md in modes for s in range(args.runs)
            if f"{float(m):.3f}|{md}|{s}" not in done]
    log(f"speed n={n}: {len(jobs)} runs to do ({len(done)} cached), masses {args.masses}, modes {modes}, {args.runs} seeds, {steps} steps")
    t0 = time.time()
    if jobs:
        from copush.memguard import cap_workers
        with Pool(cap_workers(args.workers), initializer=_speed_init, initargs=(n, steps, args.noise)) as p:
            for r in p.imap_unordered(_speed_job, jobs, chunksize=1):
                done[f"{r['mass']:.3f}|{r['mode']}|{r['seed']}"] = r
                write_json(cache, done, indent=None)
    log(f"speed n={n}: done in {time.time() - t0:.0f} s")
    # summary per (mass, mode): mean and sd of the speed, falls, ends
    rows = {}
    for r in done.values():
        rows.setdefault((r["mass"], r["mode"]), []).append(r)
    summ = []
    for (m, md), rs in sorted(rows.items()):
        v = [r["speed_m_step"] for r in rs]
        mean = sum(v) / len(v)
        sd = math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else 0.0
        summ.append({"mass": m, "mode": md, "runs": len(v), "speed_m_step_mean": round(mean, 6), "speed_m_step_sd": round(sd, 6),
                     "speed_m_s_mean": round(mean / 0.2, 5), "travel_m_mean": round(sum(r["travel_m"] for r in rs) / len(rs), 4),
                     "falls": sum(any(r["fell"]) for r in rs), "ended": {e: sum(r["ended"] == e for r in rs) for e in {r["ended"] for r in rs}}})
    doc = {"n": n, "created": str(dt.date.today()), "machine": machine(), "seconds": args.seconds, "steps": steps,
           "runs_per_cell": args.runs, "config": CFG[n], "rows": summ,
           "noise": ("none: run k pushes from box pose k of the check pool, ducks docked cleanly; travel along the ducks' "
                     "mean start heading" if args.noise == "clean" else
                     "L2 duck start noise at the nominal box pose, one draw per run; travel along the ducks' mean start heading")}
    write_json(SPEED_FILE.format(n=n).replace(".json", f"{tag}.json"), doc)
    for r in summ:
        log(f"  mass {r['mass']:.2f} {r['mode']:>6}: {r['speed_m_step_mean']:.5f} m/step (sd {r['speed_m_step_sd']:.5f}), "
            f"travel {r['travel_m_mean']:.3f} m, falls {r['falls']}, ends {r['ended']}")
    return 0


# ── the shared pose pool and the step limits ─────────────────────────────────

def cmd_poses(args) -> int:
    """The pool of box poses shared by every N: a Latin hypercube of POOL_SIZE over stage 1's range per kind (checks,
    tests), drawn once with its own seed. Written once; refuses to overwrite."""
    if os.path.exists(rp(POOL_FILE)) and not args.force:
        print(f"{POOL_FILE} exists (a pool is drawn once)")
        return 1
    cfg = load_config(overrides={"env": {"box_start": STAGE1_RANGE}, "box": NOMINAL_BOX})
    doc = {"created": str(dt.date.today()), "range": STAGE1_RANGE, "nominal_box": NOMINAL_BOX, "size": POOL_SIZE,
           "target": {"x": 0.95, "y": -0.3, "yaw": 90},
           "note": "Box poses (x, y in m, yaw in deg) shared by every N of Stage 3: per N, the first poses of a pool that pass "
                   "the N-1 filter are kept, in pool order, until 200. The target pose is the overnight layout's, as the heavy sets.",
           "pools": {k: {"rng_seed": s, "starts": make_test_set(cfg, POOL_SIZE, s)} for k, s in POOL_SEEDS.items()}}
    pc = {(s["x"], s["y"], s["yaw"]) for s in doc["pools"]["checks"]["starts"]}
    pt = {(s["x"], s["y"], s["yaw"]) for s in doc["pools"]["tests"]["starts"]}
    assert not (pc & pt), "the check and test pools share a pose; change a seed"
    write_json(POOL_FILE, doc)
    print(f"wrote {POOL_FILE}: {POOL_SIZE} check and {POOL_SIZE} test poses")
    return 0


def entry_distances(n: int, kind: str) -> list:
    """target_entry_m of every pose of a pool, for N's target size."""
    cfg = load_stage(CFG[n])[1]
    tg = dict(cfg["layouts"][cfg["env"]["layout"]]["target"])
    pool = read_json(POOL_FILE)["pools"][kind]["starts"]
    return [target_entry_m(s, tg, cfg["target"]["size"]) for s in pool]


def quantile(xs, q):
    s = sorted(xs)
    i = (len(s) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


def cmd_limits(args) -> int:
    """From speeds_n{N}.json and the pose pool: per mass, N ducks' speed, the fastest N-1 configuration, the step limit the
    N-duck margin asks for, the N-1 reach in that time, and whether the window holds. Writes limits_n{N}.json."""
    n = args.n
    sp = read_json(SPEED_FILE.format(n=n))
    if not sp:
        sys.exit(f"run `speed --n {n}` first")
    d = entry_distances(n, "tests")[:200]
    d10, d90 = quantile(d, 0.10), quantile(d, 0.90)
    by = {}
    for r in sp["rows"]:
        by.setdefault(r["mass"], {})[r["mode"]] = r
    rows = []
    for m, modes in sorted(by.items()):
        v_n = modes["all"]["speed_m_step_mean"]
        held = {k: v["speed_m_step_mean"] for k, v in modes.items() if k != "all"}
        v_n1_mode = max(held, key=held.get) if held else None
        v_n1 = held[v_n1_mode] if held else 0.0
        limit = int(math.ceil(MARGIN_N * d90 / v_n)) if v_n > 0 else None
        reach_n1 = v_n1 * limit if limit else None
        ok = limit is not None and reach_n1 <= MARGIN_N1 * d10 + 1e-9
        rows.append({"mass": m, "speed_n_m_step": v_n, "speed_n_minus_1_m_step": v_n1, "n_minus_1_fastest_when_held": v_n1_mode,
                     "ratio_n_minus_1_over_n": round(v_n1 / v_n, 4) if v_n > 0 else None,
                     "step_limit": limit, "limit_s": (limit * 0.2 if limit else None),
                     "n_reach_m": round(v_n * limit, 4) if limit else None, "n_minus_1_reach_m": round(reach_n1, 4) if limit else None,
                     "n_minus_1_reach_limit_m": round(MARGIN_N1 * d10, 4), "window_ok": bool(ok),
                     "falls_n": modes["all"]["falls"], "falls_n_minus_1": sum(v["falls"] for k, v in modes.items() if k != "all")})
    ok_masses = [r["mass"] for r in rows if r["window_ok"]]
    doc = {"n": n, "created": str(dt.date.today()), "entry_m": {"p10": round(d10, 4), "p50": round(quantile(d, 0.5), 4), "p90": round(d90, 4),
                                                                "n_poses": len(d)},
           "margins": {"n_ducks": MARGIN_N, "n_minus_1": MARGIN_N1},
           "rule": "step_limit = ceil(1.3 x p90 entry distance / N-duck speed); window ok when the fastest N-1 configuration covers "
                   "at most 0.7 x p10 in that time",
           "rows": rows, "masses_with_window": ok_masses}
    if n == 1:
        doc["note"] = "N = 1: no N-1 case (the rule's second half is empty); the step limit alone is reported"
    write_json(LIMITS_FILE.format(n=n), doc)
    print(f"n={n}: entry p10 {d10:.3f} p50 {quantile(d, 0.5):.3f} p90 {d90:.3f} m")
    for r in rows:
        print(f"  mass {r['mass']:.2f}: N {r['speed_n_m_step']:.5f} m/step, N-1 {r['speed_n_minus_1_m_step']:.5f} ({r['n_minus_1_fastest_when_held']}), "
              f"ratio {r['ratio_n_minus_1_over_n']}, limit {r['step_limit']} steps, N-1 reach {r['n_minus_1_reach_m']} vs {r['n_minus_1_reach_limit_m']} m, "
              f"window {'OK' if r['window_ok'] else 'no'}")
    print(f"  masses with a window: {ok_masses}")
    return 0


def constant_load(n: int) -> bool:
    return scaling_block(n).get("design") == "constant_load"


def turn_limit(speed_m_step: float, entry_p90_m: float, turn_p90_deg: float, rate_deg_s: float) -> dict:
    """The step limit from straight travel plus turning time, with the 30% margin on both."""
    straight = entry_p90_m / speed_m_step
    turning = turn_p90_deg / (rate_deg_s * 0.2)
    return {"straight_steps": round(straight, 2), "turning_steps": round(turning, 2),
            "step_limit": int(math.ceil(MARGIN_N * (straight + turning))),
            "step_limit_straight_only": int(math.ceil(MARGIN_N * straight))}


def cmd_turnlimit(args) -> int:
    """For every constant-load N: the step limit from the all-duck open-loop speed and the scripted controller's turn
    rate (both measured with the simulator built at the mass), the p90 entry distance and the p90 size of the turn
    needed over the N clean test set. Writes results/limits_constant_load.json; the configs must hold these limits
    (tests/test_scaling.py)."""
    from copush.angles import turn_needed_deg
    ol, tr = read_json(OPENLOOP_FILE), read_json(TURN_RATE_FILE)
    doc = {"created": str(dt.date.today()), "margin": MARGIN_N, "load_per_duck_kg": LOAD_PER_DUCK_KG,
           "rule": "step_limit = ceil(1.3 x (p90 entry distance / N-duck speed + p90 turn needed / (turn rate x 0.2 s)))",
           "speeds_from": OPENLOOP_FILE, "turn_rates_from": TURN_RATE_FILE, "turn_rate_steer": TURN_STEER,
           "note": "speeds: 10 open-loop runs of 10 s; turn rates: the scripted push controller on 10 big-turn starts, 10 s each; "
                   "both with the simulator built at the mass (never a mass set at reset). p90s over the 200 starts of the N "
                   "clean test set.", "rows": []}
    for n in range(1, 6):
        if not constant_load(n):
            continue
        sc = scaling_block(n)
        mass = round(LOAD_PER_DUCK_KG * n, 4)
        if abs(sc["mass_kg"] - mass) > 1e-9:
            sys.exit(f"n{n}.yaml says constant_load but its mass is {sc['mass_kg']}, not {mass}")
        sp = next(r for r in ol["summary"] if r["n"] == n and abs(r["mass_kg"] - mass) < 1e-9)
        rt = next(r for r in tr["limits"] if r["n"] == n and abs(r["mass_kg"] - mass) < 1e-9)
        rate = rt["by_steer"][TURN_STEER]["rate_deg_s_mean"]
        clean = read_json(SETS["clean"].format(n=n))
        cfg = load_stage(CFG[n])[1]
        tg = dict(cfg["layouts"][cfg["env"]["layout"]]["target"])
        entry = [target_entry_m(s, tg, cfg["target"]["size"]) for s in clean["starts"]]
        turn = [abs(turn_needed_deg(s, clean["target"])) for s in clean["starts"]]
        e90, t90 = quantile(entry, 0.90), quantile(turn, 0.90)
        row = {"n": n, "mass_kg": mass, "speed_all_m_step": sp["speed_all_m_step"], "turn_rate_deg_s": round(rate, 5),
               "entry_p90_m": round(e90, 4), "turn_p90_deg": round(t90, 3), **turn_limit(sp["speed_all_m_step"], e90, t90, rate),
               "config_step_limit": int(sc["step_limit"]), "set": SETS["clean"].format(n=n)}
        row["limit_s"] = round(row["step_limit"] * 0.2, 1)
        doc["rows"].append(row)
        print(f"n={n} {mass:.2f} kg: speed {sp['speed_all_m_step'] * 1000:.2f} mm/step, turn rate {rate:.2f} deg/s, p90 entry {e90:.4f} m, "
              f"p90 turn {t90:.1f} deg -> {row['straight_steps']} + {row['turning_steps']} steps, limit {row['step_limit']} "
              f"(straight only {row['step_limit_straight_only']}); config has {row['config_step_limit']}")
    write_json(TURN_LIMITS_FILE, doc)
    return 0


# ── per-N check and test sets ────────────────────────────────────────────────

def _touch_init(n, noise, config=None):
    """config: the stage file of a box-shape variant (None = nN.yaml). It is passed to every worker here because a
    worker process imports this module afresh and would not see a path set in the parent."""
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(n=n, noise=noise, env=None, config=config)


def _touch_job(job):
    """push_forward for 5 env steps from a start: each duck's contact time in that 1 s (the make rule: all > 0)."""
    from copush.env import CoPushEnv, baseline
    start, seed = job
    if _W["env"] is None:
        _W["env"] = CoPushEnv(n_cfg(_W["n"], noise=_W["noise"], config=_W.get("config")), split="eval")
    env = _W["env"]
    act = baseline("push_forward", env)
    obs, _ = env.reset(seed=seed, options={"box": start})
    touch = {d: 0.0 for d in env.ducks}
    for _ in range(5):
        obs, _, te, tr, info = env.step(act(obs))
        for d in touch:
            touch[d] += info["contact_time"][d]
        if te or tr:
            break
    return start["id"], touch, env.start_resamples


def cmd_sets(args) -> int:
    """Per N: walk the pool in order, drop poses the fastest N-1 configuration could finish within the step limit
    (entry distance <= its reach), keep the first 200 that pass and that every duck touches within 1 s of push_forward
    (clean and with L2 noise, checked separately), and write the three set files."""
    guard(args)
    return build_sets(args.n, args.workers, args.force)


def build_sets(n: int, workers: int, force: bool = False, config=None, paths=None, kinds=None, tag=None, extra=None) -> int:
    """cmd_sets for N. With the defaults it builds the three N sets from nN.yaml, as before. For a box-shape variant:
    config = its stage file, paths = {kind: set file} (instead of SETS), kinds = which of checks / clean / L2 to build,
    tag = the name in the set's `stage` field (default nN), extra = more fields for the set file."""
    cfg_path = config or CFG[n]
    set_path = lambda kind: (paths or SETS)[kind].format(n=n)               # noqa: E731
    sc = scaling_block(n, config)
    no_filter = sc.get("design") == "constant_load"                         # constant load: no N-1 start filter
    if no_filter:
        row = {"step_limit": int(sc["step_limit"]), "speed_n_minus_1_m_step": None, "n_minus_1_fastest_when_held": None}
    else:
        lim = read_json(LIMITS_FILE.format(n=n))
        row = next((r for r in lim["rows"] if abs(r["mass"] - sc["mass_kg"]) < 1e-9), None)
    if row is None:
        sys.exit(f"limits_n{n}.json has no row for the config's mass {sc['mass_kg']}; run speed and limits at it")
    # the filter uses the step limit the config actually runs with (N = 2 keeps today's 130, not the rule's number);
    # reach = the fastest N-1 configuration's open-loop speed x that limit
    limit = int(sc["step_limit"])
    if row["step_limit"] != limit:
        log(f"note: config step_limit {limit} differs from the rule's {row['step_limit']} in limits_n{n}.json; the filter uses {limit}")
    reach = row["speed_n_minus_1_m_step"] * limit if n > 1 and not no_filter else 0.0
    cfg = load_stage(cfg_path)[1]
    tg = dict(cfg["layouts"][cfg["env"]["layout"]]["target"])
    pool = read_json(POOL_FILE)
    for kind, pool_name, noise in (("checks", "checks", None), ("clean", "tests", None), ("L2", "tests", L2_NOISE)):
        if kinds is not None and kind not in kinds:
            continue
        path = set_path(kind)
        if os.path.exists(rp(path)) and not force:
            log(f"{path} exists; --force to rebuild")
            continue
        starts = pool["pools"][pool_name]["starts"]
        seed0 = EPISODE_SEED0[kind]
        kept, removed, no_touch, examined = [], [], [], 0
        cand = []
        for s in starts:
            examined += 1
            if target_entry_m(s, tg, cfg["target"]["size"]) <= reach + 1e-9:
                removed.append(s["id"])
                continue
            cand.append(s)
            if len(cand) >= 200 + 20:                                       # a few spares for the touch check
                break
        from copush.memguard import cap_workers
        with Pool(cap_workers(workers), initializer=_touch_init, initargs=(n, noise if noise is not None else CLEAN_NOISE, config)) as p:   # None = clean starts (until 2026-12-31 it kept the config's L2 noise)
            res = dict((i, (t, r)) for i, t, r in p.map(_touch_job, [(s, seed0 + s["id"]) for s in cand], chunksize=4))
        for s in cand:
            t, _ = res[s["id"]]
            if min(t.values()) <= 0.0:
                no_touch.append(s["id"])
            else:
                kept.append(s)
            if len(kept) == 200:
                break
        if len(kept) < 200:
            sys.exit(f"{path}: only {len(kept)} starts pass (pool {len(starts)}); enlarge the pool")
        used = {s["id"] for s in kept}
        box_doc = {"size": cfg["box"]["size"], "mass": cfg["box"]["mass"]}
        if cfg["box"].get("com_offset_z_m"):                                # a weighted bottom (box-shape variants only)
            box_doc["com_offset_z_m"] = cfg["box"]["com_offset_z_m"]
        doc = {"stage": f"stage3-{tag or f'n{n}'}-{kind}", "created": str(dt.date.today()), "config": cfg_path, "n_ducks": n,
               "box": box_doc, "target": {**tg, "size": cfg["target"]["size"]},
               "nominal_box": NOMINAL_BOX, "layout": cfg["env"]["layout"], "max_steps": cfg["env"]["max_steps"],
               "contact_spacing": cfg["env"]["contact_spacing"], "contact_setback": cfg["env"]["contact_setback"],
               "range": STAGE1_RANGE, "pool": {"file": POOL_FILE, "kind": pool_name, "rng_seed": pool["pools"][pool_name]["rng_seed"],
                                               "size": len(starts)},
               "episode_seed0": seed0, "start_noise": noise, "n": 200,
               "filter": {"rule": ("none: the constant-load box has no N-1 start filter (a team missing one duck can sometimes "
                                   "finish; held-still results are reported as a cost); only the touch check removes starts"
                                   if no_filter else
                                   "removed when the fastest N-1 configuration (one duck held still) covers the pose's entry distance "
                                   "within the step limit (its open-loop reach), i.e. target_entry_m <= reach"),
                          "n_minus_1_reach_m": round(reach, 4), "n_minus_1_held": row["n_minus_1_fastest_when_held"],
                          "n_minus_1_speed_m_step": row["speed_n_minus_1_m_step"], "step_limit": limit,
                          "rule_step_limit": row["step_limit"],
                          "examined": examined, "removed_by_reach": len([i for i in removed if i < max(used) + 1]),
                          "removed_ids": removed, "removed_no_touch_ids": no_touch},
               "machine": machine(),
               "note": ("checkpoint selection only, never a reported result. " if kind == "checks" else "never used in training. ")
                       + f"Box poses shared across N (pool order); episode seed = episode_seed0 + id. Every duck touches the box "
                         f"within 1 s of push_forward from every start" + (" with the L2 duck start noise" if noise else "") + ".",
               **(extra or {}), "starts": kept}
        write_json(path, doc)
        log(f"wrote {path}: 200 starts, {len(removed)} removed by the N-1 reach ({reach:.3f} m) among the first {examined} poses, "
            f"{len(no_touch)} by the touch check")
    return 0


# ── replay: N = 2 reproduces h3 s1 ───────────────────────────────────────────

def cmd_replay2(args) -> int:
    """20 episodes of h3 seed 1 on the heavy clean 200-start set, run through the h3 evaluator's own worker code, compared
    field by field with the cached per-episode records of runs/d2-heavybox-h3/evals/h3_s1__heavy_clean__both.json."""
    guard(args)
    import run_h3_overlap as R
    cache = read_json(f"{R.RUN}/evals/h3_s1__heavy_clean__both.json")
    if not cache:
        sys.exit("the h3 s1 heavy_clean cache is missing")
    R._init(R.CONFIG)
    same, diffs, rows = 0, [], []
    for k in range(args.episodes):
        t0 = time.time()
        got = R._episode((H3_S1, "heavy_clean", "both", k))
        want = cache["episodes"][k]
        keys = ["id", "reason", "steps", "success_overlap", "success_overlap_step", "success_centre", "success_centre_step",
                "final_overlap", "max_overlap", "final_yaw_deg", "contact_share_a", "push_share_a", "contact_impulse",
                "push_impulse", "fell", "final_dist", "min_dist"]
        bad = [kk for kk in keys if got.get(kk) != want.get(kk)]
        rows.append({"k": k, "id": want["id"], "reason": want["reason"], "steps": want["steps"], "identical": not bad,
                     "differs": {kk: [got.get(kk), want.get(kk)] for kk in bad}, "seconds": round(time.time() - t0, 1)})
        same += not bad
        if bad:
            diffs.append(k)
        log(f"replay k={k} id={want['id']}: {'identical' if not bad else 'DIFFERS ' + str(bad)} ({want['reason']}, {want['steps']} steps)")
    doc = {"created": str(dt.date.today()), "policy": H3_S1, "set": "heavy_clean (stage1_heavy_clean_200)", "episodes": args.episodes,
           "identical": same, "differ": diffs, "machine": machine(), "rows": rows}
    write_json(f"{RES}/replay_n2.json", doc)
    log(f"replay: {same}/{args.episodes} identical")
    return 0 if same == args.episodes else 2


# ── smoke tests and GIFs ─────────────────────────────────────────────────────

def student_act(env):
    """The Stage 2 student (own view, history 4) on an env with obs.history_steps 4, any N."""
    from stable_baselines3 import PPO
    from copush.decentral import decentral_action
    model = PPO.load(rp(STUDENT), device="cpu")
    return lambda obs: decentral_action(model, env.state, False)


def cmd_smoke(args) -> int:
    """5 episodes with a random policy and 5 with the Stage 2 student on the N-duck check set (first starts), and a GIF
    of the docked start. Not a result: a check that everything runs."""
    import numpy as np
    from copush.env import CoPushEnv, baseline
    guard(args)
    n = args.n
    chk = read_json(SETS["checks"].format(n=n))
    starts = chk["starts"][:5] if chk else [dict(NOMINAL_BOX, id=i, dx=0, dy=0, dyaw=0) for i in range(5)]
    out = {"n": n, "created": str(dt.date.today()), "note": "smoke test only, not a result", "episodes": {}}
    for name in ("random", "student"):
        extra = {"obs": {"history_steps": 4}} if name == "student" else None
        env = CoPushEnv(n_cfg(n, noise=L2_NOISE, extra=extra), split="eval")
        act = baseline("random", env, seed=0) if name == "random" else student_act(env)
        eps = []
        for k, s in enumerate(starts):
            es = run_episode(env, act, s, 20000 + s["id"])
            eps.append(record(es, s, k))
            log(f"smoke n={n} {name} start {s['id']}: {es['reason']} in {es['steps']} steps, overlap {es['final_overlap']:.2f}, "
                f"min share {es['min_contact_share']}, cooperative {es['cooperative']}")
        out["episodes"][name] = eps
        if name == "random":
            gif = make_gif(env, starts[0], n)
            out["gif"] = gif
        env.close()
    write_json(f"{RES}/smoke_n{n}.json", out)
    return 0


def make_gif(env, start, n) -> str:
    """A short clip (1.5 s of sim at 2x) of the ducks docked along the box, standing still, as a GIF under 1 MB."""
    from copush.video import record_episode
    vdir = rp(f"{RUN}/gifs")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, f"n{n}_docked.mp4")
    env2 = env
    old = env2.ecfg["max_steps"]
    env2.ecfg["max_steps"] = 8
    try:
        record_episode(env2, lambda obs: __import__("copush.env", fromlist=["cmd_to_action"]).cmd_to_action(*([0.0, 0.0] * n)),
                       mp4, seed=20000 + start["id"], video_cfg={"width": 480, "height": 270, "fps": 25, "speedup": 2},
                       options={"box": start, "max_steps": 8})
    finally:
        env2.ecfg["max_steps"] = old
    gif = rp(f"{RES}/gifs/n{n}_docked.gif")
    os.makedirs(os.path.dirname(gif), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf", "fps=10,scale=360:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
                    gif], check=True)
    return os.path.relpath(gif, ROOT)


# ── the N-1 test on a set, any policy ────────────────────────────────────────

def cmd_nminus1(args) -> int:
    """Task success with every duck pushing, then with each duck held still in turn, for a policy on a set."""
    guard(args)
    n = args.n
    from copush.env import CoPushEnv, baseline
    doc = read_json(SETS[args.set].format(n=n))
    starts = doc["starts"][:args.episodes]
    extra = {"obs": {"history_steps": 4}} if args.policy == "student" else None
    env = CoPushEnv(n_cfg(n, noise=doc.get("start_noise") or {}, extra=extra), split="eval")
    act = baseline(args.policy, env, seed=0) if args.policy in ("random", "push_forward", "zero", "stand") else student_act(env)
    modes = ["all"] + [f"hold_{d[-1]}" for d in env.ducks]
    out = {"n": n, "policy": args.policy, "set": args.set, "episodes": len(starts), "modes": {}}
    for mode in modes:
        eps = [record(run_episode(env, act, s, doc["episode_seed0"] + s["id"], mode), s, k) for k, s in enumerate(starts)]
        out["modes"][mode] = {"task": sum(e["success"] for e in eps), "cooperative": sum(e["cooperative"] for e in eps), "episodes": eps}
        log(f"n-1 test n={n} {args.policy} {mode}: task {out['modes'][mode]['task']}/{len(eps)}, cooperative {out['modes'][mode]['cooperative']}")
    write_json(f"{RES}/nminus1_n{n}_{args.policy}_{args.set}.json", out)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("spacing", "speed", "poses", "limits", "turnlimit", "sets", "replay2", "smoke", "nminus1"))
    p.add_argument("--n", type=int, default=2)
    p.add_argument("--masses", type=float, nargs="*", default=[])
    p.add_argument("--runs", type=int, default=10)
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--spacings", type=float, nargs="*", default=[0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24])
    p.add_argument("--episodes", type=int, default=20)
    p.add_argument("--policy", default="student")
    p.add_argument("--set", default="checks", choices=("checks", "clean", "L2"))
    p.add_argument("--noise", default="clean", choices=("clean", "L2"), help="speed: clean docking on pool poses (default) or L2 noise")
    p.add_argument("--force", action="store_true")
    p.add_argument("--min-disk-gb", type=float, default=2.0)
    args = p.parse_args()
    args.workers = max(1, min(2, args.workers))
    return {"spacing": cmd_spacing, "speed": cmd_speed, "poses": cmd_poses, "limits": cmd_limits, "turnlimit": cmd_turnlimit, "sets": cmd_sets,
            "replay2": cmd_replay2, "smoke": cmd_smoke, "nminus1": cmd_nminus1}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
