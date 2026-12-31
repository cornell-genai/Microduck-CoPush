"""The per-step push log (copush.pushlog, env.push_log): off by default, changes no episode, and its records say which duck
is on the outer end of a turn. The geometry tests need nothing; the simulator tests need the RL overlay and the policies."""
from __future__ import annotations

import copy
import math
import os
import sys

import pytest

from copush import pushlog as PL


def _state(box_yaw_deg, a=(0.0, 0.1), b=(0.0, -0.1), box=(0.1, 0.0), goal=(1.0, 0.0), t=0.0):
    return {"t": t, "box": {"position": box, "yaw": math.radians(box_yaw_deg)}, "goal": {"position": goal, "yaw": math.radians(90)},
            "duck_a": {"position": a, "policy": "shoepush"}, "duck_b": {"position": b, "policy": "shoepush"},
            "box_to_target": math.dist(box, goal), "overlap": 0.0}


def _acc(fa=1.0, fb=1.0):
    return {d: {"force": f, "along": f, "across": 0.0, "push": f, "torque": 0.0, "contact_s": 0.2} for d, f in (("duck_a", fa), ("duck_b", fb))}


CMDS = {"duck_a": (0.2, 0.0, 0.0), "duck_b": (0.2, 0.0, 0.0)}


def test_start_turn_is_positive_for_a_clockwise_turn():
    tg = {"x": 0.95, "y": -0.30}                                    # ahead and to the right, as on the heavy sets
    assert PL.start_turn_deg({"x": 0.35, "y": 0.0, "yaw": 90.0}, tg) == pytest.approx(math.degrees(math.atan2(0.30, 0.60)))
    assert PL.start_turn_deg({"x": 0.35, "y": 0.0, "yaw": 135.0}, tg) == pytest.approx(45 + math.degrees(math.atan2(0.30, 0.60)))
    assert PL.start_turn_deg({"x": 0.35, "y": 0.0, "yaw": 45.0}, tg) < 0             # pointing right of the target: counter-clockwise
    assert PL.start_turn_deg({"x": 0.35, "y": 0.0, "yaw": 270.0}, tg) == pytest.approx(PL.start_turn_deg({"x": 0.35, "y": 0.0, "yaw": 90.0}, tg))


def test_duck_a_is_on_the_left_and_is_the_outer_duck_in_a_clockwise_turn():
    st0, st = _state(90.0), _state(87.0, t=0.2)                     # the box turned 3 degrees clockwise in 0.2 s = 15 deg/s
    r = PL.step_record(st0, st, ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)
    assert r["turn"] == "cw" and r["yaw_rate_dps"] == pytest.approx(-15.0)
    assert r["ducks"]["duck_a"]["pos"] == pytest.approx(0.1) and r["ducks"]["duck_b"]["pos"] == pytest.approx(-0.1)
    assert r["ducks"]["duck_a"]["pos_outer"] > 0 > r["ducks"]["duck_b"]["pos_outer"]
    r = PL.step_record(st0, _state(93.0, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)
    assert r["turn"] == "ccw" and r["ducks"]["duck_b"]["pos_outer"] > 0 > r["ducks"]["duck_a"]["pos_outer"]
    r = PL.step_record(st0, _state(90.5, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)      # 2.5 deg/s: not a turn
    assert r["turn"] is None and r["ducks"]["duck_a"]["pos_outer"] is None


def test_the_left_side_follows_the_pushing_direction_not_the_box_yaw():
    """A box yaw of 270 is the same box as 90: duck A is still on the left of the push."""
    r = PL.step_record(_state(270.0), _state(267.0, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)
    assert r["ducks"]["duck_a"]["pos"] == pytest.approx(0.1) and r["ducks"]["duck_a"]["pos_outer"] > 0


def test_yaw_error_is_folded_and_aim_points_at_the_target():
    r = PL.step_record(_state(100.0), _state(100.0, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)
    assert r["yaw_error_deg"] == pytest.approx(10.0) and r["aim_deg"] == pytest.approx(-10.0)     # 10 degrees clockwise points it at the target
    r = PL.step_record(_state(280.0), _state(280.0, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(), CMDS)
    assert r["yaw_error_deg"] == pytest.approx(10.0)


def test_outer_share_adds_up_over_the_turning_steps_only():
    cw = PL.step_record(_state(90.0), _state(87.0, t=0.2), ("duck_a", "duck_b"), 1, 0.2, _acc(3.0, 1.0), CMDS)       # A outer, 3 N
    ccw = PL.step_record(_state(87.0), _state(90.0, t=0.4), ("duck_a", "duck_b"), 2, 0.2, _acc(3.0, 1.0), CMDS)      # B outer, 1 N
    flat = PL.step_record(_state(90.0), _state(90.0, t=0.6), ("duck_a", "duck_b"), 3, 0.2, _acc(0.0, 9.0), CMDS)     # no turn: ignored
    oi = PL.outer_inner([cw, ccw, flat])
    assert oi["steps"] == 2 and oi["outer"] == pytest.approx(0.8) and oi["inner"] == pytest.approx(0.8) and oi["outer_share"] == pytest.approx(0.5)
    assert PL.outer_inner([cw])["outer_share"] == pytest.approx(0.75)
    assert PL.outer_inner([flat]) is None and PL.by_position([flat]) is None
    bp = PL.by_position([cw, cw])
    assert bp["order"] == ["duck_a", "duck_b"] and bp["share"] == pytest.approx([0.75, 0.25])


# ── with the simulator ───────────────────────────────────────────────────────

def _sim_ready() -> bool:
    try:
        import gymnasium  # noqa: F401
        import mujoco  # noqa: F401
        from copush.config import load_config, policy_path
    except Exception:
        return False
    return all(os.path.exists(policy_path(load_config(), n)) for n in ("velstand", "shoepush"))


def test_the_default_config_has_the_log_off():
    from copush.config import load_config
    assert load_config()["env"]["push_log"] is False


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
def test_log_on_gives_the_same_episode_and_one_record_per_step():
    import numpy as np
    from copush.config import load_config
    from copush.env import CoPushEnv, cmd_to_action
    cfg = load_config()
    cfg["env"]["stand_still"]["enabled"] = True
    on = copy.deepcopy(cfg)
    on["env"]["push_log"] = True
    acts = [cmd_to_action(0.25, -0.6, 0.10, -0.6)] * 6 + [cmd_to_action(0.0, 0.0, 0.25, 0.4)] * 3 + [cmd_to_action(0.2, 0.3, 0.2, 0.3)] * 3
    runs = []
    for c in (cfg, on):
        env = CoPushEnv(c, split="eval")
        obs, _ = env.reset(seed=10001, options={"box": {"x": 0.33, "y": 0.02, "yaw": 110.0}})
        rows = [obs]
        for a in acts:
            obs, r, te, tr, info = env.step(a)
            rows.append(np.append(obs, [r, info["overlap"], info["box_to_target"], *info["contact_force"].values(), *info["push_force"].values()]))
        runs.append((rows, env))
    (off_rows, env_off), (on_rows, env_on) = runs
    assert all(np.array_equal(x, y) for x, y in zip(off_rows, on_rows))          # bit for bit
    assert env_off.push_log == [] and "force_along" not in env_off.state["contact"]["duck_a"]
    log = env_on.push_log
    assert [r["step"] for r in log] == list(range(1, len(acts) + 1))
    for r in log:
        for d in ("duck_a", "duck_b"):
            v = r["ducks"][d]
            assert v["push"] >= v["along"] - 1e-4                                 # push is along with the negatives clipped
            assert math.hypot(v["along"], v["across"]) <= v["force"] + 1e-4       # the two parts never exceed the force's size
            assert abs(v["pos"]) < 0.25
    assert log[0]["ducks"]["duck_a"]["pos"] > 0 > log[0]["ducks"]["duck_b"]["pos"]          # duck A starts on the left
    assert sum(r["ducks"]["duck_a"]["force"] + r["ducks"]["duck_b"]["force"] for r in log) > 0
    obs, _ = env_on.reset(seed=10002, options={"box": {"x": 0.33, "y": 0.02, "yaw": 110.0}})
    assert env_on.push_log == []                                                  # emptied at every reset


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
def test_heavy_box_evaluation_carries_the_log_only_when_asked():
    pytest.importorskip("stable_baselines3")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "rl"))
    import run_h3_overlap as R
    from copush.experiments import repo_path
    policy = "runs/d2-heavybox-h3/s1/best.zip"
    if not os.path.exists(repo_path(policy)):
        pytest.skip("h3 seed 1 is not on this machine (scripts/get_policies.sh)")
    R._init(R.CONFIG)
    off = R._episode((policy, "heavy_clean", "both", 0))
    R._init(R.CONFIG, push_log=True)
    on = R._episode((policy, "heavy_clean", "both", 0))
    R._W.clear()
    assert "push_log" not in off and len(on["push_log"]) == on["steps"]
    assert {k: v for k, v in on.items() if k != "push_log"} == off
