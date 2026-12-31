#!/usr/bin/env python3
"""D2 heavy box, h2: the push policy learns to adapt to a box mass drawn per episode (experiments/d2-heavybox/h2-mass-range.yaml).

    caffeinate -is scripts/rl.sh scripts/rl/run_h2_mass_range.py          # the whole run
    scripts/rl.sh scripts/rl/run_h2_mass_range.py --dry-run               # tiny end-to-end test (runs/d2-heavybox-h2-dry/)
    scripts/rl.sh scripts/rl/run_h2_mass_range.py sets                    # write the three set files and results/targets.json (once)

Box mass uniform in [0.50, 0.70] kg per episode; the push step limit scales with the mass (copush.massrange.H2_POINTS); the
time penalty is 3 / limit per step. Observation unchanged (the policy sees neither mass nor steps left).

Steps of the run, in order:
  baseline   h1 best (runs/d2-heavybox-h1/s2/best.zip) on the mass check set: both ducks, duck A idle, duck B idle
  train      per seed (h2.seeds): scripts/rl/stage.py to 400k duck steps, then the check set; 0 task successes there stops the
             seed. Otherwise on to 2M. Every checkpoint (200k apart) is kept; of two near-duplicate checkpoints (less than 3000
             steps apart: the final save of a resumed run) only the later one is evaluated and can be picked. Pick = most
             cooperative successes on the check set (contact impulse; ties: more task successes, then the earlier checkpoint)
  solo       each pick on the check set with duck A idle and duck B idle
  test       h1 best and each pick on the massrange clean and L2 test sets (200 starts), three modes, overall and by mass third
  fixed      each pick on the fixed 0.60 kg sets (stage1_heavy_clean_200 / L2_200, 130 steps, the h1 config), three modes,
             against h1's committed episodes (after checking that h1 s2 reproduces them exactly under the new code)
  decision   the rule of the h2 plan on the check set; pipeline: r6 rendezvous, then h1 best / the best h2 pick on
             rendezvous_large.json with a box mass per start; gifs: four clips of the best pick on the massrange L2 test set
Writes <results>/results.json, results.md, episodes.json. Restart-safe: every evaluation is cached in <run dir>/evals/, training
resumes from its last checkpoint.

One CoPushEnv per worker process (built once per worker and reused with reset()); at most 6 evaluation workers.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)
os.environ["PATH"] = "/opt/homebrew/bin:" + os.environ.get("PATH", "")      # ffmpeg for the clips

import run_h1_heavy_finetune as H  # noqa: E402  (the h1 helpers: summarize, table, paired_all, stage_py ...; h1's outputs are not touched)
from copush import cooperation as C  # noqa: E402
from copush.experiments import copy_box_task, load_stage, load_test_set, target_entry_m  # noqa: E402
from copush.massrange import limit_for_mass, stratified_masses  # noqa: E402

CONFIG = "experiments/d2-heavybox/h2-mass-range.yaml"
H1_CONFIG = H.CONFIG
E = "experiments/d2-heavybox/h2-mass-range"
RUN = "runs/d2-heavybox-h2"
R6 = H.R6
RV_SET = H.RV_SET
H1_EPISODES = "experiments/d2-heavybox/h1-heavy-finetune/results/episodes_200.json"
MODES, MODE_LABEL = H.MODES, H.MODE_LABEL
THIRDS = ("light", "middle", "heavy")
MAX_WORKERS = 6
NEAR_DUPLICATE_STEPS = 3000                      # h1's pairs were 1408 and 1536 apart; regular checkpoints are 200000 apart
SPEEDS = "experiments/d2-heavybox/h2-mass-range/results/speeds_perturbed.json"
# set key -> (starts file, env config path (duck start noise), source of the box task: "h2" or "h1")
SETS = {"check": ("experiments/test_sets/stage1_massrange_checks.json", H.LIGHT["L2"][1], "h2"),
        "clean": ("experiments/test_sets/stage1_massrange_clean_200.json", H.LIGHT["clean"][1], "h2"),
        "L2": ("experiments/test_sets/stage1_massrange_L2_200.json", H.LIGHT["L2"][1], "h2"),
        "fixed_clean": ("experiments/test_sets/stage1_heavy_clean_200.json", H.LIGHT["clean"][1], "h1"),
        "fixed_L2": ("experiments/test_sets/stage1_heavy_L2_200.json", H.LIGHT["L2"][1], "h1")}
H1_KEY = {"fixed_clean": "heavy200_clean", "fixed_L2": "heavy200_L2"}
_W: dict = {}


def rp(p):
    return H.rp(p)


def read_json(path, default=None):
    return H.read_json(path, default)


def write_json(path, obj, **kw):
    H.write_json(path, obj, **kw)


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    os.makedirs(rp(RUN), exist_ok=True)
    open(rp(os.path.join(RUN, "progress.log")), "a").write(line + "\n")


def third_of(mass: float, edges) -> str:
    return "light" if mass < edges[1] else "middle" if mass < edges[2] else "heavy"


# ── the set files ────────────────────────────────────────────────────────────

def _q(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def quant(xs) -> dict:
    return {"min": min(xs), "p10": _q(xs, .1), "p50": _q(xs, .5), "p90": _q(xs, .9), "max": max(xs)}


def cmd_sets(a) -> int:
    stage, cfg = load_stage(CONFIG)
    h, pts, edges = stage["h2"], cfg["env"]["max_steps_by_mass"], stage["h2"]["mass_thirds"]
    lo, hi = h["mass_range"]
    size = cfg["target"]["size"]
    sp = json.load(open(rp(SPEEDS)))
    per_mass = {e["mass"]: e for e in sp["per_mass"]}
    reach_lo = per_mass[0.50]["summary_m_per_step"]["50"]["one_mean"] * limit_for_mass(pts, 0.50)    # one duck, lightest box, its limit
    base = {k: load_test_set(v["base"]) for k, v in h["sets"].items()}
    assert base["clean"]["starts"] == base["L2"]["starts"], "clean and L2 no longer share their starts"
    assert h["sets"]["clean"]["rng_seed"] == h["sets"]["L2"]["rng_seed"], "clean and L2 must share their masses"
    report = {"limit_table": pts, "mass_range": [lo, hi], "one_duck_reach_at_lightest_m": reach_lo,
              "speeds": SPEEDS, "sets": {}}
    for key, sd in h["sets"].items():
        doc, path = base[key], sd["file"]
        starts = doc["starts"]
        masses = stratified_masses(len(starts), lo, hi, sd["rng_seed"])
        out_starts = [dict(s, mass=m, max_steps=limit_for_mass(pts, m)) for s, m in zip(starts, masses)]
        tg = doc["target"]
        cen = [math.hypot(s["x"] - tg["x"], s["y"] - tg["y"]) for s in starts]
        ent = [target_entry_m(s, tg, size) for s in starts]
        assert min(ent) > reach_lo, f"{path}: a start enters the target within one duck's reach ({min(ent)} <= {reach_lo})"
        counts = {t: sum(third_of(m, edges) == t for m in masses) for t in THIRDS}
        extra = {k: v for k, v in doc.items() if k not in ("starts", "mass", "max_steps", "note", "stage", "created", "config", "rng_seed")}
        new = {"stage": f"massrange-{key}", "created": time.strftime("%Y-%m-%d"), "config": CONFIG, "base_set": sd["base"],
               "n": len(out_starts), "rng_seed": sd["rng_seed"], "mass_range": [lo, hi], "max_steps_by_mass": pts,
               "mass_thirds": edges, "mass_third_counts": counts, "episode_seed0": doc.get("episode_seed0", 10000),
               "note": (f"{sd['base']}: the same {len(starts)} starts (same ids, same box poses, same episode seeds "
                        f"{doc.get('episode_seed0', 10000)} + id) each with a box mass and its step limit. Masses are stratified over "
                        f"[{lo}, {hi}] kg: mass_i = {lo} + {round(hi - lo, 3)} * (perm[i] + u_i) / n with a seeded permutation and jitter "
                        f"(numpy default_rng, rng seed {sd['rng_seed']}), rounded to 3 decimals. max_steps = ceil of the linear interpolation "
                        f"through max_steps_by_mass (clamped). "
                        + ("The clean and L2 massrange sets share their masses (they share box poses). " if key != "check" else "")
                        + "Every start's distance to enter the target exceeds one duck's open-loop reach at the lightest mass within its "
                        f"limit ({reach_lo:.3f} m). " + ("Checkpoint selection and the decision rule only; never report final results on it."
                                                         if key == "check" else "Held-out test set; never used in training.")),
               **{k: v for k, v in extra.items() if k not in ("n", "episode_seed0", "base_set")}, "starts": out_starts}
        if os.path.exists(rp(path)) and not a.force:
            print(f"{path} exists; --force to rebuild")
        else:
            write_json(path, new, indent=1)
            print(f"wrote {path}: {len(out_starts)} starts, masses per third {counts}, rng seed {sd['rng_seed']}")
        rows = {}
        for m in (0.50, 0.55, 0.60, 0.65, 0.70):
            pm = per_mass[m]["summary_m_per_step"]
            L = limit_for_mass(pts, m)
            two, one = pm["130"]["two_mean"] * L, pm["50"]["one_mean"] * L
            rows[f"{m:.2f}"] = {"limit_steps": L, "two_duck_mean_speed_130_m_per_step": pm["130"]["two_mean"], "two_duck_reach_m": two,
                                "two_duck_margin_over_p90_centre": two / quant(cen)["p90"] - 1,
                                "two_duck_margin_over_p90_entry": two / quant(ent)["p90"] - 1,
                                "one_duck_faster": pm["50"]["one_faster_duck"], "one_duck_mean_speed_50_m_per_step": pm["50"]["one_mean"],
                                "one_duck_reach_m": one, "one_duck_reach_over_p10_centre": one / quant(cen)["p10"],
                                "one_duck_reach_over_min_entry": one / min(ent)}
        report["sets"][path] = {"n": len(starts), "centre_m": quant(cen), "entry_m": quant(ent), "mass_third_counts": counts,
                                "masses": quant(masses), "per_mass": rows}
    write_json(os.path.join(E, "results", "targets.json"), report, indent=1)
    print(json.dumps({p: {"centre": {k: round(v, 3) for k, v in s["centre_m"].items()},
                          "entry": {k: round(v, 3) for k, v in s["entry_m"].items()}} for p, s in report["sets"].items()}, indent=1))
    return 0


# ── evaluation (one env per worker, built once per set and reused) ───────────

def set_cfg(key: str, config: str) -> dict:
    """The env config of a set: the set's duck start noise, the stand-still action on, and the box task of h2 (mass table,
    reward version) or h1 (0.60 kg, 130 steps) copied in. Masses and limits of the massrange sets come per start."""
    _, cfg_path, task = SETS[key]
    _, cfg = load_stage(cfg_path)
    cfg["env"]["stand_still"] = {**cfg["env"]["stand_still"], "enabled": True}
    copy_box_task(cfg, load_stage(config if task == "h2" else H1_CONFIG)[1])
    return cfg


def _init(config):
    import torch
    torch.set_num_threads(1)
    _W.update(config=config, env={}, act={}, starts={}, seed0={})


def _episode(job):
    policy, key, mode, k = job
    from copush.env import CoPushEnv
    if key not in _W["env"]:
        doc = load_test_set(SETS[key][0])
        _W["env"][key] = CoPushEnv(set_cfg(key, _W["config"]), split="eval")        # once per worker and set
        _W["starts"][key], _W["seed0"][key] = doc["starts"], doc.get("episode_seed0", 10000)
    if policy not in _W["act"]:
        from test_set import make_act_factory
        _W["act"][policy] = make_act_factory("p", {"path": policy, "decentral": {"include_partner": True}, "standstill": True})
    env, start = _W["env"][key], _W["starts"][key][k]
    seed = _W["seed0"][key] + start["id"]
    act = _W["act"][policy](env, seed)
    opts = {"box": start}
    if "mass" in start:                                                              # massrange sets: the start's mass and limit
        opts.update(mass=start["mass"], max_steps=start["max_steps"])
    obs, _ = env.reset(seed=seed, options=opts)
    while True:
        action = act(obs)
        if mode == "A_idle":
            action[0], action[1] = -1.0, 0.0
        elif mode == "B_idle":
            action[2], action[3] = -1.0, 0.0
        obs, _, te, tr, info = env.step(action)
        if te or tr:
            break
    es = info["episode_stats"]
    nn = lambda x: None if x != x else round(float(x), 4)                             # noqa: E731
    return {"k": k, "id": start["id"], "reason": es["reason"], "success": es["reason"] == "success", "steps": int(es["steps"]),
            "contact_share_a": nn(es["contact_share"]["duck_a"]), "push_share_a": nn(es["push_share"]["duck_a"]),
            "contact_impulse": [round(es["contact_impulse"][d], 3) for d in ("duck_a", "duck_b")],
            "push_impulse": [round(es["push_impulse"][d], 3) for d in ("duck_a", "duck_b")],
            "fell": any(es["fell"].values()), "final_dist": round(es["final_dist"], 4), "min_dist": round(es["min_dist"], 4),
            "mass": round(float(es["mass"]), 4), "max_steps": int(es["max_steps"]), "time_penalty": round(es["time_penalty"], 6)}


class Evaluator:
    def __init__(self, run, config, workers, limit=None, subdir="evals"):
        self.run, self.config, self.workers, self.limit, self.subdir = run, config, min(workers, MAX_WORKERS), limit, subdir

    def __call__(self, label: str, policy: str, key: str, mode: str = "both") -> list:
        path = os.path.join(self.run, self.subdir, f"{label}__{key}__{mode}.json")
        got = read_json(path)
        if got:
            return got["episodes"]
        n = len(load_test_set(SETS[key][0])["starts"])
        n = min(n, self.limit) if self.limit else n
        t0 = time.time()
        from copush.memguard import cap_workers
        with Pool(cap_workers(self.workers), initializer=_init, initargs=(self.config,)) as p:
            eps = sorted(p.map(_episode, [(policy, key, mode, k) for k in range(n)], chunksize=2), key=lambda e: e["k"])
        write_json(path, {"label": label, "policy": policy, "set": SETS[key][0], "mode": mode, "episodes": eps}, separators=(",", ":"))
        s = H.summarize(eps, C.threshold_of(load_stage(self.config)[1]))
        log(f"eval {label} on {key} ({mode}): task {s['task']['k']}/{s['n']}, cooperative {s['cooperative']['contact']['k']}/{s['n']}, "
            f"{time.time() - t0:.0f} s")
        return eps


def summarize(eps: list, th: float):
    """H.summarize plus the steps to success as a fraction of that episode's own limit; None for no episodes."""
    if not eps:
        return None
    s = H.summarize(eps, th)
    ok = [e for e in eps if e["success"]]
    s["steps_frac_mean"] = sum(e["steps"] / e["max_steps"] for e in ok) / len(ok) if ok else None
    s["mass_mean"] = sum(e["mass"] for e in eps) / len(eps)
    return s


def by_third(eps: list, edges) -> dict:
    return {"all": eps, **{t: [e for e in eps if third_of(e["mass"], edges) == t] for t in THIRDS}}


def summarize_thirds(eps: list, th: float, edges) -> dict:
    return {t: summarize(v, th) for t, v in by_third(eps, edges).items()}


# ── training ─────────────────────────────────────────────────────────────────

def dedupe(steps: list) -> tuple:
    """(kept, dropped): of checkpoints less than NEAR_DUPLICATE_STEPS apart only the later one is kept."""
    kept, dropped = [], []
    for i, s in enumerate(steps):
        if i + 1 < len(steps) and steps[i + 1] - s < NEAR_DUPLICATE_STEPS:
            dropped.append(s)
        else:
            kept.append(s)
    return kept, dropped


def train_seed(ev, config, run, seed, steps, early_at, can_stop=True) -> dict:
    out = os.path.join(run, f"s{seed}")
    done = read_json(os.path.join(out, "h2.json"))
    if done:
        return done
    res = {"seed": seed, "out": out, "early_stopped": False}
    if not any(s >= early_at for s in H.ckpt_steps(out)):
        log(f"seed {seed}: training to {early_at} duck steps")
        H.stage_py(config, seed, out, early_at)
    first = min(s for s in H.ckpt_steps(out) if s >= early_at)
    e = ev(f"s{seed}@{first}", os.path.join(out, "checkpoints", f"ckpt_{first}.zip"), "check")
    res["early_check"] = {"step": first, "task_successes": sum(x["success"] for x in e), "n": len(e)}
    if res["early_check"]["task_successes"] == 0 and can_stop:
        res["early_stopped"] = True
        log(f"seed {seed}: 0 task successes on the check set at {first} steps; this seed stops here")
    else:
        if not (read_json(os.path.join(out, "results.json"), {}) or {}).get("steps", 0) >= steps:
            log(f"seed {seed}: {res['early_check']['task_successes']} check-set successes at {first}; training on to {steps}")
            H.stage_py(config, seed, out, steps)
        kept, dropped = dedupe(H.ckpt_steps(out))
        res["checkpoints_evaluated"], res["near_duplicates_dropped"] = kept, dropped
        curve = []
        for st in kept:
            s = summarize(ev(f"s{seed}@{st}", os.path.join(out, "checkpoints", f"ckpt_{st}.zip"), "check"), C.threshold_of(load_stage(config)[1]))
            curve.append({"step": st, "task": s["task"]["k"], "cooperative": s["cooperative"]["contact"]["k"],
                          "cooperative_push": s["cooperative"]["push"]["k"], "n": s["n"], "falls": s["falls"]["k"],
                          "tip_overs": s["tip_overs"]["k"], "timeouts": s["timeouts"]["k"]})
        best = max(curve, key=lambda c: (c["cooperative"], c["task"], -c["step"]))
        shutil.copyfile(rp(os.path.join(out, "checkpoints", f"ckpt_{best['step']}.zip")), rp(os.path.join(out, "best.zip")))
        res.update(curve=curve, pick=best, pick_path=os.path.join(out, "best.zip"), pick_sha256=H.sha256(os.path.join(out, "best.zip")),
                   wall_s=(read_json(os.path.join(out, "results.json"), {}) or {}).get("wall_s"))
        log(f"seed {seed}: pick step {best['step']} (cooperative {best['cooperative']}/{best['n']}, task {best['task']}/{best['n']}); "
            f"near-duplicate checkpoints not evaluated: {dropped}")
    write_json(os.path.join(out, "h2.json"), res, indent=1)
    return res


def train_probe(config, policy, n_eps=20) -> list:
    """The first n_eps training episodes through the SAME vec env stage.py builds (decentral, 2 sims here): the mass drawn at reset,
    the step limit the episode used, its length and ending, and the per-step time penalty. Proves the per-episode mass and limit
    apply during training."""
    from stable_baselines3 import PPO
    from copush.decentral import make_vec_env
    stage, cfg = load_stage(config)
    cfg["ppo"]["seed"] = 1
    cfg["env"]["box_start"]["scale"] = stage["widen"]["levels"][0]
    vec = make_vec_env(cfg, 2)
    model = PPO.load(rp(policy), device="cpu")
    vec.seed(1)
    obs, rows = vec.reset(), []
    try:
        while len(rows) < n_eps:
            act, _ = model.predict(obs, deterministic=False)
            obs, _, done, infos = vec.step(act)
            for i in range(0, len(infos), 2):                                      # both ducks of a sim carry the same info
                if done[i] and "episode_stats" in infos[i]:
                    es = infos[i]["episode_stats"]
                    rows.append({"sim": i // 2, "mass": round(es["mass"], 4), "max_steps": es["max_steps"], "steps": es["steps"],
                                 "reason": es["reason"], "time_penalty": round(es["time_penalty"], 6),
                                 "time_cost_if_full": round(es["time_penalty"] * es["max_steps"], 4)})
    finally:
        vec.close()
    return rows[:n_eps]


# ── pipeline and clips ───────────────────────────────────────────────────────

def pipeline(run, config, label, push, workers, limit) -> dict:
    out = os.path.join(run, f"pipeline_{label}")
    if not os.path.exists(rp(os.path.join(out, "results.json"))):
        pc = load_stage(config)[0]["h2"]["pipeline"]
        cmd = [sys.executable, "scripts/rl/rendezvous_eval.py", "eval", "--rendezvous", R6, "--push", push, "--out", out,
               "--box-task-from", config, "--mass-range", str(pc["mass_range"][0]), str(pc["mass_range"][1]),
               "--mass-seed", str(pc["rng_seed"]), "--workers", str(min(workers, MAX_WORKERS))] + (["--starts", str(limit)] if limit else [])
        with open(rp(out + ".log"), "w") as f:
            os.makedirs(os.path.dirname(rp(out)), exist_ok=True)
            if subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode:
                raise SystemExit(f"pipeline eval failed (see {out}.log)")
        log(f"pipeline {label}: done")
    return read_json(os.path.join(out, "results.json"))


def record(config, policy, key, k, mode, label, base) -> dict:
    """One episode as <base>.mp4 and .gif (2x speed). The env and the policy of the main process are built once and reused."""
    from copush.sim import CONTROL_DT
    from copush.video import VideoRecorder
    if _W.get("config") != config:
        _init(config)
    _episode((policy, key, mode, k))                      # builds the env and the policy the first time; the episode is replayed below
    env = _W["env"][key]
    rec = VideoRecorder(env.sim.m, base + ".mp4", fps=25, width=480, height=270)
    every, count = max(1, round(2 / (25 * CONTROL_DT))), [0]

    def hook(st, _):
        if count[0] % every == 0:
            rec.frame(env.sim.d, st, [label, f"box {env.cfg['box']['mass']:.2f} kg, step {env.steps + 1} of {env.max_steps}"])
        count[0] += 1
    env.frame_hook = hook
    try:
        e = _episode((policy, key, mode, k))
    finally:
        env.frame_hook = None
        rec.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".mp4", "-filter_complex",
                    "fps=5,scale=360:-2,split[x][y];[x]palettegen=max_colors=32:stats_mode=diff[p];[y][p]paletteuse=dither=none:diff_mode=rectangle",
                    "-loop", "0", base + ".gif"], check=True)
    return e


def _record_job(args):
    config, policy, key, k, mode, label, base = args
    _init(config)
    return record(config, policy, key, k, mode, label, base)


def record_in_worker(*args) -> dict:
    """record() in a fresh single-use worker process: the env and the video renderer are freed when it exits, so the main process
    stays small however many clips are made."""
    with Pool(1, maxtasksperchild=1) as pool:
        return pool.apply(_record_job, (args,))


def make_gifs(ev, run, config, label, policy, edges) -> list:
    """Four clips of the best pick on the massrange L2 test set: a cooperative success in the light third, one in the heavy third,
    a failure, and a solo test (duck A idle, on the heavy-third start). A third without a cooperative success falls back to any
    success, then to any episode of that third (the clip's kind says so)."""
    done = read_json(os.path.join(run, "gifs", "gifs.json"))
    if done:
        return done
    key = "L2"
    th = C.threshold_of(load_stage(config)[1])
    eps, solo = ev(label, policy, key), ev(label, policy, key, "A_idle")
    coop = lambda e: e["success"] and (C.weaker_share(e["contact_share_a"]) or 0) >= th      # noqa: E731

    def pick(third, used):
        pool = [e for e in eps if third_of(e["mass"], edges) == third and e["id"] not in used]
        for kind, ok in (("cooperative_success", coop), ("success_one_duck_under_25pct", lambda e: e["success"]), ("any_episode", lambda e: True)):
            c = sorted((e for e in pool if ok(e)), key=lambda e: -(C.weaker_share(e["contact_share_a"]) or 0))
            if c:
                return c[0], kind
        return None, None
    plan, used = [], set()
    for third in ("light", "heavy"):
        e, kind = pick(third, used)
        if e:
            used.add(e["id"])
            plan.append((e, "both", f"{kind}_{third}"))
    bad = [e for e in eps if not e["success"] and e["id"] not in used]
    if bad:
        plan.append((bad[0], "both", "failure"))
    if plan:
        heavy = next((p for p in plan if p[2].endswith("_heavy")), plan[0])
        plan.append((solo[heavy[0]["k"]], "A_idle", "solo_test_duck_a_idle"))
    out, gdir = [], rp(os.path.join(run, "gifs"))
    os.makedirs(gdir, exist_ok=True)
    for e, mode, kind in plan:
        name = f"{kind}_start{e['id']:03d}"
        text = "h2 solo test: duck A idle" if mode == "A_idle" else f"h2: {kind.replace('_', ' ')}"
        r = record_in_worker(config, policy, key, e["k"], mode, text, os.path.join(gdir, name))
        if (r["reason"], r["steps"]) != (e["reason"], e["steps"]):
            log(f"gif {name}: the replay ended {r['reason']} at {r['steps']}, the evaluation {e['reason']} at {e['steps']}")
        out.append({"file": name + ".gif", "kind": kind, "mode": mode, "id": e["id"], "mass": r["mass"], "max_steps": r["max_steps"],
                    "reason": r["reason"], "steps": r["steps"], "contact_share_a": r["contact_share_a"], "push_share_a": r["push_share_a"]})
        log(f"gif {name}: start {e['id']}, mass {r['mass']:.3f} kg, limit {r['max_steps']}, {r['reason']} in {r['steps']} steps, "
            f"duck A contact share {r['contact_share_a']}, push share {r['push_share_a']}")
    write_json(os.path.join(run, "gifs", "gifs.json"), out, indent=1)
    return out


# ── report ───────────────────────────────────────────────────────────────────

pc, kn, pp = H.pc, H.kn, H.pp


def wil(k, n):
    lo, hi = C.wilson(k, n)
    return f"{k}/{n} ({100 * lo:.1f} to {100 * hi:.1f}%)"


def paired_thirds(eps: dict, a: tuple, b, th: float, edges, mass_of: list) -> dict:
    """H.paired_all overall and in each mass third; b is one key or a tuple of keys. eps[key] lists are in start order."""
    from cooperation_report import paired
    b = (b,) if isinstance(b, str) else tuple(b)
    val = {"task": lambda e: float(e["success"]),
           "cooperative": lambda e: float(C.is_cooperative(e["success"], e["contact_share_a"], th)),
           "cooperative_push": lambda e: float(C.is_cooperative(e["success"], e["push_share_a"], th))}
    out = {}
    for t in ("all",) + THIRDS:
        idx = [i for i, m in enumerate(mass_of) if t == "all" or third_of(m, edges) == t]
        if len(idx) < 2:
            continue
        sub = {k: [v[i] for i in idx] for k, v in eps.items()}
        out[t] = {name: paired(sub, a, b, f) for name, f in val.items()}
    return out


def table_thirds(title, rows: dict, solo: dict) -> list:
    """rows: {name: {third: summary}}; solo: {name: {mode: {third: summary}}}. One H.table per third."""
    L = []
    for t in ("all",) + THIRDS:
        r = {n: s[t] for n, s in rows.items() if s.get(t)}
        if not r:
            L += [f"### {title}, {t}", "", "no starts", ""]
            continue
        so = {n: {m: v[t] for m, v in d.items() if v.get(t)} for n, d in solo.items() if n in r}
        L += H.table(f"{title}, {t if t == 'all' else t + ' third'}", r, so)
        L += ["Steps to success as a fraction of that episode's limit (mean): " + "; ".join(
            f"{n}: " + ("none" if s.get("steps_frac_mean") is None else f"{s['steps_frac_mean']:.2f}") for n, s in r.items()) + ".", ""]
    return L


def run(a) -> int:
    global RUN
    dry = a.dry_run
    run_dir = RUN + ("-dry" if dry else "")
    stage, cfg = load_stage(CONFIG)
    h, config = stage["h2"], CONFIG
    steps, early, seeds, limit = stage["steps"], h["early_stop_at"], list(h["seeds"]), None
    edges = h["mass_thirds"]
    results = os.path.join(E, "results")
    if dry:                                               # a tiny copy of the config: 2 seeds, 8k steps, 6 starts per eval
        steps, early, seeds, limit = 8192, 4096, seeds[:2], 6
        d = yaml.safe_load(open(rp(CONFIG)))
        d.update(steps=steps, checkpoint_every=4096, max_videos=2)
        d["overrides"]["rl"] = {"eval_every": 4096}
        os.makedirs(rp(run_dir), exist_ok=True)
        config = os.path.join(run_dir, "config.yaml")
        yaml.safe_dump(d, open(rp(config), "w"))
        results = os.path.join(run_dir, "results")
    RUN = run_dir
    h1best = h["h1_best"]
    if H.sha256(h1best) != h["h1_best_sha256"]:
        raise SystemExit(f"{h1best} is not h1 seed 2's pick (sha256 {H.sha256(h1best)})")
    for k in ("check", "clean", "L2"):
        if not os.path.exists(rp(SETS[k][0])):
            raise SystemExit(f"{SETS[k][0]} is missing: run `run_h2_mass_range.py sets` first")
    th = C.threshold_of(cfg)
    ev = Evaluator(run_dir, config, a.workers, limit)
    log(f"h2 start: box mass uniform {h['mass_range']} kg, limits {cfg['env']['max_steps_by_mass']}, time penalty total "
        f"{cfg['reward']['time_penalty_total']}, reward {cfg['reward']['version']}, seeds {seeds}, {steps} duck steps, "
        f"{ev.workers} eval workers" + (" (DRY RUN)" if dry else ""))

    probe_path = os.path.join(results, "train_probe.json")
    if not read_json(probe_path):
        rows = train_probe(config, h1best)
        write_json(probe_path, rows, indent=1)
        log("training probe (first 20 episodes of the training vec env): masses "
            + ", ".join(f"{r['mass']:.3f}" for r in rows) + "; limits " + ", ".join(str(r["max_steps"]) for r in rows))
    probe = read_json(probe_path)

    for m in MODES:                                        # baseline: h1 best on the mass check set
        ev("h1best", h1best, "check", m)
    seeds_res = {f"s{s}": train_seed(ev, config, run_dir, s, steps, early, can_stop=not dry) for s in seeds}
    picks = {k: r["pick_path"] for k, r in seeds_res.items() if not r["early_stopped"]}
    pols = {"h1best": h1best, **picks}
    names = {"h1best": "h1 best (seed 2)", **{k: f"h2 seed {k[1:]} (pick, step {seeds_res[k]['pick']['step']})" for k in picks}}
    for k in picks:                                        # solo tests on the check set
        for m in ("A_idle", "B_idle"):
            ev(f"{k}@{seeds_res[k]['pick']['step']}", picks[k], "check", m)

    def lab(p, key, m):                                    # cache label of policy p's eval: a pick is labelled by its step, so a
        return p if p == "h1best" else f"{p}@{seeds_res[p]['pick']['step']}"   # different pick can never read another pick's cache

    E_ = {}                                                # episodes[set key][policy key][mode]
    for key in ("check", "clean", "L2"):
        E_[key] = {p: {m: ev(lab(p, key, m), pols[p], key, m) for m in MODES} for p in pols}
    # fixed-mass cost check: the picks on the fixed 0.60 kg sets (h1's episodes are committed)
    h1e = read_json(H1_EPISODES)
    for key in ("fixed_clean", "fixed_L2"):
        E_[key] = {p: {m: ev(lab(p, key, m), pols[p], key, m) for m in MODES} for p in picks}
        for p in ("s1", "s2", "s3"):
            E_[key]["h1_" + p] = {m: [dict(e, success=e["reason"] == "success", mass=0.60, max_steps=130) for e in h1e[H1_KEY[key]][p][m]]
                                  for m in MODES}
    S = {key: {p: {m: summarize(e, th) if key.startswith("fixed") else summarize_thirds(e, th, edges) for m, e in v.items()}
               for p, v in d.items()} for key, d in E_.items()}

    # reproduction: h1 s2 on 10 starts of each fixed set under the new code against h1's committed episodes
    repro = {"fields": ["id", "reason", "steps", "contact_share_a", "push_share_a", "fell", "contact_impulse", "push_impulse"],
             "checked": 0, "different": []}
    rev = Evaluator(run_dir, config, a.workers, 10, subdir="repro")
    for key in ("fixed_clean", "fixed_L2"):
        new = rev("h1s2", h1best, key, "both")
        for n_, o in zip(new, h1e[H1_KEY[key]]["s2"]["both"][:10]):
            repro["checked"] += 1
            if any(n_[f] != o[f] for f in repro["fields"]):
                repro["different"].append([key, o["id"]])
    log(f"reproduction of h1 s2 on 10 starts of each fixed set: {repro['checked']} episodes checked, {len(repro['different'])} different")

    # paired comparisons
    pair, mass_of = {}, {key: [e["mass"] for e in E_[key]["h1best"]["both"]] for key in ("check", "clean", "L2")}
    if picks:
        for key in ("check", "clean", "L2"):
            pair[key] = paired_thirds({p: E_[key][p]["both"] for p in pols}, tuple(picks), "h1best", th, edges, mass_of[key])
        for key in ("fixed_clean", "fixed_L2"):
            from cooperation_report import paired
            eps = {p: E_[key][p]["both"] for p in E_[key]}
            val = {"task": lambda e: float(e["success"]),
                   "cooperative": lambda e: float(C.is_cooperative(e["success"], e["contact_share_a"], th))}
            pair[key] = {"n": len(eps["h1_s2"]), "vs_h1_s2": H.paired_all(eps, tuple(picks), "h1_s2", th),
                         "vs_h1_three_picks": {k: paired(eps, tuple(picks), ("h1_s1", "h1_s2", "h1_s3"), v) for k, v in val.items()}}

    # decision rule on the check set
    dec = {"threshold": th}
    if picks:
        c = pair["check"]["all"]["cooperative"]
        solo_cells = {}
        for p in picks:
            for m in ("A_idle", "B_idle"):
                eps = by_third(E_["check"][p][m], edges)
                for t in THIRDS:
                    ks = sum(e["success"] for e in eps[t])
                    solo_cells[f"{p}/{m}/{t}"] = {"k": ks, "n": len(eps[t]), "rate": ks / len(eps[t]) if eps[t] else None,
                                                  "wilson": list(C.wilson(ks, len(eps[t]))) if eps[t] else None}
        dec.update(cooperative_vs_h1=c, cooperative_measurably_above=bool(c["measurable"] and c["diff"] > 0), solo=solo_cells,
                   solo_under_10pct_every_third=all((v["rate"] or 0.0) < 0.10 for v in solo_cells.values()))
        dec["h2_works"] = bool(dec["cooperative_measurably_above"] and dec["solo_under_10pct_every_third"])

    # full pipeline with a mass per start
    pipe, gifs, best = {}, [], None
    if picks:
        best = max(picks, key=lambda p: (seeds_res[p]["pick"]["cooperative"], seeds_res[p]["pick"]["task"]))
        docs = {"h1best": pipeline(run_dir, config, "h1best", h1best, a.workers, limit),
                best: pipeline(run_dir, config, best, picks[best], a.workers, limit)}
        pe = {k: [dict(e, success=e["push_success"]) for e in d["episodes"]] for k, d in docs.items()}
        pm = [e["mass"] for e in pe["h1best"]]
        assert pm == [e["mass"] for e in pe[best]], "the two pipeline runs drew different masses"
        pipe = {"best": best, "masses_seed": h["pipeline"]["rng_seed"],
                "summary": {k: {t: {"cooperation": C.summarize(sub, th), "arrived": sum(e["arrived"] for e in sub)}
                                for t, sub in by_third(v, edges).items() if sub} for k, v in pe.items()},
                "push_reasons": {k: docs[k]["summary"]["all"]["push_reasons"] for k in docs},
                "paired_best_minus_h1best": paired_thirds(pe, (best,), "h1best", th, edges, pm),
                "episodes": {k: [{f: e.get(f) for f in ("i", "id", "kind", "mass", "max_steps", "arrived", "push_reason", "push_steps",
                                                         "push_share_a", "contact_share_a")} for e in v] for k, v in pe.items()}}
        gifs = make_gifs(ev, run_dir, config, f"{best}@{seeds_res[best]['pick']['step']}", picks[best], edges)
        gdir = rp(os.path.join(E, "gifs")) if not dry else rp(os.path.join(run_dir, "gifs_out"))
        os.makedirs(gdir, exist_ok=True)
        for g in gifs:
            shutil.copyfile(rp(os.path.join(run_dir, "gifs", g["file"])), os.path.join(gdir, g["file"]))

    doc = {"config": config, "dry_run": dry, "mass_range": h["mass_range"], "max_steps_by_mass": cfg["env"]["max_steps_by_mass"],
           "time_penalty_total": cfg["reward"]["time_penalty_total"], "reward_version": cfg["reward"]["version"], "steps": steps,
           "threshold": th, "h1_best": h1best, "seeds": seeds_res, "names": names, "summary": S, "paired": pair, "decision": dec,
           "reproduction_of_h1_s2": repro, "pipeline": pipe, "gifs": gifs, "train_probe": probe,
           "sets": {k: v[0] for k, v in SETS.items()}, "mass_thirds": edges}
    write_json(os.path.join(results, "results.json"), doc, indent=1)
    keep = ("id", "reason", "steps", "mass", "max_steps", "contact_share_a", "push_share_a", "fell")
    write_json(os.path.join(results, "episodes.json"),
               {key: {p: {m: [{k: e[k] for k in keep} for e in v] for m, v in d.items()} for p, d in dd.items()} for key, dd in E_.items()},
               separators=(",", ":"))
    write_report(doc, E_, S, pair, dec, pipe, gifs, seeds_res, names, pols, picks, probe, repro, cfg, th, results, dry, best)
    log(f"h2 done: results in {results}")
    return 0


def write_report(doc, E_, S, pair, dec, pipe, gifs, seeds_res, names, pols, picks, probe, repro, cfg, th, results, dry, best) -> None:
    L = ["# h2 mass range: results", "",
         "Written by `scripts/rl/run_h2_mass_range.py`" + (" (DRY RUN)" if dry else "") + f". Box mass uniform in {doc['mass_range']} kg per episode, "
         f"step limit by mass {doc['max_steps_by_mass']}, time penalty {doc['time_penalty_total']} / limit per step, reward {doc['reward_version']}. "
         f"Deterministic, one episode per start, each at its own recorded mass and limit. Cooperative success = task success and each duck at "
         f"least {round(100 * th)}% of the pushing (contact impulse unless stated); 95% Wilson intervals. Mass thirds: light "
         f"{doc['mass_thirds'][0]} to {doc['mass_thirds'][1]}, middle to {doc['mass_thirds'][2]}, heavy to {doc['mass_thirds'][3]} kg.", "",
         "## Training", "", "| seed | early check (400k) | pick (step) | check set at the pick: cooperative / task | wall time |", "|---|---|---|---|---|"]
    for k, r in seeds_res.items():
        ec = r["early_check"]
        L.append(f"| {r['seed']} | {ec['task_successes']}/{ec['n']} task successes at {ec['step']} | "
                 + ("stopped early (0 successes)" if r["early_stopped"] else
                    f"{r['pick']['step']} | {r['pick']['cooperative']}/{r['pick']['n']} / {r['pick']['task']}/{r['pick']['n']} | "
                    f"{(r['wall_s'] or 0) / 60:.0f} min") + " |")
    L += ["", "Check set, every evaluated checkpoint (cooperative successes / task successes):", ""]
    for k, r in seeds_res.items():
        if not r["early_stopped"]:
            L.append(f"- seed {r['seed']}: " + ", ".join(f"{c['step'] // 1000}k {c['cooperative']}/{c['task']}" for c in r["curve"])
                     + f". Near-duplicate checkpoints not evaluated (the later of each pair is used): {r['near_duplicates_dropped']}.")
    L += ["", "First training episodes (the training vec env, 2 sims; masses vary and the limit follows the table, time cost of a full "
              "episode is the same at every mass):", "", "| mass (kg) | limit | steps | ending | time penalty per step | x limit |", "|---|---|---|---|---|---|"]
    L += [f"| {r['mass']:.3f} | {r['max_steps']} | {r['steps']} | {r['reason']} | {r['time_penalty']} | {r['time_cost_if_full']} |" for r in probe]
    L += ["", "## Results", ""]
    title = {"check": "Check set (mass check set, L2 start noise; picking and the decision rule)",
             "clean": "Test set: massrange clean, 200 starts", "L2": "Test set: massrange L2, 200 starts"}
    for key in ("check", "clean", "L2"):
        L += table_thirds(title[key], {names[p]: S[key][p]["both"] for p in pols},
                          {names[p]: {m: S[key][p][m] for m in ("A_idle", "B_idle")} for p in pols})
        if picks:
            for t, pr in pair[key].items():
                L += [f"h2 ({len(picks)} seeds averaged per start) minus h1 best, same starts, {t if t == 'all' else t + ' third'}, percentage points: "
                      f"task success {pp(pr['task'])}. Cooperative success (contact impulse) {pp(pr['cooperative'])}. "
                      f"Cooperative (along the line) {pp(pr['cooperative_push'])}.", ""]
    if picks:
        L += ["## Fixed-mass cost check (0.60 kg, 130 steps, the h1 config; 200 starts; h1 numbers are h1's committed episodes)", "",
              f"h1 s2 reproduced on 10 starts of each set under the new code: {repro['checked']} episodes checked, "
              f"{len(repro['different'])} different ({repro['different']}).", ""]
        for key in ("fixed_clean", "fixed_L2"):
            rows = {("h2 " + p if p in picks else "h1 seed " + p[4:]): S[key][p]["both"] for p in S[key]}
            solo = {("h2 " + p if p in picks else "h1 seed " + p[4:]): {m: S[key][p][m] for m in ("A_idle", "B_idle")} for p in S[key]}
            L += H.table(f"{key.replace('_', ' ')} (`{SETS[key][0]}`)", rows, solo)
            pr = pair[key]
            L += [f"h2 (seeds averaged) minus h1 seed 2, same starts, percentage points: task success {pp(pr['vs_h1_s2']['task'])}. Cooperative "
                  f"{pp(pr['vs_h1_s2']['cooperative'])}.", f"h2 minus the three h1 picks averaged: task success {pp(pr['vs_h1_three_picks']['task'])}. "
                  f"Cooperative {pp(pr['vs_h1_three_picks']['cooperative'])}.", ""]
        L += ["## Decision rule (check set)", "",
              f"1. Cooperative success of h2 (seeds averaged) measurably above h1 best on the same randomized-mass starts: "
              f"**{'yes' if dec['cooperative_measurably_above'] else 'no'}** ({pp(dec['cooperative_vs_h1'])}).",
              "2. Both solo tests under 10% task success in EVERY mass third for every seed's pick: **"
              + ("yes" if dec["solo_under_10pct_every_third"] else "no") + "**. k of n (95% interval):", "",
              "| pick | mode | light | middle | heavy |", "|---|---|---|---|---|"]
        for p in picks:
            for m in ("A_idle", "B_idle"):
                L.append(f"| {names[p]} | {MODE_LABEL[m]} | " + " | ".join(
                    wil(dec["solo"][f"{p}/{m}/{t}"]["k"], dec["solo"][f"{p}/{m}/{t}"]["n"]) for t in THIRDS) + " |")
        L += ["", f"**h2 works: {'yes' if dec['h2_works'] else 'no'}** (both conditions).", "",
              "## Full pipeline (r6 rendezvous, then the push policy; a box mass per start, seed "
              f"{pipe['masses_seed']}, same masses for both; limit by mass; `{RV_SET}`)", "",
              "| push policy | third | n | docked | task success | **cooperative success (contact impulse)** | cooperative (along the line) |",
              "|---|---|---|---|---|---|---|"]
        for k, d in pipe["summary"].items():
            for t, s in d.items():
                c = s["cooperation"]
                L.append(f"| {names[k]} | {t} | {c['n']} | {s['arrived']}/{c['n']} | {pc(c['task'])} | **{pc(c['cooperative']['contact'])}** | "
                         f"{pc(c['cooperative']['push'])} |")
        for t, pr in pipe["paired_best_minus_h1best"].items():
            L += ["", f"{names[pipe['best']]} minus h1 best, same starts and masses, {t}: task success {pp(pr['task'])}. Cooperative {pp(pr['cooperative'])}."]
        L += ["", "Push endings: " + "; ".join(f"{names[k]}: " + ", ".join(f"{r} {v}" for r, v in d.items()) for k, d in pipe["push_reasons"].items()) + ".",
              "", "## Clips", ""]
        L += [f"- `{g['file']}`: {g['kind'].replace('_', ' ')}, start {g['id']}, mass {g['mass']:.3f} kg, limit {g['max_steps']}, ended {g['reason']} in "
              f"{g['steps']} steps, duck A contact share {g['contact_share_a']}, push share {g['push_share_a']}" for g in gifs]
    open(rp(os.path.join(results, "results.md")), "w").write("\n".join(L) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=("run", "sets"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=MAX_WORKERS, help=f"evaluation workers (at most {MAX_WORKERS})")
    ap.add_argument("--force", action="store_true", help="sets: overwrite existing set files")
    a = ap.parse_args()
    return {"run": run, "sets": cmd_sets}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
