"""A hand-made f1 run folder with the real run's shape, for the figure and recount tests. NOT A RESULT.

Every episode here is invented (a seeded random draw and a made-up push log); no simulator and no policy is involved.
The folder has what scripts/rl/run_f1_finetune.py leaves behind: evals/ and pushlog/ caches, s<seed>/f1.json and
picks.json, and results.json and episodes.json written by the run script's own report code (run_f1_finetune.build),
so the structure is exactly the real one. Used by tests/test_f1_viz.py, and by hand to look at the figure layout:

    MEMGUARD=off scripts/rl.sh tests/f1_fake_run.py runs/f1viz/fake > runs/f1viz/fake.log 2>&1     # writes <dir>/run and <dir>/results
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]

FAKE = "INVENTED EPISODES FOR A LAYOUT TEST, NOT A RESULT"


def fake_log(rng: random.Random, start: dict, target: dict, n: int, steps: int, ok: bool) -> list:
    """A made-up push log in the format of copush/pushlog.py: the box slides toward the target while it turns; the ducks
    stand at fixed places along the box and push with random forces."""
    from copush.pushlog import aim_rad, fold, turn_of, wrap
    g, ty = (target["x"], target["y"]), math.radians(target["yaw"])
    frac = 1.0 if ok else rng.uniform(0.15, 0.95)
    e0 = math.degrees(fold(wrap(math.radians(start["yaw"]) - ty)))
    bearing = math.degrees(fold(wrap(math.atan2(g[1] - start["y"], g[0] - start["x"]) - (ty - math.pi / 2))))
    e_aim = bearing + rng.uniform(-25, 8)                       # the heading that points the face near the target centre
    e_end = rng.uniform(-8, 8) if ok else rng.choice([e0, e_aim, rng.uniform(-40, 30)])
    n_turn = max(2, int(steps * rng.uniform(0.25, 0.5)))
    poses = []
    for i in range(steps + 1):
        u = i / steps
        x, y = start["x"] + (g[0] - start["x"]) * frac * u, start["y"] + (g[1] - start["y"]) * frac * u
        if i <= n_turn:
            e = e0 + (e_aim - e0) * i / n_turn
        else:
            e = e_aim + (e_end - e_aim) * (i - n_turn) / max(1, steps - n_turn)
        poses.append((x, y, e))
    ducks = ["duck_" + c for c in "abcde"[:n]]
    place = [0.2 * ((n - 1) / 2 - i) for i in range(n)]
    share = [rng.uniform(0.5, 1.5) for _ in ducks]
    still_from = {d: (rng.randint(1, steps) if rng.random() < 0.3 else steps + 1) for d in ducks}
    out = []
    for i in range(1, steps + 1):
        (x0, y0, a0), (x1, y1, a1) = poses[i - 1], poses[i]
        yaw0, yaw1 = math.radians(a0) + ty, math.radians(a1) + ty
        rate = math.degrees(wrap(yaw1 - yaw0)) / 0.2
        turn = turn_of(rate)
        sign = {"cw": 1.0, "ccw": -1.0}.get(turn)
        dist = math.hypot(g[0] - x1, g[1] - y1)
        rec = {"step": i, "t": round(0.2 * i, 3), "box_x": round(x1, 5), "box_y": round(y1, 5), "box_yaw_deg": round(math.degrees(yaw1), 3),
               "yaw_rate_dps": round(rate, 3), "yaw_error_deg": round(math.degrees(fold(wrap(yaw1 - ty))), 3),
               "aim_deg": round(math.degrees(aim_rad((x0, y0), yaw0, g)), 3), "dist": round(dist, 5),
               "overlap": round(max(0.0, min(1.0, 1.25 - dist / 0.2)), 5) if ok else round(max(0.0, min(0.7, 0.9 - dist / 0.2)), 5),
               "turn": turn, "ducks": {}}
        for d, pos, sh in zip(ducks, place, share):
            still = i >= still_from[d]
            f = 0.0 if still else max(0.0, sh * rng.gauss(2.5, 0.6))
            rec["ducks"][d] = {"force": round(f, 5), "along": round(0.8 * f, 5), "across": round(0.2 * f, 5), "push": round(0.8 * f, 5),
                               "torque": round(-pos * f, 6), "pos": round(pos, 5), "pos_outer": None if sign is None else round(sign * pos, 5),
                               "contact_s": 0.0 if still else 0.1, "policy": "velstand" if still else "shoepush",
                               "vx": 0.0 if still else 0.3, "vyaw": 0.0 if still else round(rng.uniform(-1, 1), 4)}
        out.append(rec)
    return out


def fake_episode(rng: random.Random, k: int, start: dict, turn: float, skill: float, n: int, max_steps: int, mode: str) -> dict:
    """One invented episode record in the format of scaling_setup.record. `skill` is the chance of a task success on a
    straight push; big turns and a held duck lower it."""
    p = skill * (1.0 if abs(turn) <= 15 else 0.75 if turn <= 45 else 0.45) * (1.0 if mode == "all" else 0.5)
    ok = rng.random() < p
    share = [rng.uniform(0.6, 1.4) for _ in range(n)]
    if mode != "all":
        share["abcde".index(mode[-1])] = 0.0
    elif rng.random() < 0.25:
        share[rng.randrange(n)] *= 0.2                          # one duck does little: a task success that is not cooperative
    tot = sum(share)
    share = [round(s / tot, 4) for s in share]
    fell = (not ok) and rng.random() < 0.15
    reason = "success" if ok else "fall" if fell else ("box_tipped" if rng.random() < 0.05 else "timeout")
    steps = rng.randint(90, max_steps - 40) if ok else (rng.randint(30, max_steps - 1) if reason != "timeout" else max_steps)
    centre = ok or rng.random() < 0.3
    return {"k": k, "id": start["id"], "reason": reason, "success": ok, "success_overlap": ok, "success_centre": centre, "steps": steps,
            "final_overlap": round(rng.uniform(0.8, 1.0) if ok else rng.uniform(0.0, 0.79), 4), "contact_share": share,
            "min_contact_share": min(share), "cooperative": bool(ok and min(share) >= 1 / (2 * n)), "cooperative_threshold": 1 / (2 * n),
            "contact_impulse": [round(300 * s, 3) for s in share], "fell": [fell] + [False] * (n - 1), "final_dist": round(rng.uniform(0, 0.5), 4),
            "final_yaw_deg": round(rng.uniform(-10, 10) if ok else rng.uniform(-60, 60), 3), "mass": 0.9, "max_steps": max_steps,
            "n_ducks": n, "mode": mode, "success_overlap_step": steps - 5 if ok else None, "success_centre_step": steps - 8 if centre else None}


def build(root: str, limit: int = None, replays: int = None, seed: int = 0, write_md: bool = False) -> tuple:
    """Write <root>/run and <root>/results for the plan's arms, seeds and checkpoints (the real config). `limit` starts
    per set and `replays` big-turn replays per set (None: the plan's 200 and 30). Returns (run folder, results folder)."""
    import run_f1_finetune as F
    import run_z1_zeroshot as Z
    import scaling_setup as S
    rng = random.Random(seed)
    c = F.setup(argparse.Namespace(dry_run=False, workers=1, seeds=None, max_projected_hours=None))
    c.run, c.results, c.gdir = os.path.join(root, "run"), os.path.join(root, "results"), os.path.join(root, "gifs")
    c.ev = F.Ev(c.run, c.n, 1, limit, int(c.f["replay_starts"]) if replays is None else replays, float(c.f["big_turn_deg"]))
    docs = {key: Z.set_doc(c.n, key) for key in F.KEYS}
    max_steps = int(c.cfg["env"]["max_steps"])
    machine = {"machine": "none", "system": FAKE, "python": "none", "mujoco": None, "stable_baselines3": None, "numpy": None,
               "onnxruntime": None, "torch": None}

    def evaluate(label: str, skill: float, key: str, mode: str = "all") -> list:
        eps = [fake_episode(rng, k, docs[key]["starts"][k], c.ev.T[key][k], skill, c.n, max_steps, mode) for k in c.ev.ks[key]]
        F.write_json(c.ev.path(label, key, mode), {"label": label, "policy": FAKE, "policy_sha256": "0" * 64, "n": c.n,
                                                    "set": S.SETS[key].format(n=c.n), "mode": mode, "start_noise": "L2" if key == "L2" else "clean",
                                                    "ks": c.ev.ks[key], "seconds": 0.0, "workers": 1, "machine": machine, "episodes": eps}, indent=None)
        return eps

    def policy(label: str, skill: float, push: bool) -> None:
        tests = {key: evaluate(label, skill, key) for key in F.TESTS}
        for d in c.ducks:
            evaluate(label, skill, "checks", "hold_" + d)
        if not push:
            return
        for key in F.TESTS:
            by_k, eps = {e["k"]: e for e in tests[key]}, []
            for k in c.ev.replay_ks[key]:
                e = by_k.get(k) or fake_episode(rng, k, docs[key]["starts"][k], c.ev.T[key][k], skill, c.n, max_steps, "all")
                eps.append(dict(e, push_log=fake_log(rng, docs[key]["starts"][k], docs[key]["target"], c.n, e["steps"], e["success"])))
            F.write_json(c.ev.path(label, key, "all", True), {"label": label, "policy": FAKE, "policy_sha256": "0" * 64, "n": c.n,
                                                               "set": S.SETS[key].format(n=c.n), "mode": "all", "start_noise": "L2" if key == "L2" else "clean",
                                                               "ks": c.ev.replay_ks[key], "seconds": 0.0, "workers": 1, "machine": machine, "episodes": eps}, indent=None)

    evaluate("start", 0.30, "checks")
    policy("start", 0.30, True)
    skills = {}
    for s in c.all_seeds:
        arm = c.seed_arm[s]
        top = 0.78 + 0.04 * rng.uniform(-1, 1)
        last = F.planned_checkpoints(c, arm)[-1][1]
        prog = {"seed": s, "arm": arm, "phases": [], "curve": [], "done": True, "machine": machine, "training_envs": 8, "rollout_duck_steps": c.rollout}
        for nominal, step in F.planned_checkpoints(c, arm):
            skill = 0.30 + (top - 0.30) * (1 - math.exp(-3.5 * step / last)) + 0.03 * rng.uniform(-1, 1)
            skills[F.label_of(s, nominal)] = skill
            eps = evaluate(F.label_of(s, nominal), skill, "checks")
            prog["phases"].append({"nominal": nominal, "step": step, "sim_steps": F.sim_steps(step, c.n), "train_wall_s": step / 150.0, "process_s": 1.0,
                                   "sha256": "0" * 64, "eval_s": 0.0, "eval_episodes": len(eps), "eval_workers": 1})
            prog["curve"].append(F.curve_row(c, nominal, step, eps))
        F.write_json(os.path.join(c.run, "s%d" % s, "f1.json"), prog)
        picks = F.seed_picks(c, s)
        for row in picks.values():
            row["sha256"] = "0" * 64
            policy(row["label"], skills[row["label"]], row["push_log"])
        F.write_json(os.path.join(c.run, "s%d" % s, "picks.json"), {"seed": s, "arm": arm, "picks": picks})
    out, rows = F.build(c)
    out["invented"] = FAKE
    F.write_json(os.path.join(c.results, "results.json"), out)
    F.write_json(os.path.join(c.results, "episodes.json"), rows, indent=None)
    if write_md:
        F.write_md(c, out)
    return c.run, c.results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("root")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--replays", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    print(json.dumps(build(os.path.abspath(a.root), a.limit, a.replays, a.seed, write_md=True)))
