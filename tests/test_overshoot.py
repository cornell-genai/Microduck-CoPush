"""The old overshoot label and the measures that replace it (copush/overshoot.py), on hand-made push logs.

The logs are built the way copush/pushlog.py builds them: the aim error of a record comes from the box pose BEFORE its
step, the heading error, distance and overlap from the pose after it. The target is the Stage 3 one: centre (0.95, -0.3),
heading 90 degrees, so a box at (0.35, 0.0) sees the target centre 26.6 degrees to the right of straight ahead.
"""
import ast
import json
import math
import os
import random
import subprocess
import sys

import pytest

from copush import overshoot as O
from copush.pushlog import aim_rad, fold, wrap

TARGET = {"x": 0.95, "y": -0.3, "yaw": 90.0}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_log(poses, overlaps=None):
    """Push-log records from box poses [(x, y, heading error in degrees), ...]; poses[0] is the pose before step 1."""
    g = (TARGET["x"], TARGET["y"])
    out = []
    for i in range(1, len(poses)):
        (x0, y0, e0), (x1, y1, e1) = poses[i - 1], poses[i]
        yaw0, yaw1 = math.radians(e0 + TARGET["yaw"]), math.radians(e1 + TARGET["yaw"])
        out.append({"step": i, "t": round(0.2 * i, 3),
                    "yaw_rate_dps": math.degrees(wrap(yaw1 - yaw0)) / 0.2,
                    "yaw_error_deg": math.degrees(fold(wrap(yaw1 - math.radians(TARGET["yaw"])))),
                    "aim_deg": math.degrees(aim_rad((x0, y0), yaw0, g)),
                    "dist": math.hypot(g[0] - x1, g[1] - y1),
                    "overlap": 0.0 if overlaps is None else overlaps[i],
                    "box_x": x1, "box_y": y1, "box_yaw_deg": e1 + TARGET["yaw"], "turn": None})
    return out


def line(p0, p1, n):
    return [(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n) for i in range(n + 1)]


def turn_then_hold(e_from, e_to, n_turn, n_hold):
    return [e_from + (e_to - e_from) * i / n_turn for i in range(n_turn + 1)] + [e_to] * n_hold


def approach(e_to, stop_frac=0.8, e0=30.0, n_turn=20, n_hold=40):
    """A box that starts at (0.35, 0.0) turned e0, turns clockwise to heading error e_to in n_turn steps and holds it,
    while its centre moves in a straight line toward the target centre and stops stop_frac of the way there."""
    xy = line((0.35, 0.0), (0.35 + 0.6 * stop_frac, -0.3 * stop_frac), n_turn + n_hold)
    return make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(e0, e_to, n_turn, n_hold))])


BEARING = math.degrees(math.atan2(-0.3, 0.6))          # -26.57: where the target centre is, seen from (0.35, 0.0)


# ── the old label ─────────────────────────────────────────────────────────────

def rec(step, err):
    return {"step": step, "yaw_error_deg": err}


def test_old_label_fires_when_the_heading_goes_15_past_after_being_within_15():
    assert O.overshoot_step([rec(1, 40), rec(2, 10), rec(3, -10), rec(4, -16), rec(5, -30)]) == 4
    assert O.overshoot_step([rec(1, 40), rec(2, 10), rec(3, -15)]) is None          # exactly 15 past is not past
    assert O.overshoot_step([rec(1, 40), rec(2, 20), rec(3, 16)]) is None           # never within 15
    assert O.overshoot_step([rec(1, -40), rec(2, -30)]) is None                     # never within 15, though below -15
    assert O.overshoot_step([rec(1, 0), rec(2, 40)]) is None                        # the counter-clockwise side never counts
    assert O.overshoot_step([]) is None


def test_old_label_is_the_function_of_the_z1_script():
    """The copy here gives the same answer as the one in scripts/rl/run_z1_zeroshot.py, read from its source (the script
    is not imported: it loads the simulator setup)."""
    path = os.path.join(ROOT, "scripts", "rl", "run_z1_zeroshot.py")
    tree = ast.parse(open(path).read())
    fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "overshoot_step"]
    if not fn:
        pytest.skip("run_z1_zeroshot.py no longer defines overshoot_step")
    ns = {"TOL": 15.0}
    exec(compile(ast.Module(body=fn, type_ignores=[]), path, "exec"), ns)
    rng = random.Random(0)
    logs = [[rec(i + 1, rng.uniform(-60, 60)) for i in range(rng.randint(1, 30))] for _ in range(300)]
    logs += [approach(BEARING), approach(-60.0), approach(0.0)]
    assert any(O.overshoot_step(pl) is not None for pl in logs) and any(O.overshoot_step(pl) is None for pl in logs)
    for pl in logs:
        assert O.overshoot_step(pl) == ns["overshoot_step"](pl)


# ── a correct aim is not an overshoot ─────────────────────────────────────────

def test_pointing_the_face_at_the_target_centre_trips_the_old_label_but_is_no_aim_overshoot():
    pl = approach(BEARING)                                   # turn until the face points at the target centre, then hold
    assert pl[0]["aim_deg"] == pytest.approx(BEARING - 30.0, abs=1e-6)      # 56.6 degrees of clockwise turn needed
    assert O.overshoot_step(pl) is not None                  # the old label calls this an overshoot
    a = O.aim_track(pl)
    assert a["side"] == -1 and a["category"] == "reached"
    assert a["overshoot_step"] is None and a["arc_overshoot_step"] is None
    assert O.aim_overshoot_step(pl) is None and O.arc_overshoot_step(pl) is None
    assert a["peak_past_deg"] == pytest.approx(0.0, abs=0.5) and a["end_past_deg"] == pytest.approx(0.0, abs=0.5)
    assert a["reach_step"] is not None and not a["reached_target"]


def test_a_box_that_stops_turning_at_the_targets_heading_is_short_of_the_target_centre():
    pl = approach(0.0)                                       # square to the target, but the target is 26.6 degrees to the right
    a = O.aim_track(pl)
    assert O.overshoot_step(pl) is None
    assert a["category"] == "short" and a["reach_step"] is None and a["overshoot_step"] is None
    assert a["peak_past_deg"] == pytest.approx(BEARING, abs=0.5)            # still 26.6 degrees short at best


# ── real overshoots ───────────────────────────────────────────────────────────

def test_aim_overshoot_is_the_face_more_than_15_past_the_target_centre():
    pl = approach(BEARING - 20.0)                            # ends 20 degrees past the target centre
    a = O.aim_track(pl)
    assert a["category"] == "overshoot" and a["peak_past_deg"] == pytest.approx(20.0, abs=0.5)
    k = a["overshoot_step"]
    assert k is not None and O.aim_overshoot_step(pl) == k
    assert pl[k - 1]["aim_deg"] > 15.0 and all(r["aim_deg"] <= 15.0 for r in pl[:k - 1])   # the first record past 15
    assert a["reach_step"] < k
    assert a["arc_overshoot_step"] is None                   # 20 past is inside the arc's allowance of 26.6
    assert O.aim_track(approach(BEARING - 14.0))["category"] == "reached"   # 14 past is within the tolerance


def test_arc_overshoot_is_the_face_more_than_15_past_the_arc_that_arrives_square():
    pl = approach(2 * BEARING - 10.0)                        # 10 past the arc heading (twice the bearing): allowed
    a = O.aim_track(pl)
    assert a["allowed_deg"][-1] == pytest.approx(-BEARING, abs=0.5)
    assert a["overshoot_step"] is not None and a["arc_overshoot_step"] is None
    pl = approach(2 * BEARING - 20.0)                        # 20 past the arc heading
    a = O.aim_track(pl)
    assert a["overshoot_step"] is not None and a["arc_overshoot_step"] is not None
    assert a["overshoot_step"] < a["arc_overshoot_step"]
    assert O.arc_overshoot_step(pl) == a["arc_overshoot_step"]


def test_crossing_the_target_centre_in_one_step_counts():
    xy = line((0.35, 0.0), (0.45, -0.05), 4)
    pl = make_log([(x, y, e) for (x, y), e in zip(xy, [30.0, 30.0, -50.0, -50.0, -50.0])])   # from 56 short to 24 past
    assert O.aim_overshoot_step(pl) == 3                     # the record after the jump shows it (aim is start-of-step)


def test_counter_clockwise_turns_mirror():
    g = TARGET
    xy = line((0.35, -0.6), (0.35 + 0.48, -0.6 + 0.24), 60)  # the target is now up and to the left of straight ahead
    bearing = math.degrees(math.atan2(g["y"] + 0.6, g["x"] - 0.35))
    assert bearing == pytest.approx(-BEARING)
    good = make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(-30.0, bearing, 20, 40))])
    far = make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(-30.0, bearing + 20.0, 20, 40))])
    assert O.turn_side(good) == 1
    assert O.aim_track(good)["category"] == "reached" and O.aim_overshoot_step(good) is None
    assert O.aim_track(far)["category"] == "overshoot" and O.aim_track(far)["peak_past_deg"] == pytest.approx(20.0, abs=0.5)
    assert O.overshoot_step(far) is None                     # the old label only ever looked at the clockwise side


# ── folds and the distance gate ───────────────────────────────────────────────

def test_unwrap_removes_the_fold():
    assert O.unwrap_deg([-80.0, -88.0, 86.0, 80.0]) == pytest.approx([-80.0, -88.0, -94.0, -100.0])
    assert O.unwrap_deg([80.0, 89.0, -85.0]) == pytest.approx([80.0, 89.0, 95.0])
    assert O.unwrap_deg([]) == [] and O.unwrap_deg([12.5]) == [12.5]


def test_a_fold_of_the_aim_is_not_an_overshoot():
    """The box drifts up and to the right without turning, so the turn it needs grows past 90 degrees and the logged aim
    error folds from about -90 to about +90. The face is further from the target centre, not past it."""
    xy = line((0.35, 0.0), (0.95, 0.5), 40)
    pl = make_log([(x, y, 45.0) for x, y in xy])
    assert pl[0]["aim_deg"] < -45 and max(r["aim_deg"] for r in pl) > 60           # the fold happened
    a = O.aim_track(pl)
    assert a["category"] == "short" and a["overshoot_step"] is None and a["peak_past_deg"] < -60
    assert min(a["past_deg"]) < -90


def test_the_approach_ends_when_the_box_centre_is_within_10_cm_of_the_target_centre():
    """A box that drives straight into the target and stops 2 cm beyond its centre line: up close the direction to the
    target centre swings by far more than 15 degrees, and that is not counted."""
    xy = line((0.35, 0.0), (0.95, -0.32), 80)
    pl = make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(30.0, BEARING, 20, 60))])
    assert max(r["aim_deg"] for r in pl) > 15.0              # the raw aim error does swing past 15 near the centre
    a = O.aim_track(pl)
    assert a["reached_target"] and a["approach_records"] < len(pl)
    assert pl[a["approach_records"] - 1]["dist"] < 0.10 <= pl[a["approach_records"] - 2]["dist"]
    assert a["overshoot_step"] is None and a["category"] == "reached"
    assert O.aim_track(pl, min_dist=0.0)["overshoot_step"] is not None      # without the gate it would have counted


def test_a_straight_push_6_cm_beside_the_centre_shows_only_with_the_10_cm_gate():
    """The sensitivity the module text describes: no turning at all after the aim is set, the pushing line passes 6 cm
    beyond the target centre. It is an aim overshoot with the approach ending at 0.10 m and none with it ending at 0.27 m."""
    xy = line((0.35, 0.0), (0.95, -0.36), 80)
    pl = make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(30.0, BEARING, 20, 60))])
    near, far = O.aim_track(pl), O.aim_track(pl, min_dist=O.AIM_FAR_DIST)
    assert near["overshoot_step"] is not None and far["overshoot_step"] is None and far["category"] == "reached"
    k = near["overshoot_step"]
    assert 0.10 <= pl[k - 2]["dist"] < 0.27                  # the box was inside 27 cm when it showed
    d = O.describe(pl)
    assert d["overshoot_step"] == k and d["far_overshoot_step"] is None and d["far_category"] == "reached"
    assert d["far_approach_records"] < d["approach_records"]
    clear = O.describe(approach(BEARING - 20.0))             # turned 20 past the centre while still 0.4 m away: both
    assert clear["overshoot_step"] is not None and clear["far_overshoot_step"] == clear["overshoot_step"]


def test_an_episode_that_starts_inside_the_gate_has_no_approach():
    pl = make_log([(0.93, -0.3, 5.0), (0.94, -0.3, 0.0), (0.95, -0.3, 0.0)])
    a = O.aim_track(pl)
    assert a["approach_records"] == 0 and a["category"] is None and a["overshoot_step"] is None and a["peak_past_deg"] is None


# ── the heading in the target and at the end ──────────────────────────────────

def test_end_state_heading_past_in_the_target():
    xy = line((0.35, 0.0), (0.95, -0.3), 60)
    over = [0.0] * 50 + [0.5, 0.7, 0.85, 0.9, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    pl = make_log([(x, y, e) for (x, y), e in zip(xy, turn_then_hold(30.0, -25.0, 20, 40))], over)
    e = O.end_state(pl)
    assert e["end_in_target"] and e["end_heading"] == "past" and e["end_past_in_target"]
    assert e["end_heading_past_deg"] == pytest.approx(25.0)
    assert e["entry_step"] == 52 and e["entry_heading"] == "past" and e["in_target_past_steps"] == 9
    assert O.overshoot_step(pl) is not None


def test_end_state_square_arrival_and_a_miss():
    xy = line((0.35, 0.0), (0.95, -0.3), 60)
    over = [0.0] * 52 + [0.85] * 9
    heads = turn_then_hold(30.0, BEARING, 20, 30) + [BEARING + (0.0 - BEARING) * i / 10 for i in range(1, 11)]
    pl = make_log([(x, y, e) for (x, y), e in zip(xy, heads)], over)           # aims at the centre, squares up on arrival
    e = O.end_state(pl)
    assert e["end_in_target"] and e["end_heading"] == "within" and not e["end_past_in_target"]
    assert e["entry_heading"] == "past"                       # it entered still turned 21 degrees past, then squared up
    assert e["entry_heading_past_deg"] == pytest.approx(-(BEARING + (0.0 - BEARING) * 2 / 10), abs=1e-6)
    assert O.overshoot_step(pl) is not None and O.aim_overshoot_step(pl) is None
    miss = approach(BEARING - 10.0, stop_frac=0.5)            # ends turned 36.6 past the target's heading, far from the target
    e = O.end_state(miss)
    assert e["end_heading"] == "past" and not e["end_in_target"] and not e["end_past_in_target"]
    assert e["entry_step"] is None and e["entry_heading"] is None and e["in_target_past_steps"] == 0
    short = approach(25.0)
    assert O.end_state(short)["end_heading"] == "short"


def test_end_state_follows_the_heading_through_the_fold():
    xy = line((0.35, 0.0), (0.5, 0.0), 30)
    pl = make_log([(x, y, 30.0 - 5.0 * i) for i, (x, y) in enumerate(xy)])    # turns clockwise by 150 degrees in all
    assert pl[-1]["yaw_error_deg"] == pytest.approx(60.0)                     # the log folds -120 to +60
    e = O.end_state(pl)
    assert e["end_heading_past_deg"] == pytest.approx(120.0) and e["end_heading"] == "past"


def test_describe_has_every_measure_and_no_lists():
    d = O.describe(approach(BEARING - 20.0))
    assert d["old_step"] is not None and d["category"] == "overshoot" and d["end_heading"] == "past"
    assert not any(isinstance(v, list) for v in d.values())
    for k in ("steps", "side", "reach_step", "overshoot_step", "arc_overshoot_step", "peak_past_deg", "end_past_deg",
              "end_in_target", "end_past_in_target", "entry_step", "in_target_past_steps", "end_dist", "end_overlap"):
        assert k in d


# ── the recount script ────────────────────────────────────────────────────────

def with_ducks(pl, still_from):
    """Two ducks added to every record; duck_b stands still from step `still_from` on."""
    for r in pl:
        b_still = r["step"] >= still_from
        r["ducks"] = {"duck_a": {"force": 1.0, "torque": -0.1, "pos": 0.1, "pos_outer": None, "vx": 0.3, "vyaw": -1.0},
                      "duck_b": {"force": 1.0, "torque": 0.1, "pos": -0.1, "pos_outer": None,
                                 "vx": 0.0 if b_still else 0.3, "vyaw": 0.0 if b_still else 1.0}}
    return pl


def test_recount_script_on_a_hand_made_folder(tmp_path):
    """scripts/rl/overshoot_recount.py on a folder with one N = 2 file per set: a correct aim that succeeds, a real aim
    overshoot, and a box that stops square to the target, short of the target centre."""
    def ep(i, pl, ok):
        return {"k": i, "id": i, "success": ok, "cooperative": ok, "reason": "success" if ok else "timeout",
                "fell": [False, False], "n_ducks": 2, "push_log": pl}
    good, far, short = approach(BEARING), approach(BEARING - 20.0), approach(0.0)
    logs = tmp_path / "pushlog"
    logs.mkdir()
    (logs / "n2__clean__all.json").write_text(json.dumps({"n": 2, "set": "no/such/set.json", "policy": "hand-made", "episodes": [
        ep(0, with_ducks(good, 50), True), ep(1, with_ducks(far, 40), False)]}))
    (logs / "n2__L2__all.json").write_text(json.dumps({"n": 2, "set": "no/such/set.json", "policy": "hand-made", "episodes": [
        ep(0, with_ducks(short, 61), False)]}))
    out = tmp_path / "recount.json"
    run = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "rl", "overshoot_recount.py"), "--pushlog-dir", str(logs),
                          "--ns", "2", "3", "--label", "hand-made", "--out", str(out)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    d = json.loads(out.read_text())
    assert d["label"] == "hand-made" and d["missing"] == ["N = 3 clean", "N = 3 L2"] and list(d["n"]) == ["2"]
    c = d["n"]["2"]["all"]
    assert (c["replays"], c["task_success"], c["old_label"], c["aim_overshoot"], c["aim_overshoot_far"], c["arc_overshoot"]) == (3, 1, 2, 1, 1, 0)
    assert c["aim_category"] == {"short": 1, "reached": 1, "overshoot": 1}
    assert d["n"]["2"]["by_set_and_outcome"]["clean, success"]["old_label"] == 1
    assert d["n"]["2"]["by_set_and_outcome"]["L2, failure"]["aim_category"]["short"] == 1
    assert d["n"]["2"]["old_label_by_aim_category"]["reached"] == {"old_label": 1, "no_old_label": 0}
    at = d["n"]["2"]["at_old_label_step"]
    assert at["episodes"] == 2 and at["face_more_than_15_past"] == 0     # both cross 15 past the heading before the face is past
    st = d["n"]["2"]["stand_still"]
    assert st["aim_overshoot"]["fires"]["whole_episode"]["episodes"] == 1
    assert st["aim_overshoot"]["fires"]["whole_episode"]["any_still_steps"] == 21            # duck_b still from step 40 of 60
    k = O.aim_overshoot_step(far)
    assert st["aim_overshoot"]["fires"]["from_the_step_on"]["steps"] == 60 - k + 1
    assert st["old_label"]["fires"]["whole_episode"]["episodes"] == 2 and st["old_label"]["does_not_fire"]["whole_episode"]["episodes"] == 1
    assert len(d["episodes"]) == 3 and {e["category"] for e in d["episodes"]} == {"short", "reached", "overshoot"}
    md = (tmp_path / "recount.md").read_text()
    assert "hand-made" in md and "| 2 | 3 | 1 | 2 | 1 | 1 | 0 |" in md and "N = 3 clean" in md


# ── the recount script on f1's push logs (files named by policy label) ─────────

def recount_module():
    """scripts/rl/overshoot_recount.py loaded as a module (standard library only, it starts nothing)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("overshoot_recount", os.path.join(ROOT, "scripts", "rl", "overshoot_recount.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def hand_ep(i, pl, ok):
    return {"k": i, "id": i, "success": ok, "cooperative": ok, "reason": "success" if ok else "timeout",
            "fell": [False, False], "n_ducks": 2, "push_log": pl}


def test_push_log_file_names_are_taken_apart():
    R = recount_module()
    assert R.parse_name("n3__clean__all.json") == {"label": "n3", "set": "clean", "mode": "all", "kind": "team", "n": 3, "seed": None, "step": None}
    assert R.parse_name("start__L2__all.json") == {"label": "start", "set": "L2", "mode": "all", "kind": "start", "n": None, "seed": None, "step": None}
    p = R.parse_name("/some/folder/s1@196608__L2__all.json")
    assert (p["label"], p["set"], p["mode"], p["kind"], p["seed"], p["step"]) == ("s1@196608", "L2", "all", "pick", 1, 196608)
    assert R.parse_name("s12@2000000__clean__all.json")["seed"] == 12
    assert R.parse_name("s4@4000__checks__hold_a.json")["mode"] == "hold_a"          # an evaluation file, same naming
    assert R.parse_name("my_policy__clean__all.json")["kind"] == "other"
    for bad in ("results.json", "start__clean.json", "start__clean__all.json.tmp", "s1@4000_clean_all.json"):
        assert R.parse_name(bad) is None


def test_step_counts_in_group_names():
    R = recount_module()
    assert [R.short_steps(x) for x in (50000, 200000, 1000000, 2000000, 1500000, 4000, 1536)] == ["50k", "200k", "1M", "2M", "1.5M", "4k", "1,536"]


def test_f1_groups_are_the_start_then_each_arm_per_seed_and_pooled():
    R = recount_module()
    picks = [{"seed": 1, "arm": "finetune", "budget": 200000, "label": "s1@200000", "step": 196608},
             {"seed": 2, "arm": "finetune", "budget": 200000, "label": "s2@100000", "step": 98304},
             {"seed": 3, "arm": "finetune", "budget": 200000, "label": "s3@200000", "step": 196608},
             {"seed": 4, "arm": "specialist", "budget": 2000000, "label": "s4@1800000", "step": 1794048}]
    have = ["s4@1800000", "s2@100000", "start", "s1@200000", "s9@50000"]            # seed 3's file is not there; s9 is no pick
    g = R.f1_groups(have, picks)
    assert [x["name"] for x in g] == ["starting policy", "fine-tune 200k, seed 1", "fine-tune 200k, seed 2", "fine-tune 200k, seeds pooled",
                                      "specialist 2M, seed 4", "specialist 2M, seeds pooled", "other: s9@50000"]
    pooled = g[3]
    assert pooled["labels"] == ["s1@200000", "s2@100000"] and pooled["seeds"] == [1, 2] and pooled["pooled"] and pooled["steps"] == [196608, 98304]
    assert g[0]["labels"] == ["start"] and not g[0]["pooled"]
    assert R.f1_groups([], picks) == []


def f1_folder(tmp_path):
    """A hand-made f1 run folder: the starting policy, two fine-tune picks and one specialist (two ducks, the logs of the
    tests above), with each seed's picks.json; seed 3 has a pick but no push-log file."""
    run = tmp_path / "f1"
    logs = run / "pushlog"
    logs.mkdir(parents=True)

    def write(label, clean, l2):
        for key, eps in (("clean", clean), ("L2", l2)):
            (logs / f"{label}__{key}__all.json").write_text(json.dumps({"label": label, "n": 2, "set": "no/such/set.json", "policy": label + ".zip", "episodes": eps}))
    good, far, short = (lambda: approach(BEARING)), (lambda: approach(BEARING - 20.0)), (lambda: approach(0.0))
    write("start", [hand_ep(0, with_ducks(short(), 61), False)], [hand_ep(0, with_ducks(short(), 30), False)])
    write("s1@200000", [hand_ep(0, with_ducks(good(), 50), True)], [hand_ep(0, with_ducks(far(), 40), False)])
    write("s2@100000", [hand_ep(0, with_ducks(far(), 40), False)], [hand_ep(0, with_ducks(far(), 61), False)])
    write("s4@2000000", [hand_ep(0, with_ducks(good(), 61), True)], [hand_ep(0, with_ducks(good(), 61), True)])
    (logs / "notes.txt").write_text("not a push log")
    for seed, arm, picks in ((1, "finetune", {"50000": ("s1@50000", 49152, False), "200000": ("s1@200000", 196608, True)}),
                             (2, "finetune", {"200000": ("s2@100000", 98304, True), "1000000": ("s2@800000", 798720, False)}),
                             (3, "finetune", {"200000": ("s3@200000", 196608, True)}),
                             (4, "specialist", {"2000000": ("s4@2000000", 1996800, True)})):
        d = run / f"s{seed}"
        d.mkdir()
        (d / "picks.json").write_text(json.dumps({"seed": seed, "arm": arm, "picks": {
            b: {"label": lab, "step": st, "push_log": pl} for b, (lab, st, pl) in picks.items()}}))
    return run


def run_recount(*args):
    run = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "rl", "overshoot_recount.py"), *map(str, args)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    return run.stdout


def test_recount_script_on_a_hand_made_f1_folder(tmp_path):
    run, out = f1_folder(tmp_path), tmp_path / "recount.json"
    run_recount("--f1-run", run, "--label", "hand-made f1", "--out", out)
    d = json.loads(out.read_text())
    assert d["kind"] == "f1 policy groups" and d["row_header"] == "policy group" and "n" not in d and "ns" not in d
    assert d["group_order"] == ["starting policy", "fine-tune 200k, seed 1", "fine-tune 200k, seed 2", "fine-tune 200k, seeds pooled",
                                "specialist 2M, seed 4", "specialist 2M, seeds pooled"]
    assert d["missing"] == ["s3@200000 clean", "s3@200000 L2"]
    g = d["groups"]
    s1, s2, pooled = (g[k]["all"] for k in ("fine-tune 200k, seed 1", "fine-tune 200k, seed 2", "fine-tune 200k, seeds pooled"))
    assert (s1["replays"], s1["task_success"], s1["old_label"], s1["aim_overshoot"], s1["aim_overshoot_far"], s1["arc_overshoot"]) == (2, 1, 2, 1, 1, 0)
    assert s1["aim_category"] == {"short": 0, "reached": 1, "overshoot": 1} and s2["aim_category"] == {"short": 0, "reached": 0, "overshoot": 2}
    for k in ("replays", "task_success", "old_label", "aim_overshoot", "aim_overshoot_far", "arc_overshoot", "past_in_target_at_end"):
        assert pooled[k] == s1[k] + s2[k], k                                          # a pooled row adds the seeds up
    assert pooled["aim_category"] == {"short": 0, "reached": 1, "overshoot": 3}
    assert g["fine-tune 200k, seeds pooled"]["labels"] == ["s1@200000", "s2@100000"] and g["fine-tune 200k, seeds pooled"]["steps"] == [196608, 98304]
    assert g["starting policy"]["all"]["aim_category"] == {"short": 2, "reached": 0, "overshoot": 0} and g["starting policy"]["n"] == 2
    assert g["specialist 2M, seed 4"]["all"] == g["specialist 2M, seeds pooled"]["all"]
    st = g["fine-tune 200k, seeds pooled"]["stand_still"]["aim_overshoot"]["fires"]["whole_episode"]
    assert (st["episodes"], st["any_still_steps"]) == (3, 21 + 21 + 0)                 # duck_b still from step 40 of 60, twice
    assert len(d["episodes"]) == 8 and {e["label"] for e in d["episodes"]} == {"start", "s1@200000", "s2@100000", "s4@2000000"}
    md = (tmp_path / "recount.md").read_text()
    assert "### fine-tune 200k, seeds pooled" in md and "| replays | 4 | 2 | 2 | 1 | 3 |" in md
    assert "| fine-tune 200k, seeds pooled | 4 | 1 | 4 | 3 | 3 | 0 |" in md           # the row of the table across groups
    assert "`s1@200000`, `s2@100000`" in md and "checkpoints 196,608, 98,304 duck steps" in md
    assert "s3@200000 clean" in md and "| fine-tune 200k, seed 1 | aim overshoot, whole episode | 1 (0) |" in md


def test_recount_f1_reads_the_picks_from_the_report_and_checks_the_old_label_rows(tmp_path):
    """With --f1-results the picks come from results.json, and the old label's stand-still sums are compared with the
    report's push blocks: equal when the report holds the same sums, reported when one number differs."""
    R = recount_module()
    run, out = f1_folder(tmp_path), tmp_path / "recount.json"
    run_recount("--f1-run", run, "--out", out)
    d = json.loads(out.read_text())

    def push_block(name):
        s = d["groups"][name]["stand_still"]["old_label"]
        return {"stand_still": {"overshoot": {"whole_episode": s["fires"]["whole_episode"], "from_overshoot_on": s["fires"]["from_the_step_on"]},
                                "no_overshoot": {"whole_episode": s["does_not_fire"]["whole_episode"]}}}
    res = {"seeds": {str(s): json.loads((run / f"s{s}" / "picks.json").read_text()) for s in (1, 2, 4)},
           "policies": {"start": {"push": push_block("starting policy")},
                        "finetune_s1@200000": {"label": "s1@200000", "push": push_block("fine-tune 200k, seed 1")},
                        "finetune_s2@200000": {"label": "s2@100000", "push": push_block("fine-tune 200k, seed 2")},
                        "finetune_s1@50000": {"label": "s1@50000"},
                        "specialist_s4@2000000": {"label": "s4@2000000", "push": push_block("specialist 2M, seed 4")}},
           "push_by_arm": {"start": push_block("starting policy"), "finetune@200000": push_block("fine-tune 200k, seeds pooled"),
                           "specialist@2000000": push_block("specialist 2M, seeds pooled")}}
    path = tmp_path / "results.json"
    path.write_text(json.dumps(res))
    assert [p["label"] for p in R.f1_picks(str(run), str(path))] == ["s1@200000", "s2@100000", "s4@2000000"]
    assert [p["label"] for p in R.f1_picks(str(run))] == ["s1@200000", "s2@100000", "s3@200000", "s4@2000000"]
    text = run_recount("--f1-run", run, "--f1-results", path, "--out", out)
    chk = json.loads(out.read_text())["check_against_results_json"]
    assert chk["compared"] == 6 and chk["differences"] == [] and "6 groups compared, all equal" in text
    res["push_by_arm"]["finetune@200000"]["stand_still"]["overshoot"]["whole_episode"]["any_still_steps"] += 1
    path.write_text(json.dumps(res))
    text = run_recount("--f1-run", run, "--f1-results", path, "--out", out)
    chk = json.loads(out.read_text())["check_against_results_json"]
    assert len(chk["differences"]) == 1 and "fine-tune 200k, seeds pooled" in chk["differences"][0] and "1 DIFFERENCES" in text
    assert "DIFFERENCES: fine-tune 200k, seeds pooled" in (tmp_path / "recount.md").read_text()


F1_DRY = os.path.join(ROOT, "runs", "stage3-scaling", "f1-dry")


@pytest.mark.skipif(not os.path.isfile(os.path.join(F1_DRY, "results", "results.json")), reason="the f1 dry run is not on this machine (runs/ is git-ignored)")
def test_recount_on_the_f1_dry_run_agrees_with_its_report(tmp_path):
    out = tmp_path / "recount.json"
    run_recount("--f1-run", F1_DRY, "--f1-results", os.path.join(F1_DRY, "results", "results.json"), "--out", out)
    d = json.loads(out.read_text())
    assert d["group_order"][0] == "starting policy" and d["check_against_results_json"]["differences"] == []
    assert d["check_against_results_json"]["compared"] >= 3
    res = json.load(open(os.path.join(F1_DRY, "results", "results.json")))
    for name in d["group_order"]:
        g = d["groups"][name]
        if g["arm"] == "start":
            assert g["all"]["replays"] == res["policies"]["start"]["replays"]["episodes"]
