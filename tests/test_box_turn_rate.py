"""Box turn rate (scripts/rl/box_turn_rate.py): the start picker, the rate and peak-rate calculation, the step-limit
formula with its zero-rate case, the inertia formula, and that nothing is written into the shared Stage 3 files.
No simulation, except one test that the worker simulator is built at the run's mass."""
from __future__ import annotations

import math
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

import box_design as B  # noqa: E402
import box_turn_rate as T  # noqa: E402
import scaling_setup as S  # noqa: E402
from copush.angles import turn_needed_deg  # noqa: E402

TARGET = {"x": 1.0, "y": 0.0, "yaw": 90}


def _start(i, turn):
    """A start at the origin whose turn needed is `turn` degrees (clockwise positive): the pushing face points along
    yaw - 90, and the target is straight along +x."""
    return {"id": i, "x": 0.0, "y": 0.0, "yaw": 90.0 + turn}


def test_start_picker_takes_the_first_ids_above_45_degrees():
    turns = {0: 10, 1: 46, 2: 45, 3: -60, 4: 80, 5: 44.9, 6: 45.1, 7: 50, 8: 60, 9: 70, 10: 55, 11: 47, 12: 89, 13: 48, 14: 66,
             15: 30, 16: 75, 17: 52}
    starts = [_start(i, t) for i, t in turns.items()]
    for s in starts:
        assert turn_needed_deg(s, TARGET) == pytest.approx(turns[s["id"]])
    want = [1, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17]           # above +45 only: not 45 itself, not -60
    assert [s["id"] for s in T.pick_starts(starts, TARGET, 10)] == want[:10]
    assert [s["id"] for s in T.pick_starts(list(reversed(starts)), TARGET, 10)] == want[:10], "by id, not by file order"
    assert [s["id"] for s in T.pick_starts(starts, TARGET, 100)] == want, "fewer than asked: what exists"
    assert T.pick_starts([_start(0, 10), _start(1, -80)], TARGET, 10) == []


def test_rates_on_a_made_up_rotation_series():
    # 10 steps (2 s): 1 degree per step for 5 steps, then 3 per step for 5 steps: 20 degrees in 2 s
    rot = [1, 2, 3, 4, 5, 8, 11, 14, 17, 20]
    r = T.rates(rot)
    assert r["steps"] == 10 and r["duration_s"] == pytest.approx(2.0) and r["rotation_toward_deg"] == 20
    assert r["mean_rate_deg_s"] == pytest.approx(10.0)
    assert r["peak_rate_deg_s"] == pytest.approx(15.0), "the best 1 s window is the last 5 steps: 15 degrees"
    # the first window counts from the start (rotation 0 before the first step)
    assert T.rates([4, 8, 12, 16, 20, 20, 20])["peak_rate_deg_s"] == pytest.approx(20.0)
    # rotating away: a negative mean rate; the peak is the best 1 s window, here still a rotation away (0 to -1)
    away = T.rates([-1, -2, -3, -2, -1, -2, -4, -6])
    assert away["mean_rate_deg_s"] == pytest.approx(-6 / 1.6) and away["peak_rate_deg_s"] == pytest.approx(-1.0)
    assert T.rates([-1, -2, -3, -2, -1, 0, 1, 2])["peak_rate_deg_s"] == pytest.approx(5.0), "from -3 to +2 in 1 s"
    # a run that ended early: the rate is over the time it ran; under one window there is no peak
    short = T.rates([2, 4, 6])
    assert short["duration_s"] == pytest.approx(0.6) and short["mean_rate_deg_s"] == pytest.approx(10.0) and short["peak_rate_deg_s"] is None
    assert T.rates([])["mean_rate_deg_s"] is None


def test_first_step_below_15_degrees():
    assert T.first_below([50, 40, 20, 14.9, 30]) == 4
    assert T.first_below([50, -40, -14, 10]) == 3, "by size"
    assert T.first_below([50, 40, 15.0]) is None and T.first_below([]) is None


def test_limit_formula():
    # 0.6 m at 6 mm per step = 100 steps; 60 degrees at 2 deg/s = 0.4 deg per step = 150 steps; 1.3 x 250 = 325
    r = T.limit_with_turn(0.6, 0.006, 60.0, 2.0)
    assert r["limit_with_turn"] == 325 and r["turning_steps"] == pytest.approx(150.0) and r["rate_deg_step"] == pytest.approx(0.4)
    assert T.limit_with_turn(0.6723, 0.00764, 64.3, 2.05)["limit_with_turn"] == math.ceil(1.3 * (0.6723 / 0.00764 + 64.3 / (2.05 * 0.2)))
    # the straight part alone is box_design's rule
    assert B.step_limit(0.006, 0.6) == 130 and S.MARGIN_N == 1.3
    assert T.limit_with_turn(0.6, 0.006, 60.0, 1e9)["limit_with_turn"] == 131, "a very fast turn adds almost nothing"


@pytest.mark.parametrize("rate", [0.0, -0.5])
def test_limit_formula_has_no_finite_limit_when_the_box_does_not_rotate_toward(rate):
    r = T.limit_with_turn(0.6, 0.006, 60.0, rate)
    assert r["limit_with_turn"] is None and r["turning_steps"] is None and r["note"] == T.NO_LIMIT
    assert "no finite limit" in T.NO_LIMIT
    assert T.limit_with_turn(0.6, 0.006, 60.0, None)["limit_with_turn"] is None
    assert T.limit_with_turn(0.6, None, 60.0, 2.0)["limit_with_turn"] is None


def test_inertia_formula_for_a_uniform_box():
    assert T.inertia_uniform_box(0.60, 0.28, 0.10) == pytest.approx(0.60 * (0.28 ** 2 + 0.10 ** 2) / 12)
    assert T.inertia_uniform_box(12.0, 1.0, 0.0) == pytest.approx(1.0)
    # the lengths come from the N configs: 0.28 m at N = 2, 0.20 m more per extra duck
    assert T.box_length_width(2) == pytest.approx((0.28, 0.10)) and T.box_length_width(4) == pytest.approx((0.68, 0.10))
    i2 = T.inertia_uniform_box(B.design_masses(2)["design1"], *T.box_length_width(2))
    i4 = T.inertia_uniform_box(B.design_masses(4)["design1"], *T.box_length_width(4))
    assert i4 / i2 == pytest.approx(3 * (0.68 ** 2 + 0.01) / (0.28 ** 2 + 0.01))


def test_cell_statistics():
    q = T.mean_sd_ci([1.0, 2.0, 3.0, 4.0])
    sd = math.sqrt(5 / 3)
    assert q["mean"] == pytest.approx(2.5) and q["sd"] == pytest.approx(sd)
    assert q["hi"] - q["mean"] == pytest.approx(3.182 * sd / 2) and q["mean"] - q["lo"] == pytest.approx(3.182 * sd / 2)
    assert T.T95[9] == 2.262, "10 runs: 9 degrees of freedom"
    assert T.mean_sd_ci([2.0])["lo"] is None and T.mean_sd_ci([])["mean"] is None
    assert T.median([3, 1, 2]) == 2 and T.median([4, 1, 2, 3]) == 2.5 and T.median([]) is None
    run = lambda rate, ended="ran_all_steps", fell=(): {"mean_rate_deg_s": rate, "peak_rate_deg_s": 2 * abs(rate),      # noqa: E731
                                                       "rotation_toward_deg": rate * 10, "below_15_deg_step": 30 if rate > 2 else None,
                                                       "ended": ended, "fell_ducks": list(fell), "duration_s": 10.0}
    c = T.cell_stats([run(1.0), run(3.0), run(-1.0, "fall", ["duck_b"]), run(0.0)])
    assert c["runs"] == 4 and c["rate_deg_s"]["mean"] == pytest.approx(0.75) and c["rate_deg_s_median"] == pytest.approx(0.5)
    assert c["runs_rotating_toward"] == 2 and c["runs_below_15_deg"] == 1 and c["ended_early"] == 1 and c["falls"] == 1
    assert c["ended"] == {"fall": 1, "ran_all_steps": 3} and c["peak_rate_deg_s_mean"] == pytest.approx(2.5)


def test_open_loop_speed_is_read_per_n_and_design():
    doc = S.read_json(T.OPENLOOP)
    assert doc is not None, "box_design.py's pod measurement is in the repo"
    for n in (2, 3, 4, 5):
        for design, mass in B.design_masses(n).items():
            v = T.openloop_speed(doc, n, design, mass)
            assert v is not None and 0.001 < v < 0.02
    assert T.openloop_speed({"summary": []}, 4, "design1", 1.8) is None and T.openloop_speed(None, 4, "design1", 1.8) is None
    with pytest.raises(SystemExit):
        T.openloop_speed(doc, 4, "design1", 1.23)


def _args(*argv):
    return T.parser().parse_args(list(argv))


def test_plan_paths_and_the_guard():
    d = _args()
    assert d.runs == 10 and d.seconds == 10.0 and d.steers == ["cart", "toward"] and d.ns is None
    pl = T.plan(d)
    assert pl["ns"] == [2, 3, 4, 5] and pl["runs"] == 10 and pl["steers"] == ["cart", "toward"]
    assert pl["out_json"] == "experiments/stage3-scaling/box-design/results/turn_rate.json" and pl["out_md"].endswith("turn_rate.md")
    assert T.plan(_args("--tag", "pod"))["cache_dir"] == "runs/stage3-scaling/box-design/turnrate-pod"
    assert not any(B.is_protected(p) for p in B.output_paths(pl))
    dry = T.plan(_args("--dry-run", "--runs", "10", "--tag", "pod", "--out", "experiments/stage3-scaling/results/x.json"))
    assert dry["ns"] == [2, 4] and dry["runs"] == 2 and dry["tag"] == "pod-dry"
    assert dry["out_json"] == "runs/stage3-scaling/box-design/turnrate-pod-dry/turn_rate.json", "a dry run writes into its run folder"
    assert T.plan(_args("--dry-run", "--ns", "5", "3"))["ns"] == [3, 5] and T.plan(_args("--steers", "toward"))["steers"] == ["toward"]
    for bad in ("experiments/stage3-scaling/results/turn_rate.json", "experiments/test_sets/t.json", "experiments/stage3-scaling/configs/t.json"):
        with pytest.raises(SystemExit):
            B.check_outputs(T.plan(_args("--out", bad)))
    for bad in ("../x", "a/b", ""):
        with pytest.raises(SystemExit):
            T.plan(_args("--tag", bad))
    a = T.run_file("c", 4, 1.2, "cart", 11, 50)
    assert a == "c/n4_m1.200_cart_id11_t50.json"
    assert len({a, T.run_file("c", 4, 1.8, "cart", 11, 50), T.run_file("c", 4, 1.2, "toward", 11, 50), T.run_file("c", 4, 1.2, "cart", 19, 50),
                T.run_file("c", 4, 1.2, "cart", 11, 25)}) == 5


def test_a_worker_simulator_is_built_at_the_runs_mass():
    """Design 2's mass must be the mass the simulator is built at, not a mass set at reset on the config's simulator:
    MuJoCo's compile-time weights (body_invweight0) follow the build mass only (speed_mismatch_cause.md)."""
    import numpy as np
    from copush.env import CoPushEnv
    import scaling_setup as S
    T._init(4, 2, 1.20)
    start = S.read_json(S.SETS["checks"].format(n=4))["starts"][0]
    r = T._job((1.20, "toward", start))
    env = T._W["env"]
    assert r["built_at_mass"] == 1.20 and r["env_box_mass"] == pytest.approx(1.20)
    ref = CoPushEnv(S.n_cfg(4, mass=1.20, noise=S.CLEAN_NOISE, max_steps=2), split="eval")
    cfg = CoPushEnv(S.n_cfg(4, mass=1.80, noise=S.CLEAN_NOISE, max_steps=2), split="eval")   # another mass (Design 1's)
    b = env.sim.box_body
    assert np.allclose(env.sim.m.body_invweight0[b], ref.sim.m.body_invweight0[b])
    assert not np.allclose(env.sim.m.body_invweight0[b], cfg.sim.m.body_invweight0[b])
    with pytest.raises(RuntimeError):
        T._job((1.80, "toward", start))
    for e in (env, ref, cfg):                                                 # a simulator is about 1 GB: give it back
        e.close()
    T._W.clear()
