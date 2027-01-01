#!/usr/bin/env python3
"""tip_eval: how often and how the box tips, measured the same way for any config file (any box shape, any number of
ducks). Evaluation only: nothing is trained and no config, set or earlier result file is written.

    # 1. run every start of a set (one simulator per worker, finished batches are cached, a rerun resumes)
    scripts/rl.sh scripts/rl/tip_eval.py run --config experiments/stage3-scaling/configs/n3.yaml \
        --set experiments/test_sets/stage3_n3_checks.json --controller policy \
        --out runs/stage3-scaling/tip-eval/n3_policy --workers 14 > runs/tip_eval_n3_policy.log 2>&1
    scripts/rl.sh scripts/rl/tip_eval.py run --config <yaml> --set <set json> --controller scripted_toward \
        [--max-steps S] --out <dir> --workers 14 [--limit K]      # S: another step limit than the config's
    # 2. tables (plain python, no numpy, no simulator)
    /usr/bin/python3 scripts/rl/tip_eval.py report --runs <dir> [<dir> ...] [--pair <dir A> <dir B>] --out <md> --json <json>
    # 3. tipping against sliding, from the compiled model of each config
    scripts/rl.sh scripts/rl/tip_eval.py physics --config <yaml> [--config <yaml> ...] [--measured <report json>] --out <md> --json <json>
    # 4. clips
    scripts/rl.sh scripts/rl/tip_eval.py gifs --runs <dir> --rule first_tipped --count 4 --out <dir>

Words. A duck is a simulated MicroDuck robot; N is the number of ducks. A STEP is one controller action, 0.2 s (an
"env step" in scripts/rl/box_tip_probe.py); it is made of 10 control steps of 0.02 s, called SAMPLES here. Tilt is the
angle between the box's own up direction and the world's, the number the environment compares with
`reward.box_tilt_deg` (30 degrees) at the end of every step. Turn needed is `copush.angles.turn_needed_deg` of the
start (clockwise positive), never the box start angle.

A run folder holds run.json (what was run, the definitions, the batch plan), batches/batch_NNN.json (the episode
records of one batch, written when the batch is done; a rerun of the same command skips them; another setting into the
same folder stops) and episodes.json (all records). `report`, `gifs` and `physics --measured` read those.

Controllers (`--controller`): `policy` is a per-duck PPO (proximal policy optimization) policy that sees only itself,
the box and the target with a history of `--history` views (default: the Stage 2 student, n1 seed 1);
`scripted_toward` and `scripted_cart` are copush.scripted_push with that steering sign (nothing learned).

The config is any stage file (`base`, `overrides`), resolved as scripts/rl/scaling_setup.n_cfg resolves the N-duck
ones: copush.experiments.load_stage, the stand-still action on, the duck start noise of the set (none unless the set
file carries `start_noise`), `obs.history_steps` for the policy, `--max-steps` as the step limit. N, the box and the
target come from the config; the starts, the target position used for turn needed and the seeds (episode_seed0 + id)
come from the set. The run stops if the set's N or target position is not the config's.

Definitions (fixed before any run; tests/test_tip_eval.py):
    tilt series        one value per step: the tilt at the end of the step, rounded to 0.01 degrees (`tilt_by_step`).
                       peak_tilt_deg, tipped, propped and rock_deg are read from it. peak_tilt_fine_deg is the largest
                       tilt over the samples (0.02 s), kept next to it.
    tipped             the episode ended `box_tipped`; tip_step is its last step.
    propped            the tilt was at least 15 degrees for at least 10 consecutive steps (2 s) at some time in the
                       episode; propped_first_step is the first step of the first such run.
    tipped_or_propped  either.
    a contact          a contact point between a geom of one duck and the box with a normal force above 0.1 N, read at
                       the end of every sample (so 10 readings per step).
    rock_deg           the median of the tilt series over the steps in which at least one duck had a contact.
    box_speed_mm_step  the median, over the same steps, of the distance the box centre moved in the step (mm).
    push height        the height of a contact point above the floor (m). Per duck: the force-weighted median (the
                       lowest height at which half of the summed normal force is reached) and the maximum, over the
                       contacts of the episode; `_before_tilt`: the same over the samples before the first sample
                       with a tilt above 5 degrees (the whole episode when it never is).
    part share         which duck body part pushes (feet, thighs, hips, trunk, head): its share of the duck's contact
                       impulse on the box over the episode, from the simulator's own sum (every physics substep, no
                       force threshold).
    progress           start distance minus final distance of the box centre to the target centre (m), and as a share
                       of the start distance (scripts/rl/run_scripted_baseline.progress_of).

Statics of tipping against sliding (`physics`; pure helpers `slide_force`, `tip_force`, `critical_height`,
`self_fall_deg`). A rigid box of mass m rests on the floor with friction coefficient mu. Its centre of mass is a
horizontal distance `a` behind its front bottom edge (half the depth for a uniform box) and a height `c` above the
floor. A horizontal force F pushes on the rear face at height h, slowly:
    it slides when                    F >= mu x m x g
    it starts to roll about its front bottom edge when   F x h >= m x g x a,  so  F_tip(h) = m x g x a / h
    it tips before it slides when     F_tip(h) < mu x m x g,  that is  h > h* = a / mu   (the critical height)
    tilted, it falls over by itself past    atan(a / c)   (the centre of mass is over the front edge)
The push is taken as horizontal: friction at the duck's contact can also lift or press down the rear of the box, which
this leaves out. The model numbers are read from the simulator built at the config and reset once (the friction from
the box's contacts with the floor), then the simulator is closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]

import box_tip_probe as P  # noqa: E402  (plain python at import: the tilt, camera and contact helpers, json and paths)
from copush.angles import TURN_BIN_NAMES, turn_bin, turn_needed_deg  # noqa: E402
from copush.cooperation import wilson  # noqa: E402

DEFAULT_POLICY = "runs/stage2-nopartner-n1/s1/best.zip"      # the Stage 2 no-partner student, n1 seed 1 (the z1 policy)
CONTROLLERS = ("policy", "scripted_toward", "scripted_cart")
PROP_TILT_DEG, PROP_STEPS = 15.0, 10          # propped: at least this tilt for at least this many consecutive steps
FORCE_MIN_N = 0.1                             # a duck-box contact counts above this normal force
BEFORE_TILT_DEG = 5.0                         # the "before tilt" push heights stop at the first sample above this
STRAIGHT_DEG = 15.0                           # a straight push: turn needed within this, either way (the -15 to +15 bin)
STRAIGHT_BIN = "-15 to +15"
EARLY_TIP_STEP = 50                           # the report gives the share of tips before this step
GRAVITY = 9.81
ENDINGS = ("success", "timeout", "fall", "box_tipped", "box_lost")
PARTS = ("feet", "thighs", "hips", "trunk", "head")
GIF_MAX_BYTES = 1_500_000
GIF_LADDER = ((5, 360), (4, 320), (3, 280), (2, 240), (1, 200))     # (frames per second, width): the first that fits
GIF_RULES = ("first_tipped", "first_any")
SAME_RUN = ("config", "config_sha256", "set", "set_sha256", "controller", "policy", "policy_sha256", "noise",
            "max_steps_override", "history_steps", "ks", "definitions")
_W: dict = {}

rp, read_json, write_json, log = P.rp, P.read_json, P.write_json, P.log


def definitions() -> dict:
    """The numbers the definitions hang on, stored with every run and checked by the report."""
    return {"step_s": 0.2, "sample_s": 0.02, "propped_tilt_deg": PROP_TILT_DEG, "propped_steps": PROP_STEPS,
            "contact_force_min_n": FORCE_MIN_N, "before_tilt_deg": BEFORE_TILT_DEG,
            "tilt_series": "the tilt at the end of each step, rounded to 0.01 degrees",
            "contact_sampling": "the end of every sample (0.02 s): 10 readings per step"}


# ── pure helpers (no simulator, no numpy; tests/test_tip_eval.py) ─────────────

def propped(tilts, threshold: float = PROP_TILT_DEG, need: int = PROP_STEPS) -> tuple:
    """(propped, first step): True when the tilt is at least `threshold` for at least `need` consecutive steps; the
    step (1 = the first step of the episode) at which the first such run begins, None without one."""
    run = 0
    for i, v in enumerate(tilts):
        run = run + 1 if v >= threshold else 0
        if run >= need:
            return True, i - need + 2
    return False, None


def tilt_fields(tilts: list, reason: str) -> dict:
    """Every tilt field of an episode record, from its tilt series (one value per step) and how it ended."""
    peak = max(tilts) if tilts else None
    prop, first = propped(tilts)
    tipped = reason == "box_tipped"
    over = P.first_over(tilts, BEFORE_TILT_DEG)
    return {"peak_tilt_deg": peak, "peak_tilt_step": None if peak is None else tilts.index(peak) + 1,
            "tipped": tipped, "tip_step": len(tilts) if tipped else None, "propped": prop, "propped_first_step": first,
            "tipped_or_propped": bool(tipped or prop), "tilt_first_over_5_step": None if over is None else over + 1}


def weighted_median(values, weights):
    """The lowest value at which at least half of the summed weight is reached; None without data."""
    pairs = sorted((float(v), float(w)) for v, w in zip(values, weights) if w > 0)
    if not pairs:
        return None
    half, acc = sum(w for _, w in pairs) / 2, 0.0
    for v, w in pairs:
        acc += w
        if acc >= half - 1e-12:
            return v
    return pairs[-1][0]


def quantile(xs, q: float):
    """The q quantile with linear interpolation between the two nearest values (0.5 is the usual median); None if empty."""
    s = sorted(xs)
    if not s:
        return None
    i = (len(s) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


def median(xs):
    return quantile(xs, 0.5)


def slide_force(mu: float, mass: float, g: float = GRAVITY) -> float:
    """The horizontal push at which the box slides: mu x m x g (N)."""
    return mu * mass * g


def tip_force(mass: float, arm: float, h: float, g: float = GRAVITY) -> float:
    """The horizontal push at height h (m) on the rear face at which the box starts to roll about its front bottom
    edge: m x g x arm / h (N), arm = the horizontal distance from the centre of mass to that edge."""
    return mass * g * arm / h


def critical_height(arm: float, mu: float) -> float:
    """The push height above which the box tips before it slides: arm / mu (m)."""
    return arm / mu


def self_fall_deg(arm: float, com_height: float) -> float:
    """The tilt past which the box falls over by itself (its centre of mass is over the front edge): atan(arm / c)."""
    return math.degrees(math.atan2(arm, com_height))


def statics(mass: float, arm: float, com_height: float, mu: float, height: float, g: float = GRAVITY, heights=None) -> dict:
    """The tipping against sliding numbers of one box, and F_tip at a list of push heights (default: every 0.01 m up to
    the top of the box, and the top)."""
    if heights is None:
        heights = [round(0.01 * i, 2) for i in range(1, int(math.floor(height / 0.01 + 1e-9)) + 1)]
        if not heights or abs(heights[-1] - height) > 1e-9:
            heights.append(height)
    fs, hc = slide_force(mu, mass, g), critical_height(arm, mu)
    return {"slide_force_n": fs, "critical_height_m": hc, "critical_height_share_of_box_height": hc / height,
            "a_push_on_the_face_can_tip_it_first": hc < height - 1e-12, "tip_force_at_top_n": tip_force(mass, arm, height, g),
            "self_fall_deg": self_fall_deg(arm, com_height),
            "by_height": [{"h_m": h, "tip_force_n": tip_force(mass, arm, h, g), "tip_over_slide": arm / (mu * h),
                           "tips_first": h > hc + 1e-12} for h in heights]}


def at_height(mass: float, arm: float, mu: float, h, g: float = GRAVITY):
    """The statics at one measured push height: F_tip, its ratio to the sliding force, and which comes first."""
    if h is None or h <= 0:
        return None
    return {"h_m": h, "tip_force_n": tip_force(mass, arm, h, g), "tip_over_slide": arm / (mu * h),
            "tips_first": h > critical_height(arm, mu) + 1e-12}


def pick_gifs(episodes: list, rule: str, count: int) -> list:
    """The clip rule: the first `count` episodes by start id among those with tipped_or_propped (first_tipped), or the
    first `count` by start id whatever happened (first_any)."""
    if rule not in GIF_RULES:
        raise ValueError(f"rule must be one of {GIF_RULES}, got {rule!r}")
    eps = sorted(episodes, key=lambda e: e["id"])
    if rule == "first_tipped":
        eps = [e for e in eps if e["tipped_or_propped"]]
    return eps[:max(0, int(count))]


def gif_name(n: int, controller: str, e: dict) -> str:
    """The clip's file name without its ending: N, controller, start id, turn needed, how it ended, peak tilt."""
    return (f"n{n}_{controller}_id{e['id']:03d}_turn{e['turn']:+.0f}_{e['reason']}_step{e['steps']}_"
            f"peak{e['peak_tilt_deg']:.0f}{'_propped' if e['propped'] else ''}")


def cell(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None, "ci": [lo, hi]}


def pct(c: dict) -> str:
    return "n/a" if not c["n"] else f"{c['k']}/{c['n']} ({100 * c['rate']:.1f}%, {100 * c['ci'][0]:.1f} to {100 * c['ci'][1]:.1f})"


def plan_batches(ks: list, size: int) -> list:
    size = max(1, int(size))
    return [ks[i:i + size] for i in range(0, len(ks), size)]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(rp(path), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(path: str) -> str:
    """A path inside the repo as written from its root (so two machines name a file the same way)."""
    p = os.path.abspath(rp(path))
    return os.path.relpath(p, ROOT) if p.startswith(ROOT + os.sep) else p


# ── the report (plain python) ─────────────────────────────────────────────────

def load_run(run_dir: str) -> tuple:
    """(run.json, episodes sorted by start index) of a run folder, from its batch files (a run in progress loads too)."""
    import glob
    meta = read_json(os.path.join(run_dir, "run.json"))
    if not meta:
        raise SystemExit(f"{run_dir} has no run.json (not a tip_eval run folder)")
    eps, machines = [], []
    for p in sorted(glob.glob(rp(os.path.join(run_dir, "batches", "batch_*.json")))):
        b = json.load(open(p))
        eps += b["episodes"]
        machines.append(json.dumps(b.get("machine"), sort_keys=True))
    meta = dict(meta, machines_seen=len(set(machines)), batch_machine=json.loads(machines[0]) if machines else None)
    return meta, sorted(eps, key=lambda e: e["k"])


def summarize_run(meta: dict, eps: list, label: str = "") -> dict:
    """One row of the report: counts with rates and 95% Wilson intervals, medians, push heights, endings."""
    n = len(eps)
    count = lambda f: cell(sum(1 for e in eps if f(e)), n)                 # noqa: E731
    tips = [e["tip_step"] for e in eps if e["tipped"]]
    straight = [e for e in eps if turn_bin(e["turn"]) == STRAIGHT_BIN]
    flat = lambda key: [v for e in eps for v in e[key] if v is not None]   # noqa: E731
    parts: dict = {}
    for e in eps:
        for k, v in (e.get("part_impulse") or {}).items():
            parts[k] = parts.get(k, 0.0) + v
    tot = sum(parts.values())
    recheck = sum(1 for e in eps if propped(e["tilt_by_step"])[0] != e["propped"])
    secs = [e["perf"]["seconds"] for e in eps]
    return {
        "label": label or os.path.basename(os.path.normpath(meta.get("out", ""))), "run": meta.get("out"),
        "config": meta["config"], "set": meta["set"], "controller": meta["controller"], "policy": meta.get("policy"),
        "n_ducks": meta["n_ducks"], "box_size_m": meta["box"]["size"], "box_mass_kg": meta["box"]["mass"],
        "max_steps": meta["max_steps"], "noise": meta["noise"], "tilt_limit_deg": meta["tilt_limit_deg"],
        "episodes": n, "episodes_expected": len(meta["ks"]), "complete": n == len(meta["ks"]),
        "machines_seen": meta.get("machines_seen"), "machine": meta.get("batch_machine"),
        "definitions_match": meta.get("definitions") == definitions(), "propped_recount_mismatches": recheck,
        "task": count(lambda e: e["task"]), "cooperative": count(lambda e: e["cooperative"]),
        "centre": count(lambda e: e["centre"]), "falls": count(lambda e: e["fell_any"]),
        "tipped": count(lambda e: e["tipped"]), "propped": count(lambda e: e["propped"]),
        "tipped_or_propped": count(lambda e: e["tipped_or_propped"]),
        "peak_tilt_median_deg": median([e["peak_tilt_deg"] for e in eps]),
        "peak_tilt_p90_deg": quantile([e["peak_tilt_deg"] for e in eps], 0.90),
        "rock_median_deg": median([e["rock_deg"] for e in eps if e["rock_deg"] is not None]),
        "box_speed_median_mm_step": median([e["box_speed_mm_step"] for e in eps if e["box_speed_mm_step"] is not None]),
        "tip_step_median": median(tips), "tips_before_step": EARLY_TIP_STEP,
        "tips_early": cell(sum(1 for s in tips if s < EARLY_TIP_STEP), len(tips)),
        "progress_share_median": median([e["progress_share"] for e in eps]),
        "progress_share_median_straight": median([e["progress_share"] for e in straight]), "straight_episodes": len(straight),
        "push_height_typical_m": median(flat("push_height_median_m")),
        "push_height_max_median_m": median(flat("push_height_max_m")),
        "push_height_max_m": max(flat("push_height_max_m"), default=None),
        "push_height_typical_before_tilt_m": median(flat("push_height_median_before_tilt_m")),
        "push_height_max_median_before_tilt_m": median(flat("push_height_max_before_tilt_m")),
        "push_height_max_before_tilt_m": max(flat("push_height_max_before_tilt_m"), default=None),
        "part_share": {k: v / tot for k, v in sorted(parts.items())} if tot > 0 else {},
        "endings": {r: sum(1 for e in eps if e["reason"] == r) for r in list(ENDINGS) + sorted({e["reason"] for e in eps} - set(ENDINGS))},
        "by_turn_needed": {b: {"tipped_or_propped": cell(sum(1 for e in eps if turn_bin(e["turn"]) == b and e["tipped_or_propped"]),
                                                         sum(1 for e in eps if turn_bin(e["turn"]) == b)),
                               "task": cell(sum(1 for e in eps if turn_bin(e["turn"]) == b and e["task"]),
                                            sum(1 for e in eps if turn_bin(e["turn"]) == b))} for b in TURN_BIN_NAMES},
        "seconds_per_episode_median": median(secs), "rss_mb_max": max((e["perf"]["max_rss_mb"] for e in eps), default=None)}


def paired_compare(a_eps: list, b_eps: list) -> dict:
    """Two runs on the same starts (matched by start id): A minus B in the tipped-or-propped rate and in task success,
    per start, with a 95% interval. The interval is the project's paired one: scripts/rl/cooperation_report.paired
    (the mean of the per-start differences, normal approximation, through ci_report.mean_ci), and the exact McNemar
    p-value of ci_report.mcnemar_p on the starts where exactly one of the two has it."""
    from ci_report import mcnemar_p
    from cooperation_report import paired
    A, B = {e["id"]: e for e in a_eps}, {e["id"]: e for e in b_eps}
    ids = sorted(set(A) & set(B))
    out = {"shared_starts": len(ids), "only_in_a": len(A) - len(ids), "only_in_b": len(B) - len(ids), "measures": {}}
    if len(ids) < 2:
        return out
    eps = {"a": [A[i] for i in ids], "b": [B[i] for i in ids]}
    for name in ("tipped_or_propped", "task"):
        p = paired(eps, ("a",), ("b",), lambda e, name=name: float(bool(e[name])))
        a_only = sum(1 for i in ids if A[i][name] and not B[i][name])
        b_only = sum(1 for i in ids if B[i][name] and not A[i][name])
        out["measures"][name] = {"rate_a": sum(bool(A[i][name]) for i in ids) / len(ids),
                                 "rate_b": sum(bool(B[i][name]) for i in ids) / len(ids),
                                 "diff": p["diff"], "ci": p["ci"], "interval_excludes_0": bool(p["interval_excludes_0"]),
                                 # every start gives the same difference: the normal interval has no width and says nothing
                                 "interval_has_no_width": p["ci"][1] - p["ci"][0] < 1e-12,
                                 "a_only": a_only, "b_only": b_only, "both": sum(1 for i in ids if A[i][name] and B[i][name]),
                                 "neither": sum(1 for i in ids if not A[i][name] and not B[i][name]),
                                 "mcnemar_p": mcnemar_p(a_only, b_only)}
    return out


def _f(v, fmt: str = ".1f", scale: float = 1.0, unit: str = "") -> str:
    return "n/a" if v is None else f"{scale * v:{fmt}}{unit}"


def report_lines(rows: list, pairs: list) -> list:
    L = ["# tip_eval report", "",
         f"Made by `scripts/rl/tip_eval.py report` on {time.strftime('%Y-%m-%d')}. One row per run folder. Rates are counts of episodes "
         "with a 95% Wilson interval. A step is one controller action (0.2 s).", ""]
    warn = []
    for r in rows:
        if not r["complete"]:
            warn.append(f"`{r['label']}` is not complete: {r['episodes']} of {r['episodes_expected']} episodes.")
        if (r["machines_seen"] or 0) > 1:
            warn.append(f"`{r['label']}` has batches from {r['machines_seen']} different machines or library versions.")
        if not r["definitions_match"]:
            warn.append(f"`{r['label']}` was run with other definition numbers than this script's.")
        if r["propped_recount_mismatches"]:
            warn.append(f"`{r['label']}`: {r['propped_recount_mismatches']} episodes whose stored `propped` is not what their tilt series gives.")
    if warn:
        L += ["**Read first:**", ""] + [f"- {w}" for w in warn] + [""]
    L += ["## The runs", "", "| run | N | controller | config | set | box (length x depth x height m, kg) | step limit | duck start noise |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        s = r["box_size_m"]
        L.append(f"| {r['label']} | {r['n_ducks']} | {r['controller']} | `{r['config']}` | `{r['set']}` | {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f}, "
                 f"{r['box_mass_kg']:.2f} | {r['max_steps']} | {r['noise']} |")
    L += ["", "## Outcomes", "", "Task success is the 80% rule; cooperative success also needs every duck to carry at least 1/(2N) of the "
          "contact impulse. Falls: any duck counted as fallen. Tipped: the episode ended `box_tipped` (tilt above the limit at the end of a "
          f"step). Propped: tilt at least {PROP_TILT_DEG:.0f} degrees for at least {PROP_STEPS} consecutive steps (2 s).", "",
          "| run | episodes | cooperative success | task success | falls | tipped | propped | tipped or propped |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['label']} | {r['episodes']} | {pct(r['cooperative'])} | {pct(r['task'])} | {pct(r['falls'])} | {pct(r['tipped'])} | "
                 f"{pct(r['propped'])} | {pct(r['tipped_or_propped'])} |")
    L += ["", "## Tilt, tip time and progress", "", "Peak tilt: the largest end-of-step tilt of an episode. Rock: an episode's median tilt over the "
          "steps with a duck in contact. Progress share: the share of the start distance to the target the box covered (negative when it ends "
          f"farther away). Straight: turn needed within {STRAIGHT_DEG:.0f} degrees either way. Medians are over episodes.", "",
          f"| run | peak tilt, median (deg) | peak tilt, 90th percentile | rock, median (deg) | box speed in contact, median (mm per step) | "
          f"tip step, median | tips before step {EARLY_TIP_STEP} | progress share, median | on straight pushes (episodes) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        te = r["tips_early"]
        L.append(f"| {r['label']} | {_f(r['peak_tilt_median_deg'])} | {_f(r['peak_tilt_p90_deg'])} | {_f(r['rock_median_deg'], '.2f')} | "
                 f"{_f(r['box_speed_median_mm_step'])} | {_f(r['tip_step_median'], '.0f')} | "
                 f"{'n/a' if not te['n'] else str(te['k']) + '/' + str(te['n']) + ' (' + format(100 * te['rate'], '.0f') + '%)'} | "
                 f"{_f(r['progress_share_median'], '.1f', 100, '%')} | {_f(r['progress_share_median_straight'], '.1f', 100, '%')} ({r['straight_episodes']}) |")
    L += ["", "## Where the ducks push", "", f"Height above the floor of the duck-box contact points with a normal force above {FORCE_MIN_N} N, read "
          "every 0.02 s. Typical: the median over ducks and episodes of each duck's force-weighted median. Max: each duck's highest contact in an "
          f"episode (its median over ducks and episodes, then the largest of all). Before tilt: only up to the first tilt above {BEFORE_TILT_DEG:.0f} "
          "degrees. Part shares: of the ducks' contact impulse on the box.", "",
          "| run | box height (m) | typical (m) | max: median, largest (m) | before tilt: typical (m) | before tilt: max: median, largest (m) | "
          + " | ".join(PARTS) + " |", "|---|---|---|---|---|---|" + "---|" * len(PARTS)]
    for r in rows:
        ps = r["part_share"]
        L.append(f"| {r['label']} | {r['box_size_m'][2]:.3f} | {_f(r['push_height_typical_m'], '.3f')} | {_f(r['push_height_max_median_m'], '.3f')}, "
                 f"{_f(r['push_height_max_m'], '.3f')} | {_f(r['push_height_typical_before_tilt_m'], '.3f')} | "
                 f"{_f(r['push_height_max_median_before_tilt_m'], '.3f')}, {_f(r['push_height_max_before_tilt_m'], '.3f')} | "
                 + " | ".join(_f(ps.get(k, 0.0) if ps else None, '.0f', 100, '%') for k in PARTS) + " |")
    L += ["", "## How the episodes ended", "", "| run | " + " | ".join(ENDINGS) + " | other |", "|---|" + "---|" * (len(ENDINGS) + 1)]
    for r in rows:
        other = ", ".join(f"{k} {v}" for k, v in r["endings"].items() if k not in ENDINGS and v)
        L.append(f"| {r['label']} | " + " | ".join(str(r["endings"].get(k, 0)) for k in ENDINGS) + f" | {other or '0'} |")
    L += ["", "## Tipped or propped by turn needed", "", "| run | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['label']} | " + " | ".join(
            (lambda c: "n/a" if not c["n"] else f"{c['k']}/{c['n']} ({100 * c['rate']:.0f}%)")(r["by_turn_needed"][b]["tipped_or_propped"])
            for b in TURN_BIN_NAMES) + " |")
    if pairs:
        L += ["", "## Paired comparisons (the same starts, matched by start id)", "",
              "A minus B per start, in percentage points, with the 95% interval of the mean paired difference "
              "(`scripts/rl/cooperation_report.paired`, normal approximation) and the exact McNemar p-value on the starts where only one of the "
              "two has it. Each side is one evaluation, so \"every seed on the same side\" does not apply here.", "",
              "| A | B | shared starts | measure | A | B | A minus B (points) | only A / only B / both / neither | McNemar p | interval excludes 0 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for p in pairs:
            if not p["measures"]:
                L.append(f"| {p['a']} | {p['b']} | {p['shared_starts']} | too few shared starts | | | | | | |")
            for name, m in p["measures"].items():
                L.append(f"| {p['a']} | {p['b']} | {p['shared_starts']} | {name.replace('_', ' ')} | {100 * m['rate_a']:.1f}% | {100 * m['rate_b']:.1f}% | "
                         f"{100 * m['diff']:+.1f} ({100 * m['ci'][0]:+.1f} to {100 * m['ci'][1]:+.1f}) | {m['a_only']} / {m['b_only']} / {m['both']} / "
                         f"{m['neither']} | {m['mcnemar_p']:.4f} | "
                         + ("the interval has no width (every start gives the same difference): read the McNemar p" if m["interval_has_no_width"]
                            else "yes" if m["interval_excludes_0"] else "no: no measurable difference") + " |")
    L += ["", "## Speed and memory of the runs", "", "| run | seconds per episode, median | largest worker size (MB) | machine |", "|---|---|---|---|"]
    for r in rows:
        mc = r["machine"] or {}
        L.append(f"| {r['label']} | {_f(r['seconds_per_episode_median'])} | {_f(r['rss_mb_max'], '.0f')} | {mc.get('machine')} {mc.get('system')}, "
                 f"mujoco {mc.get('mujoco')} |")
    return L


def cmd_report(a) -> int:
    rows, loaded = [], {}
    key = lambda d: os.path.normpath(rp(d))                               # noqa: E731
    dirs = {key(d) for d in list(a.runs) + [d for pr in a.pair or [] for d in pr]}
    # a run's label is its folder name, or its path when two folders share a name
    label = lambda d: os.path.basename(key(d)) if sum(os.path.basename(x) == os.path.basename(key(d)) for x in dirs) == 1 else rel(d)   # noqa: E731
    for d in a.runs:
        meta, eps = load_run(d)
        loaded[key(d)] = (label(d), eps)
        rows.append(summarize_run(dict(meta, out=rel(d)), eps, label(d)))
    pairs = []
    for da, db in a.pair or []:
        for d in (da, db):
            if key(d) not in loaded:
                loaded[key(d)] = (label(d), load_run(d)[1])
        (la, ea), (lb, eb) = loaded[key(da)], loaded[key(db)]
        pairs.append(dict(paired_compare(ea, eb), a=la, b=lb))
    text = "\n".join(report_lines(rows, pairs)) + "\n"
    os.makedirs(os.path.dirname(rp(a.out)) or ".", exist_ok=True)
    with open(rp(a.out), "w") as f:
        f.write(text)
    write_json(a.json, {"created": time.strftime("%Y-%m-%d"), "definitions": definitions(), "rows": rows, "pairs": pairs}, indent=1)
    print(text)
    return 0


# ── the simulator side (one worker, one simulator) ───────────────────────────

def load_cfg(path: str, noise=None, max_steps=None, history=None) -> dict:
    """The resolved config of a stage file, built the way scripts/rl/scaling_setup.n_cfg builds the N-duck ones (the
    same steps for any file): the duck start noise, the step limit, the observation history, the stand-still action on."""
    from copush.experiments import load_stage
    _, cfg = load_stage(path)
    if noise is not None:
        cfg["start_noise"].update(noise)
    if max_steps is not None:
        cfg["env"]["max_steps"] = int(max_steps)
    if history:
        if isinstance(cfg.get("obs"), dict):
            cfg["obs"].update({"history_steps": int(history)})
        else:
            cfg["obs"] = {"history_steps": int(history)}
    cfg["env"]["stand_still"] = {**cfg["env"]["stand_still"], "enabled": True}
    return cfg


def rss_mb() -> float:
    """This process's size in memory now (MB): /proc on Linux, `ps` elsewhere."""
    try:
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6
    except OSError:
        import subprocess
        return int(subprocess.run(["ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True).stdout.strip() or 0) / 1024


def max_rss_mb() -> float:
    """The largest size this process has had (MB), from the system's own count (bytes on macOS, kB on Linux)."""
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024)


def _init(w: dict) -> None:
    import torch
    torch.set_num_threads(1)
    os.chdir(ROOT)
    _W.clear()
    _W.update(w, env=None, act=None, doc=read_json(w["set"]))
    from multiprocessing.util import Finalize
    Finalize(None, _close, exitpriority=10)


def _close() -> None:
    env = _W.get("env")
    if env is not None:
        env.close()
        _W["env"] = None


def _env():
    """This worker's one simulator, built from the run's config file, with the run's controller on it."""
    if _W["env"] is None:
        from copush.env import CoPushEnv
        cfg = load_cfg(_W["config"], noise=_W["noise_values"], max_steps=_W["max_steps_override"], history=_W["history_steps"])
        env = _W["env"] = CoPushEnv(cfg, split="eval")
        c = _W["controller"]
        if c == "policy":
            from stable_baselines3 import PPO
            from copush.decentral import decentral_action
            model = PPO.load(rp(_W["policy"]), device="cpu")
            _W["act"] = lambda obs: decentral_action(model, env.state, False)
        else:
            from copush.scripted_push import ScriptedPush
            _W["act"] = ScriptedPush(env, steer=c.split("_")[1])
    return _W["env"]


def measure(env, act, start: dict, k: int, doc: dict, frame=None) -> dict:
    """One episode with every duck active, and its record. `frame(state)` is called after every sample (clips)."""
    import numpy as np
    import scaling_setup as S
    from run_scripted_baseline import progress_of
    sim, ducks = env.sim, list(env.ducks)
    seed = doc["episode_seed0"] + start["id"]
    hz, hw = {d: array("d") for d in ducks}, {d: array("d") for d in ducks}       # contact heights and normal forces
    cut = {d: None for d in ducks}                    # how many of them came before the first sample above BEFORE_TILT_DEG
    fine = {"peak": 0.0, "touch": False}

    def hook(st, _):
        tilt = st["box"]["tilt_deg"]
        fine["peak"] = max(fine["peak"], tilt)
        if tilt > BEFORE_TILT_DEG and cut[ducks[0]] is None:
            for d in ducks:
                cut[d] = len(hz[d])
        face, left = P.push_axes(st["box"]["position"], st["box"]["yaw"], [st[d]["position"] for d in ducks])
        con = P._box_contacts(sim, face, left)
        for d in ducks:
            for z, f, _part in (con.get(d) or {}).get("points", ()):
                if f > FORCE_MIN_N:
                    hz[d].append(z)
                    hw[d].append(f)
                    fine["touch"] = True
        if frame is not None:
            frame(st)

    t0 = time.time()
    obs, _ = env.reset(seed=seed, options={"box": start})
    built, want = float(sim.m.body_mass[sim.box_body]), float(env.box0["mass"])
    if abs(built - want) > 1e-9:                      # an error, not SystemExit: that would hang the worker pool
        raise RuntimeError(f"the simulator's box is {built} kg but the config says {want} kg")
    tilts, moved, touched = [], [], []
    prev = env.state["box"]["position"]
    env.frame_hook = hook
    try:
        while True:
            a = np.array(act(obs), dtype="float32").reshape(-1)
            fine["touch"] = False
            obs, _, te, tr, info = env.step(a)
            st = env.state
            tilts.append(round(st["box"]["tilt_deg"], 2))
            moved.append(1000.0 * math.dist(st["box"]["position"], prev))
            prev = st["box"]["position"]
            touched.append(fine["touch"])
            if te or tr:
                es = info["episode_stats"]
                break
    finally:
        env.frame_hook = None
    r = S.record(es, start, k)
    d0 = math.hypot(doc["target"]["x"] - start["x"], doc["target"]["y"] - start["y"])
    share = progress_of(start, doc["target"], es["final_dist"])
    parts = {d: env.state["contact"][d]["total_by_part"] for d in ducks}
    tot = {d: sum(parts[d].values()) for d in ducks}
    pooled: dict = {}
    for d in ducks:
        for g, v in parts[d].items():
            pooled[g] = pooled.get(g, 0.0) + v
    rnd = lambda v, nd=4: None if v is None else round(float(v), nd)       # noqa: E731
    head = lambda d: len(hz[d]) if cut[d] is None else cut[d]              # noqa: E731
    r.update(
        seed=seed, turn=round(turn_needed_deg(start, doc["target"]), 3), task=r["success"], centre=r["success_centre"],
        fell_any=any(r["fell"]), built_mass_kg=built, start_dist=round(d0, 4), progress_m=round(share * d0, 4),
        progress_share=round(share, 4), **tilt_fields(tilts, es["reason"]), peak_tilt_fine_deg=round(fine["peak"], 2),
        rock_deg=rnd(median([t for t, c in zip(tilts, touched) if c]), 2),
        box_speed_mm_step=rnd(median([v for v, c in zip(moved, touched) if c]), 3), contact_steps=sum(touched),
        push_height_median_m=[rnd(weighted_median(hz[d], hw[d])) for d in ducks],
        push_height_max_m=[rnd(max(hz[d], default=None)) for d in ducks],
        push_height_median_before_tilt_m=[rnd(weighted_median(hz[d][:head(d)], hw[d][:head(d)])) for d in ducks],
        push_height_max_before_tilt_m=[rnd(max(hz[d][:head(d)], default=None)) for d in ducks],
        push_contacts=[len(hz[d]) for d in ducks], push_contacts_before_tilt=[head(d) for d in ducks],
        part_share_by_duck=[{g: round(v / tot[d], 4) for g, v in sorted(parts[d].items())} if tot[d] > 0 else {} for d in ducks],
        part_impulse={g: round(v, 4) for g, v in sorted(pooled.items())}, tilt_by_step=tilts,
        perf={"seconds": round(time.time() - t0, 2), "rss_mb": round(rss_mb(), 1), "max_rss_mb": round(max_rss_mb(), 1), "pid": os.getpid()})
    return r


def _episode(k: int) -> dict:
    env, doc = _env(), _W["doc"]
    r = measure(env, _W["act"], doc["starts"][k], k, doc)
    _W["count"] = _W.get("count", 0) + 1
    r["perf"]["n"] = _W["count"]                      # this worker's 1st, 2nd, ... episode: the order its memory was read in
    return r


def worker_cfg(meta: dict) -> dict:
    return {k: meta[k] for k in ("config", "set", "controller", "policy", "noise_values", "max_steps_override", "history_steps")}


def cmd_run(a) -> int:
    from multiprocessing import Pool
    os.chdir(ROOT)
    import scaling_setup as S
    from copush.sim import box_half, n_ducks
    from run_scripted_baseline import git_commit
    doc = read_json(a.set)
    if not doc:
        raise SystemExit(f"no set file {a.set}")
    policy = a.policy if a.controller == "policy" else None
    history = a.history if a.controller == "policy" else None
    noise = {"set": doc.get("start_noise") or S.CLEAN_NOISE, "clean": S.CLEAN_NOISE, "L2": S.L2_NOISE}[a.noise]
    noise_name = a.noise if a.noise != "set" else ("the set's start_noise" if doc.get("start_noise") else "none (clean starts: the set has no start_noise)")
    cfg = load_cfg(a.config, noise=noise, max_steps=a.max_steps, history=history)
    target = {**cfg["target"], **cfg["layouts"][cfg["env"]["layout"]]["target"]}       # as copush.env.CoPushEnv builds it
    if n_ducks(cfg) != int(doc.get("n_ducks", n_ducks(cfg))):
        raise SystemExit(f"the set is for {doc['n_ducks']} ducks, the config builds {n_ducks(cfg)}")
    if abs(target["x"] - doc["target"]["x"]) > 1e-9 or abs(target["y"] - doc["target"]["y"]) > 1e-9:
        raise SystemExit(f"the set's target is at ({doc['target']['x']}, {doc['target']['y']}), the config's at ({target['x']}, {target['y']})")
    ks = list(range(len(doc["starts"])))[:a.limit]
    try:
        from copush.memguard import cap_workers
        workers = cap_workers(a.workers)
    except Exception:                                                     # noqa: BLE001
        workers = a.workers
    workers = max(1, min(workers, len(ks)))
    meta = {"config": rel(a.config), "config_sha256": sha256(a.config), "set": rel(a.set), "set_sha256": sha256(a.set),
            "controller": a.controller, "policy": policy, "policy_sha256": sha256(policy) if policy else None,
            "noise": noise_name, "noise_values": noise, "max_steps_override": a.max_steps, "history_steps": history, "ks": ks,
            "definitions": definitions(), "n_ducks": n_ducks(cfg), "box": {"size": [2 * v for v in box_half(cfg)], "mass": float(cfg["box"]["mass"])},
            "set_box": doc.get("box"), "max_steps": int(cfg["env"]["max_steps"]), "tilt_limit_deg": float(cfg["reward"]["box_tilt_deg"]),
            "success_rule": cfg["reward"].get("success_rule", "centre"), "target": target,
            "batches": plan_batches(ks, a.batch_size or 2 * workers), "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "command": " ".join(sys.argv), "git": git_commit()}
    old = read_json(os.path.join(a.out, "run.json"))
    if old:
        diff = [f for f in SAME_RUN if old.get(f) != meta[f]]
        if diff:
            raise SystemExit(f"{a.out}/run.json was made with another {', '.join(diff)}; use a new --out")
        meta = dict(old, resumed=time.strftime("%Y-%m-%d %H:%M:%S"))
    write_json(os.path.join(a.out, "run.json"), meta, indent=1)
    if meta["success_rule"] != "overlap":
        log(f"NOTE: this config ends episodes by the {meta['success_rule']} rule, so `task` is that rule, not the 80% rule")
    if doc.get("box") and (list(doc["box"].get("size") or []) != meta["box"]["size"] or doc["box"].get("mass") != meta["box"]["mass"]):
        log(f"NOTE: the set was built for the box {doc['box']}, this config's box is {meta['box']} (recorded in run.json)")
    path = lambda i: os.path.join(a.out, "batches", f"batch_{i:03d}.json")        # noqa: E731
    todo = [i for i in range(len(meta["batches"])) if not read_json(path(i))]
    log(f"tip_eval run: {meta['controller']} on {meta['n_ducks']} ducks, config {meta['config']}, set {meta['set']}, {len(ks)} starts, "
        f"step limit {meta['max_steps']}, noise {meta['noise']}, {len(todo)} of {len(meta['batches'])} batches to do, {workers} worker(s), out {a.out}")
    if todo:
        pool = Pool(workers, initializer=_init, initargs=(worker_cfg(meta),))
        try:
            for i in todo:
                t0 = time.time()
                eps = sorted(pool.imap_unordered(_episode, meta["batches"][i], chunksize=1), key=lambda e: e["k"])
                write_json(path(i), {"batch": i, "ks": meta["batches"][i], "machine": S.machine(), "workers": workers, "episodes": eps})
                dt = time.time() - t0
                log(f"batch {i + 1}/{len(meta['batches'])}: {len(eps)} episodes, task {sum(e['task'] for e in eps)}, tipped "
                    f"{sum(e['tipped'] for e in eps)}, propped {sum(e['propped'] for e in eps)}, falls {sum(e['fell_any'] for e in eps)}, "
                    f"{dt:.0f} s ({sum(e['perf']['seconds'] for e in eps) / len(eps):.1f} s of simulation per episode), "
                    f"worker size {min(e['perf']['rss_mb'] for e in eps):.0f} to {max(e['perf']['rss_mb'] for e in eps):.0f} MB")
        finally:
            pool.close()
            pool.join()                                                   # workers exit normally and close their simulator
    _, eps = load_run(a.out)
    write_json(os.path.join(a.out, "episodes.json"), eps)
    by_pid: dict = {}
    for e in eps:
        by_pid.setdefault(e["perf"]["pid"], []).append(e)
    for pid, es in sorted(by_pid.items()):                                # is a worker's memory flat over its episodes?
        es = sorted(es, key=lambda e: e["perf"]["n"])
        log(f"worker {pid}: {len(es)} episodes, size after its first {es[0]['perf']['rss_mb']:.0f} MB, after its last {es[-1]['perf']['rss_mb']:.0f} MB; "
            f"largest ever after its first {es[0]['perf']['max_rss_mb']:.0f} MB, after its last {es[-1]['perf']['max_rss_mb']:.0f} MB")
    log(f"FINISHED tip_eval run: {len(eps)} of {len(ks)} episodes, task {sum(e['task'] for e in eps)}, cooperative {sum(e['cooperative'] for e in eps)}, "
        f"tipped {sum(e['tipped'] for e in eps)}, propped {sum(e['propped'] for e in eps)}, tipped or propped {sum(e['tipped_or_propped'] for e in eps)}")
    return 0


# ── physics: the compiled box, tipping against sliding ───────────────────────

def _model_facts(path: str) -> dict:
    """The box as the simulator built at this config holds it. Runs in its own process; the simulator is closed."""
    import mujoco
    import numpy as np
    import torch
    torch.set_num_threads(1)
    os.chdir(ROOT)
    from copush.env import CoPushEnv
    env = CoPushEnv(load_cfg(path), split="eval")
    try:
        env.reset(seed=0)
        sim = env.sim
        m, d, b = sim.m, sim.d, sim.box_body
        geoms = [g for g in range(m.ngeom) if int(m.geom_bodyid[g]) == b]
        pts = []                                           # the corners of every geom of the box body, in the body's frame
        for g in geoms:
            R = np.zeros(9)
            mujoco.mju_quat2Mat(R, m.geom_quat[g])
            R = R.reshape(3, 3)
            c, h = m.geom_aabb[g][:3], m.geom_aabb[g][3:]
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        pts.append(m.geom_pos[g] + R @ (c + h * np.array([sx, sy, sz])))
        pts = np.array(pts)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        com = np.array(m.body_ipos[b], dtype=float)
        Ri = np.zeros(9)
        mujoco.mju_quat2Mat(Ri, m.body_iquat[b])
        Ri = Ri.reshape(3, 3)
        inertia = Ri @ np.diag(m.body_inertia[b]) @ Ri.T   # about the centre of mass, in the body's axes (x = the long axis)
        floor_mu, floor_geoms = [], set()
        for ci in range(d.ncon):
            g1, g2 = int(d.contact.geom[ci][0]), int(d.contact.geom[ci][1])
            other = g2 if g1 in geoms else g1 if g2 in geoms else None
            if other is not None and sim.geom_owner.get(other) is None:
                floor_mu.append(float(d.contact.friction[ci][0]))
                floor_geoms.add(other)
        fl = [g for g in range(m.ngeom) if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE]
        rule = None                                        # MuJoCo's rule for two geoms: the higher priority's, else the larger
        if fl:
            gb, gf = sim.box_geom, fl[0]
            rule = float(m.geom_friction[gb][0] if m.geom_priority[gb] > m.geom_priority[gf] else
                         m.geom_friction[gf][0] if m.geom_priority[gf] > m.geom_priority[gb] else max(m.geom_friction[gb][0], m.geom_friction[gf][0]))
        duck_mu = sorted({round(float(max(m.geom_friction[sim.box_geom][0], m.geom_friction[g][0])), 6) for g in sim.geom_owner})
        mass = float(m.body_mass[b])
        return {"config": rel(path), "n_ducks": env.n_ducks, "machine": __import__("scaling_setup").machine(),
                "size_m": [float(v) for v in (hi - lo)], "box_geom_size_m": [2 * float(v) for v in m.geom_size[sim.box_geom]],
                "box_geoms": len(geoms), "mass_kg": mass, "config_mass_kg": float(env.box0["mass"]),
                "com_body_m": [float(v) for v in com], "com_height_m": float(com[2] - lo[2]),
                "arm_push_plus_y_m": float(hi[1] - com[1]), "arm_push_minus_y_m": float(com[1] - lo[1]),
                "inertia_principal_kg_m2": [float(v) for v in m.body_inertia[b]], "inertia_long_axis_kg_m2": float(inertia[0, 0]),
                "inertia_about_front_bottom_edge_kg_m2": float(inertia[0, 0] + mass * ((hi[1] - com[1]) ** 2 + (com[2] - lo[2]) ** 2)),
                "floor_friction_contacts": sorted(set(round(v, 6) for v in floor_mu)), "floor_contacts": len(floor_mu),
                "floor_friction_by_geom_rule": rule, "box_geom_friction": [float(v) for v in m.geom_friction[sim.box_geom]],
                "floor_geom_friction": [float(v) for v in m.geom_friction[fl[0]]] if fl else None,
                "box_condim": int(m.geom_condim[sim.box_geom]), "duck_box_friction_by_geom_rule": duck_mu,
                "gravity": float(-m.opt.gravity[2]), "tilt_limit_deg": float(env.rcfg["box_tilt_deg"]), "max_steps": int(env.max_steps)}
    finally:
        env.close()


def physics_row(f: dict) -> dict:
    """The statics of one config from its model facts (one entry per push direction when the centre of mass is off centre)."""
    mu_c = f["floor_friction_contacts"]
    mu = mu_c[0] if len(mu_c) == 1 else f["floor_friction_by_geom_rule"]
    src = "the box's floor contacts after a reset" if len(mu_c) == 1 else "MuJoCo's geom rule (no single value among the floor contacts)"
    sides = [("either long face", f["arm_push_plus_y_m"])] if abs(f["arm_push_plus_y_m"] - f["arm_push_minus_y_m"]) < 1e-9 else \
        [("toward the box's +y", f["arm_push_plus_y_m"]), ("toward the box's -y", f["arm_push_minus_y_m"])]
    return dict(f, floor_friction=mu, floor_friction_source=src,
                statics=[dict(statics(f["mass_kg"], arm, f["com_height_m"], mu, f["size_m"][2], f["gravity"]), push=name, arm_m=arm) for name, arm in sides])


def physics_lines(rows: list, measured) -> list:
    L = ["# tip_eval physics: does the box tip before it slides?", "",
         f"Made by `scripts/rl/tip_eval.py physics` on {time.strftime('%Y-%m-%d')}. Every number of the box is read from the simulator built "
         "at the config and reset once (the friction from the box's own contacts with the floor); the simulator is then closed. Statics only: "
         "nothing is simulated.", "",
         "**The formula.** A rigid box of mass m rests on a floor with friction coefficient mu. Its centre of mass is a horizontal distance a "
         "behind its front bottom edge (half the depth for a uniform box) and a height c above the floor. A horizontal force F pushes slowly on "
         "the rear face at height h.", "",
         "- It slides when F >= mu x m x g.",
         "- It starts to roll about its front bottom edge when F x h >= m x g x a, so F_tip(h) = m x g x a / h.",
         "- It tips before it slides when F_tip(h) < mu x m x g, that is when h > h* = a / mu (the critical height).",
         "- Once tilted it falls over by itself past atan(a / c): the centre of mass is then over the front edge.", "",
         "Left out: friction at the duck's contact, which can also lift or press down the rear of the box; several ducks pushing at different "
         "heights; anything dynamic (a kick, a rocking box).", "",
         "## The boxes", "",
         "| config | N | box (length x depth x height m) | mass (kg) | centre of mass height c (m) | a (m) | floor friction mu | slides at (N) | "
         "critical height h* (m) | h* as a share of the box height | tip force at the top edge (N) | falls over by itself past (deg) | "
         "inertia about the long axis (kg m2) |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        s = r["size_m"]
        for st in r["statics"]:
            name = f"`{r['config']}`" + ("" if len(r["statics"]) == 1 else f" (push {st['push']})")
            L.append(f"| {name} | {r['n_ducks']} | {s[0]:.3f} x {s[1]:.3f} x {s[2]:.3f} | {r['mass_kg']:.3f} | {r['com_height_m']:.4f} | {st['arm_m']:.4f} | "
                     f"{r['floor_friction']:.3f} | {st['slide_force_n']:.2f} | {st['critical_height_m']:.4f} | "
                     f"{100 * st['critical_height_share_of_box_height']:.0f}% | {st['tip_force_at_top_n']:.2f} | {st['self_fall_deg']:.1f} | "
                     f"{r['inertia_long_axis_kg_m2']:.6f} |")
    L += ["", "The friction is " + "; ".join(sorted({f"`{r['config']}`: {r['floor_friction_source']} ({r['floor_contacts']} contacts, geom rule "
                                                   f"{r['floor_friction_by_geom_rule']})" for r in rows})) + ".",
          "A critical height above the box height means a horizontal push anywhere on the face slides the box first.", "",
          "## Tip force by push height", "", "F_tip(h) in N, and in brackets its ratio to the sliding force (under 1: the box tips first).", ""]
    for r in rows:
        for st in r["statics"]:
            L += [f"`{r['config']}`" + ("" if len(r["statics"]) == 1 else f", push {st['push']}") + f" (slides at {st['slide_force_n']:.2f} N):", "",
                  "| push height h (m) | " + " | ".join(f"{b['h_m']:.3f}" for b in st["by_height"]) + " |", "|---|" + "---|" * len(st["by_height"]),
                  "| F_tip (ratio) | " + " | ".join(f"{b['tip_force_n']:.2f} ({b['tip_over_slide']:.2f})" for b in st["by_height"]) + " |", ""]
    if measured:
        L += ["## Next to the measured push heights", "",
              "One row per measured run on that config (from a `tip_eval.py report` file). The typical push height is the median over ducks and "
              "episodes of each duck's force-weighted median contact height; \"before tilt\" uses only the contacts before the box first tilts "
              f"above {BEFORE_TILT_DEG:.0f} degrees.", "",
              "| config | run | N | controller | critical height h* (m) | typical push height before tilt (m) | F_tip there (N), ratio to sliding | "
              "which comes first there | typical push height, whole episode (m) | ratio to sliding | tipped or propped |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            for mr in r["measured"]:
                for st in r["statics"]:
                    hb, ha = mr["before"], mr["all"]
                    L.append(f"| `{r['config']}`" + ("" if len(r["statics"]) == 1 else f" (push {st['push']})") + f" | {mr['label']} | {mr['n_ducks']} | "
                             f"{mr['controller']} | {st['critical_height_m']:.4f} | {_f(mr['push_height_typical_before_tilt_m'], '.3f')} | "
                             + ("n/a | n/a" if hb is None else f"{hb[st['push']]['tip_force_n']:.2f}, {hb[st['push']]['tip_over_slide']:.2f} | "
                                f"{'tipping' if hb[st['push']]['tips_first'] else 'sliding'}")
                             + f" | {_f(mr['push_height_typical_m'], '.3f')} | " + ("n/a" if ha is None else f"{ha[st['push']]['tip_over_slide']:.2f}")
                             + f" | {mr['tipped_or_propped']} |")
            if not r["measured"]:
                L.append(f"| `{r['config']}` | no measured run on this config in the report file | | | | | | | | | |")
    return L


def cmd_physics(a) -> int:
    from multiprocessing import Pool
    os.chdir(ROOT)
    rows = []
    for path in a.config:
        with Pool(1) as p:                                 # one config at a time, each in its own process
            rows.append(physics_row(p.apply(_model_facts, (path,))))
        r = rows[-1]
        log(f"{r['config']}: box {r['size_m'][0]:.3f} x {r['size_m'][1]:.3f} x {r['size_m'][2]:.3f} m, {r['mass_kg']:.3f} kg, floor friction "
            f"{r['floor_friction']}, slides at {r['statics'][0]['slide_force_n']:.2f} N, critical height {r['statics'][0]['critical_height_m']:.4f} m")
    measured = read_json(a.measured) if a.measured else None
    if a.measured and not measured:
        raise SystemExit(f"no report file {a.measured}")
    for r in rows:
        r["measured"] = []
        for mr in (measured or {}).get("rows", []):
            if os.path.normpath(mr["config"]) != os.path.normpath(r["config"]):
                continue
            one = lambda h: None if h is None else {st["push"]: at_height(r["mass_kg"], st["arm_m"], r["floor_friction"], h, r["gravity"])   # noqa: E731
                                                    for st in r["statics"]}
            r["measured"].append({"label": mr["label"], "n_ducks": mr["n_ducks"], "controller": mr["controller"],
                                  "push_height_typical_m": mr["push_height_typical_m"],
                                  "push_height_typical_before_tilt_m": mr["push_height_typical_before_tilt_m"],
                                  "push_height_max_m": mr["push_height_max_m"], "tipped_or_propped": pct(mr["tipped_or_propped"]),
                                  "before": one(mr["push_height_typical_before_tilt_m"]), "all": one(mr["push_height_typical_m"])})
    text = "\n".join(physics_lines(rows, measured)) + "\n"
    os.makedirs(os.path.dirname(rp(a.out)) or ".", exist_ok=True)
    with open(rp(a.out), "w") as f:
        f.write(text)
    write_json(a.json, {"created": time.strftime("%Y-%m-%d"), "formula": "slide: mu m g; tip: m g a / h; critical height: a / mu; "
                        "falls over by itself past atan(a / c)", "rows": rows}, indent=1)
    print(text)
    return 0


# ── clips ────────────────────────────────────────────────────────────────────

def to_gif(mp4: str, gif: str) -> dict:
    """<mp4> -> <gif>, with the first (frames per second, width) of GIF_LADDER that keeps it under GIF_MAX_BYTES."""
    import subprocess
    for fps, width in GIF_LADDER:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-filter_complex",
                        f"fps={fps},scale={width}:-2,split[x][y];[x]palettegen=max_colors=32:stats_mode=diff[p];[y][p]paletteuse=dither=none:diff_mode=rectangle",
                        "-loop", "0", gif], check=True)
        size = os.path.getsize(gif)
        if size <= GIF_MAX_BYTES:
            break
    return {"fps": fps, "width": width, "bytes": size, "under_limit": size <= GIF_MAX_BYTES}


def _clip(job) -> dict:
    """One episode replayed as <base>.gif (2x speed, one frame per 0.4 s) with the caption burned in. In a Pool of 1."""
    from copush.sim import CONTROL_DT
    from copush.video import VideoRecorder
    k, caption, base, view = job
    env, doc = _env(), _W["doc"]
    q = env.sim.m.vis
    q.quality.shadowsize, q.quality.offsamples, q.global_.offwidth, q.global_.offheight = 512, 0, 480, 272
    rec = VideoRecorder(env.sim.m, base + ".mp4", fps=5, width=480, height=270)
    every, count = max(1, round(0.4 / CONTROL_DT)), [0]

    def frame(st):
        if count[0] % every == 0:
            if view == "side":                              # the probe's side camera: along the box from its right end
                face, left = P.push_axes(st["box"]["position"], st["box"]["yaw"], [st[d]["position"] for d in env.ducks])
                rec.cam.azimuth, rec.cam.elevation, rec.cam.distance = P.camera_views(face, left)["side"]
            rec.frame(env.sim.d, st, caption + [f"step {env.steps + 1} of {env.max_steps}, box tilt {st['box']['tilt_deg']:.0f} deg"])
        count[0] += 1
    try:
        r = measure(env, _W["act"], doc["starts"][k], k, doc, frame=frame)
    finally:
        rec.close()
    r["gif"] = to_gif(base + ".mp4", base + ".gif")
    os.remove(base + ".mp4")
    return r


def cmd_gifs(a) -> int:
    from multiprocessing import Pool
    os.chdir(ROOT)
    meta, eps = load_run(a.runs)
    picks = pick_gifs(eps, a.rule, a.count)
    n, c = meta["n_ducks"], meta["controller"]
    pool_n = len(eps) if a.rule == "first_any" else sum(e["tipped_or_propped"] for e in eps)
    log(f"tip_eval gifs: rule {a.rule} ({'the first by start id among the tipped or propped episodes' if a.rule == 'first_tipped' else 'the first by start id, whatever happened'}), "
        f"{len(picks)} of the {a.count} asked for ({pool_n} episodes to pick from), view {a.view}, run {a.runs}")
    os.makedirs(rp(a.out), exist_ok=True)
    made = []
    for e in picks:
        name = gif_name(n, c, e)
        caption = [f"N {n}, {c}, start {e['id']}, turn needed {e['turn']:+.0f} deg",
                   f"evaluation: {e['reason']} at step {e['steps']}{', propped' if e['propped'] else ''}, peak tilt {e['peak_tilt_deg']:.0f} deg"]
        with Pool(1, initializer=_init, initargs=(worker_cfg(meta),)) as p:     # the renderer and the simulator go with the worker
            r = p.apply(_clip, ((e["k"], caption, rp(os.path.join(a.out, name)), a.view),))
        same = (r["reason"], r["steps"]) == (e["reason"], e["steps"])
        made.append({"file": name + ".gif", "rule": a.rule, "view": a.view, "n": n, "controller": c, "config": meta["config"], "set": meta["set"],
                     "id": e["id"], "turn_deg": round(e["turn"], 1),
                     "evaluation": {k: e[k] for k in ("reason", "steps", "peak_tilt_deg", "tipped", "propped", "tipped_or_propped")},
                     "replay": {k: r[k] for k in ("reason", "steps", "peak_tilt_deg", "tipped", "propped", "tipped_or_propped")},
                     "same_as_evaluation": same, "same_peak_tilt": r["peak_tilt_deg"] == e["peak_tilt_deg"],
                     "kb": round(r["gif"]["bytes"] / 1024), "fps": r["gif"]["fps"], "width": r["gif"]["width"], "under_limit": r["gif"]["under_limit"]})
        log(f"clip {name}: replay {r['reason']} at step {r['steps']}, peak tilt {r['peak_tilt_deg']:.1f}, {'same as' if same else 'DIFFERENT FROM'} the "
            f"evaluation, {made[-1]['kb']} KB")
    import scaling_setup as S
    write_json(os.path.join(a.out, "gifs.json"), {"rule": a.rule, "asked": a.count, "made": len(made), "candidates": pool_n, "run": rel(a.runs),
                                                  "machine": S.machine(), "evaluation_machine": meta.get("batch_machine"), "clips": made}, indent=1)
    log(f"FINISHED tip_eval gifs: {len(made)} clips, rule {a.rule}, {sum(not m['same_as_evaluation'] for m in made)} not the same as the evaluation")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run", help="every start of a set with all ducks active, one record per episode")
    p.add_argument("--config", required=True, help="a stage file (base + overrides), for example experiments/stage3-scaling/configs/n3.yaml")
    p.add_argument("--set", required=True, help="a start set, for example experiments/test_sets/stage3_n3_checks.json")
    p.add_argument("--controller", required=True, choices=CONTROLLERS)
    p.add_argument("--policy", default=DEFAULT_POLICY, help="the PPO policy file for --controller policy")
    p.add_argument("--history", type=int, default=4, help="obs.history_steps the policy was trained with (the Stage 2 student: 4)")
    p.add_argument("--out", required=True, help="the run folder (git-ignored runs/...)")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--limit", type=int, default=None, help="only the first K starts")
    p.add_argument("--max-steps", type=int, default=None, help="the step limit (default: the config's)")
    p.add_argument("--noise", default="set", choices=("set", "clean", "L2"), help="duck start noise: the set file's (default), none, or L2")
    p.add_argument("--batch-size", type=int, default=0, help="episodes per cached batch (default: 2 x workers)")
    p = sub.add_parser("report", help="the tables of one or more run folders (plain python)")
    p.add_argument("--runs", nargs="+", required=True)
    p.add_argument("--pair", nargs=2, action="append", metavar=("A", "B"), help="a paired comparison of two run folders, A minus B")
    p.add_argument("--out", required=True, help="the Markdown file")
    p.add_argument("--json", required=True, help="the same numbers as JSON")
    p = sub.add_parser("physics", help="tipping against sliding from the compiled model of each config")
    p.add_argument("--config", action="append", required=True)
    p.add_argument("--measured", default=None, help="a report JSON: its push heights are put next to the statics")
    p.add_argument("--out", required=True)
    p.add_argument("--json", required=True)
    p = sub.add_parser("gifs", help="clips of a run's episodes, picked by a fixed rule")
    p.add_argument("--runs", required=True, help="one run folder")
    p.add_argument("--rule", required=True, choices=GIF_RULES)
    p.add_argument("--count", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--view", default="side", choices=("side", "default"), help="side: along the box (shows the roll); default: behind the ducks")
    return ap


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    return {"run": cmd_run, "report": cmd_report, "physics": cmd_physics, "gifs": cmd_gifs}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
