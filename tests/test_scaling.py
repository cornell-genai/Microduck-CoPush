"""Stage 3 shared setup: N ducks in the world. Docking spots for any N, the box size and the cooperative metric for N
ducks (equal to the old ones at N = 2), the N-duck configs and set files, and that the two-duck world is unchanged."""
from __future__ import annotations

import glob
import json
import math
import os

import pytest
import yaml

from copush import cooperation as C
from copush.config import load_config
from copush.env import LOG_COLUMNS, OBS_NAMES, action_to_cmd, cmd_to_action, docking_spots, log_columns, obs_names
from copush.experiments import load_stage, load_test_set, repo_path
from copush.sim import ALL_DUCKS, BOX_HALF, DUCKS, LETTER, MAX_DUCKS, box_half, duck_names, n_ducks

BOX = {"x": 0.35, "y": 0.0, "yaw": 90.0}
TARGET = {"x": 0.95, "y": -0.3, "yaw": 90}
SCALING_CONFIGS = sorted(glob.glob(repo_path("experiments/stage3-scaling/configs/n*.yaml")))


# ── names and the two-duck default ───────────────────────────────────────────

def test_duck_names_and_the_two_duck_default():
    assert ALL_DUCKS == ("duck_a", "duck_b", "duck_c", "duck_d", "duck_e") and MAX_DUCKS == 5
    assert DUCKS == ("duck_a", "duck_b") and duck_names(2) == DUCKS and duck_names(5) == ALL_DUCKS
    assert [LETTER[d] for d in ALL_DUCKS] == ["A", "B", "C", "D", "E"]
    assert n_ducks(load_config()) == 2 and n_ducks({}) == 2
    assert n_ducks(load_config(overrides={"env": {"n_ducks": 4}})) == 4
    for bad in (0, 6):
        with pytest.raises(ValueError):
            load_config(overrides={"env": {"n_ducks": bad}})
    for n in (0, 6):
        with pytest.raises(ValueError):
            duck_names(n)


def test_default_config_is_the_two_duck_world_with_the_shoe_push_box():
    c = load_config()
    assert c["env"]["n_ducks"] == 2 and c["box"]["size"] is None
    assert box_half(c) == BOX_HALF == (0.14, 0.05, BOX_HALF[2])
    assert box_half({"box": {"size": [0.48, 0.10, 0.09]}}) == (0.24, 0.05, 0.045)
    with pytest.raises(ValueError):
        load_config(overrides={"box": {"size": [0.3, 0.1]}})
    assert obs_names(DUCKS) == list(OBS_NAMES) and len(OBS_NAMES) == 21
    assert log_columns(DUCKS) == LOG_COLUMNS and "b_vyaw" in LOG_COLUMNS and "c_vx" not in LOG_COLUMNS
    assert len(obs_names(duck_names(3))) == 7 + 7 * 3 and obs_names(duck_names(3))[-7:] == [f"c_{k}" for k in ("dx", "dy", "sin_h", "cos_h", "contact", "shoepush", "speed")]


def test_actions_scale_with_the_number_of_ducks():
    assert action_to_cmd([-1, -1, 1, 1]) == {"A": (0.0, 0.0, -1.5), "B": (0.3, 0.0, 1.5)}
    cm = action_to_cmd([-1, 0, 1, 0, 0, 1])
    assert list(cm) == ["A", "B", "C"] and cm["C"] == (0.15, 0.0, 1.5) and cm["A"] == (0.0, 0.0, 0.0)
    a = cmd_to_action(0.2, 0.0, 0.0, 1.5, 0.3, -1.5)
    assert a.shape == (6,) and a.dtype.name == "float32"
    assert action_to_cmd(a)["C"] == pytest.approx((0.3, 0.0, -1.5))
    with pytest.raises(ValueError):
        action_to_cmd([0, 0, 0])


# ── docking spots ────────────────────────────────────────────────────────────

def _old_two_duck_spots(box, target, setback, spacing, noise=None):
    """The two-duck placement as written before Stage 3 (copush.env.docking_spots at c1f9e55), kept to pin it."""
    b = math.radians(box["yaw"])
    t = (math.cos(b), math.sin(b))
    n = (-math.sin(b), math.cos(b))
    side = 1.0 if (target["x"] - box["x"]) * n[0] + (target["y"] - box["y"]) * n[1] >= 0 else -1.0
    face = (side * n[0], side * n[1])
    yaw = math.degrees(math.atan2(face[1], face[0]))
    half = (spacing + (noise["spacing"] if noise else 0.0)) / 2
    left = (-face[1], face[0])
    sgn = 1.0 if left[0] * t[0] + left[1] * t[1] >= 0 else -1.0
    out = {}
    for duck, k in (("duck_a", +1), ("duck_b", -1)):
        back = setback + (noise["setback"][duck] if noise else 0.0)
        cx, cy = box["x"] - face[0] * back, box["y"] - face[1] * back
        out[duck] = (cx + k * sgn * half * t[0], cy + k * sgn * half * t[1], yaw + (noise["heading"][duck] if noise else 0.0))
    return out


@pytest.mark.parametrize("box", [BOX, {"x": 0.23929, "y": 0.12866, "yaw": 51.25}, {"x": 0.41, "y": -0.1, "yaw": 131.3}, {"x": 0.3, "y": 0.0, "yaw": 270.0}])
@pytest.mark.parametrize("noise", [None, {"spacing": 0.031, "setback": {"duck_a": 0.012, "duck_b": -0.007}, "heading": {"duck_a": 4.5, "duck_b": -9.0}}])
def test_two_duck_docking_is_bit_identical_to_before(box, noise):
    new = docking_spots(box, TARGET, 0.095, 0.20, noise)
    old = _old_two_duck_spots(box, TARGET, 0.095, 0.20, noise)
    assert list(new) == ["duck_a", "duck_b"]
    for d in old:
        assert new[d] == old[d], d                      # exact float equality, not approx: N = 2 reproduces every old episode


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_n_ducks_are_evenly_spaced_centred_and_behind_the_box(n):
    for box in (BOX, {"x": 0.2, "y": 0.1, "yaw": 50.0}, {"x": 0.3, "y": -0.1, "yaw": 140.0}):
        spots = docking_spots(box, TARGET, 0.095, 0.20, n=n)
        assert list(spots) == list(duck_names(n))
        b = math.radians(box["yaw"])
        t = (math.cos(b), math.sin(b))
        pts = [spots[d] for d in spots]
        along = [(x - box["x"]) * t[0] + (y - box["y"]) * t[1] for x, y, _ in pts]
        assert sum(along) == pytest.approx(0.0, abs=1e-9)                       # centred on the box
        gaps = [abs(along[i] - along[i + 1]) for i in range(n - 1)]
        assert all(g == pytest.approx(0.20, abs=1e-9) for g in gaps)             # evenly spaced
        yaw = pts[0][2]
        assert all(p[2] == yaw for p in pts)                                    # all face the push direction
        face = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
        for x, y, _ in pts:                                                     # setback behind the centre, on the far side from the target
            assert (x - box["x"]) * face[0] + (y - box["y"]) * face[1] == pytest.approx(-0.095, abs=1e-9)
        assert (TARGET["x"] - box["x"]) * face[0] + (TARGET["y"] - box["y"]) * face[1] > 0
        # duck A on the left of the push direction, the others to its right
        left = (-face[1], face[0])
        lefts = [(x - box["x"]) * left[0] + (y - box["y"]) * left[1] for x, y, _ in pts]
        assert all(lefts[i] > lefts[i + 1] for i in range(n - 1))


def test_one_duck_stands_on_the_centre_line():
    s = docking_spots(BOX, TARGET, 0.095, 0.20, n=1)
    assert list(s) == ["duck_a"] and s["duck_a"][0] == pytest.approx(0.35 - 0.095) and s["duck_a"][1] == pytest.approx(0.0)


# ── cooperative success for N ducks ──────────────────────────────────────────

def test_threshold_is_one_over_2n_and_unchanged_for_two_ducks():
    cfg = load_config()
    assert C.threshold_of(cfg) == 0.25 == C.threshold_of(cfg, 2)
    for n, want in ((1, 0.5), (3, 1 / 6), (4, 0.125), (5, 0.1)):
        assert C.threshold_of(cfg, n) == pytest.approx(want) and C.threshold_of(cfg, n) == pytest.approx(1 / (2 * n))
    assert C.threshold_of(load_config(overrides={"metrics": {"cooperative_share": 0.4}}), 4) == pytest.approx(0.2)


def test_cooperative_by_shares_equals_the_old_metric_for_two_ducks():
    for a in (0.0, 0.1, 0.2499, 0.25, 0.4, 0.5, 0.75, 0.7501, 1.0):
        sh = {"duck_a": a, "duck_b": 1.0 - a}
        assert C.is_cooperative_shares(True, sh, 0.25) is C.is_cooperative(True, a, 0.25)
        assert C.is_cooperative_shares(False, sh, 0.25) is False
    nan = float("nan")
    assert C.is_cooperative_shares(True, {"duck_a": nan, "duck_b": nan}, 0.25) is False
    assert C.min_share({"duck_a": 0.3, "duck_b": 0.7}) == pytest.approx(0.3) and C.min_share({"duck_a": nan, "duck_b": nan}) is None


def test_cooperative_for_three_ducks_needs_every_duck_at_one_sixth():
    th = C.threshold_of(load_config(), 3)
    assert C.is_cooperative_shares(True, {"duck_a": 0.5, "duck_b": 0.3, "duck_c": 0.2}, th) is True
    assert C.is_cooperative_shares(True, {"duck_a": 0.5, "duck_b": 0.4, "duck_c": 0.1}, th) is False
    assert C.is_cooperative_shares(True, {"duck_a": 1 / 3, "duck_b": 1 / 3, "duck_c": 1 / 3}, th) is True
    assert C.min_share({"duck_a": 0.5, "duck_b": 0.3, "duck_c": 0.2}) == pytest.approx(0.2)
    stats = [{"reason": "success", "n_ducks": 3, "contact_share": {"duck_a": 0.5, "duck_b": 0.3, "duck_c": 0.2},
              "push_share": {"duck_a": 0.5, "duck_b": 0.4, "duck_c": 0.1}, "cooperative_threshold": th}]
    s = C.summarize_stats(stats)
    assert s["cooperative"]["contact"]["k"] == 1 and s["cooperative"]["push"]["k"] == 0


# ── the N-duck configs and set files ─────────────────────────────────────────

@pytest.mark.parametrize("path", SCALING_CONFIGS or [pytest.param(None, marks=pytest.mark.skip("no Stage 3 configs yet"))])
def test_scaling_config_resolves_to_its_scaling_block(path):
    stage, cfg = load_stage(os.path.relpath(path, repo_path(".")))
    sc = stage["scaling"]
    n = sc["n"]
    assert cfg["env"]["n_ducks"] == n == int(os.path.basename(path)[1])
    assert cfg["box"]["mass"] == pytest.approx(sc["mass_kg"]) and cfg["env"]["max_steps"] == sc["step_limit"]
    assert cfg["box"]["size"][0] == pytest.approx(sc["box_length_m"]) and cfg["box"]["size"][1:] == [0.10, 0.09]
    assert cfg["env"]["contact_spacing"] == pytest.approx(sc["spacing_m"])
    assert cfg["target"]["size"] == pytest.approx([sc["box_length_m"] + 0.12, 0.20])           # the 0.28 box has a 0.40 target
    assert cfg["reward"]["success_rule"] == "overlap" and cfg["reward"]["w_overlap"] == 8.0 and cfg["reward"]["success_overlap"] == 0.80
    from copush.config import effective_reward
    r = effective_reward(cfg)
    total = r.get("time_penalty_total") or r["time_penalty"] * sc["step_limit"]
    assert total == pytest.approx(3.0, abs=1e-3)                                                # a full episode costs 3, as h3
    assert cfg["env"]["box_start"]["dx"] == 0.15 and cfg["env"]["box_start"]["dyaw"] == 45.0
    assert cfg["env"]["layout"] == "overnight" and cfg["layouts"]["overnight"]["target"] == TARGET
    if n == 2:                                                                                    # N = 2 is today's box
        assert cfg["box"]["size"] == [0.28, 0.10, 0.09] and sc["spacing_m"] == 0.20


def test_n2_config_is_the_h3_task():
    """The two-duck Stage 3 config resolves to h3's task: same box, step limit, reward, start range, noise and layout."""
    if not SCALING_CONFIGS:
        pytest.skip("no Stage 3 configs yet")
    _, n2 = load_stage("experiments/stage3-scaling/configs/n2.yaml")
    _, h3 = load_stage("experiments/d2-heavybox/h3-overlap.yaml")
    skip = {"size"}
    assert {k: v for k, v in n2["box"].items() if k not in skip} == {k: v for k, v in h3["box"].items() if k not in skip}
    assert n2["box"]["size"] == [0.28, 0.10, 0.09]
    assert {k: v for k, v in n2["env"].items() if k != "n_ducks"} == {k: v for k, v in h3["env"].items() if k != "n_ducks"}
    assert n2["reward"] == h3["reward"] and n2["target"] == h3["target"] and n2["layouts"] == h3["layouts"]
    assert n2["start_noise"] == h3["start_noise"] and n2["obs"] == h3["obs"]


@pytest.mark.parametrize("path", sorted(glob.glob(repo_path("experiments/test_sets/stage3_n*_*.json"))) or
                         [pytest.param(None, marks=pytest.mark.skip("no Stage 3 sets yet"))])
def test_scaling_set_files_load_and_record_their_setup(path):
    doc = load_test_set(path)
    n = doc["n_ducks"]
    assert len(doc["starts"]) == 200 == doc["n"]
    assert {"box", "target", "max_steps", "contact_spacing", "episode_seed0", "filter", "pool", "machine", "start_noise"} <= set(doc)
    assert doc["box"]["size"] and doc["box"]["mass"] > 0 and doc["max_steps"] > 0
    _, cfg = load_stage(doc["config"])
    assert cfg["env"]["n_ducks"] == n and cfg["box"]["mass"] == pytest.approx(doc["box"]["mass"]) and cfg["env"]["max_steps"] == doc["max_steps"]
    ids = [s["id"] for s in doc["starts"]]
    assert len(set(ids)) == 200 and all({"id", "x", "y", "yaw", "dx", "dy", "dyaw"} <= set(s) for s in doc["starts"])
    assert not (set(ids) & set(doc["filter"]["removed_ids"]))
    if "checks" in os.path.basename(path):
        tests = [p for p in glob.glob(repo_path(f"experiments/test_sets/stage3_n{n}_*_200.json"))]
        key = lambda s: (round(s["x"], 3), round(s["y"], 3), round(s["yaw"], 1))                       # noqa: E731
        chk = {key(s) for s in doc["starts"]}
        for t in tests:
            assert not (chk & {key(s) for s in load_test_set(t)["starts"]}), f"{path} shares a pose with {t}"


def test_pose_pool_is_shared_across_n():
    pool = repo_path("experiments/stage3-scaling/results/pose_pool.json")
    sets = sorted(glob.glob(repo_path("experiments/test_sets/stage3_n*_clean_200.json")))
    if not (os.path.exists(pool) and sets):
        pytest.skip("no pool or sets yet")
    poses = {s["id"]: (s["x"], s["y"], s["yaw"]) for s in json.load(open(pool))["pools"]["tests"]["starts"]}
    for p in sets:
        for s in load_test_set(p)["starts"]:
            assert poses[s["id"]] == (s["x"], s["y"], s["yaw"]), p                 # every start is the pool's pose with that id


# ── the simulator with N ducks (needs the RL overlay and the policies) ───────

def _sim_ready():
    try:
        import mujoco  # noqa: F401
        import gymnasium  # noqa: F401
        from copush.config import policy_path
        return all(os.path.exists(policy_path(load_config(), k)) for k in ("velstand", "shoepush"))
    except Exception:                                                                             # noqa: BLE001
        return False


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
@pytest.mark.parametrize("n", [1, 3])
def test_env_with_n_ducks_steps_and_reports_every_duck(n):
    import numpy as np
    from copush.env import CoPushEnv
    cfg = load_config(overrides={"env": {"n_ducks": n, "layout": "overnight", "stand_still": {"enabled": True, "vx_threshold": 0.02}},
                                 "layouts": {"overnight": {"start_mode": "in_contact", "target": {"x": 0.95, "y": -0.3, "yaw": 90}}},
                                 "box": {"size": [0.28 + 0.20 * max(0, n - 2), 0.10, 0.09]}, "obs": {"history_steps": 2}})
    env = CoPushEnv(cfg, split="eval")
    assert env.ducks == duck_names(n) and env.action_space.shape == (2 * n,)
    assert env.observation_space.shape == (2 * (7 + 7 * n),)
    obs, _ = env.reset(seed=10000, options={"box": BOX})
    assert obs.shape == env.observation_space.shape and set(env.state) >= set(duck_names(n))
    a = cmd_to_action(*([0.2, 0.0] * n))
    for _ in range(6):
        obs, r, te, tr, info = env.step(a)
        if te or tr:
            break
    assert set(info["contact_time"]) == set(duck_names(n))
    assert all(info["contact_time"][d] > 0 for d in env.ducks), "every docked duck pushes within the first steps"
    env.ecfg["max_steps"] = 8
    obs, _ = env.reset(seed=10001, options={"box": BOX, "max_steps": 8})
    while True:
        obs, r, te, tr, info = env.step(a)
        if te or tr:
            break
    es = info["episode_stats"]
    assert es["n_ducks"] == n and set(es["contact_share"]) == set(duck_names(n))
    assert es["cooperative_threshold"] == pytest.approx(1 / (2 * n)) and ("min_contact_share" in es)
    with pytest.raises(ValueError):
        env.step(np.zeros(4 if n != 2 else 6, dtype=np.float32))
    env.close()


@pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")
def test_own_view_policy_runs_on_three_ducks_and_d2_view_refuses():
    import numpy as np
    from copush.decentral import DuckPairEnv, DuckVecEnv, decentral_action, local_names, pair_obs
    from stable_baselines3.common.vec_env import DummyVecEnv
    cfg = load_config(overrides={"env": {"n_ducks": 3}, "box": {"size": [0.48, 0.10, 0.09]}})
    pe = DuckPairEnv(cfg, include_partner=False)
    assert pe.observation_space.shape == (3, len(local_names(False))) and pe.action_space.shape == (3, 2)
    obs, _ = pe.reset(seed=3)
    assert obs.shape == (3, len(local_names(False)))
    vec = DuckVecEnv(DummyVecEnv([lambda: pe]))
    assert vec.num_envs == 3 and vec.per_sim == 3
    o = vec.reset()
    assert o.shape == (3, len(local_names(False)))
    o2, rew, done, infos = vec.step(np.zeros((3, 2), dtype=np.float32))
    assert rew.shape == (3,) and len(infos) == 3

    class Lin:
        def predict(self, obs, deterministic=True):
            return np.tanh(np.asarray(obs)[:, :2]), None
    a = decentral_action(Lin(), pe.env.state, False)
    assert a.shape == (6,) and np.allclose(a, np.tanh(pair_obs(pe.env.state, False)[:, :2]).reshape(-1))
    with pytest.raises(ValueError):
        pair_obs(pe.env.state, True)
    with pytest.raises(ValueError):
        DuckPairEnv(cfg, include_partner=True)
    pe.close()


def test_spacing_noise_cannot_push_an_outer_duck_off_a_long_box():
    """The spacing noise widens every gap; with 5 ducks the outer ones would sit 0.56 m from the centre of a 0.88 m box
    (half length 0.44). max_offset clamps them to the box end. Two ducks are never clamped (bit-identical placement)."""
    box = {"x": 0.35, "y": 0.0, "yaw": 90.0}
    noise = {"spacing": 0.08, "setback": {d: 0.0 for d in ALL_DUCKS}, "heading": {d: 0.0 for d in ALL_DUCKS}}
    free = docking_spots(box, TARGET, 0.095, 0.20, noise, n=5)
    clamped = docking_spots(box, TARGET, 0.095, 0.20, noise, n=5, max_offset=0.44)
    along = lambda p: abs(p[1] - box["y"])          # box yaw 90: the long axis is y
    assert max(along(p) for p in free.values()) == pytest.approx(0.56)
    assert max(along(p) for p in clamped.values()) == pytest.approx(0.44)
    assert clamped["duck_c"] == free["duck_c"]      # the middle duck is untouched
    two = docking_spots(box, TARGET, 0.20, 0.20, noise, n=2)
    assert docking_spots(box, TARGET, 0.20, 0.20, noise, n=2, max_offset=0.01) == two


@pytest.mark.parametrize("n", [3, 4, 5])
def test_constant_load_configs_hold_the_measured_limit_and_have_no_start_filter(n):
    """N = 3 to 5 since 2027-01-01: 0.30 kg of box per duck, the step limit of results/limits_constant_load.json
    (straight travel plus turning time, 30% margin), and sets with no N-1 start filter."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "rl"))
    import scaling_setup as S
    sc = S.scaling_block(n)
    assert sc["design"] == "constant_load" and sc["mass_kg"] == pytest.approx(0.30 * n)
    row = next(r for r in S.read_json(S.TURN_LIMITS_FILE)["rows"] if r["n"] == n)
    assert row["step_limit"] == row["config_step_limit"] == sc["step_limit"] == S.n_cfg(n)["env"]["max_steps"]
    want = S.turn_limit(row["speed_all_m_step"], row["entry_p90_m"], row["turn_p90_deg"], row["turn_rate_deg_s"])
    assert want["step_limit"] == row["step_limit"] > want["step_limit_straight_only"]
    for key in S.SETS:
        doc = S.read_json(S.SETS[key].format(n=n))
        assert doc["box"]["mass"] == pytest.approx(0.30 * n) and doc["max_steps"] == sc["step_limit"]
        assert doc["filter"]["rule"].startswith("none") and doc["filter"]["removed_ids"] == [] and len(doc["starts"]) == 200
    assert not S.constant_load(1) and not S.constant_load(2)


def test_turn_limit_formula_on_made_up_numbers():
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "rl"))
    import scaling_setup as S
    r = S.turn_limit(0.010, 0.50, 60.0, 1.5)                 # 50 straight steps; 60 / (1.5 x 0.2) = 200 turning steps
    assert r == {"straight_steps": 50.0, "turning_steps": 200.0, "step_limit": 325, "step_limit_straight_only": 65}
