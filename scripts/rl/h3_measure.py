#!/usr/bin/env python3
"""h3 (overlap), step 1: measure how much of the box h1's successes leave outside the target, and what the geometry asks of a push.

    scripts/rl.sh scripts/rl/h3_measure.py geometry            # target vs box footprint, entry direction, centre-to-overlap table (no simulator)
    scripts/rl.sh scripts/rl/h3_measure.py targets             # distances to enter / 80% / 100% and the step-limit check (no simulator)
    scripts/rl.sh scripts/rl/h3_measure.py replay [--sets clean L2]   # replay h1's successes for the box's final pose (ONE worker, one env)
    scripts/rl.sh scripts/rl/h3_measure.py report              # write h1_overlap.json / .md from the replay cache

Writes to experiments/d2-heavybox/h3-overlap/results/: geometry.json, targets.json, h1_overlap.json, h1_overlap.md.
The replay is restart-safe: one JSON line per finished episode in runs/d2-heavybox-h3/h1_overlap_cache/<pick>__<set>.jsonl.
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h1_fill_eval as F1  # noqa: E402  (registers the 200-start heavy sets in run_h1_heavy_finetune)
import run_h1_heavy_finetune as H  # noqa: E402
from copush.overlap import BOX_SIZE, overlap_fraction  # noqa: E402

rp, read_json, write_json = H.rp, H.read_json, H.write_json
E = "experiments/d2-heavybox/h3-overlap"
OUT = os.path.join(E, "results")
CACHE = "runs/d2-heavybox-h3/h1_overlap_cache"
KEYS = list(F1.KEYS)                                                   # clean, noisy, L1, L2
CHECK = H.CHECK
SIZE = (0.40, 0.20)
TY = math.radians(90)
PICKS = ("s1", "s2", "s3")
SPEED_TWO = (0.00831, 0.00714)                                        # m per step: the 20-run mean (SE 0.00070); h1's one run
SPEED_ONE = (0.00390, 0.00307)                                        # m per step: h1's faster duck; the 20-run mean, first 50 steps
LIMIT = 130
THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)


def quant(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}

    def q(p):
        k = (len(xs) - 1) * p
        f = int(k)
        c = min(f + 1, len(xs) - 1)
        return xs[f] + (xs[c] - xs[f]) * (k - f)
    return {"n": len(xs), "min": xs[0], "p10": q(.1), "p50": q(.5), "p90": q(.9), "max": xs[-1], "mean": sum(xs) / len(xs)}


def buckets(xs):
    return {"under_50": sum(x < 0.5 for x in xs), "from_50_to_80": sum(0.5 <= x < 0.8 for x in xs), "over_80": sum(x >= 0.8 for x in xs)}


def ov(x, y, yaw_deg, target):
    return overlap_fraction((x, y), math.radians(yaw_deg), BOX_SIZE, (target["x"], target["y"]), math.radians(target["yaw"]), SIZE)


# ── geometry (a) and (c) ─────────────────────────────────────────────────────

def depth_needed(turn_deg: float, frac: float) -> float:
    """cm the box centre must be inside the zone edge (entering across the zone's depth, centred along its length) for
    `frac` of the footprint to be inside. A box turned turn_deg from the zone's axes."""
    t = {"x": 0.0, "y": 0.0, "yaw": 90.0}
    lo, hi = -0.30, 0.10                                              # centre offset from the zone centre along the depth axis (m): inside = 0.10 - d
    lo_d, hi_d = 0.0, 0.40                                            # find the largest d with overlap >= frac
    if frac >= 1.0:
        frac -= 1e-9
    for _ in range(60):
        mid = (lo_d + hi_d) / 2
        # depth axis = the target's local y = world -x at yaw 90
        if ov(mid, 0.0, 90.0 + turn_deg, t) >= frac:
            lo_d = mid
        else:
            hi_d = mid
    return 100 * (0.10 - lo_d)


def centre_window(turn_deg: float, frac: float, step=0.001):
    """The region of box-centre positions (target frame) that give at least `frac`: extents (cm) along the depth and
    length axes of the zone, and the area (cm^2) as a share of the zone's 800 cm^2 (what the centre rule accepts)."""
    t = {"x": 0.0, "y": 0.0, "yaw": 90.0}
    n = int(0.30 / step)
    cells, dmax, lmax = 0, 0.0, 0.0
    for i in range(-n, n + 1):                                        # x: world x = the depth axis
        for j in range(-n, n + 1):                                    # y: world y = the length axis
            x, y = i * step, j * step
            if ov(x, y, 90.0 + turn_deg, t) >= frac - 1e-9:
                cells += 1
                dmax, lmax = max(dmax, abs(x)), max(lmax, abs(y))
    return {"half_depth_cm": 100 * dmax, "half_length_cm": 100 * lmax, "area_cm2": cells * (100 * step) ** 2,
            "share_of_zone_area": cells * step * step / (SIZE[0] * SIZE[1])}


def cmd_geometry(a) -> int:
    from copush.experiments import load_stage
    _, cfg = load_stage(F1.H.CONFIG)
    size = cfg["target"]["size"]
    out = {"target": {"size_m": size, "yaw_deg": 90, "area_cm2": 100 * 100 * size[0] * size[1] / 100 * 100 / 100},
           "box_footprint_m": list(BOX_SIZE), "sets": {}, "table": {}}
    out["target"]["area_cm2"] = 1e4 * size[0] * size[1]
    out["box_area_cm2"] = 1e4 * BOX_SIZE[0] * BOX_SIZE[1]
    # which zone edge a straight push toward the target centre crosses first, per set
    for key, path in [(k, F1.SET200[k]) for k in KEYS] + [("check", CHECK)]:
        doc = H.load_test_set(path)
        tg = doc["target"]
        depth_edge = length_edge = 0
        ang, yaws = [], []
        for s in doc["starts"]:
            d = math.hypot(s["x"] - tg["x"], s["y"] - tg["y"])
            ux, uy = (s["x"] - tg["x"]) / d, (s["y"] - tg["y"]) / d
            c, sn = math.cos(math.radians(tg["yaw"])), math.sin(math.radians(tg["yaw"]))
            lx, ly = ux * c + uy * sn, -ux * sn + uy * c              # lx along the zone's length (0.40), ly across its depth (0.20)
            if size[0] / 2 / max(abs(lx), 1e-12) < size[1] / 2 / max(abs(ly), 1e-12):
                length_edge += 1
            else:
                depth_edge += 1
            ang.append(math.degrees(math.atan2(abs(lx), abs(ly))))     # 0 = straight across the depth
            yaws.append(abs(((s["yaw"] - tg["yaw"] + 90) % 180) - 90))
        out["sets"][key] = {"n": len(doc["starts"]), "target": tg, "first_edge_crossed_is_a_depth_edge_(0.20_dim)": depth_edge,
                            "first_edge_crossed_is_a_length_edge_(0.40_dim)": length_edge,
                            "push_direction_off_the_depth_axis_deg": quant(ang), "start_box_yaw_error_deg": quant(yaws)}
    for turn in (0.0, 15.0):
        row = {}
        for f in THRESHOLDS:
            row[f"{round(100 * f)}%"] = {"centre_inside_edge_cm": depth_needed(turn, f)}
        out["table"][f"turned_{turn:g}_deg"] = {"inside_edge_cm": row,
                                                 "centre_window_ge_80": centre_window(turn, 0.80)}
    out["table"]["centre_rule_window"] = {"area_cm2": out["target"]["area_cm2"], "share_of_zone_area": 1.0,
                                          "note": "the centre rule accepts any centre inside the zone (inside edge >= 0 cm; overlap can be as low as 25% at a corner, 50% on a long edge)"}
    # the lowest overlap a centre-rule success can have
    t = {"x": 0.0, "y": 0.0, "yaw": 90.0}
    out["lowest_overlap_with_centre_inside"] = {f"turned_{turn:g}_deg": min(
        ov(x / 1000, y / 1000, 90.0 + turn, t) for x in range(-100, 101, 5) for y in range(-200, 201, 5)) for turn in (0.0, 15.0)}
    write_json(os.path.join(OUT, "geometry.json"), out, indent=1)
    print(json.dumps(out, indent=1))
    return 0


# ── targets.json: distances and the step-limit check ─────────────────────────

def dist_to(s, tg, frac):
    """How far the box centre travels, straight toward the target centre, until an aligned box (axes parallel to the zone's)
    has `frac` of its footprint inside (frac 0: until the centre is inside, as h1's entry distance)."""
    d = math.hypot(s["x"] - tg["x"], s["y"] - tg["y"])
    ux, uy = (tg["x"] - s["x"]) / d, (tg["y"] - s["y"]) / d
    if frac == 0:
        return H.target_entry_m(s, tg, SIZE)
    lo, hi = 0.0, d
    if ov(s["x"], s["y"], tg["yaw"], tg) >= frac - 1e-9:
        return 0.0
    t = 0.0
    while t < d:                                                      # coarse scan (1 mm), then bisect the crossing
        if ov(s["x"] + ux * t, s["y"] + uy * t, tg["yaw"], tg) >= frac - 1e-9:
            hi = t
            lo = max(0.0, t - 0.001)
            break
        t += 0.001
    else:
        return d
    for _ in range(40):
        mid = (lo + hi) / 2
        if ov(s["x"] + ux * mid, s["y"] + uy * mid, tg["yaw"], tg) >= frac - 1e-9:
            hi = mid
        else:
            lo = mid
    return hi


def cmd_targets(a) -> int:
    out = {"limit_steps": LIMIT, "speed_two_m_per_step": {"mean_20_runs": SPEED_TWO[0], "se": 0.00070, "h1_single_run": SPEED_TWO[1]},
           "speed_one_m_per_step": {"faster_duck_h1": SPEED_ONE[0], "mean_20_runs_first_50_steps": SPEED_ONE[1]},
           "note": ("distances in metres the box centre travels straight toward the target centre (aligned box) to ENTER (centre inside, as h1), "
                    "reach 80% overlap and reach 100% overlap. Reach = speed x limit."), "sets": {}}
    sets = [(k, F1.SET200[k]) for k in KEYS] + [("check", CHECK)]
    for key, path in sets:
        doc = H.load_test_set(path)
        tg, st = doc["target"], doc["starts"]
        dist = {"enter": [dist_to(s, tg, 0) for s in st], "ov80": [dist_to(s, tg, 0.8) for s in st], "ov100": [dist_to(s, tg, 1.0) for s in st]}
        row = {"n": len(st), "distance_m": {k: quant(v) for k, v in dist.items()}}
        p90 = row["distance_m"]["ov100"]["p90"]
        row["two_ducks"] = {"p90_to_full": p90}
        for nm, sp in (("mean_20_runs", SPEED_TWO[0]), ("h1_single_run", SPEED_TWO[1])):
            row["two_ducks"][nm] = {"speed": sp, "reach_m": sp * LIMIT, "margin_over_p90_full": sp * LIMIT / p90 - 1,
                                    "smallest_limit_for_30pct_margin_steps": math.ceil(1.3 * p90 / sp),
                                    "starts_whose_full_distance_fits_in_the_limit": sum(d <= sp * LIMIT for d in dist["ov100"]),
                                    "margin_over_max_full": sp * LIMIT / max(dist["ov100"]) - 1}
        row["one_duck"] = {nm: {"speed": sp, "reach_m": sp * LIMIT,
                                "starts_that_could_reach_80pct_overlap": sum(d <= sp * LIMIT for d in dist["ov80"]),
                                "starts_that_could_enter": sum(d <= sp * LIMIT for d in dist["enter"]),
                                "starts_that_could_reach_100pct": sum(d <= sp * LIMIT for d in dist["ov100"])}
                           for nm, sp in (("faster_duck_h1", SPEED_ONE[0]), ("mean_20_runs", SPEED_ONE[1]))}
        out["sets"][path] = row
    allp = {nm: max(r["two_ducks"][nm]["smallest_limit_for_30pct_margin_steps"] for r in out["sets"].values()) for nm in ("mean_20_runs", "h1_single_run")}
    out["smallest_limit_for_30pct_margin_over_all_sets"] = allp
    write_json(os.path.join(OUT, "targets.json"), out, indent=1)
    print(json.dumps({p: {"enter": r["distance_m"]["enter"]["p90"], "ov80": r["distance_m"]["ov80"]["p90"], "ov100": r["distance_m"]["ov100"]["p90"],
                          "two": {k: (round(v["margin_over_p90_full"], 3), v["smallest_limit_for_30pct_margin_steps"]) for k, v in r["two_ducks"].items() if isinstance(v, dict)},
                          "one": r["one_duck"]} for p, r in out["sets"].items()}, indent=1))
    print("limit for 30% margin over all sets:", allp)
    return 0


# ── replay (b) ───────────────────────────────────────────────────────────────

def replay_set(key, picks, a) -> None:
    """Replay every h1 task success of `picks` on one set with ONE env (built once, reused with reset())."""
    from copush.env import CoPushEnv
    from test_set import make_act_factory
    old = H.read_json("experiments/d2-heavybox/h1-heavy-finetune/results/episodes_200.json")["heavy200_" + key]
    doc = H.load_test_set(F1.SET200[key])
    starts = {s["id"]: s for s in doc["starts"]}
    cfg = H.set_cfg(F1.SKEY[key], H.CONFIG)                            # h1's own config (the centre rule: nothing new is on)
    assert cfg["reward"]["success_rule"] == "centre" and cfg["reward"]["w_overlap"] == 0.0
    env = CoPushEnv(cfg, split="eval")
    for p in picks:
        path = rp(os.path.join(CACHE, f"{p}__{key}.jsonl"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        done = set()
        if os.path.exists(path):
            done = {json.loads(ln)["id"] for ln in open(path) if ln.strip()}
        todo = [e for e in old[p]["both"] if e["reason"] == "success" and e["id"] not in done]
        if not todo:
            continue
        make = make_act_factory("p", {"path": f"runs/d2-heavybox-h1/{p}/best.zip", "decentral": {"include_partner": True}, "standstill": True})
        t0 = time.time()
        with open(path, "a") as f:
            for e0 in todo:
                s = starts[e0["id"]]
                seed = doc.get("episode_seed0", 10000) + s["id"]
                act = make(env, seed)
                obs, _ = env.reset(seed=seed, options={"box": s})
                while True:
                    obs, _, te, tr, info = env.step(act(obs))
                    if te or tr:
                        break
                es = info["episode_stats"]
                bx, by = env.state["box"]["position"]
                row = {"id": s["id"], "reason": es["reason"], "steps": int(es["steps"]), "match": es["reason"] == e0["reason"] and int(es["steps"]) == e0["steps"],
                       "contact_share_a": None if es["contact_share"]["duck_a"] != es["contact_share"]["duck_a"] else round(es["contact_share"]["duck_a"], 4),
                       "box_final": [round(bx, 5), round(by, 5), round(math.degrees(env.state["box"]["yaw"]), 3)],
                       "final_overlap": es["final_overlap"], "overlap_at_entry": es["overlap_at_centre_entry"], "max_overlap": es["max_overlap"],
                       "final_yaw_error_deg": es["final_yaw_deg"], "final_dist": es["final_dist"]}
                f.write(json.dumps(row) + "\n")
                f.flush()
        print(f"{time.strftime('%H:%M:%S')} replay {p} on {key}: {len(todo)} episodes in {time.time() - t0:.0f} s", flush=True)
    env.close()
    del env
    gc.collect()


def cmd_replay(a) -> int:
    for key in a.sets:
        replay_set(key, PICKS, a)
    return 0


def cmd_report(a) -> int:
    old = H.read_json("experiments/d2-heavybox/h1-heavy-finetune/results/episodes_200.json")
    res = {"cache": CACHE, "sets": {}, "pooled": {}, "mismatches": [], "n_replayed": 0}
    pool = {}
    sets = [k for k in KEYS if any(os.path.exists(rp(os.path.join(CACHE, f"{p}__{k}.jsonl"))) for p in PICKS)]
    for k in sets:
        res["sets"][k] = {}
        for p in PICKS:
            path = rp(os.path.join(CACHE, f"{p}__{k}.jsonl"))
            rows = [json.loads(ln) for ln in open(path) if ln.strip()] if os.path.exists(path) else []
            want = [e for e in old["heavy200_" + k][p]["both"] if e["reason"] == "success"]
            res["n_replayed"] += len(rows)
            bad = [r["id"] for r in rows if not r["match"]]
            res["mismatches"] += [[p, k, i] for i in bad]
            fin = [r["final_overlap"] for r in rows]
            res["sets"][k][p] = {"successes_in_h1_results": len(want), "replayed": len(rows), "final_overlap": quant(fin), **buckets(fin),
                                 "overlap_at_entry": quant([r["overlap_at_entry"] for r in rows if r["overlap_at_entry"] is not None]),
                                 "final_yaw_error_deg": quant([r["final_yaw_error_deg"] for r in rows]), "episodes": rows}
            pool.setdefault("all", []).extend(rows)
            pool.setdefault(p, []).extend(rows)
            pool.setdefault(k, []).extend(rows)
    for name, rows in pool.items():
        fin = [r["final_overlap"] for r in rows]
        res["pooled"][name] = {"final_overlap": quant(fin), **buckets(fin),
                               "overlap_at_entry": quant([r["overlap_at_entry"] for r in rows if r["overlap_at_entry"] is not None]),
                               "final_yaw_error_deg": quant([r["final_yaw_error_deg"] for r in rows])}
    write_json(os.path.join(OUT, "h1_overlap.json"), res, indent=1)
    f2 = lambda q, k: f"{100 * q[k]:.0f}%"                                       # noqa: E731
    L = ["# h1 successes: how much of the box ends up inside the target", "",
         "Replay of every h1 task success (centre rule: the box CENTRE inside, yaw within 15 degrees, both ducks up, held 1 s) of the three picks "
         f"(runs/d2-heavybox-h1/s{{1,2,3}}/best.zip) on the 200-start heavy sets {', '.join(sets)}, deterministic, h1's own config, one worker. "
         f"{res['n_replayed']} episodes replayed; reason and step count differ from `h1-heavy-finetune/results/episodes_200.json` in "
         f"{len(res['mismatches'])} of them. Overlap = share of the box footprint inside the target at the END of the episode (the moment the "
         "success hold finished), by `copush/overlap.py`. 'At entry' = at the moment the centre first came inside.", "",
         "| group | n | min | p10 | median | p90 | mean | under 50% | 50 to 80% | over 80% | median at entry | mean final yaw error (deg) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def row(name, d):
        q, e = d["final_overlap"], d["overlap_at_entry"]
        if not q["n"]:
            return f"| {name} | 0 | | | | | | | | | | |"
        return (f"| {name} | {q['n']} | {f2(q, 'min')} | {f2(q, 'p10')} | {f2(q, 'p50')} | {f2(q, 'p90')} | {f2(q, 'mean')} | {d['under_50']} | "
                f"{d['from_50_to_80']} | {d['over_80']} | {f2(e, 'p50') if e['n'] else ''} | {d['final_yaw_error_deg']['mean']:.1f} |")
    for k in sets:
        for p in PICKS:
            L.append(row(f"seed {p[1]}, {k}", res["sets"][k][p]))
    L.append("| **pooled** | | | | | | | | | | | |")
    for name in ["all"] + list(PICKS) + sets:
        if name in res["pooled"]:
            L.append(row(f"{'ALL' if name == 'all' else ('seed ' + name[1] if name in PICKS else name)} (pooled)", res["pooled"][name]))
    g = read_json(os.path.join(OUT, "geometry.json"))
    if g:
        t0, t15 = g["table"]["turned_0_deg"], g["table"]["turned_15_deg"]
        L += ["", "## Geometry (box 28 x 10 cm, target 40 x 20 cm)", "",
              "The target's long side (40 cm) is along world y and its short side (20 cm) along world x; the box starts with its long axis near world y. "
              "On every start of every set a straight push toward the target centre crosses a SHORT (20 cm) edge first, so the zone's depth, 20 cm, is "
              "the dimension along the push, and the box is 10 cm deep along it when it is square to the zone. The push direction is 12 to 41 degrees "
              "off the depth axis (median about 26).", "",
              "How far inside the zone edge the box centre must be (cm, entering across the depth, centred along the length) for a share of the box to be inside:", "",
              "| share of the box inside | 50% | 60% | 70% | 80% | 90% | 100% |", "|---|---|---|---|---|---|---|"]
        for name, t in (("square to the zone", t0), ("turned 15 degrees", t15)):
            L.append(f"| {name} | " + " | ".join(f"{t['inside_edge_cm'][f'{x}%']['centre_inside_edge_cm']:.1f}" for x in (50, 60, 70, 80, 90, 100)) + " |")
        L += ["", "Region of centre positions that give at least 80% inside (the 'centre window'; the centre rule accepts the whole 800 cm2 zone):", "",
              "| box | depth, centre within (cm of the zone centre) | length, centre within (cm) | area (cm2) | share of the zone |", "|---|---|---|---|---|"]
        for name, t in (("square to the zone", t0), ("turned 15 degrees", t15)):
            w = t["centre_window_ge_80"]
            L.append(f"| {name} | +-{w['half_depth_cm']:.1f} | +-{w['half_length_cm']:.1f} | {w['area_cm2']:.0f} | {100 * w['share_of_zone_area']:.0f}% |")
        lo = g["lowest_overlap_with_centre_inside"]
        L += ["", f"The lowest overlap a box with its centre just inside can have: {100 * lo['turned_0_deg']:.0f}% square to the zone (a corner), "
                  f"{100 * lo['turned_15_deg']:.0f}% turned 15 degrees."]
    open(rp(os.path.join(OUT, "h1_overlap.md")), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("geometry", "targets", "replay", "report"))
    ap.add_argument("--sets", nargs="+", default=["clean", "L2"], choices=KEYS)
    a = ap.parse_args()
    return {"geometry": cmd_geometry, "targets": cmd_targets, "replay": cmd_replay, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
