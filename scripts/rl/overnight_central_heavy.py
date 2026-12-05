#!/usr/bin/env python3
"""Central heavy-box adaptation, two matching seeds. --dry-run rehearses under runs/ only.

Use a dedicated process group with the repository memory watchdog; see steering README.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from multiprocessing import get_context

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/rl")]
from copush import cooperation as C
from copush.experiments import load_stage, copy_box_task
from ci_report import mean_ci

CONFIG = "experiments/steering/heavy-box/config.yaml"
REFS = {s: f"runs/steering/stand-still-s{s}/model.zip" for s in (1, 2)}
SETS = {
    "heavy_clean": ("experiments/test_sets/stage1_heavy_clean_200.json", CONFIG),
    "heavy_noisy": ("experiments/test_sets/stage1_heavy_noisy_200.json", "experiments/d2-steering/noisy-sets/config.yaml"),
    "light_clean": ("experiments/test_sets/stage1_large.json", "experiments/steering/stand-still/config.yaml"),
}
W = {}


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    def finite(obj):
        if isinstance(obj, dict):
            return {k: finite(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [finite(v) for v in obj]
        return None if isinstance(obj, float) and not math.isfinite(obj) else obj
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(finite(value), indent=1, allow_nan=False) + "\n")
    temp.replace(path)


def init_worker(cfg, policy, mode):
    import torch
    from stable_baselines3 import PPO
    from copush.env import CoPushEnv
    torch.set_num_threads(1)
    W.update(env=CoPushEnv(cfg, split="eval"), model=PPO.load(policy, device="cpu"), mode=mode)


def episode(job):
    start, seed = job
    env, model = W["env"], W["model"]
    obs, _ = env.reset(seed=seed, options={"box": start})
    initial_dist = env.state["box_to_target"]
    while True:
        action, _ = model.predict(obs, deterministic=True)
        if W["mode"] == "A_idle":
            action[0:2] = [-1.0, 0.0]
        if W["mode"] == "B_idle":
            action[2:4] = [-1.0, 0.0]
        obs, _, terminated, truncated, info = env.step(action)
        if terminated or truncated:
            break
    stats = info["episode_stats"]
    def number(value):
        return float(value) if value == value else None
    return {"id": start["id"], "dyaw": start["dyaw"], "episode_seed": seed,
            "success": stats["reason"] == "success", "reason": stats["reason"],
            "contact_share_a": number(stats["contact_share"]["duck_a"]),
            "push_share_a": number(stats["push_share"]["duck_a"]),
            "contact_impulse": {k: float(v) for k, v in stats["contact_impulse"].items()},
            "push_impulse": {k: float(v) for k, v in stats["push_impulse"].items()},
            "steps": int(stats["steps"]), "fell": any(stats["fell"].values()),
            "overshoot": bool(stats["final_dist"] > initial_dist),
            "final_dist": float(stats["final_dist"]), "mass": float(env.sim.m.body_mass[env.sim.box_body]),
            "max_steps": int(env.ecfg["max_steps"])}


def record_clip(policy, start_id, base):
    from copush.video import VideoRecorder
    from copush.sim import CONTROL_DT
    cfg = load_stage(CONFIG)[1]
    start = next(s for s in read(ROOT / SETS["heavy_clean"][0])["starts"] if s["id"] == start_id)
    init_worker(cfg, policy, "both")
    env = W["env"]
    seed = 10000 + start_id
    episode((start, seed))
    recorder = VideoRecorder(env.sim.m, base + ".mp4", fps=25, width=480, height=270)
    frames = [0]
    every = max(1, round(2 / (25 * CONTROL_DT)))
    def hook(state, _):
        if frames[0] % every == 0:
            recorder.frame(env.sim.d, state, ["Central heavy box: 0.60 kg", f"start {start_id}, step {env.steps+1}/130"])
        frames[0] += 1
    env.frame_hook = hook
    try:
        result = episode((start, seed))
    finally:
        env.frame_hook = None
        recorder.close()
        env.close()
    write(base + ".json", result)


class Run:
    def __init__(self, dry, workers):
        self.dry, self.workers = dry, workers
        self.run = ROOT / ("runs/steering-heavy-dry" if dry else "runs/steering-heavy")
        self.results = self.run / "results" if dry else ROOT / "experiments/steering/heavy-box/results"
        self.config = CONFIG
        self.models = {s: f"runs/steering/heavy-box-s{s}/model.zip" for s in (1, 2)}
        for folder in ("logs", "steps", "videos"):
            (self.run / folder).mkdir(parents=True, exist_ok=True)
        if dry:
            import yaml
            doc = yaml.safe_load((ROOT / CONFIG).read_text())
            doc.update(steps=2048, checkpoint_every=2048, max_videos=0, out=str(self.run / "train-s1"))
            doc["overrides"]["rl"]["eval_every"] = 2048
            self.config = str(self.run / "config.yaml")
            Path(self.config).write_text(yaml.safe_dump(doc))
            self.models = {s: str(self.run / f"train-s{s}/model.zip") for s in (1, 2)}
        inputs = [CONFIG, *REFS.values(), *(p for p, _ in SETS.values()),
                  "configs/copush.yaml", "configs/copush-light-box.yaml", "configs/overnight.yaml"]
        manifest = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs}
        path = self.run / "inputs.json"
        if path.exists() and read(path) != manifest:
            raise RuntimeError("Run inputs changed; use a fresh run directory")
        write(path, manifest)

    def log(self, message):
        line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {message}"
        print(line, flush=True)
        with (self.run / "progress.log").open("a") as f:
            f.write(line + "\n")

    def stop_check(self):
        if (self.run / "STOP").exists():
            self.log("STOP found; remaining steps pending")
            raise SystemExit(0)

    def train(self, seed):
        marker = self.run / "steps" / f"train_s{seed}.done"
        if marker.exists():
            assert (ROOT / self.models[seed]).exists()
            return
        self.stop_check()
        self.log(f"starting train_s{seed}")
        with (self.run / "logs" / f"train_s{seed}.log").open("a") as f:
            subprocess.run([sys.executable, "scripts/rl/stage.py", "--config", self.config,
                            "--seed", str(seed), "--warm-start", REFS[seed]], cwd=ROOT,
                           stdout=f, stderr=subprocess.STDOUT, check=True)
        assert (ROOT / self.models[seed]).exists()
        marker.write_text(dt.datetime.now().isoformat())
        self.log(f"finished train_s{seed}")

    def evaluate(self, label, policy, key, mode="both"):
        path = self.results / f"{key}__{label}__{mode}.json"
        digest = hashlib.sha256((ROOT / policy).read_bytes()).hexdigest()
        if path.exists():
            doc = read(path)
            assert doc["model_sha256"] == digest
            return doc["episodes"]
        self.stop_check()
        set_path, cfg_path = SETS[key]
        doc = read(ROOT / set_path)
        _, cfg = load_stage(cfg_path)
        if key.startswith("heavy"):
            copy_box_task(cfg, load_stage(CONFIG)[1])
        cfg["controller"]["mode"] = "central"
        cfg["env"]["stand_still"]["enabled"] = True
        starts = doc["starts"]
        if self.dry:
            starts = [next(r for r in starts if lo < r["dyaw"] <= hi)
                      for lo, hi in ((-46, -15), (-15, 15), (15, 46))]
        self.log(f"evaluating {label} / {key} / {mode}: {len(starts)} starts")
        # Preserve non-contiguous original IDs and episode seeds on the official heavy sets.
        jobs = [(s, doc.get("episode_seed0", 10000) + s["id"]) for s in starts]
        with get_context("spawn").Pool(self.workers, initializer=init_worker,
                initargs=(cfg, str(ROOT / policy), mode), maxtasksperchild=20) as pool:
            eps = pool.map(episode, jobs, chunksize=1)
        write(path, {"policy": policy, "model_sha256": digest, "test_set": set_path,
                     "config": cfg, "episodes": eps, "summary": C.summarize(eps)})
        summary = C.summarize(eps)
        self.log(f"finished {label} / {key} / {mode}: task {summary['task']['k']}/{len(eps)}, "
                 f"cooperative {summary['cooperative']['contact']['k']}/{len(eps)}")
        self.report()
        return eps

    def report(self):
        lines = ["# Central regular steering: heavy box", "",
                 "Two matching warm-start seeds; final checkpoint after 1M additional simulator steps. "
                 "Heavy: 0.60 kg, 130 steps, ±45° box angles; clean duck starts during training. "
                 "Frozen policies evaluated on the identical task. Cooperative success requires each duck "
                 "to contribute at least 25% of contact impulse. This compares adaptation with frozen policies, "
                 "not an equal-budget continuation control.", ""]
        if self.dry:
            lines += ["SMOKE RUN ONLY: three starts per set, 2048 training steps; not a scientific result.", ""]
        for key in SETS:
            paths = sorted(self.results.glob(f"{key}__*__both.json"))
            eps = {p.name.split("__")[1]: read(p)["episodes"] for p in paths}
            if not eps:
                continue
            for side, select in (("overall", lambda e: True), ("< -15°", lambda e: e["dyaw"] < -15),
                    ("-15° to +15°", lambda e: -15 <= e["dyaw"] <= 15), ("> +15°", lambda e: e["dyaw"] > 15)):
                subset = {n: [e for e in rows if select(e)] for n, rows in eps.items()}
                lines += C.report_lines({n: C.summarize(rows) for n, rows in subset.items()}, f"{key}: {side}") + [""]
                if all(n in subset for n in ("frozen_s1", "frozen_s2", "heavy_s1", "heavy_s2")) and len(next(iter(subset.values()))) > 1:
                    maps = {n: {e["id"]: e for e in rows} for n, rows in subset.items()}
                    for metric in ("task", "cooperative"):
                        value = lambda e: float(e["success"] if metric == "task" else C.is_cooperative(e["success"], e["contact_share_a"]))
                        diffs = [sum(value(maps[f"heavy_s{s}"][i])-value(maps[f"frozen_s{s}"][i]) for s in (1,2))/2
                                 for i in maps["frozen_s1"]]
                        m, h = mean_ci(diffs)
                        lines += [f"Paired two-seed {metric} change: {100*m:+.2f} points (95% CI {100*(m-h):+.2f} to {100*(m+h):+.2f}).", ""]
            lines += ["| policy | falls | lost/tipped | timeouts | overshoots | mean push share A |",
                      "|---|---|---|---|---|---|"]
            for name, rows in eps.items():
                shares = [e["push_share_a"] for e in rows if e["push_share_a"] is not None]
                mean = f"{100*sum(shares)/len(shares):.1f}%" if shares else "n/a"
                lines += [f"| {name} | {sum(e['fell'] for e in rows)} | {sum(e['reason'] in ('box_lost','box_tipped') for e in rows)} | "
                          f"{sum(e['reason']=='timeout' for e in rows)} | {sum(e['overshoot'] for e in rows)} | {mean} |"]
            lines += [""]
        solos = {p.stem: read(p)["summary"] for mode in ("A_idle", "B_idle") for p in self.results.glob(f"*__{mode}.json")}
        if solos:
            lines += C.report_lines(solos, "Solo diagnostics: one duck held idle")
        clips = sorted((self.run / "videos").glob("*.mp4"))
        if clips:
            lines += ["", "## Clips (local ignored runs directory)", ""]
            lines += [f"- [{p.name}]({os.path.relpath(p, self.results.parent)})" for p in clips]
        (self.results.parent / "SUMMARY.md").write_text("\n".join(lines).rstrip() + "\n")

    def run_all(self):
        self.log("starting " + ("smoke run" if self.dry else "full experiment"))
        for seed in (1, 2):
            for key in ("heavy_clean", "heavy_noisy"):
                self.evaluate(f"frozen_s{seed}", REFS[seed], key)
        for seed in (1, 2):
            self.train(seed)
        for seed in (1, 2):
            for label, policy in ((f"frozen_s{seed}", REFS[seed]), (f"heavy_s{seed}", self.models[seed])):
                for key in SETS:
                    self.evaluate(label, policy, key)
                for mode in ("A_idle", "B_idle"):
                    self.evaluate(label, policy, "heavy_clean", mode)
        if not self.dry:
            for seed in (1, 2):
                eps = self.evaluate(f"heavy_s{seed}", self.models[seed], "heavy_clean")
                for kind, select in (("cooperative_success", lambda e: C.is_cooperative(e["success"], e["contact_share_a"])),
                                     ("failure", lambda e: not e["success"])):
                    candidates = [e for e in eps if select(e)]
                    if not candidates:
                        self.log(f"seed {seed}: no {kind} clip available")
                        continue
                    selected = max(candidates, key=lambda e: e["dyaw"])
                    base = str(self.run / "videos" / f"s{seed}_{kind}_start{selected['id']}")
                    if not Path(base + ".json").exists():
                        subprocess.run([sys.executable, __file__, "--record", self.models[seed],
                                        str(selected["id"]), base], check=True)
                    replay = read(base + ".json")
                    if any(replay[k] != selected[k] for k in ("reason", "steps", "contact_share_a")):
                        raise RuntimeError(f"Clip replay differs from evaluation: {base}")
        self.report()
        self.log("training and evaluations complete; summary ready for review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--record", nargs=3, metavar=("POLICY", "START_ID", "OUTPUT_BASE"))
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.record:
        record_clip(args.record[0], int(args.record[1]), args.record[2])
    else:
        Run(args.dry_run, args.workers).run_all()
