"""Shared logic of the episode review tool (scripts/review/serve.py, scripts/review/summarize.py).

Standard library only, so the tests and the summary run without the simulator.

    find_results     a run name (+ policy name) -> the per-episode results file an evaluation wrote
    load_episodes    that file -> one normalized record per episode (missing fields become None)
    group_of         success / failure / suspicious, with the reasons an episode is suspicious
    sample           an even, seeded sample over the three groups
    Session          the label file: experiments/<run>/reviews/<reviewer>_<date>.json, saved after every label
    human_verdicts   the two answers (Q1 in the target? Q2 who pushed?) -> the human's task and cooperative verdicts
    ClipRecorder     the per-frame data of a replayed clip (forces split along and across the box-to-target line,
                     poses, distances) that the page draws as bars, timeline and outlines
    summarize        agreement of the labels with the metric (Wilson 95% intervals), reasons, disagreements

Two results formats are read:
    rendezvous   scripts/rl/rendezvous_eval.py results.json: {"rendezvous": policy, "set": ..., "episodes": [..]}
    push         scripts/rl/compare_policies.py comparison.json: {"test_set", "config", "episodes": {policy: [..]}}
"""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import json
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from copush import cooperation  # noqa: E402  (the definition of cooperative success; standard library only)

Q1_ANSWERS = ("yes", "no", "unclear")                                   # Did the box end up in the target?
Q2_ANSWERS = ("both", "mostly_a", "mostly_b", "neither", "unclear")      # Who pushed?
VERDICTS = ("real_success", "fake_success", "real_failure", "unclear")  # the old buttons: read from old label files only
LABEL_VERSION = 2          # the session file format: Q1 / Q2 answers (version 1 had the verdict buttons)
REASONS = ("one_duck_idle", "box_lost", "duck_fell", "overshoot", "wrong_side", "collision", "hovering", "stuck", "other")
GROUPS = ("success", "failure", "suspicious")
COOP_MIN = cooperation.DEFAULT_THRESHOLD   # used when configs/copush.yaml does not say (metrics.cooperative_share)
COOP_SOURCES = ("contact_impulse", "contact_share", "recorded_flag", "push_share", "none")
COOP_SOURCE_TEXT = {"contact_impulse": "contact impulse of each duck (the results file's contact_impulse)",
                    "contact_share": "contact share (the results file's contact_share_a)",
                    "recorded_flag": "a cooperative flag the file recorded (no impulse or share fields)",
                    "push_share": "FALLBACK: push share only (an old file without contact-impulse fields)",
                    "none": "none (no task result or no share in the file)"}
LATE_FRAC = 0.10           # "late": success within the last 10% of the time limit
DOCK_TOL = {"pos_cm": 3.0, "yaw_deg": 15.0}   # the handoff tolerance (scripts/rl/rendezvous_eval.py)
DOCK_EDGE = 0.90           # "docking just inside tolerance": an error at or above 90% of its tolerance
MAX_STEPS = 100            # env.max_steps, the push time limit, when the results file does not carry it
SEED0 = 10000              # env.heldout_seeds[0], the first evaluation seed, when the results file does not carry it
RESULT_NAMES = ("results.json", "comparison.json", "test_set.json")


def repo_path(p: str, root: str = ROOT) -> str:
    return p if os.path.isabs(p) else os.path.join(root, p)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def sha256_file(path: str):
    if not path or not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wilson(k: int, n: int):
    """95% Wilson interval for k of n: copush.cooperation.wilson, kept inside 0..1."""
    lo, hi = cooperation.wilson(k, n)
    return (lo, hi) if n == 0 else (max(0.0, lo), min(1.0, hi))


# ── finding and reading a run's per-episode results ──────────────────────────

def run_dirs(run: str, root: str = ROOT) -> list:
    """Folders that can belong to a run name: runs/<run>, runs/*-<run>, and experiments/**/<run>."""
    out = []
    for base in ("runs", "experiments"):
        b = os.path.join(root, base)
        direct = os.path.join(b, run)
        if os.path.isdir(direct):
            out.append(direct)
        if "/" in run:
            continue
        for depth in ("*", "*/*", "*/*/*"):
            for d in sorted(glob.glob(os.path.join(b, depth))):
                name = os.path.basename(d)
                if os.path.isdir(d) and d not in out and (name == run or name.endswith("-" + run)):
                    out.append(d)
    return out


def experiment_dir(run: str, root: str = ROOT) -> str:
    """Where a run's reviews go: the existing experiments/**/<run> folder, else experiments/<run>."""
    for d in run_dirs(run, root):
        if os.path.relpath(d, root).split(os.sep)[0] == "experiments":
            return d
    return os.path.join(root, "experiments", run)


def _policy_in(doc: dict, path: str, policy: str):
    """The name under which `policy` appears in a results file, or None."""
    eps = doc.get("episodes") if isinstance(doc, dict) else None
    if isinstance(eps, dict):
        for name in eps:
            if not policy or norm(name) == norm(policy):
                return name
        return None
    if isinstance(eps, list):
        if not policy:
            return ""
        where = [os.path.basename(os.path.dirname(path))] + str(doc.get("rendezvous") or doc.get("policy") or "").split("/")
        return policy if any(norm(w) in (norm(policy), norm("eval_" + policy)) for w in where) else None
    return None


def find_results(run: str, policy: str, root: str = ROOT) -> str:
    """The per-episode results file of `run` for `policy` (for example r6-dock-payout, s1)."""
    hits = []
    for d in run_dirs(run, root):
        for depth in ("", "*", "*/*", "*/*/*"):
            for name in RESULT_NAMES:
                for p in sorted(glob.glob(os.path.join(d, depth, name))):
                    try:
                        doc = json.load(open(p))
                    except (OSError, ValueError):
                        continue
                    if _policy_in(doc, p, policy) is not None and p not in hits:
                        hits.append(p)
    if not hits:
        raise SystemExit(f"no per-episode results found for run '{run}', policy '{policy}' under runs/ or experiments/; "
                         "pass the file with --results")
    # an eval of the whole test set beats smaller ones (checkpoint selection, reselects): prefer the shallowest path
    best = min(len(os.path.relpath(p, root).split(os.sep)) for p in hits)
    top = [p for p in hits if len(os.path.relpath(p, root).split(os.sep)) == best]
    if len(top) > 1:
        raise SystemExit("several results files match; pick one with --results:\n  "
                         + "\n  ".join(os.path.relpath(p, root) for p in top))
    return top[0]


def _num(x):
    return None if x is None or (isinstance(x, float) and x != x) else x


def _total(x):
    """A count that may be a number, a bool, or a per-duck dict."""
    if x is None:
        return None
    if isinstance(x, dict):
        return sum(int(v) for v in x.values() if v is not None)
    return int(x)


def config_threshold(root: str = ROOT) -> float:
    """metrics.cooperative_share of configs/copush.yaml (default 0.25), through copush.cooperation.threshold_of."""
    path = os.path.join(root, "configs", "copush.yaml")
    try:
        text = open(path).read()
    except OSError:
        return COOP_MIN
    try:
        import yaml
        return cooperation.threshold_of(yaml.safe_load(text))
    except ImportError:                                   # plain python3 without PyYAML: read the one line
        m = re.search(r"^\s+cooperative_share:\s*([0-9.]+)", text, re.M)
        return float(m[1]) if m else COOP_MIN


def _num_or_none(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else None


def coop_of(r: dict, task, share_push, threshold: float):
    """-> (cooperative success, where it came from) for one episode record.

    In order: the per-duck contact impulses (contact_impulse), duck A's contact share (contact_share_a) when the file
    has no impulses, a cooperative flag the file recorded, and only for old files that have none of these the push
    share (push_share_a). The test itself is copush.cooperation.is_cooperative (threshold from the config).
    """
    ci = r.get("contact_impulse")
    if isinstance(ci, (list, tuple)) and len(ci) == 2:      # [duck_a, duck_b], as the heavy-box evaluation writes it
        ci = {"duck_a": ci[0], "duck_b": ci[1]}
    if isinstance(ci, dict) and _num_or_none(ci.get("duck_a")) is not None and _num_or_none(ci.get("duck_b")) is not None:
        share, src = cooperation.share_a(ci["duck_a"], ci["duck_b"]), "contact_impulse"
    elif "contact_share_a" in r:
        share, src = _num_or_none(r["contact_share_a"]), "contact_share"
    else:
        flag = next((bool(r[f]) for f in ("coop_success", "cooperative_success", "coop", "cooperative") if r.get(f) is not None), None)
        if flag is not None:
            return flag, "recorded_flag"
        share, src = share_push, "push_share"
        if share is None and "push_share_a" not in r:
            return (False if task is False else None), "none"
    if task is None:
        return None, src
    return cooperation.is_cooperative(task, share, threshold), src


def nested_layout(doc) -> bool:
    """True for a results file laid out {set: {policy: {mode: [episodes]}}} (no top-level "episodes")."""
    return (isinstance(doc, dict) and "episodes" not in doc and bool(doc)
            and all(isinstance(v, dict) and v and all(isinstance(p, dict) for p in v.values()) for v in doc.values()))


def _select_nested(doc: dict, policy: str, set_key, mode):
    """-> (policy name, rows, mode) of a {set: {policy: {mode: [..]}}} file; the set must be named."""
    if set_key not in doc:
        raise SystemExit(f"this results file holds several sets; pick one with --result-set: {', '.join(doc)}")
    pols = doc[set_key]
    name = next((k for k in pols if norm(k) == norm(policy)), None)
    if name is None:
        raise SystemExit(f"set '{set_key}' has no policy '{policy}'; it has {', '.join(pols)}")
    modes = pols[name]
    mode = mode or ("both" if "both" in modes else next(iter(modes)))
    if mode not in modes:
        raise SystemExit(f"policy '{name}' has no mode '{mode}' in set '{set_key}'; it has {', '.join(modes)}")
    return name, modes[mode], mode


def load_episodes(path: str, policy: str = "", coop_min=None, max_steps=None, seed0=None, set_key=None, mode=None,
                  seed_by: str = "index") -> dict:
    """-> {"format", "policy", "policy_file", "set", "config", "seed0", "max_steps", "episodes": [..]}.

    Every episode: i (position in the set), start_id, episode_seed, task_success, coop_success, coop_source (where the
    cooperative result came from, see coop_of), push_share_a, steps,
    reason, falls, collisions, start_type, arrived, dock (worst position and heading error at handoff) and raw (the
    record as written). A field the results file lacks is None; nothing here assumes a field exists.

    Three layouts: rendezvous ({"episodes": [..]}), push ({"episodes": {policy: [..]}}) and, with `set_key` and `mode`,
    {set: {policy: {mode: [..]}}} (the heavy-box evaluation). The episode seed is seed0 + the position in the set
    (`seed_by="index"`) or seed0 + the start id (`seed_by="id"`, for sets whose ids are not 0, 1, 2 ...).
    """
    doc = json.load(open(path))
    coop_min = config_threshold() if coop_min is None else coop_min
    if seed_by not in ("index", "id"):
        raise SystemExit("seed_by must be 'index' or 'id'")
    selected = None
    if nested_layout(doc):
        pname, nrows, mode = _select_nested(doc, policy, set_key, mode)
        selected = {"set": set_key, "mode": mode}
        doc = {"episodes": {pname: nrows}}
    name = _policy_in(doc, path, policy)
    if name is None:
        have = list(doc["episodes"]) if isinstance(doc.get("episodes"), dict) else "(one policy, not named like that)"
        raise SystemExit(f"{path} has no episodes for policy '{policy}'; it has {have}")
    eps = doc["episodes"]
    rendezvous = isinstance(eps, list)
    rows = eps if rendezvous else eps[name]
    # the episode seed is seed0 + position in the set; both evaluations start at the first held-out seed (10000)
    seed0 = doc.get("episode_seed0") or seed0 or SEED0
    limit = max_steps or doc.get("max_steps") or MAX_STEPS
    out = []
    for k, r in enumerate(rows):
        i = r.get("i", k)
        share = _num(r.get("push_share_a"))
        if "push_success" in r:
            task = bool(r["push_success"])
        elif "reason" in r or "push_reason" in r:
            task = (r.get("reason") or r.get("push_reason")) == "success"
        elif "success" in r:
            task = bool(r["success"])
        elif "arrived" in r:                       # a rendezvous-only evaluation: arriving is the task
            task = bool(r["arrived"])
        else:
            task = None
        coop, coop_src = coop_of(r, task, share, coop_min)
        fell = [r[f] for f in ("fell", "fell_rv") if f in r]
        reason = r.get("reason") or r.get("push_reason")
        falls = None if not fell and reason is None else int(any(_total(f) for f in fell) or reason == "fall")
        hits = [_total(r[f]) for f in ("hit_box", "hit_ducks", "collisions") if r.get(f) is not None]
        pe, ye = r.get("pos_err_cm"), r.get("yaw_err_deg")
        out.append({
            "i": i, "start_id": r.get("id", i),
            "episode_seed": seed0 + (r["id"] if seed_by == "id" and isinstance(r.get("id"), int) else i),
            "task_success": task, "coop_success": coop, "coop_source": coop_src, "push_share_a": share,
            "steps": r.get("push_steps", r.get("steps")), "max_steps": limit, "reason": reason,
            "falls": falls, "collisions": sum(hits) if hits else None,
            "start_type": r.get("kind", r.get("side")), "arrived": r.get("arrived"),
            "dock": None if not isinstance(pe, dict) or not isinstance(ye, dict) else
                    {"pos_cm": max(pe.values()), "yaw_deg": max(abs(v) for v in ye.values())},
            "overshoot": r.get("overshoot"), "box_lost": r.get("box_lost"), "raw": r})
    return {"format": "rendezvous" if rendezvous else "push", "policy": name or policy,
            "policy_file": (doc.get("rendezvous") if rendezvous else None), "push_policy_file": doc.get("push"),
            "set": doc.get("set") or doc.get("test_set"), "config": doc.get("config"), "seed0": seed0,
            "max_steps": limit, "coop_min": coop_min, "selected": selected,
            "coop_source": {k: sum(e["coop_source"] == k for e in out) for k in COOP_SOURCES if any(e["coop_source"] == k for e in out)},
            "episodes": out}


def parse_policy(spec: str):
    """A push policy as scripts/rl/compare_policies.py takes it: path[@own|@partner][@chirp:<s>:<deg>[:<noise>]]
    [@trueheading|@heldheading][@standstill][@sample:K] -> (path, what make_act_factory takes)."""
    path, dc = spec, None
    smp = re.search(r"@sample:(\d+)$", path)
    if smp:
        path = path[: smp.start()]
    stand = path.endswith("@standstill")
    if stand:
        path = path[: -len("@standstill")]
    heading = "zero"
    for tag, mode in (("@trueheading", "true"), ("@heldheading", "true_held")):
        if path.endswith(tag):
            path, heading = path[: -len(tag)], mode
    chirp = re.search(r"@chirp:([\d.]+):([\d.]+)(?::([\d.]+))?$", path)
    if chirp:
        path = path[: chirp.start()]
    for tag in ("@own", "@partner"):
        if path.endswith(tag):
            path, dc = path[: -len(tag)], {"include_partner": tag == "@partner"}
    if chirp and dc:
        dc["chirp"] = {"interval_s": float(chirp[1]), "direction_noise_deg": float(chirp[2]), "heading": heading,
                       "distance": chirp[3] is not None, **({"distance_noise": float(chirp[3])} if chirp[3] else {})}
    if not (dc or stand or smp):
        return path, path
    return path, {"path": path, **({"decentral": dc} if dc else {}), **({"standstill": True} if stand else {}),
                  **({"sample": int(smp[1])} if smp else {})}


# ── groups and sampling ──────────────────────────────────────────────────────

def suspicious_reasons(e: dict) -> list:
    """Why a metric success deserves a second look (empty for failures and for clean successes)."""
    if not e.get("task_success"):
        return []
    why = []
    if e.get("coop_success") is False:
        why.append("task success but not cooperative")
    if e.get("steps") is not None and e.get("max_steps") and e["steps"] >= (1 - LATE_FRAC) * e["max_steps"]:
        why.append("success in the last 10% of the time limit")
    d = e.get("dock")
    if d and e.get("arrived") and (d["pos_cm"] >= DOCK_EDGE * DOCK_TOL["pos_cm"] or d["yaw_deg"] >= DOCK_EDGE * DOCK_TOL["yaw_deg"]):
        why.append("docking just inside tolerance")
    if e.get("arrived") is False and e.get("raw", {}).get("push_success"):
        why.append("push success without docking")
    return why


def group_of(e: dict) -> str:
    if not e.get("task_success"):
        return "failure"
    return "suspicious" if suspicious_reasons(e) else "success"


def groups(episodes: list) -> dict:
    g = {k: [] for k in GROUPS}
    for e in episodes:
        g[group_of(e)].append(e)
    return g


def parse_weights(text) -> dict:
    """'suspicious=3,success=1,failure=1' (or shares such as 'suspicious=0.6,success=0.2,failure=0.2') ->
    {group: weight} for all three groups; a group not named gets weight 0. Only the ratios matter."""
    out = {}
    for part in str(text).split(","):
        if not part.strip():
            continue
        name, eq, val = part.partition("=")
        name = name.strip()
        if not eq or name not in GROUPS:
            raise SystemExit(f"--weights: '{part.strip()}' is not group=weight with a group from {', '.join(GROUPS)}")
        try:
            w = float(val)
        except ValueError:
            raise SystemExit(f"--weights: the weight of {name} is not a number: '{val.strip()}'")
        if name in out:
            raise SystemExit(f"--weights: {name} is given twice")
        if not math.isfinite(w) or w < 0:
            raise SystemExit(f"--weights: the weight of {name} must be zero or more, not {val.strip()}")
        out[name] = w
    if not out or sum(out.values()) <= 0:
        raise SystemExit("--weights: at least one group needs a weight above zero")
    return {g: out.get(g, 0.0) for g in GROUPS}


def split_counts(n: int, weights: dict, capacity: dict) -> dict:
    """How many episodes to take from each group: n split in proportion to the weights, largest-remainder rounding (ties
    go to the earlier group in success, failure, suspicious order) so the counts sum to n. A group that has fewer
    episodes than its share takes all it has, and the unused part is split among the others in proportion to their
    weights. The total is less than n only when the groups with a weight above zero hold fewer than n episodes."""
    want = {g: 0 for g in weights}
    left = n
    while left > 0:
        open_ = [g for g in GROUPS if g in weights and weights[g] > 0 and want[g] < capacity.get(g, 0)]
        if not open_:
            break
        tot = sum(weights[g] for g in open_)
        quota = {g: left * weights[g] / tot for g in open_}
        give = {g: int(math.floor(quota[g] + 1e-9)) for g in open_}
        rest = left - sum(give.values())
        for g in sorted(open_, key=lambda g: (-(quota[g] - give[g]), GROUPS.index(g)))[:max(rest, 0)]:
            give[g] += 1
        for g in open_:
            take = min(give[g], capacity[g] - want[g])
            want[g] += take
            left -= take
    return want


def sample(episodes: list, n: int = 30, group=None, seed: int = 0, weights=None) -> list:
    """Episodes to review, in the order they are shown.

    Evenly over the three groups (n // 3 each, the remainder to the first groups that still have episodes; a group
    that runs out gives its share to the others), random within a group, then shuffled so the order does not tell
    the group. The same (episodes, n, group, seed) always gives the same list. With `group`, only that group. When
    the run has no more than n episodes (in the chosen groups), all of them.

    `weights` ({group: weight}, see parse_weights; not together with `group`) splits n in proportion to the weights
    instead of evenly (split_counts), then picks and shuffles the same way. Without it nothing changes.
    """
    g = groups(episodes)
    if weights is not None:
        if group:
            raise ValueError("weights and group cannot be combined")
        rng = random.Random(seed)
        pools = {}
        for k in GROUPS:
            pools[k] = sorted(g[k], key=lambda e: e["i"])
            rng.shuffle(pools[k])
        want = split_counts(n, weights, {k: len(v) for k, v in pools.items()})
        picked = [e for k in GROUPS for e in pools[k][:want[k]]]
        rng.shuffle(picked)
        return picked
    names = [group] if group else list(GROUPS)
    rng = random.Random(seed)
    pools = {}
    for k in names:
        pools[k] = sorted(g[k], key=lambda e: e["i"])
        rng.shuffle(pools[k])
    total = sum(len(p) for p in pools.values())
    want = {k: 0 for k in names}
    left = min(n, total)
    while left:
        open_ = [k for k in names if want[k] < len(pools[k])]
        share = max(1, left // len(open_))
        for k in open_:
            if not left:
                break
            take = min(share, len(pools[k]) - want[k], left)
            want[k] += take
            left -= take
    picked = [e for k in names for e in pools[k][:want[k]]]
    rng.shuffle(picked)
    return picked


# ── the label file ───────────────────────────────────────────────────────────

def label_key(run: str, policy_sha256, start_id, episode_seed, variant=None) -> str:
    """Labels are keyed by run, policy file hash, start id and episode seed, so they survive reruns. `variant` (the set
    and mode of a multi-set results file) is part of the run part, so the same start in another set is another label."""
    return f"{run}{'#' + variant if variant else ''}|{policy_sha256 or 'unknown'}|{start_id}|{episode_seed}"


def human_success(verdict: str):
    """OLD label files: what a verdict says about the episode: True (a real success), False (not one), None (unclear)."""
    return {"real_success": True, "fake_success": False, "real_failure": False}.get(verdict)


def agreement(verdict: str, metric_value):
    """OLD label files: True / False when the label and the metric can be compared, else None."""
    h = human_success(verdict)
    return None if h is None or metric_value is None else bool(h == bool(metric_value))


# ── the two questions and what they say ──────────────────────────────────────

def human_verdicts(q1, q2):
    """The reviewer's answers -> (task success, cooperative success), each True / False / None (not known).

    Q1 yes is a task success, Q1 no is not, Q1 unclear says nothing. Q1 yes and Q2 both is a cooperative success. Q1 yes
    with Q2 mostly A, mostly B or neither is not one. Q1 yes with Q2 unclear says nothing about it. Q1 no is not a
    cooperative success whatever Q2 says (a cooperative success is a task success first).
    """
    task = {"yes": True, "no": False}.get(q1)
    if task is None:
        return None, None
    if not task:
        return False, False
    if q2 == "unclear":
        return True, None
    return True, q2 == "both"


def agree_with(human, metric_value):
    """True / False when the human verdict and the metric's can be compared, else None (unclear, or no metric)."""
    return None if human is None or metric_value is None else bool(human == bool(metric_value))


METRIC_FIELDS = ("task_success", "coop_success", "coop_source", "push_share_a", "start_type", "falls", "collisions", "steps",
                 "max_steps", "reason", "arrived", "dock", "overshoot", "box_lost")


# ── what the page draws: the per-frame data of a clip ────────────────────────

FORCE_SMOOTH_S = 0.2       # the bars and the timeline show the force averaged over this long
TOUCH_SMOOTH_S = 0.2       # "touching" holds this long after the last contact (as long as the force is smoothed), so the light does not flicker
DATA_VERSION = 1
FRAME_FIELDS = ("t", "phase", "box", "duck_a", "duck_b", "force_a", "force_b", "touch_a", "touch_b", "down_a", "down_b",
                "dist", "yaw_err")


class ClipRecorder:
    """Per-frame data of one replayed episode, taken from the states the simulator already reports (read only).

    step(state, phase) is called after every control step with the state dict of copush.sim.CoPushSim.get_state; it
    returns True when this control step is a clip frame (every 1 / (fps * control_dt) steps), and the caller then
    renders it. Per frame it keeps: time, phase, the box and duck poses (x, y in m, yaw in degrees), each duck's contact
    force on the box averaged over the last 0.2 s, split into `along` (signed, + pushes toward the target) and
    `across` (the rest) in N, whether the duck touches the box, whether it is down, the box's distance to the target
    centre (m) and its angle error (degrees).

    Live values only: nothing here adds up over the episode, and nothing says what the metric will decide.
    """

    def __init__(self, fps: int, control_dt: float, yaw_tol_deg: float, smooth_s: float = FORCE_SMOOTH_S,
                 touch_s: float = TOUCH_SMOOTH_S):
        from collections import deque
        self.every = max(1, round(1 / (fps * control_dt)))
        self.fps, self.control_dt = fps, control_dt
        self.yaw_tol_deg = yaw_tol_deg
        w, tw = max(1, round(smooth_s / control_dt)), max(1, round(touch_s / control_dt))
        self.win = {d: deque(maxlen=w) for d in ("duck_a", "duck_b")}       # (along, across) per control step
        self.touch = {d: deque(maxlen=tw) for d in ("duck_a", "duck_b")}
        self.count = 0
        self.target = None
        self.cols = {k: [] for k in FRAME_FIELDS}

    def step(self, st: dict, phase: str = "") -> bool:
        if self.target is None:
            g = st["goal"]
            self.target = {"x": g["position"][0], "y": g["position"][1], "yaw_deg": math.degrees(g["yaw"]),
                           "size": list(g["size"])}
        for d in self.win:
            c = st["contact"][d]
            self.win[d].append((c.get("force_along", 0.0), c.get("force_across", 0.0)))
            self.touch[d].append(bool(c["in_contact"]))
        take = self.count % self.every == 0
        self.count += 1
        if not take:
            return False
        r = lambda x: round(float(x), 4)                                       # noqa: E731
        pose = lambda p: [r(p["position"][0]), r(p["position"][1]), round(math.degrees(p["yaw"]), 2)]   # noqa: E731
        k = self.cols
        k["t"].append(round(st["t"], 3))
        k["phase"].append(phase)
        k["box"].append(pose(st["box"]))
        for d, L in (("duck_a", "a"), ("duck_b", "b")):
            k[d].append(pose(st[d]))
            n = len(self.win[d])
            k["force_" + L].append([r(sum(x[0] for x in self.win[d]) / n), r(sum(x[1] for x in self.win[d]) / n)])
            k["touch_" + L].append(int(any(self.touch[d])))
            k["down_" + L].append(int(bool(st[d]["down"])))
        k["dist"].append(r(st["box_to_target"]))
        k["yaw_err"].append(round(math.degrees(st["yaw_error"]), 2))
        return True

    def data(self) -> dict:
        t = self.target or {"x": 0.0, "y": 0.0, "yaw_deg": 0.0, "size": [0.0, 0.0]}
        sx, sy = t["size"]
        phases = [p for p in dict.fromkeys(self.cols["phase"]) if p]
        out = {"version": DATA_VERSION, "fps": self.fps, "frames": len(self.cols["t"]), "target": t,
               "yaw_tol_deg": self.yaw_tol_deg,
               # a box centre within `inner` of the target centre is inside the zone; beyond `outer` it never is
               "dist_band": {"inner": round(min(sx, sy) / 2, 4), "outer": round(math.hypot(sx, sy) / 2, 4)},
               "smooth_s": FORCE_SMOOTH_S, "phases": phases}
        out.update(self.cols)
        if len(phases) < 2:
            out["phase"] = []
        return out


# ── the label file ───────────────────────────────────────────────────────────

def label_key(run: str, policy_sha256, start_id, episode_seed, variant=None) -> str:
    """Labels are keyed by run, policy file hash, start id and episode seed, so they survive reruns. `variant` (the set
    and mode of a multi-set results file) is part of the run part, so the same start in another set is another label."""
    return f"{run}{'#' + variant if variant else ''}|{policy_sha256 or 'unknown'}|{start_id}|{episode_seed}"


class Session:
    """One reviewer's session on one run and policy: the sample and the labels, saved after every label."""

    def __init__(self, path: str, doc: dict):
        self.path, self.doc = path, doc

    @classmethod
    def open(cls, reviews_dir: str, meta: dict, picked: list, date=None):
        """Resume the reviewer's unfinished session with the same run, policy, results and sampling, else the finished
        one from today, else start a new file <reviewer>_<date>.json (-2, -3 ... when that name is taken). Files in the
        old verdict format are never resumed (their labels are read by the summary only)."""
        date = date or dt.date.today().isoformat()
        same = ("run", "policy", "policy_sha256", "reviewer", "sampling")
        match = []
        for p in sorted(glob.glob(os.path.join(reviews_dir, f"{meta['reviewer']}_*.json"))):
            try:
                d = json.load(open(p))
            except (OSError, ValueError):
                continue
            if d.get("version") == LABEL_VERSION and all(d.get(k) == meta[k] for k in same):
                match.append((p, d))
        unfinished = [m for m in match if len(m[1].get("labels", {})) < len(m[1].get("sample", []))]
        today = [m for m in match if m[1].get("date") == date]
        if unfinished or today:
            p, d = (unfinished or today)[-1]
            d["coop_source"] = meta.get("coop_source")         # the results file may have been rewritten since
            return cls(p, d), True
        k, path = 1, os.path.join(reviews_dir, f"{meta['reviewer']}_{date}.json")
        while os.path.exists(path):
            k += 1
            path = os.path.join(reviews_dir, f"{meta['reviewer']}_{date}-{k}.json")
        doc = {"version": LABEL_VERSION, **meta, "date": date,
               "sample": [{"key": label_key(meta["run"], meta["policy_sha256"], e["start_id"], e["episode_seed"], meta.get("variant")),
                           "i": e["i"], "start_id": e["start_id"], "episode_seed": e["episode_seed"],
                           "group": group_of(e)} for e in picked],
               "shown": {}, "labels": {}}
        return cls(path, doc), False

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.doc, f, indent=1)
        os.replace(tmp, self.path)

    def mark_shown(self, key: str) -> str:
        """The first time the page showed this clip (kept; saved with the next label)."""
        shown = self.doc.setdefault("shown", {})
        if key not in shown:
            shown[key] = dt.datetime.now().isoformat(timespec="seconds")
        return shown[key]

    def label(self, key: str, episode: dict, q1: str, q2: str, reasons=(), note: str = "") -> dict:
        """Record the answers and write the file. The first answers for a clip are the blind ones: they are kept as
        first_answers, the agreement with the metric is computed from them, and a later change is marked
        changed_after_reveal. Both questions must be answered."""
        if q1 not in Q1_ANSWERS:
            raise ValueError(f"q1 must be one of {Q1_ANSWERS}")
        if q2 not in Q2_ANSWERS:
            raise ValueError(f"q2 must be one of {Q2_ANSWERS}")
        bad = [r for r in reasons if r not in REASONS]
        if bad:
            raise ValueError(f"unknown reasons {bad}")
        item = next(s for s in self.doc["sample"] if s["key"] == key)
        old = self.doc["labels"].get(key)
        metric = {f: episode.get(f) for f in METRIC_FIELDS}
        now = dt.datetime.now().isoformat(timespec="seconds")
        first = old["first_answers"] if old else {"q1": q1, "q2": q2, "saved_at": now}
        h_task, h_coop = human_verdicts(q1, q2)
        b_task, b_coop = human_verdicts(first["q1"], first["q2"])
        rec = {"run": self.doc["run"], "policy_sha256": self.doc.get("policy_sha256"), "start_id": item["start_id"],
               "episode_seed": item["episode_seed"], "group": item["group"], "reviewer": self.doc.get("reviewer"),
               "q1": q1, "q2": q2, "reasons": [r for r in REASONS if r in reasons], "note": note.strip(),
               "shown_at": self.doc.get("shown", {}).get(key), "saved_at": now,
               "first_answers": first,
               "changed_after_reveal": bool(old and (old["changed_after_reveal"] or (first["q1"], first["q2"]) != (q1, q2))),
               "human_task": h_task, "human_coop": h_coop, "metric": metric,
               "suspicious_because": suspicious_reasons(episode),
               # the agreement uses the blind (first) answers; _now uses the current ones
               "agree_task": agree_with(b_task, metric["task_success"]), "agree_coop": agree_with(b_coop, metric["coop_success"]),
               "agree_task_now": agree_with(h_task, metric["task_success"]), "agree_coop_now": agree_with(h_coop, metric["coop_success"])}
        self.doc["labels"][key] = rec
        self.save()
        return rec


# ── the summary ──────────────────────────────────────────────────────────────

def load_reviews(run: str, root: str = ROOT, reviews_dir=None) -> list:
    """Every label of a run, one row per (reviewer, episode); a reviewer's newest label of an episode wins.
    `reviews_dir` reads that folder instead of the run's experiments/**/<run>/reviews. Each row has `fmt`: 2 for the
    question format (q1, q2), 1 for the old verdict format; `clip` is the position in the session's sample (1 based)."""
    files = []
    if reviews_dir:
        files += glob.glob(os.path.join(reviews_dir, "*.json"))
    else:
        for d in run_dirs(run, root) + [os.path.join(root, "experiments", run)]:
            files += glob.glob(os.path.join(d, "reviews", "*.json"))
    latest = {}
    for p in sorted(set(files)):
        try:
            doc = json.load(open(p))
        except (OSError, ValueError):
            continue
        pos = {s["key"]: k + 1 for k, s in enumerate(doc.get("sample", []))}
        for key, lab in doc.get("labels", {}).items():
            row = {**lab, "key": key, "reviewer": doc.get("reviewer"), "policy": doc.get("policy"),
                   "fmt": 2 if "q1" in lab else 1, "clip": pos.get(key),
                   "file": os.path.relpath(p, root), "results_file": doc.get("results_file"),
                   "coop_source_counts": doc.get("coop_source"),
                   "weights": (doc.get("sampling") or {}).get("weights"), "sample_counts": doc.get("sample_counts")}
            old = latest.get((row["reviewer"], key))
            if old is None or row.get("saved_at", "") >= old.get("saved_at", ""):
                latest[(row["reviewer"], key)] = row
    return sorted(latest.values(), key=lambda r: (str(r["policy"]), str(r["start_id"]).zfill(8), str(r["reviewer"])))


def _rate_of(pairs: list) -> dict:
    """pairs of (human verdict, metric verdict): agreement of the comparable ones (neither side unknown)."""
    vals = [agree_with(h, m) for h, m in pairs]
    vals = [v for v in vals if v is not None]
    k, n = sum(vals), len(vals)
    lo, hi = wilson(k, n)
    return {"agree": k, "n": n, "rate": (k / n) if n else None, "ci": [lo, hi], "left_out": len(pairs) - n}


def _blind(r: dict) -> tuple:
    f = r.get("first_answers") or {"q1": r["q1"], "q2": r["q2"]}
    return f["q1"], f["q2"]


def _rate(rows: list, which: str) -> dict:
    """The blind answers of question-format rows against the metric: which is 'task_success' (Q1) or
    'coop_success' (Q1 and Q2). An 'unclear' that leaves the human verdict unknown, or a missing metric value, is left
    out of the rate and counted in left_out."""
    i = 0 if which == "task_success" else 1
    return _rate_of([(human_verdicts(*_blind(r))[i], r["metric"].get(which)) for r in rows])


def _block_v2(rs: list) -> dict:
    return {"reviewed": len(rs),
            "q1": {v: sum(_blind(r)[0] == v for r in rs) for v in Q1_ANSWERS},
            "q2": {v: sum(_blind(r)[1] == v for r in rs) for v in Q2_ANSWERS},
            "task": _rate(rs, "task_success"), "coop": _rate(rs, "coop_success"),
            "by_group": {g: {"reviewed": sum(r["group"] == g for r in rs),
                             "task": _rate([r for r in rs if r["group"] == g], "task_success"),
                             "coop": _rate([r for r in rs if r["group"] == g], "coop_success")} for g in GROUPS}}


def _summarize_v2(rows: list) -> dict:
    by_rev, by_ep = {}, {}
    for r in rows:
        by_rev.setdefault(r["reviewer"], []).append(r)
        by_ep.setdefault(r["key"], []).append(r)
    # one row per episode for the combined rates: episodes whose reviewers gave different blind answers are left out
    split = {k: v for k, v in by_ep.items() if len({_blind(r) for r in v}) > 1}
    shared = {k: v for k, v in by_ep.items() if len(v) > 1}
    unique = [v[0] for k, v in by_ep.items() if k not in split]
    dis = []
    for r in rows:
        ht, hc = human_verdicts(*_blind(r))
        at, ac = agree_with(ht, r["metric"].get("task_success")), agree_with(hc, r["metric"].get("coop_success"))
        if at is False or ac is False:
            dis.append({"clip": r.get("clip"), "start_id": r["start_id"], "episode_seed": r["episode_seed"], "policy": r["policy"],
                        "reviewer": r["reviewer"], "q1": _blind(r)[0], "q2": _blind(r)[1], "q1_now": r["q1"], "q2_now": r["q2"],
                        "reasons": r["reasons"], "note": r["note"], "task_success": r["metric"].get("task_success"),
                        "coop_success": r["metric"].get("coop_success"), "push_share_a": r["metric"].get("push_share_a"),
                        "disagrees_with": [n for n, a in (("task", at), ("cooperative", ac)) if a is False]})
    return {"labels": len(rows), "episodes": len(by_ep), "combined": _block_v2(unique),
            "per_reviewer": {k: _block_v2(v) for k, v in sorted(by_rev.items(), key=lambda kv: str(kv[0]))},
            "reasons": {x: sum(x in r["reasons"] for r in rows) for x in REASONS},
            "changed_after_reveal": sum(bool(r.get("changed_after_reveal")) for r in rows),
            "disagreements": dis,
            "between_reviewers": {"episodes_with_two_or_more": len(shared), "split": len(split), "same": len(shared) - len(split),
                                  "splits": [{"start_id": v[0]["start_id"], "episode_seed": v[0]["episode_seed"], "policy": v[0]["policy"],
                                              "answers": {str(r["reviewer"]): list(_blind(r)) for r in v}} for v in split.values()]}}


def _rate_v1(rows: list, which: str) -> dict:
    """Agreement of the blind verdicts (old format) with one metric; unclear labels and unknown metric values are left out."""
    vals = [agreement(r["blind_verdict"], r["metric"].get(which)) for r in rows]
    vals = [v for v in vals if v is not None]
    k, n = sum(vals), len(vals)
    lo, hi = wilson(k, n)
    return {"agree": k, "n": n, "rate": (k / n) if n else None, "ci": [lo, hi]}


def _summarize_v1(rows: list) -> dict:
    """The summary of labels in the old verdict format (real success / fake success / real failure / unclear)."""
    by_ep = {}
    for r in rows:
        by_ep.setdefault(r["key"], []).append(r)
    split = {k: v for k, v in by_ep.items() if len({r["blind_verdict"] for r in v}) > 1}
    unique = [v[0] for k, v in by_ep.items() if k not in split]

    def block(rs):
        return {"reviewed": len(rs), "verdicts": {v: sum(r["blind_verdict"] == v for r in rs) for v in VERDICTS},
                "task": _rate_v1(rs, "task_success"), "coop": _rate_v1(rs, "coop_success"),
                "by_group": {g: {"reviewed": sum(r["group"] == g for r in rs),
                                 "task": _rate_v1([r for r in rs if r["group"] == g], "task_success"),
                                 "coop": _rate_v1([r for r in rs if r["group"] == g], "coop_success")} for g in GROUPS}}
    dis = []
    for r in rows:
        at = agreement(r["blind_verdict"], r["metric"].get("task_success"))
        ac = agreement(r["blind_verdict"], r["metric"].get("coop_success"))
        if at is False or ac is False:
            dis.append({"start_id": r["start_id"], "episode_seed": r["episode_seed"], "policy": r["policy"],
                        "reviewer": r["reviewer"], "verdict": r["blind_verdict"], "reasons": r["reasons"],
                        "note": r["note"], "task_success": r["metric"].get("task_success"),
                        "coop_success": r["metric"].get("coop_success"), "push_share_a": r["metric"].get("push_share_a"),
                        "disagrees_with": [n for n, a in (("task", at), ("cooperative", ac)) if a is False]})
    return {"labels": len(rows), "episodes": len(by_ep), "combined": block(unique), "disagreements": dis,
            "changed_after_reveal": sum(bool(r.get("changed_after_reveal")) for r in rows),
            "reasons": {x: sum(x in r["reasons"] for r in rows) for x in REASONS}}


def summarize(rows: list) -> dict:
    """Counts and agreement rates over label rows (load_reviews). Rates use the blind (first) answers. Labels in the
    question format (fmt 2) and in the old verdict format (fmt 1) are summarized separately and never mixed."""
    new = [r for r in rows if r.get("fmt", 2) == 2]
    old = [r for r in rows if r.get("fmt", 2) == 1]
    by_ep = {}
    for r in rows:
        by_ep.setdefault(r["key"], []).append(r)
    sources = {}
    for r in sorted(rows, key=lambda r: r.get("saved_at", "")):
        f = r.get("results_file") or "(unknown results file)"
        used = sources.setdefault(f, {"per_label": {}, "file_counts": None})
        s_ = (r["metric"] or {}).get("coop_source") or "unrecorded"
        used["per_label"][s_] = used["per_label"].get(s_, 0) + 1
        used["file_counts"] = r.get("coop_source_counts") or used["file_counts"]
    wts = {}
    for r in rows:
        key = json.dumps(r.get("weights"), sort_keys=True)
        wts.setdefault(key, {"weights": r.get("weights"), "labels": 0})["labels"] += 1
    return {"labels": len(rows), "episodes": len(by_ep), "coop_sources": sources, "sampling_weights": list(wts.values()),
            "reviewers": sorted({r["reviewer"] for r in rows}, key=str),
            "new": _summarize_v2(new) if new else None, "old": _summarize_v1(old) if old else None}


def _pct(r: dict) -> str:
    if not r["n"]:
        return "n/a (0 comparable)"
    return f"{100 * r['rate']:.0f}% ({r['agree']}/{r['n']}; 95% interval {100 * r['ci'][0]:.0f}% to {100 * r['ci'][1]:.0f}%)"


def _yn(x) -> str:
    return "n/a" if x is None else ("yes" if x else "no")


Q1_TEXT = {"yes": "yes", "no": "no", "unclear": "unclear"}
Q2_TEXT = {"both": "both", "mostly_a": "mostly A", "mostly_b": "mostly B", "neither": "neither", "unclear": "unclear"}


def report(run: str, s: dict) -> str:
    if not s["labels"]:
        return f"No labels found for run '{run}' (looked for experiments/**/{run}/reviews/*.json).\n"
    L = [f"Episode review summary: {run}", "",
         f"Reviewed: {s['episodes']} episodes, {s['labels']} labels, reviewers: {', '.join(map(str, s['reviewers']))}"]
    n = s["new"]
    if n:
        c = n["combined"]
        L += ["", "Labels in the question format (Q1 'did the box end up in the target?', Q2 'who pushed?'):",
              f"  {n['labels']} labels on {n['episodes']} episodes"
              + (f" (episodes where reviewers split on the blind answers are left out of the rates: {n['between_reviewers']['split']})"
                 if n["between_reviewers"]["split"] else ""),
              "  Q1 (blind answers): " + ", ".join(f"{Q1_TEXT[k]} {v}" for k, v in c["q1"].items()),
              "  Q2 (blind answers): " + ", ".join(f"{Q2_TEXT[k]} {v}" for k, v in c["q2"].items()),
              "", "Agreement with the metric, from the blind answers:",
              "  Q1 against task success        " + _pct(c["task"]),
              "  Q1 + Q2 against cooperative    " + _pct(c["coop"]),
              "  Q1 yes = a human task success; Q1 yes and Q2 both = a human cooperative success; Q1 yes with Q2 mostly A,",
              "  mostly B or neither = not cooperative; Q1 no = neither.",
              f"  'Unclear' is NOT counted as agreement or disagreement: Q1 unclear leaves out {c['task']['left_out']} labels for task success;",
              f"  Q1 unclear, or Q1 yes with Q2 unclear, leaves out {c['coop']['left_out']} labels for cooperative success.", "",
              "By sampling group:"]
        for g in GROUPS:
            b = c["by_group"][g]
            if b["reviewed"]:
                L.append(f"  {g:<11} reviewed {b['reviewed']:>3}   task {_pct(b['task'])}   cooperative {_pct(b['coop'])}")
        ws = [w for w in s.get("sampling_weights", []) if w["weights"]]
        if ws:
            L += ["", "SAMPLE IS WEIGHTED: " + "; ".join(
                "weights " + ", ".join(f"{g} {w['weights'][g]:g}" for g in GROUPS) + f" ({w['labels']} labels)" for w in ws)
                  + (" plus labels from sessions sampled evenly" if len(ws) < len(s["sampling_weights"]) else ""),
                  "The groups were over- or under-sampled on purpose, so the overall rates above are NOT rates over all episodes;",
                  "use the per-group rates under 'By sampling group' (each group is a random sample of itself)."]
        else:
            L += ["", "The sample takes the three groups evenly, so these rates describe the reviewed episodes, not the whole run."]
        L += ["Labels are for catching metric bugs; they are not ground truth."]
        if len(s["reviewers"]) > 1:
            L += ["", "Per reviewer:"]
            for name, b in n["per_reviewer"].items():
                L.append(f"  {str(name):<12} reviewed {b['reviewed']:>3}   task {_pct(b['task'])}   cooperative {_pct(b['coop'])}")
        L += ["", "Reasons ticked: " + (", ".join(f"{k.replace('_', ' ')} {v}" for k, v in n["reasons"].items() if v) or "none")]
        if n["changed_after_reveal"]:
            L.append(f"Answers changed after the reveal: {n['changed_after_reveal']} (the rates use the first, blind answers)")
        L += ["", f"Disagreements with the metric: {len(n['disagreements'])}"]
        for d in n["disagreements"]:
            sh = "n/a" if d["push_share_a"] is None else f"{100 * d['push_share_a']:.0f}%"
            L.append(f"  clip {d['clip'] if d['clip'] else '?'}, start {d['start_id']} (seed {d['episode_seed']}, {d['policy']}, {d['reviewer']}): "
                     f"Q1 {Q1_TEXT[d['q1']]}, Q2 {Q2_TEXT[d['q2']]}; metric task {_yn(d['task_success'])}, cooperative {_yn(d['coop_success'])}, "
                     f"push share A {sh}; disagrees with {' and '.join(d['disagrees_with'])}"
                     + (f"; reasons: {', '.join(x.replace('_', ' ') for x in d['reasons'])}" if d["reasons"] else "")
                     + (f"; note: {d['note']}" if d["note"] else ""))
        b = n["between_reviewers"]
        if len(s["reviewers"]) > 1:
            L += ["", f"Between reviewers: {b['episodes_with_two_or_more']} episodes labeled by two or more; "
                      f"same blind answers on {b['same']}, different on {b['split']}"]
            for x in b["splits"]:
                L.append(f"  start {x['start_id']} (seed {x['episode_seed']}, {x['policy']}): "
                         + ", ".join(f"{k} Q1 {Q1_TEXT[v[0]]} / Q2 {Q2_TEXT[v[1]]}" for k, v in x["answers"].items()))
    o = s["old"]
    if o:
        c = o["combined"]
        L += ["", "OLD-FORMAT LABELS (the verdict buttons; reported separately, not mixed with the questions above):",
              f"  {o['labels']} labels on {o['episodes']} episodes; verdicts (blind): "
              + ", ".join(f"{v.replace('_', ' ')} {c['verdicts'][v]}" for v in VERDICTS),
              "  A label agrees when 'real success' meets a metric success, or 'fake success' / 'real failure' meets a metric failure;",
              "  'unclear' is left out.",
              f"  task success         {_pct(c['task'])}",
              f"  cooperative success  {_pct(c['coop'])}"]
        for g in GROUPS:
            b = c["by_group"][g]
            if b["reviewed"]:
                L.append(f"  {g:<11} reviewed {b['reviewed']:>3}   task {_pct(b['task'])}   cooperative {_pct(b['coop'])}")
        L.append(f"  disagreements with the metric: {len(o['disagreements'])}")
        for d in o["disagreements"]:
            sh = "n/a" if d["push_share_a"] is None else f"{100 * d['push_share_a']:.0f}%"
            L.append(f"    start {d['start_id']} (seed {d['episode_seed']}, {d['policy']}, {d['reviewer']}): {d['verdict'].replace('_', ' ')}; "
                     f"metric task {_yn(d['task_success'])}, cooperative {_yn(d['coop_success'])}, push share A {sh}; "
                     f"disagrees with {' and '.join(d['disagrees_with'])}" + (f"; note: {d['note']}" if d["note"] else ""))
    L += ["", "Cooperative success was read from (per results file):"]
    for f, u in s.get("coop_sources", {}).items():
        fc = u["file_counts"]
        L.append(f"  {f}: " + (", ".join(f"{COOP_SOURCE_TEXT.get(k, k)} for {v} of the file's episodes" for k, v in fc.items())
                               if fc else "not recorded in the session file")
                 + "; labeled episodes: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in u["per_label"].items()))
        if fc and "push_share" in fc:
            L.append("    NOTE: part of this file has no contact-impulse fields; its cooperative result is derived from push share.")
    return "\n".join(L) + "\n"
