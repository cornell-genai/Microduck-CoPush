"""Neighbour information for the per-duck controller (copush.neighbours, Stage 3 g1): off by default and then nothing about
teammates is in the observation; the input size is the same for 1, 2 and 3 ducks; the warm start gives exactly the old
policy's actions; switching it on does not change an episode. Needs the RL overlay."""
from __future__ import annotations

import math
import os
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("stable_baselines3")

import numpy as np  # noqa: E402

from copush.config import load_config, policy_path  # noqa: E402
from copush import neighbours as NB  # noqa: E402

HAVE_POLICIES = all(os.path.exists(policy_path(load_config(), n)) for n in ("velstand", "shoepush"))
needs_sim = pytest.mark.skipif(not HAVE_POLICIES, reason="policies missing (scripts/fetch_policies.sh)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))
CONFIGS = {1: "experiments/stage3-scaling/configs/variants/n1-a.yaml", 2: "experiments/stage3-scaling/configs/variants/n2-a.yaml",
           3: "experiments/stage3-scaling/configs/variants/n3-a.yaml"}


def _cfg(n, on):
    from copush.experiments import load_stage
    _, cfg = load_stage(CONFIGS[n])
    cfg["obs"] = {"history_steps": 4, "neighbours": {"enabled": on}}
    return cfg


def _state(ducks, box_yaw=math.pi / 2):
    st = {"box": {"position": (1.0, 0.0), "yaw": box_yaw}, "contact": {}}
    for name, (x, y, yaw, v, touching) in ducks.items():
        st[name] = {"position": (x, y), "yaw": yaw, "velocity": v}
        st["contact"][name] = {"in_contact": touching}
    return st


def test_default_is_off_and_settings_fill_in_the_defaults():
    assert load_config()["obs"]["neighbours"]["enabled"] is False and NB.settings(load_config()) is None
    s = NB.settings({"obs": {"neighbours": {"enabled": True}}})
    assert (s["slots"], s["pos_noise_m"], s["heading_noise_deg"], s["delay_steps"]) == (2, 0.02, 5.0, 1)
    assert NB.nb_dim(s) == 16 and NB.nb_dim(None) == 0
    with pytest.raises(ValueError):
        NB.settings({"obs": {"neighbours": {"enabled": True, "delay_steps": 3}}})


def test_view_is_relative_to_the_listener_nearest_first_and_empty_without_teammates():
    # the box's long side lies along world y (yaw 90 degrees); the ducks stand behind it (smaller x), facing +x
    st = _state({"duck_a": (0.8, 0.2, 0.0, (0.1, 0.0), True), "duck_b": (0.8, 0.0, 0.0, (0.0, 0.0), False),
                 "duck_c": (0.75, -0.2, math.pi / 2, (0.0, 0.05), True)})
    quiet = {"slots": 2, "pos_noise_m": 0.0, "heading_noise_deg": 0.0, "delay_steps": 1}
    heard = NB.broadcasts(st, ("duck_a", "duck_b", "duck_c"), quiet, np.random.default_rng(0))
    b = NB.neighbour_view(st, "duck_b", heard, 2).reshape(2, 8)
    assert b[:, 0].tolist() == [1.0, 1.0]
    left = b[b[:, 1] > 0][0]                               # duck_a: 20 cm to duck_b's left, level with it, same heading, moving forward
    assert left == pytest.approx([1, 0.2, 0.0, 0.0, 1.0, 0.0, 0.1, 1.0], abs=1e-6)
    right = b[b[:, 1] < 0][0]                              # duck_c: 20 cm to the right, 5 cm further back, turned 90 degrees left
    assert right == pytest.approx([1, -0.2, -0.05, 1.0, 0.0, 0.05, 0.0, 1.0], abs=1e-6)
    a = NB.neighbour_view(st, "duck_a", heard, 2).reshape(2, 8)
    assert a[0, 1] == pytest.approx(-0.2) and a[1, 1] == pytest.approx(-0.4)          # nearest first
    solo = _state({"duck_a": (0.8, 0.0, 0.0, (0.0, 0.0), True)})
    assert not NB.neighbour_view(solo, "duck_a", NB.broadcasts(solo, ("duck_a",), quiet, np.random.default_rng(0)), 2).any()
    pair = _state({"duck_a": (0.8, 0.1, 0.0, (0.0, 0.0), True), "duck_b": (0.8, -0.1, 0.0, (0.0, 0.0), True)})
    p = NB.neighbour_view(pair, "duck_a", NB.broadcasts(pair, ("duck_a", "duck_b"), quiet, np.random.default_rng(0)), 2).reshape(2, 8)
    assert p[0, 0] == 1.0 and not p[1].any()


def test_messages_are_one_step_old_and_noisy():
    ducks = ("duck_a", "duck_b")
    old = _state({"duck_a": (0.8, 0.1, 0.0, (0.0, 0.0), True), "duck_b": (0.8, -0.1, 0.0, (0.0, 0.0), True)})
    now = _state({"duck_a": (0.8, 0.1, 0.0, (0.0, 0.0), True), "duck_b": (0.9, -0.1, 0.0, (0.0, 0.0), True)})
    quiet = {"slots": 2, "pos_noise_m": 0.0, "heading_noise_deg": 0.0, "delay_steps": 1}
    assert NB.sense(now, old, ducks, quiet, np.random.default_rng(0))["duck_a"][2] == pytest.approx(0.0)      # where duck_b was
    assert NB.sense(now, None, ducks, quiet, np.random.default_rng(0))["duck_a"][2] == pytest.approx(0.1)     # at reset: now
    assert NB.sense(now, old, ducks, dict(quiet, delay_steps=0), np.random.default_rng(0))["duck_a"][2] == pytest.approx(0.1)
    noisy = {"slots": 2, "pos_noise_m": 0.02, "heading_noise_deg": 5.0, "delay_steps": 1}
    rng = np.random.default_rng(1)
    x = np.array([NB.sense(now, old, ducks, noisy, rng)["duck_a"][:5] for _ in range(4000)])
    assert x[:, 1].std() == pytest.approx(0.02, rel=0.1) and x[:, 2].std() == pytest.approx(0.02, rel=0.1)
    assert np.degrees(np.arctan2(x[:, 3], x[:, 4])).std() == pytest.approx(5.0, rel=0.1)


def test_warm_start_gives_exactly_the_old_actions_and_values(tmp_path):
    import gymnasium as gym
    import torch as th
    from gymnasium import spaces
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv

    class Own(gym.Env):
        observation_space = spaces.Box(-np.inf, np.inf, shape=(60,), dtype=np.float32)
        action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)

        def reset(self, *, seed=None, options=None):
            return np.zeros(60, dtype=np.float32), {}

        def step(self, action):
            return np.zeros(60, dtype=np.float32), 0.0, False, False, {}

    old = PPO("MlpPolicy", DummyVecEnv([Own]), n_steps=16, batch_size=16, seed=3, device="cpu")
    old.save(str(tmp_path / "old.zip"))
    info = NB.warm_start(str(tmp_path / "old.zip"), str(tmp_path / "new.zip"))
    assert info["obs_dim"] == 76 and info["own_dim"] == 60 and info["new_parameters"] > 0
    new = PPO.load(str(tmp_path / "new.zip"), device="cpu")
    assert type(new.policy).__name__ == "NeighbourPolicy" and new.observation_space.shape == (76,)
    assert (new.n_steps, new.batch_size, new.gamma, new.ent_coef) == (old.n_steps, old.batch_size, old.gamma, old.ent_coef)
    rng = np.random.default_rng(0)
    own = rng.normal(size=(500, 60)).astype(np.float32)
    nb = rng.normal(size=(500, 16)).astype(np.float32)
    nb[:, 0], nb[:, 8] = rng.integers(0, 2, 500), rng.integers(0, 2, 500)            # every mix of present and absent slots
    full = np.concatenate([own, nb], axis=1)
    assert np.array_equal(old.predict(own, deterministic=True)[0], new.predict(full, deterministic=True)[0])
    with th.no_grad():
        assert th.equal(old.policy.predict_values(th.as_tensor(own)), new.policy.predict_values(th.as_tensor(full)))
        # and the teammate branch is alive: its pooled output is not zero, only the two layers after it are
        _, pooled = new.policy.mlp_extractor.split(th.as_tensor(full))
        assert float(pooled.abs().max()) > 0 and not new.policy.mlp_extractor.nb_pi.weight.any()


@needs_sim
@pytest.mark.parametrize("n", [1, 2, 3])
def test_input_size_is_the_same_for_one_two_and_three_ducks_and_nothing_leaks_when_off(n):
    from copush.decentral import DuckPairEnv
    off, on = DuckPairEnv(_cfg(n, False)), DuckPairEnv(_cfg(n, True))
    try:
        assert off.observation_space.shape == (n, 60) and on.observation_space.shape == (n, 76)
        a, _ = off.reset(seed=5)
        b, _ = on.reset(seed=5)
        assert "neighbours" not in off.env.state and a.shape == (n, 60) and b.shape == (n, 76)
        assert np.array_equal(a, b[:, :60])                                       # the own view is untouched
        present = b[:, 60:].reshape(n, 2, 8)[:, :, 0]
        assert present.sum(axis=1).tolist() == [min(n - 1, 2)] * n               # 0, 1 or 2 teammates heard; the rest is zero
        assert not b[:, 60:].reshape(n, 2, 8)[present == 0].any()
    finally:
        off.close()
        on.close()


@needs_sim
def test_switching_it_on_does_not_change_the_episode():
    from copush.decentral import DuckPairEnv
    off, on = DuckPairEnv(_cfg(3, False)), DuckPairEnv(_cfg(3, True))
    try:
        a, _ = off.reset(seed=11)
        b, _ = on.reset(seed=11)
        rng = np.random.default_rng(2)
        for _ in range(12):
            act = rng.uniform(-1, 1, size=(3, 2)).astype(np.float32)
            a, ra, ta, ca, _ = off.step(act)
            b, rb, tb, cb, _ = on.step(act)
            assert np.array_equal(a, b[:, :60]) and ra == rb and (ta, ca) == (tb, cb)
            if ta or ca:
                break
        assert b[:, 60:].any()
    finally:
        off.close()
        on.close()
