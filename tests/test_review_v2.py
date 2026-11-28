"""Episode review tool v2: the two questions, the force split, the per-frame data, the label format, old labels, blindness,
and that recording a clip does not change the episode."""
import json
import math
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts", "review"), os.path.join(ROOT, "scripts", "rl")]

import reviewlib as rl  # noqa: E402
from copush import cooperation  # noqa: E402


# ── answers -> verdicts ──────────────────────────────────────────────────────

@pytest.mark.parametrize("q1, q2, task, coop", [
    ("yes", "both", True, True),
    ("yes", "mostly_a", True, False), ("yes", "mostly_b", True, False), ("yes", "neither", True, False),
    ("yes", "unclear", True, None),
    ("no", "both", False, False), ("no", "neither", False, False), ("no", "unclear", False, False),
    ("unclear", "both", None, None), ("unclear", "unclear", None, None)])
def test_answers_map_to_verdicts(q1, q2, task, coop):
    assert rl.human_verdicts(q1, q2) == (task, coop)


# ── the force split ──────────────────────────────────────────────────────────

def test_split_force_along_and_across():
    f = cooperation.split_force
    assert f((3.0, 4.0, 0.0), (1.0, 0.0, 0.0)) == pytest.approx((3.0, 4.0))          # 3 toward the target, 4 sideways
    assert f((-2.0, 0.0, 0.0), (1.0, 0.0, 0.0)) == pytest.approx((-2.0, 0.0))        # pointing away: along is negative
    assert f((0.0, 0.0, 5.0), (1.0, 0.0, 0.0)) == pytest.approx((0.0, 5.0))          # straight down: all across
    assert f((2.0, 2.0, 0.0), (1.0, 1.0, 0.0)) == pytest.approx((2 * math.sqrt(2), 0.0))   # a direction need not be a unit vector
    assert f((3.0, 4.0, 0.0), (0.0, 5.0, 7.0)) == pytest.approx((4.0, 3.0))          # the direction's z part is ignored
    a, c = f((1.3, -0.4, 0.9), (0.6, 0.8, 0.0))
    assert a * a + c * c == pytest.approx(1.3 ** 2 + 0.4 ** 2 + 0.9 ** 2)            # nothing is lost
    assert f((1.0, 2.0, 0.0), (0.0, 0.0, 0.0)) == pytest.approx((0.0, math.sqrt(5)))  # no direction: everything is across


# ── the per-frame data (timeline) ────────────────────────────────────────────

def fake_state(k, a=(2.0, 1.0), touch_a=True, touch_b=False, dist=0.8, yaw_deg=40.0):
    duck = lambda x: {"position": (x, 0.0), "yaw": 0.0, "down": False}          # noqa: E731
    return {"t": round(k * 0.02, 3), "box": {"position": (0.3 + 0.001 * k, 0.0), "yaw": math.radians(90)},
            "duck_a": duck(0.0), "duck_b": duck(0.5), "goal": {"position": (1.2, 0.0), "yaw": math.radians(90), "size": (0.4, 0.2)},
            "contact": {"duck_a": {"in_contact": touch_a, "force_along": a[0] if touch_a else 0.0, "force_across": a[1] if touch_a else 0.0},
                        "duck_b": {"in_contact": touch_b, "force_along": 0.0, "force_across": 0.0}},
            "box_to_target": dist, "yaw_error": math.radians(yaw_deg)}


def record(n, rec=None, **kw):
    rec = rec or rl.ClipRecorder(fps=10, control_dt=0.02, yaw_tol_deg=15.0)
    taken = [rec.step(fake_state(k, **kw), "push") for k in range(n)]
    return rec, taken


def test_timeline_has_one_point_per_frame_and_blanks_when_not_touching():
    rec, taken = record(20)
    assert taken == [True, False, False, False, False] * 4                       # a frame every 5 control steps (10 per second)
    d = rec.data()
    assert d["frames"] == 4 and all(len(d[k]) == 4 for k in rl.FRAME_FIELDS if k != "phase")
    assert d["touch_a"] == [1, 1, 1, 1] and d["touch_b"] == [0, 0, 0, 0]
    assert d["force_b"] == [[0.0, 0.0]] * 4                                      # not touching: nothing to shade
    assert d["force_a"][0] == [2.0, 1.0]
    assert d["dist"] == [0.8] * 4 and d["yaw_err"] == [40.0] * 4
    # tolerance band: the angle limit, and the distances inside which the centre of a 0.4 x 0.2 zone certainly / never is
    assert d["yaw_tol_deg"] == 15.0
    assert d["dist_band"] == {"inner": 0.1, "outer": round(math.hypot(0.4, 0.2) / 2, 4)}
    assert d["target"]["size"] == [0.4, 0.2] and d["target"]["x"] == 1.2 and d["phase"] == []     # one phase: no markers


def test_force_is_smoothed_over_the_last_fifth_of_a_second_and_touch_lingers_briefly():
    rec = rl.ClipRecorder(fps=10, control_dt=0.02, yaw_tol_deg=15.0)
    record(10, rec, a=(4.0, 0.0), touch_a=True)                                   # 10 control steps of 4 N
    record(10, rec, touch_a=False)                                                # then it lets go
    d = rec.data()
    assert d["force_a"][1] == [4.0, 0.0]                                          # frame at step 5: still all 4 N
    assert d["force_a"][2] == [3.6, 0.0] and d["touch_a"][2] == 1                 # step 10: the window still holds 9 steps of 4 N
    assert d["force_a"][3] == [1.6, 0.0] and d["touch_a"][3] == 1                 # step 15: 4 steps of 4 N left in the window
    rec2, _ = record(25, rl.ClipRecorder(fps=10, control_dt=0.02, yaw_tol_deg=15.0), touch_a=False)
    assert rec2.data()["force_a"][-1] == [0.0, 0.0] and rec2.data()["touch_a"][-1] == 0
    record(10, rec, touch_a=False)                                                # 0.2 s of nothing more: the light goes out
    assert rec.data()["touch_a"][-1] == 0 and rec.data()["force_a"][-1] == [0.0, 0.0]


def test_phase_markers_only_when_both_phases_exist():
    rec = rl.ClipRecorder(fps=10, control_dt=0.02, yaw_tol_deg=15.0)
    for k in range(10):
        rec.step(fake_state(k), "rendezvous" if k < 5 else "push")
    d = rec.data()
    assert d["phase"] == ["rendezvous", "push"] and d["phases"] == ["rendezvous", "push"]


def test_frame_data_has_no_totals_and_no_outcomes():
    d = record(20)[0].data()
    allowed = set(rl.FRAME_FIELDS) | {"version", "fps", "frames", "target", "yaw_tol_deg", "dist_band", "smooth_s", "phases"}
    assert set(d) == allowed
    bad = ("total", "cum", "impulse", "share", "success", "inside", "group", "reason", "metric")
    assert not [k for k in d if any(b in k for b in bad)]


# ── the label format ─────────────────────────────────────────────────────────

def meta(reviewer="ashwin"):
    return {"run": "r9-test", "coop_source": {"contact_impulse": 3}, "policy": "s2", "policy_file": "runs/x/best.zip",
            "policy_sha256": "cd" * 32, "results_file": "runs/x/results.json", "reviewer": reviewer,
            "sampling": {"n": 3, "group": None, "seed": 0, "coop_min": 0.25, "group_sizes": {}}}


def episodes():
    def ep(i, task, coop):
        return {"i": i, "start_id": i, "episode_seed": 10000 + i, "task_success": task, "coop_success": coop,
                "coop_source": "contact_impulse", "push_share_a": 0.5, "steps": 40, "max_steps": 130, "reason": "success" if task else "timeout"}
    return [ep(0, True, True), ep(1, True, False), ep(2, False, False)]


def test_label_record_round_trip(tmp_path):
    eps = episodes()
    s, _ = rl.Session.open(str(tmp_path / "reviews"), meta(), eps, date="2026-11-28")
    k = s.doc["sample"][1]["key"]
    shown = s.mark_shown(k)
    assert s.mark_shown(k) == shown                                               # the first showing is kept
    s.label(k, eps[1], "yes", "mostly_a", ["one_duck_idle"], "B stood still")
    doc = json.load(open(s.path))
    r = doc["labels"][k]
    assert doc["version"] == 2
    assert (r["run"], r["policy_sha256"], r["start_id"], r["episode_seed"], r["reviewer"]) == ("r9-test", "cd" * 32, 1, 10001, "ashwin")
    assert (r["q1"], r["q2"], r["reasons"], r["note"]) == ("yes", "mostly_a", ["one_duck_idle"], "B stood still")
    assert r["shown_at"] == shown and r["saved_at"] and r["changed_after_reveal"] is False
    assert r["first_answers"] == {"q1": "yes", "q2": "mostly_a", "saved_at": r["saved_at"]}
    assert (r["human_task"], r["human_coop"], r["agree_task"], r["agree_coop"]) == (True, False, True, True)
    s.label(k, eps[1], "yes", "both")                                             # changed after the reveal
    r2 = json.load(open(s.path))["labels"][k]
    assert r2["changed_after_reveal"] is True and r2["first_answers"]["q2"] == "mostly_a" and r2["q2"] == "both"
    assert (r2["agree_coop"], r2["agree_coop_now"]) == (True, False)              # blind answers agree, the new ones do not
    # resume: the same command finds the session with its sample, labels and shown times
    s2, resumed = rl.Session.open(str(tmp_path / "reviews"), meta(), eps, date="2026-11-29")
    assert resumed and s2.doc["labels"][k]["q2"] == "both" and s2.doc["shown"][k] == shown
    rows = rl.load_reviews("r9-test", reviews_dir=str(tmp_path / "reviews"))
    assert [(r["fmt"], r["clip"]) for r in rows] == [(2, 2)]


def v1_session(path, reviewer="old"):
    """A label file as the verdict-button tool on main wrote it."""
    metric = {"task_success": True, "coop_success": False, "coop_source": "contact_impulse", "push_share_a": 0.9}
    lab = lambda v, sid, task, coop: {"start_id": sid, "episode_seed": 10000 + sid, "group": "suspicious", "verdict": v, "reasons": ["one_duck_idle"],   # noqa: E731
                                      "note": "", "blind_verdict": v, "changed_after_reveal": False, "saved_at": "2026-11-20T10:00:00",
                                      "metric": {**metric, "task_success": task, "coop_success": coop}, "suspicious_because": [],
                                      "agree_task": None, "agree_coop": None}
    doc = {"version": 1, "run": "r9-test", "policy": "s2", "reviewer": reviewer, "results_file": "runs/x/results.json",
           "sample": [], "labels": {"k1": lab("real_success", 1, True, True), "k2": lab("fake_success", 2, True, False),
                                    "k3": lab("fake_success", 3, True, True), "k4": lab("unclear", 4, True, True)}}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(doc, open(path, "w"))


def test_old_verdict_labels_are_summarized_separately(tmp_path):
    rd = str(tmp_path / "reviews")
    v1_session(os.path.join(rd, "old_2026-11-20.json"))
    s = rl.summarize(rl.load_reviews("r9-test", reviews_dir=rd))
    assert s["new"] is None and s["old"]["labels"] == 4
    c = s["old"]["combined"]
    assert c["verdicts"] == {"real_success": 1, "fake_success": 2, "real_failure": 0, "unclear": 1}
    assert (c["task"]["agree"], c["task"]["n"]) == (1, 3)                        # real success agrees; two fake successes disagree
    out = rl.report("r9-test", s)
    assert "OLD-FORMAT LABELS" in out and "reported separately" in out and "Labels in the question format" not in out
    # a new session next to it is never mixed in, and an old file is never resumed as a new session
    eps = episodes()
    new, resumed = rl.Session.open(rd, {**meta("old")}, eps, date="2026-11-28")
    assert not resumed
    new.label(new.doc["sample"][0]["key"], eps[0], "yes", "both")
    both = rl.summarize(rl.load_reviews("r9-test", reviews_dir=rd))
    assert both["new"]["labels"] == 1 and both["old"]["labels"] == 4
    out = rl.report("r9-test", both)
    assert "Labels in the question format" in out and "OLD-FORMAT LABELS" in out


def test_summary_on_made_up_labels_states_unclear_handling_and_groups(tmp_path):
    eps = episodes()
    m = {**meta(), "sampling": {**meta()["sampling"], "weights": {"success": 1, "failure": 1, "suspicious": 3}}}
    s, _ = rl.Session.open(str(tmp_path / "experiments" / "r9-test" / "reviews"), m, eps, date="2026-11-28")
    for x, e, a in zip(s.doc["sample"], eps, (("yes", "both"), ("yes", "both"), ("unclear", "unclear"))):
        s.label(x["key"], e, *a)
    out = rl.report("r9-test", rl.summarize(rl.load_reviews("r9-test", root=str(tmp_path))))
    assert "SAMPLE IS WEIGHTED" in out and "By sampling group:" in out
    assert "Q1 against task success" in out and "Q1 + Q2 against cooperative" in out and "Wilson" not in out
    assert "Disagreements with the metric: 1" in out and "clip 2, start 1" in out            # ep 1: yes+both but the metric says not cooperative


# ── what the page can see before a label ─────────────────────────────────────

FORBIDDEN_KEYS = ("success", "share", "impulse", "total", "cum", "group", "weight", "sample", "reason", "metric", "inside",
                  "suspicious", "steps", "agree", "reveal", "label", "coop", "push_share", "falls")


def walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield path + "/" + k, k
            yield from walk(v, path + "/" + k)
    elif isinstance(x, list):
        for v in x[:5]:
            yield from walk(v, path)


def start_server(tmp_path, monkeypatch):
    import serve
    from argparse import Namespace
    pol = tmp_path / "policy.zip"
    pol.write_bytes(b"x")
    rows = [{"id": i, "reason": "success" if i % 2 == 0 else "timeout", "steps": 40 + i, "contact_share_a": 0.5, "push_share_a": 0.5,
             "fell": False, "contact_impulse": {"duck_a": 5.0, "duck_b": 5.0}, "push_impulse": {"duck_a": 3.0, "duck_b": 3.0}} for i in range(6)]
    res = tmp_path / "comparison.json"
    res.write_text(json.dumps({"test_set": "s.json", "config": "c.yaml", "episodes": {"p": rows}}))
    monkeypatch.setattr(serve, "CACHE", str(tmp_path / "cache"))
    a = Namespace(results=str(res), run="r9-test", seed_policy="p", config=None, max_steps=100, coop_min=None, result_set=None, mode=None,
                  seed_by="index", test_set=None, policy=str(pol), weights="suspicious=1,success=1,failure=1", group=None, n=4, seed=0,
                  reviewer="ashwin", out_dir=str(tmp_path / "reviews"), force_full_n=7.0)
    r = serve.Review(a)
    for it in r.items:                                                            # fabricate the rendered clips
        base = it["base"]
        os.makedirs(os.path.dirname(base), exist_ok=True)
        rec = rl.ClipRecorder(10, 0.02, 15.0)
        for k in range(10):
            rec.step(fake_state(k), "push")
        json.dump(rec.data(), open(base + ".data.json", "w"))
        json.dump({"frames": 2, "fps": 10, "version": serve.RENDER_VERSION, "reproduced": True}, open(base + ".json", "w"))
        for v in ("follow", "top"):
            os.makedirs(os.path.join(base + ".frames", v), exist_ok=True)
            for k in range(2):
                open(os.path.join(base + ".frames", v, f"{k:04d}.jpg"), "wb").write(b"\xff\xd8\xff\xd9")
    r.render_loop()                                                               # everything cached: no render process starts
    assert all(it["state"] == "ready" for it in r.items)
    serve.Handler.review = r
    srv = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return r, srv, f"http://127.0.0.1:{srv.server_address[1]}"


def get(url):
    with urllib.request.urlopen(url) as f:
        return f.read()


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_the_page_is_blind_before_the_label(tmp_path, monkeypatch):
    r, srv, base = start_server(tmp_path, monkeypatch)
    try:
        payloads = [json.loads(get(base + "/api/session"))]
        for k in range(len(r.items)):
            payloads.append(json.loads(get(f"{base}/api/episode?idx={k}")))
            payloads.append(json.loads(get(f"{base}/api/clip?idx={k}")))
        clip = payloads[2]
        assert set(clip) == set(rl.FRAME_FIELDS) | {"version", "fps", "frames", "target", "yaw_tol_deg", "dist_band", "smooth_s", "phases", "scale_n"}
        for p in payloads:
            keys = [k for _, k in walk(p)]
            assert not [k for k in keys if any(b in k.lower() for b in FORBIDDEN_KEYS) and k not in ("labeled", "reasons", "agree")], keys
            text = json.dumps(p)
            for word in ('"success"', '"failure"', '"suspicious"', "group", "weights"):
                assert word not in text
        # the per-frame payload has live forces only: one [along, across] pair per frame, nothing cumulative
        assert all(len(v) == clip["frames"] for k, v in clip.items() if k in rl.FRAME_FIELDS and k != "phase")
        assert get(base + "/").startswith(b"<!doctype html>")
        assert get(f"{base}/frame/0/top/0.jpg") and get(f"{base}/frame/0/follow/1.jpg")
        # progress is "clip k of n": the page gets the items' positions only
        assert [i["labeled"] for i in payloads[0]["items"]] == [False] * 4
        assert [i["agree"] for i in payloads[0]["items"]] == [None] * 4
        # saving needs both answers, then (and only then) the reveal arrives
        assert post(base + "/api/label", {"idx": 0, "q1": "yes"})[0] == 400
        assert post(base + "/api/shown", {"idx": 0})[0] == 200
        code, out = post(base + "/api/label", {"idx": 0, "q1": "yes", "q2": "both", "reasons": [], "note": ""})
        assert code == 200 and out["reveal"]["group"] and out["label"]["q1"] == "yes" and out["label"]["shown_at"]
        assert out["reveal"]["contact_share_a"] == 0.5 and out["reveal"]["push_share_a"] == 0.5
        assert "reveal" not in json.loads(get(f"{base}/api/episode?idx=1"))        # other clips stay blind
    finally:
        srv.shutdown()


def test_the_page_makes_no_network_requests_outside_the_tool():
    html = open(os.path.join(ROOT, "scripts", "review", "review.html")).read()
    assert "http://" not in html and "https://" not in html and "//cdn" not in html and "@import" not in html
    assert "<link" not in html and "src=\"http" not in html
    for tok in ("prefers-color-scheme: dark", "data-theme", "focus-visible"):
        assert tok in html


# ── recording a clip does not change the episode ─────────────────────────────

def test_recording_does_not_change_the_episode():
    pytest.importorskip("gymnasium")
    pytest.importorskip("bam")
    from copush.config import load_config, policy_path
    if not all(os.path.exists(policy_path(load_config(), n)) for n in ("velstand", "shoepush")):
        pytest.skip("policies missing (scripts/fetch_policies.sh)")
    from copush.env import CoPushEnv, baseline
    from copush.sim import CONTROL_DT
    import render
    cfg = load_config()
    cfg["env"]["max_steps"] = 12
    env = CoPushEnv(cfg, split="eval")

    def episode(hook):
        env.frame_hook = hook
        try:
            obs, _ = env.reset(seed=10007)
            act = baseline("push_forward", env, seed=10007)
            while True:
                obs, _, te, tr, info = env.step(act(obs))
                if te or tr:
                    return info["episode_stats"]
        finally:
            env.frame_hook = None

    plain = episode(None)
    rec, qs, seen = rl.ClipRecorder(10, CONTROL_DT, 15.0), [], []

    def hook(st, _):
        seen.append(st["contact"]["duck_a"]["force_along"])
        if rec.step(st, "push"):
            qs.append(env.sim.d.qpos.copy())
    recorded = episode(hook)
    renderer = render.ClipRenderer(env.sim.m, size=(160, 120))                    # recolours the model, renders the frames afterwards
    try:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            n = renderer.render(qs, rec.data(), d)
            assert n == len(qs) == rec.data()["frames"] and os.path.exists(os.path.join(d, "top", f"{n - 1:04d}.jpg"))
    finally:
        renderer.close()
    again = episode(None)                                                         # after the recolour and the render
    for key in ("reason", "steps", "contact_impulse", "push_impulse", "push_share", "contact_share", "final_dist", "min_dist", "return", "fell"):
        assert recorded[key] == plain[key] == again[key], key                     # bit-for-bit, not approximately
    assert len(seen) > 0 and rec.data()["frames"] > 0
