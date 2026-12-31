#!/usr/bin/env python3
"""Stage 2, n1: a per-duck push policy that does not see its partner (experiments/stage2-nopartner/n1-distill/config.yaml, PLAN.md).

    caffeinate -is scripts/rl.sh scripts/rl/run_n1_nopartner.py > runs/n1.log 2>&1       # the whole run
    scripts/rl.sh scripts/rl/run_n1_nopartner.py --dry-run                              # tiny end-to-end test (runs/stage2-nopartner-n1-dry/)

Everything is evaluated in the n1 environment (h3's box task and start noise, obs.history_steps 4); each policy is tagged with what
it sees: the teacher `@partner@hist:1` (its own full view, no history), the students `@own` (no partner entries, 4 stacked views).
Stages, in order:
  a teacher    h3 seed 1 (the official push policy) on the heavy check set: both ducks, A idle, B idle
  b distill    scripts/rl/distill.py (distill.yaml): behaviour cloning from the teacher, then DAgger rounds; the distilled student (no PPO)
               on the check set, logged; 0 cooperative successes -> the run stops here to debug
  c train      per seed: stage.py from the distilled student to 400k duck steps, check-set eval (0 task successes under the 80% rule
               stops the seed), on to 2M, every kept checkpoint evaluated on the check set; the pick has the most cooperative successes
               (80% rule; ties: task successes, mean final overlap, earlier step)
  d solo       each pick on the check set with duck A idle and with duck B idle
  e test       the four 200-start heavy sets: the teacher, the distilled student and each pick (both ducks; A idle and B idle too for
               the teacher and the picks)
  f decision   check set: the student (3 seeds averaged per start) minus the teacher, cooperative success under the 80% rule, the 95%
               interval's lower end above -5 points, and every pick's two solo tests under 10% task success
  g gifs       the best pick on the L2 set: two cooperative successes, one failure, one solo test
Writes <results>/results.json, results.md, episodes.json. Restart-safe: every evaluation is cached in <run dir>/evals/, training
resumes from its last checkpoint. Deterministic evaluation, one episode per start, episode seed = the set's episode_seed0 + id.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import run_h1_heavy_finetune as H  # noqa: E402
import run_h3_overlap as R  # noqa: E402
from copush import angles  # noqa: E402
from copush import cooperation as C  # noqa: E402
from copush.experiments import load_stage, load_test_set  # noqa: E402

CONFIG = "experiments/stage2-nopartner/n1-distill/config.yaml"
E = "experiments/stage2-nopartner/n1-distill"
RUN = "runs/stage2-nopartner-n1"
TEACHER_TAG = "@partner@hist:1"                      # h3: its own full view, one step
STUDENT_TAG = "@own"                                 # n1: no partner entries, the env's stacked views
SIDES = (("turned < -15 deg", lambda d: d < -15), ("-15 to +15 deg", lambda d: -15 <= d <= 15), ("turned > +15 deg", lambda d: d > 15))

rp, log, pc, kn, pp = H.rp, R.log, H.pc, H.kn, R.pp


def sha256(path):
    return H.sha256(path)


# ── distillation ─────────────────────────────────────────────────────────────

def distill(run, distill_cfg, dry) -> dict:
    """Runs scripts/rl/distill.py once (its report is the cache) and returns the student's path and the report."""
    dc = yaml.safe_load(open(rp(distill_cfg)))
    report = rp(os.path.join(dc["results"], "distill.json"))
    student = os.path.join(dc["out"], "n1.zip")
    if not (os.path.exists(report) and os.path.exists(rp(student))):
        log(f"distilling {dc['teacher']} -> {student} ({dc['train_episodes']} teacher episodes, {dc['dagger_rounds']} DAgger rounds of "
            f"{dc['dagger_episodes']}, {dc['workers']} workers)" + (" (DRY RUN)" if dry else ""))
        with open(rp(os.path.join(run, "distill.log")), "a") as f:
            r = subprocess.run([sys.executable, "scripts/rl/distill.py", "--config", distill_cfg], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
        if r.returncode:
            raise SystemExit(f"distill.py failed (see {os.path.join(run, 'distill.log')})")
    doc = H.read_json(os.path.join(dc["results"], "distill.json"))
    v = doc["variants"]["n1"]
    log(f"distilled student: {v['obs_size']} inputs, " + ", ".join(
        f"round {r['round']} R2 vx {r['val']['vx']['r2']:.3f} vyaw {r['val']['vyaw']['r2']:.3f}" for r in v["rounds"]) + f", {doc['wall_s'] / 60:.1f} min")
    return {"student": student, "sha256": sha256(student), "report": doc}


# ── training ─────────────────────────────────────────────────────────────────

def train_seed(ev, config, run, seed, steps, early_at, gap, th, can_stop=True) -> dict:
    """As run_h3_overlap.train_seed, with the student's checkpoints evaluated on their own view (@own)."""
    out = os.path.join(run, f"s{seed}")
    done = H.read_json(os.path.join(out, "n1.json"))
    if done:
        return done
    res = {"seed": seed, "out": out, "early_stopped": False}
    if not any(s >= early_at for s in R.ckpt_steps(out)):
        log(f"seed {seed}: training to {early_at} duck steps")
        H.stage_py(config, seed, out, early_at)
    first = min(s for s in R.ckpt_steps(out) if s >= early_at)
    ck = lambda st: os.path.join(out, "checkpoints", f"ckpt_{st}.zip") + STUDENT_TAG       # noqa: E731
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
        curve = []
        for st in R.dedupe(R.ckpt_steps(out), gap):
            s = R.summarize(ev(f"s{seed}@{st}", ck(st), "check"), th)
            curve.append({"step": st, "coop_new": s["new"]["cooperative"]["contact"]["k"], "task_new": s["new"]["task"]["k"],
                          "coop_old": s["old"]["cooperative"]["contact"]["k"], "task_old": s["old"]["task"]["k"],
                          "overlap_mean": s["overlap"]["mean"], "n": s["n"], "falls": s["falls"]["k"],
                          "tip_overs": s["tip_overs"]["k"], "timeouts": s["timeouts"]["k"]})
        best = max(curve, key=R.pick_key)
        shutil.copyfile(rp(os.path.join(out, "checkpoints", f"ckpt_{best['step']}.zip")), rp(os.path.join(out, "best.zip")))
        res.update(curve=curve, pick=best, pick_path=os.path.join(out, "best.zip"), pick_sha256=sha256(os.path.join(out, "best.zip")),
                   wall_s=(H.read_json(os.path.join(out, "results.json"), {}) or {}).get("wall_s"))
        log(f"seed {seed}: pick step {best['step']} (cooperative {best['coop_new']}/{best['n']}, task {best['task_new']}, "
            f"mean final overlap {best['overlap_mean']:.3f})")
    H.write_json(os.path.join(out, "n1.json"), res, indent=1)
    return res


# ── clips ────────────────────────────────────────────────────────────────────

def make_gifs(ev, run, config, label, policy, th) -> list:
    done = H.read_json(os.path.join(run, "gifs", "gifs.json"))
    if done:
        return done
    key = "heavy_L2"
    eps = ev(label, policy, key)
    solo = ev(label, policy, key, "A_idle")
    good = sorted((e for e in eps if R.coop(e, "new", th)), key=lambda e: (-e["final_overlap"], e["k"]))
    bad = [e for e in eps if not e["success_overlap"]]
    plan = [(e, "both", "cooperative_success") for e in good[:2]] + [(e, "both", "failure") for e in bad[:1]]
    solo_pick = next((solo[e["k"]] for e in good), None) or (solo[0] if solo else None)
    if solo_pick is not None:
        plan.append((solo_pick, "A_idle", "solo_test_duck_a_idle"))
    out, gdir = [], rp(os.path.join(run, "gifs"))
    os.makedirs(gdir, exist_ok=True)
    text = {"cooperative_success": "n1 (no partner in view): both ducks push", "failure": "n1 (no partner in view): failure",
            "solo_test_duck_a_idle": "n1 solo test: duck A idle"}
    for e, mode, kind in plan:
        name = f"{kind}_start{e['id']:03d}"
        r = R.record(config, policy, key, e["k"], mode, text[kind], os.path.join(gdir, name))
        if (r["reason"], r["steps"]) != (e["reason"], e["steps"]):
            log(f"gif {name}: the replay ended {r['reason']} at {r['steps']}, the evaluation {e['reason']} at {e['steps']}")
        w = C.weaker_share(r["contact_share_a"])
        out.append({"file": name + ".gif", "kind": kind, "mode": mode, "id": e["id"], "reason": r["reason"], "steps": r["steps"],
                    "final_overlap": r["final_overlap"], "contact_share_a": r["contact_share_a"], "weaker_share": w})
        log(f"gif {name}: start {e['id']}, ended {r['reason']} in {r['steps']} steps, final overlap {r['final_overlap']:.3f}, "
            f"duck A contact share {r['contact_share_a']}, weaker duck {None if w is None else round(w, 3)}")
    H.write_json(os.path.join(run, "gifs", "gifs.json"), out, indent=1)
    return out


# ── report helpers ───────────────────────────────────────────────────────────

def by_turn_needed(key: str, eps: list, th: float) -> dict:
    """Cooperative and task success (80% rule) by turn needed (copush.angles): the four bins every breakdown uses."""
    doc = load_test_set(R.SETS[key][0])
    return angles.by_turn_needed(eps, doc["starts"], doc["target"],
                                 {"cooperative": lambda e: R.coop(e, "new", th), "task": lambda e: e["success_overlap"]})


def turn_table(title: str, rows: dict) -> list:
    L = [f"{title}: cooperative success / task success (80% rule) by turn needed (the clockwise rotation that points the pushing face at the target)", "",
         "| policy | " + " | ".join(angles.TURN_BIN_NAMES) + " |", "|---|" + "---|" * len(angles.TURN_BIN_NAMES)]
    for n, b in rows.items():
        L.append(f"| {n} | " + " | ".join(f"{c['cooperative']}/{c['n']} ({100 * c['cooperative'] / c['n']:.0f}%) / {c['task']}/{c['n']}" if c["n"] else "none"
                                          for c in b.values()) + " |")
    return L + [""]


def by_angle(key: str, eps: list, th: float) -> dict:
    """Cooperative and task success (80% rule) by the BOX START ANGLE (the set's dyaw, not turn needed): three sides. Kept for
    the tables n1's summary was written with; new breakdowns use by_turn_needed."""
    starts = load_test_set(R.SETS[key][0])["starts"]
    out = {}
    for name, test in SIDES:
        sel = [e for e in eps if test(starts[e["k"]]["dyaw"])]
        out[name] = {"n": len(sel), "cooperative": sum(R.coop(e, "new", th) for e in sel), "task": sum(e["success_overlap"] for e in sel)}
    return out


THIRDS = ("close", "middle", "far")


def by_angle_distance(key: str, eps: list, th: float) -> dict:
    """Cooperative success (80% rule) by target distance (the box centre's distance to the target centre at the start; close,
    middle and far thirds of the whole set's distances) within each box-angle bin."""
    doc = load_test_set(R.SETS[key][0])
    starts, tg = doc["starts"], doc["target"]
    dist = [math.hypot(s["x"] - tg["x"], s["y"] - tg["y"]) for s in starts]
    srt = sorted(dist)
    lo, hi = srt[len(srt) // 3], srt[2 * len(srt) // 3]
    third = lambda d: "close" if d < lo else ("middle" if d < hi else "far")     # noqa: E731
    out = {"cuts_m": [lo, hi], "bins": {}}
    for name, test in SIDES:
        out["bins"][name] = {}
        for t in THIRDS:
            sel = [e for e in eps if test(starts[e["k"]]["dyaw"]) and third(dist[e["k"]]) == t]
            out["bins"][name][t] = {"n": len(sel), "cooperative": sum(R.coop(e, "new", th) for e in sel)}
    return out


def angle_distance_table(policy_name: str, per_set: dict) -> list:
    """One table per policy: a row per test set and box-angle bin, a column per distance third."""
    L = [f"**{policy_name}**: cooperative success (80% rule) by target distance within each box-angle bin. Close, middle and far are "
         "the thirds of that set's box-centre-to-target distances (the cut-offs are in metres).", "",
         "| test set | box angle | close | middle | far |", "|---|---|---|---|---|"]
    for key, b in per_set.items():
        lo, hi = b["cuts_m"]
        for name, cells in b["bins"].items():
            L.append(f"| {key.replace('heavy_', '')} (< {lo:.2f} / >= {hi:.2f} m) | {name} | " + " | ".join(
                f"{c['cooperative']}/{c['n']} ({100 * c['cooperative'] / c['n']:.0f}%)" if c["n"] else "none" for c in cells.values()) + " |")
    return L + [""]


def angle_table(title: str, rows: dict) -> list:
    L = [f"{title}: cooperative success / task success (80% rule) by the box start angle (the start's dyaw; not turn needed)", "",
         "| policy | " + " | ".join(s for s, _ in SIDES) + " |", "|---|" + "---|" * len(SIDES)]
    for n, b in rows.items():
        L.append(f"| {n} | " + " | ".join(f"{c['cooperative']}/{c['n']} ({100 * c['cooperative'] / c['n']:.0f}%) / {c['task']}/{c['n']}" if c["n"] else "none"
                                          for c in b.values()) + " |")
    return L + [""]


# ── the run ──────────────────────────────────────────────────────────────────

def run(a) -> int:
    dry = a.dry_run
    stage, cfg0 = load_stage(CONFIG)
    n = stage["n1"]
    run_dir = RUN + ("-dry" if dry else "")
    results = os.path.join(run_dir, "results") if dry else os.path.join(E, "results")
    gif_out = os.path.join(run_dir, "gifs_out") if dry else os.path.join(E, "gifs")
    config, distill_cfg, workers, limit = CONFIG, n["distill"], a.workers, None
    steps, early, seeds, gap = stage["steps"], n["early_stop_at"], list(n["seeds"]), n["dedup_steps"]
    R.RUN_DIR = run_dir                                                 # progress.log goes to the run dir
    os.makedirs(rp(run_dir), exist_ok=True)
    if dry:                                                             # copies of both configs with tiny sizes
        dr = n["dry_run"]
        steps, early, seeds, limit, workers = dr["steps"], dr["early_stop_at"], list(dr["seeds"]), dr["starts"], 1
        d = yaml.safe_load(open(rp(CONFIG)))
        d.update(steps=steps, checkpoint_every=dr["checkpoint_every"], max_videos=0, warm_start=os.path.join(run_dir, "distill", "n1.zip"))
        d["overrides"].setdefault("ppo", {})["n_envs"] = dr["n_envs"]
        d["overrides"]["rl"] = {"eval_every": dr["checkpoint_every"]}
        config = os.path.join(run_dir, "config.yaml")
        yaml.safe_dump(d, open(rp(config), "w"))
        dd = yaml.safe_load(open(rp(n["distill"])))
        dd.update(dr["distill"], env_config=config, out=os.path.join(run_dir, "distill"), results=os.path.join(run_dir, "results", "distill"))
        distill_cfg = os.path.join(run_dir, "distill.yaml")
        yaml.safe_dump(dd, open(rp(distill_cfg), "w"))
    _, cfg = load_stage(config)
    teacher = n["teacher"]
    if sha256(teacher) != n["teacher_sha256"]:
        raise SystemExit(f"{teacher} is not h3 seed 1 (sha256 {sha256(teacher)})")
    th = C.threshold_of(cfg)
    ev = R.Evaluator(run_dir, config, workers, limit)
    r = cfg["reward"]
    log(f"n1 start: box {cfg['box']['mass']} kg, {cfg['env']['max_steps']} steps, reward {r['version']} + {r['w_overlap']} x overlap change, success rule "
        f"{r['success_rule']} at {r['success_overlap']}, controller {cfg['controller']}, obs.history_steps {cfg['obs']['history_steps']}, "
        f"seeds {seeds}, {steps} duck steps, {workers} eval workers, {cfg['ppo']['n_envs']} training envs" + (" (DRY RUN)" if dry else ""))

    # (a) the teacher in the student's environment
    T = teacher + TEACHER_TAG
    for m in R.MODES:
        ev("teacher", T, "check", m)
    # (b) distillation, and the distilled student on the check set
    ds = distill(run_dir, distill_cfg, dry)
    D = ds["student"] + STUDENT_TAG
    s_d = R.summarize(ev("distilled", D, "check"), th)
    log(f"distilled student (no PPO) on the check set: cooperative {s_d['new']['cooperative']['contact']['k']}/{s_d['n']}, task "
        f"{s_d['new']['task']['k']}, centre rule cooperative {s_d['old']['cooperative']['contact']['k']}, mean final overlap {s_d['overlap']['mean']:.3f}")
    if s_d["new"]["cooperative"]["contact"]["k"] == 0 and not dry:
        raise SystemExit("the distilled student has 0 cooperative successes on the check set: stopping before PPO to debug (see PLAN.md)")
    # (c) train
    seeds_res = {f"s{s}": train_seed(ev, config, run_dir, s, steps, early, gap, th, can_stop=not dry) for s in seeds}
    picks = {f"n1_{k}": r_["pick_path"] + STUDENT_TAG for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    pick_step = {f"n1_{k}": r_["pick"]["step"] for k, r_ in seeds_res.items() if not r_["early_stopped"]}
    pols = {"teacher": T, "distilled": D, **picks}
    names = {"teacher": "h3 seed 1 (teacher, sees its partner)", "distilled": "distilled student, no PPO (no partner in view)",
             **{p: f"n1 seed {p[-1]} (pick, step {pick_step[p]}; no partner in view)" for p in picks}}
    for p in picks:                                                     # (d) solo tests on the check set
        for m in ("A_idle", "B_idle"):
            ev(p, picks[p], "check", m)

    # (e) test sets
    def modes_of(p):
        return R.MODES if p == "teacher" or p in picks else ("both",)
    E_ = {}
    for key in ["check"] + R.TEST_ORDER:
        E_[key] = {p: {m: ev(p, pols[p], key, m) for m in modes_of(p)} for p in pols}
    S = {key: {p: {m: R.summarize(e, th) for m, e in v.items()} for p, v in d.items()} for key, d in E_.items()}
    A = {key: {p: by_angle(key, v["both"], th) for p, v in d.items()} for key, d in E_.items()}
    T = {key: {p: by_turn_needed(key, v["both"], th) for p, v in d.items()} for key, d in E_.items()}
    AD = {key: {p: by_angle_distance(key, E_[key][p]["both"], th) for p in ["teacher"] + list(picks)} for key in R.TEST_ORDER}
    pair = {}
    if picks:
        for key in E_:
            both = {p: E_[key][p]["both"] for p in pols}
            pair[key] = {"students_vs_teacher": R.paired_all(both, tuple(picks), ("teacher",), th),
                         "distilled_vs_teacher": R.paired_all(both, ("distilled",), ("teacher",), th),
                         "students_vs_distilled": R.paired_all(both, tuple(picks), ("distilled",), th)}

    # (f) decision rule on the check set
    dec = {"threshold": th, "within_points": n["pass_within_points"], "solo_under": n["solo_under"]}
    if picks:
        c = pair["check"]["students_vs_teacher"]["coop_new"]
        solo = {p: {m: S["check"][p][m]["new"]["task"]["rate"] for m in ("A_idle", "B_idle")} for p in picks}
        dec.update(cooperative_new=c, cond1_within_5_points=bool(c["ci"][0] > -n["pass_within_points"] / 100),
                   solo=solo, cond2_solo_under_10pct=bool(all(v < n["solo_under"] for d_ in solo.values() for v in d_.values())))
        dec["n1_passes"] = bool(dec["cond1_within_5_points"] and dec["cond2_solo_under_10pct"])
        log(f"DECISION (check set): (1) student minus teacher, cooperative success 80% rule, interval's lower end above -{n['pass_within_points']}: "
            f"{'YES' if dec['cond1_within_5_points'] else 'NO'} ({pp(c)}); (2) every solo test under {100 * n['solo_under']:.0f}%: "
            f"{'YES' if dec['cond2_solo_under_10pct'] else 'NO'} ({', '.join(f'{p} A idle {100 * v['A_idle']:.1f}% B idle {100 * v['B_idle']:.1f}%' for p, v in solo.items())}). "
            f"n1 passes: {'YES' if dec['n1_passes'] else 'NO'}")

    # (g) gifs
    gifs, best = [], None
    if picks:
        best = max(picks, key=lambda p: R.pick_key(seeds_res[p[3:]]["pick"]))
        gifs = make_gifs(ev, run_dir, config, best, picks[best], th)
        os.makedirs(rp(gif_out), exist_ok=True)
        for g in gifs:
            shutil.copyfile(rp(os.path.join(run_dir, "gifs", g["file"])), rp(os.path.join(gif_out, g["file"])))

    doc = {"config": config, "dry_run": dry, "box_mass": cfg["box"]["mass"], "max_steps": cfg["env"]["max_steps"], "reward": r,
           "controller": cfg["controller"], "history_steps": cfg["obs"]["history_steps"], "steps": steps, "threshold": th,
           "teacher": {"path": teacher, "sha256": n["teacher_sha256"], "tag": TEACHER_TAG},
           "distilled": {"path": ds["student"], "sha256": ds["sha256"], "tag": STUDENT_TAG, "rounds": ds["report"]["variants"]["n1"]["rounds"],
                         "obs_size": ds["report"]["variants"]["n1"]["obs_size"], "n_train_steps": ds["report"]["n_train_steps"]},
           "seeds": seeds_res, "names": names, "policies": pols, "summary": S, "by_angle": A, "by_turn_needed": T, "by_angle_distance": AD, "paired": pair, "decision": dec,
           "best": best, "gifs": gifs, "sets": {k: v[0] for k, v in R.SETS.items()}}
    os.makedirs(rp(results), exist_ok=True)
    H.write_json(os.path.join(results, "results.json"), doc, indent=1)
    keep = ("id", "reason", "steps", "success_overlap", "success_centre", "success_overlap_step", "success_centre_step", "final_overlap",
            "contact_share_a", "push_share_a", "fell")
    H.write_json(os.path.join(results, "episodes.json"),
                 {key: {p: {m: [{f: e.get(f) for f in keep} for e in v] for m, v in d.items()} for p, d in dd.items()} for key, dd in E_.items()},
                 separators=(",", ":"))

    L = ["# n1 (no partner in view): results", "",
         "Written by `scripts/rl/run_n1_nopartner.py`" + (" (DRY RUN: a few thousand training steps, a handful of starts per evaluation; the numbers mean nothing)" if dry else "")
         + f". Box {cfg['box']['mass']} kg, {cfg['env']['max_steps']}-step limit, reward {r['version']} + {r['w_overlap']} x the change in overlap, episodes end on the "
           f"{r['success_rule']} rule (overlap at least {r['success_overlap']}); the students see no partner entries and {cfg['obs']['history_steps']} stacked views, "
           "the teacher (h3 seed 1) its own full view. Deterministic, one episode per start. New rule = the 80% overlap rule (the headline); old rule = the box centre "
           f"inside (held 1 s at some point). Cooperative = that rule's success and each duck at least {round(100 * th)}% of the contact impulse; 95% Wilson "
           "intervals for rates, a normal 95% interval for mean overlap.", "",
         "## Distillation", "",
         f"Teacher `{teacher}` (sha256 {n['teacher_sha256'][:12]}), student `{ds['student']}` (sha256 {ds['sha256'][:12]}, {doc['distilled']['obs_size']} inputs), "
         f"{doc['distilled']['n_train_steps']} teacher steps, then DAgger: " + "; ".join(
             f"round {x['round']} {x['samples']} samples, R2 speed {x['val']['vx']['r2']:.3f}, turn {x['val']['vyaw']['r2']:.3f}" for x in doc["distilled"]["rounds"]) + ".",
         "", "## Training", "", "| seed | early check | pick (step) | check set at the pick: cooperative / task / mean overlap | wall time |", "|---|---|---|---|---|"]
    for k, r_ in seeds_res.items():
        ec = r_["early_check"]
        L.append(f"| {r_['seed']} | {ec['task_successes_new_rule']}/{ec['n']} task successes at {ec['step']} | "
                 + ("stopped early (0 task successes)" if r_["early_stopped"] else
                    f"{r_['pick']['step']} | {r_['pick']['coop_new']}/{r_['pick']['n']} / {r_['pick']['task_new']} / {r_['pick']['overlap_mean']:.3f} | "
                    f"{(r_['wall_s'] or 0) / 60:.0f} min") + " |")
    L += ["", "Check set, every kept checkpoint (cooperative / task / mean final overlap):", ""]
    for k, r_ in seeds_res.items():
        if not r_["early_stopped"]:
            L.append(f"- seed {r_['seed']}: " + ", ".join(f"{c['step'] // 1000}k {c['coop_new']}/{c['task_new']}/{c['overlap_mean']:.2f}" for c in r_["curve"]))
    title = {"check": "Check set (heavy box, L2 start noise; used for picking and for the decision rule)",
             **{f"heavy_{k}": f"Test set: {k}, heavy box, 200 starts (`{R.SETS[f'heavy_{k}'][0]}`)" for k in R.KEYS}}
    L += ["", "## Results", ""]
    for key in S:
        L += R.table(title[key], {names[p]: S[key][p]["both"] for p in pols},
                     {names[p]: {m: S[key][p][m] for m in ("A_idle", "B_idle") if m in S[key][p]} for p in pols})
        L += turn_table(title[key].split(" (")[0], {names[p]: T[key][p] for p in pols})
        L += angle_table(title[key].split(" (")[0], {names[p]: A[key][p] for p in pols})
        if picks:
            for ref, lab in (("students_vs_teacher", f"n1 (the {len(picks)} seeds averaged per start) minus the teacher"),
                             ("distilled_vs_teacher", "the distilled student (no PPO) minus the teacher"),
                             ("students_vs_distilled", f"n1 (the {len(picks)} seeds averaged per start) minus the distilled student")):
                pr = pair[key][ref]
                L += [f"{lab}, same starts, percentage points unless stated: cooperative success new rule {pp(pr['coop_new'])}. Cooperative success old rule "
                      f"{pp(pr['coop_old'])}. Task success new rule {pp(pr['task_new'])}. Task success old rule {pp(pr['task_old'])}. Final overlap "
                      f"(fraction of the box, x100) {pp(pr['overlap'])}.", ""]
    L += ["## Cooperative success by target distance and box angle (test sets)", ""]
    for p in ["teacher"] + list(picks):
        L += angle_distance_table(names[p], {key: AD[key][p] for key in R.TEST_ORDER})
    if picks:
        L += ["## Decision rule (check set, from PLAN.md)", "",
              f"- (1) n1 minus the teacher, cooperative success under the 80% rule, the 95% interval's lower end above -{n['pass_within_points']} points: "
              f"**{'yes' if dec['cond1_within_5_points'] else 'no'}** ({pp(dec['cooperative_new'])}).",
              f"- (2) Every pick's solo tests under {100 * n['solo_under']:.0f}% task success: **{'yes' if dec['cond2_solo_under_10pct'] else 'no'}** ("
              + "; ".join(f"{names[p]}: A idle {100 * v['A_idle']:.1f}%, B idle {100 * v['B_idle']:.1f}%" for p, v in dec["solo"].items()) + ").",
              f"- **n1 passes: {'yes' if dec['n1_passes'] else 'no'}.**", "", "## Clips", ""]
        L += [f"- `{g['file']}`: {g['kind'].replace('_', ' ')}, start {g['id']}, ended {g['reason']} in {g['steps']} steps, final overlap {g['final_overlap']:.2f}, "
              f"weaker duck's share {g['weaker_share']}" for g in gifs]
    open(rp(os.path.join(results, "results.md")), "w").write("\n".join(L) + "\n")
    log(f"n1 done: results in {results}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
