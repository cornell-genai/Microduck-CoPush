"""The pure pieces of scripts/rl/l1_falls_report.py (no simulator)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))
import l1_falls_report as R          # noqa: E402


def duck(vx=0.3, pos=0.0, torque=0.0, force=2.0):
    return [vx, 0.0, int(vx < 0.02), force, force, 0.0, torque, pos, 1, 1.0, -90.0]


def row(ducks, yrate=0.0, move=5.0):
    return [0.5, 5.0, 0.0, yrate, move, ducks, [], [0.2] * (len(ducks) - 1)]


def test_roles_follow_position_and_turn_sign():
    tr = [row([duck(pos=0.2), duck(pos=0.0), duck(pos=-0.2)])]
    assert R.roles({"turn": 40.0, "trace": tr}) == ["outer", "middle", "inner"]        # clockwise: the left end is outside
    assert R.roles({"turn": -40.0, "trace": tr}) == ["inner", "middle", "outer"]
    assert R.roles({"turn": 5.0, "trace": tr}) == ["end", "middle", "end"]
    assert R.roles({"turn": 40.0, "trace": [row([duck(pos=-0.1), duck(pos=0.1)])]}) == ["inner", "outer"]


def test_stall_needs_every_duck_still_for_25_steps_within_the_limit():
    go, still = row([duck(), duck(), duck()]), row([duck(0.0), duck(0.0), duck(0.0)])
    e = {"trace": [go] * 10 + [still] * 30}
    assert R.stall_step(e, 444) == 10
    assert R.stall_step(e, 30) is None
    assert R.stall_step({"trace": [go] * 10 + [row([duck(0.0), duck(0.0), duck()])] * 40}, 444) is None


def test_classify_first_match():
    three = lambda **k: [duck(**k), duck(**k), duck(**k)]                              # noqa: E731
    assert R.classify([row(three(), yrate=4.0)] * 10) == R.CLASSES[0]
    assert R.classify([row(three(), move=5.0)] * 10) == R.CLASSES[1]
    assert R.classify([row(three(force=0.1), move=0.5)] * 10) == R.CLASSES[4]
    opposed = [duck(torque=0.1), duck(torque=0.0), duck(torque=-0.09)]
    assert R.classify([row(opposed, move=0.5)] * 10) == R.CLASSES[2]
    assert R.classify([row(three(torque=0.05), move=0.5)] * 10) == R.CLASSES[3]
