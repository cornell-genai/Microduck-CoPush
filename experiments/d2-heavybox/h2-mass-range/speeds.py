#!/usr/bin/env python3
"""h2: open-loop box speed at several box masses, for one duck and for two (evaluation only; no repo file is changed).

    scripts/rl.sh experiments/d2-heavybox/h2-mass-range/speeds.py [--workers 4]

Harness: h0's `physics.open_loop(mass, mode, seconds=10)` (imported unchanged; it loads the stage 1 config, whose base is
configs/copush-light-box.yaml, so its step limit is 100, and it sets the box mass explicitly). Modes: "B_idle" = duck A pushes
alone, "A_idle" = duck B pushes alone, "both". Constant full-speed forward command, no turning, start (0.35, 0, 90 deg), seed 10000.

Added here: a long run of 200 steps (40 s) per mass and mode with the SAME config except env.max_steps = 200 (this script's own
copy of the config; no repo config is touched). In the long run the early-end rules (success, fall, box lost, box tipped) are
RECORDED but do not end the run, so the whole 200 steps are always measured; the first such event is stored as "would_end".
The 130-step run is the first 130 steps of the 200-step run (the run is deterministic, so that is the same run).
Along-push distance = displacement of the box centre projected on +x (the box's face normal at yaw 90 deg).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "h0-mass-investigation"))
import common as C  # noqa: E402  (h0's; also puts the repo root and scripts/rl on sys.path and chdirs to the repo root)
import physics as P  # noqa: E402
import numpy as np  # noqa: E402

DT = 0.2
MASSES = [0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 1.00]
EXTRA = {0.85, 0.90, 1.00}
MODES = ("B_idle", "A_idle", "both")          # B_idle: duck A alone; A_idle: duck B alone
LONG = 200
MARKS = (50, 100, 130, 160, 200)
OUT = os.path.join(HERE, "results", "speeds.json")


L1_NOISE = {"duck_heading_std_deg": 10, "duck_heading_limit_deg": 25, "duck_spacing_std_m": 0.03, "duck_spacing_limit_m": 0.06,
            "duck_setback_std_m": 0.015, "duck_setback_back_limit_m": 0.045, "duck_setback_forward_limit_m": 0.02}
# the repo's L1 duck start noise, copied from experiments/d2-steering/night5/sets/L1/config.yaml (start_noise block)


def make_long_env(mass, steps=LONG, noise=False):
    """One env for many runs at the same mass (building a CoPushEnv per run leaked ~50-100 MB each: every env loads a full
    MuJoCo model and ONNX sessions and is never freed). Early-end rules are recorded in env.would, never applied."""
    from copush.env import CoPushEnv
    cfg = C.stage_cfg(mass)
    if noise:
        cfg["start_noise"] = {**cfg["start_noise"], **L1_NOISE}
    cfg["env"]["max_steps"] = steps + 10                # this script's own copy only
    env = CoPushEnv(cfg, split="eval")
    orig = env.task.step
    env.would = {}

    def step_noend(s):                                   # record the first would-be end, never end the run
        terms, term, reason = orig(s)
        if term and not env.would:
            env.would.update({"step": env.steps + 1, "reason": reason})
        return terms, False, None
    env.task.step = step_noend
    env.limit0 = C.stage_cfg(mass)["env"]["max_steps"]
    return env


def long_run(mass, mode, seed=10000, steps=LONG, noise=False, env=None):
    own = env is None
    if own:
        env = make_long_env(mass, steps, noise)
    limit0 = env.limit0
    would = env.would
    would.clear()
    env.reset(seed=seed, options={"box": P.START})
    p0 = C.box_xy(env)
    st0 = env.state
    along, lat, yaw, dist, down, lost_n = [], [], [], [], [], 0
    yaw0 = st0["box"]["yaw"]
    ex = None
    for k in range(steps):
        a = C.force_idle(np.array([1.0, 0.0, 1.0, 0.0], dtype=np.float32), mode)
        _, _, te, tr, info = env.step(a)
        p = C.box_xy(env)
        along.append(p[0] - p0[0])
        lat.append(p[1] - p0[1])
        dist.append(C.dist(p, p0))
        yaw.append(math.degrees(env.state["box"]["yaw"] - yaw0))
        down.append([int(env.state[d]["down"]) for d in ("duck_a", "duck_b")])
        if tr and ex is None:
            ex = {"step": k + 1, "reason": info["reason"]}
    fell = {d: env.fell[d] for d in ("duck_a", "duck_b")}
    if own:
        env.close()
    return {"mass": mass, "mode": mode, "seed": seed, "start_resamples": env.start_resamples, "limit_used": steps + 10, "limit_in_h0_config": limit0,
            "steps_run": len(along), "ended_by_env": ex, "would_end": (dict(would) or None), "fell": fell,
            "first_down_step": {d: next((i + 1 for i, v in enumerate(down) if v[j]), None) for j, d in enumerate(("duck_a", "duck_b"))},
            "box_tilt_deg_final": float(env.state["box"]["tilt_deg"]),
            "along_m": along, "lateral_m": lat, "dist_m": dist, "yaw_deg": yaw}


def pjob(args):
    m, md, seed = args
    return long_run(m, md, seed, noise=True)


PMASSES = MASSES[:-1]                      # 0.45 ... 0.90 (1.00 not run here)
PSEEDS = list(range(30000, 30020))
PMARKS = (50, 80, 100, 130, 150, 180, 200)


def stats(v):
    v = np.asarray(v, float)
    return {"mean": float(v.mean()), "std": float(v.std(ddof=1)), "min": float(v.min()), "p10": float(np.percentile(v, 10)),
            "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "max": float(v.max())}


def first_reach(series, thr):
    """First step (interpolated, steps counted from 0 = start) at which the series is >= thr; None if never."""
    s = np.concatenate([[0.0], np.asarray(series, float)])
    idx = np.nonzero(s >= thr)[0]
    if len(idx) == 0:
        return None
    i = int(idx[0])
    return float(i) if i == 0 else float(i - 1 + (thr - s[i - 1]) / (s[i] - s[i - 1]))


def last_below(series, thr):
    """Largest step at which the series is still <= thr, interpolated at the last upward crossing; '>200' if it never exceeds."""
    s = np.concatenate([[0.0], np.asarray(series, float)])
    idx = np.nonzero(s > thr)[0]
    if len(idx) == 0:
        return ">%d" % (len(s) - 1)
    i = int(idx[-1])
    if i == len(s) - 1:
        return float(len(s) - 1 - 1) if s[i - 1] <= thr else float(np.nonzero(s <= thr)[0][-1]) if (s <= thr).any() else 0.0
    return float(i + (thr - s[i]) / (s[i + 1] - s[i]))


CACHE = os.path.join(C.ROOT, "runs", "d2-heavybox-h2", "speeds_cache")


def cache_path(m, md):
    return os.path.join(CACHE, f"perturbed_{m:.2f}_{md}.json")


def cell_job(args):
    """All 20 seeds of one (mass, mode); written atomically to the cache when finished, so a restart skips finished cells."""
    m, md = args
    env = make_long_env(m, noise=True)                  # one env per cell, reset for every seed
    runs = [long_run(m, md, sd, noise=True, env=env) for sd in PSEEDS]
    env.close()
    os.makedirs(CACHE, exist_ok=True)
    tmp = cache_path(m, md) + ".tmp"
    json.dump(runs, open(tmp, "w"))
    os.replace(tmp, cache_path(m, md))
    return m, md


def main_perturbed(workers):
    todo = [(m, md) for m in PMASSES for md in MODES if not os.path.exists(cache_path(m, md))]
    print(f"{len(PMASSES) * 3 - len(todo)} of {len(PMASSES) * 3} (mass, mode) cells cached, running {len(todo)}", flush=True)
    if todo:
        with Pool(min(workers, 3), maxtasksperchild=4) as pool:
            for m, md in pool.imap_unordered(cell_job, todo):
                print("done", m, md, flush=True)
    runs = {}
    for m in PMASSES:
        for md in MODES:
            runs[(m, md)] = json.load(open(cache_path(m, md)))
    doc = {"start_noise_L1": L1_NOISE, "seeds": PSEEDS, "marks": list(PMARKS), "per_mass": [], "n_steps": LONG,
           "note": "L1 values from experiments/d2-steering/night5/sets/L1/config.yaml; early-end rules recorded not applied; "
                   "along = +x displacement, straight = distance from start; steps counted from the start (step k = after k control steps)"}
    mean_along, p10_along, p90_along = {}, {}, {}
    for m in PMASSES:
        entry = {"mass": m, "extra": m in EXTRA, "modes": {}}
        for md in MODES:
            R = runs[(m, md)]
            A = np.array([r["along_m"] for r in R])
            D = np.array([r["dist_m"] for r in R])
            ends = [r["would_end"] for r in R]
            def cnt(limit, reason=None):
                return sum(1 for e in ends if e and e["step"] <= limit and (reason is None or e["reason"] == reason))
            entry["modes"][md] = {
                "along": {str(k): stats(A[:, k - 1]) for k in PMARKS},
                "straight": {str(k): stats(D[:, k - 1]) for k in PMARKS},
                "would_end_before_130": cnt(130), "would_end_before_200": cnt(200),
                "by_reason_200": {rs: cnt(200, rs) for rs in ("fall", "box_lost", "box_tipped")},
                "falls_flag_runs": sum(1 for r in R if any(r["fell"].values())),
                "runs_with_duck_down": sum(1 for r in R if any(v is not None for v in r["first_down_step"].values())),
                "start_resamples_total": sum(r["start_resamples"] for r in R),
                "distinct_final_along": len(set(round(x, 6) for x in A[:, -1])),
                "mean_series_along": A.mean(0).tolist(), "p10_series_along": np.percentile(A, 10, axis=0).tolist(),
                "p90_series_along": np.percentile(A, 90, axis=0).tolist(), "mean_series_straight": D.mean(0).tolist(),
                "per_run_along_at_marks": {str(k): A[:, k - 1].round(5).tolist() for k in PMARKS}}
            mean_along[(m, md)], p10_along[(m, md)], p90_along[(m, md)] = A.mean(0), np.percentile(A, 10, axis=0), np.percentile(A, 90, axis=0)
        # summary: speeds m/step over windows
        summ = {}
        for w in (50, 130, 180):
            spd = {md: np.array(entry["modes"][md]["per_run_along_at_marks"].get(str(w), [])) / w for md in MODES}
            if w == 130 or w == 180:
                spd = {md: np.array([r["along_m"][w - 1] for r in runs[(m, md)]]) / w for md in MODES}
            elif w == 50:
                spd = {md: np.array([r["along_m"][49] for r in runs[(m, md)]]) / w for md in MODES}
            se = lambda x: float(x.std(ddof=1) / np.sqrt(len(x)))      # noqa: E731
            fast = max(("B_idle", "A_idle"), key=lambda md: spd[md].mean())
            summ[str(w)] = {"two_mean": float(spd["both"].mean()), "two_se": se(spd["both"]),
                            "one_faster_duck": "A" if fast == "B_idle" else "B", "one_mean": float(spd[fast].mean()), "one_se": se(spd[fast]),
                            "A_mean": float(spd["B_idle"].mean()), "B_mean": float(spd["A_idle"].mean())}
        one_p90 = {}
        for k in (100, 130, 150, 180):
            one_p90[str(k)] = max(entry["modes"]["B_idle"]["along"][str(k)]["p90"], entry["modes"]["A_idle"]["along"][str(k)]["p90"]) if str(k) in entry["modes"]["B_idle"]["along"] else None
        entry["summary_m_per_step"] = summ
        entry["one_duck_p90_along_m"] = one_p90
        one_mean = np.maximum(mean_along[(m, "B_idle")], mean_along[(m, "A_idle")])
        one_p90s = np.maximum(p90_along[(m, "B_idle")], p90_along[(m, "A_idle")])
        entry["N2"] = {f"mean_reach_{t}": first_reach(mean_along[(m, "both")], t) for t in (1.02, 1.04)}
        entry["N2"].update({f"p10_reach_{t}": first_reach(p10_along[(m, "both")], t) for t in (1.02, 1.04)})
        entry["N1"] = {f"mean_le_{t}": last_below(one_mean, t) for t in (0.39, 0.40, 0.45)}
        entry["N1"].update({f"p90_le_{t}": last_below(one_p90s, t) for t in (0.39, 0.40, 0.45)})
        entry["one_duck_pointwise_max_mean_series"] = one_mean.tolist()
        entry["one_duck_pointwise_max_p90_series"] = one_p90s.tolist()
        doc["per_mass"].append(entry)
    out = os.path.join(HERE, "results", "speeds_perturbed.json")
    json.dump(doc, open(out, "w"))
    print("wrote", out)
    f = lambda x: "none" if x is None else (x if isinstance(x, str) else f"{x:.0f}")      # noqa: E731
    print("\nmass | two m/step @50 / 130 / 180 (+-SE) | faster one @50/130/180 (+-SE) | one p90 along @100/130/150/180")
    for e in doc["per_mass"]:
        s = e["summary_m_per_step"]
        print(f'{e["mass"]:.2f}{"*" if e["extra"] else " "} | ' + " / ".join(f'{s[w]["two_mean"]:.4f}+-{s[w]["two_se"]:.4f}' for w in ("50", "130", "180"))
              + " | " + " / ".join(f'{s[w]["one_mean"]:.4f}+-{s[w]["one_se"]:.4f}({s[w]["one_faster_duck"]})' for w in ("50", "130", "180"))
              + " | " + " / ".join(f'{v:.3f}' for v in e["one_duck_p90_along_m"].values()))
    print("\nmass | N2 mean 1.02 / 1.04 | N2 p10 1.02 / 1.04 | N1 mean <=.39/.40/.45 | N1 p90 <=.39/.40/.45")
    for e in doc["per_mass"]:
        n2, n1 = e["N2"], e["N1"]
        print(f'{e["mass"]:.2f} | {f(n2["mean_reach_1.02"])} / {f(n2["mean_reach_1.04"])} | {f(n2["p10_reach_1.02"])} / {f(n2["p10_reach_1.04"])} | '
              f'{f(n1["mean_le_0.39"])} / {f(n1["mean_le_0.4"])} / {f(n1["mean_le_0.45"])} | {f(n1["p90_le_0.39"])} / {f(n1["p90_le_0.4"])} / {f(n1["p90_le_0.45"])}')
    print("\nmass mode | would-end before130/200 (fall,lost,tipped) | ducks down runs | distinct finals | resamples")
    for e in doc["per_mass"]:
        for md in MODES:
            x = e["modes"][md]
            print(e["mass"], md, x["would_end_before_130"], x["would_end_before_200"], x["by_reason_200"], x["runs_with_duck_down"], x["distinct_final_along"], x["start_resamples_total"])


def job(args):
    kind, mass, mode, seed = args
    if kind == "h0":
        return {"kind": kind, **P.open_loop(mass, mode)}      # h0 harness as is (seed 10000 inside)
    if kind == "h0seed":                                      # h0 harness, other reset seed (own copy of open_loop with seed)
        return {"kind": kind, "seed": seed, **open_loop_seed(mass, mode, seed)}
    return {"kind": "long", **long_run(mass, mode, seed)}


def open_loop_seed(mass, mode, seed, seconds=10.0):
    """Exactly P.open_loop (same config, same loop) but with a chosen reset seed."""
    from copush.env import CoPushEnv
    env = CoPushEnv(C.stage_cfg(mass), split="eval")
    env.reset(seed=seed, options={"box": P.START})
    p0 = C.box_xy(env)
    n, reason = 0, None
    for _ in range(int(round(seconds / env.dt))):
        a = C.force_idle(np.array([1.0, 0.0, 1.0, 0.0], dtype=np.float32), mode)
        _, _, te, tr, info = env.step(a)
        n += 1
        if te or tr:
            reason = info["episode_stats"]["reason"]
            break
    moved = C.dist(C.box_xy(env), p0)
    return {"mass": mass, "mode": mode, "moved_m": moved, "speed_m_s": moved / (n * env.dt), "ended": reason, "steps": n}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-long", action="store_true")
    ap.add_argument("--perturbed", action="store_true", help="20 L1-start-noise runs per mass and mode -> results/speeds_perturbed.json")
    a = ap.parse_args()
    if a.perturbed:
        return main_perturbed(a.workers)
    workers = min(a.workers, 4)
    jobs = [("h0", m, md, 10000) for m in MASSES for md in MODES]
    jobs += [("long", m, md, 10000) for m in MASSES for md in MODES]
    jobs += [("long", 0.60, "both", 10000)]                    # determinism: the same run twice
    jobs += [("h0", 0.60, "both", 10000)]
    jobs += [("h0seed", m, md, s) for m in (0.50, 0.60, 0.75) for md in MODES for s in (10001, 10002, 10003)]
    with Pool(workers) as pool:
        res = pool.map(job, jobs, chunksize=1)
    h0 = {(r["mass"], r["mode"]): r for r in res[:len(MASSES) * 3]}
    longs = {(r["mass"], r["mode"]): r for r in res[len(MASSES) * 3:2 * len(MASSES) * 3]}
    rep_long, rep_h0 = res[2 * len(MASSES) * 3], res[2 * len(MASSES) * 3 + 1]
    seeds = res[2 * len(MASSES) * 3 + 2:]

    def sp(d_m, steps):                                           # m/step and m/s
        return {"m_per_step": d_m / steps, "m_per_s": d_m / (steps * DT)}

    table = []
    for m in MASSES:
        row = {"mass": m, "extra": m in EXTRA, "modes": {}}
        for md in MODES:
            h, L = h0[(m, md)], longs[(m, md)]
            al = L["along_m"]
            row["modes"][md] = {
                "h0_50step": {"moved_m": h["moved_m"], "steps": h["steps"], "ended": h["ended"], **sp(h["moved_m"], h["steps"])},
                "steady_10_130": {"along_m": al[129] - al[9], **sp(al[129] - al[9], 120)},
                "along_at": {str(k): al[k - 1] for k in MARKS},
                "dist_at": {str(k): L["dist_m"][k - 1] for k in MARKS},
                "lateral_at": {str(k): L["lateral_m"][k - 1] for k in MARKS},
                "yaw_deg_at": {str(k): L["yaw_deg"][k - 1] for k in MARKS},
                "ended_by_env": L["ended_by_env"], "would_end": L["would_end"], "fell": L["fell"],
                "first_down_step": L["first_down_step"], "box_tilt_deg_final": L["box_tilt_deg_final"],
                "limit_used": L["limit_used"]}
        r = row["modes"]
        for w in ("h0_50step", "steady_10_130"):
            a_, b_, bo = (r[k][w]["m_per_step"] for k in ("B_idle", "A_idle", "both"))
            one = max(a_, b_)
            row["summary_" + w] = {"duck_A_alone_m_per_step": a_, "duck_B_alone_m_per_step": b_, "one_duck_faster_m_per_step": one,
                                   "one_duck_faster_m_per_s": one / DT, "two_duck_m_per_step": bo, "two_duck_m_per_s": bo / DT,
                                   "ratio_two_over_faster_one": (bo / one if one > 0 else None)}
        table.append(row)

    ref = {"faster_one_duck_m_s": 0.0195, "other_one_duck_m_s": 0.0184, "two_ducks_m_s": 0.0357}
    r60 = next(t for t in table if t["mass"] == 0.60)["modes"]
    repro = {"h0_reference_m_s": ref, "now_m_s": {"duck_A_alone": r60["B_idle"]["h0_50step"]["m_per_s"],
                                                   "duck_B_alone": r60["A_idle"]["h0_50step"]["m_per_s"],
                                                   "both": r60["both"]["h0_50step"]["m_per_s"]},
             "h0_config_step_limit": 100, "steps_run_50step": {md: r60[md]["h0_50step"]["steps"] for md in MODES}}
    det = {"h0_both_0.60_run1": h0[(0.60, "both")]["moved_m"], "h0_both_0.60_run2": rep_h0["moved_m"],
           "long_both_0.60_identical": longs[(0.60, "both")]["along_m"] == rep_long["along_m"]
                                       and longs[(0.60, "both")]["lateral_m"] == rep_long["lateral_m"],
           "long_prefix_matches_h0_dist_at_50": longs[(0.60, "both")]["dist_m"][49] - h0[(0.60, "both")]["moved_m"]}
    spread = {}
    for m in (0.50, 0.60, 0.75):
        for md in MODES:
            v = [h0[(m, md)]["moved_m"]] + [r["moved_m"] for r in seeds if r["mass"] == m and r["mode"] == md]
            spread[f"{m}_{md}"] = {"seeds": [10000, 10001, 10002, 10003], "moved_m_50step": v, "range_m": max(v) - min(v),
                                   "ended": [h0[(m, md)]["ended"]] + [r["ended"] for r in seeds if r["mass"] == m and r["mode"] == md]}
    doc = {"harness": "h0 physics.open_loop (stage1 config, base copush-light-box.yaml, env.max_steps 100, stand_still on, mass set explicitly), "
                      "start (0.35,0,90deg), seed 10000, action (1,0,1,0)",
           "units": "m per step (0.2 s) main, m/s alongside", "modes": {"B_idle": "duck A alone", "A_idle": "duck B alone", "both": "both"},
           "long_run": "same config with env.max_steps=200+10 in this script's copy; early-end rules recorded, not applied",
           "table": table, "reproduction_0.60": repro, "determinism": det, "seed_spread": spread,
           "per_step_series": {f"{m}_{md}": {k: longs[(m, md)][k] for k in ("along_m", "lateral_m", "yaw_deg")}
                               for m in MASSES for md in MODES}}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT, "w"), indent=1)
    print("wrote", OUT)
    print(json.dumps({"repro": repro, "det": det}, indent=1))


if __name__ == "__main__":
    main()
