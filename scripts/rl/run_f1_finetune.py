#!/usr/bin/env python3
"""Stage 3, f1: n1 seed 1 (the 2-duck no-partner policy) trained on at N = 3 ducks.
Plan: experiments/stage3-scaling/decentralized/f1-finetune/PLAN.md. Config: config.yaml in that folder.

    scripts/rl.sh scripts/rl/run_f1_finetune.py --workers $WORKERS > runs/f1.log 2>&1        # everything, in the plan's order
    scripts/rl.sh scripts/rl/run_f1_finetune.py --dry-run > runs/f1_dry.log 2>&1             # tiny end-to-end test
  two processes with disjoint seeds, then the report (see "Two processes" below):
    scripts/rl.sh scripts/rl/run_f1_finetune.py --stage train picks --seeds 1 2 3 4 --workers 6 > runs/f1_a.log 2>&1
    scripts/rl.sh scripts/rl/run_f1_finetune.py --stage start train picks --seeds 5 6 --workers 6 > runs/f1_b.log 2>&1
    scripts/rl.sh scripts/rl/run_f1_finetune.py --stage report gifs > runs/f1_report.log 2>&1

Arms (both start from n1 seed 1's pick, the same PPO settings as n1): fine-tune, seeds 1 to 3, 1M duck steps, read at 50k,
200k and 1M; specialist, seeds 4 to 6, 2M duck steps. PPO = proximal policy optimization.

Step units. A duck step is one duck's action: the unit stage.py and stable-baselines3 count for a per-duck policy (each duck
of each simulator is one entry of the vectorized env, copush/decentral.py DuckVecEnv). At N = 3, 3 duck steps are 1
simulator step. Every step count here is duck steps ADDED at N = 3: stage.py restarts the counter at 0 on a warm start, so
checkpoints are named by added steps and the starting policy's own 1,201,408 steps (at N = 2) are never in a budget. One
PPO update holds n_envs x n_steps x N duck steps (8 x 256 x 3 = 6,144), so a checkpoint "at 50k" is saved at the last
update at or before 50,000 (49,152); the exact step of every checkpoint is in the results, in both units.

Stages (--stage, default all of them in this order):
  start    the starting policy with no training: check, clean and L2 sets, each duck held still on the check set, push-log
           replays. Cached under the label `start` (z1 ran the same episodes; they are rerun here so f1 reads one cache).
  train    per seed (--seeds, default every seed in the plan's order): stage.py once per kept checkpoint, then that
           checkpoint on the check set (200 starts, all ducks active, clean start noise as z1's check-set runs: the set
           file's start_noise is none). The first seed's speed is written to timing.json at its first checkpoint at or past
           100k duck steps; with --max-projected-hours H the run stops there (exit code 3) when the projection is above H.
  picks    per seed and budget: the checkpoint at or before the budget with the most cooperative successes on the check set
           (ties: task successes, mean final overlap, earlier step). Each pick: the clean and L2 test sets, each duck held
           still on the check set; the 200k picks and the specialists also get the push-log replays (the first 30
           big-turn starts by id of each test set).
  report   reads the caches only and writes results.json, results.md and episodes.json, with the decision rule.
  gifs     the clips, in their own stage so a rendering problem cannot block the numbers.

Restart-safe: every evaluation is one JSON file in <run dir>/evals or /pushlog (written once, atomically), training resumes
from the last kept checkpoint of the seed (a kill loses at most the piece in progress). Two processes: give them disjoint
--seeds; each seed's files are in its own folder or carry its label, a lock file per seed refuses a second process, only
the `start` stage writes the `start` files, and `report` only reads the run folder.
"""
from __future__ import annotations

import argparse
import atexit
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import run_z1_zeroshot as Z  # noqa: E402
import scaling_setup as S  # noqa: E402
from copush.angles import TURN_BIN_NAMES, turn_bin  # noqa: E402
from copush.experiments import load_stage  # noqa: E402

E = "experiments/stage3-scaling/decentralized/f1-finetune"
CONFIG = f"{E}/config.yaml"
RUN = "runs/stage3-scaling/f1"
KEYS = ("checks", "clean", "L2")
TESTS = ("clean", "L2")
STAGES = ("start", "train", "picks", "report", "gifs")
METRICS = {"cooperative": "cooperative", "task": "success", "centre": "success_centre"}
EXIT_TOO_SLOW = 3
_W: dict = {}


# ── small helpers (no simulator; tests/test_f1.py) ───────────────────────────

def log(msg: str, also: str = None) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    if also:
        os.makedirs(os.path.dirname(S.rp(also)), exist_ok=True)
        with open(S.rp(also), "a") as f:
            f.write(line + "\n")


def write_json(path: str, doc, indent=1) -> None:
    """Atomic: a kill never leaves half a file."""
    p = S.rp(path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        json.dump(doc, f, indent=indent)
    os.replace(p + ".tmp", p)


def rollout_duck_steps(cfg: dict) -> int:
    """Duck steps in one PPO update: simulators x steps per simulator x ducks per simulator."""
    return int(cfg["ppo"]["n_envs"]) * int(cfg["ppo"]["n_steps"]) * int(cfg["env"]["n_ducks"])


def floor_step(nominal: int, rollout: int) -> int:
    """The last PPO update boundary at or before `nominal` duck steps (a budget is never exceeded)."""
    return (int(nominal) // int(rollout)) * int(rollout)


def sim_steps(duck_steps: int, n: int):
    """Simulator steps for a number of duck steps with n ducks (an int when it divides)."""
    return duck_steps // n if duck_steps % n == 0 else duck_steps / n


def both_units(duck_steps: int, n: int) -> str:
    return f"{duck_steps:,} duck steps ({sim_steps(duck_steps, n):,.0f} simulator steps)"


def dedupe(steps: list, gap: int) -> list:
    """Checkpoints less than `gap` steps apart count once: the later one (as n2)."""
    steps = sorted(steps)
    return [s for i, s in enumerate(steps) if i + 1 == len(steps) or steps[i + 1] - s >= gap]


def pick_key(c: dict):
    """Most cooperative successes; ties: task successes, mean final overlap, earlier step."""
    return (c["coop"], c["task"], c["overlap_mean"], -c["step"])


def pick(curve: list, budget: int) -> dict:
    """The plan's pick at a budget: the best check-set checkpoint among those at or before the budget."""
    rows = [c for c in curve if c["nominal"] <= budget]
    if not rows:
        raise ValueError(f"no checkpoint at or before {budget}")
    return max(rows, key=pick_key)


def still_rising(curve: list) -> dict:
    """Is the check-set curve still rising at its last checkpoint? Yes when the last checkpoint has strictly more
    cooperative successes than every earlier one (the plan gives no definition; this one is stated in the results)."""
    last, before = curve[-1], curve[:-1]
    return {"last_step": last["step"], "last_coop": last["coop"], "best_before": max((c["coop"] for c in before), default=None),
            "last_minus_previous": last["coop"] - before[-1]["coop"] if before else None,
            "rising": bool(before) and last["coop"] > max(c["coop"] for c in before)}


def paired(a: list, b: list) -> dict:
    """a and b: one list of 0/1 per seed, over the same starts in the same order. Per start, the mean over a's seeds minus
    the mean over b's seeds; the mean of that over starts in percentage points with a normal 95% interval. Also each seed
    of a minus b's per-start mean, and the AGENTS.md "measurable" test (interval excludes 0, every seed on the same side)."""
    n = len(a[0])
    ma = [sum(s[i] for s in a) / len(a) for i in range(n)]
    mb = [sum(s[i] for s in b) / len(b) for i in range(n)]
    c = Z.mean_ci([100.0 * (x - y) for x, y in zip(ma, mb)])
    per = []
    for s in a:
        cs = Z.mean_ci([100.0 * (s[i] - mb[i]) for i in range(n)])
        per.append({"rate": sum(s) / n, "diff_points": cs["mean"], "ci_points": [cs["lo"], cs["hi"]]})
    excl = c["lo"] > 0 or c["hi"] < 0
    same = all(p["diff_points"] != 0 and (p["diff_points"] > 0) == (c["mean"] > 0) for p in per)
    return {"n_starts": n, "seeds_a": len(a), "seeds_b": len(b), "rate_a": sum(ma) / n, "rate_b": sum(mb) / n,
            "rates_a": [sum(s) / n for s in a], "rates_b": [sum(s) / n for s in b],
            "diff_points": c["mean"], "ci_points": [c["lo"], c["hi"]], "per_seed_a": per,
            "interval_excludes_0": bool(excl), "seeds_same_side": bool(same), "measurable": bool(excl and same)}


def wording(diff_points: float, lo_points: float, specialist_rate: float, within: float = 5.0, floor: float = 0.20) -> dict:
    """The plan's four wordings for fine-tune minus specialist (points) with the interval's lower end and the specialist's
    own cooperative success. "Does not scale" when the difference is below -within. Otherwise, with the specialist below
    `floor`, "empty pass" (the rule is met with neither policy working; no scaling is claimed). Otherwise "scales, clearly"
    when the interval's lower end is at or above -within, else "scales on the point estimate"."""
    eps = 1e-9
    neither = specialist_rate < floor
    if diff_points < -within - eps:
        w = "does not scale"
    elif neither:
        w = "empty pass"
    elif lo_points >= -within - eps:
        w = "scales, clearly"
    else:
        w = "scales on the point estimate"
    return {"wording": w, "neither_works": bool(neither), "claims_scaling": w in ("scales, clearly", "scales on the point estimate")}


def sentence(d: dict, n: int) -> str:
    """The rule's outcome in words, from a decision row."""
    head = (f"Neither works at N = {n}: the specialist's cooperative success is {100 * d['specialist_rate']:.1f}%, below "
            f"{100 * d['specialist_floor']:.0f}%. " if d["neither_works"] else "")
    ps = d.get("pick_steps")
    at = f"; picks at {', '.join(f'{x:,}' for x in ps)} duck steps" if ps else ""
    lead = "REPORTED ONLY, NOT SCORED (not under 20% of the specialist's steps)" if d.get("scored") is False else d["wording"].upper()
    return (head + f"{lead}: the fine-tune at budget {d['budget']:,} duck steps ({sim_steps(d['budget'], n):,.0f} simulator steps{at}) "
            f"is {d['diff_points']:+.1f} points from the "
            f"specialist ({d['ci_points'][0]:+.1f} to {d['ci_points'][1]:+.1f}); fine-tune {100 * d['finetune_rate']:.1f}%, specialist "
            f"{100 * d['specialist_rate']:.1f}%, {d['n_starts']} starts, {d['seeds_finetune']} and {d['seeds_specialist']} seeds.")


def take_lock(path: str, what: str) -> None:
    """One process per seed (and one for the start policy): refuse when another live process holds the lock."""
    p = S.rp(path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    while True:
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                pid = int(open(p).read().split()[0])
            except (OSError, ValueError, IndexError):
                pid = 0
            if pid == os.getpid():
                return
            alive = False
            if pid > 0:
                try:
                    os.kill(pid, 0)
                    alive = True
                except ProcessLookupError:
                    alive = False
                except OSError:
                    alive = True
            if alive:
                raise SystemExit(f"{what} is being worked on by process {pid} ({path}); give the two processes disjoint --seeds")
            os.remove(p)                                   # a stale lock of a killed process
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    atexit.register(lambda: os.path.exists(p) and os.remove(p))


# ── one episode in a worker (as run_z1_zeroshot, for any policy file) ────────

def _init(policy, n, key, plog):
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(policy=policy, n=n, key=key, plog=plog, env=None, act=None, doc=Z.set_doc(n, key))


def eval_cfg(n: int, key: str) -> dict:
    """The evaluation env of a set, exactly z1's: the N-duck task, 4 stacked views, L2 start noise on the L2 set and clean
    starts on the check and clean sets (their files' start_noise is none)."""
    return S.n_cfg(n, noise=S.L2_NOISE if key == "L2" else S.CLEAN_NOISE, extra={"obs": {"history_steps": 4}})


def _env():
    if _W["env"] is None:
        from copush.env import CoPushEnv
        cfg = eval_cfg(_W["n"], _W["key"])
        if _W["plog"]:
            cfg["env"]["push_log"] = True
        _W["env"] = CoPushEnv(cfg, split="eval")
        from stable_baselines3 import PPO
        from copush.decentral import decentral_action
        model, env = PPO.load(S.rp(_W["policy"]), device="cpu"), _W["env"]
        _W["act"] = lambda obs: decentral_action(model, env.state, False)
    return _W["env"]


def _episode(job):
    mode, k = job
    env, doc = _env(), _W["doc"]
    start = doc["starts"][k]
    es = S.run_episode(env, _W["act"], start, doc["episode_seed0"] + start["id"], mode)
    r = S.record(es, start, k)
    r.update(mode=mode, success_overlap_step=es.get("success_overlap_step"), success_centre_step=es.get("success_centre_step"))
    if _W["plog"]:
        r["push_log"] = list(env.push_log)
    return r


class Ev:
    """Evaluations of a policy on the N-duck sets, one cached JSON file per (label, set, mode)."""

    def __init__(self, run: str, n: int, workers: int, limit, n_rep: int, big: float):
        self.run, self.n, self.workers, self.n_rep, self.big = run, n, workers, n_rep, big
        self.T = {key: Z.turns(n, key) for key in KEYS}
        self.ks = {key: list(range(len(self.T[key])))[:limit] for key in KEYS}
        self.replay_ks = {key: [k for k in range(len(self.T[key])) if self.T[key][k] > big][:n_rep] for key in TESTS}

    def path(self, label, key, mode, plog=False) -> str:
        return os.path.join(self.run, "pushlog" if plog else "evals", f"{label}__{key}__{mode}.json")

    def load(self, label, key, mode="all", plog=False, ks=None, sha=None):
        """The cached episodes, or None. A cache made with other starts or another policy file is an error, never reused."""
        got = S.read_json(self.path(label, key, mode, plog))
        if not got:
            return None
        want = ks if ks is not None else (self.replay_ks[key] if plog else self.ks[key])
        if got["ks"] != want or (sha and got["policy_sha256"] != sha):
            raise SystemExit(f"{self.path(label, key, mode, plog)} was made with other starts or another policy file; "
                             "move it away to rerun it")
        return got

    def need(self, label, key, mode="all", plog=False) -> list:
        got = self.load(label, key, mode, plog)
        if not got:
            raise SystemExit(f"missing evaluation {self.path(label, key, mode, plog)}: run the earlier stages first")
        return got["episodes"]

    def __call__(self, label: str, policy: str, key: str, mode: str = "all", plog: bool = False) -> list:
        ks = self.replay_ks[key] if plog else self.ks[key]
        sha = Z.sha256(policy)
        got = self.load(label, key, mode, plog, ks, sha)
        if got:
            return got["episodes"]
        if not ks:
            eps, dt, w = [], 0.0, 0
        else:
            from copush.memguard import cap_workers
            t0, w = time.time(), min(cap_workers(self.workers), len(ks))
            with Pool(w, initializer=_init, initargs=(policy, self.n, key, plog)) as p:
                eps = sorted(p.map(_episode, [(mode, k) for k in ks], chunksize=2), key=lambda e: e["k"])
            dt = time.time() - t0
        write_json(self.path(label, key, mode, plog),
                   {"label": label, "policy": policy, "policy_sha256": sha, "n": self.n, "set": S.SETS[key].format(n=self.n),
                    "mode": mode, "start_noise": "L2" if key == "L2" else "clean", "ks": ks, "seconds": round(dt, 1), "workers": w,
                    "machine": S.machine(), "episodes": eps}, indent=None)
        log(f"{label} {key} {mode}{' (push log)' if plog else ''}: task {sum(e['success'] for e in eps)}/{len(eps)}, cooperative "
            f"{sum(e['cooperative'] for e in eps)}, {dt:.0f} s with {w} workers")
        return eps


# ── setup ────────────────────────────────────────────────────────────────────

class Ctx:
    pass


def check_ppo_is_n1(cfg: dict, n1_config: str, dry: bool, who: str = "f1") -> None:
    """Stop unless the config's PPO settings are n1's (the seed aside; a dry run may use fewer training simulators)."""
    ppo1 = load_stage(n1_config)[1]["ppo"]
    differs = sorted(k for k in ppo1 if k != "seed" and ppo1[k] != cfg["ppo"][k])
    if differs != (["n_envs"] if dry and cfg["ppo"]["n_envs"] != ppo1["n_envs"] else []):
        raise SystemExit(f"PPO settings differ from n1's in {differs}; {who} must train with n1's")


def setup(a) -> Ctx:
    c = Ctx()
    c.dry = a.dry_run
    c.run = RUN + ("-dry" if c.dry else "")
    c.results = os.path.join(c.run, "results") if c.dry else f"{E}/results"
    c.gdir = os.path.join(c.run, "gifs_out") if c.dry else f"{E}/gifs"
    c.config, c.workers, limit = CONFIG, a.workers, None
    stage, _ = load_stage(CONFIG)
    f = dict(stage["f1"])
    if c.dry:                                                  # a copy of the config with tiny sizes
        dr = f["dry_run"]
        d = yaml.safe_load(open(S.rp(CONFIG)))
        d["overrides"]["ppo"] = {"n_envs": dr["n_envs"]}
        for k in ("arms", "rule_budget", "timing_at", "replay_starts", "dedup_steps"):
            d["f1"][k] = dr[k]
        c.config = os.path.join(c.run, "config.yaml")
        os.makedirs(S.rp(c.run), exist_ok=True)
        if not os.path.exists(S.rp(c.config)) or yaml.safe_load(open(S.rp(c.config))) != d:
            with open(S.rp(c.config) + ".tmp", "w") as fh:
                yaml.safe_dump(d, fh)
            os.replace(S.rp(c.config) + ".tmp", S.rp(c.config))
        limit, c.workers, f = dr["starts"], 1, d["f1"]
    c.stage, c.cfg = load_stage(c.config)
    c.f, c.n = f, int(f["n"])
    if c.cfg["env"]["n_ducks"] != c.n:
        raise SystemExit("the config's env.n_ducks is not f1.n")
    check_ppo_is_n1(c.cfg, f["n1_config"], c.dry)
    c.rollout = rollout_duck_steps(c.cfg)
    c.arms = f["arms"]                                          # in the plan's order: finetune, specialist
    c.seed_arm = {s: name for name, arm in c.arms.items() for s in arm["seeds"]}
    c.all_seeds = [s for arm in c.arms.values() for s in arm["seeds"]]
    c.seeds = [s for s in c.all_seeds if not a.seeds or s in a.seeds]
    bad = [s for s in (a.seeds or []) if s not in c.all_seeds]
    if bad:
        raise SystemExit(f"--seeds {bad} are not in the plan ({c.all_seeds})")
    c.max_hours = a.max_projected_hours
    c.ev = Ev(c.run, c.n, c.workers, limit, int(f["replay_starts"]), float(f["big_turn_deg"]))
    c.ducks = "abcde"[:c.n]
    return c


def ckpt_path(c: Ctx, seed: int, step: int) -> str:
    return os.path.join(c.run, f"s{seed}", "checkpoints", f"ckpt_{step}.zip")


def label_of(seed: int, nominal: int) -> str:
    return f"s{seed}@{nominal}"


def planned_checkpoints(c: Ctx, arm: str) -> list:
    """(nominal, step) per kept checkpoint of an arm: the last PPO update at or before each of the plan's steps; those
    closer than dedup_steps count once (the later one)."""
    rows = [(nom, floor_step(nom, c.rollout)) for nom in c.arms[arm]["checkpoints"]]
    if any(st <= 0 for _, st in rows):
        raise SystemExit(f"a checkpoint of {arm} is before the first PPO update ({c.rollout} duck steps)")
    keep = set(dedupe([st for _, st in rows], int(c.f["dedup_steps"])))
    out, seen = [], set()
    for nom, st in reversed(rows):                              # of two nominal steps on one update, the later nominal
        if st in keep and st not in seen:
            out.append((nom, st))
            seen.add(st)
    return out[::-1]


def check_start(c: Ctx, block: str = "f1") -> None:
    """Stop unless the starting policy file is n1 seed 1's pick and the config warm-starts from it. `block` is the name of
    the config block that names it (only used in the message)."""
    got = Z.sha256(c.f["start"])
    if got != c.f["start_sha256"]:
        raise SystemExit(f"{c.f['start']} is not n1 seed 1's pick (sha256 {got}); nothing was trained")
    if c.stage["warm_start"] != c.f["start"]:
        raise SystemExit(f"the config's warm_start must be {block}.start (n1 seed 1's pick)")


# ── stage: the starting policy ───────────────────────────────────────────────

def policy_evals(c: Ctx, label: str, policy: str, push: bool) -> None:
    """The evaluations every reported policy gets: tests, each duck held still on the check set, push-log replays."""
    for key in TESTS:
        c.ev(label, policy, key)
    for d in c.ducks:
        c.ev(label, policy, "checks", f"hold_{d}")
    if push:
        for key in TESTS:
            c.ev(label, policy, key, plog=True)


def stage_start(c: Ctx) -> None:
    take_lock(os.path.join(c.run, "start.lock"), "the starting policy")
    check_start(c)
    c.ev("start", c.f["start"], "checks")
    policy_evals(c, "start", c.f["start"], push=True)
    log("start policy: evaluations done (label `start`; the same episodes z1 ran, cached here under their own name)")


# ── stage: train ─────────────────────────────────────────────────────────────

def stage_py(config: str, seed: int, out: str, steps: int) -> float:
    logf = S.rp(os.path.join(out, "train.log"))
    os.makedirs(os.path.dirname(logf), exist_ok=True)
    t0 = time.time()
    with open(logf, "a") as f:
        r = subprocess.run([sys.executable, "scripts/rl/stage.py", "--config", config, "--seed", str(seed), "--out", out,
                            "--steps", str(steps)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"stage.py failed for seed {seed} (see {out}/train.log)")
    return time.time() - t0


def curve_row(c: Ctx, nominal: int, step: int, eps: list) -> dict:
    s, T = Z.stats(eps), c.ev.T["checks"]
    return {"nominal": nominal, "step": step, "sim_steps": sim_steps(step, c.n), "coop": s["cooperative"]["k"], "task": s["task"]["k"],
            "centre": s["centre"]["k"], "overlap_mean": s["final_overlap_mean"], "n": s["n"], "falls": s["falls"]["k"],
            "timeouts": s["timeouts"]["k"],
            "coop_by_turn": {b: [sum(e["cooperative"] for e in eps if turn_bin(T[e["k"]]) == b), sum(turn_bin(T[e["k"]]) == b for e in eps)]
                             for b in TURN_BIN_NAMES}}


def planned_eval_episodes(c: Ctx) -> int:
    """Episodes of the whole run, for the time estimate: every checkpoint on the check set, then per reported policy
    (the starting policy and every pick, counting a pick per budget) two test sets and N held-still runs, and the replays."""
    n_set = len(c.ev.ks["checks"])
    ckpts = sum(len(arm["seeds"]) * len(planned_checkpoints(c, name)) for name, arm in c.arms.items())
    pols = 1 + sum(len(arm["seeds"]) * len(arm["budgets"]) for arm in c.arms.values())
    push = 1 + len(c.arms["finetune"]["seeds"]) + len(c.arms["specialist"]["seeds"])
    return ckpts * n_set + n_set + pols * (len(TESTS) + c.n) * n_set + push * sum(len(v) for v in c.ev.replay_ks.values())


def write_timing(c: Ctx, seed: int, prog: dict, first: bool) -> dict:
    """The speed of this seed at its first checkpoint at or past timing_at, and the projection for the whole run."""
    out = os.path.join(c.run, f"s{seed}")
    ph = [p for p in prog["phases"] if p.get("eval_s") is not None]
    last = ph[-1]
    train_s = last["train_wall_s"]
    proc = [p["process_s"] for p in ph]
    overhead = None
    if all(x is not None for x in proc) and train_s is not None:
        overhead = max(0.0, sum(proc) - train_s) / len(ph)
    ev_s, ev_n = sum(p["eval_s"] for p in ph), sum(p["eval_episodes"] for p in ph)
    rate = last["step"] / train_s if train_s else None
    total = sum(len(arm["seeds"]) * planned_checkpoints(c, name)[-1][1] for name, arm in c.arms.items())
    n_ph = sum(len(arm["seeds"]) * len(planned_checkpoints(c, name)) for name, arm in c.arms.items())
    train_h = total / rate / 3600 if rate else None
    over_h = (overhead or 0.0) * n_ph / 3600
    per_ep = ev_s / ev_n if ev_n else None
    eps_planned = planned_eval_episodes(c)
    eval_h = per_ep * eps_planned / 3600 if per_ep is not None else None
    doc = {"seed": seed, "arm": prog["arm"], "first_seed_of_this_process": first, "machine": S.machine(), "cpu_count": os.cpu_count(),
           "training_envs": c.cfg["ppo"]["n_envs"], "eval_workers": c.workers, "checkpoint_nominal": last["nominal"],
           "duck_steps": last["step"], "sim_steps": sim_steps(last["step"], c.n),
           "train_wall_s": train_s, "train_wall_note": "stage.py's own clock: rollouts, PPO updates and its one-episode progress check "
                                                        "every 20,000 duck steps; process start and env creation are not in it",
           "train_process_s": sum(proc) if all(x is not None for x in proc) else None,
           "startup_overhead_s_per_piece": overhead,
           "checkpoint_eval_s_so_far": ev_s, "checkpoint_eval_episodes_so_far": ev_n,
           "duck_steps_per_s": rate, "sim_steps_per_s": rate / c.n if rate else None,
           "s_per_100k_duck_steps": 100000 / rate if rate else None, "s_per_1000_duck_steps": 1000 / rate if rate else None,
           "projection": {"duck_steps_all_runs": total, "sim_steps_all_runs": sim_steps(total, c.n), "train_hours": train_h,
                          "startup_overhead_hours": over_h, "eval_episodes_planned": eps_planned, "eval_s_per_episode": per_ep,
                          "eval_hours_estimate": eval_h,
                          "total_hours": (train_h + over_h + eval_h) if train_h is not None and eval_h is not None else None,
                          "basis": "every run one after the other at this seed's training speed, plus the start-up time per training "
                                   "piece; evaluation = planned episodes x the seconds per episode of the check-set runs so far "
                                   "with this number of workers (a rough estimate: held-still episodes run to the step limit "
                                   "and take longer, episodes that succeed early take less)"}}
    write_json(os.path.join(out, "timing.json"), doc)
    if seed == c.all_seeds[0]:                                  # the plan's first seed owns the run's timing.json
        write_json(os.path.join(c.run, "timing.json"), doc)
    return doc


def timing_line(c: Ctx, t: dict) -> str:
    p = t["projection"]
    f = lambda x, fmt: "n/a" if x is None else format(x, fmt)      # noqa: E731
    return (f"TIMING seed {t['seed']}: {both_units(t['duck_steps'], c.n)} trained in {f(t['train_wall_s'], '.0f')} s "
            f"({f(t['s_per_100k_duck_steps'], '.0f')} s per 100k duck steps; {f(t['duck_steps_per_s'], '.1f')} duck steps/s = "
            f"{f(t['sim_steps_per_s'], '.1f')} simulator steps/s), checkpoint evaluation so far {f(t['checkpoint_eval_s_so_far'], '.0f')} s "
            f"for {t['checkpoint_eval_episodes_so_far']} episodes. Projection for all runs ({both_units(p['duck_steps_all_runs'], c.n)}): "
            f"training {f(p['train_hours'], '.1f')} h + start-up {f(p['startup_overhead_hours'], '.2f')} h + evaluation about "
            f"{f(p['eval_hours_estimate'], '.1f')} h ({p['eval_episodes_planned']} episodes) = {f(p['total_hours'], '.1f')} h, "
            "one run after the other")


def too_slow(c: Ctx, t: dict) -> bool:
    tot = t["projection"]["total_hours"]
    return c.max_hours is not None and tot is not None and tot > c.max_hours


# The pieces of one seed's training, shared with scripts/rl/run_l1_learnable.py (which sets c.tag = "l1", its own legs
# and its own timing): a seed's progress file, one training leg, one checkpoint evaluation, the end of the seed.

def tag_of(c: Ctx) -> str:
    """The name of a seed's progress, log and lock files (<tag>.json, <tag>.log, <tag>.lock): "f1" unless c.tag says otherwise."""
    return getattr(c, "tag", "f1")


def seed_files(c: Ctx, seed: int) -> tuple:
    """(the seed's run folder, its log file)."""
    out = os.path.join(c.run, f"s{seed}")
    return out, os.path.join(out, f"{tag_of(c)}.log")


def save_progress(c: Ctx, seed: int, prog: dict) -> None:
    write_json(os.path.join(c.run, f"s{seed}", f"{tag_of(c)}.json"), prog)


def open_progress(c: Ctx, seed: int, arm: str, plan: list) -> dict:
    """Take the seed's lock and load its progress (empty on a first run). `plan` is [(nominal, step), ...], one entry per
    training leg; what is already done must be the start of it."""
    out, name = os.path.join(c.run, f"s{seed}"), tag_of(c)
    take_lock(os.path.join(out, f"{name}.lock"), f"seed {seed}")
    prog = S.read_json(os.path.join(out, f"{name}.json")) or {"seed": seed, "arm": arm, "phases": []}
    if [(p["nominal"], p["step"]) for p in prog["phases"]] != plan[:len(prog["phases"])]:
        raise SystemExit(f"{out}/{name}.json has other checkpoints than the config's; move the folder away to retrain seed {seed}")
    prog.update(machine=S.machine(), training_envs=c.cfg["ppo"]["n_envs"], rollout_duck_steps=c.rollout)
    return prog


def train_leg(c: Ctx, seed: int, arm: str, prog: dict, i: int, nominal: int, step: int) -> dict:
    """Leg i of a seed: train to `step` duck steps through stage.py (which resumes from the seed's last checkpoint) unless
    that checkpoint is already there, and record the leg in the progress file. Returns the leg's entry."""
    if i < len(prog["phases"]):
        return prog["phases"][i]
    out, slog = seed_files(c, seed)
    ck = ckpt_path(c, seed, step)
    state = S.read_json(os.path.join(out, "state.json")) or {}
    proc = None
    if not (os.path.exists(S.rp(ck)) and state.get("step", 0) >= step):
        log(f"seed {seed} ({arm}): training to {both_units(step, c.n)} (the plan's {nominal:,})", slog)
        proc = stage_py(c.config, seed, out, step)
        state = S.read_json(os.path.join(out, "state.json")) or {}
    if state.get("step", 0) < step or not os.path.exists(S.rp(ck)):
        raise SystemExit(f"seed {seed}: expected a checkpoint at {step}, state.json says {state.get('step')} (see {out}/train.log)")
    ph = {"nominal": nominal, "step": step, "sim_steps": sim_steps(step, c.n),
          "train_wall_s": state.get("wall_s") if state.get("step") == step else None,
          "process_s": proc, "sha256": Z.sha256(ck)}
    prog["phases"].append(ph)
    save_progress(c, seed, prog)
    return ph


def eval_leg(c: Ctx, seed: int, arm: str, prog: dict, ph: dict, row=None) -> None:
    """The leg's checkpoint on the check set (cached by c.ev), unless it is already in the progress file. `row` turns the
    episodes into the curve row (default curve_row); it must give coop, task, n and overlap_mean."""
    if ph.get("eval_s") is not None:
        return
    nominal, step = ph["nominal"], ph["step"]
    label = label_of(seed, nominal)
    eps = c.ev(label, ckpt_path(c, seed, step), "checks")
    doc = c.ev.load(label, "checks")
    ph.update(eval_s=doc["seconds"], eval_episodes=len(eps), eval_workers=doc["workers"])
    prog.setdefault("curve", []).append((row or curve_row)(c, nominal, step, eps))
    save_progress(c, seed, prog)
    r = prog["curve"][-1]
    log(f"seed {seed} ({arm}) at {both_units(step, c.n)}: check set cooperative {r['coop']}/{r['n']}, task {r['task']}, "
        f"mean final overlap {r['overlap_mean']:.3f}", seed_files(c, seed)[1])


def mark_done(c: Ctx, seed: int, arm: str, prog: dict) -> None:
    """Every leg of the seed is trained and evaluated: say so once, in the progress file and the log."""
    if prog.get("done"):
        return
    last = prog["phases"][-1]
    prog["done"] = True
    save_progress(c, seed, prog)
    w = last["train_wall_s"]
    log(f"seed {seed} ({arm}) trained: {both_units(last['step'], c.n)} in {(w or 0) / 60:.1f} min of training"
        + (f" ({last['step'] / w:.1f} duck steps/s = {last['step'] / w / c.n:.1f} simulator steps/s)" if w else ""), seed_files(c, seed)[1])


def train_seed(c: Ctx, seed: int, first: bool) -> dict:
    arm = c.seed_arm[seed]
    out, slog = seed_files(c, seed)
    plan = planned_checkpoints(c, arm)
    prog = open_progress(c, seed, arm, plan)
    t_old = S.read_json(os.path.join(out, "timing.json"))
    if first and t_old and too_slow(c, t_old):
        log(timing_line(c, t_old), slog)
        log(f"STOP: the projection is above --max-projected-hours {c.max_hours:g}; nothing more was trained (exit code {EXIT_TOO_SLOW})", slog)
        raise SystemExit(EXIT_TOO_SLOW)
    for i, (nominal, step) in enumerate(plan):
        ph = train_leg(c, seed, arm, prog, i, nominal, step)
        eval_leg(c, seed, arm, prog, ph)
        if nominal >= c.f["timing_at"] and not os.path.exists(S.rp(os.path.join(out, "timing.json"))):
            t = write_timing(c, seed, prog, first)
            log(timing_line(c, t), slog)
            if first and too_slow(c, t):
                log(f"STOP: the projection is above --max-projected-hours {c.max_hours:g}; training stops here, cleanly "
                    f"(exit code {EXIT_TOO_SLOW}). Rerun without the flag, or with a larger one, to continue from this checkpoint.", slog)
                raise SystemExit(EXIT_TOO_SLOW)
    mark_done(c, seed, arm, prog)
    return prog


def stage_train(c: Ctx) -> None:
    check_start(c)
    p = c.cfg["ppo"]
    r, b = c.cfg["reward"], c.cfg["box"]
    log(f"f1 train: N = {c.n}, box {b['size'][0]} m, {b['mass']} kg, {c.cfg['env']['max_steps']} steps, target {c.cfg['target']['size']}, reward "
        f"{r['version']} + {r['w_overlap']} x overlap change, time penalty total {r['time_penalty_total']}, success rule {r['success_rule']} at "
        f"{r['success_overlap']}, controller {c.cfg['controller']}, obs.history_steps {c.cfg['obs']['history_steps']}; PPO {p['n_envs']} training "
        f"envs x {p['n_steps']} steps x {c.n} ducks = {c.rollout} duck steps per update, batch {p['batch_size']}, {p['n_epochs']} epochs, "
        f"learning rate {p['learning_rate']}; start {c.f['start']} (sha256 ok; its own {c.f['start_steps']:,} steps are not counted); seeds "
        f"{c.seeds}; {c.workers} evaluation workers" + (" (DRY RUN)" if c.dry else ""))
    for i, seed in enumerate(c.seeds):
        train_seed(c, seed, first=i == 0)


# ── stage: picks ─────────────────────────────────────────────────────────────

def seed_progress(c: Ctx, seed: int) -> dict:
    prog = S.read_json(os.path.join(c.run, f"s{seed}", "f1.json"))
    if not prog or not prog.get("done"):
        raise SystemExit(f"seed {seed} has not finished training and its check-set evaluations (--stage train --seeds {seed})")
    return prog


def seed_picks(c: Ctx, seed: int) -> dict:
    """The plan's picks of a seed, from its check-set curve: {budget: curve row + label, path}."""
    prog, arm = seed_progress(c, seed), c.seed_arm[seed]
    out = {}
    for budget in c.arms[arm]["budgets"]:
        row = dict(pick(prog["curve"], budget))
        row.update(budget=budget, label=label_of(seed, row["nominal"]), path=ckpt_path(c, seed, row["step"]),
                   push_log=arm == "specialist" or budget == c.f["rule_budget"])
        out[str(budget)] = row
    return out


def stage_picks(c: Ctx) -> None:
    for seed in c.seeds:
        take_lock(os.path.join(c.run, f"s{seed}", "f1.lock"), f"seed {seed}")
        picks = seed_picks(c, seed)
        for budget, row in picks.items():
            log(f"seed {seed} ({c.seed_arm[seed]}) pick at budget {int(budget):,}: checkpoint {both_units(row['step'], c.n)}, check set "
                f"cooperative {row['coop']}/{row['n']}, task {row['task']}, mean final overlap {row['overlap_mean']:.3f}",
                os.path.join(c.run, f"s{seed}", "f1.log"))
            policy_evals(c, row["label"], row["path"], push=False)
        for row in picks.values():                              # a checkpoint picked at two budgets is replayed once
            if row["push_log"]:
                for key in TESTS:
                    c.ev(row["label"], row["path"], key, plog=True)
        for row in picks.values():
            row["sha256"] = Z.sha256(row["path"])
        write_json(os.path.join(c.run, f"s{seed}", "picks.json"), {"seed": seed, "arm": c.seed_arm[seed], "picks": picks})


# ── stage: report (reads the caches only) ────────────────────────────────────

def policy_block(c: Ctx, label: str, push: bool) -> tuple:
    ev = c.ev
    eps = {key: ev.need(label, key) for key in TESTS}
    pooled = [e for key in TESTS for e in eps[key]]
    pooled_t = [ev.T[key][e["k"]] for key in TESTS for e in eps[key]]
    blk = {"sets": {key: {"all": Z.stats(eps[key]), "by_turn_needed": Z.by_turn(eps[key], ev.T[key])} for key in TESTS},
           "tests_pooled": {"all": Z.stats(pooled),
                            "by_turn_needed": {b: Z.stats([e for e, t in zip(pooled, pooled_t) if turn_bin(t) == b]) for b in TURN_BIN_NAMES}},
           "held_still_checks": {d: Z.stats(ev.need(label, "checks", f"hold_{d}")) for d in c.ducks}}
    if push:
        replays, mismatch, compared = [], 0, 0
        for key in TESTS:
            by_k = {e["k"]: e for e in eps[key]}
            for e in ev.need(label, key, plog=True):
                o = by_k.get(e["k"])
                if o is not None:
                    compared += 1
                    mismatch += (e["reason"], e["steps"], e["final_overlap"], e["contact_impulse"]) != (o["reason"], o["steps"], o["final_overlap"], o["contact_impulse"])
                replays.append(dict(e, set_key=key))
        blk["replays"] = {"episodes": len(replays), "compared_with_the_evaluation": compared, "not_identical": mismatch}
        blk["push"] = Z.push_and_still(replays, c.n) if replays else None
        blk["_replays"] = replays
    return blk, eps


def vec(eps: dict, field: str, bin_name=None, T=None) -> list:
    """0/1 per start over the clean then the L2 set (optionally one turn-needed bin)."""
    return [int(bool(e[field])) for key in TESTS for e in eps[key] if bin_name is None or turn_bin(T[key][e["k"]]) == bin_name]


def compare(c: Ctx, a: list, b: list) -> dict:
    """Paired differences, a's seeds minus b's seeds (lists of per-set episode dicts), pooled tests, per set, per turn bin."""
    T = c.ev.T
    out = {m: paired([vec(e, f) for e in a], [vec(e, f) for e in b]) for m, f in METRICS.items()}
    out["cooperative_per_set"] = {key: paired([[int(e["cooperative"]) for e in x[key]] for x in a],
                                              [[int(e["cooperative"]) for e in x[key]] for x in b]) for key in TESTS}
    out["cooperative_by_turn_needed"] = {}
    for bn in TURN_BIN_NAMES:
        va, vb = [vec(e, "cooperative", bn, T) for e in a], [vec(e, "cooperative", bn, T) for e in b]
        out["cooperative_by_turn_needed"][bn] = paired(va, vb) if va[0] else None
    return out


def build(c: Ctx) -> dict:
    f, n = c.f, c.n
    seeds = {s: seed_progress(c, s) for s in c.all_seeds}
    picks = {}
    for s in c.all_seeds:
        doc, want = S.read_json(os.path.join(c.run, f"s{s}", "picks.json")), seed_picks(c, s)
        if not doc or {k: v["label"] for k, v in doc["picks"].items()} != {k: v["label"] for k, v in want.items()}:
            raise SystemExit(f"seed {s}: picks.json is missing or does not match the check-set curve (--stage picks --seeds {s})")
        picks[s] = doc["picks"]
    pol, eps = {}, {}
    pol["start"], eps["start"] = policy_block(c, "start", True)
    pol["start"].update(name="starting policy (n1 seed 1, no training at N = 3)", arm="start", seed=None, budget=0, step=0, sim_steps=0,
                        checks_all=Z.stats(c.ev.need("start", "checks")))
    groups = {}                                                 # "finetune@50000" -> [policy keys], in seed order
    for s in c.all_seeds:
        arm = c.seed_arm[s]
        for budget, row in picks[s].items():
            key = f"{arm}_s{s}@{budget}"
            pol[key], eps[key] = policy_block(c, row["label"], row["push_log"])
            pol[key].update(name=f"{arm} seed {s}, budget {int(budget):,}", arm=arm, seed=s, budget=int(budget), step=row["step"],
                            sim_steps=sim_steps(row["step"], n), label=row["label"], path=row["path"], sha256=row["sha256"],
                            check_pick={k: row[k] for k in ("coop", "task", "centre", "overlap_mean", "n")})
            groups.setdefault(f"{arm}@{budget}", []).append(key)
    sp_key = f"specialist@{c.arms['specialist']['budgets'][-1]}"
    sp_steps = planned_checkpoints(c, "specialist")[-1][1]
    arms, decision = {}, {}
    for g, keys in groups.items():
        arm, budget = g.split("@")
        a = [eps[k] for k in keys]
        arms[g] = {"arm": arm, "budget": int(budget), "policies": keys,
                   "mean_rates": {m: sum(pol[k]["tests_pooled"]["all"][m]["rate"] for k in keys) / len(keys) for m in METRICS},
                   "vs_start": compare(c, a, [eps["start"]])}
        if g != sp_key:
            arms[g]["vs_specialist"] = compare(c, a, [eps[k] for k in groups[sp_key]])
    arms["start"] = {"arm": "start", "budget": 0, "policies": ["start"],
                     "mean_rates": {m: pol["start"]["tests_pooled"]["all"][m]["rate"] for m in METRICS},
                     "vs_specialist": compare(c, [eps["start"]], [eps[k] for k in groups[sp_key]])}
    for budget in c.arms["finetune"]["budgets"]:
        g = f"finetune@{budget}"
        p = arms[g]["vs_specialist"]["cooperative"]
        share = floor_step(budget, c.rollout) / sp_steps
        is_rule = budget == f["rule_budget"]
        can = share < 0.20
        d = {"budget": budget, "budget_sim_steps": sim_steps(budget, n), "pick_steps": [pol[k]["step"] for k in groups[g]], "share_of_specialist_steps": share,
             "role": "THE RULE" if is_rule else ("reported, scored the same way" if can else
                                                 "reported only: it cannot satisfy the rule (not under 20% of the specialist's steps)"),
             "diff_points": p["diff_points"], "ci_points": p["ci_points"], "finetune_rate": p["rate_a"], "specialist_rate": p["rate_b"],
             "n_starts": p["n_starts"], "seeds_finetune": p["seeds_a"], "seeds_specialist": p["seeds_b"],
             "per_seed_finetune": [dict(seed=pol[k]["seed"], step=pol[k]["step"], **x) for k, x in zip(groups[g], p["per_seed_a"])],
             "per_seed_specialist": [{"seed": pol[k]["seed"], "step": pol[k]["step"], "rate": r} for k, r in zip(groups[sp_key], p["rates_b"])],
             "per_set": {key: {k2: v[k2] for k2 in ("diff_points", "ci_points", "rate_a", "rate_b")}
                         for key, v in arms[g]["vs_specialist"]["cooperative_per_set"].items()},
             "within_points": f["within_points"], "specialist_floor": f["specialist_floor"],
             "scored": bool(is_rule or can),
             **wording(p["diff_points"], p["ci_points"][0], p["rate_b"], f["within_points"], f["specialist_floor"])}
        if not d["scored"]:                                     # the 1M point: numbers only, no wording
            d.update(wording="not scored", claims_scaling=False)
        d["sentence"] = sentence(d, n)
        decision[str(budget)] = d
    rule = decision[str(f["rule_budget"])]
    push_arm = {}
    for name, keys in (("start", ["start"]), (f"finetune@{f['rule_budget']}", groups[f"finetune@{f['rule_budget']}"]), (sp_key, groups[sp_key])):
        reps = [e for k in keys for e in pol[k].get("_replays", [])]
        push_arm[name] = Z.push_and_still(reps, n) if reps else None
    for p in pol.values():
        p.pop("_replays", None)
    ev_machines = []
    for fn in sorted(os.listdir(S.rp(os.path.join(c.run, "evals")))):
        m = (S.read_json(os.path.join(c.run, "evals", fn)) or {}).get("machine")
        if fn.endswith(".json") and m not in ev_machines:
            ev_machines.append(m)
    tr_machines = []
    for s in c.all_seeds:
        if seeds[s]["machine"] not in tr_machines:
            tr_machines.append(seeds[s]["machine"])
    r, ppo = c.cfg["reward"], c.cfg["ppo"]
    out = {"experiment": "f1", "dry_run": c.dry, "created": time.strftime("%Y-%m-%d"), "plan": f"{E}/PLAN.md", "config": c.config, "n": n,
           "units": {"duck_step": "one duck's action: what stage.py and the checkpoint names count for a per-duck policy",
                     "simulator_step": f"one step of the simulator: {n} duck steps at N = {n}",
                     "added": f"every step count is steps added at N = {n}; the starting policy's own {f['start_steps']:,} duck steps (at N = 2) are not counted",
                     "rollout_duck_steps": c.rollout,
                     "checkpoints": "saved at the last PPO update at or before the plan's step, so a budget is never exceeded"},
           "start": {"path": f["start"], "sha256": f["start_sha256"], "own_duck_steps_at_n2": f["start_steps"]},
           "task": {"n_ducks": n, "box": c.cfg["box"]["size"], "mass": c.cfg["box"]["mass"], "max_steps": c.cfg["env"]["max_steps"],
                    "target": c.cfg["target"]["size"], "reward": {k: r[k] for k in ("version", "w_overlap", "time_penalty_total", "success_rule", "success_overlap")},
                    "controller": c.cfg["controller"], "history_steps": c.cfg["obs"]["history_steps"], "start_noise_in_training": c.cfg["start_noise"],
                    "box_start": c.cfg["env"]["box_start"]},
           "ppo": {k: ppo[k] for k in ("n_envs", "n_steps", "batch_size", "n_epochs", "learning_rate", "gamma", "gae_lambda", "clip_range", "ent_coef")},
           "evaluation": {"check_set_start_noise": "clean (the set file's start_noise is none), as z1's check-set runs",
                          "sets": {k: S.SETS[k].format(n=n) for k in KEYS}, "starts_per_set": len(c.ev.ks["checks"]),
                          "cooperative_threshold": eps["start"]["clean"][0]["cooperative_threshold"] if eps["start"]["clean"] else None},
           "machines": {"report_written_on": S.machine(), "training": tr_machines, "evaluation": ev_machines},
           "definitions": {"pick": "the checkpoint at or before the budget with the most cooperative successes on the check set; ties: task "
                                   "successes, mean final overlap, earlier step",
                           "still_rising": "the last checkpoint has strictly more cooperative successes on the check set than every earlier one",
                           "paired": "per start, the mean over one side's seeds minus the mean over the other's; the mean over starts in "
                                     "percentage points with a normal 95% interval; pooled = the clean then the L2 test set",
                           "turn_needed": "copush.angles.turn_needed_deg, clockwise positive; a big turn is above +45 degrees",
                           "overshoot": "the box was within 15 degrees of the target's angle and is later more than 15 degrees past it on "
                                        "the clockwise side",
                           "stand_still_step": "a step in which a duck's command is the stand-still action",
                           "turning_step": "the box rotates at least 10 degrees per second"},
           "seeds": {str(s): {"arm": c.seed_arm[s], "phases": seeds[s]["phases"], "curve": seeds[s]["curve"], "still_rising": still_rising(seeds[s]["curve"]),
                              "picks": picks[s], "machine": seeds[s]["machine"],
                              "timing": S.read_json(os.path.join(c.run, f"s{s}", "timing.json"))} for s in c.all_seeds},
           "timing": S.read_json(os.path.join(c.run, "timing.json")),
           "policies": pol, "arms": arms, "decision": {"rule_budget": f["rule_budget"], "by_budget": decision, "outcome": rule["wording"],
                                                       "neither_works": rule["neither_works"], "sentence": rule["sentence"]},
           "push_by_arm": push_arm, "clips": S.read_json(os.path.join(c.gdir, "gifs.json")) or []}
    rows = []
    for key in KEYS:
        for name, p in [("start", "start")] + [(k, pol[k]["label"]) for k in pol if k != "start"]:
            if key == "checks" and name != "start":
                continue
            for e in c.ev.need(p, key):
                rows.append({"policy": name, "set": key, "k": e["k"], "id": e["id"], "turn": round(c.ev.T[key][e["k"]], 2), "reason": e["reason"],
                             "steps": e["steps"], "task": e["success"], "coop": e["cooperative"], "centre": e["success_centre"],
                             "fell": any(e["fell"]), "final_overlap": e["final_overlap"], "final_yaw_deg": e["final_yaw_deg"],
                             "min_share": e["min_contact_share"], "ending": None if e["success"] else Z.ending(e)})
    return out, rows


def pp(p: dict) -> str:
    return "n/a" if p is None else f"{p['diff_points']:+.1f} points ({p['ci_points'][0]:+.1f} to {p['ci_points'][1]:+.1f})"


def write_md(c: Ctx, out: dict) -> None:
    n, pol, arms, dec = c.n, out["policies"], out["arms"], out["decision"]
    u = lambda st: f"{st:,} ({sim_steps(st, n):,.0f})"            # noqa: E731
    t, ppo = out["task"], out["ppo"]
    mach = lambda m: f"{m['machine']} {m['system']}, Python {m['python']}, MuJoCo {m['mujoco']}, stable-baselines3 {m['stable_baselines3']}, numpy {m['numpy']}, onnxruntime {m['onnxruntime']}, torch {m['torch']}"   # noqa: E731
    L = ["# f1 results: n1 seed 1 trained on at N = 3 ducks", "",
         "Written by `scripts/rl/run_f1_finetune.py`" + (" (DRY RUN: a few thousand training steps, a handful of starts per evaluation, one "
                                                          "seed per arm; the numbers mean nothing)" if c.dry else "") + f" on {out['created']}. "
         f"Plan: `{out['plan']}`. Task: {n} ducks, box {t['box'][0]} m, {t['mass']} kg, {t['max_steps']}-step limit, target {t['target'][0]} x {t['target'][1]}; "
         f"reward {t['reward']['version']} + {t['reward']['w_overlap']} x the change in overlap, a full episode costs {t['reward']['time_penalty_total']} in time "
         f"penalty, no reward for how the push is split; each duck sees only itself, the box and the target ({t['history_steps']} stacked views). "
         f"PPO (proximal policy optimization) as n1: {ppo['n_envs']} training simulators x {ppo['n_steps']} steps, batch {ppo['batch_size']}, "
         f"{ppo['n_epochs']} epochs, learning rate {ppo['learning_rate']} constant.", "",
         f"**Steps.** A duck step is one duck's action; at N = {n}, {n} duck steps are 1 simulator step. Steps are written as duck steps "
         f"(simulator steps) and are steps added at N = {n}: the starting policy's own {out['start']['own_duck_steps_at_n2']:,} duck steps at N = 2 "
         f"are not counted. One PPO update is {out['units']['rollout_duck_steps']:,} duck steps, and each checkpoint is saved at the last update at or "
         "before the plan's step, so no budget is exceeded.", "",
         "Counts are successes of episodes with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck at least "
         "1/(2N) of the contact impulse. Paired differences are in percentage points, per start, seeds averaged, with a normal 95% interval. "
         "The clean and L2 test sets share most box poses, so the 400 pooled starts are not 400 independent poses; the per-set differences are shown too. "
         "The check set runs on clean starts (its file's start noise is none), as z1's check-set runs; training uses L2 start noise.", "",
         "Machines. Training: " + "; ".join(mach(m) for m in out["machines"]["training"]) + ". Evaluation: "
         + "; ".join(mach(m) for m in out["machines"]["evaluation"]) + "."
         + (" MORE THAN ONE MACHINE: episodes differ between machines." if len({json.dumps(m, sort_keys=True) for k in ("training", "evaluation")
                                                                                   for m in out["machines"][k]}) > 1 else ""), "",
         "## Decision rule (PLAN.md, scored as written)", "",
         "Cooperative success on the clean and L2 test sets pooled, seeds averaged per start, fine-tune minus specialist. The rule: the "
         f"fine-tune at {dec['rule_budget']:,} duck steps is within {c.f['within_points']:g} points of the specialist.", "",
         f"**{dec['sentence']}**", "",
         "| fine-tune budget: duck steps (simulator steps) | share of the specialist's steps | fine-tune | specialist | difference | wording | role |",
         "|---|---|---|---|---|---|---|"]
    for b, d in dec["by_budget"].items():
        w = d["wording"]
        L.append(f"| {u(d['budget'])} | {100 * d['share_of_specialist_steps']:.1f}% | {100 * d['finetune_rate']:.1f}% | {100 * d['specialist_rate']:.1f}% | "
                 f"{pp(d)} | {w}{' (neither works)' if d['neither_works'] else ''} | {d['role']} |")
    L += ["", "Per seed (always shown): each fine-tune seed's own rate and its difference from the specialists' per-start mean; each specialist's rate.", ""]
    for b, d in dec["by_budget"].items():
        L.append(f"- budget {u(d['budget'])}: fine-tune " + "; ".join(f"seed {x['seed']} {100 * x['rate']:.1f}% ({pp(x)})" for x in d["per_seed_finetune"])
                 + ". Specialist " + "; ".join(f"seed {x['seed']} {100 * x['rate']:.1f}%" for x in d["per_seed_specialist"])
                 + ". Per set: " + "; ".join(f"{k} {pp(v)}" for k, v in d["per_set"].items()) + ".")
    L += ["", "## Training: the check-set curve of every seed", "",
          "| arm | seed | checkpoint: duck steps (simulator steps) | plan's step | cooperative | task | centre rule | mean final overlap | by turn needed ("
          + ", ".join(TURN_BIN_NAMES) + ") |", "|---|---|---|---|---|---|---|---|---|",
          f"| start | n/a | 0 (0) | 0 | {pol['start']['checks_all']['cooperative']['k']}/{pol['start']['checks_all']['n']} | {pol['start']['checks_all']['task']['k']} | "
          f"{pol['start']['checks_all']['centre']['k']} | {pol['start']['checks_all']['final_overlap_mean']:.3f} | |"]
    for s, d in out["seeds"].items():
        for r in d["curve"]:
            L.append(f"| {d['arm']} | {s} | {u(r['step'])} | {r['nominal']:,} | {r['coop']}/{r['n']} | {r['task']} | {r['centre']} | {r['overlap_mean']:.3f} | "
                     + ", ".join(f"{a}/{b}" for a, b in r["coop_by_turn"].values()) + " |")
    L += ["", "Still rising at the last checkpoint (the last checkpoint has strictly more cooperative successes than every earlier one), and training time:", ""]
    for s, d in out["seeds"].items():
        sr, last = d["still_rising"], d["phases"][-1]
        w = last["train_wall_s"]
        L.append(f"- seed {s} ({d['arm']}): {'STILL RISING' if sr['rising'] else 'not rising'} (last {sr['last_coop']}, best before {sr['best_before']}, "
                 f"last minus previous {sr['last_minus_previous']}); {u(last['step'])} in " + (f"{w / 60:.1f} min of training ({last['step'] / w:.1f} duck steps/s, "
                 f"{last['step'] / w / n:.1f} simulator steps/s)" if w else "n/a") + ".")
    if out["timing"]:
        tm = out["timing"]
        L += ["", "First-seed timing: " + timing_line(c, tm).replace("TIMING ", "") + "."]
    L += ["", "## Picks (chosen on the check set)", "", "| policy | checkpoint: duck steps (simulator steps) | check set cooperative / task / mean final overlap | sha256 |",
          "|---|---|---|---|"]
    for k, p in pol.items():
        if k != "start":
            cp = p["check_pick"]
            L.append(f"| {p['name']} | {u(p['step'])} | {cp['coop']}/{cp['n']} / {cp['task']} / {cp['overlap_mean']:.3f} | `{p['sha256'][:12]}...` |")
    L += ["", "## Clean and L2 test sets pooled", "",
          "| policy | cooperative success | task success | centre rule | falls | timeouts | tipped or lost | mean steps to success |", "|---|---|---|---|---|---|---|---|"]
    for k, p in pol.items():
        s = p["tests_pooled"]["all"]
        st = "n/a" if s["steps_to_success_mean"] is None else f"{s['steps_to_success_mean']:.0f} of {t['max_steps']}"
        L.append(f"| {p['name']} | {Z.pct(s['cooperative'])} | {Z.pct(s['task'])} | {Z.pct(s['centre'])} | {Z.short(s['falls'])} | {Z.short(s['timeouts'])} | "
                 f"{Z.short(s['tipped_or_lost'])} | {st} |")
    L += ["", "Seeds averaged, with paired differences on the same starts:", "",
          "| group | seeds | cooperative (mean of seeds) | task | centre rule | cooperative minus specialist | cooperative minus start | task minus specialist | task minus start |",
          "|---|---|---|---|---|---|---|---|---|"]
    for g, a in arms.items():
        vs, v0 = a.get("vs_specialist"), a.get("vs_start")
        L.append(f"| {g} | {len(a['policies'])} | {100 * a['mean_rates']['cooperative']:.1f}% | {100 * a['mean_rates']['task']:.1f}% | {100 * a['mean_rates']['centre']:.1f}% | "
                 f"{pp(vs['cooperative']) if vs else 'n/a'} | {pp(v0['cooperative']) if v0 else 'n/a'} | {pp(vs['task']) if vs else 'n/a'} | {pp(v0['task']) if v0 else 'n/a'} |")
    L += ["", "## Per set", "", "| policy | set | cooperative success | task success | centre rule | falls | timeouts |", "|---|---|---|---|---|---|---|"]
    for k, p in pol.items():
        for key in TESTS:
            s = p["sets"][key]["all"]
            L.append(f"| {p['name']} | {key} | {Z.pct(s['cooperative'])} | {Z.pct(s['task'])} | {Z.pct(s['centre'])} | {Z.short(s['falls'])} | {Z.short(s['timeouts'])} |")
    for title, m in (("Cooperative success", "cooperative"), ("Task success", "task")):
        L += ["", f"## {title} by turn needed (clean and L2 pooled)", "", "| policy | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|"]
        for k, p in pol.items():
            L.append(f"| {p['name']} | " + " | ".join(Z.short(p["tests_pooled"]["by_turn_needed"][b][m]) for b in TURN_BIN_NAMES) + " |")
    L += ["", "Cooperative success by turn needed, paired differences (seeds averaged):", "", "| group | against | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|---|"]
    for g, a in arms.items():
        for name in ("vs_specialist", "vs_start"):
            if a.get(name):
                L.append(f"| {g} | {name[3:]} | " + " | ".join(pp(a[name]["cooperative_by_turn_needed"][b]) for b in TURN_BIN_NAMES) + " |")
    L += ["", "## How big-turn failures end (turn needed above +45, clean and L2 pooled)", "", "| policy | big-turn episodes | not a task success | endings |", "|---|---|---|---|"]
    for k, p in pol.items():
        s = p["tests_pooled"]["by_turn_needed"]["above +45"]
        L.append(f"| {p['name']} | {s['n']} | {s['n'] - s['task']['k']} | " + ", ".join(f"{a} {b}" for a, b in sorted(s["failure_endings"].items(), key=lambda x: -x[1])) + " |")
    L += ["", "## One duck held still (check set, task success; the team should fail)", "", "| policy | " + " | ".join(f"duck {d.upper()} held" for d in c.ducks) + " |",
          "|---" * (1 + len(c.ducks)) + "|"]
    for k, p in pol.items():
        L.append(f"| {p['name']} | " + " | ".join(Z.short(p["held_still_checks"][d]["task"]) for d in c.ducks) + " |")
    L += ["", "## Push share by position during big turns (replays with the per-step push log)", "",
          "Share of the contact force in steps where the box rotates at least 10 degrees per second, by where the duck stands (outer end of the "
          f"turn, middle, inner end), mean over episodes with a 95% interval. Equal pushing would be 1/{n} each. Replays: the first "
          f"{c.ev.n_rep} big-turn starts by id of each test set.", "",
          "| policy | replays (not identical to the evaluation) | episodes with turning steps | share by position, outer end to inner end |", "|---|---|---|---|"]
    share = lambda ps: "; ".join(f"{100 * x['mean']:.1f}% ({100 * x['lo']:.1f} to {100 * x['hi']:.1f})" if x["n"] else "n/a" for x in ps["share_by_position"])   # noqa: E731
    for k, p in pol.items():
        if p.get("push"):
            L.append(f"| {p['name']} | {p['replays']['episodes']} ({p['replays']['not_identical']}) | {p['push']['episodes_with_turning']} | {share(p['push'])} |")
    for g, ps in out["push_by_arm"].items():
        if ps and g != "start":
            L.append(f"| {g}, seeds pooled | | {ps['episodes_with_turning']} | {share(ps)} |")
    L += ["", "## Stand-still use when the box overshoots (same replays, seeds pooled)", "",
          "| group | case | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |",
          "|---|---|---|---|---|---|---|"]
    for g, ps in out["push_by_arm"].items():
        if not ps:
            continue
        ss = ps["stand_still"]
        for name, x, succ in (("overshoot, whole episode", ss["overshoot"]["whole_episode"], ss["overshoot"]["successes"]),
                              ("overshoot, from the overshoot step on", ss["overshoot"]["from_overshoot_on"], ss["overshoot"]["successes"]),
                              ("no overshoot, whole episode", ss["no_overshoot"]["whole_episode"], ss["no_overshoot"]["successes"])):
            anys = "n/a" if not x["steps"] else f"{x['any_still_steps']} ({100 * x['any_still_share']:.1f}%)"
            pos = ", ".join("n/a" if not x["steps"] else f"{k} ({100 * k / x['steps']:.1f}%)" for k in x["still_steps_by_position"])
            L.append(f"| {g} | {name} | {x['episodes']} ({succ}) | {x['steps']} | {anys} | {pos} | {x['episodes_with_any_still']} |")
    if out["clips"]:
        L += ["", "## Clips", "", "| file | kind | policy | set | start | turn needed | ended | steps | same as the evaluation |", "|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {g['file']} | {g['kind'].replace('_', ' ')} | {g['policy']} | {g['set']} | {g['id']} | {g['turn_deg']} | {g['reason']} | {g['steps']} | "
              f"{'yes' if g['same_as_evaluation'] else 'NO'} |" for g in out["clips"]]
    with open(S.rp(os.path.join(c.results, "results.md")), "w") as fh:
        fh.write("\n".join(L) + "\n")


def stage_report(c: Ctx) -> None:
    out, rows = build(c)
    write_json(os.path.join(c.results, "results.json"), out)
    write_json(os.path.join(c.results, "episodes.json"), rows, indent=None)
    write_md(c, out)
    d = out["decision"]
    for b, x in d["by_budget"].items():
        log(f"rule scored [{x['role']}]: {x['sentence']}")
    log(f"DECISION (PLAN.md, the fine-tune at {d['rule_budget']:,} duck steps against the specialist): {d['sentence']}"
        + (" (DRY RUN: the numbers mean nothing)" if c.dry else ""))
    log(f"report written to {c.results}")


# ── stage: gifs ──────────────────────────────────────────────────────────────

def clip(policy: str, n: int, key: str, k: int, text: str, base: str) -> dict:
    """One episode replayed as <base>.gif (2x speed, one frame per 0.4 s), as run_z1_zeroshot.clip. Call it in a Pool of 1."""
    from copush.sim import CONTROL_DT
    from copush.video import VideoRecorder
    _init(policy, n, key, False)
    env = _env()
    q = env.sim.m.vis
    q.quality.shadowsize, q.quality.offsamples, q.global_.offwidth, q.global_.offheight = 512, 0, 480, 272
    rec = VideoRecorder(env.sim.m, base + ".mp4", fps=5, width=480, height=270)
    every, count = max(1, round(0.4 / CONTROL_DT)), [0]

    def hook(st, _):
        if count[0] % every == 0:
            rec.frame(env.sim.d, st, [text, f"step {env.steps + 1} of {env.ecfg['max_steps']}, {100 * st['overlap']:.0f}% of the box inside"])
        count[0] += 1
    env.frame_hook = hook
    try:
        e = _episode(("all", k))
    finally:
        env.frame_hook = None
        rec.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".mp4", "-filter_complex",
                    "fps=5,scale=360:-2,split[x][y];[x]palettegen=max_colors=32:stats_mode=diff[p];[y][p]paletteuse=dither=none:diff_mode=rectangle",
                    "-loop", "0", base + ".gif"], check=True)
    return e


def _clip(job):
    return clip(*job)


def choose_clips(c: Ctx, label: str) -> list:
    """The plan's clips for one policy: among its push-log replays, the big-turn cooperative success of median length (lower
    middle, ties to the lowest start id, then the clean set) and the big-turn failure with the most box inside at the end;
    and one straight push (turn needed within 15 degrees) from the clean test set, by the same median rule."""
    order = {key: i for i, key in enumerate(TESTS)}
    reps = [dict(e, set_key=key) for key in TESTS for e in c.ev.need(label, key, plog=True)]
    out = []
    ok = sorted((e for e in reps if e["cooperative"]), key=lambda e: (e["steps"], e["id"], order[e["set_key"]]))
    if ok:
        out.append((ok[(len(ok) - 1) // 2], "big_turn_success"))
    bad = sorted((e for e in reps if not e["success"]), key=lambda e: (-e["final_overlap"], e["id"], order[e["set_key"]]))
    if bad:
        out.append((bad[0], "big_turn_failure"))
    T = c.ev.T["clean"]
    st = [dict(e, set_key="clean") for e in c.ev.need(label, "clean") if abs(T[e["k"]]) <= Z.STRAIGHT]
    s_ok = Z.median_pick([e for e in st if e["cooperative"]])
    if s_ok:
        out.append((s_ok, "straight_push_success"))
    else:
        s_bad = sorted((e for e in st if not e["success"]), key=lambda e: (-e["final_overlap"], e["id"]))
        if s_bad:
            out.append((s_bad[0], "straight_push_failure"))
    return out


def stage_gifs(c: Ctx) -> None:
    if S.read_json(os.path.join(c.gdir, "gifs.json")):
        log(f"clips already made ({c.gdir}/gifs.json)")
        return
    rb = str(c.f["rule_budget"])
    cands = []
    for s in c.arms["finetune"]["seeds"]:
        doc = S.read_json(os.path.join(c.run, f"s{s}", "picks.json"))
        if not doc:
            raise SystemExit(f"seed {s}: no picks yet (--stage picks)")
        cands.append((s, doc["picks"][rb]))
    seed, row = max(cands, key=lambda x: (pick_key(x[1]), -x[0]))     # the 200k pick that is best on the check set, ties to the lower seed
    os.makedirs(S.rp(c.gdir), exist_ok=True)
    made = []
    for e, kind in choose_clips(c, row["label"]):
        key, t = e["set_key"], c.ev.T[e["set_key"]][e["k"]]
        name = f"f1_s{seed}_{kind}_{key}_start{e['id']:03d}"
        text = f"f1 fine-tune seed {seed}, {row['step']:,} duck steps at N = {c.n}: {kind.replace('_', ' ')}, turn needed {t:.0f} deg"
        with Pool(1) as p:
            r = p.map(_clip, [(row["path"], c.n, key, e["k"], text, S.rp(os.path.join(c.gdir, name)))])[0]
        os.remove(S.rp(os.path.join(c.gdir, name + ".mp4")))
        same = (r["reason"], r["steps"]) == (e["reason"], e["steps"])
        made.append({"file": name + ".gif", "kind": kind, "policy": f"fine-tune seed {seed}, budget {int(rb):,}", "label": row["label"], "set": key,
                     "id": e["id"], "turn_deg": round(t, 1), "reason": r["reason"], "steps": r["steps"], "final_overlap": r["final_overlap"],
                     "cooperative": r["cooperative"], "same_as_evaluation": same,
                     "kb": round(os.path.getsize(S.rp(os.path.join(c.gdir, name + ".gif"))) / 1024)})
        log(f"clip {name}: {r['reason']} in {r['steps']} steps, {'same as' if same else 'DIFFERENT FROM'} the evaluation")
    write_json(os.path.join(c.gdir, "gifs.json"), made)
    stage_report(c)                                             # the report again, now with the clips listed


# ── main ─────────────────────────────────────────────────────────────────────

def run(a) -> int:
    c = setup(a)
    stages = [s for s in STAGES if "all" in a.stage or s in a.stage]
    log(f"f1 {'DRY RUN ' if c.dry else ''}stages {stages}, seeds {c.seeds}, run folder {c.run}, results {c.results}")
    for s in stages:
        {"start": stage_start, "train": stage_train, "picks": stage_picks, "report": stage_report, "gifs": stage_gifs}[s](c)
    log("FINISHED f1 " + " ".join(stages))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", nargs="+", default=["all"], choices=STAGES + ("all",))
    ap.add_argument("--seeds", type=int, nargs="+", help="train and picks: only these seeds (two processes: disjoint sets)")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS") or 2), help="evaluation workers (default $WORKERS, else 2)")
    ap.add_argument("--max-projected-hours", type=float, default=None,
                    help="stop with exit code 3 when the first seed's projection for the whole run (training + evaluation) is above this")
    ap.add_argument("--dry-run", action="store_true")
    return run(ap.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
