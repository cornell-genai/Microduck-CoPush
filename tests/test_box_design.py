"""Box design comparison (scripts/rl/box_design.py): the two design masses per N, the step-limit formula, and that the
script writes nothing into the shared Stage 3 results, configs or set files. No simulation."""
from __future__ import annotations

import os
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

import box_design as B  # noqa: E402
import scaling_setup as S  # noqa: E402


def _args(*argv):
    return B.parser().parse_args(["openloop", *argv])


def _config_scaling(n):
    """Design 1's config, superseded on 2027-01-01 (the N = 3 to 5 configs hold the constant load now)."""
    return yaml.safe_load(open(os.path.join(ROOT, os.path.dirname(S.CFG[n]), "superseded", f"n{n}.yaml")))["scaling"]


@pytest.mark.parametrize("n, design1, design2", [(4, 1.80, 1.20), (5, 2.70, 1.50)])
def test_design_masses(n, design1, design2):
    m = B.design_masses(n)
    assert m["design1"] == pytest.approx(design1) and m["design2"] == pytest.approx(design2)
    assert m["design1"] == pytest.approx(_config_scaling(n)["mass_kg"])        # Design 1 is the superseded N config
    assert m["design2"] == pytest.approx(B.LOAD_PER_DUCK_KG * n) and B.LOAD_PER_DUCK_KG == 0.30
    assert B.config_step_limit(n) == _config_scaling(n)["step_limit"] == {4: 135, 5: 198}[n]
    now = yaml.safe_load(open(os.path.join(ROOT, S.CFG[n])))["scaling"]       # the config in use is Design 2 since 2027-01-01
    assert now["design"] == "constant_load" and now["mass_kg"] == pytest.approx(m["design2"])


def test_step_limit_formula_on_made_up_speeds():
    assert B.step_limit(0.010, 0.50) == 65                  # 1.3 x 0.50 / 0.010 = 65 exactly
    assert B.step_limit(0.010, 0.501) == 66                 # rounds up
    assert B.step_limit(0.005, 0.50) == 130                 # half the speed, twice the steps
    assert B.step_limit(0.0, 0.50) is None and B.step_limit(-0.001, 0.50) is None


def test_window_on_made_up_speeds():
    w = B.window(0.002, 100, 0.40)                          # covers 0.20 m; allowed 0.7 x 0.40 = 0.28 m
    assert w == {"step_limit": 100, "missing_one_reach_m": 0.2, "allowed_m": 0.28, "window_ok": True}
    assert B.window(0.003, 100, 0.40)["window_ok"] is False                     # covers 0.30 m
    assert B.window(0.0028, 100, 0.40)["window_ok"] is True                     # exactly the allowed distance
    assert B.window(0.002, None, 0.40)["window_ok"] is False


@pytest.mark.parametrize("n", [4, 5])
def test_formula_gives_the_config_limit_from_the_recorded_speed(n):
    """The same rule as scaling_setup's `limits`: the recorded N-duck speed at the config mass gives the config's limit."""
    prev = B.previous_speeds(n, B.design_masses(n)["design1"])
    assert prev is not None and set(prev["speed_m_step_mean"]) == set(B.modes_for(n))
    assert B.step_limit(prev["speed_m_step_mean"]["all"], B.entry_quantiles(n)["p90"]) == B.config_step_limit(n)
    assert B.previous_speeds(n, 0.123) is None


def test_modes():
    assert B.modes_for(4) == ["all", "hold_a", "hold_b", "hold_c", "hold_d"]
    assert B.modes_for(5) == ["all", "hold_a", "hold_b", "hold_c", "hold_d", "hold_e"]


def test_design_summary_on_made_up_cells():
    cell = lambda v: {"speed_m_step_mean": v, "falls": 0}                       # noqa: E731
    entry = {"p10": 0.40, "p50": 0.55, "p90": 0.50}
    cells = {"all": cell(0.010), "hold_a": cell(0.004), "hold_b": cell(0.006), "hold_c": cell(0.003), "hold_d": cell(0.005)}
    s = B.design_summary(4, "design2", 1.2, cells, entry)
    assert s["missing_one_fastest_mode"] == "hold_b" and s["speed_missing_one_m_step"] == 0.006
    assert s["ratio_missing_one_over_all"] == 0.6 and s["ratio_at_most_half"] is False
    assert s["step_limit_formula"] == s["step_limit_used"] == 65 and "step_limit_config" not in s
    assert s["window_formula_limit"]["missing_one_reach_m"] == 0.39 and s["window_formula_limit"]["window_ok"] is False
    assert s["previous"] is None                            # 1.20 kg at N = 4 was never recorded
    s1 = B.design_summary(4, "design1", B.design_masses(4)["design1"], cells, entry)
    assert s1["step_limit_config"] == s1["step_limit_used"] == 135 and s1["step_limit_formula"] == 65
    assert s1["window_config_limit"]["step_limit"] == 135 and s1["window_formula_limit"]["step_limit"] == 65
    assert s1["previous_vs_new"]["speed_all_m_step"]["new"] == 0.010           # the recorded speeds sit next to the new ones
    assert s1["built_at_mass_kg_2026_12_30"] == 1.40 and "built_at_mass_kg_2026_12_30" not in s
    rows = B.remeasured_limits([s, s1])
    assert len(rows) == 1 and rows[0]["n"] == 4 and rows[0]["config_step_limit"] == 135 and rows[0]["step_limit_formula_now"] == 65
    assert rows[0]["speed_all_m_step_2026_12_30"] == 0.006519                   # from results/speeds_n4.json
    assert rows[0]["step_limit_formula_2026_12_30"] == 100                      # ceil(1.3 x 0.50 / 0.006519), the made-up p90
    assert rows[0]["built_at_mass_kg_now"] == 1.8 and rows[0]["built_at_mass_kg_2026_12_30"] == 1.40
    assert B.BUILD_MASS_2026_12_30 == {1: 0.30, 2: 0.60, 3: 1.00, 4: 1.40, 5: 1.80}


def test_outputs_are_never_the_shared_files():
    for argv in ([], ["--dry-run"], ["--tag", "pod", "--ns", "4", "5"], ["--dry-run", "--ns", "5"]):
        pl = B.plan(_args(*argv))
        paths = B.output_paths(pl)
        assert len(paths) == 3 and not any(B.is_protected(p) for p in paths), paths
        B.check_outputs(pl)                                 # does not exit
    for shared in (S.SPEED_FILE.format(n=4), S.LIMITS_FILE.format(n=5), S.POOL_FILE, S.CFG[4], S.SETS["checks"].format(n=4),
                   f"{S.RES}/openloop.json", "experiments/test_sets/new.json"):
        assert B.is_protected(shared), shared
        with pytest.raises(SystemExit):
            B.check_outputs(B.plan(_args("--out", shared)))
    assert not B.is_protected(B.DEFAULT_OUT) and not B.is_protected(f"{S.RUN}/speed_n4.json")


def test_plan_full_and_dry():
    full = B.plan(_args())
    assert full["ns"] == [4, 5] and full["runs"] == 10 and not full["dry_run"]
    assert full["out_json"] == "experiments/stage3-scaling/box-design/results/openloop.json"
    assert full["out_md"] == "experiments/stage3-scaling/box-design/results/openloop.md"
    assert full["cache_dir"] == "runs/stage3-scaling/box-design/built-at-mass"
    dry = B.plan(_args("--dry-run", "--runs", "10", "--tag", "pod"))
    assert dry["ns"] == [4] and dry["runs"] == 2 and dry["tag"] == "pod-dry"
    assert dry["out_json"] == "runs/stage3-scaling/box-design/pod-dry/openloop.json" and dry["out_md"].startswith(dry["cache_dir"])
    assert B.plan(_args("--dry-run", "--ns", "5"))["ns"] == [5]
    assert _args("--workers", "14").workers == 14           # no cap in the script itself
    a = B.run_file("c", 4, 1.2, "hold_a", 3, 50)
    assert a == "c/n4_m1.200_built1.200_hold_a_s3_t50.json" and a != B.run_file("c", 4, 1.8, "hold_a", 3, 50)
    assert a != "c/n4_m1.200_hold_a_s3_t50.json"            # the name of a record made before the build-at-mass change


# ── the simulator is built at the run's mass (two short runs at N = 2) ─────────

def _sim_ready():
    try:
        import mujoco  # noqa: F401
        import onnxruntime  # noqa: F401
    except Exception:                                                          # noqa: BLE001
        return False
    return os.path.isdir(os.path.join(ROOT, "data", "policies", "velstand_v8"))


@pytest.fixture
def worker():
    """A clean worker state before and after (S._W is module state shared with scaling_setup)."""
    def close():
        if S._W.get("env") is not None:
            S._W["env"].close()
        S._W.clear()
    close()
    yield
    close()


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
def test_at_the_config_mass_the_record_is_scaling_setups(worker):
    """Built at the config mass, a run is exactly S._speed_job's (the run is reused, only the build differs)."""
    n, steps = 2, 5
    mass = B.design_masses(n)["design1"]
    job = (mass, "hold_a", 1, steps)
    S._speed_init(n, steps, "clean")
    ref = S._speed_job(job)
    S._W["env"].close()
    B._init(n, steps, mass)
    r = B._job(job)
    assert {k: r[k] for k in ref} == ref and len(ref["travel_by_step"]) == steps
    assert r["built_at_mass_kg"] == mass and r["built_env"] is True
    assert r["box_invweight0"] == pytest.approx(1 / mass, abs=1e-6)
    assert B._job(job)["built_env"] is False                 # the same mass again reuses the simulator


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
def test_another_mass_rebuilds_and_a_mixed_build_is_refused(worker):
    n, steps = 2, 5
    B._init(n, steps, 0.6)
    B._job((0.6, "all", 0, steps))
    first = S._W["env"]
    r = B._job((0.9, "all", 0, steps))                       # another mass: a new simulator, built at 0.9 kg
    assert S._W["env"] is not first and r["built_env"] is True and r["built_at_mass_kg"] == 0.9
    assert r["box_invweight0"] == pytest.approx(1 / 0.9, abs=1e-6)
    B.check_built_at(S._W["env"], 0.9)
    S._W["env"].sim.set_box_mass(0.6)                        # the mixed setup: built at 0.9 kg, mass set to 0.6 kg
    assert B.box_weights(S._W["env"])[0] == 0.6
    with pytest.raises(RuntimeError):
        B.check_built_at(S._W["env"], 0.6)
