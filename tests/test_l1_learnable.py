"""Stage 3, l1 (scripts/rl/run_l1_learnable.py, scripts/viz/l1_learnable.py): the generated configs differ from f1's only
in the four box-shape lines; the checkpoint schedule; the rule's scoring on made-up curves; the training loop on a fake
trainer (legs, timing, the stop, resume), for l1 and for f1, which share the pieces; the report and the figure on a small
invented run folder. No simulator and no training. Needs the RL overlay."""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("stable_baselines3")

import yaml  # noqa: E402

from copush.experiments import load_stage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts", "rl"), os.path.join(ROOT, "scripts", "viz"), os.path.dirname(os.path.abspath(__file__))]
import box_variants as BV  # noqa: E402
import run_f1_finetune as F  # noqa: E402
import run_l1_learnable as L  # noqa: E402
import scaling_setup as S  # noqa: E402
import tip_eval as T  # noqa: E402

SHAPE = {"box.size", "box.com_offset_z_m", "env.contact_setback", "env.max_steps"}
PLANNED = [200000, 400000, 600000, 800000, 1000000]
STEPS = [196608, 399360, 595968, 798720, 995328]
TIP = [5.0, 18.0, 31.0]                       # ends box_tipped at step 3, never propped
PROP = [2.0] + [20.0] * 10 + [2.0]            # propped, ends another way
FLAT = [1.0, 2.0, 1.0]


def ns(variant="a", **kw):
    a = dict(variant=variant, dry_run=False, workers=1, seeds=None, max_projected_hours=None, price_per_hour=0.56, stage=["report"], results=None)
    a.update(kw)
    return argparse.Namespace(**a)


def ctx(tmp_path, variant="a", **kw):
    return L.setup(ns(variant, **kw), run=str(tmp_path / "run"), results=str(tmp_path / "results"))


# ── the generated config ─────────────────────────────────────────────────────

@pytest.mark.parametrize("v", L.VARIANTS)
def test_the_tracked_config_is_what_the_generator_gives(v):
    text = L.config_text(v)
    assert text == L.config_text(v)                                           # the same text every time
    assert L.read_text(L.config_path(v)) == text, f"rewrite it: run_l1_learnable.py --variant {v} --stage config"
    assert yaml.safe_load(text) == L.build_config(v)
    assert "\u2014" not in text and "&id" not in text                         # no em dashes, no YAML anchors


@pytest.mark.parametrize("v", L.VARIANTS)
def test_the_resolved_config_differs_from_f1_only_in_the_shape_lines(v):
    _, f1 = load_stage(F.CONFIG)
    _, l1 = load_stage(L.config_path(v))
    d = L.flat_diff(l1, f1)
    assert set(d) <= SHAPE
    _, task = load_stage(BV.CONFIG[v])
    for key in d:                                                             # and each of those is the variant's own value
        sec, k = key.split(".")
        assert d[key][0] == task[sec][k]
    assert l1["reward"] == f1["reward"] and l1["reward_versions"] == f1["reward_versions"] and l1["ppo"] == f1["ppo"]
    assert l1["start_noise"] == f1["start_noise"] and l1["controller"] == f1["controller"] and l1["obs"] == f1["obs"]
    assert l1["box"]["mass"] == 0.90 and l1["env"]["n_ducks"] == 3 and l1["target"] == f1["target"]


def test_which_shape_lines_each_variant_changes():
    _, f1 = load_stage(F.CONFIG)
    diff = {v: L.flat_diff(load_stage(L.config_path(v))[1], f1) for v in L.VARIANTS}
    assert diff["current"] == {}                                              # `current` is the f1 config as it is
    assert {k: v for k, v in diff["a"].items() if k != "env.max_steps"} == {"box.size": ([0.48, 0.14, 0.09], [0.48, 0.1, 0.09]),
                                                                           "env.contact_setback": (0.115, 0.095)}
    assert {k: v for k, v in diff["b"].items() if k != "env.max_steps"} == {"box.com_offset_z_m": (-0.025, 0.0)}
    assert set(diff["c"]) - {"env.max_steps"} == {"box.size", "box.com_offset_z_m", "env.contact_setback"}


@pytest.mark.parametrize("v", L.VARIANTS)
def test_the_stage_file_differs_from_f1s_only_where_stated(v):
    f1, l1 = yaml.safe_load(open(S.rp(F.CONFIG))), L.build_config(v)
    assert {k for k in set(f1) | set(l1) if f1.get(k) != l1.get(k)} <= {"name", "change", "out", "results", "check_set", "test_sets", "f1", "l1", "overrides"}
    over = L.flat_diff(l1["overrides"], f1["overrides"])
    assert set(over) <= SHAPE and (v != "current" or over == {})
    assert l1["warm_start"] == f1["warm_start"] == l1["l1"]["start"] and l1["l1"]["start_sha256"] == f1["f1"]["start_sha256"]
    assert l1["steps"] == 1000000 == l1["l1"]["budget"]                       # the step budget
    assert l1["l1"]["seeds"] == [1, 2] and l1["l1"]["checkpoints"] == PLANNED and l1["l1"]["timing_at"] == 100000   # the seeds and the schedule
    assert l1["l1"]["rule"] == {"cooperative_pct_min": 30, "tip_over_pct_below": 10}
    assert l1["keep_checkpoints"] is True and l1["max_videos"] == 0 and "ppo" not in l1["overrides"]
    assert l1["check_set"] == BV.CHECK_SET[v] and l1["out"] == f"runs/stage3-scaling/l1-{v}/s1" and "test_sets" not in l1
    assert S.read_json(l1["check_set"])["start_noise"] is None and len(S.read_json(l1["check_set"])["starts"]) == 200


def test_a_stale_config_file_stops_everything_but_the_config_stage(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "E", str(tmp_path))
    assert L.write_config("b") == "written" and L.write_config("b") == "unchanged"
    L.write_text(L.config_path("b"), L.config_text("b").replace("max_steps: ", "max_steps: 1"))
    with pytest.raises(SystemExit, match="not what the generator gives"):
        L.write_config("b")
    assert L.write_config("b", force=True) == "rewritten" and L.read_text(L.config_path("b")) == L.config_text("b")


def test_a_variant_that_changes_more_than_the_shape_is_refused():
    _, cfg = load_stage(L.config_path("a"))
    ev = L.check_task("a", cfg)
    assert ev == T.load_cfg(BV.CONFIG["a"], noise=S.CLEAN_NOISE, history=4)   # the env tip_eval's workers build for this variant
    assert set(L.flat_diff(ev, cfg)) <= L.TASK_MAY_DIFFER | {f"start_noise.{k}" for k in S.CLEAN_NOISE}
    cfg["box"]["mass"] = 1.2
    with pytest.raises(SystemExit, match="box.mass"):
        L.check_task("a", cfg)
    _, cur = load_stage(L.config_path("current"))
    with pytest.raises(SystemExit, match="box.size"):                         # the f1 box is not variant a's task
        L.check_task("a", cur)
    assert L.check_task("current", cur) == F.eval_cfg(3, "checks")            # `current` is evaluated in f1's check-set env


# ── the schedule ─────────────────────────────────────────────────────────────

def test_the_legs_are_a_timing_leg_then_f1s_rounding_of_the_five_checkpoints(tmp_path):
    c = ctx(tmp_path)
    assert c.rollout == 6144 and c.n == 3 and c.tag == "l1" and c.all_seeds == [1, 2] and c.n_set == 200
    assert L.legs(c) == [(100000, 98304, False)] + [(n, s, True) for n, s in zip(PLANNED, STEPS)]
    assert L.checkpoints(c) == list(zip(PLANNED, STEPS)) == [(n, F.floor_step(n, 6144)) for n in PLANNED]
    for _, st, _ in L.legs(c):
        assert st % 6144 == 0 and st % 3 == 0
    assert F.label_of(2, 400000) == "s2@400000" and F.ckpt_path(c, 2, 399360) == str(tmp_path / "run" / "s2" / "checkpoints" / "ckpt_399360.zip")
    assert c.ev.dir("s2@400000") == str(tmp_path / "run" / "evals" / "s2@400000") and c.config == L.config_path("a")


def test_the_real_run_folders_and_the_seed_check():
    c = L.setup(ns("c", seeds=[2]))
    assert c.run == "runs/stage3-scaling/l1-c" and c.results == f"{L.E}/results" and c.figures == f"{L.E}/figures"
    assert c.seeds == [2] and not L.owns_start(c) and c.task_config == BV.CONFIG["c"] and c.check_set == BV.CHECK_SET["c"]
    assert L.owns_start(L.setup(ns("c", seeds=[1]))) and L.owns_start(L.setup(ns("c")))
    assert L.figures_of("x/results-b") == "x/figures-b" and L.figures_of("x/out") == "x/out/figures"
    with pytest.raises(SystemExit, match="not in the plan"):
        L.setup(ns("c", seeds=[3]))


def test_a_dry_run_is_tiny_and_stays_in_its_own_folder(tmp_path):
    c = L.setup(ns("a", dry_run=True, workers=8), run=str(tmp_path / "dry"))
    assert c.config == str(tmp_path / "dry" / "config.yaml") and c.results == str(tmp_path / "dry" / "results") and c.figures == str(tmp_path / "dry" / "figures")
    assert c.workers == 1 and c.n_set == 2 and c.all_seeds == [1] and c.rollout == 768 and c.cfg["ppo"]["n_envs"] == 1
    assert L.legs(c) == [(800, 768, False), (1600, 1536, True), (2400, 2304, True)]
    assert not os.path.exists(tmp_path / "dry" / "s1") and open(tmp_path / "dry" / "config.yaml").read().startswith("# DRY RUN copy")


# ── the rule ─────────────────────────────────────────────────────────────────

def row(nominal, coop, tip, tipped=0, n=200):
    st = F.floor_step(nominal, 6144)
    return {"nominal": nominal, "duck_steps": st, "sim_steps": st // 3, "episodes": n, "cooperative": T.cell(coop, n),
            "tipped_or_propped": T.cell(tip, n), "tipped": T.cell(tipped, n), "propped": T.cell(tip - tipped, n)}


def curve(coops, tips):
    return [row(n, c, t) for n, c, t in zip(PLANNED, coops, tips)]


def gate(curves):
    return L.score_gate(curves, [1, 2], PLANNED, L.PLAN["rule"], 1000000, 200)


def test_gate_passes_when_both_seeds_pass_both_parts():
    g = gate({1: curve([10, 30, 60, 50, 40], [50, 30, 19, 10, 5]), 2: curve([5, 20, 40, 90, 80], [60, 40, 20, 0, 0])})
    assert g["outcome"] == "pass" and g["sentence"].startswith("PASS")
    s1, s2 = g["seeds"]["1"], g["seeds"]["2"]
    assert s1["best"]["nominal"] == 600000 and s1["best"]["duck_steps"] == 595968 and s1["best"]["cooperative"]["k"] == 60
    assert s1["success_pass"] and s1["tip_pass"] and s1["pass"] and s1["status"] == "scored"      # 60 of 200 is at least 30%; 19 of 200 is under 10%
    assert s2["best"]["nominal"] == 800000 and s2["pass"]


def test_gate_fails_on_success():
    g = gate({1: curve([10, 30, 90, 50, 40], [0] * 5), 2: curve([5, 20, 59, 40, 30], [0] * 5)})
    assert g["outcome"] == "fail" and g["seeds"]["1"]["pass"] and not g["seeds"]["2"]["success_pass"] and g["seeds"]["2"]["tip_pass"]
    assert g["seeds"]["2"]["best"]["cooperative"]["k"] == 59 and "under 30%" in g["sentence"]


def test_gate_fails_on_tipping_and_exactly_ten_percent_is_not_under():
    g = gate({1: curve([10, 30, 90, 50, 40], [0, 0, 20, 0, 0]), 2: curve([5, 20, 90, 40, 30], [0] * 5)})
    s1 = g["seeds"]["1"]
    assert g["outcome"] == "fail" and s1["success_pass"] and not s1["tip_pass"] and not s1["pass"] and "not under 10%" in g["sentence"]
    assert gate({1: curve([10, 30, 90, 50, 40], [0, 0, 19, 0, 0]), 2: curve([5, 20, 90, 40, 30], [0] * 5)})["outcome"] == "pass"


def test_gate_tie_picks_the_earliest_checkpoint():
    g = gate({1: curve([10, 70, 70, 70, 40], [0, 30, 0, 0, 0]), 2: curve([80, 20, 80, 40, 30], [0] * 5)})
    s1 = g["seeds"]["1"]
    assert s1["best"]["nominal"] == 400000 and s1["tied_with"] == [600000, 800000]
    assert not s1["tip_pass"] and g["outcome"] == "fail"                      # the earliest of the tied ones tips; the later ones are not used
    assert g["seeds"]["2"]["best"]["nominal"] == 200000


def test_gate_picks_by_cooperative_success_even_if_a_later_checkpoint_tips_less():
    g = gate({1: curve([10, 80, 79, 50, 40], [60, 30, 2, 1, 0]), 2: curve([5, 20, 90, 40, 30], [0] * 5)})
    s1 = g["seeds"]["1"]
    assert s1["best"]["nominal"] == 400000 and s1["best"]["tipped_or_propped"]["k"] == 30 and not s1["tip_pass"] and g["outcome"] == "fail"


def test_gate_with_one_seed_missing_is_not_scored():
    g = gate({1: curve([10, 30, 90, 50, 40], [0] * 5)})
    assert g["outcome"] == "not scored" and g["sentence"].startswith("NOT SCORED") and "seed 2: no evaluations" in g["sentence"]
    assert g["seeds"]["2"]["status"] == "missing" and "best" not in g["seeds"]["2"]
    assert g["seeds"]["1"]["status"] == "scored" and g["seeds"]["1"]["pass"]    # the seed that is there is still shown


def test_gate_needs_every_checkpoint_and_every_episode():
    full = curve([10, 30, 90, 50, 40], [0] * 5)
    g = gate({1: full, 2: full[:3]})                                          # seed 2 is still training
    assert g["outcome"] == "not scored" and g["seeds"]["2"]["status"] == "incomplete" and g["seeds"]["2"]["provisional"]
    assert g["seeds"]["2"]["checkpoints_missing"] == [800000, 1000000] and g["seeds"]["2"]["best"]["nominal"] == 600000
    short = full[:2] + [row(600000, 90, 0, n=150)] + full[3:]                 # an evaluation that did not finish
    g = gate({1: full, 2: short})
    assert g["outcome"] == "not scored" and g["seeds"]["2"]["checkpoints_with_missing_episodes"] == [600000]
    assert g["seeds"]["2"]["best"]["nominal"] == 800000                       # the unfinished evaluation is not a candidate
    g = gate({1: full + [row(1200000, 200, 0)], 2: full})                     # a checkpoint past the budget does not count
    assert g["outcome"] == "pass" and g["seeds"]["1"]["best"]["nominal"] == 600000


def test_a_failed_seed_with_the_other_failing_too_is_a_fail_not_a_pass():
    g = gate({1: curve([0, 0, 0, 0, 0], [200] * 5), 2: curve([0, 0, 0, 0, 0], [200] * 5)})
    assert g["outcome"] == "fail" and g["seeds"]["1"]["best"]["nominal"] == 200000 and not g["seeds"]["1"]["success_pass"]


# ── an invented run folder (tip_eval's layout) ───────────────────────────────

def fake_eval(c, label, policy, sha, coop, tipped, prop, n=None, falls=0):
    """<run>/evals/<label>/ as tip_eval's run leaves it: `coop` cooperative successes, then `tipped` box_tipped endings,
    `prop` propped timeouts, `falls` falls, the rest flat timeouts."""
    doc, ks = S.read_json(c.check_set), c.ev.ks["checks"]
    eps = []
    for i, k in enumerate(ks[:n]):
        st = doc["starts"][k]
        reason, tilts = (("success", FLAT) if i < coop else ("box_tipped", TIP) if i < coop + tipped else ("timeout", PROP) if i < coop + tipped + prop
                         else ("fall", FLAT) if i < coop + tipped + prop + falls else ("timeout", FLAT))
        ok = reason == "success"
        e = {"k": k, "id": st["id"], "reason": reason, "steps": len(tilts), "task": ok, "cooperative": ok, "centre": ok, "fell_any": reason == "fall",
             "final_overlap": 0.9 if ok else 0.2, "min_contact_share": 0.3 if ok else 0.05, "cooperative_threshold": 1 / 6,
             "turn": round(c.ev.T["checks"][k], 3), "tilt_by_step": list(tilts)}
        e.update(T.tilt_fields(list(tilts), reason))
        eps.append(e)
    d = c.ev.dir(label)
    os.makedirs(os.path.join(d, "batches"), exist_ok=True)
    json.dump({"config": c.task_config, "set": c.check_set, "controller": "policy", "policy": policy, "policy_sha256": sha, "ks": ks,
               "definitions": T.definitions()}, open(os.path.join(d, "run.json"), "w"))
    json.dump({"batch": 0, "ks": ks, "machine": {k: "test" for k in ("machine", "system", "python", "mujoco", "stable_baselines3", "numpy", "onnxruntime", "torch")},
               "workers": 1, "episodes": eps}, open(os.path.join(d, "batches", "batch_000.json"), "w"))
    return eps


def fake_run(c, seeds=(1, 2), coops=None, tips=None):
    fake_eval(c, "start", c.f["start"], c.f["start_sha256"], 10, 100, 20)
    coops = coops or {1: [20, 50, 70, 64, 60], 2: [12, 30, 61, 90, 90]}
    tips = tips or {1: [(80, 20), (30, 10), (8, 6), (2, 1), (0, 0)], 2: [(90, 10), (40, 0), (10, 5), (5, 4), (0, 0)]}
    for s in seeds:
        for (nominal, step), co, (tp, pr) in zip(L.checkpoints(c), coops[s], tips[s]):
            fake_eval(c, F.label_of(s, nominal), F.ckpt_path(c, s, step), "0" * 64, co, tp, pr, falls=3)


def test_the_report_on_an_invented_run_folder(tmp_path):
    c = ctx(tmp_path)
    fake_run(c)
    L.stage_report(c)
    res = json.load(open(tmp_path / "results" / "curve.json"))
    assert res["variant"] == "a" and res["check_set"] == BV.CHECK_SET["a"] and res["episodes_per_evaluation"] == 200 and not res["dry_run"]
    assert res["task"]["box"] == [0.48, 0.14, 0.09] and res["task"]["contact_setback"] == 0.115 and res["read_first"] == []
    assert [p["duck_steps"] for p in res["plan"]["checkpoints"]] == STEPS and res["plan"]["timing_leg_duck_steps"] == 98304
    st = res["start_policy"]
    assert (st["cooperative"]["k"], st["tipped"]["k"], st["propped"]["k"], st["tipped_or_propped"]["k"], st["timeouts"]["k"]) == (10, 100, 20, 120, 90)
    r = res["seeds"]["1"]["rows"][2]
    assert (r["nominal"], r["duck_steps"], r["sim_steps"], r["episodes"], r["complete"]) == (600000, 595968, 198656, 200, True)
    assert (r["cooperative"]["k"], r["task"]["k"], r["tipped"]["k"], r["propped"]["k"], r["tipped_or_propped"]["k"], r["falls"]["k"]) == (70, 70, 8, 6, 14, 3)
    assert r["timeouts"]["k"] == 200 - 70 - 8 - 3 and r["cooperative"]["ci"] == pytest.approx(list(T.wilson(70, 200)))
    assert r["final_overlap_mean"] == pytest.approx((70 * 0.9 + 130 * 0.2) / 200) and r["propped_recount_mismatches"] == 0
    g = json.load(open(tmp_path / "results" / "gate.json"))
    assert g == res["gate"] and g["outcome"] == "pass"
    assert g["seeds"]["1"]["best"]["nominal"] == 600000 and g["seeds"]["1"]["best"]["tipped_or_propped"]["k"] == 14
    assert g["seeds"]["2"]["best"]["nominal"] == 800000 and g["seeds"]["2"]["tied_with"] == [1000000] and g["seeds"]["2"]["best"]["tipped_or_propped"]["k"] == 9
    rows = json.load(open(tmp_path / "results" / "episodes.json"))
    assert len(rows) == 11 * 200 and set(rows[0]) == {"seed", "checkpoint", "step", "id", "reason", "steps", "task", "coop", "tipped", "propped", "peak_tilt", "min_share", "turn"}
    assert sum(r["coop"] for r in rows if r["seed"] == 2 and r["checkpoint"] == 800000) == 90 and sum(r["seed"] is None for r in rows) == 200
    md = open(tmp_path / "results" / "curve.md").read()
    assert "**PASS: learnable by the rule" in md and "| 1 | 600,000 (595,968) | 198,656 | 70/200 (35.0%" in md and "Overall: **pass**" in md
    assert "start policy (no training)" in md and "\u2014" not in md and "no training record in the run folder" in md
    assert not os.path.exists(tmp_path / "run" / "s1")                        # the report never writes into the run folder


def test_the_report_with_a_seed_missing_an_unfinished_evaluation_and_no_start(tmp_path):
    c = ctx(tmp_path)
    for (nominal, step), co in zip(L.checkpoints(c), [20, 50, 70, 64, 60]):
        fake_eval(c, F.label_of(1, nominal), F.ckpt_path(c, 1, step), "0" * 64, co, 2, 1, n=150 if nominal == 600000 else None)
    L.stage_report(c)
    res = json.load(open(tmp_path / "results" / "curve.json"))
    g = res["gate"]
    assert g["outcome"] == "not scored" and g["seeds"]["2"]["status"] == "missing" and g["seeds"]["1"]["status"] == "incomplete"
    assert g["seeds"]["1"]["best"]["nominal"] == 800000 and res["start_policy"] is None and res["seeds"]["2"]["rows"] == []
    assert any("s1@600000` is not complete: 150 of 200" in w for w in res["read_first"]) and any("starting policy" in w for w in res["read_first"])
    md = open(tmp_path / "results" / "curve.md").read()
    assert "NOT SCORED" in md and "| 2 | no: no evaluations |" in md and "**Read first:**" in md and "| 2 | no evaluations |" in md


def test_the_report_refuses_a_folder_that_holds_another_policy_or_another_variant(tmp_path):
    c = ctx(tmp_path)
    fake_eval(c, "s1@200000", F.ckpt_path(c, 1, 399360), "0" * 64, 5, 0, 0)     # the 400k checkpoint under the 200k label
    with pytest.raises(SystemExit, match="ckpt_196608"):
        L.stage_report(c)
    c = ctx(tmp_path / "x")
    fake_eval(c, "start", c.f["start"], "1" * 64, 5, 0, 0)                      # not the starting policy's file
    with pytest.raises(SystemExit, match="not the starting policy"):
        L.stage_report(c)
    c = ctx(tmp_path / "y")
    fake_run(c, seeds=(1,))
    L.stage_report(c)
    other = L.setup(ns("b"), run=str(tmp_path / "y" / "run-b"), results=c.results)
    with pytest.raises(SystemExit, match="holds the report of box `a`"):
        L.stage_report(other)
    other.ev.run = c.run                                                        # variant b's report pointed at variant a's evaluations
    with pytest.raises(SystemExit, match="not on this variant"):
        L.build(other)


# ── the figure ───────────────────────────────────────────────────────────────

def test_the_figure_on_invented_data(tmp_path):
    pytest.importorskip("matplotlib")
    import l1_learnable as V
    c = ctx(tmp_path)
    fake_run(c)
    L.stage_report(c)
    path = tmp_path / "results" / "curve.json"
    res = json.load(open(path))
    res["invented"] = True
    json.dump(res, open(path, "w"))
    d = V.series(res, "cooperative")
    assert d["start"]["x"] == 0 and d["start"]["y"] == pytest.approx(5.0) and [p["x"] for p in d["seeds"][1]] == STEPS
    assert [p["k"] for p in d["seeds"][2]] == [12, 30, 61, 90, 90] and d["best"] == {1: 600000, 2: 800000}
    p = d["seeds"][1][2]
    assert (p["y"], p["lo"] / 100, p["hi"] / 100) == pytest.approx((35.0, *T.wilson(70, 200)))
    assert [p["k"] for p in V.series(res, "tipped_or_propped")["seeds"][1]] == [100, 40, 14, 3, 0]
    cap = V.make(str(tmp_path / "results"), str(tmp_path / "figures"))
    assert os.path.getsize(tmp_path / "figures" / V.NAME) > 20000
    text = open(tmp_path / "figures" / "captions.md").read()
    assert cap in text and "INVENTED EPISODES" in text and "\u2014" not in text
    for want in ("seeds 1, 2, every seed drawn", BV.CHECK_SET["a"], "200 starts per checkpoint", "95% Wilson interval", "n1 seed 1", "PASS: learnable"):
        assert want in cap
    assert V.stamp_of(res).startswith("INVENTED") and V.stamp_of(dict(res, dry_run=True)) == V.H.DRY_STAMP and V.stamp_of(dict(res, invented=False)) is None


def test_the_figure_draws_with_a_seed_missing_and_no_start(tmp_path):
    pytest.importorskip("matplotlib")
    import l1_learnable as V
    c = ctx(tmp_path)
    for (nominal, step), co in zip(L.checkpoints(c)[:2], [20, 50]):
        fake_eval(c, F.label_of(1, nominal), F.ckpt_path(c, 1, step), "0" * 64, co, 2, 1)
    L.stage_report(c)
    res = json.load(open(tmp_path / "results" / "curve.json"))
    d = V.series(res, "cooperative")
    assert d["start"] is None and d["seeds"][2] == [] and len(d["seeds"][1]) == 2 and d["best"] == {1: 400000, 2: None}
    cap = V.make(str(tmp_path / "results"), str(tmp_path / "figures"))
    assert "seed 2: no evaluation yet, so no line" in cap and "NOT EVALUATED" in cap and "NOT SCORED" in cap
    assert os.path.exists(tmp_path / "figures" / V.NAME)


# ── the training loop on a fake trainer (no simulator) ───────────────────────

SPEED = 300.0          # duck steps per second of the fake trainer
STARTUP = 12.0         # seconds of start-up per leg


def fake_stage_py(calls):
    def stage_py(config, seed, out, steps):
        prev = (S.read_json(os.path.join(out, "state.json")) or {}).get("step", 0)
        os.makedirs(S.rp(os.path.join(out, "checkpoints")), exist_ok=True)
        with open(S.rp(os.path.join(out, "checkpoints", f"ckpt_{steps}.zip")), "wb") as f:
            f.write(b"policy %d %d" % (seed, steps))
        F.write_json(os.path.join(out, "state.json"), {"step": steps, "wall_s": steps / SPEED})
        calls.append((config, seed, steps))
        return (steps - prev) / SPEED + STARTUP
    return stage_py


class FakeTipEv(L.TipEv):
    """TipEv without a simulator: writes an invented evaluation folder, 2 s per episode."""

    def __call__(self, label, policy, key="checks"):
        if not self.load(label):
            self.calls = getattr(self, "calls", []) + [label]
            eps = fake_eval(self.c, label, policy, T.sha256(policy), 70 if label.endswith("@600000") else 20, 4, 3)
            F.write_json(os.path.join(self.dir(label), "l1_eval.json"), {"label": label, "policy_sha256": T.sha256(policy), "ks": self.ks[key],
                                                                         "episodes": len(eps), "seconds": 2.0 * len(eps),
                                                                         "seconds_cover_every_episode": True, "workers": 1})
        return self.episodes(label)


def l1_ctx(tmp_path, monkeypatch, **kw):
    calls = []
    monkeypatch.setattr(F, "stage_py", fake_stage_py(calls))
    c = ctx(tmp_path, **kw)
    c.ev = FakeTipEv(c.run, c.task_config, c.check_set, 1, None, 4)
    c.ev.c = c
    return c, calls


def test_the_l1_training_loop_legs_timing_and_resume(tmp_path, monkeypatch):
    c, calls = l1_ctx(tmp_path, monkeypatch, seeds=[2])
    prog = L.train_seed(c, 2, first=True)
    assert calls == [(L.config_path("a"), 2, st) for st in [98304] + STEPS]    # stage.py once per leg, with the tracked config
    assert c.ev.calls == [f"s2@{n}" for n in PLANNED]                          # the timing leg is not evaluated
    assert [(p["nominal"], p["step"]) for p in prog["phases"]] == [(100000, 98304)] + list(zip(PLANNED, STEPS)) and prog["done"]
    assert prog["phases"][0]["timing_leg"] and prog["phases"][0].get("eval_s") is None and all(p["eval_s"] == 400.0 for p in prog["phases"][1:])
    assert [r["nominal"] for r in prog["curve"]] == PLANNED and prog["curve"][2] == {
        "nominal": 600000, "step": 595968, "sim_steps": 198656, "n": 200, "coop": 70, "task": 70, "tipped": 4, "propped": 3, "tipped_or_propped": 7,
        "falls": 0, "timeouts": 126, "overlap_mean": pytest.approx((70 * 0.9 + 130 * 0.2) / 200)}
    out = tmp_path / "run" / "s2"
    assert S.read_json(str(out / "l1.json")) == json.loads(json.dumps(prog)) and open(out / "l1-config.yaml").read() == L.config_text("a")
    assert sorted(os.listdir(tmp_path / "run")) == ["evals", "s2"] and sorted(os.listdir(tmp_path / "run" / "evals")) == sorted(f"s2@{n}" for n in PLANNED)
    t = S.read_json(str(out / "timing.json"))
    first, second = t["readings"]
    assert (first["when"], second["when"]) == ("timing leg", "first evaluated checkpoint") and first["duck_steps"] == 98304 and first["sim_steps"] == 32768
    assert first["s_per_100k_duck_steps"] == pytest.approx(100000 / SPEED) and first["sim_steps_per_s"] == pytest.approx(100.0)
    assert first["startup_overhead_s_per_leg"] == pytest.approx(STARTUP) and not first["evaluation_in_projection"]    # no evaluation timed yet on this "pod"
    assert first["this_seed"]["total_s"] == pytest.approx(995328 / SPEED + 6 * STARTUP)
    assert first["process"]["total_hours"] == pytest.approx((995328 / SPEED + 6 * STARTUP) / 3600) and first["process"]["seeds"] == [2]
    assert first["process"]["cost"] == pytest.approx(0.56 * first["process"]["total_hours"])
    assert second["evaluation_in_projection"] and second["eval_s_per_episode"] == pytest.approx(2.0)
    assert second["this_seed"]["total_s"] == pytest.approx(995328 / SPEED + 6 * STARTUP + 5 * 200 * 2.0)
    assert second["this_seed"]["remaining_s"] == pytest.approx(second["this_seed"]["total_s"] - (196608 / SPEED + 2 * STARTUP + 400.0))
    log = open(out / "l1.log").read()
    assert "TIMING seed 2 (timing leg): 98,304 duck steps (32,768 simulator steps)" in log and "333 s per 100k duck steps" in log
    assert "evaluation NOT in the projection" in log and "seed 2 (specialist) trained: 995,328 duck steps (331,776 simulator steps)" in log
    assert "tipped or propped 7/200" in log
    n_calls, n_evals = len(calls), len(c.ev.calls)
    assert L.train_seed(c, 2, first=True)["done"] and len(calls) == n_calls and len(c.ev.calls) == n_evals    # a rerun does nothing again
    assert len(S.read_json(str(out / "timing.json"))["readings"]) == 2


def test_the_l1_run_stops_with_exit_code_3_when_the_projection_is_over_the_limit(tmp_path, monkeypatch):
    c, calls = l1_ctx(tmp_path, monkeypatch, seeds=[2], max_projected_hours=0.5)       # the fake run needs about 0.94 h of training alone
    with pytest.raises(SystemExit) as e:
        L.train_seed(c, 2, first=True)
    assert e.value.code == 3 == F.EXIT_TOO_SLOW and [st for _, _, st in calls] == [98304] and not hasattr(c.ev, "calls")
    assert "STOP: the projection for this process" in open(tmp_path / "run" / "s2" / "l1.log").read()
    with pytest.raises(SystemExit) as e:                                               # a rerun with the same limit trains nothing
        L.train_seed(c, 2, first=True)
    assert e.value.code == 3 and len(calls) == 1
    c.max_hours = 1.0                                                                  # enough for training, not with the evaluations
    with pytest.raises(SystemExit) as e:
        L.train_seed(c, 2, first=True)
    assert e.value.code == 3 and [st for _, _, st in calls] == [98304, 196608] and c.ev.calls == ["s2@200000"]
    c.max_hours = None
    assert L.train_seed(c, 2, first=True)["done"] and [st for _, _, st in calls] == [98304] + STEPS    # it continues from the checkpoint


def test_the_start_policy_is_evaluated_by_the_process_with_the_first_seed_only(tmp_path, monkeypatch):
    c, _ = l1_ctx(tmp_path, monkeypatch, seeds=[2])
    L.stage_start(c)
    assert not hasattr(c.ev, "calls") and not os.path.exists(tmp_path / "run" / "evals")
    c, _ = l1_ctx(tmp_path, monkeypatch, seeds=[1])
    if not os.path.exists(S.rp(c.f["start"])):
        pytest.skip("the starting policy file is not on this machine (runs/ is git-ignored)")
    L.stage_start(c)
    assert c.ev.calls == ["start"] and os.path.exists(tmp_path / "run" / "evals" / "start" / "l1_eval.json")
    L.train_seed(c, 1, first=True)                                             # with the start evaluation there, the first projection has the evaluations
    first = S.read_json(str(tmp_path / "run" / "s1" / "timing.json"))["readings"][0]
    assert first["evaluation_in_projection"] and first["eval_s_per_episode_from"] == "the starting policy's evaluation"
    assert first["process"]["total_s"] == pytest.approx(995328 / SPEED + 6 * STARTUP + 6 * 200 * 2.0)   # 5 checkpoints and the start policy


def test_a_changed_config_stops_a_seed_that_started_with_another(tmp_path, monkeypatch):
    c, calls = l1_ctx(tmp_path, monkeypatch, seeds=[1], max_projected_hours=0.5)
    with pytest.raises(SystemExit):
        L.train_seed(c, 1, first=True)
    L.write_text(os.path.join(c.run, "s1", "l1-config.yaml"), "name: something else\n")
    c.max_hours = None
    with pytest.raises(SystemExit, match="is not .* as it is now"):
        L.train_seed(c, 1, first=True)
    assert len(calls) == 1


# ── f1's own loop, which now runs on the same pieces ─────────────────────────

def test_the_f1_training_loop_still_runs_its_plan_with_its_file_names(tmp_path, monkeypatch):
    import f1_fake_run
    import run_z1_zeroshot as Z
    calls, evals = [], []
    monkeypatch.setattr(F, "stage_py", fake_stage_py(calls))
    c = F.setup(argparse.Namespace(dry_run=False, workers=1, seeds=None, max_projected_hours=None))
    c.run = str(tmp_path / "f1")
    c.ev = F.Ev(c.run, c.n, 1, 6, 2, 45.0)
    assert F.tag_of(c) == "f1" and F.seed_files(c, 3) == (os.path.join(c.run, "s3"), os.path.join(c.run, "s3", "f1.log"))
    doc, rng = Z.set_doc(c.n, "checks"), random.Random(0)

    def fake_call(self, label, policy, key, mode="all", plog=False):
        evals.append(label)
        eps = [f1_fake_run.fake_episode(rng, k, doc["starts"][k], self.T[key][k], 0.5, c.n, 365, mode) for k in self.ks[key]]
        F.write_json(self.path(label, key, mode, plog), {"label": label, "policy_sha256": Z.sha256(policy), "ks": self.ks[key], "seconds": 3.0, "workers": 1,
                                                         "episodes": eps}, indent=None)
        return eps
    monkeypatch.setattr(F.Ev, "__call__", fake_call)
    plan = F.planned_checkpoints(c, "finetune")
    prog = F.train_seed(c, 1, first=True)
    assert [st for _, _, st in calls] == [st for _, st in plan] and {cfg for cfg, _, _ in calls} == {F.CONFIG}
    assert evals == [F.label_of(1, nom) for nom, _ in plan]                    # every f1 checkpoint is evaluated, in order
    assert [(p["nominal"], p["step"]) for p in prog["phases"]] == plan and prog["done"] and prog["arm"] == "finetune"
    assert all(p["eval_s"] == 3.0 and p["eval_episodes"] == 6 and p["sha256"] for p in prog["phases"]) and len(prog["curve"]) == len(plan)
    assert set(prog["curve"][0]) == {"nominal", "step", "sim_steps", "coop", "task", "centre", "overlap_mean", "n", "falls", "timeouts", "coop_by_turn"}
    out = tmp_path / "f1" / "s1"
    assert sorted(f for f in os.listdir(out) if f.startswith(("f1", "l1"))) == ["f1.json", "f1.lock", "f1.log"]    # the lock goes when the process ends
    assert S.read_json(str(out / "f1.json"))["done"] and F.seed_progress(c, 1)["done"]
    t = S.read_json(str(out / "timing.json"))                                  # at the first checkpoint at or past 100k, as before
    assert t["duck_steps"] == 98304 and t["checkpoint_nominal"] == 100000 and t["s_per_100k_duck_steps"] == pytest.approx(100000 / SPEED)
    assert S.read_json(os.path.join(c.run, "timing.json")) == t               # the plan's first seed owns the run's timing.json
    log = open(out / "f1.log").read()
    assert "seed 1 (finetune): training to 49,152 duck steps (16,384 simulator steps) (the plan's 50,000)" in log and "TIMING seed 1:" in log
    assert "seed 1 (finetune) trained: 995,328 duck steps (331,776 simulator steps)" in log
    n = len(calls)
    assert F.train_seed(c, 1, first=True)["done"] and len(calls) == n and len(evals) == len(plan)      # a rerun does nothing again
    c.max_hours = 0.001
    with pytest.raises(SystemExit) as e:                                       # and the stop still works, from the stored timing
        F.train_seed(c, 1, first=True)
    assert e.value.code == 3
