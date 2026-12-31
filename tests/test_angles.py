"""Turn needed and box start angle (copush/angles.py): known geometry cases."""
import json
import math
import os

import pytest

from copush.angles import TURN_BIN_NAMES, box_start_angle_deg, by_turn_needed, turn_bin, turn_needed_deg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
box = lambda x, y, yaw: {"x": x, "y": y, "yaw": yaw}       # noqa: E731


def test_turn_needed_known_cases():
    # a box with yaw 90 has its long faces facing +x and -x
    assert turn_needed_deg(box(0, 0, 90), box(1, 0, 90)) == pytest.approx(0.0)           # target straight ahead
    assert turn_needed_deg(box(0, 0, 90), box(1, -1, 90)) == pytest.approx(45.0)         # ahead and to the right: clockwise
    assert turn_needed_deg(box(0, 0, 90), box(1, 1, 90)) == pytest.approx(-45.0)         # ahead and to the left
    assert turn_needed_deg(box(0, 0, 90), box(-1, 0, 90)) == pytest.approx(0.0)          # behind: the other long face
    assert turn_needed_deg(box(0, 0, 90 + 30), box(1, 0, 90)) == pytest.approx(30.0)     # box turned counter-clockwise by 30
    assert turn_needed_deg(box(0, 0, 90 - 30), box(1, 0, 90)) == pytest.approx(-30.0)
    assert turn_needed_deg(box(0, 0, 270), box(1, -1, 90)) == pytest.approx(45.0)        # the box is symmetric
    assert turn_needed_deg(box(0, 0, 90), box(1, -1, 0)) == pytest.approx(45.0)          # the target's own yaw is not used
    assert turn_needed_deg(box(2, 3, 90), box(3, 3 - math.tan(math.radians(60)), 90)) == pytest.approx(60.0)


def test_turn_needed_is_always_within_90_degrees():
    for yaw in range(-180, 181, 7):
        for b in range(0, 360, 11):
            t = turn_needed_deg(box(0, 0, yaw), box(math.cos(math.radians(b)), math.sin(math.radians(b)), 0))
            assert -90.0 - 1e-9 <= t < 90.0


def test_box_start_angle_is_the_sets_dyaw_and_differs_from_turn_needed():
    doc = json.load(open(os.path.join(ROOT, "experiments", "test_sets", "stage1_heavy_clean_200.json")))
    tg, starts = doc["target"], doc["starts"]
    turns = [turn_needed_deg(s, tg) for s in starts]
    for s in starts:
        assert box_start_angle_deg(s, tg) == pytest.approx(s["dyaw"], abs=1e-3)
    assert max(abs(s["dyaw"]) for s in starts) <= 45.0                 # the task setting
    assert 75.0 < max(turns) < 90.0 and min(turns) > -45.0             # turn needed reaches further, on the clockwise side
    # with the box start angle fixed at 0, the turn needed is still the bearing to the target
    assert turn_needed_deg(box(0.35, 0.0, 90.0), tg) == pytest.approx(math.degrees(math.atan2(-tg["y"], tg["x"] - 0.35)))


def test_turn_bins_edges_and_breakdown():
    assert [turn_bin(t) for t in (-15.01, -15, 0, 15, 15.01, 45, 45.01, 84)] == [
        "below -15", "-15 to +15", "-15 to +15", "-15 to +15", "+15 to +45", "+15 to +45", "above +45", "above +45"]
    tg = box(1, 0, 90)
    starts = [box(0, 0, 90), box(0, 0, 120), box(0, 0, 150), box(0, 0, 60)]
    eps = [{"k": 0, "ok": True}, {"k": 1, "ok": False}, {"k": 2, "ok": True}, {"k": 2, "ok": False}, {"k": 3, "ok": True}]
    out = by_turn_needed(eps, starts, tg, {"wins": lambda e: e["ok"]})
    assert list(out) == list(TURN_BIN_NAMES)
    assert [(c["n"], c["wins"]) for c in out.values()] == [(1, 1), (1, 1), (1, 0), (2, 1)]
