"""Stage 2 (the no-partner per-duck policy, experiments/stage2-nopartner/n1-distill): the student's view has no partner entries
and stacks 4 views; the history override lets a no-history policy (the h3 teacher) act inside that env; the heavy-box evaluation
scripts take `@own` / `@partner` and `@hist:N` tags; older configs resolve as before (tests/test_overlap.py keeps the episode
fixture). Needs the RL overlay."""
from __future__ import annotations

import copy
import os
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("stable_baselines3")

import numpy as np  # noqa: E402
import yaml  # noqa: E402

from copush.config import load_config, policy_path  # noqa: E402

if not all(os.path.exists(policy_path(load_config(), n)) for n in ("velstand", "shoepush")):
    pytest.skip("policies missing (scripts/fetch_policies.sh)", allow_module_level=True)

from copush.decentral import (DuckPairEnv, OWN_NAMES, PARTNER_NAMES, decentral_action, local_names,  # noqa: E402
                              local_obs, partner_view)
from copush.experiments import load_stage, repo_path  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "rl"))
import run_h1_heavy_finetune as H  # noqa: E402

N1 = "experiments/stage2-nopartner/n1-distill/config.yaml"
H3 = "experiments/d2-heavybox/h3-overlap.yaml"


class Linear:
    """A stand-in policy: predict(obs) = obs @ W for one view or a batch of views (row per duck)."""
    def __init__(self, n, seed=0):
        self.W = np.random.default_rng(seed).normal(size=(n, 2)).astype(np.float32)

    def predict(self, obs, deterministic=True):
        return np.asarray(obs, dtype=np.float32) @ self.W, None


def test_n2_config_is_n1_with_more_long_turns_in_training_and_starts_from_n1_seed_1():
    stage, cfg = load_stage("experiments/stage2-nopartner/n2-turning/config.yaml")
    stage1, n1 = load_stage(N1)
    bs = cfg["env"]["box_start"]
    assert bs["turn_frac"] == 0.30 and bs["turn_min_deg"] == 45.0 and n1["env"]["box_start"]["turn_frac"] == 0.0
    cfg["env"]["box_start"] = dict(bs, turn_frac=0.0)                             # the one change
    for k in ("box", "reward", "reward_versions", "env", "start_noise", "ppo", "target", "obs", "controller", "layouts"):
        assert cfg[k] == n1[k], k
    assert stage["warm_start"] == stage["n2"]["baseline"] == "runs/stage2-nopartner-n1/s1/best.zip"
    assert stage["check_set"] == stage1["check_set"] and stage["steps"] == 1000000


def _moved(st):
    out = copy.deepcopy(st)
    x, y = out["duck_b"]["position"]
    out["duck_b"]["position"] = (x + 0.3, y - 0.2)
    out["duck_b"]["yaw"] += 1.0
    return out


def test_n1_config_is_h3_with_no_partner_view_and_four_stacked_views():
    stage, cfg = load_stage(N1)
    _, h3 = load_stage(H3)
    assert partner_view(cfg) is False and cfg["obs"]["history_steps"] == 4
    assert partner_view(h3) is True and h3["obs"]["history_steps"] == 1
    for k in ("box", "reward", "reward_versions", "env", "start_noise", "ppo", "target"):     # the one change is the view
        assert cfg[k] == h3[k], k
    assert stage["warm_start"] == "runs/stage2-nopartner-n1/distill/n1.zip"
    assert stage["steps"] == 2000000 and stage["checkpoint_every"] == 200000 and stage["keep_checkpoints"]
    d = yaml.safe_load(open(repo_path(stage["n1"]["distill"])))
    assert d["teacher"] == stage["n1"]["teacher"] and d["teacher_sha256"] == stage["n1"]["teacher_sha256"]
    assert d["env_config"] == N1 and d["variants"] == {"n1": {"include_partner": False}}
    assert d["teacher_controller"] == {"mode": "decentral", "include_partner": True, "history_steps": 1}
    assert stage["n1"]["teacher_sha256"] == next(p for p in yaml.safe_load(open(repo_path("policies/manifest.json")))["policies"]
                                                 if p["name"] == "d2-push-heavy-h3-s1")["files"][0]["sha256"]


def test_student_view_has_no_partner_entries_and_stacks_four_views():
    cfg = load_stage(N1)[1]
    pair = DuckPairEnv(cfg, False)
    n = len(OWN_NAMES)
    assert pair.observation_space.shape == (2, 4 * n) == (2, 60)
    assert "mate_dx" not in local_names(False) and all(m in local_names(True) for m in PARTNER_NAMES)
    obs, _ = pair.reset(seed=5)
    assert obs.shape == (2, 60) and np.array_equal(obs[0, :n], obs[0, 3 * n:])      # the oldest repeats at the start
    rng = np.random.default_rng(2)
    prev = obs[:, :n]
    for _ in range(5):
        obs, *_ = pair.step(rng.uniform(-1, 1, (2, 2)).astype(np.float32))
        assert np.array_equal(obs[:, n:2 * n], prev)                                # newest first
        prev = obs[:, :n]
    st = pair.env.state
    moved = _moved(st)                                                              # moving the partner changes nothing in the student's view
    assert np.array_equal(local_obs(st, "duck_a", False), local_obs(moved, "duck_a", False))
    assert not np.array_equal(local_obs(st, "duck_a", True, 1), local_obs(moved, "duck_a", True, 1))
    pair.close()


def test_history_override_gives_the_current_views_only():
    cfg = load_stage(N1)[1]
    pair = DuckPairEnv(cfg, False)
    pair.reset(seed=7)
    for _ in range(3):
        pair.step(np.full((2, 2), 0.5, dtype=np.float32))
    st = pair.env.state
    full, one, two = local_obs(st, "duck_a", True), local_obs(st, "duck_a", True, 1), local_obs(st, "duck_a", True, 2)
    k = len(local_names(True))
    assert full.shape == (4 * k,) and one.shape == (k,) and two.shape == (2 * k,)
    assert np.array_equal(one, full[:k]) and np.array_equal(two, full[:2 * k])
    assert np.array_equal(local_obs(st, "duck_b", False, 1), local_obs(st, "duck_b", False)[:len(OWN_NAMES)])
    # a teacher without history acts in the student's env on its own single full view
    teacher = Linear(k)
    a = decentral_action(teacher, st, True, history_n=1)
    per = [teacher.predict(local_obs(st, d, True, 1))[0] for d in ("duck_a", "duck_b")]
    assert a.shape == (4,) and np.allclose(a, np.clip(np.concatenate(per), -1, 1), atol=1e-6)
    with pytest.raises(ValueError):                                                  # a 19-input model cannot take 76 numbers
        decentral_action(teacher, st, True)
    pair.close()


def test_policy_tags_for_the_heavy_box_evaluation_scripts():
    assert H.policy_spec("a.zip") == {"path": "a.zip", "decentral": {"include_partner": True}, "standstill": True}
    assert H.policy_spec("a.zip@partner") == H.policy_spec("a.zip")
    assert H.policy_spec("a.zip@own") == {"path": "a.zip", "decentral": {"include_partner": False}, "standstill": True}
    assert H.policy_spec("a.zip@partner@hist:1")["decentral"] == {"include_partner": True, "history_steps": 1}
    assert H.policy_spec("a.zip@own@hist:4") == {"path": "a.zip", "decentral": {"include_partner": False, "history_steps": 4}, "standstill": True}


def test_evaluation_env_takes_the_stage_history_and_older_stages_keep_one():
    import run_h3_overlap as R
    assert R.set_cfg("check")["obs"]["history_steps"] == 1 and H.set_cfg("heavy_clean")["obs"]["history_steps"] == 1
    c = R.set_cfg("check", N1)
    assert c["obs"]["history_steps"] == 4 and c["reward"]["w_overlap"] == 8.0 and c["reward"]["success_rule"] == "overlap"
    assert c["box"]["mass"] == 0.6 and c["env"]["max_steps"] == 130 and c["env"]["stand_still"]["enabled"]
    assert c["start_noise"] == R.set_cfg("check")["start_noise"]                     # the set's own start noise, as for h3
