"""The overshoot-measures figure (scripts/viz/overshoot_measures.py): how the rows are read from a recount JSON (one per
team size for z1, one per policy group for f1), and that the figure is drawn, also with no episode at all. Reads the
tracked z1 recount; no simulator."""
from __future__ import annotations

import json
import os
import sys

import pytest

pytest.importorskip("matplotlib")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "viz"))
import overshoot_measures as OM  # noqa: E402

Z1_RECOUNT = os.path.join(ROOT, "experiments", "stage3-scaling", "decentralized", "z1-zeroshot", "results", "overshoot_recount.json")


def counts(replays, ok, short, reached, over, none=0, past=0, far=0):
    return {"all": {"replays": replays, "task_success": ok, "aim_category": {"short": short, "reached": reached, "overshoot": over},
                    "no_approach": none, "past_in_target_at_end": past, "aim_overshoot_far": far}}


def test_overshoot_rows_per_team_size_and_per_policy_group():
    z1 = {"label": "x", "ns": [1, 2, 3], "n": {"2": counts(60, 20, 32, 22, 6, past=10, far=4), "3": counts(60, 0, 60, 0, 0)}}
    rows = OM.rows_of(z1)
    assert [r["name"] for r in rows] == ["N = 1", "N = 2", "N = 3"] and rows[0]["replays"] == 0          # N = 1 has no replay: an empty row
    assert rows[1]["cats"] == {"short": 32, "reached": 22, "overshoot": 6, "no approach": 0} and rows[1]["past_in_target"] == 10
    assert rows[1]["aim_overshoot_far"] == 4 and not rows[1]["pooled"]
    f1 = {"label": "y", "group_order": ["starting policy", "fine-tune 200k, seed 1", "fine-tune 200k, seeds pooled"],
          "groups": {"starting policy": dict(counts(4, 0, 3, 1, 0), pooled=False), "fine-tune 200k, seed 1": dict(counts(4, 1, 1, 2, 1), pooled=False),
                     "fine-tune 200k, seeds pooled": dict(counts(8, 2, 2, 4, 1, none=1), pooled=True)}}
    rows = OM.rows_of(f1)
    assert [r["name"] for r in rows] == f1["group_order"] and [r["pooled"] for r in rows] == [False, False, True]
    assert rows[2]["cats"]["no approach"] == 1 and rows[2]["replays"] == 8


def test_overshoot_figure_is_drawn_for_the_z1_recount(tmp_path):
    rc = json.load(open(Z1_RECOUNT))
    cap = OM.draw(rc, str(tmp_path / "z1.png"))
    assert os.path.getsize(tmp_path / "z1.png") > 10000
    n2 = rc["n"]["2"]["all"]
    assert "%d replayed episodes in all" % sum(rc["n"][k]["all"]["replays"] for k in rc["n"]) in cap and "N = 2 %d" % n2["aim_overshoot_far"] in cap
    empty = OM.draw({"label": "nothing", "pushlog_dir": "none", "created": "never", "ns": [2], "n": {}}, str(tmp_path / "empty.png"))
    assert os.path.getsize(tmp_path / "empty.png") > 5000 and "0 replayed episodes" in empty                # no crash with no episode at all


def test_a_stamp_is_written_for_a_dry_run(tmp_path):
    rc = {"label": "dry", "pushlog_dir": "none", "created": "today", "ns": [2], "n": {"2": counts(4, 1, 2, 1, 1, past=1)}}
    cap = OM.draw(rc, str(tmp_path / "dry.png"), OM.H.DRY_STAMP)
    assert cap.endswith("DRY RUN THE NUMBERS MEAN NOTHING.") and "N = 2 0" in cap
