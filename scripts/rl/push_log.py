#!/usr/bin/env python3
"""Replay heavy-box evaluation episodes with the per-step push log on (copush.pushlog), one at a time, and report who
pushed during turns: the duck on the outer end of the turn or the one on the inner end.

    C=experiments/stage2-nopartner/n1-distill/config.yaml; P=runs/stage2-nopartner-n1/s1/best.zip@own; V=runs/stage2-nopartner-n1/evals
    # 1. the log changes nothing: the first 20 starts of a set, log on, against the cached evaluation (every field)
    MEMGUARD=off scripts/rl.sh scripts/rl/push_log.py identity --config $C --policy $P --label n1_s1 --evals $V --set heavy_clean --n 20 > runs/pushlog_identity.log 2>&1
    # 2. long-turn successes and failures (at most 60 episodes), log kept in <out>/<label>.json
    MEMGUARD=off scripts/rl.sh scripts/rl/push_log.py replay --config $C --policy $P --label n1_s1 --evals $V --out runs/stage2-nopartner-n2/pushlog > runs/pushlog.log 2>&1
    # 3. the tables (reads the log; no simulation)
    scripts/rl.sh scripts/rl/push_log.py report --log runs/stage2-nopartner-n2/pushlog/n1_s1.json --out experiments/stage2-nopartner/n2-turning/diagnosis --name n1_s1

One process, one episode at a time (about 1 GB; its memory is printed every 10 episodes). Every replay is compared with
the cached evaluation of the same start: reason, steps, both success rules, final overlap, contact share.

The sample (fixed here, before any log was looked at): the four 200-start heavy test sets pooled, starts binned by turn
angle (copush.pushlog.start_turn_deg: the clockwise rotation that points the pushing face at the target); from the
above +45 bin 20 successes and 25 failures, from the +15 to +45 bin 10 successes and 5 failures, drawn at random with
--seed (default 0); a bin with fewer episodes gives what it has.

Definitions used by the report (also fixed before looking):
  turning step     an env step (0.2 s) in which the box rotates at least 10 degrees per second (copush.pushlog.TURN_MIN_DPS)
  outer duck       in that step, the duck standing toward the end of the box that swings forward: the left duck in a
                   clockwise turn, the right duck in a counter-clockwise one. Duck A starts on the left
  outer share      the outer duck's contact impulse (force size x time) over an episode's turning steps, divided by both
                   ducks'. 50% = equal. Also given for the part of the force along the box-to-target direction and for
                   the size of the turning moment
  still improving  a timeout whose box angle is more than 15 degrees off at the last step, and that error is more than
                   1 degree smaller than 10 steps (2 s) earlier; "still filling" = the share of the box inside rose by
                   more than 0.02 over the last 10 steps
"""
from __future__ import annotations

import argparse
import json
import math
import os
import resource
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

from copush import pushlog as PL  # noqa: E402

TESTS = ["heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]
PLAN = (("above +45", lambda t: t > 45, 20, 25), ("+15 to +45", lambda t: 15 < t <= 45, 10, 5))
BINS = (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15), ("+15 to +45", lambda t: 15 < t <= 45),
        ("above +45", lambda t: t > 45))
SAME = ("id", "reason", "steps", "success_overlap", "success_overlap_step", "success_centre", "success_centre_step", "final_overlap",
        "max_overlap", "overlap_at_entry", "final_yaw_deg", "contact_share_a", "push_share_a", "contact_impulse", "push_impulse", "fell",
        "final_dist", "min_dist")
TOL, LOOKBACK = 15.0, 10
NEED_MIN_DEG = 15.0            # "the task still needs a turn": the pushing face is at least this far off the bearing to the target


def rss_gb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 ** 3 if sys.platform == "darwin" else 1024 ** 2)


def cached(evals, label, key):
    return json.load(open(os.path.join(ROOT, evals, f"{label}__{key}__both.json")))["episodes"]


def turns(key):
    import run_h3_overlap as R
    from copush.experiments import load_test_set
    doc = load_test_set(R.SETS[key][0])
    return [PL.start_turn_deg(s, doc["target"]) for s in doc["starts"]]


def run_jobs(config, policy, jobs, evals, label):
    """jobs: [(key, k)]. One episode at a time in this process, the push log on. -> episodes (with "set", "turn", "matches_cache")."""
    import run_h3_overlap as R
    R._init(config, push_log=True)
    cache = {key: cached(evals, label, key) for key in {j[0] for j in jobs}}
    tn = {key: turns(key) for key in cache}
    out, t0 = [], time.time()
    for i, (key, k) in enumerate(jobs):
        e = R._episode((policy, key, "both", k))
        c = cache[key][k]
        diff = [f for f in SAME if e.get(f) != c.get(f)]
        e.update(set=key, turn=round(tn[key][k], 3), matches_cache=not diff, differs_in=diff)
        out.append(e)
        if diff:
            print(f"MISMATCH {key} start {e['id']}: " + ", ".join(f"{f} {c.get(f)!r} -> {e.get(f)!r}" for f in diff), flush=True)
        if (i + 1) % 10 == 0 or i + 1 == len(jobs):
            print(f"{i + 1}/{len(jobs)} episodes, {time.time() - t0:.0f} s, peak memory {rss_gb():.2f} GB, "
                  f"{sum(x['matches_cache'] for x in out)} match the cache", flush=True)
    return out


def cmd_identity(a) -> int:
    eps = run_jobs(a.config, a.policy, [(a.set, k) for k in range(a.n)], a.evals, a.label)
    ok = sum(e["matches_cache"] for e in eps)
    print(f"IDENTITY: {ok} of {len(eps)} episodes with the push log on are identical to the cached evaluation (log off) in every compared field "
          f"({', '.join(SAME)}); records per episode equal its steps: {all(len(e['push_log']) == e['steps'] for e in eps)}")
    return 0 if ok == len(eps) else 1


def cmd_replay(a) -> int:
    rng = np.random.default_rng(a.seed)
    pool = [(key, e["k"], t, bool(e["success_overlap"])) for key in TESTS for e, t in zip(cached(a.evals, a.label, key), turns(key))]
    jobs = []
    for name, f, ns, nf in PLAN:
        for want, n in ((True, ns), (False, nf)):
            sel = [(key, k) for key, k, t, ok in pool if f(t) and ok == want]
            pick = rng.choice(len(sel), size=min(n, len(sel)), replace=False)
            jobs += [sel[i] for i in sorted(pick)]
            print(f"{name}, {'successes' if want else 'failures'}: {min(n, len(sel))} of {len(sel)}", flush=True)
    assert len(jobs) <= 60
    eps = run_jobs(a.config, a.policy, jobs, a.evals, a.label)
    os.makedirs(os.path.join(ROOT, a.out), exist_ok=True)
    path = os.path.join(a.out, f"{a.label}.json")
    json.dump({"label": a.label, "policy": a.policy, "config": a.config, "seed": a.seed, "episodes": eps},
              open(os.path.join(ROOT, path), "w"), separators=(",", ":"))
    print(f"wrote {path}: {len(eps)} episodes, {sum(e['matches_cache'] for e in eps)} identical to the cache")
    return 0


# ── report ───────────────────────────────────────────────────────────────────

def mci(xs):
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if not n:
        return None
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    h = 1.96 * sd / math.sqrt(n)
    return {"n": n, "mean": m, "lo": m - h, "hi": m + h, "median": float(np.median(xs)), "over_half": sum(x > 0.5 for x in xs)}


def pct(c) -> str:
    return "none" if c is None else f"{100 * c['mean']:.1f}% ({100 * c['lo']:.1f} to {100 * c['hi']:.1f}), median {100 * c['median']:.1f}%, n {c['n']}"


def a_share(rows, key="force"):
    a = sum(abs(r["ducks"]["duck_a"][key]) for r in rows)
    b = sum(abs(r["ducks"]["duck_b"][key]) for r in rows)
    return a / (a + b) if a + b > 0 else None


def episode_summary(e) -> dict:
    log = e["push_log"]
    err = [abs(r["yaw_error_deg"]) for r in log]
    inside = [x <= TOL for x in err]
    first = next((r["step"] for r, ok in zip(log, inside) if ok), None)
    left_after = first is not None and any(not ok for ok in inside[first:])
    back = log[-1 - LOOKBACK] if len(log) > LOOKBACK else log[0]
    out = {"set": e["set"], "id": e["id"], "turn": e["turn"], "success": bool(e["success_overlap"]), "reason": e["reason"], "fell": e["fell"],
           "steps": e["steps"], "final_overlap": e["final_overlap"], "final_yaw_deg": e["final_yaw_deg"], "matches_cache": e["matches_cache"],
           "angle_first_within_15_step": first, "steps_within_15": sum(inside), "left_the_band_after_entering": bool(left_after),
           "angle_off_at_end": err[-1] > TOL, "angle_drop_last_10": abs(back["yaw_error_deg"]) - err[-1],
           "overlap_rise_last_10": log[-1]["overlap"] - back["overlap"], "dist_drop_last_10": back["dist"] - log[-1]["dist"],
           "max_overlap": max(r["overlap"] for r in log), "turning_steps": sum(r["turn"] is not None for r in log),
           "cw_steps": sum(r["turn"] == "cw" for r in log), "ccw_steps": sum(r["turn"] == "ccw" for r in log),
           "net_rotation_deg": sum(r["yaw_rate_dps"] for r in log) * 0.2}
    for key in ("force", "along", "torque"):
        oi = PL.outer_inner(log, key=key) if key != "along" else PL.outer_inner(
            [dict(r, ducks={d: dict(v, along=max(0.0, v["along"])) for d, v in r["ducks"].items()}) for r in log], key="along")
        out[f"outer_share_{key}"] = None if oi is None else oi["outer_share"]
    out["a_share_cw"] = a_share([r for r in log if r["turn"] == "cw"])          # duck A (left) is the OUTER duck in a clockwise turn
    out["a_share_ccw"] = a_share([r for r in log if r["turn"] == "ccw"])        # ... and the INNER duck in a counter-clockwise one
    out["a_share_straight"] = a_share([r for r in log if r["turn"] is None])
    out["a_share_all"] = a_share(log)
    # ADDED AFTER THE FIRST READ (see the report): the outer end by the turn the task still NEEDS, not by the box's own rotation
    need = [r for r in log if abs(r["aim_deg"]) >= NEED_MIN_DEG]
    o = i = 0.0
    for r in need:
        sign = 1.0 if r["aim_deg"] < 0 else -1.0                                 # a clockwise turn is needed: the left duck is the outer one
        ds = sorted(r["ducks"].values(), key=lambda v: -sign * v["pos"])
        o, i = o + ds[0]["force"], i + ds[-1]["force"]
    out["need_steps"] = len(need)
    out["outer_share_needed"] = o / (o + i) if o + i > 0 else None
    return out


def cmd_report(a) -> int:
    doc = json.load(open(os.path.join(ROOT, a.log)))
    S = [episode_summary(e) for e in doc["episodes"]]
    bin_of = lambda t: next(n for n, f in BINS if f(t))                      # noqa: E731
    L = [f"# Push by position during turns: {a.name}", "",
         f"Written by `scripts/rl/push_log.py report` from `{a.log}` ({len(S)} replayed episodes of `{doc['policy']}`, sample seed {doc['seed']}; "
         f"{sum(s['matches_cache'] for s in S)} of {len(S)} replays identical to the cached evaluation). The sample and every definition were "
         "fixed in the script before any log was read: a turning step is a 0.2 s step in which the box rotates at least 10 degrees per second; "
         "the outer duck is the one toward the end of the box that swings forward (the left duck in a clockwise turn); a duck's share is its "
         "contact impulse (force size x time) over those steps divided by both ducks'. 50% means the two pushed equally. Means with a normal "
         "95% interval over episodes.", "",
         "## Outer duck's share of the pushing during turning steps", "",
         "| episodes | turning steps per episode (mean) | outer share, contact force | outer share, force along box-to-target | outer share, turning moment | "
         "episodes where the outer duck did more (contact force) |", "|---|---|---|---|---|---|"]
    groups = [("all replayed", S), ("successes", [s for s in S if s["success"]]), ("failures", [s for s in S if not s["success"]])]
    groups += [(f"{n}, {'successes' if ok else 'failures'}", [s for s in S if bin_of(s["turn"]) == n and s["success"] == ok])
               for n in ("+15 to +45", "above +45") for ok in (True, False)]
    out = {"n": len(S), "identical": sum(s["matches_cache"] for s in S), "groups": {}, "episodes": S}
    for name, g in groups:
        c = {k: mci([s[f"outer_share_{k}"] for s in g]) for k in ("force", "along", "torque")}
        out["groups"][name] = {"n": len(g), **c, "turning_steps_mean": float(np.mean([s["turning_steps"] for s in g])) if g else None}
        f = c["force"]
        L.append(f"| {name} ({len(g)}) | {out['groups'][name]['turning_steps_mean']:.1f} | {pct(c['force'])} | {pct(c['along'])} | {pct(c['torque'])} | "
                 + (f"{f['over_half']} of {f['n']}" if f else "none") + " |" if g else f"| {name} (0) | none | none | none | none | none |")
    L += ["", "## The same question per duck: duck A's share of the contact force by what the box is doing", "",
          "Duck A stands on the left, so it is the outer duck in a clockwise turn and the inner duck in a counter-clockwise turn. If the outer "
          "duck pushes harder, duck A's share is higher in clockwise steps than in counter-clockwise steps.", "",
          "| episodes | clockwise steps (A outer) | counter-clockwise steps (A inner) | steps with no turn | whole episode | clockwise minus counter-clockwise, same episode |",
          "|---|---|---|---|---|---|"]
    for name, g in groups[:3]:
        d = mci([s["a_share_cw"] - s["a_share_ccw"] for s in g if s["a_share_cw"] is not None and s["a_share_ccw"] is not None])
        out["groups"][name]["a_share"] = {k: mci([s[f"a_share_{k}"] for s in g]) for k in ("cw", "ccw", "straight", "all")}
        out["groups"][name]["a_share"]["cw_minus_ccw"] = d
        c = out["groups"][name]["a_share"]
        L.append(f"| {name} ({len(g)}) | {pct(c['cw'])} | {pct(c['ccw'])} | {pct(c['straight'])} | {pct(c['all'])} | "
                 + ("none" if d is None else f"{100 * d['mean']:+.1f} points ({100 * d['lo']:+.1f} to {100 * d['hi']:+.1f}), n {d['n']}") + " |")
    L += ["", "## Added after the first read: the outer duck by the turn the task still needs", "",
          "The first table calls a duck outer by the box's own rotation, and a box turns toward the side that pushes less, so that table is partly "
          "true by mechanics: it cannot by itself show a learned split. This second measure was added after the first table was read (so it "
          f"is not pre-set). A step counts when the pushing face is at least {NEED_MIN_DEG:.0f} degrees off the bearing to the target; the outer duck is "
          "the one on the outside of the turn that would point the face at the target, whichever way the box is actually moving.", "",
          "| episodes | such steps per episode (mean) | outer duck's share of the contact force | episodes where the outer duck did more |", "|---|---|---|---|"]
    for name, g in groups:
        c = mci([s["outer_share_needed"] for s in g])
        out["groups"][name]["needed"] = {"share": c, "steps_mean": float(np.mean([s["need_steps"] for s in g])) if g else None}
        if g:
            L.append(f"| {name} ({len(g)}) | {out['groups'][name]['needed']['steps_mean']:.1f} | {pct(c)} | " + (f"{c['over_half']} of {c['n']}" if c else "none") + " |")
    L += ["", "## What the box angle did in the replayed failures", "",
          "| turn angle | failures replayed | timeouts | falls | angle came within 15 degrees at some point | first step it did: median (10th to 90th) | "
          "then left the 15-degree band again | angle off at the last step | of those, still improving | share inside still rising at the end | "
          "net box rotation, deg: median (negative = clockwise) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    out["failures"] = {}
    for n in ("+15 to +45", "above +45", "both bins"):
        g = [s for s in S if not s["success"] and (n == "both bins" or bin_of(s["turn"]) == n)]
        if not g:
            continue
        to = [s for s in g if s["reason"] == "timeout" and not s["fell"]]
        ent = [s for s in g if s["angle_first_within_15_step"] is not None]
        off = [s for s in to if s["angle_off_at_end"]]
        imp = [s for s in off if s["angle_drop_last_10"] > 1.0]
        fill = [s for s in to if s["overlap_rise_last_10"] > 0.02]
        fs = [s["angle_first_within_15_step"] for s in ent]
        q = [float(np.percentile(fs, p)) for p in (50, 10, 90)] if fs else None
        out["failures"][n] = {"n": len(g), "timeouts": len(to), "falls": sum(s["fell"] for s in g), "entered": len(ent), "first_step_q50_10_90": q,
                              "left_again": sum(s["left_the_band_after_entering"] for s in ent), "timeouts_angle_off_at_end": len(off),
                              "of_those_still_improving": len(imp), "timeouts_overlap_still_rising": len(fill),
                              "net_rotation_median": float(np.median([s["net_rotation_deg"] for s in g]))}
        L.append(f"| {n} | {len(g)} | {len(to)} | {sum(s['fell'] for s in g)} | {len(ent)} | " + ("none" if q is None else f"{q[0]:.0f} ({q[1]:.0f} to {q[2]:.0f})")
                 + f" | {out['failures'][n]['left_again']} of {len(ent)} | {len(off)} of {len(to)} timeouts | {len(imp)} of {len(off)} | {len(fill)} of {len(to)} timeouts | "
                 f"{out['failures'][n]['net_rotation_median']:.0f} |")
    ok = [s for s in S if s["success"]]
    if ok:
        fs = [s["angle_first_within_15_step"] for s in ok if s["angle_first_within_15_step"] is not None]
        L += ["", f"For comparison, the {len(ok)} replayed successes: the angle first came within 15 degrees at step {np.median(fs):.0f} (median; "
              f"10th to 90th {np.percentile(fs, 10):.0f} to {np.percentile(fs, 90):.0f}), {sum(s['left_the_band_after_entering'] for s in ok)} of {len(ok)} "
              f"left the band again before succeeding, and they ended at step {np.median([s['steps'] for s in ok]):.0f} (median)."]
    os.makedirs(os.path.join(ROOT, a.out), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, a.out, f"push_by_position_{a.name}.json"), "w"), indent=1)
    open(os.path.join(ROOT, a.out, f"push_by_position_{a.name}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("identity", "replay"):
        p = sub.add_parser(name)
        p.add_argument("--config", required=True)
        p.add_argument("--policy", required=True, help="model path with its view tags, e.g. runs/x/best.zip@own")
        p.add_argument("--label", required=True, help="the policy's label in the cached evaluations, e.g. n1_s1")
        p.add_argument("--evals", required=True, help="folder of cached evaluations (<label>__<set>__both.json)")
    sub.choices["identity"].add_argument("--set", default="heavy_clean")
    sub.choices["identity"].add_argument("--n", type=int, default=20)
    sub.choices["replay"].add_argument("--out", required=True)
    sub.choices["replay"].add_argument("--seed", type=int, default=0)
    p = sub.add_parser("report")
    p.add_argument("--log", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--name", required=True)
    a = ap.parse_args()
    return {"identity": cmd_identity, "replay": cmd_replay, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
