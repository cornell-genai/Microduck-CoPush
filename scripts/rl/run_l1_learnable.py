#!/usr/bin/env python3
"""Stage 3, l1: is the N = 3 task (three ducks) learnable on a given box? A short, parametrized sibling of f1
(scripts/rl/run_f1_finetune.py): the N = 3 specialist, warm-started from n1 seed 1, 2 seeds, 1,000,000 duck steps each,
every checkpoint on that box's check set with the tipping measurements of scripts/rl/tip_eval.py.

    one seed per cloud pod (two pods, one job each), then the report on the machine that has both run folders:
    scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --seeds 1 --workers $WORKERS --stage start train --max-projected-hours 3 > runs/l1_a_s1.log 2>&1
    scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --seeds 2 --workers $WORKERS --stage train --max-projected-hours 3 > runs/l1_a_s2.log 2>&1
    scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --stage report figure > runs/l1_a_report.log 2>&1
    scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --seeds 1 --dry-run > runs/l1_a_dry.log 2>&1     # tiny end-to-end test
    scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --stage config > runs/l1_a_config.log 2>&1      # (re)write config-a.yaml

Words. A duck is a simulated MicroDuck robot; N is the number of ducks; PPO is proximal policy optimization, the training
method. A duck step is one duck's action, the unit stage.py counts; at N = 3, 3 duck steps are 1 simulator step. Every
step count is duck steps ADDED at N = 3 (the starting policy's own steps are not counted), and both units are logged.

The box (--variant). `current` is the f1 training config as it is (the box in use). a, b and c are the box-shape variants
of scripts/rl/box_variants.py: the f1 training config with four lines taken from the variant's task config
(experiments/stage3-scaling/configs/variants/n3-{a,b,c}.yaml): box.size, box.com_offset_z_m, env.contact_setback and
env.max_steps. Nothing else of the task, the reward or PPO changes, and the run stops if the variant's task config
differs from f1's in anything else. The training config is GENERATED (build_config, deterministic) and written to
experiments/stage3-scaling/decentralized/l1-learnable/config-<variant>.yaml: by `--stage config`, or by any other stage
when the file is not there yet. A file that is there but is no longer what the generator gives (the variant's step
limit was rewritten, say) stops every stage but `config`, so a run never trains on a config other than the tracked one.

The rule, fixed before any run (scored by `report`, never changed here): the N = 3 task with the chosen box is learnable
if BOTH seeds reach at least 30% cooperative success (60 of 200) on the check set at their best checkpoint within 1M
duck steps, AND the tip-over rate at that checkpoint is under 10%.
    best checkpoint  the checkpoint of the seed with the most cooperative successes; ties go to the earliest. Nothing
                     else is looked at (not task success, not tipping).
    tip-over rate    the share of the check episodes with `tipped_or_propped` (tip_eval): the episode ended `box_tipped`,
                     or the box tilt was at least 15 degrees for at least 10 consecutive steps (2 s). The plain
                     `box_tipped` share is reported next to it.
    not scored       a seed of the plan has no evaluations, or not all of its checkpoints, or an evaluation is not complete.

Stages (--stage, default: start train report figure):
  config   write the generated training config of the variant (see above).
  start    the starting policy (0 steps) on the check set, once per variant: only the process that has the plan's first
           seed among its --seeds runs it, every other process skips it.
  train    per seed (--seeds): stage.py once per leg (it resumes from the seed's last checkpoint), then the checkpoint on
           the check set (all ducks active, clean starts: the set file's start_noise is none). Legs: a timing leg at the
           last PPO update at or before 100,000 duck steps (98,304; trained and timed, NOT evaluated, not part of the
           curve), then the checkpoints at the last update at or before 200k, 400k, 600k, 800k and 1M (196,608, 399,360,
           595,968, 798,720, 995,328: f1's rounding, so no budget is exceeded). Every checkpoint is kept.
  report   reads the evaluations that are there (no simulator) and writes curve.json, curve.md, gate.json and
           episodes.json to the results folder.
  figure   scripts/viz/l1_learnable.py on those results.

Timing. After the timing leg the seed's speed is logged (seconds per 100k duck steps), with the projected finish time of
this seed and the projected hours and cost of this process at --price-per-hour; the projection is made again after the
seed's first evaluated checkpoint, when the evaluation speed of this machine is known. With --max-projected-hours H the
process stops cleanly (exit code 3) when the projection for this process, made from its first seed, is above H. A
rerun continues from the last checkpoint.

Two processes on two pods. Give them disjoint --seeds. Each process writes only <run>/s<seed>/ and
<run>/evals/s<seed>@<steps>/ of its own seeds (the process with the plan's first seed also <run>/evals/start/), so the
two run folders can be copied into one. `report` merges what it finds and never writes into the run folder.

Files. Run folder runs/stage3-scaling/l1-<variant>/ (a dry run: runs/stage3-scaling/dryrun/l1-<variant>/, with its
results and figures inside it, so nothing real is overwritten). Each evaluation is a tip_eval run folder
(run.json, batches/, episodes.json; finished batches are cached and a rerun resumes), so
`tip_eval.py report --runs <run>/evals/s1@600000` and `tip_eval.py gifs` work on it as they are.
"""
from __future__ import annotations

import argparse
import copy
import os
import subprocess
import sys
import time

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import box_variants as BV  # noqa: E402
import run_f1_finetune as F  # noqa: E402
import scaling_setup as S  # noqa: E402
import tip_eval as T  # noqa: E402
from copush.angles import turn_needed_deg  # noqa: E402
from copush.experiments import load_stage  # noqa: E402

E = "experiments/stage3-scaling/decentralized/l1-learnable"
RUN_ROOT = S.RUN                                              # runs/stage3-scaling
VARIANTS = BV.VARIANTS                                        # current, a, b, c
STAGES = ("config", "start", "train", "report", "figure")
DEFAULT_STAGES = ("start", "train", "report", "figure")
ARM = "specialist"                                            # l1 has one arm: the f1 specialist recipe
SHAPE_LINES = (("box", "size"), ("box", "com_offset_z_m"), ("env", "contact_setback"), ("env", "max_steps"))
TASK_MAY_DIFFER = {"controller.include_partner", "controller.mode", "rl.eval_every"}     # a task config sets no controller (as n3.yaml)
PLAN = {                                                      # the run, written into every generated config as its `l1` block
    "seeds": [1, 2],
    "checkpoints": [200000, 400000, 600000, 800000, 1000000],   # duck steps; saved at the last PPO update at or before each
    "budget": 1000000,                                        # the rule looks at checkpoints within this many duck steps
    "timing_at": 100000,                                      # the timing leg: the last PPO update at or before this
    "dedup_steps": 3000,                                      # as f1 (no two of these checkpoints are that close)
    "history_steps": 4,                                       # the policy's stacked views, for the evaluation env (as n1 and f1)
    "rule": {"cooperative_pct_min": 30, "tip_over_pct_below": 10},
    "dry_run": {"n_envs": 1, "starts": 2, "seeds": [1], "checkpoints": [1600, 2400], "timing_at": 800, "dedup_steps": 100},
}
RULE_TEXT = ("The N = 3 task with the chosen box is learnable if BOTH specialist seeds reach at least 30% cooperative success (60 of 200; "
             "task success under the 80% rule with each duck at least 1/(2N) of the contact impulse) on the N = 3 check set at their "
             "best checkpoint within 1M duck steps, AND the tip-over rate at that checkpoint is under 10%.")
TIP_TEXT = ("Tip-over rate: the share of the check episodes with `tipped_or_propped` true: the episode ended `box_tipped`, or the box "
            f"tilt was at least {T.PROP_TILT_DEG:.0f} degrees for at least {T.PROP_STEPS} consecutive control steps (2 s).")


# ── small helpers (no simulator; tests/test_l1_learnable.py) ─────────────────

def flat(d: dict, p: str = "") -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, p + k + "."))
        else:
            out[p + k] = v
    return out


def flat_diff(a: dict, b: dict) -> dict:
    """{dotted key: (a's value, b's value)} for every leaf that differs between two nested dicts."""
    a, b = flat(a), flat(b)
    return {k: (a.get(k, "<absent>"), b.get(k, "<absent>")) for k in sorted(set(a) | set(b)) if a.get(k, "<absent>") != b.get(k, "<absent>")}


def read_text(path: str):
    p = S.rp(path)
    return open(p).read() if os.path.isfile(p) else None


def write_text(path: str, text: str) -> None:
    p = S.rp(path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f:
        f.write(text)
    os.replace(p + ".tmp", p)


def hours(seconds) -> str:
    return "n/a" if seconds is None else f"{seconds / 3600:.2f} h"


# ── the generated training config ────────────────────────────────────────────

def config_path(variant: str) -> str:
    return f"{E}/config-{variant}.yaml"


def variant_shape(variant: str) -> dict:
    """The four shape lines of a variant, read from its resolved task config: {(section, key): value}."""
    from copush.sim import box_com_offset
    _, vc = load_stage(BV.CONFIG[variant])
    return {("box", "size"): [float(x) for x in vc["box"]["size"]], ("box", "com_offset_z_m"): box_com_offset(vc),
            ("env", "contact_setback"): float(vc["env"]["contact_setback"]), ("env", "max_steps"): int(vc["env"]["max_steps"])}


def build_config(variant: str) -> dict:
    """The l1 training config of a variant as a stage file (what stage.py reads): the f1 training config with, for a, b
    and c, the four shape lines of the variant's task config. `current` keeps every line of f1's overrides. The stage
    keys that are not training settings change too: the name, the run folder, the check set (the variant's), no test
    sets (a variant has none and l1 reads the check set only), and the `l1` block in place of f1's."""
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}, got {variant!r}")
    d = yaml.safe_load(open(S.rp(F.CONFIG)))
    f1 = d.pop("f1")
    d.pop("test_sets", None)
    what = "the f1 training config as it is" if variant == "current" else \
        f"the f1 training config with box.size, box.com_offset_z_m, env.contact_setback and env.max_steps of {BV.CONFIG[variant]}"
    d.update(name=f"stage3-l1-{variant}", change=f"l1 learnability check on N = 3 box `{variant}` ({BV.WHAT[variant]}): {what}",
             out=f"{RUN_ROOT}/l1-{variant}/s1", results=f"{E}/results", check_set=BV.CHECK_SET[variant])
    if variant != "current":
        for (sec, key), v in variant_shape(variant).items():
            d["overrides"][sec][key] = v
    d["steps"] = PLAN["budget"]
    d["l1"] = {"n": f1["n"], "variant": variant, "task_config": BV.CONFIG[variant],
               "start": f1["start"], "start_sha256": f1["start_sha256"], "start_steps": f1["start_steps"], "n1_config": f1["n1_config"],
               **copy.deepcopy(PLAN)}
    return d


def config_text(variant: str) -> str:
    """The file's text: a header and the config (the same text on every machine, every time)."""
    cur = variant == "current"
    head = [f"# Stage 3, l1 (is the N = 3 task learnable on this box?): box `{variant}` = {BV.WHAT[variant]}.",
            "# GENERATED, do not edit by hand:",
            f"#   scripts/rl.sh scripts/rl/run_l1_learnable.py --variant {variant} --stage config",
            f"# from the f1 training config ({F.CONFIG})" + ("." if cur else ""),
            *([] if cur else [f"# and the variant's task config ({BV.CONFIG[variant]})."]),
            "# Against f1's config: " + ("no training setting differs." if cur else
                                         "overrides.box.size, box.com_offset_z_m, env.contact_setback and env.max_steps are the variant's;"),
            *([] if cur else ["# nothing else of the task, the reward or PPO (proximal policy optimization) differs."]),
            "# Not training settings: name, change, out, results, check_set (this box's), no test_sets, and the l1 block",
            "# (2 seeds, 1,000,000 duck steps each, checkpoints every 200,000, the rule's two numbers) in place of f1's.",
            "# tests/test_l1_learnable.py checks that this file is what the generator gives and where it differs from f1's.", ""]
    return "\n".join(head) + yaml.safe_dump(build_config(variant), sort_keys=False, default_flow_style=None, width=130, allow_unicode=True)


def write_config(variant: str, force: bool = False) -> str:
    """Write the tracked config file when it is not there (or, with force, when it is not the generator's text).
    Returns "unchanged", "written" or "rewritten"; stops on a stale file without force."""
    path, text = config_path(variant), config_text(variant)
    old = read_text(path)
    if old == text:
        return "unchanged"
    if old is not None and not force:
        raise SystemExit(f"{path} is not what the generator gives now (the f1 config or {BV.CONFIG[variant]} changed after it was "
                         f"written). Look at the difference, then rewrite it with --variant {variant} --stage config and commit it; "
                         "nothing was run")
    write_text(path, text)
    return "written" if old is None else "rewritten"


def check_task(variant: str, cfg: dict, dry: bool = False) -> dict:
    """Stop unless the resolved training config is the variant's task: it may differ from the variant's task config
    (with the policy's stacked views) only in the controller and rl.eval_every, which a task config does not set.
    Returns the variant's evaluation config (clean starts)."""
    task = BV.variant_cfg(variant, extra={"obs": {"history_steps": PLAN["history_steps"]}})
    bad = {k: v for k, v in flat_diff(cfg, task).items() if k not in TASK_MAY_DIFFER and not (dry and k == "ppo.n_envs")}
    if bad:
        raise SystemExit(f"the training config is not the task of {BV.CONFIG[variant]}: {bad}. l1 changes only box.size, "
                         "box.com_offset_z_m, env.contact_setback and env.max_steps from f1; a variant that changes anything else "
                         "needs its own plan")
    return BV.variant_cfg(variant, noise=S.CLEAN_NOISE, extra={"obs": {"history_steps": PLAN["history_steps"]}})


# ── the schedule ─────────────────────────────────────────────────────────────

def legs(c) -> list:
    """[(the plan's step, the real step, evaluated)] per training leg: the timing leg, then the kept checkpoints."""
    cks = F.planned_checkpoints(c, ARM)
    t_nom = int(c.f["timing_at"])
    t = F.floor_step(t_nom, c.rollout)
    if not 0 < t < cks[0][1]:
        raise SystemExit(f"the timing leg ({t} duck steps) must be after the first PPO update and before the first checkpoint ({cks[0][1]})")
    return [(t_nom, t, False)] + [(nom, st, True) for nom, st in cks]


def checkpoints(c) -> list:
    """[(the plan's step, the real step)] of the evaluated checkpoints."""
    return [(nom, st) for nom, st, ev in legs(c) if ev]


# ── evaluation: tip_eval's run machinery, one run folder per policy ──────────

def counts(eps: list) -> dict:
    """What l1 reads off one evaluation's episode records (tip_eval.measure)."""
    n = len(eps)
    k = lambda f: sum(1 for e in eps if f(e))                               # noqa: E731
    return {"n": n, "cooperative": k(lambda e: e["cooperative"]), "task": k(lambda e: e["task"]), "tipped": k(lambda e: e["tipped"]),
            "propped": k(lambda e: e["propped"]), "tipped_or_propped": k(lambda e: e["tipped_or_propped"]),
            "falls": k(lambda e: e["fell_any"]), "timeouts": k(lambda e: e["reason"] == "timeout"),
            "box_lost": k(lambda e: e["reason"] == "box_lost"),
            "final_overlap_mean": sum(e["final_overlap"] for e in eps) / n if n else None,
            "peak_tilt_median_deg": T.median([e["peak_tilt_deg"] for e in eps if e["peak_tilt_deg"] is not None]),
            "endings": {r: k(lambda e, r=r: e["reason"] == r) for r in list(T.ENDINGS) + sorted({e["reason"] for e in eps} - set(T.ENDINGS))},
            "propped_recount_mismatches": k(lambda e: T.propped(e["tilt_by_step"])[0] != e["propped"]) if eps and "tilt_by_step" in eps[0] else None}


def progress_row(c, nominal: int, step: int, eps: list) -> dict:
    """A seed's curve row in its progress file (the keys run_f1_finetune.eval_leg logs, plus the tipping counts)."""
    s = counts(eps)
    return {"nominal": nominal, "step": step, "sim_steps": F.sim_steps(step, c.n), "n": s["n"], "coop": s["cooperative"], "task": s["task"],
            "tipped": s["tipped"], "propped": s["propped"], "tipped_or_propped": s["tipped_or_propped"], "falls": s["falls"],
            "timeouts": s["timeouts"], "overlap_mean": s["final_overlap_mean"]}


class TipEv:
    """Check-set evaluations of a policy file through tip_eval's `run`: <run>/evals/<label>/ is a tip_eval run folder
    (one simulator per worker, finished batches cached, a rerun resumes, another policy, config or set into the same
    folder stops). l1_eval.json in it says the evaluation is complete and how long it took. The interface is the part
    of run_f1_finetune.Ev that eval_leg uses: ev(label, policy, "checks") and ev.load(label, "checks")."""

    def __init__(self, run: str, task_config: str, check_set: str, workers: int, limit, history: int):
        self.run, self.config, self.set, self.workers, self.limit, self.history = run, task_config, check_set, workers, limit, history
        doc = S.read_json(check_set)
        if not doc:
            raise SystemExit(f"no check set {check_set}")
        self.T = {"checks": [turn_needed_deg(s, doc["target"]) for s in doc["starts"]]}
        self.ks = {"checks": list(range(len(doc["starts"])))[:limit]}

    def dir(self, label: str) -> str:
        return os.path.join(self.run, "evals", label)

    def load(self, label: str, key: str = "checks"):
        """The evaluation's l1_eval.json when it is complete, else None."""
        return S.read_json(os.path.join(self.dir(label), "l1_eval.json"))

    def episodes(self, label: str) -> list:
        return T.load_run(self.dir(label))[1]

    def __call__(self, label: str, policy: str, key: str = "checks") -> list:
        d, ks = self.dir(label), self.ks[key]
        done = self.load(label)
        if done:
            if done["ks"] != ks or done["policy_sha256"] != T.sha256(policy):
                raise SystemExit(f"{d} was made with other starts or another policy file; move it away to rerun it")
            return self.episodes(label)
        had = len([f for f in os.listdir(S.rp(os.path.join(d, "batches")))]) if os.path.isdir(S.rp(os.path.join(d, "batches"))) else 0
        t0 = time.time()
        T.cmd_run(argparse.Namespace(config=self.config, set=self.set, controller="policy", policy=policy, history=self.history, out=d,
                                     workers=self.workers, limit=self.limit, max_steps=None, noise="set", batch_size=0))
        dt = time.time() - t0
        meta, eps = T.load_run(d)
        if [e["k"] for e in eps] != ks:
            raise SystemExit(f"{d} has {len(eps)} of {len(ks)} episodes after its run")
        s = counts(eps)
        F.write_json(os.path.join(d, "l1_eval.json"),
                     {"label": label, "policy": T.rel(policy), "policy_sha256": meta["policy_sha256"], "config": meta["config"], "set": meta["set"],
                      "ks": ks, "episodes": len(eps), "seconds": round(dt, 1), "seconds_cover_every_episode": had == 0,
                      "workers": (S.read_json(os.path.join(d, "batches", "batch_000.json")) or {}).get("workers"), "machine": S.machine(),
                      "counts": {k: s[k] for k in ("n", "cooperative", "task", "tipped", "propped", "tipped_or_propped", "falls", "timeouts")}})
        return eps


# ── setup ────────────────────────────────────────────────────────────────────

def setup(a, run: str = None, results: str = None):
    """The run's context. `run` and `results` replace the run folder and the results folder (tests)."""
    c = F.Ctx()
    c.tag, c.variant, c.dry = "l1", a.variant, bool(a.dry_run)
    v = c.variant
    c.run = run or (f"{RUN_ROOT}/dryrun/l1-{v}" if c.dry else f"{RUN_ROOT}/l1-{v}")
    c.results = results or getattr(a, "results", None) or (os.path.join(c.run, "results") if c.dry else f"{E}/results")
    c.figures = figures_of(c.results)
    c.task_config, c.check_set = BV.CONFIG[v], BV.CHECK_SET[v]
    c.workers, limit = a.workers, None
    if c.dry:                                                   # a copy of the generated config with tiny sizes; no tracked file is written
        d = build_config(v)
        dr = d["l1"]["dry_run"]
        d["overrides"]["ppo"] = {"n_envs": dr["n_envs"]}
        for k in ("seeds", "checkpoints", "timing_at", "dedup_steps"):
            d["l1"][k] = copy.deepcopy(dr[k])
        d["out"] = os.path.join(c.run, "s1")
        c.config = os.path.join(c.run, "config.yaml")
        text = "# DRY RUN copy of the l1 config with tiny sizes (scripts/rl/run_l1_learnable.py --dry-run); the numbers mean nothing.\n" \
            + yaml.safe_dump(d, sort_keys=False, default_flow_style=None, width=130)
        if read_text(c.config) != text:
            write_text(c.config, text)
        limit, c.workers = dr["starts"], 1
        c.config_status = "dry-run copy"
    else:
        c.config = config_path(v)
        c.config_status = write_config(v, force="config" in a.stage)
    c.stage, c.cfg = load_stage(c.config)
    c.f = c.stage["l1"]
    c.n = int(c.f["n"])
    if c.cfg["env"]["n_ducks"] != c.n:
        raise SystemExit("the config's env.n_ducks is not l1.n")
    F.check_ppo_is_n1(c.cfg, c.f["n1_config"], c.dry, "l1")
    c.eval_cfg = check_task(v, c.cfg, c.dry)
    c.rollout = F.rollout_duck_steps(c.cfg)
    c.arms = {ARM: {"seeds": list(c.f["seeds"]), "checkpoints": list(c.f["checkpoints"])}}    # what run_f1_finetune's functions read
    c.all_seeds = list(c.f["seeds"])
    c.seed_arm = {s: ARM for s in c.all_seeds}
    bad = [s for s in (a.seeds or []) if s not in c.all_seeds]
    if bad:
        raise SystemExit(f"--seeds {bad} are not in the plan ({c.all_seeds})")
    c.seeds = [s for s in c.all_seeds if not a.seeds or s in a.seeds]
    c.max_hours, c.price = a.max_projected_hours, float(a.price_per_hour)
    c.ev = TipEv(c.run, c.task_config, c.check_set, c.workers, limit, int(c.f["history_steps"]))
    c.n_set = len(c.ev.ks["checks"])
    return c


def figures_of(results: str) -> str:
    """The figure folder that goes with a results folder: .../results -> .../figures, .../results-b -> .../figures-b."""
    head, base = os.path.split(results.rstrip("/"))
    return os.path.join(head, "figures" + base[len("results"):]) if base.startswith("results") else os.path.join(results, "figures")


def owns_start(c) -> bool:
    """The starting policy is evaluated once per variant: by the process that has the plan's first seed."""
    return c.all_seeds[0] in c.seeds


# ── stage: the starting policy ───────────────────────────────────────────────

def stage_start(c) -> None:
    if not owns_start(c):
        F.log(f"start policy: skipped here; the process with seed {c.all_seeds[0]} evaluates it (once per variant)")
        return
    F.take_lock(os.path.join(c.run, "start.lock"), "the starting policy")
    F.check_start(c, "l1")
    s = counts(c.ev("start", c.f["start"]))
    F.log(f"start policy (0 steps) on the check set: cooperative {s['cooperative']}/{s['n']}, task {s['task']}, tipped or propped "
          f"{s['tipped_or_propped']}, box_tipped {s['tipped']}, propped {s['propped']}, falls {s['falls']}, timeouts {s['timeouts']}")


# ── stage: train ─────────────────────────────────────────────────────────────

def eval_seconds_per_episode(c, seed: int, prog: dict):
    """(seconds per check episode on this machine, where from): from this seed's own checkpoint evaluations, else from the
    starting policy's evaluation when it is in this run folder; only evaluations timed from their first episode count."""
    docs = [c.ev.load(F.label_of(seed, p["nominal"])) for p in prog["phases"] if p.get("eval_s") is not None]
    docs = [d for d in docs if d and d["seconds_cover_every_episode"] and d["episodes"]]
    if docs:
        return sum(d["seconds"] for d in docs) / sum(d["episodes"] for d in docs), f"{len(docs)} checkpoint evaluation(s) of this seed"
    d = c.ev.load("start")
    if d and d["seconds_cover_every_episode"] and d["episodes"]:
        return d["seconds"] / d["episodes"], "the starting policy's evaluation"
    return None, "not measured on this machine yet"


def take_reading(c, seed: int, prog: dict, when: str, now: float = None) -> dict:
    """The seed's speed so far and the projection for this seed and for this process (every seed of --seeds, one after
    the other, at this seed's speed; plus the starting policy's evaluation when this process runs it)."""
    now = time.time() if now is None else now
    plan, ph = legs(c), prog["phases"]
    last = ph[-1]
    train_s = last["train_wall_s"]
    rate = last["step"] / train_s if train_s else None
    procs = [p["process_s"] for p in ph]
    known = all(x is not None for x in procs) and train_s is not None
    overhead = max(0.0, sum(procs) - train_s) / len(ph) if known else None
    per_ep, per_ep_from = eval_seconds_per_episode(c, seed, prog)
    n_eval = sum(1 for _, _, ev in plan if ev)
    seed_train = plan[-1][1] / rate if rate else None
    seed_over = (overhead or 0.0) * len(plan)
    seed_eval = per_ep * n_eval * c.n_set if per_ep is not None else None
    seed_total = None if seed_train is None else seed_train + seed_over + (seed_eval or 0.0)
    done = (train_s or 0.0) + (overhead or 0.0) * len(ph) + sum(p.get("eval_s") or 0.0 for p in ph)
    remaining = None if seed_total is None else max(0.0, seed_total - done)
    after = len(c.seeds) - 1 - c.seeds.index(seed)
    start_eval = per_ep * c.n_set if per_ep is not None and owns_start(c) else 0.0
    proc_total = None if seed_total is None else seed_total * len(c.seeds) + start_eval
    proc_remaining = None if remaining is None else remaining + after * seed_total
    return {"when": when, "seed": seed, "read_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
            "duck_steps": last["step"], "sim_steps": F.sim_steps(last["step"], c.n), "train_wall_s": train_s,
            "train_wall_note": "stage.py's own clock, summed over the legs: rollouts, PPO updates and its one-episode progress check every "
                               "20,000 duck steps; process start and env creation are not in it",
            "duck_steps_per_s": rate, "sim_steps_per_s": rate / c.n if rate else None, "s_per_100k_duck_steps": 100000 / rate if rate else None,
            "startup_overhead_s_per_leg": overhead, "eval_s_per_episode": per_ep, "eval_s_per_episode_from": per_ep_from,
            "evaluation_in_projection": per_ep is not None,
            "this_seed": {"duck_steps": plan[-1][1], "sim_steps": F.sim_steps(plan[-1][1], c.n), "legs": len(plan), "train_s": seed_train,
                     "startup_s": seed_over, "evaluations": n_eval, "eval_episodes": n_eval * c.n_set, "eval_s": seed_eval, "total_s": seed_total,
                     "done_s": done, "remaining_s": remaining,
                     "finish_at": None if remaining is None else time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now + remaining))},
            "process": {"seeds": list(c.seeds), "start_policy_eval_s": start_eval, "total_s": proc_total,
                        "total_hours": None if proc_total is None else proc_total / 3600, "remaining_s": proc_remaining,
                        "finish_at": None if proc_remaining is None else time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now + proc_remaining)),
                        "price_per_hour": c.price, "cost": None if proc_total is None else c.price * proc_total / 3600,
                        "basis": "every seed of this process one after the other at this seed's training speed, plus the start-up time "
                                 "per leg, plus (when measured) the check-set evaluations at this machine's seconds per episode"}}


def timing_line(c, r: dict) -> str:
    f = lambda x, fmt: "n/a" if x is None else format(x, fmt)               # noqa: E731
    s, p = r["this_seed"], r["process"]
    ev = (f"evaluation about {hours(s['eval_s'])} ({s['eval_episodes']} episodes at {f(r['eval_s_per_episode'], '.2f')} s each, from "
          f"{r['eval_s_per_episode_from']})" if r["evaluation_in_projection"] else
          f"evaluation NOT in the projection ({r['eval_s_per_episode_from']}; it is added after the first evaluated checkpoint)")
    return (f"TIMING seed {r['seed']} ({r['when']}): {F.both_units(r['duck_steps'], c.n)} trained in {f(r['train_wall_s'], '.0f')} s: "
            f"{f(r['s_per_100k_duck_steps'], '.0f')} s per 100k duck steps ({f(r['duck_steps_per_s'], '.1f')} duck steps/s = "
            f"{f(r['sim_steps_per_s'], '.1f')} simulator steps/s). Projection for this seed ({F.both_units(s['duck_steps'], c.n)}): training "
            f"{hours(s['train_s'])} + start-up {hours(s['startup_s'])} + {ev} = {hours(s['total_s'])}; projected finish {s['finish_at']} "
            f"(in {hours(s['remaining_s'])}). This process (seeds {p['seeds']}): {hours(p['total_s'])} in all, finish {p['finish_at']}, about "
            f"${f(p['cost'], '.2f')} at ${p['price_per_hour']:.2f} per hour")


def too_slow(c, r: dict) -> bool:
    tot = r["process"]["total_hours"]
    return c.max_hours is not None and tot is not None and tot > c.max_hours


def read_speed(c, seed: int, prog: dict, when: str, first: bool) -> None:
    """Log the speed and the projection once per seed and `when` (kept in the seed's timing.json), and stop the process
    when it is the process's first seed and the projection is above --max-projected-hours."""
    out, slog = F.seed_files(c, seed)
    path = os.path.join(out, "timing.json")
    doc = S.read_json(path) or {"seed": seed, "variant": c.variant, "machine": S.machine(), "cpu_count": os.cpu_count(),
                                "training_envs": c.cfg["ppo"]["n_envs"], "eval_workers": c.workers, "readings": []}
    if any(r["when"] == when for r in doc["readings"]):
        return
    r = take_reading(c, seed, prog, when)
    doc["readings"].append(r)
    F.write_json(path, doc)
    F.log(timing_line(c, r), slog)
    if first and too_slow(c, r):
        F.log(f"STOP: the projection for this process ({r['process']['total_hours']:.2f} h) is above --max-projected-hours {c.max_hours:g}; "
              f"training stops here, cleanly (exit code {F.EXIT_TOO_SLOW}). Rerun without the flag, or with a larger one, to continue "
              "from this checkpoint.", slog)
        raise SystemExit(F.EXIT_TOO_SLOW)


def train_seed(c, seed: int, first: bool) -> dict:
    out, slog = F.seed_files(c, seed)
    plan = legs(c)
    prog = F.open_progress(c, seed, ARM, [(nom, st) for nom, st, _ in plan])
    text, copy = read_text(c.config), os.path.join(out, "l1-config.yaml")      # what this seed trains with, kept next to it
    if read_text(copy) is None:
        write_text(copy, text)
    elif read_text(copy) != text:
        raise SystemExit(f"{copy} (the config seed {seed} started with) is not {c.config} as it is now; move {out} away to retrain the seed")
    old = (S.read_json(os.path.join(out, "timing.json")) or {}).get("readings") or []
    if first and old and too_slow(c, old[-1]):
        F.log(timing_line(c, old[-1]), slog)
        F.log(f"STOP: the projection is above --max-projected-hours {c.max_hours:g}; nothing more was trained (exit code {F.EXIT_TOO_SLOW})", slog)
        raise SystemExit(F.EXIT_TOO_SLOW)
    first_eval = next(i for i, leg in enumerate(plan) if leg[2])
    for i, (nominal, step, evaluated) in enumerate(plan):
        ph = F.train_leg(c, seed, ARM, prog, i, nominal, step)
        if not evaluated:
            if not ph.get("timing_leg"):
                ph["timing_leg"] = True                             # trained and timed, not evaluated, not in the curve
                F.save_progress(c, seed, prog)
            read_speed(c, seed, prog, "timing leg", first)
            continue
        fresh = ph.get("eval_s") is None
        F.eval_leg(c, seed, ARM, prog, ph, row=progress_row)
        if fresh:
            r = prog["curve"][-1]
            F.log(f"seed {seed} at {F.both_units(step, c.n)}: tipped or propped {r['tipped_or_propped']}/{r['n']}, box_tipped {r['tipped']}, "
                  f"propped {r['propped']}, falls {r['falls']}, timeouts {r['timeouts']}", slog)
        if i == first_eval:
            read_speed(c, seed, prog, "first evaluated checkpoint", first)
    F.mark_done(c, seed, ARM, prog)
    return prog


def stage_train(c) -> None:
    F.check_start(c, "l1")
    p, r, b, e = c.cfg["ppo"], c.cfg["reward"], c.cfg["box"], c.cfg["env"]
    F.log(f"l1 train, box `{c.variant}` ({BV.WHAT[c.variant]}): N = {c.n}, box {b['size']} m, centre of mass offset "
          f"{b.get('com_offset_z_m') or 0.0} m, {b['mass']} kg, ducks start {e['contact_setback']} m behind the box centre, {e['max_steps']} steps, "
          f"target {c.cfg['target']['size']}, reward {r['version']} + {r['w_overlap']} x overlap change, time penalty total "
          f"{r['time_penalty_total']}, success rule {r['success_rule']} at {r['success_overlap']}, controller {c.cfg['controller']}, "
          f"obs.history_steps {c.cfg['obs']['history_steps']}; PPO {p['n_envs']} training envs x {p['n_steps']} steps x {c.n} ducks = {c.rollout} "
          f"duck steps per update; start {c.f['start']} (sha256 ok; its own {c.f['start_steps']:,} steps are not counted); legs "
          f"{[st for _, st, _ in legs(c)]} duck steps (the first is the timing leg, not evaluated); seeds {c.seeds}; check set {c.check_set} "
          f"({c.n_set} starts); {c.workers} evaluation workers; config {c.config} ({c.config_status})" + (" (DRY RUN)" if c.dry else ""))
    for i, seed in enumerate(c.seeds):
        train_seed(c, seed, first=i == 0)


# ── the rule (pure; tests/test_l1_learnable.py) ──────────────────────────────

def best_checkpoint(rows: list):
    """The rule's best checkpoint of a seed: the most cooperative successes; ties go to the earliest. Nothing else counts."""
    rows = sorted(rows, key=lambda r: r["nominal"])
    return max(rows, key=lambda r: r["cooperative"]["k"]) if rows else None     # max keeps the first of equals: the earliest


def score_gate(curves: dict, seeds: list, planned: list, rule: dict, budget: int, episodes: int) -> dict:
    """The rule scored exactly as written. curves: {seed: [row]}, each row with nominal, duck_steps, sim_steps, episodes
    and the cells cooperative, tipped_or_propped, tipped, propped ({"k", "n", "rate", "ci"}). seeds: the plan's seeds
    (every one must pass). planned: the plan's checkpoints (their `nominal` steps). episodes: the check starts an
    evaluation must have (200). A seed is scored when every planned checkpoint within the budget is there with all its
    episodes; the outcome is "pass" when every seed passes both parts, "fail" when every seed is scored and one does
    not, and "not scored" otherwise."""
    cmin, tmax = int(rule["cooperative_pct_min"]), int(rule["tip_over_pct_below"])
    want = [nom for nom in planned if nom <= budget]
    out = {}
    for s in seeds:
        rows = [r for r in curves.get(s, []) if r["nominal"] in want]
        have = [r["nominal"] for r in rows]
        short = [r["nominal"] for r in rows if r["episodes"] != episodes]
        status = "missing" if not rows else "incomplete" if have != want or short else "scored"
        d = {"seed": s, "status": status, "checkpoints_planned": len(want), "checkpoints_evaluated": len(rows) - len(short),
             "checkpoints_missing": [n for n in want if n not in have], "checkpoints_with_missing_episodes": short}
        best = best_checkpoint([r for r in rows if r["nominal"] not in short])
        if best is not None:
            co, tp = best["cooperative"], best["tipped_or_propped"]
            d.update(best={k: best[k] for k in ("nominal", "duck_steps", "sim_steps", "episodes", "cooperative", "tipped_or_propped", "tipped", "propped")},
                     tied_with=[r["nominal"] for r in rows if r["nominal"] not in short and r["cooperative"]["k"] == co["k"] and r["nominal"] != best["nominal"]],
                     success_pass=100 * co["k"] >= cmin * co["n"], tip_pass=100 * tp["k"] < tmax * tp["n"])
            d["pass"] = bool(d["success_pass"] and d["tip_pass"])
        d["provisional"] = status == "incomplete" and best is not None
        out[str(s)] = d
    scored = all(d["status"] == "scored" for d in out.values())
    outcome = "not scored" if not scored else "pass" if all(d["pass"] for d in out.values()) else "fail"
    gate = {"rule": RULE_TEXT, "tip_over_definition": TIP_TEXT, "best_checkpoint": "the most cooperative successes; ties go to the earliest",
            "cooperative_pct_min": cmin, "tip_over_pct_below": tmax, "budget_duck_steps": budget, "episodes_per_evaluation": episodes,
            "plan_seeds": list(seeds), "seeds": out, "outcome": outcome}
    gate["sentence"] = gate_sentence(gate)
    return gate


def gate_sentence(g: dict) -> str:
    parts = []
    for s, d in g["seeds"].items():
        if d["status"] == "missing":
            parts.append(f"seed {s}: no evaluations")
            continue
        b = d.get("best")
        note = "" if d["status"] == "scored" else (f" (NOT FINAL: {d['checkpoints_evaluated']} of {d['checkpoints_planned']} checkpoints evaluated)")
        if b is None:
            parts.append(f"seed {s}: no complete evaluation{note}")
            continue
        co, tp = b["cooperative"], b["tipped_or_propped"]
        parts.append(f"seed {s}: best checkpoint {b['nominal']:,} duck steps ({b['sim_steps']:,.0f} simulator steps), cooperative "
                     f"{co['k']}/{co['n']} ({100 * co['rate']:.1f}%, {'at least' if d['success_pass'] else 'under'} {g['cooperative_pct_min']}%), "
                     f"tip-over {tp['k']}/{tp['n']} ({100 * tp['rate']:.1f}%, {'under' if d['tip_pass'] else 'not under'} {g['tip_over_pct_below']}%), "
                     f"box_tipped {b['tipped']['k']}/{b['tipped']['n']}{note}")
    head = {"pass": "PASS: learnable by the rule", "fail": "FAIL: not learnable by the rule",
            "not scored": "NOT SCORED: not every seed of the plan has all its checkpoint evaluations"}[g["outcome"]]
    return head + ". " + "; ".join(parts) + "."


# ── stage: report (reads the evaluations only) ───────────────────────────────

def eval_row(c, label: str, seed, nominal: int, step: int):
    """One evaluation folder as a report row and its episodes, or (None, None) when it is not there."""
    d = c.ev.dir(label)
    if not S.read_json(os.path.join(d, "run.json")):
        return None, None
    meta, eps = T.load_run(d)
    if os.path.normpath(meta["config"]) != os.path.normpath(c.task_config) or os.path.normpath(meta["set"]) != os.path.normpath(c.check_set):
        raise SystemExit(f"{d} was run on {meta['config']} and {meta['set']}, not on this variant's {c.task_config} and {c.check_set}")
    if seed is None and meta["policy_sha256"] != c.f["start_sha256"]:
        raise SystemExit(f"{d} evaluated {meta['policy']} (sha256 {meta['policy_sha256']}), not the starting policy")
    tail = os.path.join(f"s{seed}", "checkpoints", f"ckpt_{step}.zip")
    if seed is not None and not os.path.normpath(meta["policy"] or "").endswith(tail):
        raise SystemExit(f"{d} evaluated {meta['policy']}, not {tail}")
    s = counts(eps)
    n = s["n"]
    row = {"seed": seed, "label": label, "nominal": nominal, "duck_steps": step, "sim_steps": F.sim_steps(step, c.n), "episodes": n,
           "episodes_expected": len(meta["ks"]), "complete": n == len(meta["ks"]) == c.n_set,
           **{k: T.cell(s[k], n) for k in ("cooperative", "task", "tipped", "propped", "tipped_or_propped", "falls", "timeouts", "box_lost")},
           "final_overlap_mean": s["final_overlap_mean"], "peak_tilt_median_deg": s["peak_tilt_median_deg"], "endings": s["endings"],
           "policy": meta["policy"], "policy_sha256": meta["policy_sha256"], "definitions_match": meta.get("definitions") == T.definitions(),
           "propped_recount_mismatches": s["propped_recount_mismatches"], "machines_seen": meta.get("machines_seen"),
           "machine": meta.get("batch_machine"), "seconds": (c.ev.load(label) or {}).get("seconds"), "workers": (c.ev.load(label) or {}).get("workers")}
    return row, eps


def episode_rows(row: dict, eps: list) -> list:
    """The small per-episode table kept in git."""
    return [{"seed": row["seed"], "checkpoint": row["nominal"], "step": row["duck_steps"], "id": e["id"], "reason": e["reason"], "steps": e["steps"],
             "task": bool(e["task"]), "coop": bool(e["cooperative"]), "tipped": bool(e["tipped"]), "propped": bool(e["propped"]),
             "peak_tilt": e["peak_tilt_deg"], "min_share": e["min_contact_share"], "turn": round(e["turn"], 2)} for e in eps]


def build(c) -> tuple:
    cks = checkpoints(c)
    start, eps0 = eval_row(c, "start", None, 0, 0)
    rows_ep = episode_rows(start, eps0) if start else []
    seeds, curves = {}, {}
    for s in c.all_seeds:
        rows = []
        for nominal, step in cks:
            row, eps = eval_row(c, F.label_of(s, nominal), s, nominal, step)
            if row:
                rows.append(row)
                rows_ep += episode_rows(row, eps)
        prog = S.read_json(os.path.join(c.run, f"s{s}", "l1.json")) or {}
        timing = S.read_json(os.path.join(c.run, f"s{s}", "timing.json"))
        last = (prog.get("phases") or [{}])[-1]
        curves[s] = rows
        seeds[str(s)] = {"rows": rows, "evaluations": len(rows), "trained_duck_steps": last.get("step"), "train_wall_s": last.get("train_wall_s"),
                         "training_done": bool(prog.get("done")), "training_machine": prog.get("machine"),
                         "phases": prog.get("phases"), "timing": timing}
    gate = score_gate(curves, c.all_seeds, [nom for nom, _ in cks], c.f["rule"], int(c.f["budget"]), c.n_set)
    every = ([start] if start else []) + [r for s in c.all_seeds for r in curves[s]]
    machines = []
    for m in [r["machine"] for r in every] + [seeds[str(s)]["training_machine"] for s in c.all_seeds]:
        if m and m not in machines:
            machines.append(m)
    warn = []
    for r in every:
        if not r["complete"]:
            warn.append(f"`{r['label']}` is not complete: {r['episodes']} of {c.n_set} episodes.")
        if not r["definitions_match"]:
            warn.append(f"`{r['label']}` was run with other tipping definition numbers than scripts/rl/tip_eval.py has now.")
        if r["propped_recount_mismatches"]:
            warn.append(f"`{r['label']}`: {r['propped_recount_mismatches']} episodes whose stored `propped` is not what their tilt series gives.")
        if (r["machines_seen"] or 0) > 1:
            warn.append(f"`{r['label']}` has batches from {r['machines_seen']} different machines or library versions.")
    if len(machines) > 1:
        warn.append(f"{len(machines)} different machines or library versions trained or evaluated: the same policy gives different episodes on "
                    "different machines.")
    if not start:
        warn.append("The starting policy (0 steps) was not evaluated: run `--stage start` with the plan's first seed in --seeds.")
    b, e, r = c.cfg["box"], c.cfg["env"], c.cfg["reward"]
    out = {"experiment": "l1", "variant": c.variant, "variant_what": BV.WHAT[c.variant], "dry_run": c.dry, "created": time.strftime("%Y-%m-%d"),
           "config": c.config, "task_config": c.task_config, "check_set": c.check_set, "run": c.run, "n": c.n, "episodes_per_evaluation": c.n_set,
           "units": {"duck_step": "one duck's action: what stage.py and the checkpoint names count for a per-duck policy",
                     "simulator_step": f"one step of the simulator: {c.n} duck steps at N = {c.n}",
                     "added": f"every step count is steps added at N = {c.n}; the starting policy's own {c.f['start_steps']:,} duck steps (at N = 2) are not counted",
                     "rollout_duck_steps": c.rollout, "checkpoints": "saved at the last PPO update at or before the plan's step"},
           "start": {"path": c.f["start"], "sha256": c.f["start_sha256"], "own_duck_steps_at_n2": c.f["start_steps"]},
           "task": {"n_ducks": c.n, "box": list(b["size"]), "com_offset_z_m": b.get("com_offset_z_m") or 0.0, "mass": b["mass"],
                    "contact_setback": e["contact_setback"], "max_steps": e["max_steps"], "target": list(c.cfg["target"]["size"]),
                    "reward": {k: r[k] for k in ("version", "w_overlap", "time_penalty_total", "success_rule", "success_overlap")},
                    "controller": c.cfg["controller"], "history_steps": c.cfg["obs"]["history_steps"]},
           "plan": {"seeds": list(c.all_seeds), "checkpoints": [{"nominal": nom, "duck_steps": st, "sim_steps": F.sim_steps(st, c.n)} for nom, st in cks],
                    "timing_leg_duck_steps": legs(c)[0][1], "budget_duck_steps": int(c.f["budget"])},
           "evaluation": {"how": "scripts/rl/tip_eval.py run machinery: every start of the check set, all ducks active, clean starts (the set "
                                 "file's start_noise is none), the policy on each duck's own view",
                          "cooperative_threshold": eps0[0]["cooperative_threshold"] if eps0 else None, "definitions": T.definitions()},
           "start_policy": start, "seeds": seeds, "gate": gate, "machines": machines, "read_first": warn}
    return out, rows_ep


def write_md(c, out: dict) -> None:
    n, t, g = c.n, out["task"], out["gate"]
    mach = lambda m: f"{m['machine']} {m['system']}, Python {m['python']}, MuJoCo {m['mujoco']}, stable-baselines3 {m['stable_baselines3']}, numpy {m['numpy']}, onnxruntime {m['onnxruntime']}, torch {m['torch']}"   # noqa: E731
    L = [f"# l1 on the N = {n} check set, per checkpoint: box `{out['variant']}` ({out['variant_what']})", "",
         "Written by `scripts/rl/run_l1_learnable.py --stage report`" + (" (DRY RUN: a few thousand training steps and a handful of starts; "
                                                                           "the numbers mean nothing)" if c.dry else "")
         + f" on {out['created']} from the evaluations in `{out['run']}/evals/`. Task: {n} ducks, box {t['box'][0]} x {t['box'][1]} x {t['box'][2]} m, "
         f"centre of mass {1000 * t['com_offset_z_m']:+.0f} mm from the middle, {t['mass']} kg, ducks start {t['contact_setback']} m behind the box "
         f"centre, {t['max_steps']}-step limit. Training config: `{out['config']}`; evaluation on `{out['task_config']}` with "
         f"`{out['check_set']}` ({out['episodes_per_evaluation']} starts, all ducks active, clean starts). The policy is the N = {n} specialist "
         f"of f1: n1 seed 1 (`{out['start']['path']}`) trained on at N = {n} with the same reward as n1, no reward for how the push is split.", "",
         f"**Steps.** A duck step is one duck's action; at N = {n}, {n} duck steps are 1 simulator step. Steps are steps added at N = {n}. One PPO "
         f"(proximal policy optimization) update is {out['units']['rollout_duck_steps']:,} duck steps, and each checkpoint is saved at the last "
         "update at or before the plan's step.", "",
         "Counts are episodes of the evaluation with the rate and its 95% Wilson interval. Cooperative success: task success under the 80% rule "
         f"with every duck at least 1/(2N) of the contact impulse. Tipped: the episode ended `box_tipped`. Propped: tilt at least "
         f"{T.PROP_TILT_DEG:.0f} degrees for at least {T.PROP_STEPS} consecutive steps (2 s). Falls: any duck counted as fallen. These are "
         "check-set numbers; no test set was run.", ""]
    if out["read_first"]:
        L += ["**Read first:**", ""] + [f"- {w}" for w in out["read_first"]] + [""]
    L += ["## The rule (fixed before the run, scored as written)", "", g["rule"], "", g["tip_over_definition"] + " Best checkpoint: "
          + g["best_checkpoint"] + ".", "", f"**{g['sentence']}**", "",
          "| seed | scored | best checkpoint: duck steps (simulator steps) | cooperative success | at least 30% | tipped or propped | under 10% | "
          "box tipped | seed passes |", "|---|---|---|---|---|---|---|---|---|"]
    yn = lambda v: "yes" if v else "NO"                                       # noqa: E731
    for s, d in g["seeds"].items():
        b = d.get("best")
        status = {"scored": "yes", "missing": "no: no evaluations",
                  "incomplete": f"no: {d['checkpoints_evaluated']} of {d['checkpoints_planned']} checkpoints evaluated"}[d["status"]]
        if b is None:
            L.append(f"| {s} | {status} | | | | | | | |")
        else:
            L.append(f"| {s} | {status} | {b['nominal']:,} ({b['sim_steps']:,.0f}) | {T.pct(b['cooperative'])} | {yn(d['success_pass'])} | "
                     f"{T.pct(b['tipped_or_propped'])} | {yn(d['tip_pass'])} | {T.pct(b['tipped'])} | "
                     f"{yn(d['pass']) if d['status'] == 'scored' else 'not final'} |")
    L += ["", f"Overall: **{g['outcome']}**." + (" DRY RUN: the numbers mean nothing." if c.dry else ""), "",
          "## Every checkpoint", "",
          "| seed | duck steps (real step) | simulator steps | cooperative success | task success | tipped | propped | tipped or propped | falls | "
          "timeouts | mean final overlap |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    line = lambda name, r: (f"| {name} | {r['nominal']:,} ({r['duck_steps']:,}) | {r['sim_steps']:,.0f} | {T.pct(r['cooperative'])} | {T.pct(r['task'])} | "   # noqa: E731
                            f"{T.pct(r['tipped'])} | {T.pct(r['propped'])} | {T.pct(r['tipped_or_propped'])} | {T.pct(r['falls'])} | "
                            f"{T.pct(r['timeouts'])} | {100 * r['final_overlap_mean']:.1f}% |")
    if out["start_policy"]:
        L.append(line("start policy (no training)", out["start_policy"]))
    for s, d in out["seeds"].items():
        L += [line(s, r) for r in d["rows"]]
        if not d["rows"]:
            L.append(f"| {s} | no evaluations | | | | | | | | | |")
    L += ["", "## Training time", ""]
    for s, d in out["seeds"].items():
        w, st = d["train_wall_s"], d["trained_duck_steps"]
        tm = (d["timing"] or {}).get("readings") or []
        L.append(f"- seed {s}: " + ("no training record in the run folder" if st is None else
                                    f"{F.both_units(st, n)} trained" + (f" in {w / 60:.1f} min ({st / w:.1f} duck steps/s, {st / w / n:.1f} simulator steps/s)" if w else "")
                                    + ("" if d["training_done"] else ", NOT FINISHED"))
                 + (f". Last projection ({tm[-1]['when']}): {tm[-1]['s_per_100k_duck_steps']:.0f} s per 100k duck steps, this process "
                    f"{hours(tm[-1]['process']['total_s'])}, about ${tm[-1]['process']['cost']:.2f} at ${tm[-1]['process']['price_per_hour']:.2f} per hour"
                    if tm and tm[-1]["process"]["total_s"] is not None else "") + ".")
    L += ["", "Machines: " + ("; ".join(mach(m) for m in out["machines"]) or "none recorded") + "."]
    write_text(os.path.join(c.results, "curve.md"), "\n".join(L) + "\n")


def stage_report(c) -> None:
    old = S.read_json(os.path.join(c.results, "curve.json"))
    if old and old.get("variant") != c.variant:
        raise SystemExit(f"{c.results} holds the report of box `{old.get('variant')}`; give this one its own folder with --results "
                         f"(for example {E}/results-{c.variant})")
    out, rows = build(c)
    F.write_json(os.path.join(c.results, "curve.json"), out)
    F.write_json(os.path.join(c.results, "gate.json"), out["gate"])
    F.write_json(os.path.join(c.results, "episodes.json"), rows, indent=None)
    write_md(c, out)
    for w in out["read_first"]:
        F.log("READ FIRST: " + w)
    F.log(f"GATE (box `{c.variant}`): {out['gate']['sentence']}" + (" (DRY RUN: the numbers mean nothing)" if c.dry else ""))
    F.log(f"report written to {c.results} (curve.json, curve.md, gate.json, episodes.json: {len(rows)} episodes)")


def stage_figure(c) -> None:
    r = subprocess.run([sys.executable, "scripts/viz/l1_learnable.py", "--results", c.results, "--out", c.figures], cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"scripts/viz/l1_learnable.py failed (exit code {r.returncode})")


def stage_config(c) -> None:
    if c.dry:
        F.log(f"config: a dry run writes only its own copy, {c.config}")
        return
    F.log(f"config {c.config}: {c.config_status}")


# ── main ─────────────────────────────────────────────────────────────────────

def run(a) -> int:
    a.stage = list(DEFAULT_STAGES) if "all" in a.stage else a.stage
    c = setup(a)
    stages = [s for s in STAGES if s in a.stage]
    F.log(f"l1 {'DRY RUN ' if c.dry else ''}box `{c.variant}`, stages {stages}, seeds {c.seeds}, run folder {c.run}, results {c.results}")
    for s in stages:
        {"config": stage_config, "start": stage_start, "train": stage_train, "report": stage_report, "figure": stage_figure}[s](c)
    F.log("FINISHED l1 " + " ".join(stages))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant", required=True, choices=VARIANTS, help="the box: current (the f1 config as it is) or a box-shape variant")
    ap.add_argument("--seeds", type=int, nargs="+", help="start and train: only these seeds of the plan (two pods: disjoint sets)")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS") or 2), help="evaluation workers (default $WORKERS, else 2)")
    ap.add_argument("--stage", nargs="+", default=["all"], choices=STAGES + ("all",), help="default: start train report figure")
    ap.add_argument("--max-projected-hours", type=float, default=None,
                    help="stop with exit code 3 when the projection for this process (training + evaluation of its seeds) is above this")
    ap.add_argument("--price-per-hour", type=float, default=0.56, help="the pod's price in dollars per hour, for the projected cost")
    ap.add_argument("--results", default=None, help=f"report and figure: the results folder (default {E}/results)")
    ap.add_argument("--dry-run", action="store_true")
    return run(ap.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
