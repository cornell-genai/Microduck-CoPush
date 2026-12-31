#!/usr/bin/env python3
"""D2 heavy box, h3 (overlap): fine-tune h1's best push policy so the box ends up INSIDE the target (experiments/d2-heavybox/h3-overlap.yaml).

    caffeinate -is scripts/rl.sh scripts/rl/run_h3_overlap.py > runs/h3.log 2>&1      # the whole run
    scripts/rl.sh scripts/rl/run_h3_overlap.py --dry-run                              # tiny end-to-end test (runs/d2-heavybox-h3-dry/)
    scripts/rl.sh scripts/rl/run_h3_overlap.py --max-steps 120                        # another step limit (time penalty 3 / 120)

The change from h1: reward.w_overlap 8.0 (8 x the change in the share of the box inside the target, every step) and
reward.success_rule overlap (success needs 80% of the box inside, not just its centre). Everything is evaluated IN THE NEW-RULE
ENVIRONMENT (the h3 config), so an episode goes on until the overlap rule fires or time runs out; both rules are recorded in every
episode (success_centre = the old rule's condition held 1 s at some point, success_overlap = the new rule's). Cooperative = that
rule's success and each duck's share of the contact impulse over the whole episode at least 25%.

Stages, in order (experiments/d2-heavybox/h3-overlap/PLAN.md is not written yet; the decision rule is in stage e):
  a baseline   the three h1 picks on the heavy check set in the new-rule environment (h1 best = seed 2: both, A idle, B idle)
  b train      per seed: stage.py to 400k duck steps, check-set eval (0 new-rule successes stops the seed), on to 2M, every kept
               checkpoint evaluated on the check set (checkpoints under 3000 steps apart count once, the later one); the pick has the
               most cooperative successes under the new rule (ties: more new-rule successes, higher mean final overlap, earlier step)
  c solo       each pick on the check set with duck A idle and with duck B idle
  d test       the four 200-start heavy sets (clean and L2 first): the h1 picks and each h3 pick, three modes for h1 best and the picks
  e decision   on the check set: h3 works if (1) cooperative success (new rule) is measurably above h1's, (2) mean final overlap is
               measurably higher, (3) cooperative success under the old rule is not measurably worse
  f pipeline   r6 rendezvous then the push policy (h1 best, the best h3 pick) on rendezvous_large.json with the h3 box task
  g gifs       the best pick on the L2 set: two deep placements, one failure, one solo test
Writes <results>/results.json, results.md, episodes.json. Restart-safe: every evaluation is cached in <run dir>/evals/, training
resumes from its last checkpoint. Deterministic evaluation, one episode per start, episode seed = the set's episode_seed0 + id.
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

import h1_fill_eval as F1  # noqa: E402  (the 200-start heavy sets)
import run_h1_heavy_finetune as H  # noqa: E402
from copush import cooperation as C  # noqa: E402
from copush.experiments import copy_box_task, load_stage, load_test_set  # noqa: E402

CONFIG = "experiments/d2-heavybox/h3-overlap.yaml"
E = "experiments/d2-heavybox/h3-overlap"
RUN = "runs/d2-heavybox-h3"
WARM = "runs/d2-heavybox-h1/s2/best.zip"
WARM_SHA = "73ab610c6ecefa9eccf72c05a9485cfac3d302c9eddf67d8030745e872ceb39c"
H1 = {f"h1_s{i}": f"runs/d2-heavybox-h1/s{i}/best.zip" for i in (1, 2, 3)}
H1_BEST = "h1_s2"
R6 = H.R6
RV_SET = H.RV_SET
KEYS = list(H.LIGHT)                                                     # clean, noisy, L1, L2
SETS = {"check": (H.CHECK, H.LIGHT["L2"][1]), **{f"heavy_{k}": (F1.SET200[k], H.LIGHT[k][1]) for k in KEYS}}
TEST_ORDER = ["heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]
MODES = H.MODES
BUCKETS = H.BUCKETS
RULES = {"new": ("success_overlap", "overlap rule (>= 80% of the box inside)"), "old": ("success_centre", "centre rule (box centre inside)")}
_W: dict = {}
RUN_DIR = RUN


def rp(p):
    return H.rp(p)


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    os.makedirs(rp(RUN_DIR), exist_ok=True)
    open(rp(os.path.join(RUN_DIR, "progress.log")), "a").write(line + "\n")


def set_cfg(key: str, config: str = CONFIG) -> dict:
    """The env config of a set: its own duck start noise, the stand-still action on, and the h3 box task (mass, step limit, reward
    version, the overlap reward and success rule) copied in, with the stage's `obs` block (history_steps; 1 before Stage 2)."""
    _, cfg_path = SETS[key]
    _, cfg = load_stage(cfg_path)
    cfg["env"]["stand_still"] = {**cfg["env"]["stand_still"], "enabled": True}
    src = load_stage(config)[1]
    copy_box_task(cfg, src)
    cfg["obs"] = dict(src.get("obs") or {"history_steps": 1})
    return cfg


# ── evaluation ───────────────────────────────────────────────────────────────

def _init(config, push_log=False):
    """push_log: the envs keep the per-step push log (copush.pushlog) and every episode carries it as "push_log". The
    episodes themselves are the same with it on."""
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(config=config, env={}, act={}, starts={}, seed0={}, push_log=bool(push_log))


def _episode(job):
    policy, key, mode, k = job
    from copush.env import CoPushEnv
    if key not in _W["env"]:                                             # one env per worker and set, built once and reused
        doc = load_test_set(SETS[key][0])
        cfg = set_cfg(key, _W["config"])
        if _W.get("push_log"):
            cfg["env"]["push_log"] = True
        _W["env"][key] = CoPushEnv(cfg, split="eval")
        _W["starts"][key], _W["seed0"][key] = doc["starts"], doc.get("episode_seed0", 10000)
    if policy not in _W["act"]:
        from test_set import make_act_factory
        _W["act"][policy] = make_act_factory("p", H.policy_spec(policy))          # tags: @own / @partner, @hist:N
    env, start = _W["env"][key], _W["starts"][key][k]
    seed = _W["seed0"][key] + start["id"]
    act = _W["act"][policy](env, seed)
    obs, _ = env.reset(seed=seed, options={"box": start})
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
    nn = lambda x: None if x != x else round(float(x), 4)                # noqa: E731
    r5 = lambda x: None if x is None else round(float(x), 5)             # noqa: E731
    extra = {"push_log": list(env.push_log)} if _W.get("push_log") else {}
    return {**extra, "k": k, "id": start["id"], "reason": es["reason"], "steps": int(es["steps"]),
            "success_overlap": bool(es["success_overlap"]), "success_overlap_step": es["success_overlap_step"],
            "success_centre": bool(es["success_centre"]), "success_centre_step": es["success_centre_step"],
            "final_overlap": r5(es["final_overlap"]), "max_overlap": r5(es["max_overlap"]),
            "overlap_at_entry": r5(es["overlap_at_centre_entry"]), "final_yaw_deg": round(float(es["final_yaw_deg"]), 3),
            "contact_share_a": nn(es["contact_share"]["duck_a"]), "push_share_a": nn(es["push_share"]["duck_a"]),
            "contact_impulse": [round(es["contact_impulse"][d], 3) for d in ("duck_a", "duck_b")],
            "push_impulse": [round(es["push_impulse"][d], 3) for d in ("duck_a", "duck_b")],
            "fell": any(es["fell"].values()), "final_dist": round(es["final_dist"], 4), "min_dist": round(es["min_dist"], 4),
            "mass": float(env.sim.m.body_mass[env.sim.box_body]), "max_steps": int(env.ecfg["max_steps"]),
            "success_rule": es["success_rule"]}


class Evaluator:
    def __init__(self, run, config, workers, limit=None):
        self.run, self.config, self.workers, self.limit = run, config, workers, limit

    def __call__(self, label: str, policy: str, key: str, mode: str = "both") -> list:
        path = os.path.join(self.run, "evals", f"{label}__{key}__{mode}.json")
        got = H.read_json(path)
        if got:
            return got["episodes"]
        n = len(load_test_set(SETS[key][0])["starts"])
        n = min(n, self.limit) if self.limit else n
        t0 = time.time()
        from copush.memguard import cap_workers
        with Pool(cap_workers(self.workers), initializer=_init, initargs=(self.config,)) as p:
            eps = sorted(p.map(_episode, [(policy, key, mode, k) for k in range(n)], chunksize=2), key=lambda e: e["k"])
        H.write_json(path, {"label": label, "policy": policy, "set": SETS[key][0], "mode": mode, "episodes": eps}, separators=(",", ":"))
        s = summarize(eps)
        log(f"eval {label} on {key} ({mode}): task new {s['new']['task']['k']}/{s['n']}, cooperative new {s['new']['cooperative']['contact']['k']}, "
            f"old {s['old']['task']['k']}/{s['old']['cooperative']['contact']['k']}, mean final overlap {s['overlap']['mean']:.3f}, "
            f"{time.time() - t0:.0f} s")
        return eps


def mean_ci(xs):
    n = len(xs)
    m = sum(xs) / n if n else float("nan")
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    h = 1.96 * sd / math.sqrt(n) if n else float("nan")
    return m, m - h, m + h


def coop(e, rule, th):
    return C.is_cooperative(e[RULES[rule][0]], e["contact_share_a"], th)


def summarize(eps: list, th: float = None) -> dict:
    """Both rules: task and cooperative success (Wilson 95%), steps to success, the push shares of the weaker duck; the final overlap
    (mean with a normal 95% interval, percentiles, under 50 / 50 to 80 / over 80% counts); falls, tip-overs, box lost, timeouts."""
    th = C.threshold_of(load_stage(CONFIG)[1]) if th is None else th
    n = len(eps)
    cell = lambda k, of=n: {"k": k, "n": of, "rate": k / of if of else float("nan"), "ci": list(C.wilson(k, of))}   # noqa: E731
    out = {"n": n, "threshold": th}
    for rule, (field, _) in RULES.items():
        ok = [e for e in eps if e[field]]
        s = C.summarize([dict(e, i=e["id"], success=e[field]) for e in eps], th)
        weak = [C.weaker_share(e["contact_share_a"]) for e in ok]
        step = [e[field + "_step"] for e in ok if e[field + "_step"] is not None]
        out[rule] = {"task": s["task"], "cooperative": s["cooperative"], "one_duck_under": s["one_duck_under"],
                     "weaker_share_buckets": {f"{round(100 * lo)}-{round(100 * min(hi, .5))}%": cell(
                         sum(1 for w in weak if (w or 0.0) >= lo and (w or 0.0) < hi), len(ok)) for lo, hi in BUCKETS},
                     "steps_mean": sum(step) / len(step) if step else None, "steps_max": max(step, default=None)}
    fin = [e["final_overlap"] for e in eps]
    m, lo, hi = mean_ci(fin)
    q = F1.quant(fin)
    out["overlap"] = {"mean": m, "ci": [lo, hi], **{k: q.get(k) for k in ("min", "p10", "p50", "p90", "max")},
                      "under_50": sum(x < 0.5 for x in fin), "from_50_to_80": sum(0.5 <= x < 0.8 for x in fin),
                      "over_80": sum(x >= 0.8 for x in fin),
                      "mean_of_new_rule_successes": (sum(e["final_overlap"] for e in eps if e["success_overlap"]) / max(1, sum(e["success_overlap"] for e in eps)))
                      if any(e["success_overlap"] for e in eps) else None}
    out["falls"], out["tip_overs"] = cell(sum(e["fell"] for e in eps)), cell(sum(e["reason"] == "box_tipped" for e in eps))
    out["box_lost"], out["timeouts"] = cell(sum(e["reason"] == "box_lost" for e in eps)), cell(sum(e["reason"] == "timeout" for e in eps))
    out["reasons"] = {r: sum(e["reason"] == r for e in eps) for r in sorted({e["reason"] for e in eps})}
    return out


def values(th):
    return {"coop_new": lambda e: float(coop(e, "new", th)), "coop_old": lambda e: float(coop(e, "old", th)),
            "task_new": lambda e: float(e["success_overlap"]), "task_old": lambda e: float(e["success_centre"]),
            "overlap": lambda e: float(e["final_overlap"])}


def paired_all(eps: dict, a: tuple, b: tuple, th: float) -> dict:
    from cooperation_report import paired
    return {k: paired(eps, a, b, v) for k, v in values(th).items()}


# ── training ─────────────────────────────────────────────────────────────────

def ckpt_steps(out: str) -> list:
    return H.ckpt_steps(out)


def dedupe(steps: list, gap: int) -> list:
    """Checkpoints less than `gap` steps apart count once: the later one."""
    steps = sorted(steps)
    return [s for i, s in enumerate(steps) if i + 1 == len(steps) or steps[i + 1] - s >= gap]


def pick_key(c):
    return (c["coop_new"], c["task_new"], c["overlap_mean"], -c["step"])


def train_seed(ev, config, run, seed, steps, early_at, gap, can_stop=True) -> dict:
    out = os.path.join(run, f"s{seed}")
    done = H.read_json(os.path.join(out, "h3.json"))
    if done:
        return done
    res = {"seed": seed, "out": out, "early_stopped": False}
    if not any(s >= early_at for s in ckpt_steps(out)):
        log(f"seed {seed}: training to {early_at} duck steps")
        H.stage_py(config, seed, out, early_at)
    first = min(s for s in ckpt_steps(out) if s >= early_at)
    eps = ev(f"s{seed}@{first}", os.path.join(out, "checkpoints", f"ckpt_{first}.zip"), "check")
    res["early_check"] = {"step": first, "task_successes_new_rule": sum(e["success_overlap"] for e in eps),
                          "task_successes_old_rule": sum(e["success_centre"] for e in eps), "n": len(eps)}
    if res["early_check"]["task_successes_new_rule"] == 0 and can_stop:
        res["early_stopped"] = True
        log(f"seed {seed}: 0 new-rule task successes on the check set at {first} steps; this seed stops here (reported)")
    else:
        if not (H.read_json(os.path.join(out, "results.json"), {}) or {}).get("steps", 0) >= steps:
            log(f"seed {seed}: {res['early_check']['task_successes_new_rule']} new-rule check-set successes at {first}; training on to {steps}")
            H.stage_py(config, seed, out, steps)
        curve = []
        for st in dedupe(ckpt_steps(out), gap):
            s = summarize(ev(f"s{seed}@{st}", os.path.join(out, "checkpoints", f"ckpt_{st}.zip"), "check"))
            curve.append({"step": st, "coop_new": s["new"]["cooperative"]["contact"]["k"], "task_new": s["new"]["task"]["k"],
                          "coop_old": s["old"]["cooperative"]["contact"]["k"], "task_old": s["old"]["task"]["k"],
                          "overlap_mean": s["overlap"]["mean"], "n": s["n"], "falls": s["falls"]["k"],
                          "tip_overs": s["tip_overs"]["k"], "timeouts": s["timeouts"]["k"]})
        best = max(curve, key=pick_key)
        shutil.copyfile(rp(os.path.join(out, "checkpoints", f"ckpt_{best['step']}.zip")), rp(os.path.join(out, "best.zip")))
        res.update(curve=curve, pick=best, pick_path=os.path.join(out, "best.zip"), pick_sha256=H.sha256(os.path.join(out, "best.zip")),
                   wall_s=(H.read_json(os.path.join(out, "results.json"), {}) or {}).get("wall_s"))
        log(f"seed {seed}: pick step {best['step']} (cooperative new {best['coop_new']}/{best['n']}, task new {best['task_new']}, "
            f"mean final overlap {best['overlap_mean']:.3f})")
    H.write_json(os.path.join(out, "h3.json"), res, indent=1)
    return res


# ── pipeline and clips ───────────────────────────────────────────────────────

def pipeline(run, config, label, push, workers, limit) -> dict:
    out = os.path.join(run, f"pipeline_{label}")
    if not os.path.exists(rp(os.path.join(out, "results.json"))):
        cmd = [sys.executable, "scripts/rl/rendezvous_eval.py", "eval", "--rendezvous", R6, "--push", push, "--out", out,
               "--box-task-from", config, "--workers", str(workers)] + (["--starts", str(limit)] if limit else [])
        with open(rp(out + ".log"), "w") as f:
            if subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode:
                raise SystemExit(f"pipeline eval failed (see {out}.log)")
        log(f"pipeline {label}: done")
    return H.read_json(os.path.join(out, "results.json"))


def pipeline_summary(doc: dict, th: float) -> dict:
    eps = doc["episodes"]
    n = len(eps)
    one = [dict(e, success_overlap=e["push_success_overlap"], success_centre=e["push_success_centre"], final_overlap=e["push_final_overlap"],
                id=e["id"]) for e in eps]
    out = {"n": n, "docked": sum(e["arrived"] for e in eps), "push_reasons": doc["summary"]["all"]["push_reasons"]}
    for rule, (field, _) in RULES.items():
        s = C.summarize([dict(e, i=e["id"], success=e[field]) for e in one], th)
        out[rule] = {"task": s["task"], "cooperative": s["cooperative"]}
    fin = [e["final_overlap"] for e in one]
    m, lo, hi = mean_ci(fin)
    out["overlap"] = {"mean": m, "ci": [lo, hi], "under_50": sum(x < 0.5 for x in fin), "from_50_to_80": sum(0.5 <= x < 0.8 for x in fin),
                      "over_80": sum(x >= 0.8 for x in fin)}
    return out


def record(config, policy, key, k, mode, label, base) -> dict:
    """One episode as <base>.mp4 and .gif (2x speed), with the box's overlap on the frame."""
    from copush.sim import CONTROL_DT
    from copush.video import VideoRecorder
    _init(config)
    _episode((policy, key, mode, k))                                    # builds the env and the policy; the episode is then replayed
    env = _W["env"][key]
    q = env.sim.m.vis                                                   # a lean offscreen renderer: the default 4096 shadow map and 1280x720
    q.quality.shadowsize, q.quality.offsamples, q.global_.offwidth, q.global_.offheight = 512, 0, 480, 272   # buffer cost about 0.7 GB
    # the gif plays at 5 frames per second at 2x speed, so one frame per 0.4 s of simulation (what h1's clips kept of 25 fps)
    rec = VideoRecorder(env.sim.m, base + ".mp4", fps=5, width=480, height=270)
    every, count = max(1, round(0.4 / CONTROL_DT)), [0]
    mass = float(env.sim.m.body_mass[env.sim.box_body])

    def hook(st, _):
        if count[0] % every == 0:
            rec.frame(env.sim.d, st, [label, f"box {mass:.2f} kg, step {env.steps + 1} of {env.ecfg['max_steps']}, "
                                             f"{100 * st['overlap']:.0f}% of the box inside"])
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
    _W.clear()
    return e


def make_gifs(ev, run, config, label, policy, th) -> list:
    done = H.read_json(os.path.join(run, "gifs", "gifs.json"))
    if done:
        return done
    key = "heavy_L2"
    eps = ev(label, policy, key)
    solo = ev(label, policy, key, "A_idle")
    deep = sorted((e for e in eps if coop(e, "new", th)), key=lambda e: (-e["final_overlap"], e["k"]))
    bad = [e for e in eps if not e["success_overlap"]]
    plan = [(e, "both", "deep_placement") for e in deep[:2]] + [(e, "both", "failure") for e in bad[:1]]
    solo_pick = next((solo[e["k"]] for e in deep), None) or (solo[0] if solo else None)
    if solo_pick is not None:
        plan.append((solo_pick, "A_idle", "solo_test_duck_a_idle"))
    out, gdir = [], rp(os.path.join(run, "gifs"))
    os.makedirs(gdir, exist_ok=True)
    for e, mode, kind in plan:
        name = f"{kind}_start{e['id']:03d}"
        text = {"deep_placement": "h3: both ducks push", "failure": "h3: failure", "solo_test_duck_a_idle": "h3 solo test: duck A idle"}[kind]
        r = record(config, policy, key, e["k"], mode, text, os.path.join(gdir, name))
        if (r["reason"], r["steps"]) != (e["reason"], e["steps"]):
            log(f"gif {name}: the replay ended {r['reason']} at {r['steps']}, the evaluation {e['reason']} at {e['steps']}")
        w = C.weaker_share(r["contact_share_a"])
        out.append({"file": name + ".gif", "kind": kind, "mode": mode, "id": e["id"], "reason": r["reason"], "steps": r["steps"],
                    "final_overlap": r["final_overlap"], "contact_share_a": r["contact_share_a"], "weaker_share": w})
        log(f"gif {name}: start {e['id']}, ended {r['reason']} in {r['steps']} steps, final overlap {r['final_overlap']:.3f}, "
            f"duck A contact share {r['contact_share_a']}, weaker duck {None if w is None else round(w, 3)}")
    H.write_json(os.path.join(run, "gifs", "gifs.json"), out, indent=1)
    return out


# ── report ───────────────────────────────────────────────────────────────────

pc, kn = H.pc, H.kn


def pp(p: dict, scale=100, unit="") -> str:
    return (f"{scale * p['diff']:+.1f} ({scale * p['ci'][0]:+.1f} to {scale * p['ci'][1]:+.1f}){unit}; seeds "
            + ", ".join(f"{scale * s['diff']:+.1f}" for s in p["per_seed"])
            + ("; **measurable**" if p["measurable"] else "; no measurable difference"))


def ov_cell(o):
    return f"{o['mean']:.3f} ({o['ci'][0]:.3f} to {o['ci'][1]:.3f})"


def table(title, rows: dict, solo: dict) -> list:
    L = [f"### {title}", "",
         "| policy | n | task, new rule | **cooperative, new rule** | task, old rule | cooperative, old rule | **mean final overlap (95%)** | "
         "overlap p10 / p50 / p90 | under 50 / 50-80 / over 80% | duck B alone (A idle): new-rule task | duck A alone (B idle): new-rule task | "
         "falls | tip-overs | box lost | timeouts | steps to success new, mean (max) | steps old, mean (max) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, s in rows.items():
        so, o = solo.get(n, {}), s["overlap"]
        steps = lambda r: f"{s[r]['steps_mean']:.0f} ({s[r]['steps_max']})" if s[r]["task"]["k"] else "none"        # noqa: E731
        L.append(f"| {n} | {s['n']} | {pc(s['new']['task'])} | **{pc(s['new']['cooperative']['contact'])}** | {pc(s['old']['task'])} | "
                 f"{pc(s['old']['cooperative']['contact'])} | **{ov_cell(o)}** | {o['p10']:.2f} / {o['p50']:.2f} / {o['p90']:.2f} | "
                 f"{o['under_50']} / {o['from_50_to_80']} / {o['over_80']} | "
                 + " | ".join(pc(so[m]["new"]["task"]) if m in so else "not run" for m in ("A_idle", "B_idle"))
                 + f" | {kn(s['falls'])} | {kn(s['tip_overs'])} | {kn(s['box_lost'])} | {kn(s['timeouts'])} | {steps('new')} | {steps('old')} |")
    L += ["", "Share of the pushing done by the duck doing less (contact impulse), of the successes under each rule:", "",
          "| policy | rule | successes | " + " | ".join(next(iter(rows.values()))["new"]["weaker_share_buckets"]) + " |", "|---|---|---|" + "---|" * len(BUCKETS)]
    for n, s in rows.items():
        for r in ("new", "old"):
            L.append(f"| {n} | {r} | {s[r]['task']['k']} | " + " | ".join(
                f"{c['k']} ({100 * c['rate']:.0f}%)" if c["n"] else "0" for c in s[r]["weaker_share_buckets"].values()) + " |")
    return L + [""]


def run(a) -> int:
    global RUN_DIR
    dry = a.dry_run
    stage, cfg0 = load_stage(CONFIG)
    h = stage["h3"]
    suffix = "-dry" if dry else ("" if not a.max_steps or a.max_steps == cfg0["env"]["max_steps"] else f"-t{a.max_steps}")
    run_dir = RUN + suffix
    results = os.path.join(E, "results" + ("" if dry else suffix))
    gif_out = os.path.join(E, "gifs" + ("" if dry else suffix))
    config, workers, limit = CONFIG, a.workers, None
    steps, early, seeds, gap = stage["steps"], h["early_stop_at"], list(h["seeds"]), h["dedup_steps"]
    RUN_DIR = run_dir
    if dry or suffix:                                                  # a copy of the config
        d = yaml.safe_load(open(rp(CONFIG)))
        if suffix and not dry:                                         # another step limit: the time penalty stays 3 / limit
            n = a.max_steps
            d["overrides"]["env"]["max_steps"] = n
            d["overrides"]["reward_versions"] = {"v1.1-t130": dict(cfg0["reward_versions"]["v1.1-t130"], time_penalty=round(3.0 / n, 6))}
        if dry:
            dr = h["dry_run"]
            steps, early, seeds, limit, workers = dr["steps"], dr["early_stop_at"], list(dr["seeds"]), dr["starts"], 1
            d.update(steps=steps, checkpoint_every=dr["checkpoint_every"], max_videos=0)
            d["overrides"].setdefault("ppo", {})["n_envs"] = dr["n_envs"]          # the dry run's training envs (the real run keeps 8)
            d["overrides"]["rl"] = {"eval_every": dr["checkpoint_every"]}
        os.makedirs(rp(run_dir), exist_ok=True)
        config = os.path.join(run_dir, "config.yaml")
        yaml.safe_dump(d, open(rp(config), "w"))
        results = os.path.join(run_dir, "results") if dry else results
        gif_out = os.path.join(run_dir, "gifs_out") if dry else gif_out
    _, cfg = load_stage(config)
    if H.sha256(WARM) != WARM_SHA:
        raise SystemExit(f"{WARM} is not h1's best pick (seed 2; sha256 {H.sha256(WARM)})")
    th = C.threshold_of(cfg)
    ev = Evaluator(run_dir, config, workers, limit)
    r = cfg["reward"]
    log(f"h3 start: box {cfg['box']['mass']} kg, {cfg['env']['max_steps']} steps, reward {r['version']} (time penalty "
        f"{cfg['reward_versions'][r['version']]['time_penalty']}), w_overlap {r['w_overlap']}, success rule {r['success_rule']} at "
        f"{r['success_overlap']}, seeds {seeds}, {steps} duck steps, {workers} eval workers, {cfg['ppo']['n_envs']} training envs"
        + (" (DRY RUN)" if dry else ""))

    # (a) baseline: the h1 picks in the new-rule environment
    for p, path in H1.items():
        for m in (MODES if p == H1_BEST else ("both",)):
            ev(p, path, "check", m)
    # (b) train
    seeds_res = {f"s{s}": train_seed(ev, config, run_dir, s, steps, early, gap, can_stop=not dry) for s in seeds}
    picks = {f"h3_{k}": r_["pick_path"] for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    pick_step = {f"h3_{k}": r_["pick"]["step"] for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    names = {**{p: f"h1 seed {p[-1]}" + (" (h1 best)" if p == H1_BEST else "") for p in H1},
             **{p: f"h3 seed {p[-1]} (pick, step {pick_step[p]})" for p in picks}}
    pols = {**H1, **picks}
    for p in picks:                                                    # (c) solo tests on the check set
        for m in ("A_idle", "B_idle"):
            ev(p, picks[p], "check", m)

    # (d) test sets
    def modes_of(p):
        return MODES if p == H1_BEST or p in picks else ("both",)
    E_ = {}
    for key in ["check"] + TEST_ORDER:
        E_[key] = {p: {m: ev(p, pols[p], key, m) for m in modes_of(p)} for p in pols}
    S = {key: {p: {m: summarize(e, th) for m, e in v.items()} for p, v in d.items()} for key, d in E_.items()}
    h1s = tuple(H1)
    pair = {}
    if picks:
        for key in E_:
            both = {p: E_[key][p]["both"] for p in pols}
            pair[key] = {"vs_h1_three_seeds": paired_all(both, tuple(picks), h1s, th),
                         "vs_h1_best": paired_all(both, tuple(picks), (H1_BEST,), th)}

    # (e) decision rule on the check set
    dec = {"threshold": th}
    if picks:
        c = pair["check"]["vs_h1_three_seeds"]
        dec.update(
            cooperative_new=c["coop_new"], overlap=c["overlap"], cooperative_old=c["coop_old"],
            cond1_cooperative_new_measurably_above_h1=bool(c["coop_new"]["measurable"] and c["coop_new"]["diff"] > 0),
            cond2_mean_overlap_measurably_higher=bool(c["overlap"]["measurable"] and c["overlap"]["diff"] > 0),
            cond3_old_rule_cooperative_not_measurably_worse=bool(c["coop_old"]["ci"][1] >= 0),
            vs_h1_best={k: pair["check"]["vs_h1_best"][k] for k in ("coop_new", "overlap", "coop_old")})
        dec["h3_works"] = bool(dec["cond1_cooperative_new_measurably_above_h1"] and dec["cond2_mean_overlap_measurably_higher"]
                               and dec["cond3_old_rule_cooperative_not_measurably_worse"])
        log("DECISION (check set): (1) cooperative success, new rule, measurably above h1: "
            f"{'YES' if dec['cond1_cooperative_new_measurably_above_h1'] else 'NO'} ({pp(c['coop_new'])}); (2) mean final overlap measurably higher: "
            f"{'YES' if dec['cond2_mean_overlap_measurably_higher'] else 'NO'} ({pp(c['overlap'], 1, ' overlap')}); (3) old-rule cooperative success "
            f"not measurably worse: {'YES' if dec['cond3_old_rule_cooperative_not_measurably_worse'] else 'NO'} ({pp(c['coop_old'])}). "
            f"h3 works: {'YES' if dec['h3_works'] else 'NO'}")

    # (f) pipeline, (g) gifs
    pipe, gifs, best = {}, [], None
    if picks:
        best = max(picks, key=lambda p: pick_key({"coop_new": seeds_res[p[3:]]["pick"]["coop_new"], "task_new": seeds_res[p[3:]]["pick"]["task_new"],
                                                  "overlap_mean": seeds_res[p[3:]]["pick"]["overlap_mean"], "step": seeds_res[p[3:]]["pick"]["step"]}))
        docs = {H1_BEST: pipeline(run_dir, config, H1_BEST, H1[H1_BEST], workers, limit), best: pipeline(run_dir, config, best, picks[best], workers, limit)}
        ps = {k: pipeline_summary(d, th) for k, d in docs.items()}
        pe = {k: [dict(e, success_overlap=e["push_success_overlap"], success_centre=e["push_success_centre"], final_overlap=e["push_final_overlap"])
                  for e in d["episodes"]] for k, d in docs.items()}
        pipe = {"best": best, "summary": ps, "paired_best_minus_h1_best": paired_all(pe, (best,), (H1_BEST,), th)}
        gifs = make_gifs(ev, run_dir, config, best, picks[best], th)
        os.makedirs(rp(gif_out), exist_ok=True)
        for g in gifs:
            shutil.copyfile(rp(os.path.join(run_dir, "gifs", g["file"])), rp(os.path.join(gif_out, g["file"])))

    doc = {"config": config, "dry_run": dry, "box_mass": cfg["box"]["mass"], "max_steps": cfg["env"]["max_steps"], "reward": r, "steps": steps,
           "threshold": th, "warm_start": WARM, "seeds": seeds_res, "names": names, "summary": S, "paired": pair, "decision": dec,
           "pipeline": pipe, "gifs": gifs, "sets": {k: v[0] for k, v in SETS.items()}}
    H.write_json(os.path.join(results, "results.json"), doc, indent=1)
    keep = ("id", "reason", "steps", "success_overlap", "success_centre", "success_overlap_step", "success_centre_step", "final_overlap",
            "contact_share_a", "push_share_a", "fell")
    H.write_json(os.path.join(results, "episodes.json"),
                 {key: {p: {m: [{f: e.get(f) for f in keep} for e in v] for m, v in d.items()} for p, d in dd.items()} for key, dd in E_.items()},
                 separators=(",", ":"))

    L = ["# h3 overlap: results", "",
         "Written by `scripts/rl/run_h3_overlap.py`" + (" (DRY RUN: a few thousand training steps, a handful of starts per evaluation; the numbers mean nothing)" if dry else "")
         + f". Box {cfg['box']['mass']} kg, {cfg['env']['max_steps']}-step limit, reward {r['version']} + {r['w_overlap']} x the change in overlap, episodes end on the "
           f"{r['success_rule']} rule (overlap at least {r['success_overlap']}). Every policy, h1 included, is evaluated in this environment, so an h1 episode "
           "continues after its box centre is inside, until 80% of the box is inside or time runs out. Deterministic, one episode per start. New rule = the "
           "overlap rule; old rule = the box centre inside (held 1 s at some point in the episode). Cooperative = that rule's success and each duck at least "
           f"{round(100 * th)}% of the contact impulse over the whole episode; 95% Wilson intervals for rates, normal 95% interval for mean overlap.", "",
         "## Training", "", "| seed | early check | pick (step) | check set at the pick: cooperative new / task new / mean overlap | wall time |", "|---|---|---|---|---|"]
    for k, r_ in seeds_res.items():
        ec = r_["early_check"]
        L.append(f"| {r_['seed']} | {ec['task_successes_new_rule']}/{ec['n']} new-rule successes at {ec['step']} | "
                 + ("stopped early (0 new-rule successes)" if r_["early_stopped"] else
                    f"{r_['pick']['step']} | {r_['pick']['coop_new']}/{r_['pick']['n']} / {r_['pick']['task_new']} / {r_['pick']['overlap_mean']:.3f} | "
                    f"{(r_['wall_s'] or 0) / 60:.0f} min") + " |")
    L += ["", "Check set, every kept checkpoint (cooperative new / task new / mean final overlap):", ""]
    for k, r_ in seeds_res.items():
        if not r_["early_stopped"]:
            L.append(f"- seed {r_['seed']}: " + ", ".join(f"{c['step'] // 1000}k {c['coop_new']}/{c['task_new']}/{c['overlap_mean']:.2f}" for c in r_["curve"]))
    title = {"check": "Check set (heavy box, L2 start noise; used for picking and for the decision rule)",
             **{f"heavy_{k}": f"Test set: {k}, heavy box, 200 starts (`{F1.SET200[k]}`)" for k in KEYS}}
    L += ["", "## Results", ""]
    for key in S:
        L += table(title[key], {names[p]: S[key][p]["both"] for p in pols}, {names[p]: {m: S[key][p][m] for m in ("A_idle", "B_idle") if m in S[key][p]} for p in pols})
        if picks:
            for ref, lab in (("vs_h1_three_seeds", "h1 (its 3 seeds averaged per start)"), ("vs_h1_best", "h1 best (seed 2)")):
                pr = pair[key][ref]
                L += [f"h3 (the {len(picks)} seeds averaged per start) minus {lab}, same starts, percentage points unless stated: cooperative success new rule "
                      f"{pp(pr['coop_new'])}. Cooperative success old rule {pp(pr['coop_old'])}. Task success new rule {pp(pr['task_new'])}. Task success old rule "
                      f"{pp(pr['task_old'])}. Final overlap (fraction of the box, x100) {pp(pr['overlap'])}.", ""]
    if picks:
        L += ["## Decision rule (check set)", "",
              f"- (1) Cooperative success under the NEW rule measurably above h1's: **{'yes' if dec['cond1_cooperative_new_measurably_above_h1'] else 'no'}** ({pp(dec['cooperative_new'])}).",
              f"- (2) Mean final overlap measurably higher than h1's: **{'yes' if dec['cond2_mean_overlap_measurably_higher'] else 'no'}** ({pp(dec['overlap'])}, in overlap points).",
              f"- (3) Cooperative success under the OLD rule not measurably worse (interval of h3 minus h1 not entirely below 0): **{'yes' if dec['cond3_old_rule_cooperative_not_measurably_worse'] else 'no'}** ({pp(dec['cooperative_old'])}).",
              f"- **h3 works: {'yes' if dec['h3_works'] else 'no'}.**", "",
              "## Full pipeline (r6 rendezvous, then the push policy; h3 box task; `experiments/test_sets/rendezvous_large.json`)", "",
              "| push policy | n | docked | task new | **cooperative new** | task old | cooperative old | mean final overlap (95%) | under 50 / 50-80 / over 80% | push endings |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for k, s in pipe["summary"].items():
            o = s["overlap"]
            L.append(f"| {names[k]} | {s['n']} | {s['docked']}/{s['n']} | {pc(s['new']['task'])} | **{pc(s['new']['cooperative']['contact'])}** | {pc(s['old']['task'])} | "
                     f"{pc(s['old']['cooperative']['contact'])} | {ov_cell(o)} | {o['under_50']} / {o['from_50_to_80']} / {o['over_80']} | "
                     f"{', '.join(f'{x} {v}' for x, v in s['push_reasons'].items())} |")
        pb = pipe["paired_best_minus_h1_best"]
        L += ["", f"{names[pipe['best']]} minus h1 best, same starts (one seed each, so no seed rule): cooperative new {pp(pb['coop_new'])}. Cooperative old "
                  f"{pp(pb['coop_old'])}. Final overlap {pp(pb['overlap'])}.", "", "## Clips", ""]
        L += [f"- `{g['file']}`: {g['kind'].replace('_', ' ')}, start {g['id']}, ended {g['reason']} in {g['steps']} steps, final overlap {g['final_overlap']:.2f}, "
              f"weaker duck's share {g['weaker_share']}" for g in gifs]
    open(rp(os.path.join(results, "results.md")), "w").write("\n".join(L) + "\n")
    log(f"h3 done: results in {results}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-steps", type=int, default=None, help="another step limit; the time penalty becomes 3 / N (own run dir and results)")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
