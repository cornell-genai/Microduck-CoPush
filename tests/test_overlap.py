"""h3 (overlap): the overlap math, the overlap reward term, the overlap success rule, the stats of both rules, and that every
older config still produces the same episodes it did before the change (tests/fixtures/h3_old_config_episodes.json)."""
from __future__ import annotations

import math
import os
import sys

import pytest

from copush.overlap import BOX_SIZE, clip_convex, overlap_fraction, polygon_area, rect_corners
from copush.rewards import TERMS, StepSummary, TaskReward

BOX = (0.28, 0.10)
TGT = (0.40, 0.20)
TG = (0.75, 0.0)
TY = math.radians(90)                       # the target's long (0.40) side along world y, its short (0.20) side along world x


def frac(x, y, yaw_deg=90.0, target=TG, ty=TY, tsize=TGT, bsize=BOX):
    return overlap_fraction((x, y), math.radians(yaw_deg), bsize, target, ty, tsize)


def grid_fraction(box_xy, box_yaw, bsize, tgt_xy, tgt_yaw, tsize, n=400):
    """A fine grid estimate: the share of grid points of the box footprint that lie in the target."""
    c, s = math.cos(box_yaw), math.sin(box_yaw)
    tc, ts = math.cos(tgt_yaw), math.sin(tgt_yaw)
    inside = 0
    for i in range(n):
        for j in range(n):
            u = (i + 0.5) / n * bsize[0] - bsize[0] / 2
            v = (j + 0.5) / n * bsize[1] - bsize[1] / 2
            x, y = box_xy[0] + c * u - s * v, box_xy[1] + s * u + c * v
            dx, dy = x - tgt_xy[0], y - tgt_xy[1]
            lx, ly = dx * tc + dy * ts, -dx * ts + dy * tc
            inside += abs(lx) <= tsize[0] / 2 and abs(ly) <= tsize[1] / 2
    return inside / (n * n)


# ── the overlap math ─────────────────────────────────────────────────────────

def test_box_size_matches_the_simulator():
    from copush.sim import BOX_HALF
    assert BOX_SIZE == pytest.approx((2 * BOX_HALF[0], 2 * BOX_HALF[1]))


def test_polygon_area_and_corners():
    c = rect_corners(1.0, 2.0, 0.3, (0.28, 0.10))
    assert polygon_area(c) == pytest.approx(0.028)
    assert clip_convex(c, rect_corners(50.0, 50.0, 0.0, (1, 1))) == []


def test_fully_inside_is_one():
    assert frac(0.75, 0.0) == pytest.approx(1.0)
    assert frac(0.75 + 0.05, 0.06) == pytest.approx(1.0)              # exactly touching the zone edges on both sides
    assert frac(0.75, 0.0, yaw_deg=90 + 20) == pytest.approx(1.0)      # a turned box in the middle of the zone


def test_fully_outside_is_zero():
    assert frac(0.75 + 0.5, 0.0) == 0.0
    assert frac(0.75, 0.9) == 0.0
    assert frac(0.75 + 0.15 + 1e-6, 0.0) == pytest.approx(0.0, abs=1e-4)      # just touching from outside


def test_half_in_and_depth_formula():
    # aligned box entering across the zone's depth (world x): overlap = (0.15 - d) / 0.10 for the centre at depth d
    assert frac(0.75 + 0.10, 0.0) == pytest.approx(0.5)               # centre on the edge
    for d in (0.06, 0.07, 0.08, 0.09, 0.11, 0.12, 0.14):
        assert frac(0.75 + d, 0.0) == pytest.approx((0.15 - d) / 0.10)
        assert frac(0.75 - d, 0.0) == pytest.approx((0.15 - d) / 0.10)     # and from the other side


def test_quarter_in_at_a_corner():
    # the box's own corner on the zone's corner: a quarter of the box overlaps
    assert frac(0.75 + 0.10, 0.20) == pytest.approx(0.25)
    # half in along both axes: box centre on a zone corner
    assert frac(0.75 + 0.10, 0.20, bsize=(0.10, 0.10)) == pytest.approx(0.25)


def test_box_larger_than_the_target_in_one_dimension():
    # a 0.60 x 0.10 box over the 0.40 x 0.20 zone: at most 0.40 / 0.60 of it can be inside
    assert frac(0.75, 0.0, bsize=(0.60, 0.10)) == pytest.approx(0.40 / 0.60)
    assert frac(0.75, 0.0, bsize=(0.60, 0.30)) == pytest.approx((0.40 * 0.20) / (0.60 * 0.30))      # larger in both


@pytest.mark.parametrize("box", [((0.80, 0.03), 75.0), ((0.88, -0.07), 100.0), ((0.70, 0.18), 120.0), ((0.93, 0.15), 45.0),
                                 ((0.75, 0.21), 90.0), ((0.60, -0.15), 105.0), ((1.0, 0.0), 130.0), ((0.82, 0.10), 90.0)])
@pytest.mark.parametrize("target", [(TG, 90.0), ((0.95, -0.30), 90.0), ((0.8, 0.1), 30.0)])
def test_rotated_cases_match_a_fine_grid(box, target):
    (bx, by), byaw = box
    (txy, tyaw) = target
    got = overlap_fraction((bx, by), math.radians(byaw), BOX, txy, math.radians(tyaw), TGT)
    want = grid_fraction((bx, by), math.radians(byaw), BOX, txy, math.radians(tyaw), TGT, n=300)
    assert got == pytest.approx(want, abs=0.004)


def test_overlap_does_not_depend_on_yaw_wrap_or_flip():
    a = frac(0.84, 0.05, yaw_deg=70.0)
    assert frac(0.84, 0.05, yaw_deg=70.0 + 180.0) == pytest.approx(a)      # the box is 180-degree symmetric
    assert frac(0.84, 0.05, yaw_deg=70.0 - 360.0) == pytest.approx(a)


# ── the reward term ──────────────────────────────────────────────────────────

def _task(w):
    return TaskReward({"w_pos": 0.0, "w_yaw": 0.0, "success_bonus": 10.0, "success_hold_s": 1.0, "time_penalty": 0.0,
                       "fall_mode": "terminate", "fall_penalty": 10.0, "box_fail_penalty": 10.0, "box_tilt_deg": 30.0,
                       "cooperation_mode": "none", "coop_lambda": 5.0, "w_overlap": w})


def _step(task, before, after):
    t, term, reason = task.step(StepSummary(dist_before=0.5, dist_after=0.5, yaw_before=0.0, yaw_after=0.0,
                                            overlap_before=before, overlap_after=after))
    assert not term and reason is None
    return t["overlap"]


def test_overlap_term_is_in_the_breakdown_and_zero_when_off():
    assert "overlap" in TERMS
    t = _task(0.0)
    assert _step(t, 0.2, 0.9) == 0.0                                   # w_overlap 0: off, whatever the overlap does
    assert set(_task(8.0).step(StepSummary(0.5, 0.5, 0.0, 0.0))[0]) == set(TERMS)


def test_overlap_term_pays_the_change_only():
    t = _task(8.0)
    assert _step(t, 0.5, 0.5) == 0.0                                   # sitting half in earns nothing
    assert _step(t, 0.0, 0.0) == 0.0 and _step(t, 1.0, 1.0) == 0.0
    assert _step(t, 0.5, 0.6) == pytest.approx(0.8)                    # deeper: positive
    assert _step(t, 0.6, 0.5) == pytest.approx(-0.8)                   # out again: the same amount, negative


def test_overlap_term_sums_to_k_times_the_net_change():
    t = _task(8.0)
    path = [0.0, 0.1, 0.1, 0.35, 0.3, 0.55, 0.8, 0.75, 1.0, 1.0]
    assert sum(_step(t, a, b) for a, b in zip(path, path[1:])) == pytest.approx(8.0 * (path[-1] - path[0]))
    assert 8.0 * 1.0 < 10.0                                            # full placement is worth a little under the success bonus


# ── the environment: both rules measured, the rule that ends the episode ────

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("bam")

from copush.config import LIGHT_BOX_PATH, effective_reward, load_config, policy_path  # noqa: E402

if not all(os.path.exists(policy_path(load_config(), n)) for n in ("velstand", "shoepush")):
    pytest.skip("policies missing (scripts/fetch_policies.sh)", allow_module_level=True)

from copush.env import CoPushEnv, baseline, cmd_to_action  # noqa: E402

STILL = cmd_to_action(0.0, 0.0, 0.0, 0.0)


@pytest.fixture(scope="module")
def env():
    cfg = load_config()
    cfg["env"]["stand_still"]["enabled"] = True
    cfg["reward"]["box_lost_dist"] = 10.0                              # the box is put in the target, away from the ducks' start
    return CoPushEnv(cfg, split="eval")


def use(env, rule="centre", w=0.0, th=0.80):
    env.cfg["reward"].update(success_rule=rule, w_overlap=w, success_overlap=th)
    env.rcfg = effective_reward(env.cfg)
    env.task = TaskReward(env.rcfg)
    return env


def hold(env, x, y, yaw=90.0, n=12):
    """Start with the box at (x, y, yaw), the ducks standing behind it, everybody commanded to stand still."""
    obs, _ = env.reset(seed=1, options={"box": {"x": x, "y": y, "yaw": yaw}})
    out = []
    for _ in range(n):
        obs, r, te, tr, info = env.step(STILL)
        out.append((r, te or tr, info))
        if te or tr:
            break
    return out


TX = 0.75                                                              # the default layout's target (x), 0.0 (y), yaw 90


def test_state_overlap_is_read_only_and_matches_the_function(env):
    use(env)
    env.reset(seed=1, options={"box": {"x": TX + 0.08, "y": 0.0, "yaw": 90.0}})
    st = env.state
    assert st["overlap"] == pytest.approx(0.7) and st["inside"] is True
    assert st["overlap"] == pytest.approx(overlap_fraction(st["box"]["position"], st["box"]["yaw"], BOX, (TX, 0.0), TY, TGT))


def test_centre_inside_but_overlap_below_threshold(env):
    # box centre 8 cm from the zone centre: inside (zone half depth 10 cm) but 70% in, under the 80% threshold
    use(env, "centre")
    ep = hold(env, TX + 0.08, 0.0)
    assert [e[1] for e in ep][:5] == [False, False, False, False, True]          # held 1 s = 5 env steps, then the episode ends
    st = ep[4][2]["episode_stats"]
    assert st["reason"] == "success" and st["steps"] == 5
    assert st["success_centre"] and st["success_centre_step"] == 5
    assert not st["success_overlap"] and st["success_overlap_step"] is None      # the other rule is measured too: not met
    assert st["final_overlap"] == pytest.approx(0.7, abs=0.02) and st["max_overlap"] >= st["final_overlap"] - 1e-9
    assert st["overlap_at_centre_entry"] == pytest.approx(0.7, abs=0.02)

    use(env, "overlap")
    obs, _ = env.reset(seed=1, options={"box": {"x": TX + 0.08, "y": 0.0, "yaw": 90.0}})
    env.ecfg["max_steps"], saved = 12, env.ecfg["max_steps"]
    try:
        for _ in range(12):
            obs, r, te, tr, info = env.step(STILL)
            assert not te                                                          # never a success under the overlap rule
    finally:
        env.ecfg["max_steps"] = saved
    assert tr and info["episode_stats"]["reason"] == "timeout"
    st = info["episode_stats"]
    assert st["success_centre"] and st["success_centre_step"] == 5                  # the centre rule fired (and did not end it)
    assert not st["success_overlap"] and st["success_rule"] == "overlap"


def test_overlap_rule_succeeds_when_deep_enough_and_respects_the_hold(env):
    use(env, "overlap")
    ep = hold(env, TX + 0.06, 0.0)                                                  # 90% in
    assert [e[1] for e in ep][:5] == [False, False, False, False, True]
    st = ep[4][2]["episode_stats"]
    assert st["reason"] == "success" and st["steps"] == 5
    assert st["success_overlap"] and st["success_overlap_step"] == 5 and st["success_centre"] and st["success_centre_step"] == 5
    assert st["final_overlap"] == pytest.approx(0.9, abs=0.02)
    use(env, "centre")
    ep = hold(env, TX + 0.06, 0.0)
    st = ep[-1][2]["episode_stats"]
    assert st["reason"] == "success" and st["steps"] == 5 and st["success_overlap"] and st["success_centre"]


def test_turned_box_fails_the_yaw_check_under_both_rules(env):
    for rule in ("centre", "overlap"):
        use(env, rule)
        ep = hold(env, TX, 0.0, yaw=90.0 + 40.0, n=8)                               # 40 degrees off: over the 15 degree tolerance
        assert len(ep) == 8 and not any(e[1] for e in ep)                           # fully inside, held 1.6 s, still no success


def test_no_overlap_reward_for_a_box_that_does_not_move(env):
    use(env, "overlap", w=8.0)
    for x in (TX + 0.08, TX + 0.30):                                               # half in and far out
        ep = hold(env, x, 0.0, n=4)
        assert all(abs(e[2]["terms"]["overlap"]) < 1e-9 for e in ep)               # including the very first step


def test_overlap_reward_telescopes_over_a_real_episode(env):
    use(env, "overlap", w=8.0)
    obs, _ = env.reset(seed=3, options={"box": {"x": 0.35, "y": 0.0, "yaw": 90.0}})
    o0, act = env.state["overlap"], baseline("push_forward", env)
    total = 0.0
    for _ in range(45):
        obs, r, te, tr, info = env.step(act(obs))
        total += info["terms"]["overlap"]
        if te or tr:
            break
    assert total == pytest.approx(8.0 * (env.state["overlap"] - o0), abs=1e-9)
    assert env.stats["terms"]["overlap"] == pytest.approx(total)


def test_old_centre_rule_and_w_overlap_zero_leave_the_reward_alone(env):
    a = use(env, "centre", 0.0)
    ep = hold(a, TX + 0.08, 0.0)
    assert all(e[2]["terms"]["overlap"] == 0.0 for e in ep)
    assert ep[-1][2]["episode_stats"]["terms"]["overlap"] == 0.0


# ── older configs reproduce their episodes ───────────────────────────────────

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "runs", "d2-heavybox-h1", "s2", "best.zip")


@pytest.mark.skipif(not os.path.exists(POLICY), reason="runs/d2-heavybox-h1/s2/best.zip missing (scripts/get_policies.sh)")
def test_old_configs_give_identical_episodes():
    """h1 seed 2 on its own config (20 episodes), the default config and the light-box config (5 each), recorded before the
    overlap change: reason, steps, return, shares, final distance and yaw are exactly the same afterwards."""
    sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))
    import h3_fixture as F
    import json
    want = json.load(open(os.path.join(ROOT, F.FIXTURE)))["cases"]
    for name in F.CASES:
        got = F.run_case(name)
        assert len(got) == len(want[name])
        for g, w in zip(got, want[name]):
            assert {f: g[f] for f in F.FIELDS} == {f: w[f] for f in F.FIELDS}, (name, w["id"])
