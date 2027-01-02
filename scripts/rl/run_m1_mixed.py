"""Stage 3, m1 (exploratory): the l1 training run with half of the training simulators at 2 ducks.

    scripts/rl.sh scripts/rl/run_m1_mixed.py baselines --workers W          # n1 seed 1 and both l1 seeds at 3, 2, 1 ducks
    scripts/rl.sh scripts/rl/run_m1_mixed.py train --seed S --workers W --price P
    scripts/rl.sh scripts/rl/run_m1_mixed.py report                         # tables, the rule, figures
    ... --dry                                                               # a tiny version of everything, on this machine

Plan and rule: experiments/stage3-scaling/decentralized/m1-mixed/PLAN.md. Training goes through scripts/rl/stage.py with
rl.mixed_teams (copush.decentral.MixedDuckVecEnv); the evaluations are g1's (scripts/rl/run_g1_neighbours.py evaluate: 200
clean check starts per team size on the 14 cm deep box), written under this run's own folder.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import run_g1_neighbours as G  # noqa: E402

E = "experiments/stage3-scaling/decentralized/m1-mixed"
RUN = "runs/stage3-scaling/m1"
CONFIG = f"{E}/config.yaml"
SEEDS = (1, 2)
UPDATE = 5120                                                 # duck steps per update: 256 x (4 x 3 + 4 x 2)
LEGS = (102400, 199680, 399360, 599040, 798720, 998400)       # duck steps; the first is the timing leg
FINAL = 998400
SIM_PER_UPDATE = 2048                                         # simulator steps per update: 256 x 8
BASELINES = (("n1s1", G.N1), ("l1s1_1M", G.L1[1]), ("l1s2_1M", G.L1[2]))


def sim_steps(duck_steps, update=UPDATE, sim=SIM_PER_UPDATE):
    return duck_steps // update * sim


def cmd_baselines(a):
    for label, policy in BASELINES:
        for n in (3, 2, 1):
            G.evaluate(a.run, label, policy, n, a.workers, a.starts)
    return 0


def cmd_train(a):
    run, seed, legs = a.run, a.seed, a.legs
    out = os.path.join(run, f"s{seed}")
    prog_path = os.path.join(out, "m1.json")
    prog = G.read_json(prog_path) or {"seed": seed, "legs": [], "curve": []}
    for i, step in enumerate(legs):
        state = G.read_json(os.path.join(out, "state.json")) or {}
        if not (os.path.exists(G.rp(G.ckpt(run, seed, step))) and state.get("step", 0) >= step):
            G.log(f"seed {seed}: training to {step:,} duck steps ({sim_steps(step, a.update, a.sim):,} simulator steps)", run)
            os.makedirs(G.rp(out), exist_ok=True)
            t0 = time.time()
            with open(G.rp(os.path.join(out, "train.log")), "a") as f:
                r = subprocess.run([sys.executable, "scripts/rl/stage.py", "--config", a.config, "--seed", str(seed), "--out", out,
                                    "--steps", str(step)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
            if r.returncode:
                raise SystemExit(f"stage.py failed for seed {seed} (see {out}/train.log)")
            state = G.read_json(os.path.join(out, "state.json")) or {}
            if state.get("step") != step or not os.path.exists(G.rp(G.ckpt(run, seed, step))):
                raise SystemExit(f"seed {seed}: expected a checkpoint at {step}, state.json says {state.get('step')}")
            prog["legs"].append({"step": step, "sim_steps": sim_steps(step, a.update, a.sim), "train_wall_s": state.get("wall_s"),
                                 "process_s": round(time.time() - t0, 1), "sha256": G.sha256(G.ckpt(run, seed, step))})
            G.write_json(prog_path, prog)
        if i == 0:                                            # the timing leg
            w = (G.read_json(os.path.join(out, "state.json")) or {}).get("wall_s") or prog["legs"][0]["train_wall_s"]
            train_h = w / step * legs[-1] * len(SEEDS) / 3600.0
            prog["timing"] = {"duck_steps": step, "train_wall_s": w, "duck_steps_per_s": step / w,
                              "sim_steps_per_s": sim_steps(step, a.update, a.sim) / w, "projected_training_hours_both_seeds": train_h,
                              "price_per_hour": a.price, "projected_training_cost_both_seeds": train_h * a.price,
                              "note": "training only; the evaluations (10 checkpoints and 3 earlier policies, at 1, 2 and 3 ducks) come on top"}
            G.write_json(prog_path, prog)
            G.log(f"seed {seed} timing: {step:,} duck steps in {w / 60:.1f} min ({step / w:.0f} duck steps/s = "
                  f"{sim_steps(step, a.update, a.sim) / w:.0f} simulator steps/s); projected training for both seeds {train_h:.2f} h = "
                  f"${train_h * a.price:.2f} at ${a.price:.2f}/h, evaluations on top", run)
            if train_h > a.max_hours:
                G.log(f"STOP: the projection is above {a.max_hours:g} hours; nothing more was trained", run)
                return 4
            continue
        if any(c["step"] == step for c in prog["curve"]):
            continue
        row = {"step": step, "sim_steps": sim_steps(step, a.update, a.sim)}
        for n in (3, 2, 1):
            doc = G.evaluate(run, f"s{seed}_{step}", G.ckpt(run, seed, step), n, a.workers, a.starts)
            s = G.summary(doc)
            row[f"n{n}"] = {k: s[k] for k in ("n", "coop", "task", "falls", "timeouts", "stalls")} | {"headline": s["bins"][G.HEADLINE], "eval_s": doc["seconds"]}
        prog["curve"].append(row)
        G.write_json(prog_path, prog)
    prog["done"] = True
    G.write_json(prog_path, prog)
    G.log(f"seed {seed} done: {legs[-1]:,} duck steps", run)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "baselines", "report"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--price", type=float, default=0.0, help="the pod's price per hour, for the projection")
    ap.add_argument("--max-hours", type=float, default=4.0, help="stop if the projected training for both seeds is above this")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.chdir(ROOT)
    a.run, a.results, a.config, a.legs, a.starts, a.update, a.sim, a.final = RUN, f"{E}/results", CONFIG, LEGS, None, UPDATE, SIM_PER_UPDATE, FINAL
    if a.dry:                                                 # 1 simulator of each size, 64-step rollouts... the config's PPO stays
        import yaml
        a.run = "runs/stage3-scaling/dryrun/m1"
        a.results, a.starts = os.path.join(a.run, "results"), 2
        d = yaml.safe_load(open(G.rp(CONFIG)))
        for g in d["overrides"]["rl"]["mixed_teams"]:
            g["n_envs"] = 1
        a.update, a.sim = 256 * 5, 256 * 2
        a.legs, a.final = (a.update, 2 * a.update), 2 * a.update
        a.config = os.path.join(a.run, "config.yaml")
        os.makedirs(G.rp(a.run), exist_ok=True)
        yaml.safe_dump(d, open(G.rp(a.config), "w"), sort_keys=False)
    if a.cmd == "report":
        import m1_report
        return m1_report.report(a)
    return {"train": cmd_train, "baselines": cmd_baselines}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
