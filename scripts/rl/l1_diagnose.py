"""What limits the 3-duck policy on the 14 cm box: breakdowns from the existing per-episode evaluation files.

Analysis only: reads the cached evaluations, runs no simulator.

    /usr/bin/python3 scripts/rl/l1_diagnose.py tables --out experiments/stage3-scaling/decentralized/l1-learnable/results/diagnosis

Writes <out>.md and <out>.json. Plain Python, no numpy.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
try:
    from copush.angles import TURN_BINS                    # the one shared definition of the bins
    BIN_EDGES = None
except Exception:                                          # plain python without the package's dependencies
    TURN_BINS = None

L1 = "runs/stage3-scaling/l1-a/evals"
RUNS = [
    ("N = 2, n1 seed 1 (0.60 kg, 10 cm deep, 130 steps)", "runs/stage3-scaling/tip-eval/n2_policy", 2),
    ("N = 3, 10 cm deep, n1 seed 1, no training (365 steps)", "runs/stage3-scaling/tip-eval/n3_policy", 3),
    ("N = 3, 14 cm deep, n1 seed 1, no training (444 steps)", L1 + "/start", 3),
    ("N = 3, 14 cm deep, l1 seed 1 at 1M (its best)", L1 + "/s1@1000000", 3),
    ("N = 3, 14 cm deep, l1 seed 2 at 1M", L1 + "/s2@1000000", 3),
    ("N = 3, 14 cm deep, l1 seed 2 at 800k (its best)", L1 + "/s2@800000", 3),
]
BINS = [("below -15", -1e9, -15.0), ("-15 to +15", -15.0, 15.0), ("+15 to +45", 15.0, 45.0), ("above +45", 45.0, 1e9)]
ANGLE_OK, OVERLAP_OK = 15.0, 0.80


def turn_bin(t):
    if t < -15.0:
        return 0
    if t <= 15.0:
        return 1
    if t <= 45.0:
        return 2
    return 3


def load(path):
    d = json.load(open(os.path.join(path, "episodes.json")))
    eps = d if isinstance(d, list) else d["episodes"]
    return {e["id"]: e for e in eps}


def wilson(k, n):
    if n == 0:
        return (0.0, 0.0)
    z = 1.96
    p = k / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / (1 + z * z / n), (c + h) / (1 + z * z / n))


def rate(k, n):
    lo, hi = wilson(k, n)
    return "%d/%d (%.0f%%, %.0f to %.0f)" % (k, n, 100.0 * k / n if n else 0, 100 * lo, 100 * hi)


def med(v):
    v = sorted(v)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else 0.5 * (v[m - 1] + v[m])


def ending(e):
    """One ending per episode, first match wins."""
    if e["cooperative"]:
        return "cooperative success"
    if e["task"]:
        return "task success, a duck under its share"
    if e["reason"] == "fall" or (e["fell_any"] and e["reason"] != "timeout"):
        return "a duck fell"
    if e["reason"] == "box_tipped":
        return "box tipped"
    if e["reason"] == "box_lost":
        return "box lost"
    ang = abs(e["final_yaw_deg"]) <= ANGLE_OK
    inn = e["final_overlap"] >= OVERLAP_OK
    if inn and ang:
        return "timeout: in and straight at the end, not held 1 s"
    if inn:
        return "timeout: 80% in, angle off"
    if ang:
        return "timeout: angle fine, under 80% in"
    return "timeout: under 80% in and angle off"


ENDINGS = ["cooperative success", "task success, a duck under its share", "a duck fell", "box tipped", "box lost",
           "timeout: in and straight at the end, not held 1 s", "timeout: 80% in, angle off",
           "timeout: angle fine, under 80% in", "timeout: under 80% in and angle off"]


def tables():
    out, lines = {}, []
    data = [(name, load(path), n) for name, path, n in RUNS]
    # Each N has its own check set (the same draw, but a start is dropped if it fails that N's placement check), so the
    # runs are binned each over their own 200 starts, not paired by start id.
    for name, eps, _ in data:
        assert len(eps) == 200, name

    lines += ["## 1. Cooperative success by turn needed", "",
              "| run | all | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|---|---|---|---|"]
    out["by_turn"] = {}
    for name, eps, _ in data:
        row, rec = [], {}
        for k in range(4):
            sel = [e for e in eps.values() if turn_bin(e["turn"]) == k]
            c = sum(e["cooperative"] for e in sel)
            row.append(rate(c, len(sel)))
            rec[BINS[k][0]] = [c, len(sel)]
        tot = sum(e["cooperative"] for e in eps.values())
        rec["all"] = [tot, len(eps)]
        out["by_turn"][name] = rec
        lines.append("| %s | %s | %s |" % (name, rate(tot, len(eps)), " | ".join(row)))

    # where the gap to N = 2 sits: successes lost per bin
    base = out["by_turn"][data[0][0]]
    lines += ["", "Where the gap to N = 2 sits: the successes this run would gain if its rate in a bin matched N = 2's rate in that "
              "bin (rate difference times this run's starts in the bin), and that bin's part of the total:", "",
              "| run | all | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|---|---|---|---|"]
    out["lost"] = {}
    for name, eps, _ in data[1:]:
        rec = out["by_turn"][name]
        lost = {b[0]: (base[b[0]][0] / base[b[0]][1] - rec[b[0]][0] / rec[b[0]][1]) * rec[b[0]][1] for b in BINS}
        tot = sum(lost.values())
        out["lost"][name] = dict(lost, all=tot)
        lines.append("| %s | %.0f | %s |" % (name, tot, " | ".join(
            "%.0f (%.0f%%)" % (lost[b[0]], 100.0 * lost[b[0]] / tot if tot else 0) for b in BINS)))

    lines += ["", "## 2. How episodes end", "", "One ending per episode, first match in this order. Angle fine: final box angle within "
              "15 degrees of the target's. 80% in: final overlap at least 0.80.", "",
              "| ending | " + " | ".join(n for n, _, _ in data) + " |", "|---|" + "---|" * len(data)]
    out["endings"] = {}
    for en in ENDINGS:
        cs = []
        for name, eps, _ in data:
            c = sum(ending(e) == en for e in eps.values())
            out["endings"].setdefault(name, {})[en] = c
            cs.append("%d" % c)
        lines.append("| %s | %s |" % (en, " | ".join(cs)))

    lines += ["", "The same endings by turn needed, for the two best l1 checkpoints and N = 2:", ""]
    for name, eps, _ in [data[0], data[3], data[5]]:
        lines += ["**%s**" % name, "", "| ending | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|---|---|---|"]
        rec = {}
        for en in ENDINGS:
            cs = [sum(ending(e) == en and turn_bin(e["turn"]) == k for e in eps.values()) for k in range(4)]
            if sum(cs):
                lines.append("| %s | %s |" % (en, " | ".join(str(c) for c in cs)))
            rec[en] = cs
        out.setdefault("endings_by_turn", {})[name] = rec
        lines.append("")

    lines += ["## 3. Timeouts: how far the box got", "",
              "Progress: the share of the start distance to the target that the box centre covered. Final distance: box centre "
              "to target centre at the end. Final angle: absolute box angle error at the end.", "",
              "| run | timeouts | median progress | progress 90% or more | median final distance (m) | median final overlap | median final angle error (deg) | angle within 15 deg | 80% in |",
              "|---|---|---|---|---|---|---|---|---|"]
    out["timeouts"] = {}
    for name, eps, _ in data:
        t = [e for e in eps.values() if e["reason"] == "timeout"]
        if not t:
            lines.append("| %s | 0 | | | | | | | |" % name)
            continue
        rec = dict(n=len(t), median_progress=med([e["progress_share"] for e in t]),
                   progress_90=sum(e["progress_share"] >= 0.9 for e in t),
                   median_final_dist=med([e["final_dist"] for e in t]), median_overlap=med([e["final_overlap"] for e in t]),
                   median_angle=med([abs(e["final_yaw_deg"]) for e in t]),
                   angle_ok=sum(abs(e["final_yaw_deg"]) <= ANGLE_OK for e in t),
                   overlap_ok=sum(e["final_overlap"] >= OVERLAP_OK for e in t))
        out["timeouts"][name] = rec
        lines.append("| %s | %d | %.0f%% | %d | %.3f | %.2f | %.1f | %d | %d |" % (
            name, rec["n"], 100 * rec["median_progress"], rec["progress_90"], rec["median_final_dist"], rec["median_overlap"],
            rec["median_angle"], rec["angle_ok"], rec["overlap_ok"]))
    lines += ["", "Timeouts by turn needed (count, median final angle error in degrees, median final overlap):", "",
              "| run | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|---|---|---|"]
    for name, eps, _ in data:
        cells = []
        for k in range(4):
            t = [e for e in eps.values() if e["reason"] == "timeout" and turn_bin(e["turn"]) == k]
            cells.append("%d, %.0f deg, %.2f" % (len(t), med([abs(e["final_yaw_deg"]) for e in t]), med([e["final_overlap"] for e in t]))
                         if t else "0")
        lines.append("| %s | %s |" % (name, " | ".join(cells)))

    lines += ["", "## 4. Push share by position, and falls by position", "",
              "Share of the contact impulse by duck position along the box (A is the left end seen from behind the ducks, "
              "then B, C), mean over episodes with any contact. Turn needed is positive clockwise.", "",
              "| run | turn needed | episodes | share A | share B | share C | falls A | falls B | falls C |", "|---|---|---|---|---|---|---|---|---|"]
    out["shares"] = {}
    for name, eps, n in data:
        for k in range(4):
            sel = [e for e in eps.values() if turn_bin(e["turn"]) == k and sum(e["contact_impulse"]) > 0]
            if not sel:
                continue
            sh = [sum(e["contact_share"][d] for e in sel) / len(sel) for d in range(n)]
            fl = [sum(bool(e["fell"][d]) for e in sel) for d in range(n)]
            out["shares"].setdefault(name, {})[BINS[k][0]] = dict(n=len(sel), share=sh, falls=fl)
            pad = lambda v, f: " | ".join([f % x for x in v] + ([""] if n == 2 else []))      # noqa: E731
            lines.append("| %s | %s | %d | %s | %s |" % (name, BINS[k][0], len(sel), pad(sh, "%.2f"), pad(fl, "%d")))
    return lines, out


# ── replay: per-step traces on a few starts, at twice the step limit (this machine; not the pod's episodes) ──────────
_R = {}
CONFIG_A = "experiments/stage3-scaling/configs/variants/n3-a.yaml"
SET_A = "experiments/test_sets/variants/stage3_n3a_checks.json"


def _rinit(w):
    import torch
    torch.set_num_threads(1)
    _R.clear()
    _R.update(w, env=None)


def _repisode(k):
    import numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tip_eval as T
    from copush.env import CoPushEnv, action_to_cmd
    if _R["env"] is None:
        from stable_baselines3 import PPO
        from copush.decentral import decentral_action
        cfg = T.load_cfg(_R["config"], noise=None, max_steps=_R["max_steps"], history=4)
        env = _R["env"] = CoPushEnv(cfg, split="eval")
        model = PPO.load(_R["policy"], device="cpu")
        _R["act"] = lambda obs: decentral_action(model, env.state, False)
        _R["doc"] = json.load(open(_R["set"]))
    env, act, doc = _R["env"], _R["act"], _R["doc"]
    start = doc["starts"][k]
    obs, _ = env.reset(seed=doc["episode_seed0"] + start["id"], options={"box": start})
    tr = []
    while True:
        a = np.array(act(obs), dtype="float32").reshape(-1)
        cm = action_to_cmd(a)
        obs, _, te, tc, info = env.step(a)
        st = env.state
        tr.append([round(float(st["box_to_target"]), 4), round(math.degrees(float(st["yaw_error"])), 2),
                   round(float(st["overlap"]), 3), [round(float(cm[L][0]), 3) for L in env.letters],
                   [int(bool(st["contact"][d]["in_contact"])) for d in env.ducks]])
        if te or tc:
            es = info["episode_stats"]
            break
    from copush.angles import turn_needed_deg
    return {"id": start["id"], "turn": round(turn_needed_deg(start, doc["target"]), 3), "reason": es["reason"],
            "steps": int(es["steps"]), "task": es["reason"] == "success", "cooperative": bool(es["cooperative"]),
            "fell": [bool(es["fell"][d]) for d in es["fell"]] if isinstance(es.get("fell"), dict) else list(es.get("fell", [])),
            "trace": tr, "rss_mb": round(T.rss_mb(), 1)}


def replay(a):
    import multiprocessing as mp
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    w = dict(config=CONFIG_A, set=SET_A, policy=a.policy, max_steps=a.max_steps)
    ks = list(range(a.count))                              # the rule, fixed before looking: the first `count` starts of the set
    with mp.get_context("spawn").Pool(a.workers, initializer=_rinit, initargs=(w,)) as pool:
        eps = []
        for r in pool.imap(_repisode, ks):
            eps.append(r)
            print("start %d: %s at step %d, rss %.0f MB" % (r["id"], r["reason"], r["steps"], r["rss_mb"]), flush=True)
    json.dump({"policy": a.policy, "config": CONFIG_A, "set": SET_A, "max_steps": a.max_steps, "count": a.count,
               "machine": os.uname().machine + " " + os.uname().sysname, "episodes": eps}, open(a.out, "w"))
    print("written", a.out)


TRACES = [("n1 seed 1, no training at N = 3", "start"), ("l1 seed 1 at 1M", "s1_1M"), ("l1 seed 2 at 1M", "s2_1M")]
STILL_VX, FULL_VX, LIMIT = 0.02, 0.29, 444


def stall_step(e):
    """The first step of 25 consecutive steps (5 s) in which every duck is commanded to stand still."""
    run = 0
    for i, s in enumerate(e["trace"]):
        run = run + 1 if all(c < STILL_VX for c in s[3]) else 0
        if run >= 25:
            return i - 24
    return None


def traces(folder):
    """Tables from the replay traces. A trace row is [distance to target (m), angle error (deg), overlap, commanded
    forward speed per duck (m/s), in contact per duck]."""
    lines, out = [], {}
    runs = []
    for name, f in TRACES:
        d = json.load(open(os.path.join(folder, f + ".json")))
        runs.append((name, d["episodes"], d))
    n = len(runs[0][1])
    lines += ["## 5. Replays at twice the step limit (%d starts per policy, this Mac)" % n, "",
              "The first %d starts of the shape A check set by position in the file (fixed before looking), replayed with an "
              "%d-step limit and a per-step trace. The policy does not see the time, so up to step %d an episode here is what "
              "the %d-step evaluation would give on this machine; the pod's episodes differ start by start." % (
                  n, runs[0][2]["max_steps"], LIMIT, LIMIT), "",
              "| policy | cooperative by step 444 | falls by 444 | timeouts at 444 | of those, by step 888: success | fall | still not done |",
              "|---|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        T = [e for e in E if e["steps"] > LIMIT]
        rec = dict(n=len(E), coop_444=sum(e["cooperative"] and e["steps"] <= LIMIT for e in E),
                   falls_444=sum(e["reason"] == "fall" and e["steps"] <= LIMIT for e in E), timeouts_444=len(T),
                   later_success=sum(e["reason"] == "success" for e in T), later_coop=sum(e["cooperative"] for e in T),
                   later_fall=sum(e["reason"] == "fall" for e in T), later_timeout=sum(e["reason"] == "timeout" for e in T))
        out.setdefault("limit", {})[name] = rec
        lines.append("| %s | %d/%d | %d | %d | %d | %d | %d |" % (name, rec["coop_444"], len(E), rec["falls_444"], len(T),
                                                                 rec["later_success"], rec["later_fall"], rec["later_timeout"]))
    lines += ["", "What the timeouts at step 444 look like. Moving: in the last 5 s before step 444 the box centre moved more than "
              "1 cm toward or away from the target, or its angle changed by more than 2 degrees. Stalled: every duck was "
              "commanded to stand still for 5 s straight at some point before step 444.", "",
              "| policy | timeouts at 444 | box still moving | stalled | median step the stall began | no duck touching the box in the last 5 s "
              "| median distance left (m) | median angle error (deg) | median overlap |", "|---|---|---|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        T = [e for e in E if e["steps"] > LIMIT]
        mov = st = noc = 0
        sts = []
        for e in T:
            tr = e["trace"]
            a, b = tr[LIMIT - 26], tr[LIMIT - 1]
            mov += abs(a[0] - b[0]) > 0.01 or abs(a[1] - b[1]) > 2.0
            x = stall_step({"trace": tr[:LIMIT]})
            if x is not None:
                st += 1
                sts.append(x)
            noc += sum(sum(s[4]) > 0 for s in tr[LIMIT - 25:LIMIT]) < 5
        rec = dict(n=len(T), moving=mov, stalled=st, stall_step=med(sts), no_contact=noc,
                   dist=med([e["trace"][LIMIT - 1][0] for e in T]), angle=med([e["trace"][LIMIT - 1][1] for e in T]),
                   overlap=med([e["trace"][LIMIT - 1][2] for e in T]))
        out.setdefault("timeouts", {})[name] = rec
        lines.append("| %s | %d | %d | %d | %s | %d | %.3f | %.1f | %.2f |" % (
            name, len(T), mov, st, "" if rec["stall_step"] is None else "%d" % rec["stall_step"], noc, rec["dist"], rec["angle"], rec["overlap"]))
    lines += ["", "Where the stalled episodes stopped (state at the step the stall began), by turn needed:", "",
              "| policy | turn needed | stalled | median distance left (m) | median angle error (deg) | median overlap |", "|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        for k in range(4):
            S = [(e, stall_step({"trace": e["trace"][:LIMIT]})) for e in E if turn_bin(e["turn"]) == k and e["steps"] > LIMIT]
            S = [(e, x) for e, x in S if x is not None]
            if S:
                lines.append("| %s | %s | %d | %.3f | %.1f | %.2f |" % (
                    name, BINS[k][0], len(S), med([e["trace"][x][0] for e, x in S]), med([e["trace"][x][1] for e, x in S]),
                    med([e["trace"][x][2] for e, x in S])))
    lines += ["", "Stand-still and full-speed commands by position (share of an episode's steps up to step 444, mean over episodes). "
              "A is the left end seen from behind the ducks. Stand still: commanded forward speed below 0.02 m/s. Full speed: "
              "above 0.29 m/s (the maximum is 0.30).", "",
              "| policy | turn needed | episodes | stand still A | B | C | full speed A | B | C |", "|---|---|---|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        for k in range(4):
            S = [e for e in E if turn_bin(e["turn"]) == k]
            if not S:
                continue
            f = lambda test, j: sum(sum(test(s[3][j]) for s in e["trace"][:LIMIT]) / len(e["trace"][:LIMIT]) for e in S) / len(S)   # noqa: E731
            sh = [f(lambda c: c < STILL_VX, j) for j in range(3)]
            fu = [f(lambda c: c > FULL_VX, j) for j in range(3)]
            out.setdefault("commands", {}).setdefault(name, {})[BINS[k][0]] = dict(n=len(S), still=sh, full=fu)
            lines.append("| %s | %s | %d | %s | %s |" % (name, BINS[k][0], len(S), " | ".join("%.2f" % v for v in sh),
                                                       " | ".join("%.2f" % v for v in fu)))
    lines += ["", "The same two shares counted only up to the step a stall began (the whole episode up to step 444 if it never "
              "stalled), so the stall itself is left out:", "",
              "| policy | turn needed | episodes | stand still A | B | C | full speed A | B | C |", "|---|---|---|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        for k in range(4):
            S = [e for e in E if turn_bin(e["turn"]) == k]
            if not S:
                continue
            def cut(e):
                x = stall_step({"trace": e["trace"][:LIMIT]})
                return e["trace"][:LIMIT] if x is None else e["trace"][:max(x, 1)]
            f = lambda test, j: sum(sum(test(s[3][j]) for s in cut(e)) / len(cut(e)) for e in S) / len(S)   # noqa: E731
            sh = [f(lambda c: c < STILL_VX, j) for j in range(3)]
            fu = [f(lambda c: c > FULL_VX, j) for j in range(3)]
            out.setdefault("commands_before_stall", {}).setdefault(name, {})[BINS[k][0]] = dict(n=len(S), still=sh, full=fu)
            lines.append("| %s | %s | %d | %s | %s |" % (name, BINS[k][0], len(S), " | ".join("%.2f" % v for v in sh),
                                                       " | ".join("%.2f" % v for v in fu)))
    lines += ["", "The 2 s before a fall (falls by step 444). Command: the mean commanded forward speed as a share of the maximum.", "",
              "| policy | falls | median fall step | ducks that fell: A | B | C | faller's command | the others' command | fallers at over 80% of "
              "full speed | median box speed toward the target in those 2 s (mm/step) | median over the whole episode |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, E, _ in runs:
        F = [e for e in E if e["reason"] == "fall" and e["steps"] <= LIMIT]
        cm, ot = [], []
        for e in F:
            last = e["trace"][-10:]
            for j, fell in enumerate(e["fell"]):
                if fell:
                    cm.append(sum(s[3][j] for s in last) / len(last) / 0.3)
                    ot.append(sum(sum(s[3][i] for i in range(3) if i != j) / 2 for s in last) / len(last) / 0.3)
        sp = [1000 * (e["trace"][-10][0] - e["trace"][-1][0]) / 9 for e in F if len(e["trace"]) >= 10]
        wh = [1000 * (e["trace"][0][0] - e["trace"][-1][0]) / len(e["trace"]) for e in F]
        rec = dict(n=len(F), step=med([e["steps"] for e in F]), by_duck=[sum(e["fell"][j] for e in F) for j in range(3)],
                   faller_cmd=sum(cm) / len(cm) if cm else None, others_cmd=sum(ot) / len(ot) if ot else None,
                   fallers_fast=sum(c > 0.8 for c in cm), fallers=len(cm), speed_last=med(sp), speed_all=med(wh))
        out.setdefault("falls", {})[name] = rec
        lines.append("| %s | %d | %s | %d | %d | %d | %.2f | %.2f | %d of %d | %.1f | %.1f |" % (
            name, len(F), rec["step"], *rec["by_duck"], rec["faller_cmd"], rec["others_cmd"], rec["fallers_fast"], len(cm),
            rec["speed_last"], rec["speed_all"]))
    return lines, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tables", "replay"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--policy")
    ap.add_argument("--count", type=int, default=60)
    ap.add_argument("--max-steps", type=int, default=888)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--traces", help="with `tables`: the folder of replay files, to add the trace tables")
    a = ap.parse_args()
    if a.cmd == "replay":
        return replay(a)
    lines, out = tables()
    if a.traces:
        l2, o2 = traces(a.traces)
        lines += [""] + l2
        out["replay"] = o2
    head = ["# l1 diagnosis tables: what limits the 3-duck policy on the 14 cm box", "",
            "Made by `scripts/rl/l1_diagnose.py tables` from the cached check-set evaluations (200 starts each, all ducks active; each N has its own check set, drawn the same way, "
            "so runs at different N are compared as rates, not start by start, run on RunPod `cpu5c` pods). No simulator was run. Rates carry 95% "
            "Wilson intervals; section 5 is from small replays on a Mac. Runs: " + "; ".join("%s = `%s`" % (n, p) for n, p, _ in RUNS) + ".", ""]
    open(a.out + ".md", "w").write("\n".join(head + lines) + "\n")
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
