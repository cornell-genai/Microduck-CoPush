"""The f1 figures (scripts/viz/f1_finetune.py): the logic that is not plotting (which policies are compared, the
seed-mean interval, the episode of the push-force figure, how episodes are counted), and smoke tests that every figure
is drawn: on an invented run with the real run's shape (tests/f1_fake_run.py), and on the f1 dry run when it is on this
machine (runs/ is git-ignored). The overshoot-measures figure has its own file, tests/test_overshoot_measures.py.
No simulator and no training. Needs the RL overlay (the figure script loads the run script for its interval code)."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("stable_baselines3")
pytest.importorskip("matplotlib")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts", "rl"), os.path.join(ROOT, "scripts", "viz"), os.path.dirname(os.path.abspath(__file__))]
import f1_fake_run  # noqa: E402
import f1_finetune as V  # noqa: E402
import house as H  # noqa: E402
import run_f1_finetune as F  # noqa: E402
from copush.cooperation import wilson  # noqa: E402

F1_DRY = os.path.join(ROOT, "runs", "stage3-scaling", "f1-dry")
FIGURES = ["check_curve.png", "headline_cooperative.png", "success_by_turn_needed.png", "push_share_by_position.png", "big_turn_endings.png",
           "push_force_over_time.png", "held_still.png", "overshoot_measures.png"]


# ── which policies are compared ───────────────────────────────────────────────

def test_step_counts_as_words():
    assert [V.steps_word(x) for x in (0, 768, 4000, 50000, 200000, 1000000, 2000000, 1250000, 66666.7)] == ["0", "768", "4k", "50k", "200k", "1M", "2M", "1.25M", "66.7k"]


def test_policy_groups_are_the_start_the_budgets_in_order_and_the_specialist():
    res = {"decision": {"rule_budget": 200000},
           "arms": {"specialist@2000000": {"arm": "specialist", "budget": 2000000, "policies": ["specialist_s4@2000000", "specialist_s5@2000000"]},
                    "finetune@1000000": {"arm": "finetune", "budget": 1000000, "policies": ["finetune_s1@1000000"]},
                    "finetune@50000": {"arm": "finetune", "budget": 50000, "policies": ["finetune_s1@50000"]},
                    "start": {"arm": "start", "budget": 0, "policies": ["start"]},
                    "finetune@200000": {"arm": "finetune", "budget": 200000, "policies": ["finetune_s1@200000"]}}}
    g = V.policy_groups(res)
    assert [x["key"] for x in g] == ["start", "finetune@50000", "finetune@200000", "finetune@1000000", "specialist@2000000"]
    assert [x["name"] for x in g] == ["starting policy", "fine-tune 50k", "fine-tune 200k", "fine-tune 1M", "specialist 2M"]
    assert [x["rule"] for x in g] == [False, False, True, False, False]
    assert [x["color"] for x in g] == [H.START] + H.FINETUNE + [H.SPECIALIST]
    assert g[-1]["policies"] == ["specialist_s4@2000000", "specialist_s5@2000000"]


def test_the_budget_colours_run_light_to_dark_for_any_number_of_budgets():
    assert H.finetune_ramp(3) == H.FINETUNE and H.finetune_ramp(2) == [H.FINETUNE[0], H.FINETUNE[2]] and H.finetune_ramp(1) == [H.FINETUNE[1]]
    five = H.finetune_ramp(5)
    assert len(set(five)) == 5 and five[0] == H.FINETUNE[0] and five[-1] == H.FINETUNE[2]
    dark = lambda c: sum(int(c[i:i + 2], 16) for i in (1, 3, 5))        # noqa: E731
    assert [dark(c) for c in five] == sorted((dark(c) for c in five), reverse=True)


# ── counting episodes ────────────────────────────────────────────────────────

def rows_for(policy, coop_clean, coop_l2, turns):
    out = []
    for key, coop in (("L2", coop_l2), ("clean", coop_clean)):             # written out of order on purpose
        for k in reversed(range(len(coop))):
            out.append({"policy": policy, "set": key, "k": k, "coop": bool(coop[k]), "task": True, "turn": round(turns[key][k], 2)})
    return out


def test_test_rows_are_clean_then_L2_by_start_and_carry_the_exact_turn():
    turns = {"clean": [-20.0, 0.0, 45.004], "L2": [15.0, 80.0, 44.996]}
    rows = rows_for("a", [1, 0, 1], [0, 1, 1], turns)
    eps = V.test_rows(rows, turns)["a"]
    assert [(e["set"], e["k"]) for e in eps] == [("clean", 0), ("clean", 1), ("clean", 2), ("L2", 0), ("L2", 1), ("L2", 2)]
    assert V.vec(eps, "coop") == [1, 0, 1, 0, 1, 1]
    assert V.vec(eps, "coop", "above +45") == [1, 1]                       # 45.004 and 80: the exact turn, not the rounded 45.0
    assert V.vec(eps, "coop", "+15 to +45") == [1] and V.vec(eps, "coop", "-15 to +15") == [0, 0] and V.vec(eps, "coop", "below -15") == [1]
    rounded = V.test_rows(rows, {})["a"]                                   # no set file: the rounded turn of episodes.json
    assert V.vec(rounded, "coop", "above +45") == [1]


def test_seed_mean_interval_is_the_reports_paired_calculation():
    a = [[1, 0, 1, 1, 0, 0, 1, 0], [1, 1, 1, 0, 0, 0, 0, 0], [0, 0, 1, 1, 0, 1, 1, 0]]
    c = V.seed_mean_ci(a)
    p = F.paired(a, [[0] * 8])                                             # the seed mean minus nothing, as the report computes it
    assert c["n"] == 8 and c["mean"] == pytest.approx(p["diff_points"]) and [c["lo"], c["hi"]] == pytest.approx(p["ci_points"])
    assert c["mean"] == pytest.approx(100 * 11 / 24)                      # 4 + 3 + 4 successes of 3 x 8
    assert V.seed_mean_ci([]) == {"n": 0, "mean": None, "lo": None, "hi": None} and V.seed_mean_ci([[], []])["n"] == 0
    with pytest.raises(SystemExit):
        V.seed_mean_ci([[1, 0], [1]])


def cell(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else None, "ci": [lo, hi]}


def test_a_bar_is_wilson_for_one_policy_and_the_per_start_interval_for_several_seeds():
    one = V.bar([cell(3, 8)], [[1, 1, 1, 0, 0, 0, 0, 0]])
    assert one["kind"] == "wilson" and one["mean"] == pytest.approx(37.5) and [one["lo"] / 100, one["hi"] / 100] == pytest.approx(list(wilson(3, 8)))
    vs = [[1, 1, 1, 0, 0, 0, 0, 0], [1, 0, 0, 0, 0, 0, 0, 1]]
    two = V.bar([cell(3, 8), cell(2, 8)], vs)
    c = V.seed_mean_ci(vs)
    assert two["kind"] == "per start" and (two["mean"], two["lo"], two["hi"]) == pytest.approx((c["mean"], c["lo"], c["hi"])) and two["n"] == 8
    assert [s["rate"] for s in two["seeds"]] == pytest.approx([37.5, 25.0]) and [s["k"] for s in two["seeds"]] == [3, 2]
    no_vec = V.bar([cell(3, 8), cell(2, 8)])                               # the episode files are not there: the mean, no interval
    assert no_vec["mean"] == pytest.approx(31.25) and no_vec["lo"] is None and no_vec["kind"] is None
    empty = V.bar([cell(0, 0), cell(0, 0)], [[], []])
    assert empty["n"] == 0 and empty["mean"] is None
    with pytest.raises(SystemExit):                                        # the episodes and the report disagree: never drawn
        V.bar([cell(3, 8)], [[1, 1, 0, 0, 0, 0, 0, 0]])


def test_endings_are_counted_in_the_categories_of_the_z1_figure():
    eps = [{"coop": True, "task": True, "ending": None}, {"coop": False, "task": True, "ending": None},
           {"coop": False, "task": False, "ending": "timeout, angle off"}, {"coop": False, "task": False, "ending": "timeout, angle off"},
           {"coop": False, "task": False, "ending": "timeout, angle fine"}, {"coop": False, "task": False, "ending": "fall"},
           {"coop": False, "task": False, "ending": "box_tipped"}, {"coop": False, "task": False, "ending": "box_lost"}]
    c = V.ending_counts(eps)
    assert c == {"cooperative success": 1, "task success, a duck under 1/(2N)": 1, "timeout, angle off": 2, "timeout, angle fine": 1, "fall": 1, "other": 2}
    assert list(c) == list(V.END_CATS) and sum(V.ending_counts([]).values()) == 0


# ── the episode of the push-force figure ──────────────────────────────────────

def pick_row(coop, task=0, overlap=0.0, step=196608):
    return {"coop": coop, "task": task, "overlap_mean": overlap, "step": step, "nominal": 200000, "label": "x"}


def test_the_force_figure_uses_the_rule_budget_pick_that_is_best_on_the_check_set():
    res = {"decision": {"rule_budget": 200000},
           "seeds": {"1": {"arm": "finetune", "picks": {"50000": pick_row(99), "200000": pick_row(40)}},
                     "2": {"arm": "finetune", "picks": {"200000": pick_row(55)}},
                     "3": {"arm": "finetune", "picks": {"200000": pick_row(55)}},
                     "4": {"arm": "specialist", "picks": {"2000000": pick_row(90)}}}}
    seed, row = V.rule_pick(res)
    assert seed == 2 and row["coop"] == 55                                 # the most cooperative successes, ties to the lower seed
    res["seeds"]["3"]["picks"]["200000"] = pick_row(55, task=3)
    assert V.rule_pick(res)[0] == 3                                        # then task successes, as the run script's pick_key
    assert V.rule_pick({"decision": {"rule_budget": 200000}, "seeds": {"4": res["seeds"]["4"]}}) == (None, None)


def rep(i, key, steps, coop=True, ok=None, overlap=0.5):
    return {"id": i, "set_key": key, "steps": steps, "cooperative": coop, "success": coop if ok is None else ok, "final_overlap": overlap}


def test_force_episode_is_the_median_length_cooperative_success():
    reps = [rep(1, "clean", 300), rep(2, "clean", 100), rep(3, "L2", 200), rep(4, "L2", 250), rep(9, "clean", 50, coop=False)]
    e, kind = V.force_episode(reps)
    assert (e["id"], e["steps"]) == (3, 200) and kind == "big-turn cooperative success"       # of 100, 200, 250, 300: the lower middle
    tie = [rep(7, "L2", 200), rep(5, "L2", 200), rep(5, "clean", 200)]
    assert [(x["id"], x["set_key"]) for x in [V.force_episode(tie)[0]]] == [(5, "L2")]         # sorted (5 clean, 5 L2, 7 L2): the middle one
    assert V.force_episode(tie[1:])[0]["set_key"] == "clean"                                   # of two: the lower, the clean set first
    assert V.force_episode([rep(2, "clean", 10)])[0]["id"] == 2


def test_force_episode_falls_back_to_the_failure_with_the_most_box_inside():
    reps = [rep(1, "clean", 365, coop=False, overlap=0.1), rep(2, "L2", 365, coop=False, overlap=0.6), rep(3, "clean", 80, coop=False, overlap=0.6),
            rep(4, "clean", 90, coop=False, ok=True, overlap=0.9)]
    e, kind = V.force_episode(reps)
    assert e["id"] == 2 and kind.startswith("big-turn failure")                                # 0.6 twice: the lower start id
    e, kind = V.force_episode([rep(4, "clean", 90, coop=False, ok=True), rep(5, "clean", 70, coop=False, ok=True)])
    assert e["id"] == 5 and "under its share" in kind                                          # only task successes that are not cooperative
    assert V.force_episode([]) == (None, None)


def test_small_helpers():
    assert V.running_mean([0, 0, 10, 0, 0], 5) == [10 / 3, 2.5, 2.0, 2.5, 10 / 3]
    assert V.position_names(3) == ["outer end", "middle", "inner end"] and V.position_names(2) == ["outer end", "inner end"]
    assert len(V.position_names(5)) == 5 and V.position_names(1) == ["only duck"]
    assert H.err(10.0, 4.0, 15.0) == [[6.0], [5.0]] and H.err(10.0, None, None) == [[0.0], [0.0]] and H.err(0.0, float("nan"), float("nan")) == [[0.0], [0.0]]


# ── every figure, on an invented run with the real run's shape ────────────────

def recount(run, results, out):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "rl", "overshoot_recount.py"), "--f1-run", run, "--f1-results",
                        os.path.join(results, "results.json"), "--out", out], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.load(open(out))


@pytest.fixture(scope="module")
def fake(tmp_path_factory):
    """tests/f1_fake_run.py: the plan's 6 seeds and every checkpoint, 12 invented starts per set, 3 replays per set."""
    root = tmp_path_factory.mktemp("f1_fake")
    run, results = f1_fake_run.build(str(root), limit=12, replays=3, seed=1)
    return str(root), run, results


def test_every_figure_is_drawn_on_the_invented_full_shaped_run(fake):
    root, run, results = fake
    rc = recount(run, results, os.path.join(results, "overshoot_recount.json"))
    assert rc["check_against_results_json"]["differences"] == [] and rc["check_against_results_json"]["compared"] == 9
    assert [g for g in rc["group_order"] if "pooled" in g] == ["fine-tune 200k, seeds pooled", "specialist 2M, seeds pooled"]
    out = os.path.join(root, "figures")
    done = V.make(run, results, out)
    assert [name for name, _ in done] == FIGURES[:5] + [FIGURES[5]] + [FIGURES[6], FIGURES[7]]
    for name in FIGURES:
        assert os.path.getsize(os.path.join(out, name)) > 10000, name
    text = open(os.path.join(out, "captions.md")).read()
    assert all("## " + name in text for name in FIGURES) and "INVENTED EPISODES" in text and "Not drawn" not in text
    assert "fine-tune seeds 1, 2, 3" in text and "specialist seeds 4, 5, 6" in text and "1 simulator step = 3 duck steps" in text


def test_the_figure_data_must_match_the_report(fake, tmp_path):
    root, run, results = fake
    D = V.Data(run, results)
    assert [g["key"] for g in D.groups] == ["start", "finetune@50000", "finetune@200000", "finetune@1000000", "specialist@2000000"]
    assert [len(g["policies"]) for g in D.groups] == [1, 3, 3, 3, 3] and D.seeds == [1, 2, 3, 4, 5, 6] and D.n_tests == 24
    g = D.groups[2]
    b = D.test_bar(g, "coop")
    p = D.res["arms"]["finetune@200000"]["mean_rates"]["cooperative"]
    assert b["kind"] == "per start" and b["mean"] == pytest.approx(100 * p) and len(b["seeds"]) == 3 and b["lo"] <= b["mean"] <= b["hi"]
    vs = D.res["arms"]["finetune@200000"]["vs_specialist"]["cooperative"]                    # the bars differ by the report's paired difference
    assert b["mean"] - D.test_bar(D.groups[4], "coop")["mean"] == pytest.approx(vs["diff_points"])
    assert D.eval_vec("start", "hold_a") is not None and sum(D.eval_vec("start", "all")) == D.pol["start"]["checks_all"]["task"]["k"]
    assert D.replays(g["policies"][0]) is not None and D.replays(D.groups[1]["policies"][0]) is None     # only the rule's picks are replayed
    rows = json.load(open(os.path.join(results, "episodes.json")))                           # one episode changed: the check refuses
    i = next(i for i, e in enumerate(rows) if e["policy"] == "start" and e["set"] == "clean")
    rows[i]["coop"] = not rows[i]["coop"]
    bad = tmp_path / "results"
    bad.mkdir()
    (bad / "episodes.json").write_text(json.dumps(rows))
    (bad / "results.json").write_text(open(os.path.join(results, "results.json")).read())
    with pytest.raises(SystemExit, match="results.json has"):
        V.Data(run, str(bad))
    with pytest.raises(SystemExit, match="no results.json"):
        V.Data(run, str(tmp_path / "nowhere"))


def test_missing_caches_give_a_note_not_a_crash(fake, tmp_path):
    """Only results.json and episodes.json are there (no evals/, no pushlog/, no recount): the figures that need the
    caches say so in captions.md, and the held-still bars are drawn without an interval."""
    root, run, results = fake
    res = tmp_path / "results"
    res.mkdir()
    for fn in ("results.json", "episodes.json"):
        (res / fn).write_text(open(os.path.join(results, fn)).read())
    done = V.make(str(tmp_path / "no_run"), str(res), str(tmp_path / "figures"))
    names = [name for name, _ in done]
    assert names.count(None) == 2 and "push_force_over_time.png" not in names and "overshoot_measures.png" not in names
    text = open(tmp_path / "figures" / "captions.md").read()
    assert "push_force_over_time.png was not drawn: no push log" in text and "overshoot_measures.png was not drawn" in text
    assert "without an interval" in text and os.path.getsize(tmp_path / "figures" / "held_still.png") > 10000


# ── every figure, on the f1 dry run (few episodes, empty groups) ──────────────

@pytest.mark.skipif(not os.path.isfile(os.path.join(F1_DRY, "results", "results.json")), reason="the f1 dry run is not on this machine (runs/ is git-ignored)")
def test_every_figure_is_drawn_on_the_f1_dry_run(tmp_path):
    rc = str(tmp_path / "overshoot_recount.json")
    recount(F1_DRY, os.path.join(F1_DRY, "results"), rc)
    done = V.make(F1_DRY, os.path.join(F1_DRY, "results"), str(tmp_path / "figures"), recount=rc)
    assert [name for name, _ in done] == FIGURES[:5] + [FIGURES[5]] + [FIGURES[6], FIGURES[7]]
    for name in FIGURES:
        assert os.path.getsize(tmp_path / "figures" / name) > 10000, name
    text = open(tmp_path / "figures" / "captions.md").read()
    assert "DRY RUN" in text and all("## " + name in text for name in FIGURES)
