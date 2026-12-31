"""h2 mass range: the step limit by mass, the per-episode time penalty, reset options, the set files, the config.

The default / h1 / light-box episodes below were computed at the commit BEFORE these settings existed (same action rule, same
seeds): the reward and observation hash, the return and the ending must stay exactly as they were.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os

import numpy as np
import pytest

from copush.config import effective_reward, load_config
from copush.experiments import load_stage, load_test_set, target_entry_m
from copush.massrange import H2_POINTS, limit_for_mass, stratified_masses

H1 = "experiments/d2-heavybox/h1-heavy-finetune.yaml"
H2 = "experiments/d2-heavybox/h2-mass-range.yaml"
SPEEDS = "experiments/d2-heavybox/h2-mass-range/results/speeds_perturbed.json"
SETS = {"checks": ("stage1_massrange_checks", "stage1_heavy_checks"),
        "clean": ("stage1_massrange_clean_200", "stage1_heavy_clean_200"),
        "L2": ("stage1_massrange_L2_200", "stage1_heavy_L2_200")}
TABLE = [[0.50, 101], [0.55, 109], [0.60, 126], [0.65, 156], [0.70, 173]]


# ── the limit function ───────────────────────────────────────────────────────

def test_h2_table_is_the_measured_one():
    assert H2_POINTS == TABLE
    sp = json.load(open(os.path.join(os.path.dirname(__file__), "..", SPEEDS)))
    reach = {e["mass"]: e["N2"]["mean_reach_1.04"] for e in sp["per_mass"]}
    for m, steps in TABLE:
        assert steps == math.ceil(reach[m]), (m, reach[m])                  # the points are the measured steps, rounded UP


def test_limit_at_the_points_and_clamped():
    for m, steps in TABLE:
        assert limit_for_mass(TABLE, m) == steps
    assert limit_for_mass(TABLE, 0.30) == 101 and limit_for_mass(TABLE, 0.499) == 101
    assert limit_for_mass(TABLE, 0.80) == 173 and limit_for_mass(TABLE, 5.0) == 173


def test_limit_interpolates_and_rounds_up():
    assert limit_for_mass(TABLE, 0.525) == 105                              # 101 + 8 * 0.5 = 105 exactly: no extra step
    assert limit_for_mass(TABLE, 0.575) == 118                              # 109 + 17 * 0.5 = 117.5 -> 118
    assert limit_for_mass(TABLE, 0.5001) == 102                             # 101.016 -> 102
    assert limit_for_mass(TABLE, 0.6999) == 173                             # 172.99 -> 173
    assert limit_for_mass(TABLE, 0.62) == math.ceil(126 + 30 * 0.4)         # 138
    ms = np.linspace(0.5, 0.7, 401)
    ls = [limit_for_mass(TABLE, m) for m in ms]
    assert all(b >= a for a, b in zip(ls, ls[1:]))                          # never shorter for a heavier box


def test_limit_rejects_bad_points():
    with pytest.raises(ValueError):
        limit_for_mass([[0.6, 100], [0.5, 90]], 0.55)
    with pytest.raises(ValueError):
        limit_for_mass([[0.5, 0]], 0.5)


def test_stratified_masses():
    m = stratified_masses(200, 0.5, 0.7, 20261201)
    assert len(m) == 200 and min(m) >= 0.5 and max(m) <= 0.7
    assert m == stratified_masses(200, 0.5, 0.7, 20261201) and m != stratified_masses(200, 0.5, 0.7, 20261202)
    slices = sorted(min(199, int((x - 0.5) / 0.2 * 200)) for x in m)
    assert max(b - a for a, b in zip(slices, slices[1:])) <= 3             # one mass in each slice (up to rounding): no big gaps


# ── the env ──────────────────────────────────────────────────────────────────

def _obs_hash_run(env, seed, options):
    rng = np.random.default_rng(seed)
    obs, _ = env.reset(seed=seed, options=options)
    h = hashlib.sha256(obs.tobytes()).hexdigest()[:12]
    while True:
        a = np.clip(np.array([0.8, 0, 0.8, 0], dtype=np.float32) + 0.3 * rng.standard_normal(4).astype(np.float32), -1, 1)
        obs, r, te, tr, info = env.step(a)
        h = hashlib.sha256((h + repr(float(r))).encode() + obs.tobytes()).hexdigest()[:12]
        if te or tr:
            return h, env.ret, env.steps, info["episode_stats"]


@pytest.fixture(scope="module")
def starts():
    return load_test_set("experiments/test_sets/stage1_heavy_checks.json")["starts"]


@pytest.fixture(scope="module")
def env_h2():
    from copush.env import CoPushEnv
    env = CoPushEnv(load_stage(H2)[1], split="eval")
    yield env
    env.close()


def test_defaults_are_off_and_unchanged(starts):
    """Default config, h1 and the light box: identical episodes to the commit before the new settings (obs + reward hash, return,
    steps, ending, mass). The new stats keys exist and report the config's own values."""
    from copush.env import CoPushEnv
    from copush.config import LIGHT_BOX_PATH
    d, h1, light = load_config(), load_stage(H1)[1], load_config(LIGHT_BOX_PATH)
    for c in (d, h1, light):
        assert c["env"]["max_steps_by_mass"] is None and c["reward"]["time_penalty_total"] is None
    # the "default" episode was recorded when the centre rule was the default; since 2026-12-08 the default is the 80%
    # overlap rule, so the case pins the centre rule and checks the default apart from it
    assert d["reward"]["success_rule"] == "overlap"
    d = {**d, "reward": {**d["reward"], "success_rule": "centre"}}
    cases = [("default", d, 20000, {"box": starts[0]}, "db84c25569c0", 12.255215351656993, 36, "success", 0.6, 130, 0.023077),
             ("light", light, 20000, {"box": starts[0]}, "cc9227ed66ed", 12.763329050566469, 21, "success", 0.15, 100, 0.03),
             ("h1", h1, 7, None, "afccff117558", -8.359829605808097, 130, "timeout", 0.6, 130, 0.023077)]
    for name, cfg, seed, opts, hh, ret, steps, reason, mass, limit, tp in cases:
        env = CoPushEnv(cfg, split="eval")
        h, r, n, es = _obs_hash_run(env, seed, opts)
        env.close()
        assert (h, r, n, es["reason"]) == (hh, ret, steps, reason), name
        assert (es["mass"], es["max_steps"]) == (mass, limit) and es["time_penalty"] == tp, name


def test_old_mass_range_behaviour_kept(starts):
    """box.mass_range with an explicit box pose and no "mass" option: the mass is still drawn (as before); an explicit mass wins."""
    from copush.env import CoPushEnv
    cfg = load_stage(H1)[1]
    cfg["box"]["mass_range"] = [0.4, 0.8]
    env = CoPushEnv(cfg, split="eval")
    h, r, n, es = _obs_hash_run(env, 20000, {"box": starts[0]})
    assert (h, r, n) == ("96b407f90d60", -3.0985322879769632, 130) and es["mass"] == pytest.approx(0.6107157707923483)   # as before
    _, _, _, es = _obs_hash_run(env, 7, None)
    assert es["mass"] == pytest.approx(0.49008287596) and es["max_steps"] == 130      # drawn, fixed limit (no table)
    env.reset(seed=7, options={"box": starts[0], "mass": 0.45})
    assert env.cfg["box"]["mass"] == 0.45 and env.sim.m.body_mass[env.sim.box_body] == pytest.approx(0.45)
    env.reset(seed=7, options={"box": starts[0]})
    assert 0.4 <= env.cfg["box"]["mass"] <= 0.8 and env.cfg["box"]["mass"] != 0.45
    env.close()


def test_reset_options_mass_and_limit(env_h2, starts):
    env = env_h2
    for m, L in ((0.50, 101), (0.55, 109), (0.60, 126), (0.65, 156), (0.70, 173), (0.5237, 105), (0.6851, 168)):
        env.reset(seed=3, options={"box": starts[1], "mass": m})
        assert env.cfg["box"]["mass"] == m and env.sim.m.body_mass[env.sim.box_body] == pytest.approx(m)
        assert env.max_steps == L == limit_for_mass(TABLE, m)
        assert env.task.c["time_penalty"] * env.max_steps == pytest.approx(3.0)       # a full-length episode costs 3 at every mass
    env.reset(seed=3, options={"box": starts[1], "mass": 0.55, "max_steps": 40})
    assert env.max_steps == 40 and env.task.c["time_penalty"] == pytest.approx(3 / 40)
    assert env.cfg["box"]["mass"] == 0.55


def test_training_style_reset_draws_mass_and_limit(env_h2):
    """No options (what the training vec env does): a new mass in [0.50, 0.70] each episode, and the limit follows it."""
    env = env_h2
    seen = []
    for s in range(30, 42):
        env.reset(seed=s)
        m = env.cfg["box"]["mass"]
        assert 0.5 <= m <= 0.7 and env.max_steps == limit_for_mass(TABLE, m)
        assert env.task.c["time_penalty"] * env.max_steps == pytest.approx(3.0)
        seen.append(m)
    assert len(set(seen)) == len(seen) and max(seen) - min(seen) > 0.05


def test_truncation_uses_the_episode_limit_and_stats_record_it(env_h2, starts):
    env = env_h2
    env.reset(seed=11, options={"box": starts[1], "mass": 0.50})
    zero = np.array([-1.0, 0.0, -1.0, 0.0], dtype=np.float32)                      # both ducks stand still: nothing ends the episode early
    for k in range(101):
        _, _, te, tr, info = env.step(zero)
        assert not (te or tr) or k == 100
    assert tr and not te and info["reason"] == "timeout"
    es = info["episode_stats"]
    assert (es["steps"], es["max_steps"], es["mass"]) == (101, 101, 0.5) and es["time_penalty"] == pytest.approx(3 / 101)
    assert es["return"] == pytest.approx(env.ret)


def test_observation_does_not_include_mass_or_steps_left():
    from copush.decentral import OWN_NAMES, PARTNER_NAMES
    from copush.env import OBS_NAMES
    assert not any(("mass" in n or "step" in n or "limit" in n or "time" in n) for n in OBS_NAMES + OWN_NAMES + PARTNER_NAMES)
    assert len(OWN_NAMES + PARTNER_NAMES) == 19                                    # the D2 observation of h1 and the warm start


# ── the config ───────────────────────────────────────────────────────────────

def _flat(d, p=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, p + k + ".") if isinstance(v, dict) else {p + k: v})
    return out


def test_h2_differs_from_h1_only_in_the_intended_keys():
    h1, h2 = _flat(load_stage(H1)[1]), _flat(load_stage(H2)[1])
    diff = {k for k in set(h1) | set(h2) if h1.get(k) != h2.get(k)}
    assert diff == {"box.mass_range", "env.max_steps_by_mass", "reward.version", "reward.time_penalty_total",
                    "reward_versions.v1.1-tmass.fall_min_down_s", "reward_versions.v1.1-tmass.w_yaw",
                    "reward_versions.v1.1-tmass.box_fail_penalty", "reward_versions.v1.1-tmass.time_penalty"}
    c = load_stage(H2)[1]
    assert c["box"]["mass_range"] == [0.50, 0.70] and c["env"]["max_steps_by_mass"] == TABLE
    assert c["reward"]["time_penalty_total"] == 3.0 and c["env"]["randomize"] is False
    r1, r2 = effective_reward(load_stage(H1)[1]), effective_reward(c)
    assert {k: v for k, v in r1.items() if k not in ("version", "time_penalty_total")} == \
           {k: v for k, v in r2.items() if k not in ("version", "time_penalty_total")}      # the other reward terms are h1's
    assert load_stage(H2)[0]["warm_start"] == "runs/d2-heavybox-h1/s2/best.zip"
    assert load_stage(H2)[0]["h2"]["seeds"] == [1, 2, 3] and load_stage(H2)[0]["steps"] == load_stage(H1)[0]["steps"]


def test_copy_box_task_carries_the_new_settings_and_leaves_h1_alone():
    from copush.experiments import copy_box_task
    c = copy_box_task(load_stage("experiments/d2-rendezvous/config.yaml")[1], load_stage(H2)[1])
    assert c["env"]["max_steps_by_mass"] == TABLE and c["reward"]["time_penalty_total"] == 3.0 and c["reward"]["version"] == "v1.1-tmass"
    c = copy_box_task(load_stage("experiments/d2-rendezvous/config.yaml")[1], load_stage(H1)[1])
    assert c["env"]["max_steps_by_mass"] is None and c["reward"]["time_penalty_total"] is None and c["env"]["max_steps"] == 130


# ── the set files ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("name", sorted(SETS))
def test_set_file(name):
    new_name, base_name = SETS[name]
    new, base = load_test_set(f"experiments/test_sets/{new_name}.json"), load_test_set(f"experiments/test_sets/{base_name}.json")
    assert new["n"] == len(new["starts"]) == len(base["starts"]) == 200
    assert new["max_steps_by_mass"] == TABLE and new["mass_range"] == [0.5, 0.7] and isinstance(new["rng_seed"], int)
    assert new["base_set"].endswith(base_name + ".json") and new["config"] == H2
    assert new["episode_seed0"] == base["episode_seed0"] if "episode_seed0" in base else True
    reach = json.load(open(os.path.join(os.path.dirname(__file__), "..", SPEEDS)))["per_mass"][1]["summary_m_per_step"]["50"]["one_mean"] * 101
    size = load_stage(H2)[1]["target"]["size"]
    for s, b in zip(new["starts"], base["starts"]):
        assert {k: v for k, v in s.items() if k not in ("mass", "max_steps")} == b           # same id, same box pose, same episode seed
        assert 0.5 <= s["mass"] <= 0.7 and s["mass"] == round(s["mass"], 3)
        assert s["max_steps"] == limit_for_mass(TABLE, s["mass"])
        assert target_entry_m(s, new["target"], size) > reach > 0.43                         # one duck cannot reach the target alone
    assert sum(new["mass_third_counts"].values()) == 200 and min(new["mass_third_counts"].values()) >= 65
    edges = new["mass_thirds"]
    for t, lo, hi in (("light", edges[0], edges[1]), ("middle", edges[1], edges[2]), ("heavy", edges[2], edges[3])):
        assert new["mass_third_counts"][t] == sum(lo <= s["mass"] < hi or (t == "heavy" and s["mass"] == hi) for s in new["starts"])


def test_clean_and_l2_share_masses_and_poses_and_the_check_set_differs():
    c, l2, ck = (load_test_set(f"experiments/test_sets/{SETS[k][0]}.json") for k in ("clean", "L2", "checks"))
    assert c["starts"] == l2["starts"] and c["rng_seed"] == l2["rng_seed"] != ck["rng_seed"]
    assert [s["mass"] for s in c["starts"]] != [s["mass"] for s in ck["starts"]]


def test_targets_json():
    t = json.load(open(os.path.join(os.path.dirname(__file__), "..", "experiments/d2-heavybox/h2-mass-range/results/targets.json")))
    assert len(t["sets"]) == 3
    for s in t["sets"].values():
        assert set(s["centre_m"]) == set(s["entry_m"]) == {"min", "p10", "p50", "p90", "max"}
        assert sorted(s["per_mass"]) == ["0.50", "0.55", "0.60", "0.65", "0.70"]
        for m, r in s["per_mass"].items():
            assert r["limit_steps"] == limit_for_mass(TABLE, float(m))
            assert r["two_duck_margin_over_p90_centre"] > 0.3 and r["one_duck_reach_m"] < s["entry_m"]["min"]


# ── the run script ───────────────────────────────────────────────────────────

def test_near_duplicate_checkpoints_keep_the_later_one():
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "rl"))
    import run_h2_mass_range as R
    h1_style = [200000, 400000, 401408, 601408, 801408, 1001408, 1201408, 1401408, 1601408, 1801408, 2001408, 2002944]
    kept, dropped = R.dedupe(h1_style)
    assert dropped == [400000, 2001408] and kept == [200000, 401408] + h1_style[3:10] + [2002944]
    assert R.dedupe([200000, 400000]) == ([200000, 400000], [])
    assert R.third_of(0.50, [0.5, 0.5667, 0.6333, 0.7]) == "light" and R.third_of(0.5667, [0.5, 0.5667, 0.6333, 0.7]) == "middle" \
        and R.third_of(0.70, [0.5, 0.5667, 0.6333, 0.7]) == "heavy"
