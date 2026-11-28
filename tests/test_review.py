"""The episode review tool (scripts/review): sampling, saving and resuming, and the summary math. No simulator."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "review"))

import reviewlib as rl  # noqa: E402


def rv_episode(i, success=True, share=0.5, steps=40, arrived=True, pos=1.0, yaw=2.0, **extra):
    """A record as scripts/rl/rendezvous_eval.py writes it."""
    return {"i": i, "id": i, "kind": "uniform", "arrived": arrived, "rv_steps": 20, "fell_rv": False,
            "pos_err_cm": {"duck_a": pos, "duck_b": 0.5}, "yaw_err_deg": {"duck_a": yaw, "duck_b": 1.0},
            "hit_box": {"duck_a": 1, "duck_b": 0}, "hit_ducks": 2, "push_reason": "success" if success else "timeout",
            "push_success": success, "push_steps": steps, "push_share_a": share, **extra}


def write_run(tmp_path, eps, name="results.json"):
    d = tmp_path / "runs" / "d2-rendezvous-r9-test" / "eval_s1"
    d.mkdir(parents=True)
    (d / name).write_text(json.dumps({"rendezvous": "runs/d2-rendezvous-r9-test/s1/best.zip", "push": "runs/push/model.zip",
                                      "set": "experiments/test_sets/rendezvous_large.json", "episodes": eps}))
    return str(d / name)


@pytest.fixture
def episodes(tmp_path):
    eps = ([rv_episode(i) for i in range(0, 20)]                                  # clean successes
           + [rv_episode(i, success=False, share=None, steps=100) for i in range(20, 30)]   # failures
           + [rv_episode(i, share=0.0) for i in range(30, 40)]                    # one duck pushes alone
           + [rv_episode(40, steps=95), rv_episode(41, pos=2.9), rv_episode(42, yaw=-14.0),
              rv_episode(43, arrived=False)])                                     # late, edge docking (x2), no docking
    return rl.load_episodes(write_run(tmp_path, eps), "s1")["episodes"]


# ── reading results ──────────────────────────────────────────────────────────

def test_find_results_and_normalized_fields(tmp_path, episodes):
    assert rl.find_results("r9-test", "s1", root=str(tmp_path)).endswith("eval_s1/results.json")
    with pytest.raises(SystemExit):
        rl.find_results("r9-test", "s7", root=str(tmp_path))
    e = episodes[0]
    assert (e["start_id"], e["episode_seed"], e["task_success"], e["coop_success"]) == (0, 10000, True, True)
    assert (e["falls"], e["collisions"], e["start_type"], e["steps"]) == (0, 3, "uniform", 40)
    assert episodes[30]["coop_success"] is False and episodes[25]["coop_success"] is False


def test_push_only_format_and_missing_fields(tmp_path):
    p = tmp_path / "comparison.json"
    p.write_text(json.dumps({"test_set": "s.json", "config": "c.yaml", "episodes": {"l2_s2": [
        {"id": 0, "side": "> +15", "reason": "success", "fell": False, "push_share_a": 1.0, "steps": 35},
        {"id": 1, "reason": "timeout"},
        {"id": 2}]}}))
    d = rl.load_episodes(str(p), "L2-s2")                       # the policy name matches without case or punctuation
    assert d["format"] == "push" and d["policy"] == "l2_s2"
    a, b, c = d["episodes"]
    assert (a["task_success"], a["coop_success"], a["start_type"]) == (True, False, "> +15")
    assert (b["task_success"], b["coop_success"], b["push_share_a"], b["falls"]) == (False, False, None, 0)
    assert (c["task_success"], c["coop_success"], c["falls"], c["collisions"], c["dock"]) == (None, None, None, None, None)
    assert [rl.group_of(e) for e in d["episodes"]] == ["suspicious", "failure", "failure"]
    assert len(rl.sample(d["episodes"], 30)) == 3               # nothing crashes on the missing fields


def test_parse_policy():
    assert rl.parse_policy("runs/a/model.zip") == ("runs/a/model.zip", "runs/a/model.zip")
    path, spec = rl.parse_policy("runs/a/model.zip@partner@standstill")
    assert path == "runs/a/model.zip" and spec == {"path": path, "decentral": {"include_partner": True}, "standstill": True}
    assert rl.parse_policy("m.zip@partner@chirp:2:30")[1]["decentral"]["chirp"]["interval_s"] == 2.0


# ── groups and sampling ──────────────────────────────────────────────────────

def test_groups_are_correct(episodes):
    g = rl.groups(episodes)
    assert [e["i"] for e in g["success"]] == list(range(0, 20))
    assert [e["i"] for e in g["failure"]] == list(range(20, 30))
    assert [e["i"] for e in g["suspicious"]] == list(range(30, 44))
    why = {e["i"]: rl.suspicious_reasons(e) for e in episodes}
    assert why[30] == ["task success but not cooperative"]
    assert why[40] == ["success in the last 10% of the time limit"]
    assert why[41] == why[42] == ["docking just inside tolerance"]
    assert why[43] == ["push success without docking"]
    assert why[0] == [] and why[20] == []
    assert rl.suspicious_reasons({**episodes[0], "steps": 89}) == [] and rl.suspicious_reasons({**episodes[0], "steps": 90})


def test_sample_is_even_and_repeatable(episodes):
    a = rl.sample(episodes, 30, seed=7)
    assert [e["i"] for e in a] == [e["i"] for e in rl.sample(episodes, 30, seed=7)]
    assert [e["i"] for e in a] != [e["i"] for e in rl.sample(episodes, 30, seed=8)]
    assert {g: sum(rl.group_of(e) == g for e in a) for g in rl.GROUPS} == {"success": 10, "failure": 10, "suspicious": 10}
    assert len({e["i"] for e in a}) == 30
    # the input order does not matter, only the episodes
    assert [e["i"] for e in rl.sample(list(reversed(episodes)), 30, seed=7)] == [e["i"] for e in a]
    six = rl.sample(episodes, 6, seed=0)
    assert sorted(rl.group_of(e) for e in six) == ["failure"] * 2 + ["success"] * 2 + ["suspicious"] * 2


def test_sample_small_groups_one_group_and_small_runs(episodes):
    a = rl.sample(episodes, 36, seed=1)                 # only 10 failures: the others take the rest
    n = {g: sum(rl.group_of(e) == g for e in a) for g in rl.GROUPS}
    assert n["failure"] == 10 and sum(n.values()) == 36 and abs(n["success"] - n["suspicious"]) <= 1
    only = rl.sample(episodes, 5, group="suspicious", seed=1)
    assert len(only) == 5 and all(rl.group_of(e) == "suspicious" for e in only)
    assert sorted(e["i"] for e in rl.sample(episodes, 500)) == list(range(44))       # few episodes: all of them
    assert sorted(e["i"] for e in rl.sample(episodes[:8], 30)) == list(range(8))
    assert rl.sample([], 30) == []


# ── saving and resuming ──────────────────────────────────────────────────────

def meta(reviewer="ashwin", seed=0):
    return {"run": "r9-test", "coop_source": {"contact_impulse": 44}, "policy": "s1", "policy_file": "runs/x/best.zip", "policy_sha256": "ab" * 32,
            "results_file": "runs/x/results.json", "reviewer": reviewer,
            "sampling": {"n": 6, "group": None, "seed": seed, "coop_min": 0.25, "group_sizes": {}}}


def test_save_after_every_label_and_resume(tmp_path, episodes):
    rd = str(tmp_path / "experiments" / "r9-test" / "reviews")
    picked = rl.sample(episodes, 6, seed=0)
    s, resumed = rl.Session.open(rd, meta(), picked, date="2026-11-24")
    assert not resumed and os.path.basename(s.path) == "ashwin_2026-11-24.json"
    keys = [x["key"] for x in s.doc["sample"]]
    assert keys[0] == f"r9-test|{'ab' * 32}|{picked[0]['start_id']}|{picked[0]['episode_seed']}"
    lab = s.label(keys[0], picked[0], "no", "mostly_a", ["one_duck_idle", "other"], " B never touched the box ")
    on_disk = json.load(open(s.path))                    # written by the label itself, nothing else to call
    assert on_disk["labels"][keys[0]]["q1"] == "no" and lab["note"] == "B never touched the box"
    assert on_disk["labels"][keys[0]]["reasons"] == ["one_duck_idle", "other"]
    assert not os.path.exists(s.path + ".tmp")
    with pytest.raises(ValueError):
        s.label(keys[1], picked[1], "great", "both")
    with pytest.raises(ValueError):
        s.label(keys[1], picked[1], "yes", "nobody")
    with pytest.raises(ValueError):
        s.label(keys[1], picked[1], "unclear", "unclear", ["bored"])

    # the page closes; the same command another day resumes the unfinished file with its sample and labels
    s2, resumed = rl.Session.open(rd, meta(), rl.sample(episodes, 6, seed=0), date="2026-11-25")
    assert resumed and s2.path == s.path and [x["key"] for x in s2.doc["sample"]] == keys
    assert list(s2.doc["labels"]) == [keys[0]]
    for k, e in zip(keys[1:], picked[1:]):
        s2.label(k, e, "yes", "both")
    # finished: the same day reopens it, a later day starts a new file; other settings or reviewers never share a file
    assert rl.Session.open(rd, meta(), picked, date="2026-11-24")[0].path == s.path
    s3, resumed = rl.Session.open(rd, meta(), picked, date="2026-11-26")
    assert not resumed and os.path.basename(s3.path) == "ashwin_2026-11-26.json"
    s4, resumed = rl.Session.open(rd, meta(seed=5), picked, date="2026-11-24")
    assert not resumed and os.path.basename(s4.path) == "ashwin_2026-11-24-2.json"
    assert os.path.basename(rl.Session.open(rd, meta("winston"), picked, date="2026-11-24")[0].path) == "winston_2026-11-24.json"


def test_first_answers_are_kept_when_an_answer_changes(tmp_path, episodes):
    picked = rl.sample(episodes, 6, seed=0)
    s, _ = rl.Session.open(str(tmp_path / "reviews"), meta(), picked, date="2026-11-24")
    k = s.doc["sample"][0]["key"]
    assert s.label(k, picked[0], "yes", "both")["changed_after_reveal"] is False
    assert s.label(k, picked[0], "yes", "both", ["other"], "a note")["changed_after_reveal"] is False   # reasons and note do not count
    lab = s.label(k, picked[0], "no", "neither")
    assert (lab["q1"], lab["q2"], lab["first_answers"]["q1"], lab["first_answers"]["q2"], lab["changed_after_reveal"]) == ("no", "neither", "yes", "both", True)
    assert s.label(k, picked[0], "yes", "both")["changed_after_reveal"] is True       # it stays marked


# ── the summary ──────────────────────────────────────────────────────────────

def test_wilson_and_agreement():
    lo, hi = rl.wilson(8, 10)
    assert lo == pytest.approx(0.4902, abs=1e-3) and hi == pytest.approx(0.9433, abs=1e-3)
    assert rl.wilson(0, 10)[0] == 0.0 and rl.wilson(10, 10)[1] == 1.0
    assert all(x != x for x in rl.wilson(0, 0))
    assert rl.agree_with(True, True) is True and rl.agree_with(True, False) is False
    assert rl.agree_with(False, True) is False and rl.agree_with(False, False) is True
    assert rl.agree_with(None, True) is None and rl.agree_with(True, None) is None


def label_all(tmp_path, episodes, reviewer, answers, date="2026-11-24"):
    """Label episodes by index: answers = {i: (q1, q2) or (q1, q2, reasons)}."""
    by_i = {e["i"]: e for e in episodes}
    picked = [by_i[i] for i in answers]
    s, _ = rl.Session.open(str(tmp_path / "experiments" / "d2-rendezvous" / "r9-test" / "reviews"), meta(reviewer), picked, date=date)
    for x, e in zip(s.doc["sample"], picked):
        s.label(x["key"], e, *answers[e["i"]])
    return s


def test_summary_math(tmp_path, episodes):
    # 0, 1: clean successes; 20: failure; 30, 31: task success, not cooperative; 40: late success
    label_all(tmp_path, episodes, "ashwin", {
        0: ("yes", "both"), 1: ("unclear", "unclear"), 20: ("no", "neither"),
        30: ("no", "mostly_b", ["one_duck_idle"]), 31: ("yes", "both", ["one_duck_idle", "hovering"]), 40: ("no", "unclear")})
    rows = rl.load_reviews("r9-test", root=str(tmp_path))       # found under experiments/d2-rendezvous/r9-test/reviews
    s = rl.summarize(rows)
    assert (s["labels"], s["episodes"], s["reviewers"], s["old"]) == (6, 6, ["ashwin"], None)
    c = s["new"]["combined"]
    assert c["q1"] == {"yes": 2, "no": 3, "unclear": 1}
    assert c["q2"] == {"both": 2, "mostly_a": 0, "mostly_b": 1, "neither": 1, "unclear": 2}
    # task: 0 agree, 20 agree, 30 disagree (no vs metric success), 31 agree, 40 disagree; the unclear one is left out
    assert (c["task"]["agree"], c["task"]["n"], c["task"]["left_out"]) == (3, 5, 1) and c["task"]["rate"] == pytest.approx(0.6)
    assert c["task"]["ci"] == pytest.approx(list(rl.wilson(3, 5)))
    # cooperative: 0 yes+both vs metric True agree; 20 no vs False agree; 30 no vs False agree;
    # 31 yes+both vs False (not cooperative) disagree; 40 no vs True (late success, shares even) disagree; 1 left out
    assert (c["coop"]["agree"], c["coop"]["n"], c["coop"]["left_out"]) == (3, 5, 1)
    assert c["by_group"]["suspicious"]["reviewed"] == 3 and c["by_group"]["suspicious"]["task"]["agree"] == 1
    assert s["new"]["reasons"]["one_duck_idle"] == 2 and s["new"]["reasons"]["hovering"] == 1
    dis = {d["start_id"]: d["disagrees_with"] for d in s["new"]["disagreements"]}
    assert dis == {30: ["task"], 31: ["cooperative"], 40: ["task", "cooperative"]}
    assert all(d["clip"] for d in s["new"]["disagreements"]) and s["new"]["disagreements"][0]["q1"] in rl.Q1_ANSWERS
    out = rl.report("r9-test", s)
    assert "Q1 against task success        60% (3/5; 95% interval" in out and "clip " in out and "start 40" in out and "not ground truth" in out
    assert "'Unclear' is NOT counted as agreement or disagreement" in out


def test_unclear_q2_with_a_yes_leaves_the_cooperative_comparison_out(tmp_path, episodes):
    label_all(tmp_path, episodes, "ashwin", {0: ("yes", "unclear"), 1: ("no", "unclear"), 2: ("yes", "neither")})
    c = rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path)))["new"]["combined"]
    assert (c["task"]["n"], c["task"]["left_out"]) == (3, 0)
    assert (c["coop"]["n"], c["coop"]["left_out"]) == (2, 1)        # yes + unclear: no verdict; no + unclear: not cooperative


def test_summary_combines_reviewers_and_shows_splits(tmp_path, episodes):
    label_all(tmp_path, episodes, "ashwin", {0: ("yes", "both"), 30: ("no", "neither"), 20: ("no", "neither")})
    label_all(tmp_path, episodes, "winston", {0: ("yes", "both"), 30: ("yes", "mostly_a"), 31: ("no", "neither")})
    s = rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path)))
    n = s["new"]
    assert (s["labels"], s["episodes"], s["reviewers"]) == (6, 4, ["ashwin", "winston"])
    b = n["between_reviewers"]
    assert (b["episodes_with_two_or_more"], b["same"], b["split"]) == (2, 1, 1)
    assert b["splits"][0]["start_id"] == 30 and b["splits"][0]["answers"] == {"ashwin": ["no", "neither"], "winston": ["yes", "mostly_a"]}
    # combined: each episode once, the split one (30) left out -> 0, 20, 31
    assert n["combined"]["reviewed"] == 3 and n["combined"]["task"]["n"] == 3
    assert n["per_reviewer"]["winston"]["task"]["n"] == 3 and n["per_reviewer"]["winston"]["task"]["agree"] == 2
    out = rl.report("r9-test", s)
    assert "Between reviewers: 2 episodes labeled by two or more; same blind answers on 1, different on 1" in out
    assert "ashwin Q1 no / Q2 neither, winston Q1 yes / Q2 mostly A" in out


def test_the_summary_uses_the_first_answers(tmp_path, episodes):
    s = label_all(tmp_path, episodes, "ashwin", {30: ("yes", "both")})           # metric: task success, not cooperative
    key = s.doc["sample"][0]["key"]
    lab = s.label(key, episodes[30], "no", "neither")
    assert lab["agree_task"] is True and lab["agree_task_now"] is False and lab["agree_coop"] is False and lab["agree_coop_now"] is True
    c = rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path)))["new"]
    assert c["changed_after_reveal"] == 1 and c["combined"]["q1"]["yes"] == 1       # the blind answer counts


def test_newest_label_wins_and_empty_run(tmp_path, episodes):
    label_all(tmp_path, episodes, "ashwin", {30: ("yes", "both")}, date="2026-11-24")
    s = label_all(tmp_path, episodes, "ashwin", {30: ("no", "neither")}, date="2026-11-25")
    doc = json.load(open(s.path))
    for lab in doc["labels"].values():
        lab["saved_at"] = "2099-01-01T00:00:00"
    json.dump(doc, open(s.path, "w"))
    rows = rl.load_reviews("r9-test", root=str(tmp_path))
    assert len(rows) == 1 and rows[0]["q1"] == "no"
    empty = rl.summarize([])
    assert empty["labels"] == 0 and empty["new"] is None and empty["old"] is None
    assert "No labels found" in rl.report("nope", empty)


# ── where cooperative success comes from ─────────────────────────────────────

def write_eps(tmp_path, eps):
    p = tmp_path / "results.json"
    p.write_text(json.dumps({"rendezvous": "scripted", "push": "p.zip", "set": "s.json", "episodes": eps}))
    return str(p)


def test_coop_from_contact_impulse_when_the_file_has_it(tmp_path):
    # push_share_a says duck A did 0.5 (cooperative), the impulses say duck A did 10% (not): the impulses decide
    eps = [rv_episode(0, share=0.5, contact_impulse={"duck_a": 1.0, "duck_b": 9.0}, push_impulse={"duck_a": 5.0, "duck_b": 5.0}),
           rv_episode(1, share=0.0, contact_impulse={"duck_a": 6.0, "duck_b": 4.0}),            # impulses say cooperative
           rv_episode(2, success=False, share=0.5, contact_impulse={"duck_a": 6.0, "duck_b": 4.0}),   # a failure is never
           rv_episode(3, share=0.5, contact_impulse={"duck_a": 0.0, "duck_b": 0.0})]           # nobody touched the box
    d = rl.load_episodes(write_eps(tmp_path, eps), "scripted")
    assert [e["coop_success"] for e in d["episodes"]] == [False, True, False, False]
    assert {e["coop_source"] for e in d["episodes"]} == {"contact_impulse"}
    assert d["coop_source"] == {"contact_impulse": 4} and d["coop_min"] == 0.25


def test_coop_threshold_is_the_one_of_cooperation_py_and_a_share_at_it_counts(tmp_path):
    eps = [rv_episode(0, contact_impulse={"duck_a": 2.5, "duck_b": 7.5})]
    path = write_eps(tmp_path, eps)
    assert rl.load_episodes(path, "scripted")["episodes"][0]["coop_success"] is True          # exactly 25%
    assert rl.load_episodes(path, "scripted", coop_min=0.30)["episodes"][0]["coop_success"] is False
    from copush import cooperation
    assert rl.COOP_MIN == cooperation.DEFAULT_THRESHOLD == rl.config_threshold()                # configs/copush.yaml says 0.25


def test_coop_from_contact_share_then_push_share_fallback(tmp_path):
    # a comparison.json-style record: a contact share and no impulses
    d = rl.load_episodes(write_eps(tmp_path, [rv_episode(0, share=0.5, contact_share_a=0.1)]), "scripted")
    e = d["episodes"][0]
    assert (e["coop_success"], e["coop_source"], d["coop_source"]) == (False, "contact_share", {"contact_share": 1})
    # an old file: nothing but the push share -> the fallback, and it says so
    old = [rv_episode(0, share=0.5), rv_episode(1, share=0.0), rv_episode(2, success=False, share=None)]
    d = rl.load_episodes(write_eps(tmp_path, old), "scripted")
    assert [(e["coop_success"], e["coop_source"]) for e in d["episodes"]] == [(True, "push_share"), (False, "push_share"), (False, "push_share")]
    assert d["coop_source"] == {"push_share": 3}


def test_coop_label_is_saved_and_shown_in_the_summary(tmp_path):
    new = [rv_episode(0, share=0.0, contact_impulse={"duck_a": 5.0, "duck_b": 5.0}), rv_episode(1, share=0.5)]
    d = rl.load_episodes(write_eps(tmp_path, new), "scripted")
    assert [e["coop_source"] for e in d["episodes"]] == ["contact_impulse", "push_share"]
    m = {**meta(), "coop_source": d["coop_source"], "results_file": "runs/x/results.json"}
    s, _ = rl.Session.open(str(tmp_path / "experiments" / "r9-test" / "reviews"), m, d["episodes"], date="2026-11-24")
    for x, e in zip(s.doc["sample"], d["episodes"]):
        rec = s.label(x["key"], e, "yes", "both")
        assert rec["metric"]["coop_source"] == e["coop_source"]
    assert json.load(open(s.path))["coop_source"] == {"contact_impulse": 1, "push_share": 1}
    out = rl.report("r9-test", rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path))))
    assert "Cooperative success was read from (per results file):" in out
    assert "runs/x/results.json: contact impulse of each duck" in out and "FALLBACK: push share only" in out
    assert "NOTE: part of this file has no contact-impulse fields" in out


def test_replay_match_compares_every_recorded_field():
    import serve
    rec = {"id": 3, "push_steps": 41, "push_share_a": 0.0, "contact_impulse": {"duck_a": 0.0, "duck_b": 14.4979}, "extra": 1}
    ok = serve.replay_match({**rec, "extra": 2}, rec)
    assert ok["reproduced"] and "push_share_a" in ok["checked"] and "extra" not in ok["checked"]
    bad = serve.replay_match({**rec, "contact_impulse": {"duck_a": 0.0, "duck_b": 14.4}}, rec)
    assert not bad["reproduced"] and bad["mismatch"] == {"contact_impulse": [rec["contact_impulse"], {"duck_a": 0.0, "duck_b": 14.4}]}
    assert not serve.replay_match({}, rec)["reproduced"]            # a field the replay lacks does not pass


# ── weighted sampling ────────────────────────────────────────────────────────

def old_sample(episodes, n=30, group=None, seed=0):
    """sample() as it was before --weights existed, to show the default did not change."""
    import random
    g = rl.groups(episodes)
    names = [group] if group else list(rl.GROUPS)
    rng = random.Random(seed)
    pools = {}
    for k in names:
        pools[k] = sorted(g[k], key=lambda e: e["i"])
        rng.shuffle(pools[k])
    total = sum(len(p) for p in pools.values())
    want = {k: 0 for k in names}
    left = min(n, total)
    while left:
        open_ = [k for k in names if want[k] < len(pools[k])]
        share = max(1, left // len(open_))
        for k in open_:
            if not left:
                break
            take = min(share, len(pools[k]) - want[k], left)
            want[k] += take
            left -= take
    picked = [e for k in names for e in pools[k][:want[k]]]
    rng.shuffle(picked)
    return picked


def counts(picked):
    return {g: sum(rl.group_of(e) == g for e in picked) for g in rl.GROUPS}


def test_default_sample_is_unchanged(episodes):
    for seed in (0, 1, 7, 123):
        for n, group in ((6, None), (30, None), (36, None), (9, "suspicious"), (500, None)):
            assert [e["i"] for e in rl.sample(episodes, n, group, seed)] == [e["i"] for e in old_sample(episodes, n, group, seed)]


def test_parse_weights_counts_and_shares():
    assert rl.parse_weights("suspicious=3,success=1,failure=1") == {"success": 1, "failure": 1, "suspicious": 3}
    assert rl.parse_weights("suspicious=0.6, success=0.2, failure=0.2") == {"success": 0.2, "failure": 0.2, "suspicious": 0.6}
    assert rl.parse_weights("suspicious=1") == {"success": 0, "failure": 0, "suspicious": 1}      # unnamed groups get 0


@pytest.mark.parametrize("bad, text", [("boss=1", "not group=weight"), ("suspicious", "not group=weight"),
                                       ("suspicious=x", "not a number"), ("suspicious=-1,success=2", "zero or more"),
                                       ("suspicious=0,success=0,failure=0", "above zero"), ("", "above zero"),
                                       ("success=1,success=2", "twice"), ("success=nan", "zero or more")])
def test_weights_errors_are_clear(bad, text):
    with pytest.raises(SystemExit, match=text):
        rl.parse_weights(bad)


def test_proportional_split_and_rounding_sums_to_n():
    cap = {"success": 100, "failure": 100, "suspicious": 100}
    w = {"success": 1, "failure": 1, "suspicious": 3}
    assert rl.split_counts(30, w, cap) == {"success": 6, "failure": 6, "suspicious": 18}
    assert rl.split_counts(30, {"success": 0.2, "failure": 0.2, "suspicious": 0.6}, cap) == {"success": 6, "failure": 6, "suspicious": 18}
    for n in range(0, 41):
        for w in ({"success": 1, "failure": 1, "suspicious": 1}, {"success": 1, "failure": 2, "suspicious": 4},
                  {"success": 0.17, "failure": 0.33, "suspicious": 0.5}, {"success": 0, "failure": 1, "suspicious": 1}):
            got = rl.split_counts(n, w, cap)
            assert sum(got.values()) == n
            assert all(abs(got[g] - n * w[g] / sum(w.values())) < 1 for g in got)         # largest remainder: within one
    assert rl.split_counts(10, {"success": 1, "failure": 1, "suspicious": 1}, cap) == {"success": 4, "failure": 3, "suspicious": 3}
    assert rl.split_counts(30, {"success": 0, "failure": 1, "suspicious": 1}, cap)["success"] == 0


def test_a_group_that_runs_out_gives_its_share_in_proportion(episodes):
    # 10 failures only: failure=5 of 20 would be 5, but with failure=10,... ask for more than it has
    cap = {"success": 100, "failure": 3, "suspicious": 100}
    got = rl.split_counts(30, {"success": 1, "failure": 5, "suspicious": 2}, cap)
    assert got["failure"] == 3 and sum(got.values()) == 30
    assert got["success"] + got["suspicious"] == 27 and (got["success"], got["suspicious"]) == (9, 18)   # 1:2
    # the groups with a weight hold fewer than n: take what exists, no more
    assert sum(rl.split_counts(30, {"success": 0, "failure": 1, "suspicious": 0}, cap).values()) == 3
    picked = rl.sample(episodes, 30, seed=2, weights={"success": 0, "failure": 1, "suspicious": 1})   # 10 failures, 14 suspicious
    assert counts(picked) == {"success": 0, "failure": 10, "suspicious": 14}


def test_weighted_sample_is_seeded_shuffled_and_picks_within_groups(episodes):
    w = rl.parse_weights("suspicious=3,success=1,failure=1")
    a = rl.sample(episodes, 20, seed=5, weights=w)
    assert counts(a) == {"success": 4, "failure": 4, "suspicious": 12}
    assert [e["i"] for e in a] == [e["i"] for e in rl.sample(episodes, 20, seed=5, weights=w)]
    assert [e["i"] for e in a] != [e["i"] for e in rl.sample(episodes, 20, seed=6, weights=w)]
    assert len({e["i"] for e in a}) == 20
    with pytest.raises(ValueError):
        rl.sample(episodes, 20, group="success", weights=w)


def test_weights_identify_the_session(tmp_path, episodes):
    rd = str(tmp_path / "reviews")
    base = meta()
    w1 = {**base, "sampling": {**base["sampling"], "weights": {"success": 1, "failure": 1, "suspicious": 3}}}
    w2 = {**base, "sampling": {**base["sampling"], "weights": {"success": 1, "failure": 1, "suspicious": 1}}}
    picked = rl.sample(episodes, 6, seed=0)
    s1, resumed = rl.Session.open(rd, w1, picked, date="2026-11-24")
    s1.save()
    assert not resumed
    again, resumed = rl.Session.open(rd, w1, picked, date="2026-11-24")
    assert resumed and again.path == s1.path                         # the same weights resume
    s2, resumed = rl.Session.open(rd, w2, picked, date="2026-11-24")
    assert not resumed and s2.path != s1.path                        # other weights: a new file, no silent mixing
    s2.save()
    s3, resumed = rl.Session.open(rd, base, picked, date="2026-11-24")
    assert not resumed and s3.path not in (s1.path, s2.path)         # no weights is a different session too


def test_summary_states_the_weights_and_that_the_sample_is_weighted(tmp_path, episodes):
    m = {**meta(), "sampling": {**meta()["sampling"], "weights": {"success": 1, "failure": 1, "suspicious": 3}}}
    by_i = {e["i"]: e for e in episodes}
    picked = [by_i[0], by_i[30], by_i[31]]
    s, _ = rl.Session.open(str(tmp_path / "experiments" / "r9-test" / "reviews"), m, picked, date="2026-11-24")
    for x, e in zip(s.doc["sample"], picked):
        s.label(x["key"], e, "yes", "both")
    out = rl.report("r9-test", rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path))))
    assert "SAMPLE IS WEIGHTED: weights success 1, failure 1, suspicious 3" in out
    assert "NOT rates over all episodes" in out and "By sampling group:" in out
    plain = rl.report("r9-test", rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path))))
    assert "evenly" not in plain


def test_the_page_never_gets_the_group_before_a_label():
    import serve
    src = open(os.path.join(ROOT, "scripts", "review", "serve.py")).read()
    info = src[src.index("    def info(self)"):src.index("    def save_label")]
    pub = src[src.index("    def public(self"):src.index("    def info(self)")]
    assert "group" not in info and "weights" not in info and "sample_counts" not in info
    assert "group" not in pub.split("if lab is not None")[0]            # the group is only sent through reveal(), after a label
    assert "weights" not in open(os.path.join(ROOT, "scripts", "review", "review.html")).read()


# ── a {set: {policy: {mode: [episodes]}}} results file (the heavy-box evaluation) ────────────────────────────

def heavy_row(id_, k, success=True, ca=40.0, cb=38.0, steps=70):
    return {"id": id_, "reason": "success" if success else "timeout", "steps": steps, "contact_share_a": round(ca / (ca + cb), 4),
            "push_share_a": 0.5, "fell": False, "contact_impulse": [ca, cb], "push_impulse": [30.0, 28.0]}


@pytest.fixture
def nested(tmp_path):
    rows = [heavy_row(1, 0), heavy_row(2, 1, success=False), heavy_row(4, 2, ca=0.0, cb=70.0), heavy_row(7, 3, steps=125)]
    doc = {"heavy_L2": {"s2": {"both": rows, "A_idle": [heavy_row(1, 0, success=False)]}, "frozen": {"both": rows}},
           "heavy_clean": {"s2": {"both": rows}}}
    p = tmp_path / "episodes.json"
    p.write_text(json.dumps(doc))
    return str(p)


def test_nested_layout_selects_set_policy_and_mode(nested):
    assert rl.nested_layout(json.load(open(nested)))
    d = rl.load_episodes(nested, "S2", set_key="heavy_L2", seed_by="id", max_steps=130)
    assert d["format"] == "push" and d["policy"] == "s2" and d["selected"] == {"set": "heavy_L2", "mode": "both"}
    assert [e["start_id"] for e in d["episodes"]] == [1, 2, 4, 7]                    # not 0, 1, 2, 3
    assert [e["episode_seed"] for e in d["episodes"]] == [10001, 10002, 10004, 10007]  # seed0 + id
    assert [e["episode_seed"] for e in rl.load_episodes(nested, "s2", set_key="heavy_L2")["episodes"]] == [10000, 10001, 10002, 10003]
    assert rl.load_episodes(nested, "s2", set_key="heavy_L2", mode="A_idle")["episodes"][0]["task_success"] is False
    # contact impulses as [a, b] lists: the impulse source, a one-duck success is not cooperative, the step limit is 130
    assert [e["coop_success"] for e in d["episodes"]] == [True, False, False, True]
    assert {e["coop_source"] for e in d["episodes"]} == {"contact_impulse"}
    assert d["episodes"][3]["max_steps"] == 130 and rl.suspicious_reasons(d["episodes"][3]) == ["success in the last 10% of the time limit"]


def test_nested_layout_errors_name_the_choices(nested):
    with pytest.raises(SystemExit, match="--result-set: heavy_L2, heavy_clean"):
        rl.load_episodes(nested, "s2")
    with pytest.raises(SystemExit, match="has no policy 's9'"):
        rl.load_episodes(nested, "s9", set_key="heavy_L2")
    with pytest.raises(SystemExit, match="has no mode 'B_idle'"):
        rl.load_episodes(nested, "s2", set_key="heavy_L2", mode="B_idle")
    with pytest.raises(SystemExit, match="seed_by"):
        rl.load_episodes(nested, "s2", set_key="heavy_L2", seed_by="x")


def test_set_and_mode_keep_labels_apart(tmp_path, nested):
    a = rl.load_episodes(nested, "s2", set_key="heavy_L2")
    b = rl.load_episodes(nested, "s2", set_key="heavy_clean")
    ma = {**meta(), "variant": "heavy_L2/both"}
    mb = {**meta(), "variant": "heavy_clean/both"}
    sa, _ = rl.Session.open(str(tmp_path / "ra"), ma, a["episodes"][:1], date="2026-11-24")
    sb, _ = rl.Session.open(str(tmp_path / "rb"), mb, b["episodes"][:1], date="2026-11-24")
    assert sa.doc["sample"][0]["key"] != sb.doc["sample"][0]["key"]
    assert "#heavy_L2/both|" in sa.doc["sample"][0]["key"]
    assert "#" not in rl.label_key("r", "x", 1, 2)                       # no variant: the key is as before


def test_replay_match_tolerates_stored_rounding_and_list_or_dict_impulses():
    import serve
    rec = {"contact_impulse": [41.568, 36.874], "final_dist": 0.1234, "push_share_a": 0.5287, "fell": False, "steps": 71}
    got = {"contact_impulse": {"duck_a": 41.56812, "duck_b": 36.87449}, "final_dist": 0.12344, "push_share_a": 0.52871,
           "fell": False, "steps": 71}
    assert serve.replay_match(got, rec, serve.PUSH_REPLAY_FIELDS)["reproduced"]
    assert not serve.replay_match({**got, "steps": 72}, rec, serve.PUSH_REPLAY_FIELDS)["reproduced"]
    assert not serve.replay_match({**got, "contact_impulse": {"duck_a": 41.6, "duck_b": 36.874}}, rec, serve.PUSH_REPLAY_FIELDS)["reproduced"]
    assert not serve.replay_match({**got, "fell": True}, rec, serve.PUSH_REPLAY_FIELDS)["reproduced"]


def test_a_new_session_file_can_be_saved_empty_and_resumed(tmp_path, episodes):
    rd = str(tmp_path / "reviews")
    m = {**meta(), "sampling": {**meta()["sampling"], "weights": {"success": 1, "failure": 1, "suspicious": 3}},
         "sample_counts": {"success": 1, "failure": 1, "suspicious": 4}}
    s, resumed = rl.Session.open(rd, m, rl.sample(episodes, 6, seed=0), date="2026-11-24")
    s.save()
    doc = json.load(open(s.path))
    assert not resumed and doc["labels"] == {} and doc["sampling"]["weights"]["suspicious"] == 3 and doc["sample_counts"]["suspicious"] == 4
    again, resumed = rl.Session.open(rd, m, rl.sample(episodes, 6, seed=0), date="2026-11-25")
    assert resumed and again.path == s.path                         # an unlabeled saved session is resumed, not duplicated
