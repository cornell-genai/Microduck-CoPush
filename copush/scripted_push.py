"""scripted_push: a fixed, non-learned push controller for any number of ducks (a baseline, nothing is trained).

Every duck gets the same command every env step:

    forward speed = full: action +1, which is VX_MAX (0.30 m/s)
    error         = copush.angles.turn_needed_deg(box pose now, target), in degrees, POSITIVE = CLOCKWISE
    turn action   = sign * clip(error / GAIN_DEG, -1, 1), a yaw rate of sign * VYAW_MAX * clip(error / 30, -1, 1)

A positive turn action is a counter-clockwise yaw rate (copush.state: vyaw counter-clockwise; copush.env.action_to_cmd:
vyaw = VYAW_MAX x action), so a negative turn action turns a duck clockwise. `steer` picks the sign:

    steer="cart" (the default and the primary variant), sign +1: the ducks turn OPPOSITE to the rotation the box
        needs, like steering a cart pushed from behind. A clockwise turn needed gives a positive (counter-clockwise)
        turn action.
    steer="toward" (the variant), sign -1: the ducks turn the same way the box has to turn.

Cart is primary because it is the negative-feedback sign for the box's angle error: in the sign check
(scripts/rl/scripted_sign_check.py, experiments/stage3-scaling/scripted-baseline/results/sign_check.md) it is the sign
under which the box rotates toward the needed direction in the first seconds. It was chosen from that mechanics check,
before any full evaluation and without looking at a success rate.

The command saturates at the turn limit (1.5 rad/s) from 30 degrees of error. No stopping, no stand-still, no per-duck
differences, no memory. GAIN_DEG is fixed and is not a tuning knob. tests/test_scripted_push.py checks both signs
against the simulator. Use it through copush.env.baseline("scripted_push", env) (cart) or
baseline("scripted_push_toward", env).
"""
from __future__ import annotations

import math

import numpy as np

from copush.angles import turn_needed_deg

GAIN_DEG = 30.0            # degrees of turn needed at which the turn command reaches the limit
FORWARD_ACTION = 1.0       # full forward speed (copush.env.VX_MAX)
STEER_SIGN = {"cart": 1.0, "toward": -1.0}     # the turn action's sign for a clockwise (positive) turn needed
DEFAULT_STEER = "cart"


def _sign(steer: str) -> float:
    if steer not in STEER_SIGN:
        raise ValueError(f"steer must be one of {sorted(STEER_SIGN)}, got {steer!r}")
    return STEER_SIGN[steer]


def params(steer: str = DEFAULT_STEER) -> dict:
    """The controller's parameters for a variant, as recorded with results."""
    s = _sign(steer)
    return {"steer": steer, "forward_action": FORWARD_ACTION, "gain_deg": GAIN_DEG,
            "turn_action": ("+" if s > 0 else "-") + "clip(turn_needed_deg / gain_deg, -1, 1)",
            "error": "copush.angles.turn_needed_deg(box pose now, target), positive = clockwise",
            "turn_action_sign_for_a_clockwise_turn_needed": int(s),
            "ducks_turn": "opposite to the rotation the box needs" if s > 0 else "the same way the box has to turn",
            "action_convention": "a negative turn action is a clockwise yaw rate"}


PARAMS = params()          # the primary variant (cart)


def turn_action(error_deg: float, steer: str = DEFAULT_STEER) -> float:
    """The turn action in [-1, 1] for a turn needed of error_deg (positive = clockwise). A negative action turns a
    duck clockwise: cart gives a positive action for a clockwise turn needed, toward a negative one."""
    return _sign(steer) * max(-1.0, min(1.0, float(error_deg) / GAIN_DEG))


def action_for(error_deg: float, n: int, steer: str = DEFAULT_STEER) -> np.ndarray:
    """The action vector for n ducks: (forward, turn) repeated n times, the same pair for every duck."""
    return np.array([FORWARD_ACTION, turn_action(error_deg, steer)] * int(n), dtype=np.float32)


def turn_needed_now(state: dict) -> float:
    """Turn needed (degrees, clockwise positive) of the box's pose in an env state, by copush.angles.turn_needed_deg."""
    bx, by = state["box"]["position"]
    gx, gy = state["goal"]["position"]
    return turn_needed_deg({"x": bx, "y": by, "yaw": math.degrees(state["box"]["yaw"])}, {"x": gx, "y": gy})


class ScriptedPush:
    """obs -> action for a CoPushEnv with any number of ducks; reads the box and the target from env.state."""

    def __init__(self, env, steer: str = DEFAULT_STEER):
        _sign(steer)
        self.env, self.steer = env, steer
        self.n = int(getattr(env, "n_ducks", 2))

    def __call__(self, obs):
        return action_for(turn_needed_now(self.env.state), self.n, self.steer)
