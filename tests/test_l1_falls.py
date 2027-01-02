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


def _ep(i, reason, steps, trace, turn=5.0, fell=(0, 0, 0), coop=False):
    return {"id": i, "reason": reason, "steps": steps, "trace": trace, "turn": turn, "fell": list(fell), "cooperative": coop}


def test_spacing_row_counts_falls_touching_and_ducks_past_the_end():
    ducks = lambda left=0.3: [duck(pos=left), duck(pos=0.0), duck(pos=-0.3)]           # noqa: E731
    apart, touching = row(ducks()), row(ducks())
    touching[R.PAIRS] = [[0, 1]]
    past = row(ducks(left=0.36))                                                       # beyond half of a 0.68 m box
    still = row([duck(0.0, pos=0.3), duck(0.0), duck(0.0, pos=-0.3)])
    E = [_ep(0, "success", 40, [apart] * 30 + [touching] * 10, coop=True),
         _ep(1, "fall", 20, [apart] * 10 + [past] * 10, fell=(1, 0, 0)),
         _ep(2, "fall", 500, [apart] * 500, fell=(0, 1, 0)),                           # after the limit: a timeout, not a fall
         _ep(3, "timeout", 888, [apart] * 100 + [still] * 788)]
    r = R.spacing_row({"episodes": E, "limit": 444, "box_size": [0.68, 0.14, 0.09]})
    assert (r["coop"], r["task"], r["falls"], r["falls_130"], r["timeouts"], r["stalls"]) == (1, 1, 1, 1, 2, 1)
    assert abs(r["touch_success"] - 0.25) < 1e-9
    assert (r["end_fallers"], r["end_fallers_past"], r["end_ducks"], r["end_ducks_past"]) == (1, 1, 8, 1)
    assert r["first_still"]["end"] == 2 and r["first_still"]["smiddle"] == 1           # all three stop on the same step
    assert r["fall_ids"] == [1] and r["coop_ids"] == [0]


def test_paired_difference_is_in_points():
    m, lo, hi = R.paired({0, 1, 2, 3}, {0, 1}, list(range(10)))
    assert abs(m + 20.0) < 1e-9 and lo < m < hi


def test_ends_rule_needs_both_policies_on_one_side():
    assert R.ends_verdict([(51, 51, 69), (50, 50, 62)]) == "The longer box explains the drop"
    assert R.ends_verdict([(69, 51, 69), (62, 50, 62)]) == "The spacing explains the drop"
    assert R.ends_verdict([(52, 51, 69), (40, 50, 62)]) == "Both, or not settled"
    assert R.ends_verdict([(40, 51, 69), (70, 50, 62)]) == "Both, or not settled"
    assert [(lo, hi) for *_, lo, hi in R.ENDS] == [(51, 69), (50, 62)]
