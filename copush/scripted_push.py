"""scripted_push: a fixed, non-learned push controller for any number of ducks (a baseline, nothing is trained).

Every duck gets the same command every env step:

    forward speed = full: action +1, which is VX_MAX (0.30 m/s)
    error         = copush.angles.turn_needed_deg(box pose now, target), in degrees, POSITIVE = CLOCKWISE
    turn action   = -clip(error / GAIN_DEG, -1, 1), which is a yaw rate of -VYAW_MAX * clip(error / 30, -1, 1)

The minus sign: a positive turn action is a counter-clockwise yaw rate (copush.state: vyaw counter-clockwise;
copush.env.action_to_cmd: vyaw = VYAW_MAX x action), and the ducks are told to turn the way the box has to turn, so a
clockwise turn needed gives a negative turn action. The command saturates at the turn limit (1.5 rad/s) from 30 degrees
of error. tests/test_scripted_push.py checks the sign against the simulator.

No stopping, no stand-still, no per-duck differences, no memory. GAIN_DEG is fixed and is not a tuning knob.
Use it through copush.env.baseline("scripted_push", env).
"""
from __future__ import annotations

import math

import numpy as np

from copush.angles import turn_needed_deg

GAIN_DEG = 30.0            # degrees of turn needed at which the turn command reaches the limit
FORWARD_ACTION = 1.0       # full forward speed (copush.env.VX_MAX)
PARAMS = {"forward_action": FORWARD_ACTION, "gain_deg": GAIN_DEG, "turn_action": "-clip(turn_needed_deg / gain_deg, -1, 1)",
          "error": "copush.angles.turn_needed_deg(box pose now, target), positive = clockwise",
          "clockwise_turn_action_sign": -1}


def turn_action(error_deg: float) -> float:
    """The turn action in [-1, 1] for a turn needed of error_deg (positive = clockwise): negative = clockwise."""
    return -max(-1.0, min(1.0, float(error_deg) / GAIN_DEG))


def action_for(error_deg: float, n: int) -> np.ndarray:
    """The action vector for n ducks: (forward, turn) repeated n times, the same pair for every duck."""
    return np.array([FORWARD_ACTION, turn_action(error_deg)] * int(n), dtype=np.float32)


def turn_needed_now(state: dict) -> float:
    """Turn needed (degrees, clockwise positive) of the box's pose in an env state, by copush.angles.turn_needed_deg."""
    bx, by = state["box"]["position"]
    gx, gy = state["goal"]["position"]
    return turn_needed_deg({"x": bx, "y": by, "yaw": math.degrees(state["box"]["yaw"])}, {"x": gx, "y": gy})


class ScriptedPush:
    """obs -> action for a CoPushEnv with any number of ducks; reads the box and the target from env.state."""

    def __init__(self, env):
        self.env = env
        self.n = int(getattr(env, "n_ducks", 2))

    def __call__(self, obs):
        return action_for(turn_needed_now(self.env.state), self.n)
