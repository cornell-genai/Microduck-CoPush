"""tip_eval's pure helpers (scripts/rl/tip_eval.py): the propped definition, the push-height median, the statics of
tipping against sliding, the clip rule, and the report's counting on a small hand-made run folder. No simulation."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

import tip_eval as T  # noqa: E402


# ── propped: tilt at least 15 degrees for at least 10 consecutive steps ───────

def test_propped_needs_ten_steps_in_a_row():
    assert T.propped([0.0] * 3 + [20.0] * 10 + [0.0] * 4) == (True, 4)          # exactly 10 counts; the run begins at step 4
    assert T.propped([0.0] * 3 + [20.0] * 9 + [0.0] * 4) == (False, None)       # 9 does not
    assert T.propped([20.0] * 6 + [3.0] + [20.0] * 6) == (False, None)          # two separate runs of 6 do not
    assert T.propped([20.0] * 6 + [3.0] + [20.0] * 10) == (True, 8)             # the second run is long enough
    assert T.propped([]) == (False, None)


def test_propped_counts_a_tilt_of_exactly_15():
    assert T.propped([15.0] * 10) == (True, 1)
    assert T.propped([14.99] * 30) == (False, None)
    assert T.propped([15.0] * 9 + [14.99] + [15.0] * 9) == (False, None)
    assert T.propped([16.0] * 25) == (True, 1)                                   # the first step of the first run, not every run


def test_tilt_fields_keep_tipped_and_propped_apart():
    tipped_fast = T.tilt_fields([2.0, 6.0, 18.0, 31.0], "box_tipped")           # over the limit before 2 s at 15 degrees
    assert tipped_fast["tipped"] and not tipped_fast["propped"] and tipped_fast["tipped_or_propped"]
    assert (tipped_fast["tip_step"], tipped_fast["peak_tilt_deg"], tipped_fast["peak_tilt_step"]) == (4, 31.0, 4)
    assert tipped_fast["tilt_first_over_5_step"] == 2
    held = T.tilt_fields([1.0] * 5 + [22.0] * 12 + [4.0] * 3, "timeout")        # propped, never over the limit
    assert not held["tipped"] and held["propped"] and held["tipped_or_propped"]
    assert held["tip_step"] is None and held["propped_first_step"] == 6 and held["peak_tilt_step"] == 6
    both = T.tilt_fields([20.0] * 12 + [30.5], "box_tipped")
    assert both["tipped"] and both["propped"] and both["tip_step"] == 13 and both["propped_first_step"] == 1
    flat = T.tilt_fields([1.0, 2.0, 1.5], "success")
    assert not flat["tipped_or_propped"] and flat["tilt_first_over_5_step"] is None
    fell = T.tilt_fields([1.0, 40.0], "fall")                                    # over the limit, but the episode ended in a fall
    assert not fell["tipped"] and not fell["tipped_or_propped"] and fell["peak_tilt_deg"] == 40.0


# ── small numeric helpers ─────────────────────────────────────────────────────

def test_weighted_median_follows_the_force():
    assert T.weighted_median([0.02, 0.08], [1.0, 3.0]) == 0.08                   # most of the force is high
    assert T.weighted_median([0.08, 0.02], [1.0, 3.0]) == 0.02
    assert T.weighted_median([0.02, 0.05, 0.08], [1.0, 1.0, 1.0]) == 0.05
    assert T.weighted_median([0.02, 0.08], [1.0, 1.0]) == 0.02                   # a tie: the lowest height reaching half
    assert T.weighted_median([0.03], [0.0]) is None and T.weighted_median([], []) is None


def test_quantile_interpolates():
    assert T.median([3, 1, 2]) == 2 and T.median([1, 2, 3, 4]) == 2.5 and T.median([]) is None
    assert T.quantile(list(range(11)), 0.90) == pytest.approx(9.0)
    assert T.quantile([0.0, 10.0], 0.90) == pytest.approx(9.0)


def test_plan_batches_keeps_every_start_once():
    assert T.plan_batches(list(range(7)), 3) == [[0, 1, 2], [3, 4, 5], [6]]
    assert T.plan_batches([], 4) == [] and T.plan_batches([5], 0) == [[5]]


# ── statics: the current box, 0.10 m deep, 0.09 m tall, friction 1.0, uniform ─

def test_statics_of_the_current_box_by_hand():
    m, g, arm, c, mu, height = 0.90, 9.81, 0.05, 0.045, 1.0, 0.09
    assert T.slide_force(mu, m) == pytest.approx(0.90 * 9.81)                    # 8.829 N
    assert T.tip_force(m, arm, 0.08) == pytest.approx(0.90 * 9.81 * 0.05 / 0.08)  # 5.518 N at hip height
    assert T.tip_force(m, arm, 0.05) == pytest.approx(T.slide_force(mu, m))      # equal at the critical height
    assert T.critical_height(arm, mu) == pytest.approx(0.05)
    assert T.self_fall_deg(arm, c) == pytest.approx(math.degrees(math.atan(0.05 / 0.045)))
    assert T.self_fall_deg(arm, c) == pytest.approx(48.01, abs=0.01)
    s = T.statics(m, arm, c, mu, height, g)
    assert s["slide_force_n"] == pytest.approx(8.829) and s["critical_height_m"] == pytest.approx(0.05)
    assert s["critical_height_share_of_box_height"] == pytest.approx(0.05 / 0.09)
    assert s["a_push_on_the_face_can_tip_it_first"] is True
    assert s["tip_force_at_top_n"] == pytest.approx(0.90 * 9.81 * 0.05 / 0.09)
    assert [b["h_m"] for b in s["by_height"]] == pytest.approx([0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09])
    by = {round(b["h_m"], 2): b for b in s["by_height"]}
    assert not by[0.04]["tips_first"] and not by[0.05]["tips_first"] and by[0.06]["tips_first"] and by[0.08]["tips_first"]
    assert by[0.08]["tip_over_slide"] == pytest.approx(0.05 / 0.08)


def test_statics_scale_as_the_formula_says():
    # the mass drops out of which comes first; a deeper or lower box, or a slipperier floor, slides first
    assert T.critical_height(0.05, 1.0) == T.critical_height(0.05, 1.0)
    assert T.statics(0.60, 0.05, 0.045, 1.0, 0.09)["critical_height_m"] == pytest.approx(T.statics(0.90, 0.05, 0.045, 1.0, 0.09)["critical_height_m"])
    wide = T.statics(0.90, 0.10, 0.045, 1.0, 0.09)                               # 0.20 m deep
    assert wide["critical_height_m"] == pytest.approx(0.10) and wide["a_push_on_the_face_can_tip_it_first"] is False
    assert T.statics(0.90, 0.05, 0.045, 0.5, 0.09)["critical_height_m"] == pytest.approx(0.10)
    low = T.statics(0.90, 0.05, 0.0225, 1.0, 0.045)                              # half as tall: the top edge is under h*
    assert low["a_push_on_the_face_can_tip_it_first"] is False and low["self_fall_deg"] == pytest.approx(math.degrees(math.atan(0.05 / 0.0225)))
    assert low["by_height"][-1]["h_m"] == pytest.approx(0.045)                   # the top of the box is always in the table
    here = T.at_height(0.90, 0.05, 1.0, 0.08)
    assert here["tips_first"] and here["tip_force_n"] == pytest.approx(5.518, abs=0.001) and T.at_height(0.90, 0.05, 1.0, None) is None


# ── the clip rule ─────────────────────────────────────────────────────────────

def _ep(i, turn, reason, tilts, task=False, heights=(0.08, 0.07), before=(0.085, 0.075), progress=0.5, k=None, fell=False):
    e = {"k": i if k is None else k, "id": i, "turn": turn, "reason": reason, "steps": len(tilts), "task": task, "cooperative": task,
         "centre": task, "fell_any": fell, "progress_share": progress, "rock_deg": 2.0, "box_speed_mm_step": 6.0,
         "push_height_median_m": list(heights), "push_height_max_m": [h + 0.005 if h is not None else None for h in heights],
         "push_height_median_before_tilt_m": list(before), "push_height_max_before_tilt_m": [0.09, 0.088],
         "part_impulse": {"hips": 3.0, "feet": 1.0}, "tilt_by_step": list(tilts), "perf": {"seconds": 1.0, "rss_mb": 500.0, "max_rss_mb": 600.0, "pid": 1, "n": i + 1}}
    e.update(T.tilt_fields(list(tilts), reason))
    return e


TIP = [5.0, 18.0, 31.0]                       # ends box_tipped at step 3
PROP = [2.0] + [20.0] * 10 + [2.0]            # propped from step 2, ends another way
FLAT = [1.0, 2.0, 1.0]


def test_gif_rule_takes_the_first_by_start_id():
    eps = [_ep(7, 0.0, "box_tipped", TIP), _ep(3, 0.0, "success", FLAT, task=True), _ep(5, 0.0, "timeout", PROP),
           _ep(1, 0.0, "timeout", FLAT), _ep(9, 0.0, "box_tipped", TIP)]
    assert [e["id"] for e in T.pick_gifs(eps, "first_tipped", 2)] == [5, 7]      # tipped or propped, lowest ids first
    assert [e["id"] for e in T.pick_gifs(eps, "first_tipped", 10)] == [5, 7, 9]  # fewer than asked: only those that exist
    assert [e["id"] for e in T.pick_gifs(eps, "first_any", 3)] == [1, 3, 5]
    assert T.pick_gifs(eps, "first_any", 0) == []
    with pytest.raises(ValueError):
        T.pick_gifs(eps, "best_looking", 1)


def test_gif_name_carries_the_facts():
    name = T.gif_name(3, "policy", _ep(12, 53.2, "box_tipped", [20.0] * 12 + [31.4]))
    assert name == "n3_policy_id012_turn+53_box_tipped_step13_peak31_propped"
    assert T.gif_name(2, "scripted_toward", _ep(4, -7.0, "success", FLAT)) == "n2_scripted_toward_id004_turn-7_success_step3_peak2"


# ── the report on a hand-made run folder ──────────────────────────────────────

def _run_folder(path, eps, controller="policy", n=3, batch=2):
    ks = [e["k"] for e in eps]
    meta = {"config": "experiments/stage3-scaling/configs/n3.yaml", "set": "experiments/test_sets/stage3_n3_checks.json", "controller": controller,
            "policy": None, "n_ducks": n, "box": {"size": [0.48, 0.10, 0.09], "mass": 0.90}, "max_steps": 365, "noise": "none",
            "tilt_limit_deg": 30.0, "ks": ks, "definitions": T.definitions(), "batches": T.plan_batches(ks, batch)}
    os.makedirs(os.path.join(path, "batches"))
    json.dump(meta, open(os.path.join(path, "run.json"), "w"))
    for i, b in enumerate(meta["batches"]):
        json.dump({"batch": i, "ks": b, "machine": {"machine": "test"}, "episodes": [e for e in eps if e["k"] in b]},
                  open(os.path.join(path, "batches", f"batch_{i:03d}.json"), "w"))
    return str(path)


def _six():
    return [_ep(0, 0.0, "box_tipped", TIP, progress=0.2),                        # straight, tipped at step 3
            _ep(1, 10.0, "timeout", PROP, progress=0.4),                         # straight, propped
            _ep(2, 50.0, "success", FLAT, task=True, progress=1.0, heights=(0.06, None)),
            _ep(3, -20.0, "fall", FLAT, progress=-0.1, fell=True),
            _ep(4, 30.0, "box_tipped", [20.0] * 59 + [31.0], progress=0.3),      # tipped at step 60, and propped
            _ep(5, 15.0, "box_lost", FLAT, progress=0.6)]                        # +15 is still a straight push


def test_report_counts_a_small_run(tmp_path):
    d = _run_folder(tmp_path / "n3_policy", _six())
    meta, eps = T.load_run(d)
    assert [e["k"] for e in eps] == [0, 1, 2, 3, 4, 5] and meta["machines_seen"] == 1
    r = T.summarize_run(dict(meta, out=d), eps, "n3_policy")
    assert (r["episodes"], r["episodes_expected"], r["complete"]) == (6, 6, True)
    assert (r["task"]["k"], r["cooperative"]["k"], r["falls"]["k"]) == (1, 1, 1)
    assert (r["tipped"]["k"], r["propped"]["k"], r["tipped_or_propped"]["k"]) == (2, 2, 3)      # start 4 is both
    assert r["tipped_or_propped"]["rate"] == pytest.approx(0.5)
    lo, hi = T.wilson(3, 6)
    assert r["tipped_or_propped"]["ci"] == pytest.approx([lo, hi]) and lo == pytest.approx(0.1876, abs=1e-3) and hi == pytest.approx(0.8124, abs=1e-3)
    assert r["endings"] == {"success": 1, "timeout": 1, "fall": 1, "box_tipped": 2, "box_lost": 1}
    assert r["tip_step_median"] == pytest.approx(31.5) and (r["tips_early"]["k"], r["tips_early"]["n"]) == (1, 2)   # steps 3 and 60
    assert r["peak_tilt_median_deg"] == pytest.approx(11.0)                      # peaks 31, 20, 2, 2, 31, 2: between 2 and 20
    assert r["peak_tilt_p90_deg"] == pytest.approx(31.0)
    assert r["progress_share_median"] == pytest.approx(0.35)                     # 0.2 0.4 1.0 -0.1 0.3 0.6
    assert r["straight_episodes"] == 3 and r["progress_share_median_straight"] == pytest.approx(0.4)
    assert r["push_height_typical_m"] == pytest.approx(0.07)                     # 5 x (0.08, 0.07) and one 0.06; the None is left out
    assert r["push_height_max_m"] == pytest.approx(0.085) and r["push_height_typical_before_tilt_m"] == pytest.approx(0.08)
    assert r["part_share"] == pytest.approx({"feet": 0.25, "hips": 0.75})
    assert r["by_turn_needed"]["-15 to +15"]["tipped_or_propped"]["k"] == 2 and r["by_turn_needed"]["-15 to +15"]["tipped_or_propped"]["n"] == 3
    assert r["by_turn_needed"]["+15 to +45"]["tipped_or_propped"] == T.cell(1, 1) and r["by_turn_needed"]["above +45"]["task"]["k"] == 1
    assert r["definitions_match"] and r["propped_recount_mismatches"] == 0


def test_report_flags_a_run_in_progress_and_a_wrong_record(tmp_path):
    eps = _six()
    eps[1]["propped"] = False                                                    # a stored flag its tilt series does not give
    d = _run_folder(tmp_path / "run", eps)
    os.remove(os.path.join(d, "batches", "batch_002.json"))                      # the last batch never finished
    meta, got = T.load_run(d)
    r = T.summarize_run(dict(meta, out=d), got, "run")
    assert (r["episodes"], r["complete"], r["propped_recount_mismatches"]) == (4, False, 1)
    text = "\n".join(T.report_lines([r], []))
    assert "is not complete: 4 of 6 episodes" in text and "not what their tilt series gives" in text


def test_paired_compare_matches_starts_by_id():
    a = [_ep(i, 0.0, "box_tipped", TIP) for i in (0, 1, 2)] + [_ep(3, 0.0, "success", FLAT, task=True), _ep(9, 0.0, "timeout", FLAT)]
    b = [_ep(0, 0.0, "box_tipped", TIP), _ep(1, 0.0, "success", FLAT, task=True), _ep(2, 0.0, "success", FLAT, task=True),
         _ep(3, 0.0, "box_tipped", TIP), _ep(8, 0.0, "timeout", FLAT)]
    p = T.paired_compare(a, b)
    assert (p["shared_starts"], p["only_in_a"], p["only_in_b"]) == (4, 1, 1)
    m = p["measures"]["tipped_or_propped"]                                       # per start A - B: 0, +1, +1, -1
    assert (m["a_only"], m["b_only"], m["both"], m["neither"]) == (2, 1, 1, 0)
    assert m["rate_a"] == pytest.approx(0.75) and m["rate_b"] == pytest.approx(0.5) and m["diff"] == pytest.approx(0.25)
    sd = math.sqrt(sum((x - 0.25) ** 2 for x in (0, 1, 1, -1)) / 3)
    assert m["ci"] == pytest.approx([0.25 - 1.96 * sd / 2, 0.25 + 1.96 * sd / 2]) and m["interval_excludes_0"] is False
    assert m["interval_has_no_width"] is False
    assert m["mcnemar_p"] == pytest.approx(1.0)
    t = p["measures"]["task"]                                                    # A - B: 0, -1, -1, +1
    assert t["diff"] == pytest.approx(-0.25) and (t["a_only"], t["b_only"]) == (1, 2)
    assert T.paired_compare(a[:1], b[:1])["measures"] == {}                      # one shared start: no interval
    same = T.paired_compare(a[:3], [_ep(i, 0.0, "timeout", FLAT) for i in (0, 1, 2)])["measures"]["tipped_or_propped"]
    assert same["diff"] == pytest.approx(1.0) and same["interval_has_no_width"] is True      # every start differs the same way
    assert same["mcnemar_p"] == pytest.approx(0.25)                              # 3 against 0: the exact test is not fooled


def test_report_command_runs_on_plain_python(tmp_path):
    """The report reads run folders with no numpy and no simulator (it runs under /usr/bin/python3 on any machine)."""
    a = _run_folder(tmp_path / "n3_policy", _six())
    b = _run_folder(tmp_path / "n3_scripted", [_ep(i, 0.0, "timeout", FLAT) for i in range(6)], controller="scripted_toward")
    md, js = str(tmp_path / "out" / "report.md"), str(tmp_path / "out" / "report.json")
    code = ("import sys; sys.argv = sys.argv[1:]; sys.path.insert(0, sys.argv.pop(0)); import tip_eval; rc = tip_eval.main(); "
            "bad = [m for m in ('numpy', 'mujoco', 'torch', 'yaml') if m in sys.modules]; assert not bad, bad; sys.exit(rc)")
    p = subprocess.run([sys.executable, "-c", code, os.path.join(ROOT, "scripts", "rl"), "tip_eval.py", "report", "--runs", a, b,
                        "--pair", a, b, "--out", md, "--json", js], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    doc = json.load(open(js))
    assert [r["label"] for r in doc["rows"]] == ["n3_policy", "n3_scripted"] and doc["definitions"] == T.definitions()
    assert doc["rows"][1]["tipped_or_propped"]["k"] == 0 and doc["rows"][1]["tip_step_median"] is None
    pair = doc["pairs"][0]
    assert (pair["a"], pair["b"], pair["shared_starts"]) == ("n3_policy", "n3_scripted", 6)
    assert pair["measures"]["tipped_or_propped"]["diff"] == pytest.approx(0.5) and pair["measures"]["tipped_or_propped"]["interval_excludes_0"]
    text = open(md).read()
    assert "| n3_policy | 6 | 1/6 (16.7%" in text and "3/6 (50.0%" in text and "## Paired comparisons" in text
    assert "\u2014" not in text                                                   # no em dashes in what the script writes


# ── the config loader is scaling_setup.n_cfg for any file ─────────────────────

@pytest.mark.parametrize("n", [2, 3])
def test_load_cfg_is_n_cfg_for_the_stage3_files(n):
    import scaling_setup as S
    path = f"experiments/stage3-scaling/configs/n{n}.yaml"
    assert T.load_cfg(path, noise=S.CLEAN_NOISE, history=4) == S.n_cfg(n, noise=S.CLEAN_NOISE, extra={"obs": {"history_steps": 4}})
    assert T.load_cfg(path, noise=S.L2_NOISE, max_steps=900) == S.n_cfg(n, noise=S.L2_NOISE, max_steps=900)
    cfg = T.load_cfg(path, noise=S.CLEAN_NOISE)
    assert cfg["env"]["n_ducks"] == n and cfg["env"]["stand_still"]["enabled"] and cfg["obs"]["history_steps"] == 1
