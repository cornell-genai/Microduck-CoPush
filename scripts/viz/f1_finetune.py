"""Figures for f1 (n1 seed 1, the 2-duck no-partner policy, trained on at N = 3 ducks), from the results only.
Plan and figure list: experiments/stage3-scaling/decentralized/f1-finetune/PLAN.md. No simulation.

    MEMGUARD=off scripts/rl.sh scripts/viz/f1_finetune.py > runs/viz_f1.log 2>&1                 # the real run
    MEMGUARD=off scripts/rl.sh scripts/viz/f1_finetune.py --run runs/stage3-scaling/f1-dry --results runs/stage3-scaling/f1-dry/results \
        --out runs/stage3-scaling/f1-dry/figures > runs/viz_f1_dry.log 2>&1                      # the dry run

Reads <results>/results.json and episodes.json (written by scripts/rl/run_f1_finetune.py --stage report), the held-still
and check-set episodes in <run>/evals and the push logs in <run>/pushlog, and, when it is there, the overshoot recount
(<results>/overshoot_recount.json, scripts/rl/overshoot_recount.py --f1-run). Writes PNGs and captions.md (one caption
per figure: policy, set, number of episodes, what the error bars are) to the output folder.

Figures: check_curve (every seed's check-set curve), headline_cooperative (the decision rule's numbers),
success_by_turn_needed, push_share_by_position, big_turn_endings, push_force_over_time, held_still, overshoot_measures.

Intervals. One policy: the 95% Wilson interval in results.json. A mean of seeds: per start, the mean over the seeds;
the mean of that over starts with a normal 95% interval: the same calculation as the report's paired differences
(run_f1_finetune.paired; tests/test_f1_viz.py checks they agree). The differences from the specialist written on the
headline figure are read from results.json. Every count used is checked against results.json before anything is drawn.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl"), os.path.dirname(os.path.abspath(__file__))]
os.chdir(ROOT)

import house as H  # noqa: E402
import overshoot_measures as OM  # noqa: E402
import overshoot_recount as R  # noqa: E402
import run_f1_finetune as F  # noqa: E402
import run_z1_zeroshot as Z  # noqa: E402
from copush import overshoot as O  # noqa: E402
from copush.angles import TURN_BIN_NAMES, turn_bin, turn_needed_deg  # noqa: E402
from house import plt  # noqa: E402

E = "experiments/stage3-scaling/decentralized/f1-finetune"
TESTS = ("clean", "L2")
BIG = "above +45"
END_CATS = ("cooperative success", "task success, a duck under 1/(2N)", "timeout, angle off", "timeout, angle fine", "fall", "other")
END_COLORS = {"cooperative success": H.COOP, "task success, a duck under 1/(2N)": H.COOP_LIGHT, **H.ENDS}


# ── the data (no plotting; tests/test_f1_viz.py) ─────────────────────────────

def rp(path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def read_json(path: str):
    return json.load(open(rp(path))) if os.path.isfile(rp(path)) else None


def steps_word(steps: float) -> str:
    """Axis and label text for a step count: 200000 -> 200k, 2000000 -> 2M, 66667 -> 66.7k."""
    if steps >= 1e6:
        return "%gM" % round(steps / 1e6, 2)
    if steps >= 1e3:
        return "%gk" % round(steps / 1e3, 1)
    return "%g" % steps


def policy_groups(res: dict) -> list:
    """The policies the figures compare, in order: the starting policy, the fine-tune picks at each budget (smallest
    first) and the specialist picks. Each: {"key", "arm", "budget", "policies" (keys of res["policies"], in seed order),
    "name", "color", "rule" (the decision rule's budget)}."""
    rule = res["decision"]["rule_budget"]
    out = [{"key": "start", "arm": "start", "budget": 0, "policies": ["start"], "name": "starting policy", "color": H.START, "rule": False}]
    for arm, word in (("finetune", "fine-tune"), ("specialist", "specialist")):
        gs = sorted((a for a in res["arms"].values() if a["arm"] == arm), key=lambda a: a["budget"])
        ramp = H.finetune_ramp(len(gs)) if arm == "finetune" else [H.SPECIALIST] * len(gs)
        for a, col in zip(gs, ramp):
            out.append({"key": "%s@%d" % (arm, a["budget"]), "arm": arm, "budget": a["budget"], "policies": list(a["policies"]),
                        "name": "%s %s" % (word, steps_word(a["budget"])), "color": col, "rule": arm == "finetune" and a["budget"] == rule})
    return out


def exact_turns(res: dict) -> dict:
    """{set: [turn needed per start index]} from the set files the report used (copush.angles.turn_needed_deg, the one
    definition), or {} when a set file is not on this machine (then the rounded value in episodes.json is used)."""
    out = {}
    for key, path in res["evaluation"]["sets"].items():
        doc = read_json(path)
        if doc is None:
            return {}
        out[key] = [turn_needed_deg(s, doc["target"]) for s in doc["starts"]]
    return out


def test_rows(rows: list, turns: dict) -> dict:
    """{policy: its test episodes, the clean set then the L2 set, by start index}, each with "t", the turn needed."""
    out = {}
    for key in TESTS:
        for e in sorted((e for e in rows if e["set"] == key), key=lambda e: e["k"]):
            out.setdefault(e["policy"], []).append(dict(e, t=turns[key][e["k"]] if turns else e["turn"]))
    return out


def vec(eps: list, field: str, bin_name: str = None) -> list:
    """0/1 per start, in the order of test_rows (optionally one turn-needed bin)."""
    return [int(bool(e[field])) for e in eps if bin_name is None or turn_bin(e["t"]) == bin_name]


def seed_mean_ci(vectors: list) -> dict:
    """The mean of seeds with its interval, in percent: per start the mean over the seeds (lists of 0/1 over the same
    starts in the same order), then the mean over starts with a normal 95% interval (run_z1_zeroshot.mean_ci, as
    run_f1_finetune.paired does for a difference)."""
    if not vectors or not vectors[0]:
        return {"n": 0, "mean": None, "lo": None, "hi": None}
    if len({len(v) for v in vectors}) != 1:
        raise SystemExit("the seeds of one group do not have the same starts")
    n = len(vectors[0])
    return Z.mean_ci([100.0 * sum(v[i] for v in vectors) / len(vectors) for i in range(n)])


def bar(cells: list, vectors: list = None) -> dict:
    """One bar: {"n" starts, "mean", "lo", "hi" in percent, "kind" of interval, "seeds": [{"k", "n", "rate", "lo", "hi"}]}.
    `cells` are the results.json cells of the group's policies ({"k", "n", "rate", "ci"}), `vectors` their 0/1 per start.
    One policy: its Wilson interval. Several: the seed mean with the per-start interval (no interval without vectors)."""
    seeds = [{"k": c["k"], "n": c["n"], "rate": 100.0 * c["k"] / c["n"] if c["n"] else None,
              "lo": 100.0 * c["ci"][0] if c["n"] else None, "hi": 100.0 * c["ci"][1] if c["n"] else None} for c in cells]
    n = cells[0]["n"] if cells else 0
    if not n:
        return {"n": 0, "mean": None, "lo": None, "hi": None, "kind": None, "seeds": seeds}
    if vectors is not None:
        for c, v in zip(cells, vectors):
            if (sum(v), len(v)) != (c["k"], c["n"]):
                raise SystemExit("the episodes give %d of %d where results.json has %d of %d: the figure data and the report disagree"
                                 % (sum(v), len(v), c["k"], c["n"]))
    if len(cells) == 1:
        return {"n": n, "mean": seeds[0]["rate"], "lo": seeds[0]["lo"], "hi": seeds[0]["hi"], "kind": "wilson", "seeds": seeds}
    if vectors is None:
        return {"n": n, "mean": sum(s["rate"] for s in seeds) / len(seeds), "lo": None, "hi": None, "kind": None, "seeds": seeds}
    c = seed_mean_ci(vectors)
    return {"n": n, "mean": c["mean"], "lo": c["lo"], "hi": c["hi"], "kind": "per start", "seeds": seeds}


def rule_pick(res: dict) -> tuple:
    """(seed, pick row) of the fine-tune pick at the rule's budget that is best on the check set, ties to the lower
    seed: the policy the run script's clips come from (run_f1_finetune.stage_gifs)."""
    rb = str(res["decision"]["rule_budget"])
    cands = [(int(s), d["picks"][rb]) for s, d in res["seeds"].items() if d["arm"] == "finetune" and rb in d["picks"]]
    if not cands:
        return None, None
    return max(cands, key=lambda x: (F.pick_key(x[1]), -x[0]))


def force_episode(replays: list) -> tuple:
    """The plan's episode for the push-force figure among one policy's push-log replays (each with "set_key"): the
    big-turn cooperative success of median length (lower middle, ties to the lowest start id, then the clean set), as
    run_f1_finetune.choose_clips. When there is none: the big-turn failure with the most box inside at the end (the
    plan's failure clip); when every replay is a task success with a duck under its share: the median one of those.
    Returns (episode, kind) or (None, None)."""
    order = {key: i for i, key in enumerate(TESTS)}
    ok = sorted((e for e in replays if e["cooperative"]), key=lambda e: (e["steps"], e["id"], order[e["set_key"]]))
    if ok:
        return ok[(len(ok) - 1) // 2], "big-turn cooperative success"
    bad = sorted((e for e in replays if not e["success"]), key=lambda e: (-e["final_overlap"], e["id"], order[e["set_key"]]))
    if bad:
        return bad[0], "big-turn failure (no cooperative success among the replays)"
    rest = sorted(replays, key=lambda e: (e["steps"], e["id"], order[e["set_key"]]))
    if rest:
        return rest[(len(rest) - 1) // 2], "big-turn task success with a duck under its share (no cooperative success among the replays)"
    return None, None


def ending_counts(eps: list) -> dict:
    """How a policy's big-turn episodes end, in the categories of z1's figure: {category: episodes}."""
    out = {c: 0 for c in END_CATS}
    for e in eps:
        if e["coop"]:
            out["cooperative success"] += 1
        elif e["task"]:
            out["task success, a duck under 1/(2N)"] += 1
        else:
            out[e["ending"] if e["ending"] in H.ENDS else "other"] += 1
    return out


def running_mean(xs: list, w: int = 5) -> list:
    """Centred mean over w values (fewer at the two ends)."""
    h = w // 2
    return [sum(xs[max(0, i - h):i + h + 1]) / len(xs[max(0, i - h):i + h + 1]) for i in range(len(xs))]


def position_names(n: int) -> list:
    if n == 1:
        return ["only duck"]
    mid = ["middle"] if n == 3 else ["%d from the outer end" % i for i in range(2, n)]
    return ["outer end"] + mid + ["inner end"]


class Data:
    """Everything the figures read, loaded and checked once."""

    def __init__(self, run: str, results: str):
        self.run, self.results = run, results
        self.res = read_json(os.path.join(results, "results.json"))
        rows = read_json(os.path.join(results, "episodes.json"))
        if self.res is None or rows is None:
            raise SystemExit("no results.json and episodes.json in %s: run scripts/rl/run_f1_finetune.py --stage report first" % results)
        res = self.res
        self.n, self.dry, self.pol = int(res["n"]), bool(res.get("dry_run")), res["policies"]
        self.stamp = H.DRY_STAMP if self.dry else ("INVENTED EPISODES\nnot a result" if res.get("invented") else None)   # tests/f1_fake_run.py
        self.groups = policy_groups(res)
        self.seeds = [int(s) for s in res["seeds"]]                 # the plan's order
        self.marker = {s: H.SEED_MARKERS[i % len(H.SEED_MARKERS)] for i, s in enumerate(self.seeds)}
        turns = exact_turns(res)
        self.turn_source = "the set files" if turns else "episodes.json (rounded to 0.01 degrees: a set file is not on this machine)"
        self.eps = test_rows(rows, turns)
        self.n_tests = len(self.eps.get("start", []))
        self.check()

    def check(self) -> None:
        """The episodes must give the counts in results.json, overall and per turn-needed bin."""
        for key, p in self.pol.items():
            eps = self.eps.get(key, [])
            cells = [(None, p["tests_pooled"]["all"])] + [(b, p["tests_pooled"]["by_turn_needed"][b]) for b in TURN_BIN_NAMES]
            for b, s in cells:
                got = (sum(vec(eps, "coop", b)), sum(vec(eps, "task", b)), len(vec(eps, "coop", b)))
                want = (s["cooperative"]["k"], s["task"]["k"], s["n"])
                if got != want:
                    raise SystemExit("%s, %s: episodes.json gives cooperative, task, episodes = %s, results.json has %s (turn needed from %s)"
                                     % (key, b or "all test starts", got, want, self.turn_source))
        print("episodes.json reproduces the counts in results.json (%d policies, overall and per turn-needed bin; turn needed from %s)"
              % (len(self.pol), self.turn_source))

    def label(self, key: str) -> str:
        return "start" if key == "start" else self.pol[key]["label"]

    def seed_of(self, key: str):
        return self.pol[key].get("seed")

    def mk(self, key: str) -> str:
        """The marker of a policy's seed (the starting policy has no seed)."""
        return self.marker.get(self.seed_of(key), "o")

    def eval_vec(self, key: str, mode: str):
        """0/1 task success per check-set start for a policy and a mode ("all", "hold_a", ...) from <run>/evals, or None."""
        doc = read_json(os.path.join(self.run, "evals", "%s__checks__%s.json" % (self.label(key), mode)))
        return None if doc is None else [int(bool(e["success"])) for e in sorted(doc["episodes"], key=lambda e: e["k"])]

    def replays(self, key: str):
        """A policy's push-log replays (each with "set_key"), or None when a push-log file is not there."""
        out = []
        for s in TESTS:
            doc = read_json(os.path.join(self.run, "pushlog", "%s__%s__all.json" % (self.label(key), s)))
            if doc is None:
                return None
            out += [dict(e, set_key=s) for e in doc["episodes"]]
        return out

    def test_bar(self, g: dict, field: str, bin_name: str = None) -> dict:
        m = {"coop": "cooperative", "task": "task"}[field]
        cells = [(self.pol[k]["tests_pooled"]["all"] if bin_name is None else self.pol[k]["tests_pooled"]["by_turn_needed"][bin_name])[m] for k in g["policies"]]
        return bar(cells, [vec(self.eps[k], field, bin_name) for k in g["policies"]])

    def who(self) -> str:
        """The policies, for a caption."""
        st, parts = self.res["start"], []
        for g in self.groups[1:]:
            seeds = ", ".join(str(self.seed_of(k)) for k in g["policies"])
            parts.append("%s = the pick of seed%s %s at budget %s" % (g["name"], "s" if len(g["policies"]) > 1 else "", seeds, F.both_units(g["budget"], self.n)))
        return ("Policies: the starting policy is n1 seed 1 (`%s`, sha256 `%s...`) with no training at N = %d; %s. A pick is the checkpoint at or "
                "before the budget with the most cooperative successes on the check set." % (st["path"], st["sha256"][:12], self.n, "; ".join(parts)))

    def task_text(self) -> str:
        t = self.res["task"]
        return "N = %d ducks, box %.2f m and %.2f kg, %d-step limit" % (self.n, t["box"][0], t["mass"], t["max_steps"])


# ── drawing helpers ──────────────────────────────────────────────────────────

def seed_dots(ax, x: float, width: float, b: dict, markers: list, whiskers: bool = False, size: float = 4.5) -> None:
    """Every seed of a bar as a white dot with its own marker, spread over the bar's width (left to right in seed order)."""
    m = len(b["seeds"])
    if m < 2:
        return
    for i, (s, mk) in enumerate(zip(b["seeds"], markers)):
        xi = x + (i - (m - 1) / 2) * width * 0.56 / (m - 1)
        if whiskers and s["lo"] is not None:
            ax.plot([xi, xi], [s["lo"], s["hi"]], color=H.MUTED, lw=0.8, alpha=0.8, zorder=4)
        ax.plot([xi], [s["rate"]], marker=mk, ms=size, mfc="white", mec=H.INK, mew=0.9, ls="none", zorder=5)


def mean_bar(ax, x: float, width: float, b: dict, color: str, label_value: bool = False) -> None:
    """One bar with its interval; an empty group gets an "n = 0" note in its place."""
    if not b["n"]:
        ax.text(x, 2, "n = 0", rotation=90, ha="center", va="bottom", color=H.MUTED, fontsize=7)
        return
    ax.bar(x, b["mean"], width, color=color, edgecolor="white", linewidth=1, zorder=2)
    if b["lo"] is not None:
        ax.errorbar([x], [b["mean"]], yerr=H.err(b["mean"], b["lo"], b["hi"]), fmt="none", ecolor=H.INK, lw=1.3, capsize=3, zorder=6)
    if label_value:
        top = b["hi"] if b["hi"] is not None else b["mean"]
        ax.annotate("%.1f%%" % b["mean"], (x, min(top, 100)), textcoords="offset points", xytext=(0, 4), ha="center", color=H.INK, fontsize=8, fontweight="bold")


def seed_legend(D: Data, seeds: list) -> list:
    return [plt.Line2D([], [], marker=D.marker[s], ms=5, mfc="white", mec=H.INK, mew=0.9, ls="none", label="seed %d" % s) for s in seeds]


def interval_text(D: Data) -> str:
    return ("Error bars are 95% intervals. For a bar of one policy (the starting policy, or an arm with one seed) it is the Wilson "
            "interval of its rate. For a mean of seeds it is the interval of the per-start seed mean (per start, the mean over the "
            "seeds; then the mean over starts with a normal interval), the calculation the report uses for its paired differences.")


def grouped_bars(ax, D: Data, cats: list, bars: dict, groups: list) -> None:
    """Categories on the x axis, one bar per policy group inside each, every seed as a dot."""
    w = 0.84 / len(groups)
    for ci in range(len(cats)):
        for gi, g in enumerate(groups):
            x = ci + (gi - (len(groups) - 1) / 2) * w
            b = bars[(ci, gi)]
            mean_bar(ax, x, w * 0.92, b, g["color"])
            seed_dots(ax, x, w * 0.92, b, [D.mk(k) for k in g["policies"]], size=3.6)
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(cats)
    ax.set_xlim(-0.55, len(cats) - 0.45)
    ax.set_ylim(0, 104)
    ax.grid(axis="x", visible=False)


def group_legend(D: Data, groups: list, seeds: bool = True) -> list:
    hs = [plt.Rectangle((0, 0), 1, 1, color=g["color"], label=g["name"] + (" (the rule's budget)" if g["rule"] else "")) for g in groups]
    if seeds:
        shown = [D.seed_of(k) for g in groups for k in g["policies"] if len(g["policies"]) > 1]
        hs += seed_legend(D, [s for s in D.seeds if s in shown])
    hs.append(plt.Line2D([], [], color=H.INK, lw=1.3, marker="_", ms=7, label="95% interval"))
    return hs


# ── (a) the check-set curve of every seed ─────────────────────────────────────

def fig_curve(D: Data, out: str) -> str:
    res, n = D.res, D.n
    fig, ax = plt.subplots(figsize=(9.6, 4.6))
    xmax = max([r["step"] for d in res["seeds"].values() for r in d["curve"]] + [g["budget"] for g in D.groups])
    s0 = D.pol["start"]["checks_all"]["cooperative"]
    arm_seeds = {arm: [s for s in D.seeds if res["seeds"][str(s)]["arm"] == arm] for arm in ("finetune", "specialist")}
    arm_color = {"finetune": H.COOP, "specialist": H.SPECIALIST}
    sp_rates = []
    for s in arm_seeds["specialist"]:
        last = max(res["seeds"][str(s)]["picks"].items(), key=lambda kv: int(kv[0]))[1]
        sp_rates.append(100.0 * last["coop"] / last["n"])
    if sp_rates:
        ax.axhspan(min(sp_rates), max(sp_rates), color=H.SPECIALIST, alpha=0.13, lw=0, zorder=0)
        ax.axhline(sum(sp_rates) / len(sp_rates), color=H.SPECIALIST, lw=1, ls=(0, (5, 3)), zorder=1)
    for g in D.groups:
        if g["arm"] == "finetune":
            ax.axvline(g["budget"], color=H.AXIS, lw=1, ls=":", zorder=1)
            ax.annotate("budget %s%s" % (steps_word(g["budget"]), " (the rule)" if g["rule"] else ""), (g["budget"], 103), rotation=90,
                        textcoords="offset points", xytext=(-3, 0), ha="right", va="top", color=H.MUTED, fontsize=7)
    handles = []
    for j, s in enumerate(D.seeds):
        d = res["seeds"][str(s)]
        col = arm_color[d["arm"]]
        dx = (j - (len(D.seeds) - 1) / 2) * 0.004 * xmax
        xs = [0] + [r["step"] + dx for r in d["curve"]]
        ys = [100.0 * s0["rate"]] + [100.0 * r["coop"] / r["n"] for r in d["curve"]]
        ax.plot(xs, ys, color=col, lw=1.4, alpha=0.85, zorder=3)
        for r, x, y in zip(d["curve"], xs[1:], ys[1:]):
            lo, hi = H.wilson(r["coop"], r["n"])
            ax.plot([x, x], [100 * lo, 100 * hi], color=col, lw=0.8, alpha=0.45, zorder=2)
        ax.plot(xs[1:], ys[1:], marker=D.marker[s], ms=5, mfc=col, mec="white", mew=0.8, ls="none", zorder=4)
        picked = {p["step"] for p in d["picks"].values()}
        px = [x for r, x in zip(d["curve"], xs[1:]) if r["step"] in picked]
        py = [y for r, y in zip(d["curve"], ys[1:]) if r["step"] in picked]
        ax.plot(px, py, marker="o", ms=11, mfc="none", mec=H.INK, mew=1.1, ls="none", zorder=5)
        handles.append(plt.Line2D([], [], color=col, lw=1.4, marker=D.marker[s], ms=5, mfc=col, mec="white",
                                  label="%s seed %d" % ("fine-tune" if d["arm"] == "finetune" else "specialist", s)))
    y0 = 100.0 * s0["rate"]
    ax.errorbar([0], [y0], yerr=H.err(y0, 100 * s0["ci"][0], 100 * s0["ci"][1]), fmt="D", ms=7, color=H.INK, mec="white", mew=0.8, capsize=3, lw=1.2, zorder=6)
    handles += [plt.Line2D([], [], marker="D", ms=7, color=H.INK, mec="white", ls="none", label="starting policy (no training at N = %d)" % n),
                plt.Line2D([], [], marker="o", ms=10, mfc="none", mec=H.INK, mew=1.1, ls="none", label="a checkpoint picked for a budget"),
                plt.Rectangle((0, 0), 1, 1, color=H.SPECIALIST, alpha=0.2, label="specialist picks: range of the seeds (dashes: their mean)"),
                plt.Line2D([], [], color=H.MUTED, lw=0.8, marker="|", ms=9, ls="none", label="thin bars: 95% Wilson interval of a checkpoint")]
    ax.set_xlim(-0.035 * xmax, 1.04 * xmax)
    ax.set_ylim(-3, 104)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: steps_word(v) if v > 0 else "0"))
    ax.set_xlabel("duck steps trained at N = %d (one duck's action; the starting policy's own steps at N = 2 are not counted)" % n)
    ax.set_ylabel("cooperative success on the check set,\n%% of %d starts" % s0["n"])
    top = ax.secondary_xaxis("top", functions=(lambda v: v / n, lambda v: v * n))
    top.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: steps_word(v) if v > 0 else "0"))
    top.set_xlabel("simulator steps (1 simulator step = %d duck steps)" % n, color=H.INK)
    top.tick_params(colors=H.MUTED)
    top.spines["top"].set_color(H.AXIS)
    ax.set_title("Training at N = %d: cooperative success on the check set at every kept checkpoint, every seed" % n, loc="left", pad=34)
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=8)
    H.save(fig, out, D.stamp)
    rising = [("seed %d (%s)" % (s, res["seeds"][str(s)]["arm"])) for s in D.seeds if res["seeds"][str(s)]["still_rising"]["rising"]]
    ck = lambda arm: ", ".join(steps_word(r["nominal"]) for r in res["seeds"][str(arm_seeds[arm][0])]["curve"]) if arm_seeds[arm] else "none"   # noqa: E731
    return ("**%s.** The check-set curve of every seed. %s. Cooperative success (the 80%% rule and every duck at least 1/(2N) = %.0f%% of the "
            "contact impulse) on the check set (`%s`, %d starts, clean start noise, all ducks active) at every kept checkpoint: fine-tune seeds "
            "%s (checkpoints at %s duck steps) and specialist seeds %s (checkpoints at %s), both arms starting from n1 seed 1, which is the "
            "black diamond at step 0. Bottom axis: duck steps added at N = %d (one duck's action); top axis: simulator steps (1 simulator step "
            "= %d duck steps). Thin vertical bars: the 95%% Wilson interval of each checkpoint's rate (%d starts). Rings: the checkpoints "
            "picked for a budget (the best on the check set at or before it). Orange band: the range of the specialists' picked checkpoints "
            "over the seeds, dashed line their mean. Dotted lines: the fine-tune budgets. Points are shifted sideways by up to %s duck steps "
            "so they do not hide each other; the exact step of every checkpoint is in results.md. These are check-set numbers, used to pick "
            "checkpoints; the reported numbers come from the test sets. Still rising at the last checkpoint (the last one has strictly more "
            "cooperative successes than every earlier one): %s."
            % (os.path.basename(out), D.task_text(), 100.0 / (2 * n), res["evaluation"]["sets"]["checks"], s0["n"],
               ", ".join(map(str, arm_seeds["finetune"])) or "none", ck("finetune"), ", ".join(map(str, arm_seeds["specialist"])) or "none",
               ck("specialist"), n, n, s0["n"], steps_word((len(D.seeds) - 1) / 2 * 0.004 * xmax), ", ".join(rising) or "no seed"))


# ── (b) the headline ──────────────────────────────────────────────────────────

def fig_headline(D: Data, out: str) -> str:
    res, n = D.res, D.n
    fig, ax = plt.subplots(figsize=(8.6, 4.5))
    labels, spec_mean = [], None
    for gi, g in enumerate(D.groups):
        b, t = D.test_bar(g, "coop"), D.test_bar(g, "task")
        mean_bar(ax, gi, 0.74, b, g["color"], label_value=True)
        m = len(b["seeds"])
        for i, (s, k) in enumerate(zip(b["seeds"], g["policies"])):        # every seed, on the left half of the bar
            if m < 2:
                break
            xi = gi - 0.30 + i * 0.22 / max(1, m - 1)
            ax.plot([xi, xi], [s["lo"], s["hi"]], color=H.INK, lw=0.8, alpha=0.55, zorder=4)
            ax.plot([xi], [s["rate"]], marker=D.mk(k), ms=5, mfc="white", mec=H.INK, mew=0.9, ls="none", zorder=5)
        if t["n"]:
            ax.errorbar([gi + 0.24], [t["mean"]], yerr=H.err(t["mean"], t["lo"], t["hi"]) if t["lo"] is not None else None, fmt="d", ms=6.5,
                        color=H.INK, ecolor=H.MUTED, mec="white", mew=0.8, capsize=2, lw=1, zorder=6)
        lab = g["name"] + ("\n(the rule's budget)" if g["rule"] else "\n(no training at N = %d)" % n if g["arm"] == "start" else "")
        vs = res["arms"][g["key"]].get("vs_specialist")
        if vs and b["n"]:
            c = vs["cooperative"]
            lab += "\n%+.1f points from\nthe specialist\n(%+.1f to %+.1f)" % (c["diff_points"], c["ci_points"][0], c["ci_points"][1])
        elif g["arm"] == "specialist":
            lab += "\n(the reference)"
            spec_mean = b["mean"]
        labels.append(lab)
    rule = res["decision"]["by_budget"][str(res["decision"]["rule_budget"])]
    if spec_mean is not None:
        y = spec_mean - rule["within_points"]
        ax.axhline(y, color=H.INK, lw=1, ls=(0, (5, 3)), zorder=1)
        ax.text(1.012, y, "the rule's line:\n%g points under\nthe specialists' mean" % rule["within_points"], transform=ax.get_yaxis_transform(),
                ha="left", va="center", color=H.INK, fontsize=7.5)
    ax.set_xticks(range(len(D.groups)))
    ax.set_xticklabels(labels)
    for lab in ax.get_xticklabels():
        lab.set_color(H.INK)
    ax.set_xlim(-0.55, len(D.groups) - 0.45)
    ax.set_ylim(0, 108)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("success, %% of %d test starts\n(clean and L2 sets pooled)" % D.n_tests)
    ax.set_title("Does the 2-duck policy reach N = %d cheaply? Cooperative success on the test sets" % n, loc="left")
    shown = [D.seed_of(k) for g in D.groups for k in g["policies"] if len(g["policies"]) > 1]
    hs = [plt.Rectangle((0, 0), 1, 1, color=H.COOP, label="bar: cooperative success (mean of the seeds)")]
    hs += seed_legend(D, [s for s in D.seeds if s in shown])
    hs += [plt.Line2D([], [], marker="d", ms=6.5, color=H.INK, mec="white", ls="none", label="task success, 80% rule (mean of the seeds)"),
           plt.Line2D([], [], color=H.INK, lw=1.3, marker="_", ms=7, label="95% interval")]
    ax.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, -0.36), ncol=4, fontsize=8)
    H.save(fig, out, D.stamp)
    nums = []
    for g in D.groups:
        b = D.test_bar(g, "coop")
        if b["n"]:
            per = "; seeds " + ", ".join("%.1f%%" % s["rate"] for s in b["seeds"]) if len(b["seeds"]) > 1 else ""
            ci = " (%.1f to %.1f)" % (b["lo"], b["hi"]) if b["lo"] is not None else ""
            nums.append("%s %.1f%%%s%s" % (g["name"], b["mean"], ci, per))
    return ("**%s.** The headline: cooperative success at N = %d. %s. %s Sets: the clean and the L2 test sets pooled, %d starts per policy "
            "(never trained on; the two sets share most box poses, so these are not %d independent poses). Bars: cooperative success (the "
            "80%% rule and every duck at least 1/(2N) of the contact impulse), the mean of the seeds; the number above each bar is that mean. "
            "White markers: each seed's own rate with its 95%% Wilson interval (thin line). Black diamonds: task success under the 80%% "
            "rule, mean of the seeds, with its interval in grey. %s Under each bar: the paired difference from the specialist in percentage points with its 95%% interval (per "
            "start, seeds averaged), as in results.json. Dashed line: %g points under the specialists' mean; the decision rule asks the "
            "fine-tune at %s duck steps to be at or above it. Values: %s. Decision rule as scored by the report: %s"
            % (os.path.basename(out), n, D.task_text(), D.who(), D.n_tests, D.n_tests, interval_text(D), rule["within_points"],
               steps_word(res["decision"]["rule_budget"]), "; ".join(nums), res["decision"]["sentence"]))


# ── (c) cooperative success by turn needed ────────────────────────────────────

def fig_by_turn(D: Data, out: str) -> str:
    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    bars = {(ci, gi): D.test_bar(g, "coop", b) for ci, b in enumerate(TURN_BIN_NAMES) for gi, g in enumerate(D.groups)}
    counts = [bars[(ci, 0)]["n"] for ci in range(len(TURN_BIN_NAMES))]
    grouped_bars(ax, D, ["%s deg\n(%d starts)" % (b, c) for b, c in zip(TURN_BIN_NAMES, counts)], bars, D.groups)
    ax.set_xlabel("turn needed at the start (clockwise positive; a big turn is above +45 deg)")
    ax.set_ylabel("cooperative success, % of the bin's starts")
    ax.set_title("Cooperative success by turn needed, N = %d (clean and L2 test sets pooled)" % D.n, loc="left")
    ax.legend(handles=group_legend(D, D.groups), loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=5, fontsize=8)
    H.save(fig, out, D.stamp)
    return ("**%s.** Cooperative success by turn needed. %s. %s Sets: the clean and L2 test sets pooled, %d starts per policy, split by "
            "turn needed (the clockwise rotation that points the box's pushing face at the target centre, `copush.angles.turn_needed_deg`; "
            "bins %s degrees with %s starts). Bars: cooperative success, the mean of the seeds; white markers: each seed. %s A bin with no "
            "start is marked \"n = 0\". Turn needed is read from %s."
            % (os.path.basename(out), D.task_text(), D.who(), D.n_tests, ", ".join(TURN_BIN_NAMES), ", ".join(map(str, counts)),
               interval_text(D), D.turn_source))


# ── (d) push share by position during big turns ───────────────────────────────

def fig_push_share(D: Data, out: str) -> str:
    res, n = D.res, D.n
    groups = [g for g in D.groups if g["key"] in res["push_by_arm"]]
    names = position_names(n)
    fig, axes = plt.subplots(1, max(1, len(groups)), figsize=(3.1 * max(1, len(groups)) + 0.8, 3.7), sharey=True, squeeze=False)
    notes = []
    for ax, g in zip(axes[0], groups):
        ps = res["push_by_arm"][g["key"]]
        reps = sum((D.pol[k].get("replays") or {}).get("episodes", 0) for k in g["policies"])
        sh = ps["share_by_position"] if ps else []
        turned = ps["episodes_with_turning"] if ps else 0
        if ps and all(c["n"] for c in sh):
            x = list(range(n))
            y = [100 * c["mean"] for c in sh]
            ax.bar(x, y, 0.7, color=H.POS[:n], edgecolor="white", linewidth=1, zorder=2)
            for xi, c, v in zip(x, sh, y):
                ax.errorbar([xi], [v], yerr=H.err(v, 100 * c["lo"], 100 * c["hi"]), fmt="none", ecolor=H.INK, lw=1.2, capsize=3, zorder=6)
                ax.annotate("%.0f%%" % v, (xi, 100 * c["hi"]), textcoords="offset points", xytext=(0, 4), ha="center", color=H.INK, fontsize=8)
            pols = [k for k in g["policies"] if D.pol[k].get("push") and all(c["n"] for c in D.pol[k]["push"]["share_by_position"])]
            if len(g["policies"]) > 1:
                for i, k in enumerate(pols):
                    xs = [xi + (i - (len(pols) - 1) / 2) * 0.16 for xi in x]
                    ax.plot(xs, [100 * c["mean"] for c in D.pol[k]["push"]["share_by_position"]], marker=D.mk(k), ms=4.5,
                            mfc="white", mec=H.INK, mew=0.9, ls="none", zorder=5)
        else:
            ax.text((n - 1) / 2, 50, "n = 0\n" + ("no replayed episode" if not reps else "the box never turned at\n10 deg per second in any replay"),
                    ha="center", va="center", color=H.MUTED, fontsize=8)
        ax.axhline(100.0 / n, color=H.MUTED, ls="--", lw=1, zorder=1)
        ax.set_title("%s%s\n%d of %d replays turned" % (g["name"], ", seeds pooled" if len(g["policies"]) > 1 else "", turned, reps), loc="left", fontsize=9)
        ax.set_xticks(range(n))
        ax.set_xticklabels(names)
        ax.set_xlim(-0.6, n - 0.4)
        ax.set_ylim(0, 100)
        ax.grid(axis="x", visible=False)
        notes.append("%s: %d replays, %d with turning steps" % (g["name"], reps, turned))
    axes[0][0].set_ylabel("share of the contact force\nwhile the box turns, %")
    shown = [D.seed_of(k) for g in groups for k in g["policies"] if len(g["policies"]) > 1]
    hs = seed_legend(D, [s for s in D.seeds if s in shown]) + [plt.Line2D([], [], color=H.MUTED, ls="--", lw=1, label="equal shares (1/%d)" % n),
                                                               plt.Line2D([], [], color=H.INK, lw=1.2, marker="_", ms=7, label="95% interval over episodes")]
    fig.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=len(hs), fontsize=8)
    fig.suptitle("Who pushes during big turns? Share of the contact force by where the duck stands along the box (N = %d)" % n,
                 x=0.06, y=1.0, ha="left", va="bottom", fontsize=10, color=H.INK)
    H.save(fig, out, D.stamp)
    return ("**%s.** Push share by position during big turns. %s. %s Episodes: replays with the per-step push log of the first big-turn "
            "starts (turn needed above +45 degrees) by id of the clean and of the L2 test set (%s). Per episode, each duck's share of the "
            "contact force over the steps in which the box rotates at least 10 degrees per second; ducks are ordered by where they stand "
            "along the box, from the outer end of the turn (the end that swings forward) to the inner end. Bars: the mean over the "
            "episodes that have such steps, the seeds' episodes pooled; error bars: the normal 95%% interval of that mean over episodes "
            "(the seeds replay the same starts, so pooled episodes are not independent starts); white markers: each seed's own mean. "
            "Dashed line: equal shares, 1/%d. No reward term asks for any split. A panel with no episode that turned says \"n = 0\"."
            % (os.path.basename(out), D.task_text(), D.who(), "; ".join(notes) or "no policy has replays", n))


# ── (e) how big-turn episodes end ─────────────────────────────────────────────

def fig_endings(D: Data, out: str) -> str:
    fig, ax = plt.subplots(figsize=(10.2, 4.3))
    x, xs, ticks, centres, rows = 0.0, [], [], [], []
    for g in D.groups:
        first = x
        for k in g["policies"]:
            eps = [e for e in D.eps[k] if turn_bin(e["t"]) == BIG]
            s = D.pol[k]["tests_pooled"]["by_turn_needed"][BIG]
            rows.append((x, ending_counts(eps), len(eps), s["task"]))
            xs.append(x)
            ticks.append("seed %d" % D.seed_of(k) if D.seed_of(k) is not None else "n1 seed 1")
            x += 1.0
        centres.append(((first + x - 1.0) / 2, g["name"] + (" (the rule)" if g["rule"] else "")))
        x += 0.55
    ymax = max([r[2] for r in rows] + [1])
    for xi, counts, n_big, task in rows:
        if not n_big:
            ax.text(xi, 0.02 * ymax, "n = 0", rotation=90, ha="center", va="bottom", color=H.MUTED, fontsize=7)
            continue
        bottom = 0
        for c in END_CATS:
            v = counts[c]
            if not v:
                continue
            ax.bar(xi, v, 0.8, bottom=bottom, color=END_COLORS[c], edgecolor="white", linewidth=1.2, hatch=H.HATCH.get(c), zorder=2)
            if v >= 0.06 * ymax:
                dark = c in ("cooperative success", "fall", "timeout, angle off")
                ax.annotate(str(v), (xi + 0.18, bottom + v / 2), ha="center", va="center", color="white" if dark else H.INK, fontsize=7.5, fontweight="bold")
            bottom += v
        ax.errorbar([xi - 0.18], [task["k"]], yerr=H.err(task["k"], task["ci"][0] * n_big, task["ci"][1] * n_big), fmt="_", ms=7, color=H.INK,
                    lw=1.2, capsize=2.5, zorder=6)
    ax.set_xticks(xs)
    ax.set_xticklabels(ticks, fontsize=7.5)
    for c, name in centres:
        ax.text(c, -0.13, name, transform=ax.get_xaxis_transform(), ha="center", va="top", color=H.INK, fontsize=8.5)
    ax.set_xlim(-0.7, (xs[-1] if xs else 0) + 0.7)
    ax.set_ylim(0, ymax * 1.05)
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("big-turn episodes\n(turn needed above +45 deg)")
    ax.set_title("How big-turn episodes end, every policy (N = %d, clean and L2 test sets pooled)" % D.n, loc="left")
    present = [c for c in END_CATS if any(r[1][c] for r in rows)]
    hs = [plt.Rectangle((0, 0), 1, 1, facecolor=END_COLORS[c], hatch=H.HATCH.get(c), edgecolor="white", label=c) for c in present]
    hs.append(plt.Line2D([], [], color=H.INK, lw=1.2, marker="_", ms=7, label="task successes with their 95% Wilson interval"))
    ax.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=4, fontsize=8)
    H.save(fig, out, D.stamp)
    n_big = rows[0][2] if rows else 0
    return ("**%s.** How big-turn episodes end. %s. %s Episodes: the starts of the clean and L2 test sets with turn needed above +45 "
            "degrees, %d per policy; one bar per policy, so every seed is its own bar. Stacked counts from the bottom: cooperative "
            "success, task success with a duck under 1/(2N) of the contact impulse, then the failures by how they ended (timeout with "
            "the box angle more than 15 degrees off, timeout with the angle within 15 degrees, a duck fell, other: the box tipped or was "
            "lost). Numbers in the bars are episodes (segments under 6%% of the axis are not numbered). The black mark with whiskers at "
            "the left of each bar is the number of task successes with its 95%% Wilson interval, in episodes; the segments themselves "
            "are counts and carry no interval. The endings are those of the run's results tables, not the overshoot measures."
            % (os.path.basename(out), D.task_text(), D.who(), n_big))


# ── (f) push force over time for one big-turn episode ─────────────────────────

def fig_force(D: Data, out: str):
    seed, row = rule_pick(D.res)
    if row is None:
        return None, "no fine-tune pick at the rule's budget in results.json"
    key = next(k for g in D.groups if g["rule"] for k in g["policies"] if D.seed_of(k) == seed)
    reps = D.replays(key)
    if reps is None:
        return None, "no push log for `%s` in %s/pushlog" % (row["label"], D.run)
    e, kind = force_episode(reps)
    if e is None:
        return None, "the push log of `%s` has no episode" % row["label"]
    pl = e["push_log"]
    order = R.position_order(pl)
    names = position_names(len(order))
    t = [r["t"] for r in pl]
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(9.2, 6.6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.5, 1], "hspace": 0.16})
    start = None
    for r in pl + [None]:                                           # shade the steps in which the box turns
        on = r is not None and r["turn"] is not None
        if on and start is None:
            start = r["t"] - O.DT
        if not on and start is not None:
            for ax in (a1, a2):
                ax.axvspan(start, (r["t"] - O.DT) if r else t[-1], color="#000000", alpha=0.07, lw=0, zorder=0)
            start = None
    for d, col, name in zip(order, H.POS, names):
        f = [r["ducks"][d]["force"] for r in pl]
        a1.plot(t, f, color=col, lw=0.6, alpha=0.45, zorder=2)
        a1.plot(t, running_mean(f), color=col, lw=2, solid_capstyle="round", zorder=3, label="%s (duck %s)" % (name, d.split("_")[-1].upper()))
    a1.set_ylabel("contact force on the box, N\n(thick: 1 s running mean)")
    a1.set_ylim(bottom=0)
    a1.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, title="duck, by where it stands\nalong the box in the turn", title_fontsize=8, alignment="left")
    head = O.unwrap_deg([r["yaw_error_deg"] for r in pl])
    need = [-v for v in O.unwrap_deg([r["aim_deg"] for r in pl])]
    a2.axhspan(-O.TOL, O.TOL, color="#000000", alpha=0.06, lw=0)
    a2.axhline(0, color=H.AXIS, lw=1)
    a2.plot(t, head, color=H.HEAD, lw=2, label="box heading minus\nthe target's heading")
    a2.plot(t, need, color=H.TASK, lw=2, label="turn still needed to point\nthe pushing face at the\ntarget centre (clockwise +)")
    a2.set_ylabel("degrees")
    a2.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)
    a3.plot(t, [100 * r["overlap"] for r in pl], color=H.INK, lw=2)
    a3.axhline(100 * O.IN_TARGET_OVERLAP, color=H.MUTED, ls="--", lw=1)
    a3.annotate("80% rule", (t[0], 100 * O.IN_TARGET_OVERLAP), textcoords="offset points", xytext=(2, 3), color=H.MUTED, fontsize=7.5)
    a3.set_ylim(0, 104)
    a3.set_ylabel("box inside\nthe target, %")
    a3.set_xlabel("time in the episode (s); grey: steps in which the box turns at 10 deg per second or more")
    a3.set_xlim(0, t[-1])
    turn = -pl[0]["aim_deg"]
    what = "task success" if e["success"] else ("a duck fell" if any(e["fell"]) else e["reason"])
    a1.set_title("Push force over time in one big-turn episode (N = %d)\nfine-tune seed %d at budget %s, %s set start %d: %s\nturn needed %.0f deg, "
                 "%d steps, ended: %s, %.0f%% of the box inside at the end" % (D.n, seed, steps_word(int(row["budget"])), e["set_key"], e["id"], kind, turn,
                                                                            len(pl), what, 100 * pl[-1]["overlap"]), loc="left")
    H.save(fig, out, D.stamp)
    clip = next((c for c in D.res.get("clips") or [] if c["kind"] == "big_turn_success"), None)
    same = ""
    if clip and kind == "big-turn cooperative success":
        same = (" It is the episode of the clip `%s`." % clip["file"] if (clip["set"], clip["id"], clip["label"]) == (e["set_key"], e["id"], row["label"])
                else " NOTE: the run's clip `%s` shows another episode (%s set start %d)." % (clip["file"], clip["set"], clip["id"]))
    shares = ", ".join("%s %.0f%%" % (nm, 100 * s) for nm, s in zip(names, [e["contact_share"][sorted(pl[0]["ducks"]).index(d)] for d in order])
                       if s is not None)
    return out, ("**%s.** Push force over time in one big-turn episode. %s. Policy: the fine-tune pick of seed %d at budget %s (checkpoint "
                 "`%s`, %s), the fine-tune pick at the rule's budget that is best on the check set (ties to the lower seed), the policy the "
                 "run's clips come from. Episode: %s set start %d, turn needed %.0f degrees, %d steps, ended: %s, cooperative: %s. It was "
                 "chosen by the plan's rule among this policy's %d push-log replays: the big-turn cooperative success of median length "
                 "(lower middle, ties to the lowest start id, then the clean set); when the policy has no big-turn cooperative success "
                 "the big-turn failure with the most box inside at the end is shown, and the title says so. Here: %s.%s Top: each duck's "
                 "contact force on the box per step (thin) and its 1 s running mean (thick), ducks named by where they stand along the box "
                 "during the turn (outer end = the end that swings forward). Middle: the box's heading against the target's heading, and "
                 "the turn still needed to point the pushing face at the target centre; the band is within 15 degrees. Bottom: the share of "
                 "the box inside the target. Grey: steps in which the box turns at 10 degrees per second or more. Contact-impulse shares "
                 "over the whole episode: %s. One episode, so there are no error bars."
                 % (os.path.basename(out), D.task_text(), seed, F.both_units(int(row["budget"]), D.n), row["label"], F.both_units(row["step"], D.n),
                    e["set_key"], e["id"], turn, len(pl), what, "yes" if e["cooperative"] else "no", len(reps), kind, same, shares or "n/a"))


# ── (g) the held-still test ───────────────────────────────────────────────────

def fig_held(D: Data, out: str) -> str:
    n = D.n
    ducks = "abcde"[:n]
    place = {0: "left end", n - 1: "right end"}
    cats = ["all ducks active"] + ["duck %s held still\n(%s)" % (d.upper(), place.get(i, "middle")) for i, d in enumerate(ducks)]
    modes = ["all"] + ["hold_%s" % d for d in ducks]
    bars, missing = {}, False
    for ci, mode in enumerate(modes):
        for gi, g in enumerate(D.groups):
            cells, vecs = [], []
            for k in g["policies"]:
                p = D.pol[k]
                if mode == "all":
                    cells.append(p["checks_all"]["task"] if k == "start" else Z.cell(p["check_pick"]["task"], p["check_pick"]["n"]))
                else:
                    cells.append(p["held_still_checks"][mode[-1]]["task"])
                vecs.append(D.eval_vec(k, mode))
            have = all(v is not None for v in vecs)
            missing = missing or not have
            bars[(ci, gi)] = bar(cells, vecs if have else None)
    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    grouped_bars(ax, D, cats, bars, D.groups)
    n_checks = bars[(0, 0)]["n"]
    ax.set_ylabel("task success (80%% rule) on the check set,\n%% of %d starts" % n_checks)
    ax.set_title("The held-still test at N = %d: task success with all ducks, and with one duck made to stand still" % n, loc="left")
    ax.legend(handles=group_legend(D, D.groups), loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=5, fontsize=8)
    H.save(fig, out, D.stamp)
    return ("**%s.** The held-still test. %s. %s Set: the check set (`%s`, %d starts, clean start noise). Measure: task success under the 80%% "
            "rule (not cooperative success: with a duck held still, a success is by definition not cooperative). First group of bars: all "
            "ducks active; then each duck in turn is given the stand-still action for the whole episode (duck A stands at the left end of "
            "the box seen along the pushing direction, the outer end of the clockwise turn a big-turn start needs). Task success with a "
            "duck held still is reported as a cost: on the constant-load box a team missing one duck can sometimes finish, so it is not "
            "expected to be zero; cooperation is read from cooperative success. Bars: the mean of the seeds; white markers: each seed. %s%s"
            % (os.path.basename(out), D.task_text(), D.who(), D.res["evaluation"]["sets"]["checks"], n_checks, interval_text(D),
               " NOTE: some check-set episode files were not in %s/evals, so the bars of those groups show the mean of the seeds' rates "
               "without an interval." % D.run if missing else ""))


# ── main ─────────────────────────────────────────────────────────────────────

FIGURES = (("check_curve.png", fig_curve), ("headline_cooperative.png", fig_headline), ("success_by_turn_needed.png", fig_by_turn),
           ("push_share_by_position.png", fig_push_share), ("big_turn_endings.png", fig_endings), ("held_still.png", fig_held))


def make(run: str, results: str, out: str, recount: str = None) -> list:
    """Draw every figure into `out` and write captions.md there. Returns [(file name or None, caption or note)]."""
    H.setup()
    D = Data(run, results)
    os.makedirs(rp(out), exist_ok=True)
    done = []
    for name, f in FIGURES:
        done.append((name, f(D, os.path.join(rp(out), name))))
    path, cap = fig_force(D, os.path.join(rp(out), "push_force_over_time.png"))
    done.insert(5, ("push_force_over_time.png" if path else None, cap if path else "push_force_over_time.png was not drawn: " + cap))
    recount = recount or os.path.join(results, "overshoot_recount.json")
    rc = read_json(recount)
    if rc is not None and "groups" in rc:
        done.append(("overshoot_measures.png", OM.draw(rc, os.path.join(rp(out), "overshoot_measures.png"), D.stamp)))
    else:
        done.append((None, "overshoot_measures.png was not drawn: no f1 recount at `%s` (make it with `/usr/bin/python3 "
                           "scripts/rl/overshoot_recount.py --f1-run %s --f1-results %s --out %s`, then run this script again)."
                     % (recount, run, os.path.join(results, "results.json"), recount)))
    L = ["# f1 figure captions", "",
         "Made by `scripts/viz/f1_finetune.py` on %s from `%s` (results.json written %s) and `%s`. One caption per figure, ready to paste.%s"
         % (time.strftime("%Y-%m-%d"), results, D.res["created"], run,
            " **DRY RUN: a few thousand training steps and a handful of starts; the numbers mean nothing.**" if D.dry else
            " **INVENTED EPISODES (tests/f1_fake_run.py), not a result.**" if D.stamp else ""), ""]
    for name, cap in done:
        L += ["## %s" % name if name else "## Not drawn", "", cap, ""]
    with open(os.path.join(rp(out), "captions.md"), "w") as fh:
        fh.write("\n".join(L))
    print("%s: %d figures and captions.md" % (out, sum(1 for name, _ in done if name)))
    for name, cap in done:
        if not name:
            print("NOT DRAWN: " + cap)
    return done


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", default=F.RUN, help="the run folder with evals/ and pushlog/ (default: %s)" % F.RUN)
    ap.add_argument("--results", default="%s/results" % E, help="the folder with results.json and episodes.json")
    ap.add_argument("--out", default="%s/figures" % E, help="where the PNGs and captions.md go")
    ap.add_argument("--recount", default=None, help="the f1 overshoot recount JSON (default: <results>/overshoot_recount.json)")
    a = ap.parse_args()
    make(a.run, a.results, a.out, a.recount)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
