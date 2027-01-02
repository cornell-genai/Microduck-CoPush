"""m1 (Stage 3, mixed 2 and 3 duck training, exploratory): its config is l1's with rl.mixed_teams only; the 2-duck group is
the 2-duck 14 cm task; the mixed vector env lays the groups end to end; the rule is scored as the plan wrote it."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("stable_baselines3")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

from copush.config import load_config  # noqa: E402
from copush.decentral import MixedDuckVecEnv, team_cfg  # noqa: E402
from copush.experiments import load_stage  # noqa: E402
import run_g1_neighbours as G  # noqa: E402
import run_m1_mixed as M  # noqa: E402
import m1_report  # noqa: E402

L1_CONFIG = "experiments/stage3-scaling/decentralized/l1-learnable/config-a.yaml"
N2A = "experiments/stage3-scaling/configs/variants/n2-a.yaml"


def _flat(d, p=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, f"{p}{k}.") if isinstance(v, dict) else {f"{p}{k}": v})
    return out


def test_mixed_teams_is_off_by_default():
    assert load_config()["rl"]["mixed_teams"] is None


def test_training_config_is_l1s_with_mixed_teams_only():
    m_stage, m = load_stage(M.CONFIG)
    l_stage, l1 = load_stage(L1_CONFIG)
    a, b = _flat(m), _flat(l1)
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"rl.mixed_teams"}
    for k in ("warm_start", "steps", "checkpoint_every", "keep_checkpoints", "max_videos", "widen", "early_stop", "check_set"):
        assert m_stage[k] == l_stage[k], k
    groups = m["rl"]["mixed_teams"]
    assert [g["n_envs"] for g in groups] == [4, 4] and sum(g["n_envs"] for g in groups) == l1["ppo"]["n_envs"]
    assert tuple(m_stage["m1"]["legs"]) == M.LEGS and M.LEGS[-1] == M.FINAL == 998400 and all(s % M.UPDATE == 0 for s in M.LEGS)
    assert M.UPDATE == m["ppo"]["n_steps"] * (4 * 3 + 4 * 2) == m_stage["m1"]["update_duck_steps"]
    assert M.sim_steps(M.FINAL) == 399360 and M.SIM_PER_UPDATE == m["ppo"]["n_steps"] * 8


def test_the_two_groups_are_l1s_task_and_the_2_duck_14_cm_task():
    _, m = load_stage(M.CONFIG)
    _, l1 = load_stage(L1_CONFIG)
    _, n2 = load_stage(N2A)
    three, two = (team_cfg(m, g) for g in m["rl"]["mixed_teams"])
    assert "mixed_teams" not in three["rl"] and "mixed_teams" not in two["rl"]
    a, b = _flat(three), _flat(l1)
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == set()                       # the 3-duck group is l1's task exactly
    for k in ("n_ducks", "max_steps", "contact_spacing", "contact_setback", "box_start", "stand_still"):
        assert two["env"][k] == n2["env"][k], k
    assert two["box"]["mass"] == n2["box"]["mass"] == 0.6 and two["box"]["size"] == n2["box"]["size"] and two["target"]["size"] == n2["target"]["size"]
    for k in ("version", "w_overlap", "success_rule", "success_overlap"):
        assert two["reward"][k] == n2["reward"][k], k
    from copush.config import effective_reward
    assert two["reward"]["time_penalty_total"] / two["env"]["max_steps"] == pytest.approx(effective_reward(n2)["time_penalty"], abs=1e-6)
    assert two["obs"] == l1["obs"] and two["controller"] == l1["controller"] and two["start_noise"] == l1["start_noise"]


class _Fake:
    """A stand-in for one DuckVecEnv: n entries, observations filled with its tag."""

    def __init__(self, n, tag):
        from gymnasium import spaces
        self.num_envs, self.tag, self.got = n, tag, None
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(60,), dtype=np.float32)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)

    def reset(self):
        return np.full((self.num_envs, 60), self.tag, dtype=np.float32)

    def step_async(self, a):
        self.got = np.asarray(a)

    def step_wait(self):
        return (np.full((self.num_envs, 60), self.tag, dtype=np.float32), np.full(self.num_envs, float(self.tag)),
                np.zeros(self.num_envs, dtype=bool), [{"tag": self.tag} for _ in range(self.num_envs)])

    def env_method(self, name, *args, indices=None, **kw):
        return [(self.tag, name, indices)]

    def seed(self, seed=None):
        return [seed]

    def close(self):
        pass


def test_mixed_vec_env_lays_the_groups_end_to_end():
    three, two = _Fake(12, 3), _Fake(8, 2)
    v = MixedDuckVecEnv([three, two])
    assert v.num_envs == 20 and v.reset().shape == (20, 60)
    acts = np.arange(40, dtype=np.float32).reshape(20, 2)
    v.step_async(acts)
    assert np.array_equal(three.got, acts[:12]) and np.array_equal(two.got, acts[12:])
    obs, rew, done, infos = v.step_wait()
    assert obs.shape == (20, 60) and list(rew) == [3.0] * 12 + [2.0] * 8 and len(infos) == 20 and infos[12]["tag"] == 2
    assert v.env_method("set_box_range", 1.0) == [(3, "set_box_range", None), (2, "set_box_range", None)]
    assert v.env_method("x", indices=[13]) == [(2, "x", [1])]
    assert v.seed(5) == [5, 1005]


def test_mixed_vec_env_refuses_different_observation_sizes():
    from gymnasium import spaces
    other = _Fake(8, 2)
    other.observation_space = spaces.Box(-np.inf, np.inf, shape=(76,), dtype=np.float32)
    with pytest.raises(ValueError):
        MixedDuckVecEnv([_Fake(12, 3), other])


def _s(coop2=0, head3=0):
    return {2: {"coop": coop2}, 3: {"bins": {G.HEADLINE: {"coop": head3}}}}


def test_rule_is_scored_as_the_plan_wrote_it():
    base = {"n1s1": _s(120, 44), "l1s1_1M": _s(48, 64), "l1s2_1M": _s(83, 49)}
    f = ["s1_998400", "s2_998400"]
    r = m1_report.score(dict(base, s1_998400=_s(110, 49), s2_998400=_s(130, 70)), f)
    assert (r["bar_2_ducks"], r["bar_3_ducks"], r["a"], r["b"]) == (110, 49, True, True)        # equal counts pass both parts
    assert r["answer"] == "mixing holds 2 ducks at l1's 3-duck level" and not r["above_l1_both"]
    r = m1_report.score(dict(base, s1_998400=_s(115, 48), s2_998400=_s(130, 70)), f)
    assert r["a"] and not r["b"] and r["answer"] == "mixing holds 2 ducks, but 3 ducks is below l1"
    r = m1_report.score(dict(base, s1_998400=_s(109, 70), s2_998400=_s(130, 70)), f)
    assert not r["a"] and r["answer"] == "the 2-duck loss is not avoided by mixing"                # one seed short is enough
    r = m1_report.score(dict(base, s1_998400=_s(120, 65), s2_998400=_s(120, 66)), f)
    assert r["above_l1_both"]
