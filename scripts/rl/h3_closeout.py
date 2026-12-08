#!/usr/bin/env python3
"""h3 close-out evaluations, run after h3 was made the official push policy (2026-12-07).

    scripts/rl.sh scripts/rl/h3_closeout.py > runs/d2-heavybox-h3/closeout.log 2>&1

1. Forgetting check: frozen L2-s2, the three h1 picks and the three h3 picks on the LIGHT box (0.15 kg, 100 steps, the original
   stage 1 config, centre rule), the 200 clean held-out starts (experiments/test_sets/stage1_large.json).
2. Full pipeline: the r6 rendezvous policy, then each push policy (h1 seeds 1 to 3, h3 seeds 1 to 3) on rendezvous_large.json
   (200 starts) with the h3 box task (heavy box, 130 steps; the episode runs until the 80% overlap rule fires or time runs out),
   both success rules recorded per episode.
Writes experiments/d2-heavybox/h3-overlap/results/closeout.{json,md}. Restart-safe: every evaluation is cached under
runs/d2-heavybox-h3/ (evals_light/ and pipeline_<label>/); the h1_s2 and h3_s1 pipelines from the main run are reused.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import run_h1_heavy_finetune as H  # noqa: E402
import run_h3_overlap as R  # noqa: E402
from copush import cooperation as C  # noqa: E402
from cooperation_report import _pp as pp, paired  # noqa: E402

OUT = os.path.join(R.E, "results")
H1 = {f"h1_s{i}": f"runs/d2-heavybox-h1/s{i}/best.zip" for i in (1, 2, 3)}
H3 = {f"h3_s{i}": f"runs/d2-heavybox-h3/s{i}/best.zip" for i in (1, 2, 3)}


class LightEvaluator(H.Evaluator):
    subdir = "evals_light"


def pc(c):
    return f"{100 * c['rate']:.1f}% ({100 * c['ci'][0]:.1f} to {100 * c['ci'][1]:.1f})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    th = C.threshold_of(R.load_stage(R.CONFIG)[1])
    for p in list(H1.values()) + list(H3.values()) + [H.FROZEN, R.R6]:
        if not os.path.exists(p):
            raise SystemExit(f"missing {p}")
    doc = {"threshold": th, "policies": {k: {"path": v, "sha256": H.sha256(v)} for k, v in {**H1, **H3, "frozen": H.FROZEN}.items()}}

    # 1. forgetting check, light box
    ev = LightEvaluator(R.RUN, H.CONFIG, a.workers)
    light = {k: ev(k, v, "light_clean") for k, v in {"frozen": H.FROZEN, **H1, **H3}.items()}
    doc["light"] = {k: H.summarize(e, th) for k, e in light.items()}
    task = lambda e: float(e["success"])                                                              # noqa: E731
    coop = lambda e: float(C.is_cooperative(e["success"], e["contact_share_a"], th))                  # noqa: E731
    doc["light_paired"] = {
        f"{x}_minus_{y}": {"task": (paired(light, A, B, task)), "cooperative": (paired(light, A, B, coop))}
        for x, y, A, B in (("h3", "frozen", tuple(H3), ("frozen",)), ("h3", "h1", tuple(H3), tuple(H1)))}

    # 2. full pipeline, both rules
    docs = {k: R.pipeline(R.RUN, R.CONFIG, k, v, a.workers, None) for k, v in {**H1, **H3}.items()}
    doc["pipeline"] = {k: R.pipeline_summary(d, th) for k, d in docs.items()}
    eps = {k: sorted(d["episodes"], key=lambda e: e["id"]) for k, d in docs.items()}
    ids = [[e["id"] for e in v] for v in eps.values()]
    assert all(x == ids[0] for x in ids), "pipeline starts differ between policies"
    vals = {"coop_new": lambda e: float(C.is_cooperative(e["push_success_overlap"], e["contact_share_a"], th)),
            "coop_old": lambda e: float(C.is_cooperative(e["push_success_centre"], e["contact_share_a"], th)),
            "task_new": lambda e: float(e["push_success_overlap"]), "task_old": lambda e: float(e["push_success_centre"]),
            "overlap": lambda e: float(e["push_final_overlap"])}
    doc["pipeline_paired"] = {
        name: {k: (paired(eps, A, B, v)) for k, v in vals.items()}
        for name, A, B in (("h3_minus_h1", tuple(H3), tuple(H1)), ("h3_minus_h1_s2", tuple(H3), ("h1_s2",)))}
    H.write_json(os.path.join(OUT, "closeout.json"), doc, indent=1)

    L = ["# h3 close-out: light-box forgetting check and the full pipeline with all three push seeds", "",
         "Written by `scripts/rl/h3_closeout.py`. Deterministic, one episode per start, 95% Wilson intervals for rates. "
         "Paired differences: the seeds averaged per start, in percentage points; measurable = the interval excludes 0 and every "
         "seed is on the same side.", "",
         "## Forgetting check: light box (0.15 kg, 100 steps, centre rule), `experiments/test_sets/stage1_large.json`", "",
         "| policy | n | task success | cooperative success | timeouts | falls |", "|---|---|---|---|---|---|"]
    for k, s in doc["light"].items():
        L.append(f"| {k} | {s['n']} | {pc(s['task'])} | {pc(s['cooperative']['contact'])} | {s['timeouts']['k']} | {s['falls']['k']} |")
    L.append("")
    for name, p in doc["light_paired"].items():
        L.append(f"- {name.replace('_', ' ')}: task {pp(p['task'])}. Cooperative {pp(p['cooperative'])}.")
    L += ["", "## Full pipeline: r6 rendezvous, then the push policy (h3 box task), `experiments/test_sets/rendezvous_large.json`", "",
          "| push policy | n | docked | cooperative, 80% rule | task, 80% rule | cooperative, centre rule | task, centre rule | mean final overlap | push endings |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, s in doc["pipeline"].items():
        o = s["overlap"]
        L.append(f"| {k} | {s['n']} | {s['docked']}/{s['n']} | **{pc(s['new']['cooperative']['contact'])}** | {pc(s['new']['task'])} | "
                 f"{pc(s['old']['cooperative']['contact'])} | {pc(s['old']['task'])} | {o['mean']:.3f} ({o['ci'][0]:.3f} to {o['ci'][1]:.3f}) | "
                 f"{', '.join(f'{r} {n}' for r, n in sorted(s['push_reasons'].items()))} |")
    L.append("")
    for name, p in doc["pipeline_paired"].items():
        L.append(f"- {name.replace('_', ' ')}: cooperative 80% rule {pp(p['coop_new'])}. Cooperative centre rule {pp(p['coop_old'])}. "
                 f"Final overlap x100 {pp(p['overlap'])}.")
    with open(os.path.join(OUT, "closeout.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
