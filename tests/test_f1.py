"""Stage 3, f1 (experiments/stage3-scaling/decentralized/f1-finetune): the config is n1's with only the team size and the
N = 3 task changed; the pick rule, the decision rule's wording and the step units of scripts/rl/run_f1_finetune.py.
No simulator and no training. Needs the RL overlay."""
from __future__ import annotations

import argparse
import os
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")
pytest.importorskip("stable_baselines3")

from copush.experiments import load_stage  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "rl"))
import run_f1_finetune as F  # noqa: E402
import scaling_setup as S  # noqa: E402

N1 = "experiments/stage2-nopartner/n1-distill/config.yaml"
SHA = "dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e"


def flat(d: dict, p: str = "") -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, p + k + "."))
        else:
            out[p + k] = v
    return out


def diff(a: dict, b: dict) -> dict:
    a, b = flat(a), flat(b)
    return {k: (a.get(k, "<absent>"), b.get(k, "<absent>")) for k in sorted(set(a) | set(b)) if a.get(k, "<absent>") != b.get(k, "<absent>")}


def ctx():
    return F.setup(argparse.Namespace(dry_run=False, workers=1, seeds=None, max_projected_hours=None))


# ── the config ───────────────────────────────────────────────────────────────

def test_config_resolves_to_the_three_duck_task_with_the_own_view():
    _, cfg = load_stage(F.CONFIG)
    assert cfg["env"]["n_ducks"] == 3 and cfg["box"]["mass"] == 0.90 and cfg["env"]["max_steps"] == 365
    assert cfg["box"]["size"] == [0.48, 0.10, 0.09] and cfg["target"]["size"] == [0.60, 0.20]
    assert cfg["controller"] == {"mode": "decentral", "include_partner": False}
    assert cfg["obs"]["history_steps"] == 4
    assert not cfg["env"]["box_start"].get("turn_frac")                       # uniform box starts, as n1
    assert cfg["env"]["stand_still"]["enabled"] is True


def test_the_only_differences_from_n1_are_the_team_size_and_the_n3_task():
    _, f1 = load_stage(F.CONFIG)
    _, n1 = load_stage(N1)
    assert diff(f1, n1) == {"box.mass": (0.9, 0.6), "box.size": ([0.48, 0.1, 0.09], None), "env.max_steps": (365, 130),
                            "env.n_ducks": (3, 2), "reward.time_penalty_total": (3.0, None), "target.size": ([0.6, 0.2], [0.4, 0.2])}
    assert f1["reward"] == dict(n1["reward"], time_penalty_total=3.0)         # the reward is n1's; a full episode still costs 3
    assert f1["reward_versions"] == n1["reward_versions"]
    assert f1["ppo"] == n1["ppo"] and f1["ppo"]["n_envs"] == 8 and f1["ppo"]["learning_rate"] == 0.0003
    assert f1["start_noise"] == n1["start_noise"] == dict(n1["start_noise"], **S.L2_NOISE)      # L2 start noise in training


def test_the_task_is_the_shared_n3_config_and_the_evaluation_env_is_z1s():
    _, f1 = load_stage(F.CONFIG)
    n3 = S.n_cfg(3, extra={"obs": {"history_steps": 4}})
    assert set(diff(f1, n3)) == {"controller.include_partner", "controller.mode", "rl.eval_every"}
    for key, noise in (("checks", S.CLEAN_NOISE), ("clean", S.CLEAN_NOISE), ("L2", S.L2_NOISE)):
        ev = F.eval_cfg(3, key)
        assert diff(ev, S.n_cfg(3, noise=noise, extra={"obs": {"history_steps": 4}})) == {}
        assert set(diff(ev, f1)) <= {"controller.include_partner", "controller.mode", "rl.eval_every"} | {f"start_noise.{k}" for k in S.CLEAN_NOISE}
    assert S.read_json(S.SETS["checks"].format(n=3))["start_noise"] is None   # the check set runs on clean starts, as z1


def test_the_run_block_is_the_plan():
    stage, _ = load_stage(F.CONFIG)
    f = stage["f1"]
    assert stage["warm_start"] == f["start"] == "runs/stage2-nopartner-n1/s1/best.zip" and f["start_sha256"] == SHA
    assert list(f["arms"]) == ["finetune", "specialist"]                      # the plan's order
    ft, sp = f["arms"]["finetune"], f["arms"]["specialist"]
    assert ft["seeds"] == [1, 2, 3] and sp["seeds"] == [4, 5, 6]
    assert ft["checkpoints"] == [50000, 100000, 200000, 400000, 600000, 800000, 1000000] and ft["budgets"] == [50000, 200000, 1000000]
    assert sp["checkpoints"] == list(range(200000, 2000001, 200000)) and sp["budgets"] == [2000000]
    assert f["rule_budget"] == 200000 and f["within_points"] == 5.0 and f["specialist_floor"] == 0.20
    assert f["dedup_steps"] == 3000 and f["replay_starts"] == 30 and f["big_turn_deg"] == 45.0
    assert stage["keep_checkpoints"] is True and stage["max_videos"] == 0
    assert "ppo" not in stage["overrides"]                                    # the real run never changes n1's PPO settings


# ── step units ───────────────────────────────────────────────────────────────

def test_step_units():
    _, cfg = load_stage(F.CONFIG)
    assert F.rollout_duck_steps(cfg) == 8 * 256 * 3 == 6144                    # one PPO update, in duck steps
    assert F.sim_steps(6144, 3) == 2048 and F.sim_steps(50000, 3) == pytest.approx(16666.67, abs=0.01)
    assert F.floor_step(50000, 6144) == 49152 and F.floor_step(6144, 6144) == 6144 and F.floor_step(6143, 6144) == 0
    assert F.both_units(49152, 3) == "49,152 duck steps (16,384 simulator steps)"


def test_planned_checkpoints_never_pass_the_plans_steps():
    c = ctx()
    ft, sp = F.planned_checkpoints(c, "finetune"), F.planned_checkpoints(c, "specialist")
    assert ft == [(50000, 49152), (100000, 98304), (200000, 196608), (400000, 399360), (600000, 595968), (800000, 798720), (1000000, 995328)]
    assert [n for n, _ in sp] == list(range(200000, 2000001, 200000)) and sp[-1] == (2000000, 1996800)
    for nom, st in ft + sp:
        assert 0 <= nom - st < 6144 and st % 6144 == 0 and st % 3 == 0
    assert c.all_seeds == [1, 2, 3, 4, 5, 6] and c.seed_arm[3] == "finetune" and c.seed_arm[4] == "specialist"
    assert F.label_of(2, 200000) == "s2@200000" and F.ckpt_path(c, 2, 196608) == "runs/stage3-scaling/f1/s2/checkpoints/ckpt_196608.zip"


def test_dedupe_keeps_the_later_of_two_close_checkpoints():
    assert F.dedupe([400000, 401408, 600000], 3000) == [401408, 600000]
    assert F.dedupe([50000, 100000], 3000) == [50000, 100000]


# ── picks ────────────────────────────────────────────────────────────────────

def row(nominal, coop, task=0, overlap=0.0):
    return {"nominal": nominal, "step": F.floor_step(nominal, 6144), "coop": coop, "task": task, "overlap_mean": overlap, "n": 200}


def test_pick_is_the_best_check_set_checkpoint_at_or_before_the_budget():
    curve = [row(50000, 10), row(100000, 30), row(200000, 20), row(400000, 90), row(1000000, 60)]
    assert F.pick(curve, 50000)["nominal"] == 50000                           # the only checkpoint in budget
    assert F.pick(curve, 200000)["nominal"] == 100000                         # a later, better checkpoint is outside the budget
    assert F.pick(curve, 1000000)["nominal"] == 400000
    with pytest.raises(ValueError):
        F.pick(curve, 40000)


def test_pick_ties_go_to_task_successes_then_overlap_then_the_earlier_step():
    assert F.pick([row(50000, 5, 9), row(100000, 5, 12), row(200000, 5, 11)], 200000)["nominal"] == 100000
    assert F.pick([row(50000, 5, 9, 0.30), row(100000, 5, 9, 0.50), row(200000, 5, 9, 0.40)], 200000)["nominal"] == 100000
    assert F.pick([row(50000, 5, 9, 0.5), row(100000, 5, 9, 0.5), row(200000, 5, 9, 0.5)], 200000)["nominal"] == 50000


def test_still_rising_means_the_last_checkpoint_is_strictly_the_best():
    assert F.still_rising([row(50000, 1), row(100000, 5), row(200000, 9)])["rising"] is True
    assert F.still_rising([row(50000, 1), row(100000, 9), row(200000, 9)])["rising"] is False
    assert F.still_rising([row(50000, 9), row(100000, 5), row(200000, 7)])["rising"] is False
    assert F.still_rising([row(50000, 9)])["rising"] is False


# ── the decision rule ────────────────────────────────────────────────────────

def test_the_four_wordings():
    assert F.wording(-1.0, -4.0, 0.60)["wording"] == "scales, clearly"
    assert F.wording(-5.0, -5.0, 0.60)["wording"] == "scales, clearly"        # at -5.0 counts: "-5.0 points or better", "at or above"
    assert F.wording(-3.0, -7.5, 0.60)["wording"] == "scales on the point estimate"
    assert F.wording(-5.0, -9.0, 0.60)["wording"] == "scales on the point estimate"
    assert F.wording(-5.1, -9.0, 0.60)["wording"] == "does not scale"
    assert F.wording(+2.0, +0.5, 0.19)["wording"] == "empty pass"             # the rule is met with neither policy working
    assert F.wording(0.0, 0.0, 0.0) == {"wording": "empty pass", "neither_works": True, "claims_scaling": False}
    assert F.wording(-1.0, -4.0, 0.20)["wording"] == "scales, clearly"        # exactly 20% is not below 20%
    w = F.wording(-8.0, -12.0, 0.10)                                          # fails the rule and the specialist is weak: both are said
    assert w == {"wording": "does not scale", "neither_works": True, "claims_scaling": False}
    assert F.wording(-1.0, -4.0, 0.60)["claims_scaling"] and F.wording(-3.0, -7.5, 0.60)["claims_scaling"]


def test_paired_is_the_per_start_difference_of_seed_means():
    ft = [[1, 1, 0, 0], [1, 0, 0, 0], [1, 1, 1, 0]]                           # three seeds, four starts
    sp = [[1, 1, 1, 1], [1, 1, 0, 0], [1, 1, 1, 0]]
    p = F.paired(ft, sp)
    d = [100 * (a - b) for a, b in zip([1, 2 / 3, 1 / 3, 0], [1, 1, 2 / 3, 1 / 3])]
    m = sum(d) / 4
    sd = (sum((x - m) ** 2 for x in d) / 3) ** 0.5
    assert p["diff_points"] == pytest.approx(m) == pytest.approx(-25.0)
    assert p["ci_points"] == pytest.approx([m - 1.96 * sd / 2, m + 1.96 * sd / 2])
    assert p["rate_a"] == pytest.approx(0.5) and p["rate_b"] == pytest.approx(0.75) and p["n_starts"] == 4
    assert p["rates_a"] == [0.5, 0.25, 0.75] and p["rates_b"] == [1.0, 0.5, 0.75]
    assert [round(x["diff_points"], 6) for x in p["per_seed_a"]] == [-25.0, -50.0, 0.0]
    assert p["seeds_same_side"] is False and p["measurable"] is False         # one seed is not below the specialists


def test_the_rule_is_scored_from_the_paired_difference():
    ft, sp = [[1] * 90 + [0] * 10], [[1] * 92 + [0] * 8]
    p = F.paired(ft, sp)
    w = F.wording(p["diff_points"], p["ci_points"][0], p["rate_b"])
    assert p["diff_points"] == pytest.approx(-2.0) and p["ci_points"][0] > -5.0 and w["wording"] == "scales, clearly"
    d = dict(w, budget=200000, diff_points=p["diff_points"], ci_points=p["ci_points"], finetune_rate=p["rate_a"], specialist_rate=p["rate_b"],
             specialist_floor=0.20, n_starts=100, seeds_finetune=1, seeds_specialist=1)
    assert F.sentence(d, 3).startswith("SCALES, CLEARLY: the fine-tune at budget 200,000 duck steps (66,667 simulator steps) is -2.0 points")
    assert F.sentence(dict(d, scored=False), 3).startswith("REPORTED ONLY, NOT SCORED")       # the 1M point gets no wording
    d.update(F.wording(0.0, 0.0, 0.05), specialist_rate=0.05)
    assert F.sentence(d, 3).startswith("Neither works at N = 3") and "EMPTY PASS" in F.sentence(d, 3)
