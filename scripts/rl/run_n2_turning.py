#!/usr/bin/env python3
"""Stage 2, n2: n1 seed 1 fine-tuned with more long turns in training (experiments/stage2-nopartner/n2-turning/config.yaml, PLAN.md).

    caffeinate -is scripts/rl.sh scripts/rl/run_n2_turning.py > runs/n2.log 2>&1        # the whole run
    scripts/rl.sh scripts/rl/run_n2_turning.py --dry-run                               # tiny end-to-end test (runs/stage2-nopartner-n2-dry/)

The one change from n1 is env.box_start.turn_frac (0.30 of training starts redrawn until the turn angle is above 45 degrees).
Everything is evaluated in the n1 environment with the `@own` view (no partner entries, 4 stacked views).
Turn angle of a start (copush.pushlog.start_turn_deg): the clockwise rotation that points the box's pushing face at the target.
Stages, in order:
  a baseline   n1 seed 1's pick (the warm start): its cached evaluations are copied from the n1 run (same sets, task and view)
  b train      per seed: stage.py from n1 seed 1 to 400k duck steps, check-set eval (0 task successes under the 80% rule stops the
               seed), on to 1M, every kept checkpoint evaluated on the check set; the pick has the most cooperative successes
               (80% rule; ties: task successes, mean final overlap, earlier step)
  c solo       each pick on the check set with duck A idle and with duck B idle
  d test       the four 200-start heavy sets: each pick, both ducks, A idle and B idle
  e decision   check set, n2 (3 seeds averaged per start) minus n1 seed 1, paired by start: (1) cooperative success on starts
               with a turn above 15 degrees (both signs) measurably higher, (2) cooperative success over all starts not
               measurably worse, (3) every pick's two solo tests under 10% task success
  f push log   the best pick's long-turn successes and failures replayed with the per-step push log (scripts/rl/push_log.py)
  g gifs       the best pick on the L2 set: a long-turn success, a long-turn failure, a straight push
Writes <results>/results.json, results.md, episodes.json. Restart-safe: every evaluation is cached in <run dir>/evals/, training
resumes from its last checkpoint. Deterministic evaluation, one episode per start, episode seed = the set's episode_seed0 + id.
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import run_h1_heavy_finetune as H  # noqa: E402
import run_h3_overlap as R  # noqa: E402
from copush import cooperation as C  # noqa: E402
from copush.experiments import load_stage, load_test_set  # noqa: E402
from copush.pushlog import start_turn_deg  # noqa: E402

CONFIG = "experiments/stage2-nopartner/n2-turning/config.yaml"
E = "experiments/stage2-nopartner/n2-turning"
RUN = "runs/stage2-nopartner-n2"
TAG = "@own"                                         # no partner entries, the env's stacked views
BINS = (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15), ("+15 to +45", lambda t: 15 < t <= 45),
        ("above +45", lambda t: t > 45))
N1_LATER = (1401408, 1601408, 1801408, 2002944)      # n1 seed 1's own checkpoints after its pick (uniform starts): the control

rp, log, pc, kn, pp = H.rp, R.log, H.pc, H.kn, R.pp


def turns_of(key: str) -> list:
    doc = load_test_set(R.SETS[key][0])
    return [start_turn_deg(s, doc["target"]) for s in doc["starts"]]


def versions() -> dict:
    out = {"machine": f"{platform.machine()} {platform.system()} {platform.mac_ver()[0] or platform.release()}", "python": platform.python_version()}
    for m in ("mujoco", "stable_baselines3", "numpy", "onnxruntime", "torch", "gymnasium"):
        try:
            out[m] = __import__(m).__version__
        except Exception:
            out[m] = None
    return out


def train_seed(ev, config, run, seed, steps, early_at, gap, th, can_stop=True) -> dict:
    """As run_n1_nopartner.train_seed: train to the early check, then to the end; every kept checkpoint on the check set."""
    out = os.path.join(run, f"s{seed}")
    done = H.read_json(os.path.join(out, "n2.json"))
    if done:
        return done
    res = {"seed": seed, "out": out, "early_stopped": False}
    if not any(s >= early_at for s in R.ckpt_steps(out)):
        log(f"seed {seed}: training to {early_at} duck steps")
        H.stage_py(config, seed, out, early_at)
    first = min(s for s in R.ckpt_steps(out) if s >= early_at)
    ck = lambda st: os.path.join(out, "checkpoints", f"ckpt_{st}.zip") + TAG       # noqa: E731
    eps = ev(f"s{seed}@{first}", ck(first), "check")
    res["early_check"] = {"step": first, "task_successes_new_rule": sum(e["success_overlap"] for e in eps),
                          "task_successes_old_rule": sum(e["success_centre"] for e in eps), "n": len(eps)}
    if res["early_check"]["task_successes_new_rule"] == 0 and can_stop:
        res["early_stopped"] = True
        log(f"seed {seed}: 0 task successes (80% rule) on the check set at {first} steps; this seed stops here (reported)")
    else:
        if not (H.read_json(os.path.join(out, "results.json"), {}) or {}).get("steps", 0) >= steps:
            log(f"seed {seed}: {res['early_check']['task_successes_new_rule']} check-set successes at {first}; training on to {steps}")
            H.stage_py(config, seed, out, steps)
        tn, curve = turns_of("check"), []
        for st in R.dedupe(R.ckpt_steps(out), gap):
            e_ = ev(f"s{seed}@{st}", ck(st), "check")
            s = R.summarize(e_, th)
            curve.append({"step": st, "coop_new": s["new"]["cooperative"]["contact"]["k"], "task_new": s["new"]["task"]["k"],
                          "coop_old": s["old"]["cooperative"]["contact"]["k"], "task_old": s["old"]["task"]["k"],
                          "overlap_mean": s["overlap"]["mean"], "n": s["n"], "falls": s["falls"]["k"],
                          "tip_overs": s["tip_overs"]["k"], "timeouts": s["timeouts"]["k"],
                          "coop_new_by_turn": {name: [sum(R.coop(e, "new", th) for e in e_ if f(tn[e["k"]])), sum(f(tn[e["k"]]) for e in e_)]
                                               for name, f in BINS}})
        best = max(curve, key=R.pick_key)
        shutil.copyfile(rp(os.path.join(out, "checkpoints", f"ckpt_{best['step']}.zip")), rp(os.path.join(out, "best.zip")))
        res.update(curve=curve, pick=best, pick_path=os.path.join(out, "best.zip"), pick_sha256=H.sha256(os.path.join(out, "best.zip")),
                   wall_s=(H.read_json(os.path.join(out, "results.json"), {}) or {}).get("wall_s"))
        log(f"seed {seed}: pick step {best['step']} (cooperative {best['coop_new']}/{best['n']}, task {best['task_new']}, "
            f"mean final overlap {best['overlap_mean']:.3f})")
    H.write_json(os.path.join(out, "n2.json"), res, indent=1)
    return res


# ── report helpers ───────────────────────────────────────────────────────────

def stats(eps: list, th: float) -> dict:
    ok = [e for e in eps if e["success_overlap"]]
    step = [e["success_overlap_step"] for e in ok if e["success_overlap_step"] is not None]
    n = len(eps)
    cell = lambda k: {"k": k, "n": n, "rate": k / n if n else float("nan"), "ci": list(C.wilson(k, n))}        # noqa: E731
    return {"n": n, "coop_new": cell(sum(R.coop(e, "new", th) for e in eps)), "task_new": cell(len(ok)),
            "coop_old": cell(sum(R.coop(e, "old", th) for e in eps)), "task_old": cell(sum(e["success_centre"] for e in eps)),
            "timeouts": sum(e["reason"] == "timeout" for e in eps), "falls": sum(e["fell"] for e in eps),
            "tip_overs": sum(e["reason"] == "box_tipped" for e in eps), "box_lost": sum(e["reason"] == "box_lost" for e in eps),
            "steps_mean": sum(step) / len(step) if step else None, "steps_max": max(step, default=None),
            "overlap_mean": sum(e["final_overlap"] for e in eps) / n if n else None}


def by_turn(eps: list, tn: list, th: float, long_deg: float) -> dict:
    groups = {"all": lambda t: True, **dict(BINS), f"turn above {long_deg:g} (both signs)": lambda t: abs(t) > long_deg}
    return {name: stats([e for e in eps if f(tn[e["k"]])], th) for name, f in groups.items()}


def paired_by_turn(both: dict, a: tuple, b: tuple, tn: list, th: float, long_deg: float) -> dict:
    groups = {"all": lambda t: True, **dict(BINS), f"turn above {long_deg:g} (both signs)": lambda t: abs(t) > long_deg}
    out = {}
    for name, f in groups.items():
        sub = {p: [e for e in v if f(tn[e["k"]])] for p, v in both.items()}
        out[name] = R.paired_all(sub, a, b, th) if len(sub[a[0]]) > 1 else None
    return out


def rate(c) -> str:
    return f"{c['k']}/{c['n']} ({100 * c['rate']:.1f}%, {100 * c['ci'][0]:.1f} to {100 * c['ci'][1]:.1f})" if c["n"] else "none"


def make_gifs(ev, run, config, label, policy, th) -> list:
    done = H.read_json(os.path.join(run, "gifs", "gifs.json"))
    if done:
        return done
    key = "heavy_L2"
    eps, tn = ev(label, policy, key), turns_of(key)
    t = lambda e: tn[e["k"]]                                                       # noqa: E731
    good = [e for e in eps if R.coop(e, "new", th)]
    long_ok = sorted((e for e in good if t(e) > 45), key=lambda e: -t(e)) or sorted((e for e in good if t(e) > 15), key=lambda e: -t(e))
    long_bad = [e for e in eps if not e["success_overlap"] and t(e) > 45] or [e for e in eps if not e["success_overlap"] and t(e) > 15]
    straight = sorted((e for e in good if abs(t(e)) <= 15), key=lambda e: abs(t(e)))
    plan = [(x[0], kind) for x, kind in ((long_ok, "long_turn_success"), (long_bad, "long_turn_failure"), (straight, "straight_push")) if x]
    out, gdir = [], rp(os.path.join(run, "gifs"))
    os.makedirs(gdir, exist_ok=True)
    for e, kind in plan:
        name = f"{kind}_start{e['id']:03d}"
        text = f"n2 seed {label[-1]}: {kind.replace('_', ' ')}, turn {t(e):.0f} deg"
        r = R.record(config, policy, key, e["k"], "both", text, os.path.join(gdir, name))
        if (r["reason"], r["steps"]) != (e["reason"], e["steps"]):
            log(f"gif {name}: the replay ended {r['reason']} at {r['steps']}, the evaluation {e['reason']} at {e['steps']}")
        out.append({"file": name + ".gif", "kind": kind, "id": e["id"], "turn_deg": round(t(e), 1), "reason": r["reason"], "steps": r["steps"],
                    "final_overlap": r["final_overlap"], "contact_share_a": r["contact_share_a"]})
        log(f"gif {name}: start {e['id']}, turn {t(e):.0f} deg, ended {r['reason']} in {r['steps']} steps, final overlap {r['final_overlap']:.3f}, "
            f"duck A contact share {r['contact_share_a']}")
    H.write_json(os.path.join(run, "gifs", "gifs.json"), out, indent=1)
    return out


def push_logs(run, config, results, best, pick_path, n) -> dict:
    """The best pick's long-turn episodes replayed with the push log, and the two reports (n1 seed 1's log was made for the diagnosis)."""
    out = {}
    jobs = [(n["baseline_label"], n["baseline"] + TAG, n["baseline_evals"]), (best, pick_path + TAG, os.path.join(run, "evals"))]
    for label, policy, evals in jobs:
        logf = os.path.join(run, "pushlog", f"{label}.json")
        if not os.path.exists(rp(logf)):
            log(f"push log: replaying {label}'s long-turn successes and failures, one at a time")
            with open(rp(os.path.join(run, f"pushlog_{label}.log")), "w") as f:
                if subprocess.run([sys.executable, "scripts/rl/push_log.py", "replay", "--config", config, "--policy", policy, "--label", label,
                                   "--evals", evals, "--out", os.path.join(run, "pushlog")], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode:
                    raise SystemExit(f"push_log.py replay failed for {label} (see {run}/pushlog_{label}.log)")
        with open(rp(os.path.join(run, f"pushlog_report_{label}.log")), "w") as f:
            if subprocess.run([sys.executable, "scripts/rl/push_log.py", "report", "--log", logf, "--out", results, "--name", label],
                              cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode:
                raise SystemExit(f"push_log.py report failed for {label}")
        out[label] = H.read_json(os.path.join(results, f"push_by_position_{label}.json"))["groups"]
        g = out[label]["all replayed"]
        log(f"push log {label}: outer duck's share of the contact force in turning steps {100 * g['force']['mean']:.1f}% "
            f"({100 * g['force']['lo']:.1f} to {100 * g['force']['hi']:.1f}), {g['n']} episodes")
    return out


# ── the run ──────────────────────────────────────────────────────────────────

def run(a) -> int:
    dry = a.dry_run
    stage, _ = load_stage(CONFIG)
    n = stage["n2"]
    run_dir = RUN + ("-dry" if dry else "")
    results = os.path.join(run_dir, "results") if dry else os.path.join(E, "results")
    gif_out = os.path.join(run_dir, "gifs_out") if dry else os.path.join(E, "gifs")
    config, workers, limit = CONFIG, a.workers, None
    steps, early, seeds, gap, long_deg = stage["steps"], n["early_stop_at"], list(n["seeds"]), n["dedup_steps"], float(n["long_turn_deg"])
    R.RUN_DIR = run_dir                                                 # progress.log goes to the run dir
    os.makedirs(rp(os.path.join(run_dir, "evals")), exist_ok=True)
    if dry:                                                             # a copy of the config with tiny sizes
        dr = n["dry_run"]
        steps, early, seeds, limit, workers = dr["steps"], dr["early_stop_at"], list(dr["seeds"]), dr["starts"], 1
        d = yaml.safe_load(open(rp(CONFIG)))
        d.update(steps=steps, checkpoint_every=dr["checkpoint_every"], max_videos=0)
        d["overrides"].setdefault("ppo", {})["n_envs"] = dr["n_envs"]
        d["overrides"]["rl"] = {"eval_every": dr["checkpoint_every"]}
        config = os.path.join(run_dir, "config.yaml")
        yaml.safe_dump(d, open(rp(config), "w"))
    _, cfg = load_stage(config)
    base, B = n["baseline"], n["baseline_label"]
    if H.sha256(base) != n["baseline_sha256"]:
        raise SystemExit(f"{base} is not n1 seed 1's pick (sha256 {H.sha256(base)})")
    if stage["warm_start"] != base:
        raise SystemExit("the warm start must be the baseline (n1 seed 1's pick)")
    th = C.threshold_of(cfg)
    ev = R.Evaluator(run_dir, config, workers, limit)
    r, bs = cfg["reward"], cfg["env"]["box_start"]
    log(f"n2 start: box {cfg['box']['mass']} kg, {cfg['env']['max_steps']} steps, reward {r['version']} + {r['w_overlap']} x overlap change, success rule "
        f"{r['success_rule']} at {r['success_overlap']}, controller {cfg['controller']}, obs.history_steps {cfg['obs']['history_steps']}, box_start "
        f"turn_frac {bs['turn_frac']} above {bs['turn_min_deg']} deg, warm start {base}, seeds {seeds}, {steps} duck steps, {workers} eval workers "
        f"(the memory guard may give fewer), {cfg['ppo']['n_envs']} training envs" + (" (DRY RUN)" if dry else ""))

    # (a) the baseline's evaluations: the n1 run's cache (same sets, box task and view; the task settings n2 changes are training-only)
    if not dry:
        copied = 0
        for key in ["check"] + R.TEST_ORDER:
            for m in R.MODES:
                src, dst = (rp(os.path.join(d_, "evals" if d_ == run_dir else "", f"{B}__{key}__{m}.json")) for d_ in (n["baseline_evals"], run_dir))
                if not os.path.exists(dst) and os.path.exists(src):
                    shutil.copyfile(src, dst)
                    copied += 1
        log(f"baseline {B}: {copied} cached evaluations copied from {n['baseline_evals']} (any missing one is run here)")
    P0 = base + TAG
    for m in R.MODES:
        ev(B, P0, "check", m)
    # (b) train
    seeds_res = {f"s{s}": train_seed(ev, config, run_dir, s, steps, early, gap, th, can_stop=not dry) for s in seeds}
    picks = {f"n2_{k}": r_["pick_path"] + TAG for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    pick_step = {f"n2_{k}": r_["pick"]["step"] for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    pols = {B: P0, **picks}
    names = {B: "n1 seed 1 (the warm start)", **{p: f"n2 seed {p[-1]} (pick, step {pick_step[p]})" for p in picks}}
    for p in picks:                                                     # (c) solo tests on the check set
        for m in ("A_idle", "B_idle"):
            ev(p, picks[p], "check", m)

    # (d) test sets
    keys = ["check"] + R.TEST_ORDER
    E_ = {key: {p: {m: ev(p, pols[p], key, m) for m in R.MODES} for p in pols} for key in keys}
    T = {key: turns_of(key) for key in keys}
    S = {key: {p: {m: R.summarize(e, th) for m, e in v.items()} for p, v in d.items()} for key, d in E_.items()}
    BT = {key: {p: by_turn(v["both"], T[key], th, long_deg) for p, v in d.items()} for key, d in E_.items()}
    long_name = f"turn above {long_deg:g} (both signs)"
    pair = {}
    if picks:
        for key in keys:
            pair[key] = paired_by_turn({p: E_[key][p]["both"] for p in pols}, tuple(picks), (B,), T[key], th, long_deg)

    # (e) decision rule on the check set
    dec = {"threshold": th, "long_turn_deg": long_deg, "solo_under": n["solo_under"]}
    if picks:
        c_long, c_all = pair["check"][long_name]["coop_new"], pair["check"]["all"]["coop_new"]
        solo = {p: {m: S["check"][p][m]["new"]["task"]["rate"] for m in ("A_idle", "B_idle")} for p in picks}
        dec.update(long_turns=c_long, overall=c_all, solo=solo,
                   cond1_long_turns_measurably_above_n1=bool(c_long["measurable"] and c_long["diff"] > 0),
                   cond2_overall_not_measurably_worse=bool(not (c_all["measurable"] and c_all["diff"] < 0)),
                   cond3_solo_under_10pct=bool(all(v < n["solo_under"] for d_ in solo.values() for v in d_.values())),
                   seeds_stopped_early=[k for k, r_ in seeds_res.items() if r_["early_stopped"]])
        dec["n2_works"] = bool(dec["cond1_long_turns_measurably_above_n1"] and dec["cond2_overall_not_measurably_worse"]
                               and dec["cond3_solo_under_10pct"] and len(picks) == len(seeds))
        log(f"DECISION (check set, n2 minus n1 seed 1): (1) cooperative success on turns above {long_deg:g} deg measurably higher: "
            f"{'YES' if dec['cond1_long_turns_measurably_above_n1'] else 'NO'} ({pp(c_long)}); (2) overall not measurably worse: "
            f"{'YES' if dec['cond2_overall_not_measurably_worse'] else 'NO'} ({pp(c_all)}); (3) every solo test under {100 * n['solo_under']:.0f}%: "
            f"{'YES' if dec['cond3_solo_under_10pct'] else 'NO'} ({', '.join(f'{p} A idle {100 * v['A_idle']:.1f}% B idle {100 * v['B_idle']:.1f}%' for p, v in solo.items())}). "
            f"n2 works: {'YES' if dec['n2_works'] else 'NO'}")

    # the control: n1 seed 1's own later checkpoints (trained on with uniform starts) on the check set, from the n1 cache
    control = {}
    if not dry:
        for st in N1_LATER:
            doc = H.read_json(os.path.join(n["baseline_evals"], f"s1@{st}__check__both.json"))
            if doc:
                control[str(st)] = by_turn(doc["episodes"], T["check"], th, long_deg)

    # (f) push log, (g) gifs
    gifs, best, plog = [], None, {}
    if picks:
        best = max(picks, key=lambda p: R.pick_key(seeds_res[p[3:]]["pick"]))
        if not dry:
            plog = push_logs(run_dir, config, results, best, seeds_res[best[3:]]["pick_path"], n)
        gifs = make_gifs(ev, run_dir, config, best, picks[best], th)
        os.makedirs(rp(gif_out), exist_ok=True)
        for g in gifs:
            shutil.copyfile(rp(os.path.join(run_dir, "gifs", g["file"])), rp(os.path.join(gif_out, g["file"])))

    doc = {"config": config, "dry_run": dry, "box_mass": cfg["box"]["mass"], "max_steps": cfg["env"]["max_steps"], "reward": r, "box_start": bs,
           "controller": cfg["controller"], "history_steps": cfg["obs"]["history_steps"], "steps": steps, "threshold": th,
           "baseline": {"path": base, "sha256": n["baseline_sha256"], "label": B, "evals": n["baseline_evals"]}, "versions": versions(),
           "seeds": seeds_res, "names": names, "policies": pols, "summary": S, "by_turn": BT, "paired": pair, "decision": dec,
           "n1_seed1_later_checkpoints_check": control, "best": best, "push_log": plog, "gifs": gifs, "sets": {k: v[0] for k, v in R.SETS.items()}}
    os.makedirs(rp(results), exist_ok=True)
    H.write_json(os.path.join(results, "results.json"), doc, indent=1)
    keep = ("id", "reason", "steps", "success_overlap", "success_centre", "success_overlap_step", "success_centre_step", "final_overlap",
            "final_yaw_deg", "contact_share_a", "push_share_a", "fell")
    H.write_json(os.path.join(results, "episodes.json"),
                 {key: {p: {m: [dict({f: e.get(f) for f in keep}, turn=round(T[key][e["k"]], 2)) for e in v] for m, v in d.items()} for p, d in dd.items()}
                  for key, dd in E_.items()}, separators=(",", ":"))

    v = doc["versions"]
    L = ["# n2 (more long turns in training): results", "",
         "Written by `scripts/rl/run_n2_turning.py`" + (" (DRY RUN: a few thousand training steps, a handful of starts per evaluation; the numbers mean nothing)" if dry else "")
         + f". Box {cfg['box']['mass']} kg, {cfg['env']['max_steps']}-step limit, reward {r['version']} + {r['w_overlap']} x the change in overlap, success under the "
           f"80% rule; each duck sees only itself, the box and the target ({cfg['obs']['history_steps']} stacked views). n2 is n1 seed 1 fine-tuned for {steps} duck steps "
           f"with {100 * bs['turn_frac']:.0f}% of training starts redrawn until the turn angle is above {bs['turn_min_deg']:g} degrees. Turn angle: the clockwise rotation that "
           "points the box's pushing face at the target. Deterministic, one episode per start. Cooperative = success under that rule and each duck at "
           f"least {round(100 * th)}% of the contact impulse; rates carry 95% Wilson intervals; paired differences are n2 (its seeds averaged per start) "
           "minus n1 seed 1 on the same starts, in percentage points, and are measurable only when the 95% interval excludes 0 and every seed is on the same side.",
         "", f"Machine: {v['machine']}, Python {v['python']}, MuJoCo {v['mujoco']}, stable-baselines3 {v['stable_baselines3']}, numpy {v['numpy']}, "
             f"onnxruntime {v['onnxruntime']}, torch {v['torch']}.", "",
         "## Training", "", "| seed | early check | pick (step) | check set at the pick: cooperative / task / mean overlap | wall time |", "|---|---|---|---|---|"]
    for k, r_ in seeds_res.items():
        ec = r_["early_check"]
        L.append(f"| {r_['seed']} | {ec['task_successes_new_rule']}/{ec['n']} task successes at {ec['step']} | "
                 + ("stopped early (0 task successes)" if r_["early_stopped"] else
                    f"{r_['pick']['step']} | {r_['pick']['coop_new']}/{r_['pick']['n']} / {r_['pick']['task_new']} / {r_['pick']['overlap_mean']:.3f} | "
                    f"{(r_['wall_s'] or 0) / 60:.0f} min") + " |")
    L += ["", "Check set, every kept checkpoint: cooperative successes of 200, then by turn angle (" + ", ".join(nm for nm, _ in BINS) + "):", ""]
    b0 = BT["check"][B]
    L.append(f"- n1 seed 1 (step 0 of n2): {b0['all']['coop_new']['k']} (" + ", ".join(f"{b0[nm]['coop_new']['k']}/{b0[nm]['n']}" for nm, _ in BINS) + ")")
    for k, r_ in seeds_res.items():
        if not r_["early_stopped"]:
            L.append(f"- seed {r_['seed']}: " + "; ".join(f"{c['step'] // 1000}k {c['coop_new']} (" + ", ".join(f"{a_}/{b_}" for a_, b_ in c["coop_new_by_turn"].values()) + ")"
                                                          for c in r_["curve"]))
    if control:
        L += ["", "Control, no oversampling: n1 seed 1's own later checkpoints (the same policy trained on with uniform starts) on the check set:", ""]
        L += [f"- step {st} ({(int(st) - 1201408) // 1000}k after the pick): {c['all']['coop_new']['k']} (" + ", ".join(f"{c[nm]['coop_new']['k']}/{c[nm]['n']}" for nm, _ in BINS) + ")"
              for st, c in control.items()]
    title = {"check": "Check set (heavy box, L2 start noise; used for picking and for the decision rule)",
             **{f"heavy_{k}": f"Test set: {k}, heavy box, 200 starts (`{R.SETS[f'heavy_{k}'][0]}`)" for k in R.KEYS}}
    cols = ["all"] + [nm for nm, _ in BINS] + [long_name]
    L += ["", "## Results", ""]
    for key in keys:
        L += [f"### {title[key]}", "", "Cooperative success, 80% rule (the headline), by turn angle:", "", "| policy | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
        L += [f"| {names[p]} | " + " | ".join(rate(BT[key][p][c]["coop_new"]) for c in cols) + " |" for p in pols]
        L += ["", "Cooperative success, centre rule, by turn angle:", "", "| policy | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
        L += [f"| {names[p]} | " + " | ".join(rate(BT[key][p][c]["coop_old"]) for c in cols) + " |" for p in pols]
        L += ["", "| policy | turn angle | n | task success (80% rule) | timeouts | falls | tip-overs | box lost | steps to success, mean (max) | mean final overlap |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for p in pols:
            for c in cols[:-1]:
                s = BT[key][p][c]
                L.append(f"| {names[p]} | {c} | {s['n']} | {s['task_new']['k']} | {s['timeouts']} | {s['falls']} | {s['tip_overs']} | {s['box_lost']} | "
                         + (f"{s['steps_mean']:.0f} ({s['steps_max']})" if s["steps_mean"] is not None else "none") + f" | {s['overlap_mean']:.3f} |" if s["n"] else
                         f"| {names[p]} | {c} | 0 | none | none | none | none | none | none | none |")
        L += ["", "Solo tests (one duck held still), task success under the 80% rule:", "", "| policy | duck B alone (A idle) | duck A alone (B idle) |", "|---|---|---|"]
        L += [f"| {names[p]} | {pc(S[key][p]['A_idle']['new']['task'])} | {pc(S[key][p]['B_idle']['new']['task'])} |" for p in pols]
        if picks:
            L += ["", f"Paired, n2 (the {len(picks)} seeds averaged per start) minus n1 seed 1, same starts:", ""]
            for c in cols:
                pr = pair[key][c]
                L.append(f"- {c}: " + ("too few starts" if pr is None else f"cooperative success (80% rule) {pp(pr['coop_new'])}. Centre rule {pp(pr['coop_old'])}."))
        L.append("")
    if picks:
        tot = {p: {c: [sum(BT[k][p][c]["coop_new"]["k"] for k in R.TEST_ORDER), sum(BT[k][p][c]["n"] for k in R.TEST_ORDER)] for c in cols} for p in pols}
        L += ["### The four test sets pooled (800 episodes; counts only, since the sets share box poses)", "", "| policy | " + " | ".join(cols) + " |",
              "|---|" + "---|" * len(cols)]
        L += [f"| {names[p]} | " + " | ".join(f"{a_}/{b_} ({100 * a_ / b_:.1f}%)" if b_ else "none" for a_, b_ in tot[p].values()) + " |" for p in pols]
        doc["pooled_tests"] = tot
        H.write_json(os.path.join(results, "results.json"), doc, indent=1)
        L += ["", "## Decision rule (check set, from PLAN.md)", "",
              f"- (1) Cooperative success on starts with a turn above {long_deg:g} degrees (both signs pooled) measurably above n1 seed 1's: "
              f"**{'yes' if dec['cond1_long_turns_measurably_above_n1'] else 'no'}** ({pp(dec['long_turns'])}).",
              f"- (2) Cooperative success over all starts not measurably worse: **{'yes' if dec['cond2_overall_not_measurably_worse'] else 'no'}** ({pp(dec['overall'])}).",
              f"- (3) Every pick's solo tests under {100 * n['solo_under']:.0f}% task success: **{'yes' if dec['cond3_solo_under_10pct'] else 'no'}** ("
              + "; ".join(f"{names[p]}: A idle {100 * v_['A_idle']:.1f}%, B idle {100 * v_['B_idle']:.1f}%" for p, v_ in dec["solo"].items()) + ").",
              f"- **n2 works: {'yes' if dec['n2_works'] else 'no'}.**" + (f" Seeds stopped early: {dec['seeds_stopped_early']}." if dec["seeds_stopped_early"] else ""), ""]
        if plog:
            L += ["## Push by position during turns (long-turn replays with the per-step push log)", "",
                  "The outer duck's share of the contact force in turning steps (50% = both push equally); the full tables are in "
                  f"`push_by_position_{B}.md` and `push_by_position_{best}.md`.", "", "| policy | episodes | all replayed | successes | failures |", "|---|---|---|---|---|"]
            for lab, g in plog.items():
                cell = lambda x: "none" if not x or not x.get("force") else f"{100 * x['force']['mean']:.1f}% ({100 * x['force']['lo']:.1f} to {100 * x['force']['hi']:.1f})"   # noqa: E731
                L.append(f"| {names[lab]} | {g['all replayed']['n']} | {cell(g['all replayed'])} | {cell(g['successes'])} | {cell(g['failures'])} |")
            L.append("")
        L += ["## Clips", ""]
        L += [f"- `{g['file']}`: {g['kind'].replace('_', ' ')}, start {g['id']}, turn {g['turn_deg']} degrees, ended {g['reason']} in {g['steps']} steps, "
              f"final overlap {g['final_overlap']:.2f}" for g in gifs]
    open(rp(os.path.join(results, "results.md")), "w").write("\n".join(L) + "\n")
    log(f"n2 done: results in {results}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
