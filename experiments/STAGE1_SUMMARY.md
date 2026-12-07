# Stage 1 summary: two ducks walk to a heavy box and push it in together

*Written 2026-12-07. This page brings Stage 1 together in one place: what works, the official numbers, what the numbers do not show, and what is left before `main` is tagged `stage1-v1`. It is also raw material for a write-up. Numbers come from the run summaries linked next to them. The h2 and h3 numbers come from their summaries on branches `d2-massrange` and `d2-overlap` (not yet merged), and the h3 solo counts under the old rule were recounted from h3's `results/episodes.json`. The cross-machine replay and the review-label count come from reviews done on 2026-12-07 that are not yet in a committed file. The plan by stage is in [ROADMAP.md](../ROADMAP.md).*

## The task and the terms

Two simulated MicroDuck robots start apart, walk to a box and push it into a 40 x 20 cm target. Each duck walks and pushes with frozen, pretrained networks from Pollen Robotics. We train, with reinforcement learning (PPO, Proximal Policy Optimization), the controller on top. Every 0.2 s (one "step") it picks each duck's forward speed and turn rate.

- **Heavy box:** 0.60 kg with a 130-step (26 s) push limit. It is too heavy for one duck to push in alone, and it has been the official task since 2026-11-27. The **light box** (0.15 kg, 100 steps) came first.
- **Task success:** the box centre ends inside the target, the angle is within 15 degrees and both ducks are standing, held for 1 s.
- **Cooperative success:** task success, and each duck did at least 25% of the pushing, measured by contact impulse (the contact force on the box added up over the episode). This is the headline number.
- **Overlap rule (h3 only):** success needs at least 80% of the box footprint inside the target, not just its centre.
- **D2:** the per-duck controller used throughout Stage 1. Each duck runs the same network on its own view plus its partner's position and heading.
- **Solo test:** one duck is held still for the whole episode, to check that the other cannot do the task alone.
- **Measurable:** paired on the same starts, the 95% interval excludes 0 and every seed is on the same side.

All rates are on 200 held-out starts the policy never trained on, with 95% intervals.

## What works

1. **Walking to the box (rendezvous).** Pure reinforcement learning never learned to dock (r1 to r4, about 0%). Copying a scripted approach first (r5) docked, but training then undid it: docking ended the episode, and with it the per-step reward. r6 pays the ducks for docking what they give up by ending the episode, and docks 87.0% (81.6 to 91.0) of the time. [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md)
2. **A metric that catches one-duck pushes.** On the light box about half of r6's "successes" had one duck doing under 25% of the pushing. Cooperative success counts only the shared ones. [cooperative-success](d2-rendezvous/cooperative-success/cooperative.md)
3. **A task that forces cooperation.** The light-box push policy, run unchanged on the 0.60 kg box, reaches 24.0% (18.6 to 30.4) cooperative success. Fine-tuned on it (h1), it reaches 60 to 71% across seeds and sets, and in almost every success the ducks split the push close to evenly. No reward term for sharing was needed: the box is the incentive. [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md)
4. **Finishing the push (h3).** Rewarding how much of the box is inside the target, and counting success only at 80% inside, makes the ducks push the box fully in rather than just over the edge. On the test sets, cooperative success under the stricter rule rose about 15 points against h1, with no measurable loss under the old rule. Results on branch `d2-overlap`, `experiments/d2-heavybox/h3-overlap/SUMMARY.md` (not yet merged).
5. **The whole pipeline runs end to end.** The rendezvous policy, then the heavy-box push policy, on 200 starts from 0.2 to 0.8 m apart: cooperative success 64.5% (57.7 to 70.8) with h1 seed 2.

## Official numbers (as of 2026-12-07)

| part | policy | cooperative success | task success | source |
|---|---|---|---|---|
| rendezvous | r6 seed 1 | docks 87.0% (81.6 to 91.0); with the light-box push: 47.0% (40.2 to 53.9) against 36.5% scripted | | [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md) |
| push, heavy box (official now) | h1 seed 2 (`d2-push-heavy-h1-s2` on the policy release) | 71.0% (64.4 to 76.8) clean starts; 65.0% (58.2 to 71.3) with the widest start noise (L2) | 71.0% (64.4 to 76.8) clean | [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md) |
| full pipeline | r6 seed 1, then h1 seed 2 | 64.5% (57.7 to 70.8); one push seed, preliminary | 69.5% (62.8 to 75.5) | [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md) |
| push, central controller (Anmol) | central stand-still policies fine-tuned 1M steps | 72.0 to 77.5% clean (2 seeds); +4.6 (+0.9 to +8.3) against h1 on clean starts, no measurable difference with start noise | | [steering](steering/README.md), PR #27 (open) |

## Which push policy should be official: h1, h2 or h3

All three are D2 push policies fine-tuned on the heavy box, each with 3 seeds. h2 and h3 both start from h1 seed 2.

| | h1 (official now) | h2: box mass 0.50 to 0.70 kg per episode | h3: overlap reward and 80% rule |
|---|---|---|---|
| its own decision rule | passed | **failed**: one seed's lone duck passed 10% in two mass thirds (12/66 heavy, 8/67 middle) | **passed**, all three parts |
| fixed 0.60 kg, clean starts, cooperative (old centre rule), against h1 seed 2 | 71.0% | +4.0 (-1.0 to +9.0), no measurable difference | +3.7 (-1.6 to +8.9), no measurable difference |
| same, L2 starts | 65.0% (64.5% in h3's run) | +3.7 (-1.4 to +8.8), no measurable difference | +5.8 (+0.4 to +11.2), no measurable difference (one seed below 0) |
| cooperative success, 80% rule, clean, against h1 seed 2 | 55.0% | not measured | +13.3 (+7.8 to +18.8), **measurable** |
| mean share of the box inside the target, clean | 0.60 | not measured | 0.72 to 0.81 by seed; +16.2 points, **measurable** |
| solo tests, worst cell, old centre rule | seed 2: 11/200 (5.5%) in h3's run | 12/66 (18.2%) in the heavy third; 10.5% on the fixed 0.60 kg box | 12/200 (6.0%), seed 1 |
| full pipeline, one push seed, against h1 seed 2 on the same starts | 64.0% old rule, 51.0% 80% rule (h3's environment) | +11.0 (+5.5 to +16.5), mass drawn per start | 75.0% old rule (+11.0, +5.1 to +16.9), 65.0% 80% rule (+14.0, +7.3 to +20.7) |
| light-box forgetting check | forgot: task success -56.0 points | not run | not run |

The h2 and h3 rows are not from identical environments. h2's are from its own run script. In h3's environment the episode continues after the centre enters, so its old-rule numbers count "held 1 s at some point". The h1 baselines in each column come from the run that column belongs to.

**Recommendation, for the lead to confirm (nothing has been changed on the strength of it): h3 seed 1** (`runs/d2-heavybox-h3/s1/best.zip`, step 2,002,944, sha256 `2027c2ee4ee72dc845bbba4926e32415fdf08762f065494422be71ef006c7929`, local only) becomes the official push policy.
- It passed the rule written before the run. h2 failed its rule, and h1 is the baseline both were measured against.
- Under the stricter 80% rule, h3 (three seeds averaged) wins measurably more than h1 on every set, and seed 1 is its best pick. Under the old rule it is level with h1 or better, so nothing is given up.
- It is the best single h3 pick on every test set, and in the full pipeline it adds 11 to 14 points over h1 seed 2 (one seed each, so preliminary).
- Its solo pushes under the old rule are about as frequent as h1's: 74 against 71 in 2,000 solo episodes each.

**Before adopting it:** release it with its hash, run the light-box forgetting check (not run for h2 or h3), and decide whether the headline switches to the 80% rule. If it switches, the h1 numbers in this page must be quoted under that rule too (55.0% clean, not 71.0%). The alternative is to keep h1 seed 2 and list h3 as the next version.

## Known limits

- **The ducks see everything.** D2 gets its partner's exact position and heading, and the box and target poses, with no noise and no field of view. "Decentralized" in Stage 1 means each duck picks its own action, not that it knows less. Stage 2 removes the partner from the view. [d1-revisited notes](d1-revisited/NOTES.md)
- **Most failures are timeouts.** For h1, 47 to 71 of 200 episodes per seed and set ran out the 130 steps. In about half of those timeouts one duck did under 10% of the pushing. h3 cut timeouts (h3 seed 1: 42 on the clean set, against 86 for h1 seed 2), but they are still its main failure.
- **The heavy-box policies forgot the light box.** h1's task success on the light box fell 56.0 points (50.9 to 61.1), and its cooperative success fell 17.0 points (12.4 to 21.6). The light-box policy (L2-s2) stays the light-box one. h2 and h3 were not checked.
- **Results differ between machines.** The same model file, run on Anmol's machine and on this one, gave different episodes: a replay of his frozen seed 1 matched his saved episodes in only 4 of 10 starts. Compare policies only within one run on one machine, and say which machine.
- **The rendezvous policy was trained on the light box** and has not been retrained for the heavy one. The pipeline numbers use it as it is.
- **The full pipeline was run with one push seed** (h1 seed 2; h2 seed 3 in h2's run; h3 seed 1 in h3's run), so pipeline numbers are preliminary.
- **Every D2 heavy-box push policy descends from one policy** (L2-s2, then h1 seed 2). Seeds differ only in the PPO seed.
- **The metric has not been checked by eye at scale.** The review tool (a page that has a person label replayed episodes before seeing the metric's verdict) has 4 of 30 h1 episodes labelled so far.

## What is needed before tagging `stage1-v1`

1. **Confirm the official push policy** (h3 seed 1 recommended, or keep h1 seed 2) and the headline success rule (centre or 80% overlap).
2. **If h3:** push and merge branch `d2-overlap`, add the h3 picks to the policy release with their hashes, and run the light-box forgetting check.
3. **Full pipeline with all three push seeds** of the chosen policy, on `rendezvous_large.json` (200 starts), so the pipeline number is no longer one seed.
4. **h2:** push and merge branch `d2-massrange` as a recorded negative result, or link its summary from here.
5. **Review labels:** finish (or commit as they are) the h1 review labels, 4 of 30 now, in `experiments/d2-heavybox/h1-heavy-finetune/reviews/`, through PR #26 (review tool v2).
6. **PR #27 (Anmol, central controller on the heavy box):** release the models, state the comparison as a policy comparison (training histories differ), and fix the failing config test (`experiments/steering/heavy-box/config.yaml` is missing from the heavy-config list). Then merge or close it.
7. **This docs reorganization** merged.
8. Optional: add D1 (`runs/decentral-p2-d1/model.zip`) to the release if Stage 2 reuses it rather than distilling afresh.

## Links

- Rendezvous: [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md); docking spot sweep: [docking-sweep](d2-steering/docking-sweep/SUMMARY.md); steering and start noise: [d2-steering](d2-steering/README.md)
- Metric: [cooperative-success](d2-rendezvous/cooperative-success/cooperative.md)
- Heavy box: [h0 mass investigation](d2-heavybox/h0-mass-investigation/), [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md); h2 and h3 summaries are on branches `d2-massrange` and `d2-overlap` (`experiments/d2-heavybox/h2-mass-range/SUMMARY.md`, `experiments/d2-heavybox/h3-overlap/SUMMARY.md`), to be linked here once merged
- Central controller: [steering](steering/README.md)
- Stage 2 input: [d1-revisited notes](d1-revisited/NOTES.md)
- Older results: [HISTORY.md](HISTORY.md)
