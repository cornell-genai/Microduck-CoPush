"""g1 (Stage 3, neighbour information, exploratory): its training config is l1's with neighbour information on and the copied
warm start; the 1 and 2 duck variants are the tasks in use on the 14 cm box; the pure pieces of the runner and the report."""
from __future__ import annotations

import json
import os
import sys

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("stable_baselines3")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))

from copush.experiments import load_stage  # noqa: E402
import run_g1_neighbours as G  # noqa: E402

L1_CONFIG = "experiments/stage3-scaling/decentralized/l1-learnable/config-a.yaml"


def _flat(d, p=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, f"{p}{k}.") if isinstance(v, dict) else {f"{p}{k}": v})
    return out


def test_training_config_is_l1s_with_neighbour_information_on():
    g_stage, g = load_stage(G.CONFIG)
    l_stage, l1 = load_stage(L1_CONFIG)
    a, b = _flat(g), _flat(l1)
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"obs.neighbours.enabled"}
    assert g["obs"]["neighbours"] == {"enabled": True, "slots": 2, "pos_noise_m": 0.02, "heading_noise_deg": 5.0, "delay_steps": 1}
    assert g_stage["warm_start"] == f"{G.RUN}/start.zip" and l_stage["warm_start"] == G.N1 == g_stage["g1"]["start_from"]
    for k in ("steps", "checkpoint_every", "keep_checkpoints", "max_videos", "widen", "early_stop", "check_set"):
        assert g_stage[k] == l_stage[k], k
    assert tuple(g_stage["g1"]["legs"]) == G.LEGS and G.LEGS[-1] == G.FINAL == 995328 and all(s % 6144 == 0 for s in G.LEGS)
    assert g["reward"] == l1["reward"] and g["ppo"] == l1["ppo"]


@pytest.mark.parametrize("n", [1, 2])
def test_small_team_variants_are_the_tasks_in_use_on_the_14_cm_box(n):
    config, sset, limit = G.TASKS[n]
    _, v = load_stage(config)
    _, base = load_stage(f"experiments/stage3-scaling/configs/n{n}.yaml")
    a, b = _flat(v), _flat(base)
    diff = {k for k in set(a) | set(b) if a.get(k) != b.get(k)}
    assert diff == {"box.size", "env.contact_setback"} | ({"box.mass"} if n == 1 else set())
    assert v["box"]["size"] == [0.28, 0.14, 0.09] and v["env"]["contact_setback"] == pytest.approx(0.115)
    assert v["box"]["mass"] == pytest.approx(0.30 * n) and v["env"]["max_steps"] == limit
    doc, src = json.load(open(os.path.join(ROOT, sset))), json.load(open(os.path.join(ROOT, G.SOURCE_SETS[n])))
    assert doc["starts"] == src["starts"] and len(doc["starts"]) == 200 and doc["box"] == {"size": [0.28, 0.14, 0.09], "mass": v["box"]["mass"]}
    assert doc["max_steps"] == limit and doc["contact_setback"] == pytest.approx(0.115) and doc["config"] == config


def _ep(i, reason, steps, turn, coop=False, still=False, n=3):
    duck = [0.0 if still else 0.3, 0.0, int(still), 2.0, 2.0, 0.0, 0.0, 0.0, 1, 1.0, -90.0]
    ducks = [list(duck[:7]) + [p] + duck[8:] for p in ((0.2, 0.0, -0.2) if n == 3 else (0.1, -0.1))]
    ducks[0][3] = 6.0                                           # the duck at the positive end pushes three times as hard
    row = [0.5, 5.0, 0.0, 0.0, 5.0, ducks, [[0, 1]] if reason == "success" else [], [0.2] * (n - 1)]
    return {"id": i, "k": i, "reason": reason, "steps": steps, "turn": turn, "cooperative": coop, "fell": [False] * n, "trace": [row] * steps}


def test_summary_counts_endings_bins_stalls_and_push_share():
    E = [_ep(0, "success", 40, 5.0, coop=True), _ep(1, "success", 40, 30.0), _ep(2, "fall", 20, 60.0),
         _ep(3, "timeout", 444, 40.0, still=True), _ep(4, "timeout", 444, -20.0)]
    s = G.summary({"episodes": E, "limit": 444, "n_ducks": 3})
    assert (s["n"], s["coop"], s["task"], s["falls"], s["timeouts"], s["stalls"]) == (5, 1, 2, 1, 2, 1)
    assert s["bins"][G.HEADLINE]["n"] == 4 and s["bins"]["above +45"] == dict(n=1, coop=0, task=0, falls=1, timeouts=0, stalls=0, other=0)
    assert s["bins"]["+15 to +45"]["n"] == 2 and s["bins"]["below -15"]["n"] == 1 and s["bins"]["-15 to +15"]["coop"] == 1
    assert s["touch_success"] == 1.0 and s["gap_success"] == pytest.approx(0.2)
    assert s["push_share_on_turns"]["outer"] == pytest.approx(0.6) and s["push_share_on_turns"]["middle"] == pytest.approx(0.2)
    assert s["fall_ids"] == [2] and s["coop_ids"] == [0] and s["stall_ids"] == [3]


def _s(head, falls, stalls, coop=100):
    return {"bins": {G.HEADLINE: {"coop": head}}, "falls": falls, "stalls": stalls, "coop": coop}


def test_rule_needs_both_seeds_to_beat_both_l1_seeds_on_every_part():
    import g1_report as R
    S3 = {"l1s1_1M": _s(60, 70, 60), "l1s2_1M": _s(50, 80, 50), R.G1[0]: _s(61, 69, 49), R.G1[1]: _s(70, 40, 30)}
    S2 = {"n1s1": _s(0, 0, 0, coop=130), R.G1[0]: _s(0, 0, 0, coop=120), R.G1[1]: _s(0, 0, 0, coop=140)}
    assert R.score(S3, S2)["helps"] is True and len(R.score(S3, S2)["parts"]) == 8
    tie = dict(S3, **{R.G1[0]: _s(60, 69, 49)})                       # a tie with the better l1 seed fails
    assert R.score(tie, S2)["helps"] is False
    assert R.score(dict(S3, **{R.G1[1]: _s(70, 70, 30)}), S2)["helps"] is False      # falls not below both
    assert R.score(dict(S3, **{R.G1[1]: _s(70, 40, 50)}), S2)["helps"] is False      # stalls not below both
    assert R.score(S3, dict(S2, **{R.G1[0]: _s(0, 0, 0, coop=119)}))["helps"] is False   # 11 below n1 at 2 ducks
    assert "not shown" in R.score(tie, S2)["verdict"]


def test_clip_picks_follow_the_rule_and_the_random_one_is_fixed():
    import g1_report as R
    row = lambda i, turn, reason, coop, stall=0: [i, turn, reason, 50, coop, stall, [0, 0, 0]]      # noqa: E731
    blind = [row(0, 5, "success", 1), row(1, 5, "fall", 0), row(2, 30, "timeout", 0, 1), row(3, 40, "fall", 0), row(4, 60, "fall", 0)] \
        + [row(i, 0, "success", 1) for i in range(5, 200)]
    aware = [row(0, 5, "success", 1), row(1, 5, "success", 1), row(2, 30, "success", 1), row(3, 40, "success", 1), row(4, 60, "success", 1)] \
        + [row(i, 0, "success", 1) for i in range(5, 200)]
    p = R.pick_clips(blind, aware)
    assert [x["start"] for x in p[:3]] == [1, 2, 3] and all(x["kind"] == "picked to show the difference" for x in p[:3])   # never the big turn
    assert p[3]["kind"] == "picked at random" and p[3]["start"] == R.pick_clips(blind, aware)[3]["start"]
    assert R.wilson(0, 0) == (0.0, 0.0) and R.wilson(50, 100)[0] == pytest.approx(0.404, abs=0.002)


def test_r1_rebuilt_reward_terms_add_up():
    """r1: the rebuilt terms telescope to the change from the start to the end, the time penalty is 3 per 444 steps, and
    the ending pays once."""
    import math
    import sys
    sys.path.insert(0, os.path.join(ROOT, "scripts", "rl"))
    import r1_reward_stall as R
    duck = [0.0] * 11
    row = lambda d, a, o, vx=0.1: [d, a, o, 0.0, 1.0, [[vx] + duck[1:]] * 3, [], []]
    ep = {"reason": "fall", "trace": [row(0.50, -20.0, 0.0), row(0.45, 10.0, 0.1), row(0.40, -5.0, 0.3)]}
    rew = R.step_rewards(ep, (0.60, 30.0, 0.0))
    tot = {t: sum(s[t] for s in rew) for t in R.TERMS}
    assert abs(tot["progress"] - 10.0 * 0.20) < 1e-9
    assert abs(tot["angle"] - math.radians(25.0)) < 1e-9          # the size of the angle error: 30 -> 5 degrees
    assert abs(tot["overlap"] - 8.0 * 0.3) < 1e-9
    assert abs(tot["time"] + 3 * 3.0 / 444) < 1e-9
    assert tot["fall"] == -10.0 and tot["success"] == 0.0 and rew[0]["fall"] == 0.0
    assert abs(R.togo(rew, 0) - sum(tot.values())) < 1e-9
    assert abs(R.togo(rew, 1, 0.99) - (sum(rew[1].values()) + 0.99 * sum(rew[2].values()))) < 1e-9
    still = {"reason": "timeout", "trace": [row(0.5, 0.0, 0.0)] * 3 + [row(0.5, 0.0, 0.0, vx=0.0)] * 25}
    assert R.stall_step(still) == 3 and R.kind(still) == "team stall" and R.kind(ep) == "fall"
