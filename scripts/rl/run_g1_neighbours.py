#!/usr/bin/env python3
"""Stage 3, g1 (exploratory): 3 ducks with neighbour information. One short training run and its evaluations.

    scripts/rl.sh scripts/rl/run_g1_neighbours.py sets                      # the 1 and 2 duck check sets for the 14 cm box
    scripts/rl.sh scripts/rl/run_g1_neighbours.py start                     # the warm-started policy and its exactness check
    scripts/rl.sh scripts/rl/run_g1_neighbours.py train --seed 1 --workers 14   # legs to 1M duck steps, evaluated at N = 3, 2, 1
    scripts/rl.sh scripts/rl/run_g1_neighbours.py baselines --workers 14    # n1 seed 1 and both l1 seeds at 1M on the same sets
    scripts/rl.sh scripts/rl/run_g1_neighbours.py report                    # results/*.md, *.json and the figures

The plan and the rule: experiments/stage3-scaling/decentralized/g1-neighbours/PLAN.md (part 2). The observation and the policy:
copush/neighbours.py. Training goes through scripts/rl/stage.py exactly as l1 did (the same PPO settings, 8 training simulators,
the same reward), with the config beside the plan; this file only orders the legs and the evaluations.
--dry runs everything tiny into runs/stage3-scaling/dryrun/g1 (1 training simulator, 2 legs of 768 duck steps, 2 starts per set).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

E = "experiments/stage3-scaling/decentralized/g1-neighbours"
RUN = "runs/stage3-scaling/g1"
CONFIG = f"{E}/config.yaml"
N1 = "runs/stage2-nopartner-n1/s1/best.zip"
L1 = {1: "runs/stage3-scaling/l1-a/s1/checkpoints/ckpt_995328.zip", 2: "runs/stage3-scaling/l1-a/s2/checkpoints/ckpt_995328.zip"}
TASKS = {   # N: (config, check set, step limit)
    1: ("experiments/stage3-scaling/configs/variants/n1-a.yaml", "experiments/test_sets/variants/stage3_n1a_checks.json", 115),
    2: ("experiments/stage3-scaling/configs/variants/n2-a.yaml", "experiments/test_sets/variants/stage3_n2a_checks.json", 130),
    3: ("experiments/stage3-scaling/configs/variants/n3-a.yaml", "experiments/test_sets/variants/stage3_n3a_checks.json", 444),
}
SOURCE_SETS = {1: "experiments/test_sets/stage3_n1_checks.json", 2: "experiments/test_sets/stage3_n2_checks.json"}
SEEDS = (1, 2)
LEGS = (98304, 196608, 399360, 595968, 798720, 995328)       # duck steps; multiples of one update (8 x 256 x 3 = 6144), as l1
TIMING_LEG = 98304                                            # trained and timed, not evaluated (the plan's first 100k)
FINAL = 995328                                                # the plan's 1M
OWN_DIM = 60
_W = {}


def rp(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def read_json(p, default=None):
    try:
        return json.load(open(rp(p)))
    except (OSError, ValueError):
        return default


def write_json(p, doc, indent=1):
    os.makedirs(os.path.dirname(rp(p)), exist_ok=True)
    tmp = rp(p) + ".tmp"
    json.dump(doc, open(tmp, "w"), indent=indent)
    os.replace(tmp, rp(p))


def sha256(p):
    h = hashlib.sha256()
    with open(rp(p), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def log(msg, run=RUN):
    line = time.strftime("%Y-%m-%d %H:%M:%S  ") + msg
    print(line, flush=True)
    os.makedirs(rp(run), exist_ok=True)
    with open(rp(os.path.join(run, "g1.log")), "a") as f:
        f.write(line + "\n")


def machine():
    import platform
    return " ".join((platform.system(), platform.release(), platform.machine()))


# ── the 1 and 2 duck check sets for the 14 cm box ────────────────────────────────────────────────────────────────────

def cmd_sets(a):
    from copush.experiments import load_stage
    for n, src in SOURCE_SETS.items():
        config, out, limit = TASKS[n]
        _, cfg = load_stage(config)
        doc = read_json(src)
        new = copy.deepcopy(doc)
        new.update(stage=f"stage3-n{n}a-checks", created=time.strftime("%Y-%m-%d"), config=config,
                   box={"size": list(cfg["box"]["size"]), "mass": cfg["box"]["mass"]}, contact_setback=cfg["env"]["contact_setback"],
                   max_steps=cfg["env"]["max_steps"], variant="a",
                   variant_note=f"the {n}-duck check poses of {src} on the 14 cm deep box (g1, evaluation only): the same starts, "
                                "not filtered or touch-checked again for this box; the filter block below is the source set's")
        assert new["starts"] == doc["starts"] and cfg["env"]["n_ducks"] == n == doc["n_ducks"] and cfg["env"]["max_steps"] == limit
        assert list(cfg["target"]["size"]) == list(doc["target"]["size"])
        write_json(out, new)
        print(f"wrote {out}: {len(new['starts'])} starts, box {new['box']}, setback {new['contact_setback']}, {new['max_steps']} steps")


# ── evaluations: per-step replays of a check set (the tracer of scripts/rl/l1_falls.py) ─────────────────────────────

def _winit(spec):
    import torch
    torch.set_num_threads(1)
    os.chdir(ROOT)
    _W.clear()
    _W.update(spec=spec, env=None)


def eval_cfg(n, neighbours):
    import scaling_setup as S
    import tip_eval as T
    config, _, limit = TASKS[n]
    cfg = T.load_cfg(config, noise=S.CLEAN_NOISE, max_steps=limit, history=4)
    cfg["env"]["push_log"] = True                            # read-only sums of each duck's force on the box
    cfg["obs"]["neighbours"] = dict(cfg["obs"].get("neighbours") or {}, enabled=bool(neighbours))
    return cfg


def _wep(k):
    import l1_falls as L
    spec = _W["spec"]
    if _W["env"] is None:
        from stable_baselines3 import PPO
        from copush.decentral import decentral_action
        from copush.env import CoPushEnv
        env = _W["env"] = CoPushEnv(eval_cfg(spec["n"], spec["neighbours"]), split="eval")
        model = PPO.load(rp(spec["policy"]), device="cpu")
        _W["act"] = lambda obs: decentral_action(model, env.state, False)
        _W["doc"] = read_json(TASKS[spec["n"]][1])
    return L.trace_episode(_W["env"], _W["act"], _W["doc"], k)


def uses_neighbours(policy):
    from stable_baselines3 import PPO
    dim = int(PPO.load(rp(policy), device="cpu").observation_space.shape[0])
    if dim not in (OWN_DIM, OWN_DIM + 16):
        raise SystemExit(f"{policy} takes {dim} inputs; expected {OWN_DIM} (no neighbours) or {OWN_DIM + 16}")
    return dim != OWN_DIM


def evaluate(run, label, policy, n, workers, starts=None):
    """The policy on the N-duck check set (clean starts, every duck active, up to the step limit). Cached by file."""
    import multiprocessing as mp
    out = os.path.join(run, "evals", f"{label}_n{n}.json")
    config, sset, limit = TASKS[n]
    ks = list(range(len(read_json(sset)["starts"])))[:starts]
    done = read_json(out)
    if done:
        if done["policy_sha256"] != sha256(policy) or [e["k"] for e in done["episodes"]] != ks:
            raise SystemExit(f"{out} was made with another policy file or other starts; move it away to rerun it")
        return done
    nb = uses_neighbours(policy)
    cfg = eval_cfg(n, nb)
    t0 = time.time()
    with mp.get_context("spawn").Pool(workers, initializer=_winit, initargs=({"n": n, "policy": policy, "neighbours": nb},)) as pool:
        eps = list(pool.imap(_wep, ks))
    doc = {"label": label, "policy": policy, "policy_sha256": sha256(policy), "neighbours": nb, "n_ducks": n, "config": config, "set": sset,
           "limit": limit, "max_steps": limit, "box_size": cfg["box"]["size"], "box_mass": cfg["box"]["mass"],
           "contact_setback": cfg["env"]["contact_setback"], "noise": "clean", "machine": machine(), "workers": workers,
           "seconds": round(time.time() - t0, 1), "episodes": eps}
    write_json(out, doc, indent=None)
    s = summary(doc)
    log(f"eval {label} at N = {n}: cooperative {s['coop']}/{s['n']}, task {s['task']}, falls {s['falls']}, timeouts {s['timeouts']}, "
        f"team stalls {s['stalls']} ({doc['seconds']:.0f} s, {workers} workers)", run)
    return doc


BINS = (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15), ("+15 to +45", lambda t: 15 < t <= 45),
        ("above +45", lambda t: t > 45))
HEADLINE = "up to +45"                                        # straight pushes and moderate turns, pooled: the plan's headline group


def _counts(E, lim):
    import l1_falls_report as R
    return dict(n=len(E), coop=sum(e["cooperative"] and e["steps"] <= lim for e in E),
                task=sum(e["reason"] == "success" and e["steps"] <= lim for e in E),
                falls=sum(e["reason"] == "fall" and e["steps"] <= lim for e in E),
                timeouts=sum(e["reason"] == "timeout" for e in E),
                stalls=sum(e["reason"] == "timeout" and R.stall_step(e, lim) is not None for e in E),
                other=sum(e["reason"] not in ("success", "fall", "timeout") for e in E))


def summary(doc):
    """The numbers of one evaluation: endings overall, per turn-needed bin and for the headline group; touching; neighbour
    distance; push share by place on turns."""
    import l1_falls_report as R
    E, lim = doc["episodes"], doc["limit"]
    s = _counts(E, lim)
    s["bins"] = {name: _counts([e for e in E if test(e["turn"])], lim) for name, test in BINS}
    s["bins"][HEADLINE] = _counts([e for e in E if e["turn"] <= 45], lim)
    rows = [r for e in E for r in e["trace"]]
    srows = [r for e in E if e["reason"] == "success" for r in e["trace"]]
    s["touch_all"] = (sum(bool(r[R.PAIRS]) for r in rows) / len(rows)) if rows and doc["n_ducks"] > 1 else None
    s["touch_success"] = (sum(bool(r[R.PAIRS]) for r in srows) / len(srows)) if srows and doc["n_ducks"] > 1 else None
    s["gap_all"] = R.med([g for r in rows for g in r[R.GAPS]])
    s["gap_success"] = R.med([g for r in srows for g in r[R.GAPS]])
    share = {}
    if doc["n_ducks"] > 1:                                    # each duck's share of the team's push (force summed over steps), on turns
        for e in E:
            if abs(e["turn"]) <= 15:
                continue
            tot = [sum(max(r[R.DUCKS][j][R.FORCE], 0.0) for r in e["trace"]) for j in range(doc["n_ducks"])]
            if sum(tot) <= 0:
                continue
            for role, v in zip(R.roles(e), tot):
                share.setdefault(role, []).append(v / sum(tot))
    s["push_share_on_turns"] = {k: R.med(v) for k, v in share.items()}
    s["fall_ids"] = sorted(e["id"] for e in E if e["reason"] == "fall")
    s["coop_ids"] = sorted(e["id"] for e in E if e["cooperative"])
    s["stall_ids"] = sorted(e["id"] for e in E if e["reason"] == "timeout" and R.stall_step(e, lim) is not None)
    return s


# ── the warm start ───────────────────────────────────────────────────────────────────────────────────────────────────

def cmd_start(a):
    import numpy as np
    from stable_baselines3 import PPO
    from copush import neighbours as NB
    from copush.decentral import pair_obs
    from copush.env import CoPushEnv
    import torch
    torch.set_num_threads(1)                                  # a tiny network: more threads only slow it down (badly on a shared pod)
    run, results = a.run, a.results
    start = os.path.join(run, "start.zip")
    os.makedirs(rp(run), exist_ok=True)
    if not os.path.exists(rp(start)):
        info = NB.warm_start(rp(N1), rp(start))
        write_json(os.path.join(run, "start.json"), dict(info, sha256=sha256(start), source_sha256=sha256(N1)))
    info = read_json(os.path.join(run, "start.json"))
    old, new = PPO.load(rp(N1), device="cpu"), PPO.load(rp(start), device="cpu")
    checks = []
    for n, count in ((3, 20), (2, 10), (1, 10)):
        count = min(count, a.starts or count)
        env, doc = CoPushEnv(eval_cfg(n, True), split="eval"), read_json(TASKS[n][1])
        steps = same = 0
        worst, endings = 0.0, []
        try:
            for k in range(count):
                s = doc["starts"][k]
                env.reset(seed=doc["episode_seed0"] + s["id"], options={"box": s})
                while True:
                    obs = pair_obs(env.state, False)
                    act_new = new.predict(obs, deterministic=True)[0]
                    act_old = old.predict(obs[:, :OWN_DIM], deterministic=True)[0]
                    steps += 1
                    same += int(np.array_equal(act_new, act_old))
                    worst = max(worst, float(np.abs(act_new - act_old).max()))
                    _, _, te, tc, info_ = env.step(np.clip(act_new, -1.0, 1.0).reshape(-1))
                    if te or tc:
                        endings.append(info_["episode_stats"]["reason"])
                        break
                print(f"  N = {n} start {k}: {endings[-1]}, {steps} steps so far", flush=True)
        finally:
            env.close()
        checks.append({"n_ducks": n, "episodes": count, "steps": steps, "steps_with_identical_actions": same, "largest_difference": worst,
                       "endings": {r: endings.count(r) for r in sorted(set(endings))}})
        print(f"N = {n}: {count} episodes, {steps} steps, identical actions on {same}, largest difference {worst}", flush=True)
    ok = all(c["steps"] == c["steps_with_identical_actions"] for c in checks)
    write_json(os.path.join(results, "warm_start_check.json"),
               {"start": start, "start_sha256": info["sha256"], "source": N1, "source_sha256": info["source_sha256"],
                "new_parameters": info["new_parameters"], "new": info["new"], "zeroed": info["zeroed"], "obs_dim": info["obs_dim"],
                "what": "the new policy acts in the episode (neighbour information on, with its noise and delay); at every step the old "
                        "policy is given the first 60 inputs of the same observation and the two actions are compared bit for bit",
                "machine": machine(), "checks": checks, "identical": ok})
    print("warm start reproduces n1 exactly" if ok else "WARM START DIFFERS FROM n1", flush=True)
    return 0 if ok else 1


# ── training ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def ckpt(run, seed, step):
    return os.path.join(run, f"s{seed}", "checkpoints", f"ckpt_{step}.zip")


def cmd_train(a):
    run, seed, legs = a.run, a.seed, a.legs
    out = os.path.join(run, f"s{seed}")
    prog_path = os.path.join(out, "g1.json")
    prog = read_json(prog_path) or {"seed": seed, "legs": [], "curve": []}
    if sha256(os.path.join(run, "start.zip")) != (read_json(os.path.join(run, "start.json")) or {}).get("sha256"):
        raise SystemExit("start.zip is not the file start.json describes; run `start` again into an empty run folder")
    for i, step in enumerate(legs):
        state = read_json(os.path.join(out, "state.json")) or {}
        if not (os.path.exists(rp(ckpt(run, seed, step))) and state.get("step", 0) >= step):
            log(f"seed {seed}: training to {step:,} duck steps ({step // 3:,} simulator steps)", run)
            os.makedirs(rp(out), exist_ok=True)
            t0 = time.time()
            with open(rp(os.path.join(out, "train.log")), "a") as f:
                r = subprocess.run([sys.executable, "scripts/rl/stage.py", "--config", a.config, "--seed", str(seed), "--out", out,
                                    "--steps", str(step)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
            if r.returncode:
                raise SystemExit(f"stage.py failed for seed {seed} (see {out}/train.log)")
            state = read_json(os.path.join(out, "state.json")) or {}
            if state.get("step") != step or not os.path.exists(rp(ckpt(run, seed, step))):
                raise SystemExit(f"seed {seed}: expected a checkpoint at {step}, state.json says {state.get('step')}")
            prog["legs"].append({"step": step, "sim_steps": step // 3, "train_wall_s": state.get("wall_s"), "process_s": round(time.time() - t0, 1),
                                 "sha256": sha256(ckpt(run, seed, step))})
            write_json(prog_path, prog)
        if i == 0:                                            # the timing leg: projected finish and cost, both seeds
            w = (read_json(os.path.join(out, "state.json")) or {}).get("wall_s") or prog["legs"][0]["train_wall_s"]
            per_step = w / step
            train_h = per_step * legs[-1] * len(SEEDS) / 3600.0
            proj = {"duck_steps": step, "train_wall_s": w, "duck_steps_per_s": step / w, "sim_steps_per_s": step / w / 3,
                    "projected_training_hours_both_seeds": train_h, "price_per_hour": a.price,
                    "projected_training_cost_both_seeds": train_h * a.price,
                    "note": "training only; the evaluations (10 checkpoints and 3 earlier policies, at N = 1, 2 and 3) come on top"}
            prog["timing"] = proj
            write_json(prog_path, prog)
            log(f"seed {seed} timing: {step:,} duck steps in {w / 60:.1f} min ({step / w:.0f} duck steps/s = {step / w / 3:.0f} simulator "
                f"steps/s); projected training for both seeds {train_h:.2f} h = ${train_h * a.price:.2f} at ${a.price:.2f}/h, evaluations on top", run)
            if train_h > a.max_hours:
                log(f"STOP: the projection is above {a.max_hours:g} hours; nothing more was trained", run)
                return 4
            continue
        if any(c["step"] == step for c in prog["curve"]):
            continue
        row = {"step": step, "sim_steps": step // 3}
        for n in (3, 2, 1):
            doc = evaluate(run, f"s{seed}_{step}", ckpt(run, seed, step), n, a.workers, a.starts)
            s = summary(doc)
            row[f"n{n}"] = {k: s[k] for k in ("n", "coop", "task", "falls", "timeouts", "stalls")} | {"headline": s["bins"][HEADLINE], "eval_s": doc["seconds"]}
        prog["curve"].append(row)
        write_json(prog_path, prog)
    prog["done"] = True
    write_json(prog_path, prog)
    log(f"seed {seed} done: {legs[-1]:,} duck steps", run)
    return 0


def cmd_baselines(a):
    for label, policy in (("n1s1", N1), ("l1s1_1M", L1[1]), ("l1s2_1M", L1[2]), ("start", os.path.join(a.run, "start.zip"))):
        for n in ((3, 2, 1) if label != "start" else (3,)):
            evaluate(a.run, label, policy, n, a.workers, a.starts)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sets", "start", "train", "baselines", "report", "clips"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--price", type=float, default=0.0, help="the pod's price per hour, for the projection")
    ap.add_argument("--max-hours", type=float, default=6.0, help="stop if the projected training for both seeds is above this")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.chdir(ROOT)
    a.run, a.results, a.config, a.legs, a.starts = RUN, f"{E}/results", CONFIG, LEGS, None
    if a.dry:
        import yaml
        a.run = "runs/stage3-scaling/dryrun/g1"
        a.results, a.legs, a.starts = os.path.join(a.run, "results"), (768, 1536), 2
        d = yaml.safe_load(open(rp(CONFIG)))
        d["overrides"]["ppo"] = {"n_envs": 1}
        d["warm_start"] = os.path.join(a.run, "start.zip")
        a.config = os.path.join(a.run, "config.yaml")
        os.makedirs(rp(a.run), exist_ok=True)
        yaml.safe_dump(d, open(rp(a.config), "w"), sort_keys=False)
    if a.cmd in ("report", "clips"):
        import g1_report
        return getattr(g1_report, a.cmd)(a)
    return {"sets": cmd_sets, "start": cmd_start, "train": cmd_train, "baselines": cmd_baselines}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
