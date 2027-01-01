"""z1: the Stage 2 no-partner policy (n1 seed 1) on N = 1 to 5 ducks with no extra training.
Plan: experiments/stage3-scaling/decentralized/z1-zeroshot/PLAN.md. Evaluation only; nothing is trained.

    scripts/rl.sh scripts/rl/run_z1_zeroshot.py > runs/z1.log 2>&1          # everything (resumes: finished batches are cached)
    scripts/rl.sh scripts/rl/run_z1_zeroshot.py --dry-run > runs/z1_dry.log 2>&1   # 4 starts per batch, N = 2 and 3, own folder
    scripts/rl.sh scripts/rl/run_z1_zeroshot.py --tag constant-load > runs/z1b.log 2>&1   # a rerun kept apart from the first:
                                    # results in <this folder>-constant-load/, caches in runs/stage3-scaling/z1-constant-load/

The first z1 (2026-12-30, no --tag) ran on the earlier N = 3 to 5 boxes (configs/superseded/, test_sets/superseded/design1/);
its results folder is kept as it is. The sets and configs this script reads are the current ones (scaling_setup.SETS, CFG).

Per N: all ducks active on the check, clean and L2 sets; each duck held still in turn on the check set; the first 30
big-turn starts (turn needed above +45 degrees) by id of the clean and of the L2 test set replayed with the per-step
push log; then the tables (results/) and the clips (gifs/). One simulator per worker, one pool per batch.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import scaling_setup as S  # noqa: E402
from copush import cooperation as C  # noqa: E402
from copush.angles import TURN_BIN_NAMES, turn_bin, turn_needed_deg  # noqa: E402
from copush.pushlog import by_position  # noqa: E402

E = "experiments/stage3-scaling/decentralized/z1-zeroshot"
POLICY = "runs/stage2-nopartner-n1/s1/best.zip"
POLICY_SHA = "dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e"
KEYS = ("checks", "clean", "L2")
TESTS = ("clean", "L2")
BIG, STRAIGHT, TOL, N_REPLAY = 45.0, 15.0, 15.0, 30
STILL_VX = 0.02                 # env.stand_still.vx_threshold: a stand-still step has its command zeroed, so vx is 0
_W: dict = {}


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(S.rp(path), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def set_doc(n: int, key: str) -> dict:
    return S.read_json(S.SETS[key].format(n=n))


def turns(n: int, key: str) -> list:
    d = set_doc(n, key)
    return [turn_needed_deg(s, d["target"]) for s in d["starts"]]


# ── one episode in a worker ─────────────────────────────────────────────────────

def _init(n, key, plog):
    import torch
    torch.set_num_threads(1)
    _W.clear()
    _W.update(n=n, key=key, plog=plog, env=None, act=None, doc=set_doc(n, key))


def _env():
    if _W["env"] is None:
        from copush.env import CoPushEnv
        extra = {"obs": {"history_steps": 4}}
        cfg = S.n_cfg(_W["n"], noise=S.L2_NOISE if _W["key"] == "L2" else S.CLEAN_NOISE, extra=extra)
        if _W["plog"]:
            cfg["env"]["push_log"] = True
        _W["env"] = CoPushEnv(cfg, split="eval")
        from stable_baselines3 import PPO
        from copush.decentral import decentral_action
        model, env = PPO.load(S.rp(POLICY), device="cpu"), _W["env"]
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


def batch(run: str, n: int, key: str, mode: str, ks: list, workers: int, plog: bool = False) -> list:
    path = os.path.join(run, "pushlog" if plog else "evals", f"n{n}__{key}__{mode}.json")
    got = S.read_json(path)
    if got:
        return got["episodes"]
    from copush.memguard import cap_workers
    t0 = time.time()
    with Pool(min(cap_workers(workers), len(ks)), initializer=_init, initargs=(n, key, plog)) as p:
        eps = sorted(p.map(_episode, [(mode, k) for k in ks], chunksize=2), key=lambda e: e["k"])
    S.write_json(path, {"n": n, "set": S.SETS[key].format(n=n), "mode": mode, "policy": POLICY, "episodes": eps}, indent=None)
    dt = time.time() - t0
    log(f"n={n} {key} {mode}{' (push log)' if plog else ''}: task {sum(e['success'] for e in eps)}/{len(eps)}, cooperative "
        f"{sum(e['cooperative'] for e in eps)}, {dt:.0f} s ({dt / max(1, len(eps)):.1f} s per episode)")
    return eps


# ── tables ───────────────────────────────────────────────────────────────────

def cell(k: int, n: int) -> dict:
    lo, hi = C.wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None, "ci": [lo, hi]}


def mean_ci(xs: list) -> dict:
    n = len(xs)
    if not n:
        return {"n": 0, "mean": None, "lo": None, "hi": None}
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    h = 1.96 * sd / math.sqrt(n)
    return {"n": n, "mean": m, "lo": m - h, "hi": m + h}


def ending(e: dict) -> str:
    """How a failed episode ended (for the 'how big-turn failures end' figure)."""
    if any(e["fell"]):
        return "fall"
    if e["reason"] == "timeout":
        return "timeout, angle off" if abs(e["final_yaw_deg"]) > TOL else "timeout, angle fine"
    return e["reason"]


def stats(eps: list) -> dict:
    n = len(eps)
    ok = [e for e in eps if e["success_overlap"]]
    steps = [e["success_overlap_step"] for e in ok if e.get("success_overlap_step") is not None]
    bad = [e for e in eps if not e["success"]]
    ends = {}
    for e in bad:
        ends[ending(e)] = ends.get(ending(e), 0) + 1
    return {"n": n, "cooperative": cell(sum(e["cooperative"] for e in eps), n), "task": cell(sum(e["success"] for e in eps), n),
            "centre": cell(sum(e["success_centre"] for e in eps), n), "falls": cell(sum(any(e["fell"]) for e in eps), n),
            "timeouts": cell(sum(e["reason"] == "timeout" for e in eps), n),
            "tipped_or_lost": cell(sum(e["reason"] in ("box_tipped", "box_lost") for e in eps), n),
            "reasons": {r: sum(e["reason"] == r for e in eps) for r in sorted({e["reason"] for e in eps})},
            "steps_to_success_mean": sum(steps) / len(steps) if steps else None, "failure_endings": ends,
            "final_overlap_mean": sum(e["final_overlap"] for e in eps) / n if n else None}


def by_turn(eps: list, tn: list) -> dict:
    return {b: stats([e for e in eps if turn_bin(tn[e["k"]]) == b]) for b in TURN_BIN_NAMES}


def overshoot_step(plog: list):
    """The step at which the box, having been within TOL degrees of the target's angle, is more than TOL past it on the
    clockwise side (yaw error below -TOL; big turns are clockwise turns). None if that never happens."""
    inside = False
    for r in plog:
        if abs(r["yaw_error_deg"]) <= TOL:
            inside = True
        elif inside and r["yaw_error_deg"] < -TOL:
            return r["step"]
    return None


def push_and_still(replays: list, n: int) -> dict:
    """Per position from the outer end of the turn to the inner end: share of the contact force in turning steps (mean
    over episodes, normal 95% interval), and stand-still steps in overshoot and non-overshoot episodes."""
    shares = [[] for _ in range(n)]
    groups = {"overshoot": [], "no_overshoot": []}
    for e in replays:
        pl = e["push_log"]
        bp = by_position(pl)
        if bp is not None and bp["share"] is not None:
            for i, v in enumerate(bp["share"]):
                shares[i].append(v)
            order = bp["order"]
        else:                             # the box never turned at 10 degrees per second: the outer end of the clockwise
            ds = list(pl[0]["ducks"])     # turn these starts need is the left end (pos > 0)
            order = sorted(ds, key=lambda d: -sum(r["ducks"][d]["pos"] for r in pl))
        still = lambda r, d: r["ducks"][d]["vx"] < STILL_VX and r["ducks"][d]["vyaw"] == 0.0     # noqa: E731
        o = overshoot_step(pl)
        row = {"id": e["id"], "set": e["set_key"], "steps": len(pl), "overshoot_step": o, "success": e["success"],
               "still_steps": [sum(still(r, d) for r in pl) for d in order],
               "any_still_steps": sum(any(still(r, d) for d in order) for r in pl)}
        if o is not None:
            after = [r for r in pl if r["step"] >= o]
            row.update(steps_after=len(after), still_steps_after=[sum(still(r, d) for r in after) for d in order],
                       any_still_steps_after=sum(any(still(r, d) for d in order) for r in after))
        groups["overshoot" if o is not None else "no_overshoot"].append(row)

    def summ(rows, after=False):
        sfx = "_after" if after else ""
        tot = sum(r["steps" + sfx] for r in rows)
        return {"episodes": len(rows), "steps": tot,
                "still_steps_by_position": [sum(r["still_steps" + sfx][i] for r in rows) for i in range(n)],
                "still_share_by_position": [sum(r["still_steps" + sfx][i] for r in rows) / tot if tot else None for i in range(n)],
                "any_still_steps": sum(r["any_still_steps" + sfx] for r in rows),
                "any_still_share": sum(r["any_still_steps" + sfx] for r in rows) / tot if tot else None,
                "episodes_with_any_still": sum(r["any_still_steps" + sfx] > 0 for r in rows)}
    return {"n": n, "positions": "outer end first, inner end last", "episodes_with_turning": len(shares[0]),
            "share_by_position": [mean_ci(s) for s in shares],
            "stand_still": {"overshoot": {"whole_episode": summ(groups["overshoot"]), "from_overshoot_on": summ(groups["overshoot"], True),
                                          "successes": sum(r["success"] for r in groups["overshoot"])},
                            "no_overshoot": {"whole_episode": summ(groups["no_overshoot"]),
                                             "successes": sum(r["success"] for r in groups["no_overshoot"])}},
            "rows": groups}


def label_of(c: dict, ref_rate: float) -> str:
    if c["ci"][0] > ref_rate / 2:
        return "transfers"
    if c["ci"][1] < 0.10:
        return "does not transfer"
    return "partial"


def pct(c) -> str:
    return "n/a" if not c["n"] else f"{c['k']}/{c['n']} ({100 * c['rate']:.1f}%, {100 * c['ci'][0]:.1f} to {100 * c['ci'][1]:.1f})"


def short(c) -> str:
    return "n/a" if not c["n"] else f"{c['k']}/{c['n']} ({100 * c['rate']:.0f}%)"


# ── clips ────────────────────────────────────────────────────────────────────

def clip(n: int, key: str, k: int, text: str, base: str) -> dict:
    """One episode replayed as <base>.gif (2x speed, one frame per 0.4 s). Runs in this process: call it in a Pool of 1."""
    from copush.sim import CONTROL_DT
    from copush.video import VideoRecorder
    _init(n, key, False)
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


def median_pick(eps: list):
    """Lower-middle episode by length, ties to the lowest start id."""
    s = sorted(eps, key=lambda e: (e["steps"], e["id"]))
    return s[(len(s) - 1) // 2] if s else None


def choose_clips(n: int, eps: list, tn: list) -> list:
    out = []
    big = [e for e in eps if tn[e["k"]] > BIG]
    ok = median_pick([e for e in big if e["cooperative"]])
    if ok:
        out.append((ok, "big_turn_success"))
    else:
        bad = sorted((e for e in big if not e["success"]), key=lambda e: (-e["final_overlap"], e["id"]))
        if bad:
            out.append((bad[0], "big_turn_failure"))
    if n == 3:
        st = [e for e in eps if abs(tn[e["k"]]) <= STRAIGHT]
        ok = median_pick([e for e in st if e["cooperative"]])
        if ok:
            out.append((ok, "straight_push_success"))
        else:
            bad = sorted((e for e in st if not e["success"]), key=lambda e: (-e["final_overlap"], e["id"]))
            if bad:
                out.append((bad[0], "straight_push_failure"))
    return out


# ── the run ──────────────────────────────────────────────────────────────────

def run(a) -> int:
    dry = a.dry_run
    ns = [2, 3] if dry and not a.ns else (a.ns or [1, 2, 3, 4, 5])
    tag = f"-{a.tag}" if a.tag else ""
    run_dir = "runs/stage3-scaling/z1" + tag + ("-dry" if dry else "")
    res = os.path.join(run_dir, "results") if dry else f"{E}{tag}/results"
    gdir = os.path.join(run_dir, "gifs_out") if dry else f"{E}{tag}/gifs"
    limit, n_rep = (10, 2) if dry else (None, N_REPLAY)
    if sha256(POLICY) != POLICY_SHA:
        raise SystemExit(f"{POLICY} is not n1 seed 1's pick (sha256 {sha256(POLICY)})")
    log(f"z1 start: policy {POLICY} (n1 seed 1), N {ns}, up to {a.workers} workers (the memory guard may give fewer)"
        + (" (DRY RUN)" if dry else ""))
    out = {"policy": POLICY, "policy_sha256": POLICY_SHA, "machine": S.machine(), "created": time.strftime("%Y-%m-%d"),
           "definitions": {"cooperative": "task success under the 80% rule and every duck at least 1/(2N) of the contact impulse",
                           "turn_needed": "copush.angles.turn_needed_deg, clockwise positive; big turn above +45 degrees",
                           "overshoot": f"the box was within {TOL:.0f} degrees of the target's angle and is later more than {TOL:.0f} past it "
                                        "on the clockwise side",
                           "stand_still_step": "a step in which a duck's command is the stand-still action (forward command under 0.02)",
                           "turning_step": "the box rotates at least 10 degrees per second"},
           "n": {}}
    episodes, clips = [], []
    for n in ns:
        T = {key: turns(n, key) for key in KEYS}
        ks = {key: list(range(len(T[key])))[:limit] for key in KEYS}
        ev = {key: batch(run_dir, n, key, "all", ks[key], a.workers) for key in KEYS}
        ducks = "abcde"[:n]
        held = {d: batch(run_dir, n, "checks", f"hold_{d}", ks["checks"], a.workers) for d in ducks}
        replays, mismatch = [], 0
        if n >= 2:
            for key in TESTS:
                pick = [k for k in ks[key] if T[key][k] > BIG][:n_rep]
                if not pick:
                    continue
                for e in batch(run_dir, n, key, "all", pick, a.workers, plog=True):
                    c = ev[key][e["k"]]
                    same = (e["reason"], e["steps"], e["final_overlap"], e["contact_impulse"]) == (c["reason"], c["steps"], c["final_overlap"], c["contact_impulse"])
                    mismatch += not same
                    replays.append(dict(e, set_key=key))
        pooled = [e for key in TESTS for e in ev[key]]
        pooled_t = [T[key][e["k"]] for key in TESTS for e in ev[key]]
        pb = {b: stats([e for e, t in zip(pooled, pooled_t) if turn_bin(t) == b]) for b in TURN_BIN_NAMES}
        out["n"][str(n)] = {"cooperative_threshold": ev["checks"][0]["cooperative_threshold"], "mass": ev["checks"][0]["mass"],
                            "max_steps": ev["checks"][0]["max_steps"],
                            "sets": {key: {"all": stats(ev[key]), "by_turn_needed": by_turn(ev[key], T[key])} for key in KEYS},
                            "tests_pooled": {"all": stats(pooled), "by_turn_needed": pb},
                            "held_still_checks": {d: stats(held[d]) for d in ducks},
                            "replays": {"episodes": len(replays), "not_identical_to_cache": mismatch},
                            "push": push_and_still(replays, n) if replays else None}
        for key in KEYS:
            for e in ev[key]:
                episodes.append({"n": n, "set": key, "k": e["k"], "id": e["id"], "turn": round(T[key][e["k"]], 2), "reason": e["reason"],
                                 "steps": e["steps"], "task": e["success"], "coop": e["cooperative"], "centre": e["success_centre"],
                                 "fell": any(e["fell"]), "final_overlap": e["final_overlap"], "final_yaw_deg": e["final_yaw_deg"],
                                 "min_share": e["min_contact_share"], "ending": None if e["success"] else ending(e)})
        log(f"n={n} done: tests pooled cooperative {pct(out['n'][str(n)]['tests_pooled']['all']['cooperative'])}; replays {len(replays)}, "
            f"{mismatch} not identical to the cache")
        for e, kind in choose_clips(n, ev["clean"], T["clean"]):
            clips.append((n, e, kind, T["clean"][e["k"]]))
    ref = out["n"].get("2", {}).get("tests_pooled", {}).get("all", {}).get("cooperative")
    for n in ns:
        r = out["n"][str(n)]
        r["label"] = label_of(r["tests_pooled"]["all"]["cooperative"], ref["rate"]) if ref else None
    out["reference_n2_rate"] = ref["rate"] if ref else None
    # clips, one at a time in a pool of 1 (the renderer and the simulator are freed with the worker)
    os.makedirs(S.rp(gdir), exist_ok=True)
    made = S.read_json(os.path.join(gdir, "gifs.json")) or []
    if not made:
        for n, e, kind, t in clips:
            name = f"n{n}_{kind}_start{e['id']:03d}"
            text = f"n1 seed 1 on {n} duck{'s' if n > 1 else ''}, no extra training: {kind.replace('_', ' ')}, turn needed {t:.0f} deg"
            with Pool(1) as p:
                r = p.map(_clip, [(n, "clean", e["k"], text, S.rp(os.path.join(gdir, name)))])[0]
            os.remove(S.rp(os.path.join(gdir, name + ".mp4")))
            same = (r["reason"], r["steps"]) == (e["reason"], e["steps"])
            made.append({"file": name + ".gif", "n": n, "kind": kind, "set": "clean", "id": e["id"], "turn_deg": round(t, 1), "reason": r["reason"],
                         "steps": r["steps"], "final_overlap": r["final_overlap"], "cooperative": r["cooperative"], "same_as_evaluation": same,
                         "kb": round(os.path.getsize(S.rp(os.path.join(gdir, name + ".gif"))) / 1024)})
            log(f"clip {name}: {r['reason']} in {r['steps']} steps, {'same as' if same else 'DIFFERENT FROM'} the evaluation")
        S.write_json(os.path.join(gdir, "gifs.json"), made)
    out["clips"] = made
    S.write_json(os.path.join(res, "results.json"), out)
    S.write_json(os.path.join(res, "episodes.json"), episodes, indent=None)
    write_md(os.path.join(res, "results.md"), out, ns)
    log("FINISHED z1")
    return 0


def write_md(path: str, out: dict, ns: list) -> None:
    L = ["# z1 results: n1 seed 1 on 1 to 5 ducks with no extra training", "",
         f"Policy `{out['policy']}` (sha256 `{out['policy_sha256'][:12]}...`). Made by `scripts/rl/run_z1_zeroshot.py` on {out['created']}. "
         "Counts are successes of episodes, with the rate and its 95% Wilson interval. Cooperative success: the 80% rule and every duck "
         "at least 1/(2N) of the contact impulse. Turn needed: clockwise positive (`copush.angles`).", "",
         "## Clean and L2 test sets pooled (400 starts per N)", "",
         "| N | cooperative success | task success | centre rule | falls | timeouts | tipped or lost | mean steps to success | label (descriptive) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        s = r["tests_pooled"]["all"]
        st = "n/a" if s["steps_to_success_mean"] is None else f"{s['steps_to_success_mean']:.0f} of {r['max_steps']}"
        L.append(f"| {n} | {pct(s['cooperative'])} | {pct(s['task'])} | {pct(s['centre'])} | {short(s['falls'])} | {short(s['timeouts'])} | "
                 f"{short(s['tipped_or_lost'])} | {st} | {r['label']} |")
    L += ["", "## Per set", "", "| N | set | cooperative success | task success | centre rule | falls | timeouts |", "|---|---|---|---|---|---|---|"]
    for n in ns:
        for key in KEYS:
            s = out["n"][str(n)]["sets"][key]["all"]
            L.append(f"| {n} | {key} | {pct(s['cooperative'])} | {pct(s['task'])} | {pct(s['centre'])} | {short(s['falls'])} | {short(s['timeouts'])} |")
    L += ["", "## Cooperative success by turn needed (clean and L2 pooled)", "", "| N | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|"]
    for n in ns:
        b = out["n"][str(n)]["tests_pooled"]["by_turn_needed"]
        L.append(f"| {n} | " + " | ".join(short(b[x]["cooperative"]) for x in TURN_BIN_NAMES) + " |")
    L += ["", "Task success by turn needed (same episodes):", "", "| N | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|"]
    for n in ns:
        b = out["n"][str(n)]["tests_pooled"]["by_turn_needed"]
        L.append(f"| {n} | " + " | ".join(short(b[x]["task"]) for x in TURN_BIN_NAMES) + " |")
    L += ["", "## How big-turn failures end (turn needed above +45, clean and L2 pooled)", "", "| N | big-turn episodes | not a task success | endings |", "|---|---|---|---|"]
    for n in ns:
        s = out["n"][str(n)]["tests_pooled"]["by_turn_needed"]["above +45"]
        ends = ", ".join(f"{k} {v}" for k, v in sorted(s["failure_endings"].items(), key=lambda x: -x[1]))
        L.append(f"| {n} | {s['n']} | {s['n'] - s['task']['k']} | {ends} |")
    L += ["", "## One duck held still (check set, task success; the team should fail)", "", "| N | all ducks active | " +
          " | ".join(f"duck {d.upper()} held" for d in "abcde") + " |", "|---|---|---|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        h = r["held_still_checks"]
        L.append(f"| {n} | {short(r['sets']['checks']['all']['task'])} | " + " | ".join(short(h[d]["task"]) if d in h else "" for d in "abcde") + " |")
    L += ["", "## Push share by position during big turns (replays with the per-step push log)", "",
          "Share of the contact force in steps where the box rotates at least 10 degrees per second, by where the duck stands "
          "(outer end of the turn first), mean over episodes with a 95% interval. Equal pushing would be 1/N each.", "",
          "| N | replays (not identical to the cache) | episodes with turning steps | share by position, outer end to inner end |", "|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        if not r["push"]:
            continue
        sh = "; ".join(f"{100 * c['mean']:.1f}% ({100 * c['lo']:.1f} to {100 * c['hi']:.1f})" for c in r["push"]["share_by_position"] if c["n"])
        L.append(f"| {n} | {r['replays']['episodes']} ({r['replays']['not_identical_to_cache']}) | {r['push']['episodes_with_turning']} | {sh} |")
    L += ["", "## Stand-still use when the box overshoots (same replays)", "",
          "An episode overshoots if the box was within 15 degrees of the target's angle and is later more than 15 degrees past it on the "
          "clockwise side. Counts are steps in which a duck's command is the stand-still action; positions are outer end first.", "",
          "| N | group | episodes (task successes) | steps | steps with any duck standing still | stand-still steps by position | episodes with any |",
          "|---|---|---|---|---|---|---|"]
    for n in ns:
        r = out["n"][str(n)]
        if not r["push"]:
            continue
        ss = r["push"]["stand_still"]
        for name, g, succ in (("overshoot, whole episode", ss["overshoot"]["whole_episode"], ss["overshoot"]["successes"]),
                              ("overshoot, from the overshoot step on", ss["overshoot"]["from_overshoot_on"], ss["overshoot"]["successes"]),
                              ("no overshoot, whole episode", ss["no_overshoot"]["whole_episode"], ss["no_overshoot"]["successes"])):
            anys = "n/a" if not g["steps"] else f"{g['any_still_steps']} ({100 * g['any_still_share']:.1f}%)"
            pos = ", ".join("n/a" if not g["steps"] else f"{k} ({100 * k / g['steps']:.1f}%)" for k in g["still_steps_by_position"])
            L.append(f"| {n} | {name} | {g['episodes']} ({succ}) | {g['steps']} | {anys} | {pos} | {g['episodes_with_any_still']} |")
    if out["clips"]:
        L += ["", "## Clips", "", "| file | N | kind | start | turn needed | ended | steps | same as the evaluation |", "|---|---|---|---|---|---|---|---|"]
        L += [f"| {c['file']} | {c['n']} | {c['kind'].replace('_', ' ')} | {c['id']} | {c['turn_deg']} | {c['reason']} | {c['steps']} | "
              f"{'yes' if c['same_as_evaluation'] else 'NO'} |" for c in out["clips"]]
    os.makedirs(os.path.dirname(S.rp(path)), exist_ok=True)
    with open(S.rp(path), "w") as f:
        f.write("\n".join(L) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tag", default="", help="letters, digits and dashes: keeps this run's results and caches apart from the first z1")
    ap.add_argument("--ns", type=int, nargs="*")
    return run(ap.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
