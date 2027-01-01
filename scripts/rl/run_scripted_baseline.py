"""The scripted push baseline (copush.scripted_push, nothing learned) on the fixed Stage 3 start sets, any team size N.
Evaluation only. Modelled on scripts/rl/run_z1_zeroshot.py: one simulator per worker process, one JSON per batch.

    scripts/rl.sh scripts/rl/run_scripted_baseline.py --tag gate --ns 2 3 --noises clean L2 --set checks \
        --modes all held --workers 8 > runs/scripted_gate.log 2>&1
    scripts/rl.sh scripts/rl/run_scripted_baseline.py --dry-run --ns 2 3 --noises clean L2 --modes all held --workers 1

The controller: every duck at full forward speed and the same turn action, clip(turn needed now / 30 degrees, -1, 1)
in size (copush/scripted_push.py). --steer picks its sign: cart (the default and the primary variant; the ducks turn
opposite to the rotation the box needs) or toward (the ducks turn the way the box has to turn). The parameters are
fixed. Results go to experiments/stage3-scaling/scripted-baseline/results for cart and .../results-toward for toward.

A batch is one (N, set, start noise, mode): mode "all" has every duck active, "hold_a", "hold_b", ... force that duck
to stand still (--modes held runs one such batch per duck). The start noise (--noises) is applied to the ducks on
the starts of the one set named by --set: clean = ducks exactly on their spots (S.CLEAN_NOISE), L2 = S.L2_NOISE.
Episode seed = the set's episode_seed0 + the start's id. Batches are cached in runs/stage3-scaling/scripted/<tag>/evals/,
so a rerun with the same tag skips finished batches; a cached batch made with another steer variant, mass, step limit
or list of starts stops the run (use a new tag). --mass and --max-steps change the box mass and the step limit for one N in this
run only (through S.n_cfg); no config or set file is edited.

Progress of an episode (the definition of scripts/rl/z1_progress.py): the share of the start distance the box covered,
(d0 - final_dist) / d0, where d0 is the distance from the start's box centre (the pose in the set file) to the target
centre and final_dist is the box centre's distance to the target centre at the end of the episode. It is negative when
the box ends farther away than it started. Medians are the usual median (the mean of the two middle values for an even
count); their 95% intervals are a percentile bootstrap over episodes, 2,000 resamples, seed 0. Rates carry 95% Wilson
intervals. Per-angle splits use turn needed at the start (copush.angles.turn_needed_deg, clockwise positive).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import scaling_setup as S  # noqa: E402
from copush.angles import TURN_BIN_NAMES, turn_bin, turn_needed_deg  # noqa: E402
from copush.scripted_push import params  # noqa: E402
from run_z1_zeroshot import cell, ending, pct, sha256  # noqa: E402

RUN = "runs/stage3-scaling/scripted"
RESULTS = {"cart": "experiments/stage3-scaling/scripted-baseline/results",
           "toward": "experiments/stage3-scaling/scripted-baseline/results-toward"}
NOISE = {"clean": S.CLEAN_NOISE, "L2": S.L2_NOISE}
STRAIGHT = "-15 to +15"
BOOT_N, BOOT_SEED = 2000, 0
TRACE_STEPS = (0, 5, 10, 25)          # env steps at which the turn needed now is kept per episode (0 = before the first action)
_W: dict = {}


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def set_doc(n: int, key: str) -> dict:
    return S.read_json(S.SETS[key].format(n=n))


def progress_of(start: dict, target: dict, final_dist: float) -> float:
    """Share of the start distance covered (scripts/rl/z1_progress.py): (d0 - final_dist) / d0, d0 from the set's pose."""
    import math
    d0 = math.hypot(target["x"] - start["x"], target["y"] - start["y"])
    return (d0 - final_dist) / d0


# ── one episode in a worker ─────────────────────────────────────────────────────

def _init(n, key, noise, mass, max_steps, steer):
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(n=n, key=key, noise=noise, mass=mass, max_steps=max_steps, steer=steer, env=None, act=None, doc=set_doc(n, key))


def _env():
    """This worker's one simulator (made at the first episode, reused for every later one) and the controller on it."""
    if _W["env"] is None:
        from copush.env import CoPushEnv
        from copush.scripted_push import ScriptedPush
        cfg = S.n_cfg(_W["n"], mass=_W["mass"], noise=NOISE[_W["noise"]], max_steps=_W["max_steps"])
        _W["env"] = CoPushEnv(cfg, split="eval")
        _W["act"] = ScriptedPush(_W["env"], steer=_W["steer"])
    return _W["env"]


def _episode(job):
    from copush.scripted_push import turn_needed_now
    mode, k = job
    env, doc = _env(), _W["doc"]
    start = doc["starts"][k]
    trace, calls = {}, [0]

    def act(obs):                                   # the controller, with the turn needed now kept at a few steps
        if calls[0] in TRACE_STEPS:
            trace[str(calls[0])] = round(turn_needed_now(env.state), 2)
        calls[0] += 1
        return _W["act"](obs)
    es = S.run_episode(env, act, start, doc["episode_seed0"] + start["id"], mode)
    r = S.record(es, start, k)
    trace["end"] = round(turn_needed_now(env.state), 2)
    r.update(mode=mode, noise=_W["noise"], steer=_W["act"].steer, seed=doc["episode_seed0"] + start["id"],
             turn_needed_start_deg=round(turn_needed_deg(start, doc["target"]), 3),
             progress=round(progress_of(start, doc["target"], es["final_dist"]), 4),
             ending="success" if es["reason"] == "success" else ending(r),
             fell_ducks=[d for d, v in es["fell"].items() if v], turn_needed_now_deg=trace,
             success_overlap_step=es.get("success_overlap_step"), success_centre_step=es.get("success_centre_step"),
             # read from the simulator and the env, not from the arguments
             env_box_mass=round(float(env.sim.m.body_mass[env.sim.box_body]), 6), env_max_steps=int(env.max_steps))
    return r


def batch_path(run: str, n: int, key: str, noise: str, mode: str) -> str:
    return os.path.join(run, "evals", f"n{n}__{key}__{noise}__{mode}.json")


def batches(run: str, n: int, key: str, noise: str, modes: list, ks: list, workers: int, mass, max_steps, steer: str) -> dict:
    """{mode: episodes} for one N and one start noise. Finished batches come from the cache; the rest run in one pool
    (one simulator per worker, reused for every episode and every mode)."""
    want = {"n": n, "set": S.SETS[key].format(n=n), "noise": noise, "steer": steer, "mass_override": mass, "max_steps_override": max_steps, "ks": ks}
    out, todo = {}, []
    for mode in modes:
        got = S.read_json(batch_path(run, n, key, noise, mode))
        if got:
            diff = [f for f in want if got.get(f) != want[f]]
            if diff:
                raise SystemExit(f"{batch_path(run, n, key, noise, mode)} was made with another {', '.join(diff)}; use a new --tag")
            out[mode] = got["episodes"]
            log(f"n={n} {key} noise {noise} {mode}: cached, {len(got['episodes'])} episodes")
        else:
            todo.append(mode)
    if todo:
        from copush.memguard import cap_workers
        w = min(cap_workers(workers), len(ks))
        with Pool(w, initializer=_init, initargs=(n, key, noise, mass, max_steps, steer)) as p:
            for mode in todo:
                t0 = time.time()
                eps = sorted(p.map(_episode, [(mode, k) for k in ks], chunksize=2), key=lambda e: e["k"])
                S.write_json(batch_path(run, n, key, noise, mode), {**want, "mode": mode, "controller": params(steer), "workers": w,
                                                                    "episodes": eps}, indent=None)
                dt = time.time() - t0
                log(f"n={n} {key} noise {noise} {mode} steer {sorted({e['steer'] for e in eps})}: task {sum(e['success'] for e in eps)}/{len(eps)}, cooperative "
                    f"{sum(e['cooperative'] for e in eps)}, falls {sum(any(e['fell']) for e in eps)}, env box mass "
                    f"{sorted({e['env_box_mass'] for e in eps})} kg, env step limit {sorted({e['env_max_steps'] for e in eps})}, "
                    f"{w} worker{'s' if w > 1 else ''}, {dt:.0f} s ({dt / max(1, len(eps)):.1f} s per episode)")
                out[mode] = eps
    return out


# ── tables ───────────────────────────────────────────────────────────────────

def median_ci(xs: list) -> dict:
    """Median with a 95% percentile bootstrap interval over episodes (BOOT_N resamples, seed BOOT_SEED)."""
    import numpy as np
    n = len(xs)
    if not n:
        return {"n": 0, "median": None, "lo": None, "hi": None}
    x = np.asarray(xs, dtype=float)
    rng = np.random.default_rng(BOOT_SEED)
    meds = np.median(x[rng.integers(0, n, size=(BOOT_N, n))], axis=1)
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return {"n": n, "median": float(np.median(x)), "lo": float(lo), "hi": float(hi)}


def stats(eps: list) -> dict:
    n = len(eps)
    ends = {}
    for e in eps:
        ends[e["ending"]] = ends.get(e["ending"], 0) + 1
    return {"n": n, "task": cell(sum(e["success"] for e in eps), n), "cooperative": cell(sum(e["cooperative"] for e in eps), n),
            "centre": cell(sum(e["success_centre"] for e in eps), n), "falls": cell(sum(any(e["fell"]) for e in eps), n),
            "tipped": cell(sum(e["reason"] == "box_tipped" for e in eps), n),
            "box_lost": cell(sum(e["reason"] == "box_lost" for e in eps), n),
            "timeouts": cell(sum(e["reason"] == "timeout" for e in eps), n),
            "progress_median": median_ci([e["progress"] for e in eps]), "endings": dict(sorted(ends.items())),
            "reasons": {r: sum(e["reason"] == r for e in eps) for r in sorted({e["reason"] for e in eps})}}


def with_bins(eps: list) -> dict:
    return {"all": stats(eps), "by_turn_needed": {b: stats([e for e in eps if turn_bin(e["turn_needed_start_deg"]) == b])
                                                  for b in TURN_BIN_NAMES}}


def held_stats(all_eps: list, held: dict) -> dict:
    """held = {duck letter: episodes with that duck standing still}, on the same starts as all_eps."""
    ok_ks = sorted({e["k"] for eps in held.values() for e in eps if e["success"]})
    return {"per_held_duck": {d: {"n": len(eps), "task": cell(sum(e["success"] for e in eps), len(eps)),
                                  "cooperative": cell(sum(e["cooperative"] for e in eps), len(eps)),
                                  "falls": cell(sum(any(e["fell"]) for e in eps), len(eps)),
                                  "progress_median": median_ci([e["progress"] for e in eps])} for d, eps in held.items()},
            "starts": len(all_eps),
            "starts_where_a_team_missing_one_duck_succeeds": len(ok_ks),
            "those_start_ids": [all_eps[k_]["id"] for k_ in range(len(all_eps)) if all_eps[k_]["k"] in ok_ks],
            "all_ducks_task": cell(sum(e["success"] for e in all_eps), len(all_eps))}


def med(m: dict) -> str:
    return "n/a" if not m["n"] else f"{100 * m['median']:.1f}% ({100 * m['lo']:.1f} to {100 * m['hi']:.1f}; n {m['n']})"


def gate_numbers(out: dict, scope: str):
    """The two launch-gate numbers for one scope ("pooled", "clean" or "L2"), mode all. Printed, never decided on here."""
    r2, r3 = out["n"].get("2", {}).get("all", {}).get(scope), out["n"].get("3", {}).get("all", {}).get(scope)
    if not r2 or not r3:
        return None
    f2, f3 = r2["all"]["falls"], r3["all"]["falls"]
    return {"scope": scope, "falls_n2": f2, "falls_n3": f3,
            "a_fall_rate_n3_minus_n2_points": 100 * (f3["rate"] - f2["rate"]),
            "b_median_progress_n3_straight": r3["by_turn_needed"][STRAIGHT]["progress_median"]}


def git_commit() -> dict:
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True,
                               cwd=ROOT).stdout.strip()
        return {"commit": rev or None, "tracked_files_changed": bool(dirty)}
    except Exception:                                                      # noqa: BLE001
        return {"commit": None, "tracked_files_changed": None}


def per_n(pairs, what: str) -> dict:
    out = {}
    for p in pairs or []:
        n, _, v = p.partition("=")
        if not v or int(n) not in range(1, 6):
            raise SystemExit(f"--{what} takes N=VALUE with N from 1 to 5, got {p!r}")
        out[int(n)] = float(v) if what == "mass" else int(v)
    return out


# ── the run ──────────────────────────────────────────────────────────────────

def run(a) -> int:
    dry = a.dry_run
    tag = a.tag + ("-dry" if dry else "")
    run_dir = os.path.join(RUN, tag)
    res = os.path.join(run_dir, "results") if dry else (a.results_dir or RESULTS[a.steer])
    masses, limits = per_n(a.mass, "mass"), per_n(a.max_steps, "max-steps")
    held_on = "held" in a.modes
    log(f"scripted baseline start: tag {tag}, steer {a.steer}, N {a.ns}, set {a.set}, noises {a.noises}, modes {a.modes}, up to {a.workers} workers"
        + (" (DRY RUN: first 6 starts per batch, mechanics only)" if dry else ""))
    out = {"tag": tag, "dry_run": dry, "created": time.strftime("%Y-%m-%d %H:%M:%S"), "steer": a.steer,
           "controller": params(a.steer), "set": a.set,
           "noises": a.noises, "modes": a.modes, "workers_requested": a.workers, "machine": S.machine(), "git": git_commit(),
           "command": " ".join(sys.argv),
           "definitions": {
               "task": "task success under the 80% rule (the rule that ends the episode in the N-duck configs)",
               "cooperative": "task success and every duck at least 1/(2N) of the contact impulse",
               "centre": "the centre rule: only the box centre inside the target",
               "falls": "episodes in which any duck fell", "tipped": "episodes that ended with the box tipped",
               "progress": "share of the start distance covered, (d0 - final_dist) / d0, d0 from the set's start pose to the "
                           "target centre (the definition of scripts/rl/z1_progress.py)",
               "progress_median": f"median over episodes; 95% interval by a percentile bootstrap over episodes, {BOOT_N} resamples, "
                                  f"seed {BOOT_SEED}",
               "rates": "k of n with a 95% Wilson interval",
               "turn_needed": "copush.angles.turn_needed_deg of the start, clockwise positive, bins " + ", ".join(TURN_BIN_NAMES),
               "pooled": "the clean and the L2 start-noise episodes of one N together",
               "turn_needed_now_deg": "per episode: the turn needed of the box's pose before env steps " + ", ".join(map(str, TRACE_STEPS))
                                      + " and at the end"},
           "set_files": {}, "n": {}}
    episodes = []
    for n in a.ns:
        doc = set_doc(n, a.set)
        path = S.SETS[a.set].format(n=n)
        out["set_files"][str(n)] = {"file": path, "sha256": sha256(path), "starts": len(doc["starts"]),
                                    "episode_seed0": doc["episode_seed0"]}
        ks = list(range(len(doc["starts"])))[:6 if dry else None]
        ducks = "abcde"[:n]
        modes = ["all"] + ([f"hold_{d}" for d in ducks] if held_on else [])
        ev = {noise: batches(run_dir, n, a.set, noise, modes, ks, a.workers, masses.get(n), limits.get(n), a.steer)
              for noise in a.noises}
        every = [e for noise in a.noises for m in modes for e in ev[noise][m]]
        env_mass, env_steps = sorted({e["env_box_mass"] for e in every}), sorted({e["env_max_steps"] for e in every})
        r = {"starts_per_batch": len(ks), "mass_override": masses.get(n), "max_steps_override": limits.get(n),
             "set_file_mass": doc["box"]["mass"], "set_file_max_steps": doc["max_steps"],
             "env_box_mass": env_mass, "env_max_steps": env_steps, "cooperative_threshold": every[0]["cooperative_threshold"],
             "all": {noise: with_bins(ev[noise]["all"]) for noise in a.noises}}
        if len(a.noises) > 1:
            r["all"]["pooled"] = with_bins([e for noise in a.noises for e in ev[noise]["all"]])
        if held_on:
            r["held"] = {noise: held_stats(ev[noise]["all"], {d: ev[noise][f"hold_{d}"] for d in ducks}) for noise in a.noises}
        out["n"][str(n)] = r
        episodes += [dict(e, set=a.set) for e in every]
        log(f"n={n} done: env box mass {env_mass} kg, env step limit {env_steps}")
    scopes = (["pooled"] if len(a.noises) > 1 else []) + list(a.noises)
    out["launch_gate_numbers"] = {"note": "printed for the coordinator; nothing is decided here. Mode all. (a) fall rate at N = 3 minus "
                                          "at N = 2, in points; (b) median progress at N = 3 on starts with turn needed from -15 to +15 degrees",
                                  "scopes": [g for g in (gate_numbers(out, s) for s in scopes) if g]}
    S.write_json(os.path.join(res, "results.json"), out)
    S.write_json(os.path.join(res, "episodes.json"), episodes, indent=None)
    write_md(os.path.join(res, "results.md"), out, a.ns, scopes, held_on)
    print(open(S.rp(os.path.join(res, "results.md"))).read(), flush=True)
    log(f"FINISHED scripted baseline: {res}/results.json, results.md, episodes.json ({len(episodes)} episodes)")
    return 0


def write_md(path: str, out: dict, ns: list, scopes: list, held_on: bool) -> None:
    c = out["controller"]
    L = [f"# Scripted push baseline, steer {out['steer']}: results ({out['tag']})", ""]
    if out["dry_run"]:
        L += ["**DRY RUN: 6 starts per batch. These numbers check the mechanics only; they say nothing about performance.**", ""]
    L += [f"Made by `scripts/rl/run_scripted_baseline.py` on {out['created']} (`{out['command']}`), commit "
          f"`{(out['git']['commit'] or 'unknown')[:10]}`" + (" with uncommitted changes to tracked files" if out["git"]["tracked_files_changed"] else "")
          + f". Controller, steer `{c['steer']}`: every duck forward action {c['forward_action']:+.0f} (full speed), turn action "
          f"{c['turn_action']} with gain_deg {c['gain_deg']:.0f} ({c['action_convention']}, so the ducks turn {c['ducks_turn']}); "
          f"nothing is learned. Set: `{out['set']}`; the start noise named in each row is applied to the ducks.",
          "",
          "Counts are episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least "
          "1/(2N) of the contact impulse. Progress: the share of the start distance to the target that the box covered (definition of "
          f"`scripts/rl/z1_progress.py`), median with a 95% bootstrap interval over episodes ({BOOT_N} resamples, seed {BOOT_SEED}). "
          "Turn needed: at the start, clockwise positive (`copush.angles`). Pooled: clean and L2 start noise together.", "",
          "## The task each N ran", "", "| N | set file | sha256 | starts per batch | box mass in the simulator | step limit in the env | "
          "override asked for |", "|---|---|---|---|---|---|---|"]
    for n in ns:
        r, sf = out["n"][str(n)], out["set_files"][str(n)]
        ov = ", ".join(x for x in (f"mass {r['mass_override']}" if r["mass_override"] is not None else "",
                                   f"step limit {r['max_steps_override']}" if r["max_steps_override"] is not None else "") if x) or "none"
        L.append(f"| {n} | `{sf['file']}` | `{sf['sha256'][:12]}...` | {r['starts_per_batch']} | {', '.join(f'{m:g} kg' for m in r['env_box_mass'])} | "
                 f"{', '.join(map(str, r['env_max_steps']))} | {ov} |")
    L += ["", "## Launch-gate numbers (printed only; nothing is decided here)", ""]
    gs = out["launch_gate_numbers"]["scopes"]
    if gs:
        L += ["| start noise | falls at N = 2 | falls at N = 3 | (a) fall rate at N = 3 minus at N = 2 | (b) median progress at N = 3, "
              "turn needed -15 to +15 |", "|---|---|---|---|---|"]
        L += [f"| {g['scope']} | {pct(g['falls_n2'])} | {pct(g['falls_n3'])} | {g['a_fall_rate_n3_minus_n2_points']:+.1f} points | "
              f"{med(g['b_median_progress_n3_straight'])} |" for g in gs]
    else:
        L.append("Not available: they need both N = 2 and N = 3 in one run.")
    L += ["", "## All ducks active", "", "| N | start noise | starts | task success | cooperative success | centre rule | falls | box tipped | "
          "timeouts | median progress |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        for s in scopes:
            t = out["n"][str(n)]["all"][s]["all"]
            L.append(f"| {n} | {s} | {t['n']} | {pct(t['task'])} | {pct(t['cooperative'])} | {pct(t['centre'])} | {pct(t['falls'])} | "
                     f"{pct(t['tipped'])} | {pct(t['timeouts'])} | {med(t['progress_median'])} |")
    L += ["", "## All ducks active, by turn needed", "", "| N | start noise | turn needed | starts | task success | cooperative success | "
          "centre rule | falls | box tipped | timeouts | median progress |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        for s in scopes:
            for b in TURN_BIN_NAMES:
                t = out["n"][str(n)]["all"][s]["by_turn_needed"][b]
                L.append(f"| {n} | {s} | {b} | {t['n']} | {pct(t['task'])} | {pct(t['cooperative'])} | {pct(t['centre'])} | {pct(t['falls'])} | "
                         f"{pct(t['tipped'])} | {pct(t['timeouts'])} | {med(t['progress_median'])} |")
    L += ["", "## How episodes ended (all ducks active)", "", "| N | start noise | endings |", "|---|---|---|"]
    for n in ns:
        for s in scopes:
            ends = out["n"][str(n)]["all"][s]["all"]["endings"]
            L.append(f"| {n} | {s} | " + ", ".join(f"{k} {v}" for k, v in sorted(ends.items(), key=lambda x: -x[1])) + " |")
    if held_on:
        L += ["", "## One duck held still", "", "The team should fail without one duck. Per held duck: task successes, cooperative successes "
              "and median progress; last column: starts where at least one team missing one duck reaches task success.", "",
              "| N | start noise | held duck | starts | task success | cooperative success | falls | median progress | "
              "starts where a team missing one duck succeeds |", "|---|---|---|---|---|---|---|---|---|"]
        for n in ns:
            for s in out["noises"]:
                h = out["n"][str(n)]["held"][s]
                for i, (d, t) in enumerate(h["per_held_duck"].items()):
                    last = f"{h['starts_where_a_team_missing_one_duck_succeeds']}/{h['starts']}" if i == 0 else ""
                    L.append(f"| {n} | {s} | {d.upper()} | {t['n']} | {pct(t['task'])} | {pct(t['cooperative'])} | {pct(t['falls'])} | "
                             f"{med(t['progress_median'])} | {last} |")
    os.makedirs(os.path.dirname(S.rp(path)), exist_ok=True)
    with open(S.rp(path), "w") as f:
        f.write("\n".join(L) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="run", help="cache folder runs/stage3-scaling/scripted/<tag>/evals/")
    ap.add_argument("--ns", type=int, nargs="+", default=[2, 3], choices=range(1, 6), help="team sizes")
    ap.add_argument("--noises", nargs="+", default=["clean", "L2"], choices=("clean", "L2"), help="start noise applied to the ducks")
    ap.add_argument("--set", default="checks", choices=tuple(S.SETS), help="which fixed set of starts")
    ap.add_argument("--modes", nargs="+", default=["all"], choices=("all", "held"),
                    help="all = every duck active; held = also one batch per duck with that duck standing still")
    ap.add_argument("--mass", nargs="*", metavar="N=KG", help="box mass for one N in this run only")
    ap.add_argument("--max-steps", nargs="*", metavar="N=STEPS", help="step limit for one N in this run only")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--steer", default="cart", choices=("cart", "toward"),
                    help="the turn sign: cart = the ducks turn opposite to the rotation the box needs (primary); toward = the same way")
    ap.add_argument("--results-dir", help=f"where results.json, results.md and episodes.json go (default {RESULTS['cart']} for "
                                          "cart, results-toward for toward; a dry run always writes into its run folder)")
    ap.add_argument("--dry-run", action="store_true", help="first 6 starts per batch, tag suffixed -dry, results in the run folder")
    a = ap.parse_args()
    a.ns, a.noises = sorted(set(a.ns)), [x for x in ("clean", "L2") if x in a.noises]
    return run(a)


if __name__ == "__main__":
    raise SystemExit(main())
