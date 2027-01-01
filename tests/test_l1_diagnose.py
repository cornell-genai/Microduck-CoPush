"""The pure pieces of scripts/rl/l1_diagnose.py (no simulator)."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("l1_diagnose", os.path.join(ROOT, "scripts", "rl", "l1_diagnose.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def ep(**k):
    e = dict(cooperative=False, task=False, reason="timeout", fell_any=False, final_yaw_deg=0.0, final_overlap=0.0)
    e.update(k)
    return e


def test_turn_bins_match_the_shared_definition():
    assert [D.turn_bin(t) for t in (-40, -15.01, -15, 0, 15, 15.01, 45, 45.01, 80)] == [0, 0, 1, 1, 1, 2, 2, 3, 3]
    from copush.angles import TURN_BINS
    assert len(TURN_BINS) == 4


def test_every_episode_gets_exactly_one_ending():
    cases = [(ep(cooperative=True, task=True, reason="success"), "cooperative success"),
             (ep(task=True, reason="success"), "task success, a duck under its share"),
             (ep(reason="fall", fell_any=True), "a duck fell"),
             (ep(reason="box_tipped"), "box tipped"),
             (ep(reason="box_lost"), "box lost"),
             (ep(final_overlap=0.9, final_yaw_deg=-20), "timeout: 80% in, angle off"),
             (ep(final_overlap=0.5, final_yaw_deg=10), "timeout: angle fine, under 80% in"),
             (ep(final_overlap=0.5, final_yaw_deg=30), "timeout: under 80% in and angle off"),
             (ep(final_overlap=0.85, final_yaw_deg=5), "timeout: in and straight at the end, not held 1 s")]
    for e, want in cases:
        assert D.ending(e) == want
        assert want in D.ENDINGS


def test_stall_is_25_steps_with_every_duck_commanded_still():
    row = lambda c: [0.3, 5.0, 0.2, c, [0, 0, 0]]          # noqa: E731
    go, still, one = [0.3, 0.3, 0.3], [0.0, 0.0, 0.0], [0.0, 0.0, 0.3]
    assert D.stall_step({"trace": [row(go)] * 10 + [row(still)] * 25}) == 10
    assert D.stall_step({"trace": [row(go)] * 10 + [row(still)] * 24}) is None
    assert D.stall_step({"trace": [row(one)] * 60}) is None
    assert D.stall_step({"trace": [row(still)] * 12 + [row(go)] + [row(still)] * 30}) == 13


def test_wilson_and_median():
    lo, hi = D.wilson(65, 200)
    assert abs(lo - 0.264) < 0.001 and abs(hi - 0.393) < 0.001
    assert D.med([3, 1, 2]) == 2 and D.med([1, 2, 3, 4]) == 2.5 and D.med([]) is None
