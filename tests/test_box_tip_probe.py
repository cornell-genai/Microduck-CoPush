"""The box tip probe's pure helpers (scripts/rl/box_tip_probe.py): the tilt and its two lean angles, which face of the
box a contact is on, the rule that picks the starts, the still-frame times and the statics. No simulation."""
from __future__ import annotations

import math
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

import box_tip_probe as P  # noqa: E402


def quat_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def axis_quat(axis, deg):
    h = math.radians(deg) / 2
    return (math.cos(h), *(math.sin(h) * v for v in axis))


def test_tilt_matches_the_simulators_formula():
    for q in ((1, 0, 0, 0), axis_quat((1, 0, 0), 20), quat_mul(axis_quat((0, 0, 1), 70), axis_quat((0, 1, 0), 33))):
        sim = math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (q[1] ** 2 + q[2] ** 2)))))      # copush.sim.get_state
        assert P.tilt_deg(q) == pytest.approx(sim)
    assert P.tilt_deg((1, 0, 0, 0)) == pytest.approx(0.0)
    assert P.tilt_deg(axis_quat((0, 0, 1), 123)) == pytest.approx(0.0)      # turning on the floor is not a tilt
    assert P.tilt_deg(axis_quat((1, 0, 0), 30)) == pytest.approx(30.0)


def test_push_axes_point_away_from_the_ducks():
    # box along x at the origin (yaw 0), ducks behind it at y = -0.1: the push direction is +y, left is -x
    face, left = P.push_axes((0.0, 0.0), 0.0, [(-0.1, -0.1), (0.1, -0.1)])
    assert face == pytest.approx((0.0, 1.0)) and left == pytest.approx((-1.0, 0.0))
    face, left = P.push_axes((0.0, 0.0), 0.0, [(-0.1, 0.1), (0.1, 0.1)])    # ducks on the other side
    assert face == pytest.approx((0.0, -1.0)) and left == pytest.approx((1.0, 0.0))


@pytest.mark.parametrize("yaw", [0.0, 35.0, 90.0, -120.0])
def test_lean_splits_a_roll_and_an_end_lift(yaw):
    """A box turned by `yaw` on the floor, then rolled 20 degrees about its own long axis or 10 about its short one."""
    turn = axis_quat((0, 0, 1), yaw)
    y = math.radians(yaw)
    ducks = [(0.1 * math.sin(y), -0.1 * math.cos(y))]                       # behind the box: the push direction is body +y
    face, left = P.push_axes((0.0, 0.0), y, ducks)
    # a negative rotation about the long (x) axis moves the top toward +y, the push direction: the ducks' edge lifts
    fwd, lft = P.lean_deg(P.up_axis(quat_mul(turn, axis_quat((1, 0, 0), -20))), face, left)
    assert fwd == pytest.approx(20.0) and lft == pytest.approx(0.0, abs=1e-9)
    assert "top away from the ducks" in P.tip_label(fwd, lft)
    fwd, lft = P.lean_deg(P.up_axis(quat_mul(turn, axis_quat((1, 0, 0), 20))), face, left)
    assert fwd == pytest.approx(-20.0) and "top toward the ducks" in P.tip_label(fwd, lft)
    # a rotation about the short (y) axis lifts one end; left is body -x here, so a positive one leans the top to the right
    fwd, lft = P.lean_deg(P.up_axis(quat_mul(turn, axis_quat((0, 1, 0), 10))), face, left)
    assert fwd == pytest.approx(0.0, abs=1e-9) and lft == pytest.approx(-10.0)
    assert P.tip_label(fwd, lft) == "about the short axis, left end up"


def test_contact_face():
    half = (0.24, 0.05, 0.045)
    assert P.contact_face((0.0, -0.05, 0.0), half, 1.0) == "back"           # the ducks' face when they push toward +y
    assert P.contact_face((0.0, -0.05, 0.0), half, -1.0) == "front"
    assert P.contact_face((0.1, 0.0, -0.045), half, 1.0) == "bottom"
    assert P.contact_face((0.1, -0.049, -0.044), half, 1.0) == "back+bottom"   # the ducks' bottom edge
    assert P.contact_face((0.1, 0.0, 0.045), half, 1.0) == "top"
    assert P.contact_face((0.24, 0.0, 0.0), half, 1.0) == "end"
    assert P.contact_face((0.0, 0.0, 0.0), half, 1.0) == "inside"


def test_first_over_and_still_times():
    assert P.first_over([0, 1, 6, 2, 7], 5) == 2 and P.first_over([0, 1], 5) is None
    # tilt passes 5 at row 100, 15 at row 110, 25 at row 115; 120 rows of 0.02 s
    tilts = [0.0] * 100 + [6.0] * 10 + [16.0] * 5 + [26.0] * 5
    assert P.still_times(tilts, 0.02) == [1.02, 2.02, 2.22, 2.32, 2.4]      # 1 s before, the three marks, the last row
    assert P.still_times([0.0] * 100, 0.02) == [0.5, 1.0, 1.5, 2.0]         # never tilted: quarters and the end
    assert P.still_times([6.0] * 3, 0.02) == [0.02, 0.06]                   # repeats are dropped


def test_pick_ids_rule():
    eps = [{"n": 3, "set": "clean", "id": i, "reason": r, "task": r == "success"}
           for i, r in enumerate(["timeout", "box_tipped", "success", "box_tipped", "fall", "box_tipped", "success", "success"])]
    eps += [{"n": 4, "set": "clean", "id": 0, "reason": "box_tipped", "task": False},
            {"n": 3, "set": "L2", "id": 0, "reason": "box_tipped", "task": False}]
    assert P.pick_ids(list(reversed(eps)), 3, "clean", 2, 2) == {"tipped": [1, 3], "success": [2, 6]}


def test_pick_ids_on_the_z1_file():
    """The six starts this study replays: N = 3, clean test set, the z1 rerun on the constant-load boxes."""
    eps = P.read_json(P.Z1_EPISODES)
    assert P.pick_ids(eps, 3, "clean") == {"tipped": [1, 2, 5, 6], "success": [12, 47]}


def test_static_tip():
    s = P.static_tip(0.10, 0.09, 0.90)
    assert s["falls_over_alone_at_deg"] == pytest.approx(math.degrees(math.atan(0.10 / 0.09)))      # about 48 degrees
    assert s["falls_over_alone_at_deg"] > P.TILT_LIMIT_DEG                   # the 30 degree limit comes first
    assert s["centre_rise_m"] == pytest.approx(0.05 * 0.5 + 0.045 * math.cos(math.radians(30)) - 0.045)
    assert s["moment_to_start_nm"] == pytest.approx(0.90 * 9.81 * 0.05)
    # constant load: the same per duck at N = 2 (0.60 kg) and N = 3 (0.90 kg); the box's length does not enter
    two = P.static_tip(0.10, 0.09, 0.60)
    assert two["work_j"] / 2 == pytest.approx(s["work_j"] / 3) and two["lift_at_far_edge_n"] / 2 == pytest.approx(s["lift_at_far_edge_n"] / 3)


def test_command_stats_and_batch_name():
    steps = [{"step": i + 1, "ducks": {"duck_a": {"vx": v, "vyaw": w, "still": v == 0.0}}}
             for i, (v, w) in enumerate([(0.3, 0.5), (0.0, 0.0), (0.3, -1.5), (0.0, 0.0)])]
    c = P.command_stats(steps, ["duck_a"])["duck_a"]
    assert c["steps"] == 4 and c["vx_mean"] == pytest.approx(0.15) and c["vyaw_abs_mean"] == pytest.approx(0.5)
    assert c["still_share"] == pytest.approx(0.5) and c["still_switches"] == 3
    assert P.command_stats(steps, ["duck_a"], upto=2)["duck_a"]["steps"] == 2
    assert P.batch_name(3, "clean", "policy", None, "", 0.2) == "n3__clean__policy__all__config"
    assert P.batch_name(3, "clean", "openloop", 1.2, "b", 0.2) == "n3__clean__openloop0.20__hold_b__1.20kg"


def test_summarize_reads_the_log():
    duck = lambda face, lift: {"tilt": 3.0, "face": face, "lift": lift, "policy": "shoepush", "vx": 0.3, "vyaw": 0.0, "force": 1.0}   # noqa: E731
    box = lambda tilt, fwd, n: {"tilt": tilt, "lean_fwd": fwd, "lean_left": 0.0, "z": 0.045 + tilt / 1000, "speed": 0.05, "floor_contacts": n}  # noqa: E731
    rec = {"ducks": ["duck_a"], "control_dt": 0.02, "tilt_limit_deg": 30.0, "reason": "box_tipped", "steps": 1, "fell": {"duck_a": False},
           "env_steps": [{"step": 1, "ducks": {"duck_a": {"vx": 0.3, "vyaw": 0.0, "still": False}}}],
           "ctrl": [{"box": box(0.0, 0.0, 4), "ducks": {"duck_a": duck("back", 0.0)}},
                    {"box": box(8.0, 8.0, 2), "ducks": {"duck_a": duck("back+bottom", 2.5)}},
                    {"box": box(31.0, 31.0, 0), "ducks": {"duck_a": duck("bottom", 4.0)}}]}
    s = P.summarize(rec)
    assert s["tilt_max"] == 31.0 and s["t_tilt_over_5"] == 0.04 and s["t_tilt_over_15"] == 0.06 and s["t_tilt_over_30"] == 0.06
    assert s["ctrl_steps_duck_under_box"] == {"duck_a": 2} and s["lift_max_n"] == {"duck_a": 4.0} and s["ctrl_steps_box_off_floor"] == 1
    assert "top away from the ducks" in s["direction_end"] and s["at_first_5_deg"]["ducks"]["duck_a"]["face"] == "back+bottom"


def test_the_help_text_and_arguments():
    ap = P.parser()
    a = ap.parse_args(["run", "--n", "3", "--set", "clean", "--ids", "1", "2", "--mass", "1.2", "--controller", "scripted_toward"])
    assert (a.n, a.set, a.ids, a.mass, a.controller, a.workers, a.hold) == (3, "clean", [1, 2], 1.2, "scripted_toward", 1, "")
    assert "box_tipped" in ap.format_help()
    assert P.RUN.startswith("runs/")                                        # every output is under the git-ignored runs/


def test_turn_bins_have_the_librarys_edges():
    # copush.angles.TURN_BINS: the edges -15, +15 and +45 belong to the inner bin
    names = P.TURN_BIN_NAMES
    assert [P.turn_bin(t) for t in (-15.01, -15, 0, 15, 15.01, 45, 45.01)] == [names[0], names[1], names[1], names[1], names[2], names[2], names[3]]


def test_quantiles_and_paired_tips():
    q = P.quantiles([5, 1, 4, 2, 3, 9, 8, 7, 6, 10])
    assert (q["n"], q["min"], q["p10"], q["median"], q["p90"], q["max"]) == (10, 1, 2, 6, 10, 10)
    assert P.quantiles([7])["median"] == 7
    ep = lambda i, tipped: {"id": i, "reason": "box_tipped" if tipped else "timeout"}                    # noqa: E731
    new = [ep(1, True), ep(2, True), ep(3, False), ep(4, False), ep(9, True)]
    old = [ep(1, True), ep(2, False), ep(3, True), ep(4, False), ep(8, True)]
    assert P.paired_tips(new, old) == {"common": 4, "both": 1, "new_only": 1, "old_only": 1, "neither": 1}


def test_a_low_contact_is_under_the_lifted_rear_edge():
    edge = P.BOX_WIDTH_M * math.sin(math.radians(20))                       # the rear bottom edge is 0.034 m up at 20 degrees
    assert P.low_contact(edge - 0.01, 20.0) and P.low_contact(edge + 0.005, 20.0)
    assert not P.low_contact(edge + 0.01, 20.0) and not P.low_contact(0.085, 20.0)
    assert not P.low_contact(0.0, 2.0) and not P.low_contact(None, 20.0)    # a flat box, or no contact at all


def _row(tilt, speed, ducks):
    return {"box": {"tilt": tilt, "speed": speed}, "ducks": ducks}


def test_band_stats_and_replay_extras():
    touch = lambda z, along, part="hip": {"n": 1, "zmin": z, "fwd": 2.0, "lift": -0.5, "along": along, "part": part}   # noqa: E731
    away = lambda along: {"n": 0, "zmin": None, "fwd": None, "lift": None, "along": along, "part": None}               # noqa: E731
    rows = [_row(1.0, 0.06, {"duck_a": touch(0.085, 0.10), "duck_b": away(-0.10)}),
            _row(10.0, 0.02, {"duck_a": touch(0.085, 0.06), "duck_b": touch(0.010, -0.02, "foot")}),
            _row(12.0, 0.04, {"duck_a": touch(0.012, 0.05, "foot"), "duck_b": touch(0.011, -0.03, "foot")})]
    flat, _, mid, _, top = P.band_stats(rows, ["duck_a", "duck_b"])
    assert (flat["steps"], flat["touching"], flat["low"], flat["forward_n"], flat["up_n"]) == (1, 1.0, 0.0, 2.0, -0.5)
    assert (mid["band"], mid["steps"], mid["touching"], mid["low"]) == ((8, 15), 2, 2.0, 1.5)
    assert mid["forward_n"] == pytest.approx(4.0) and mid["box_speed_m_s"] == pytest.approx(0.03) and top["steps"] == 0
    x = P.replay_extras({"ctrl": rows, "ducks": ["duck_a", "duck_b"], "env_dt": 0.2})
    assert x["tilt_over_5_share"] == pytest.approx(2 / 3) and x["tilt_over_15_share"] == 0.0
    assert x["box_mm_per_step"] == pytest.approx(8.0) and x["closest_neighbours_m"] == pytest.approx(0.08)
    assert x["part_share"] == {"hip": pytest.approx(2 / 6), "none": pytest.approx(1 / 6), "foot": pytest.approx(3 / 6)}
    d = P.replay_digest({"ctrl": rows, "env_steps": [1], "ducks": ["duck_a", "duck_b"], "env_dt": 0.2, "reason": "timeout",
                         "summary": {"tilt_max": 12.0, "stills": ["a.png"]}})
    assert sorted(d) == ["ducks", "env_dt", "extras", "reason", "summary"] and d["summary"] == {"tilt_max": 12.0}
    assert d["extras"]["closest_neighbours_m"] == pytest.approx(0.08)


def test_pushlog_signature_reads_the_slowdown():
    def episode(reason, steps, slow_from):
        log, x = [], 0.0
        for i in range(steps):
            x += 0.008 if i < slow_from else 0.002
            gap = 0.40 - 0.01 * i
            log.append({"box_x": x, "box_y": 0.0, "ducks": {"duck_a": {"vx": 0.3, "vyaw": 1.0, "pos": gap / 2},
                                                           "duck_b": {"vx": 0.0, "vyaw": 0.0, "pos": -gap / 2}}})
        return {"reason": reason, "push_log": log}
    sig = P.pushlog_signature([episode("box_tipped", 20, 8), episode("timeout", 20, 99)], first=10, window=5)
    tipped, both = sig["tipped"], sig["all"]
    assert (tipped["episodes"], both["episodes"], tipped["slower"]) == (1, 2, 1)
    assert both["slower"] == 1                                              # "all" counts the tipped one too; the steady one is not slower
    assert tipped["vx"] == pytest.approx([0.3, 0.0]) and tipped["still"] == pytest.approx([0.0, 1.0])
    assert tipped["speed_first"] == pytest.approx(0.008) and tipped["speed_last"] == pytest.approx(0.002)
    assert tipped["span_first"] == pytest.approx(0.40) and tipped["span_last"] == pytest.approx(0.21)


def test_camera_views_follow_the_box():
    # push direction +y, left -x: the side camera looks along the box from its right end, the rear one from behind the ducks
    v = P.camera_views((0.0, 1.0), (-1.0, 0.0))
    assert set(v) == {"side", "rear", "front"}
    assert v["side"] == pytest.approx((180.0, -8.0, 0.75))
    assert v["rear"] == pytest.approx((90.0 + 35.0, -25.0, 0.95))
    assert v["front"] == pytest.approx((90.0 + 180.0 - 25.0, -12.0, 0.85))

