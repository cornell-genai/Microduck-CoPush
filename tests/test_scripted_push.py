"""The scripted push baseline (copush.scripted_push): one command for every duck, full forward speed, a turn command
in proportion to the turn needed now, in two variants (steer "cart", the default: the ducks turn opposite to the
rotation the box needs; steer "toward": the same way), and both signs checked against the simulator."""
from __future__ import annotations

import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from copush.angles import turn_needed_deg
from copush.config import load_config
from copush.env import VX_MAX, VYAW_MAX, action_to_cmd, baseline
from copush.scripted_push import (DEFAULT_STEER, FORWARD_ACTION, GAIN_DEG, PARAMS, STEER_SIGN, ScriptedPush, action_for, params,
                                  turn_action, turn_needed_now)
from copush.state import wrap_angle

BOX = {"x": 0.35, "y": 0.0, "yaw": 90.0}          # long axis along y, pushing face toward +x
# the sign of the turn action for a CLOCKWISE turn needed (a negative turn action turns a duck clockwise)
SIGN = {"cart": 1.0, "toward": -1.0}
NAME = {"cart": "scripted_push", "toward": "scripted_push_toward"}


def _state(box, target):
    """The part of an env state the controller reads (yaw in radians there, degrees in the set files)."""
    return {"box": {"position": (box["x"], box["y"]), "yaw": math.radians(box["yaw"])},
            "goal": {"position": (target["x"], target["y"]), "yaw": math.radians(target.get("yaw", 90.0))}}


def _fake_env(n, box, target):
    return SimpleNamespace(n_ducks=n, state=_state(box, target))


def test_parameters_are_the_fixed_ones_and_cart_is_the_default():
    assert GAIN_DEG == 30.0 and FORWARD_ACTION == 1.0 and DEFAULT_STEER == "cart" and STEER_SIGN == SIGN
    assert PARAMS == params("cart") and PARAMS["steer"] == "cart"
    for steer in ("cart", "toward"):
        p = params(steer)
        assert p["gain_deg"] == 30.0 and p["forward_action"] == 1.0 and p["steer"] == steer
        assert p["turn_action_sign_for_a_clockwise_turn_needed"] == SIGN[steer]
    assert turn_action(20.0) == turn_action(20.0, "cart") and (action_for(20.0, 3) == action_for(20.0, 3, "cart")).all()
    for bad in ("", "away", None):
        with pytest.raises(ValueError):
            turn_action(10.0, bad)
        with pytest.raises(ValueError):
            ScriptedPush(SimpleNamespace(n_ducks=2), steer=bad)


@pytest.mark.parametrize("steer", ["cart", "toward"])
def test_turn_command_is_proportional_and_saturates_at_30_degrees(steer):
    s = SIGN[steer]
    assert turn_action(0.0, steer) == 0.0
    assert turn_action(15.0, steer) == pytest.approx(0.5 * s) and turn_action(-15.0, steer) == pytest.approx(-0.5 * s)
    assert turn_action(7.5, steer) == pytest.approx(0.25 * s)
    for e in (30.0, 30.01, 45.0, 89.0):
        assert turn_action(e, steer) == s and turn_action(-e, steer) == -s
    # in the env's units: half the turn limit at 15 degrees, the limit from 30 degrees. A clockwise turn needed gives
    # a counter-clockwise (positive) yaw rate with cart and a clockwise (negative) one with toward
    assert action_to_cmd(action_for(15.0, 1, steer))["A"] == pytest.approx((VX_MAX, 0.0, 0.5 * s * VYAW_MAX))
    assert action_to_cmd(action_for(30.0, 1, steer))["A"] == pytest.approx((VX_MAX, 0.0, s * VYAW_MAX))
    assert action_to_cmd(action_for(-200.0, 1, steer))["A"] == pytest.approx((VX_MAX, 0.0, -s * VYAW_MAX))
    assert action_to_cmd(action_for(0.0, 1, steer))["A"] == pytest.approx((VX_MAX, 0.0, 0.0))


def test_the_two_variants_are_mirror_images():
    for e in (-75.0, -30.0, -12.0, 0.0, 3.0, 15.0, 44.0):
        assert turn_action(e, "cart") == -turn_action(e, "toward")
        assert turn_action(e, "cart") * e >= 0 and turn_action(e, "toward") * e <= 0


@pytest.mark.parametrize("steer", ["cart", "toward"])
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_every_duck_gets_the_same_command_at_full_forward_speed(n, steer):
    for e in (-60.0, -15.0, 0.0, 10.0, 30.0, 75.0):
        a = action_for(e, n, steer)
        assert a.shape == (2 * n,) and a.dtype == np.float32
        pairs = a.reshape(n, 2)
        assert (pairs == pairs[0]).all(), "one command for every duck"
        assert (pairs[:, 0] == 1.0).all(), "full forward speed"
        cmd = action_to_cmd(a)
        assert len(cmd) == n and all(c[0] == pytest.approx(VX_MAX) for c in cmd.values())
        assert len({c[2] for c in cmd.values()}) == 1


@pytest.mark.parametrize("steer", ["cart", "toward"])
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_controller_reads_the_turn_needed_now_from_the_state(n, steer):
    s = SIGN[steer]
    # the pushing face points along +x. A target ahead and to the right (-y) needs a clockwise turn, by geometry 45
    # degrees; ahead and to the left needs 45 degrees counter-clockwise; straight ahead needs none
    right, left, ahead = {"x": 1.35, "y": -1.0}, {"x": 1.35, "y": 1.0}, {"x": 1.35, "y": 0.0}
    assert turn_needed_deg(BOX, right) == pytest.approx(45.0) and turn_needed_deg(BOX, left) == pytest.approx(-45.0)
    for target, want_turn in ((right, s), (left, -s), (ahead, 0.0)):
        env = _fake_env(n, BOX, target)
        assert turn_needed_now(env.state) == pytest.approx(turn_needed_deg(BOX, target))
        act = baseline(NAME[steer], env)
        assert isinstance(act, ScriptedPush) and act.steer == steer
        a = act(None)
        assert a.shape == (2 * n,) and a.reshape(n, 2) == pytest.approx(np.array([[1.0, want_turn]] * n))
    # 15 degrees clockwise: half the limit; the box turned by 180 degrees is the same box
    t15 = {"x": BOX["x"] + math.cos(math.radians(-15.0)), "y": BOX["y"] + math.sin(math.radians(-15.0))}
    for yaw in (90.0, 270.0, -90.0):
        a = ScriptedPush(_fake_env(n, dict(BOX, yaw=yaw), t15), steer=steer)(None)
        assert a.reshape(n, 2) == pytest.approx(np.array([[1.0, 0.5 * s]] * n), abs=1e-6)


def test_no_memory_the_command_follows_the_state():
    env = _fake_env(3, BOX, {"x": 1.35, "y": -1.0})
    act = ScriptedPush(env)
    assert act.steer == "cart" and act(None)[1] == 1.0
    env.state = _state(BOX, {"x": 1.35, "y": 0.0})
    assert act(None)[1] == 0.0
    env.state = _state(dict(BOX, yaw=100.0), {"x": 1.35, "y": 0.0})       # the box is 10 degrees counter-clockwise of the bearing
    assert act(None)[1] == pytest.approx(10.0 / 30.0, abs=1e-6)


def test_other_baselines_are_unchanged():
    env = SimpleNamespace(n_ducks=3)
    assert baseline("push_forward", env)(None) == pytest.approx(np.array([0.2 / 0.15 - 1, 0.0] * 3))
    assert (baseline("zero", env)(None) == 0).all()
    with pytest.raises(ValueError):
        baseline("push_steer", env)
    with pytest.raises(KeyError):
        baseline("no_such_baseline", env)


def _sim_ready():
    try:
        import mujoco  # noqa: F401
        import gymnasium  # noqa: F401
        from copush.config import policy_path
        return all(os.path.exists(policy_path(load_config(), k)) for k in ("velstand", "shoepush"))
    except Exception:                                                                             # noqa: BLE001
        return False


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
@pytest.mark.parametrize("steer", ["cart", "toward"])
@pytest.mark.parametrize("target_y,box_clockwise", [(-0.6, True), (0.6, False)])
def test_ducks_turn_the_commanded_way_in_the_simulator(target_y, box_clockwise, steer):
    """Two ducks docked behind the box, the target 45 degrees to the right (clockwise turn needed) or to the left.
    With steer "toward" the ducks are told to turn the way the box has to turn, with "cart" the opposite way. The turn
    action must be negative for a clockwise duck turn, and the ducks' headings (yaw about +z, so clockwise is a
    decreasing yaw) must move that way within 8 env steps (1.6 s). This is the sign convention, measured."""
    clockwise = box_clockwise if steer == "toward" else not box_clockwise       # which way the DUCKS are told to turn
    from copush.env import CoPushEnv
    cfg = load_config(overrides={"env": {"n_ducks": 2, "layout": "overnight", "stand_still": {"enabled": True, "vx_threshold": 0.02}},
                                 "layouts": {"overnight": {"start_mode": "in_contact", "target": {"x": 0.95, "y": target_y, "yaw": 90}}}})
    env = CoPushEnv(cfg, split="eval")
    act = baseline(NAME[steer], env)
    obs, _ = env.reset(seed=10000, options={"box": BOX})
    tn = turn_needed_now(env.state)
    assert tn == pytest.approx(45.0 if box_clockwise else -45.0, abs=1.0)
    yaw0 = {d: env.state[d]["yaw"] for d in env.ducks}
    for _ in range(8):
        a = act(obs)
        assert a.reshape(2, 2) == pytest.approx(np.array([[1.0, -1.0 if clockwise else 1.0]] * 2))
        obs, _, te, tr, _ = env.step(a)
        assert not (te or tr)
    change = [math.degrees(wrap_angle(env.state[d]["yaw"] - yaw0[d])) for d in env.ducks]
    mean = sum(change) / len(change)
    env.close()
    if clockwise:
        assert mean < -5.0, f"clockwise command, but the ducks' headings changed by {change} degrees"
    else:
        assert mean > 5.0, f"counter-clockwise command, but the ducks' headings changed by {change} degrees"
