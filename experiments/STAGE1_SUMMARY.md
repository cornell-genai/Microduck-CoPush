# Stage 1 summary: two ducks walk to a heavy box and push it in together

*Written 2026-12-07, updated the same day when h3 seed 1 became the official push policy. This page brings Stage 1 together in one place: what works, the official numbers, what the numbers do not show, and what is left before `main` is tagged `stage1-v1`. It is also raw material for a write-up. Numbers come from the run summaries linked next to them. The h2 and h3 summaries arrive with PRs #30 and #29, and the links to them work once those are merged. The h3 solo counts under the centre rule were recounted from h3's `results/episodes.json`. The cross-machine replay comes from a review of PR #27 on 2026-12-07 that is not in a committed file. The plan by stage is in [ROADMAP.md](../ROADMAP.md).*

## The task and the terms

Two simulated MicroDuck robots start apart, walk to a box and push it into a 40 x 20 cm target. Each duck walks and pushes with frozen, pretrained networks from Pollen Robotics. We train, with reinforcement learning (PPO, Proximal Policy Optimization), the controller on top. Every 0.2 s (one "step") it picks each duck's forward speed and turn rate.

- **Heavy box:** 0.60 kg with a 130-step (26 s) push limit. It is too heavy for one duck to push in alone, and it has been the official task since 2026-11-27. The **light box** (0.15 kg, 100 steps) came first.
- **80% rule (the headline since 2026-12-07):** a success needs at least 80% of the box footprint inside the target, the angle within 15 degrees and both ducks standing, held for 1 s.
- **Centre rule (the earlier rule, reported next to it):** the box centre inside the target instead of 80% of the box. Every result before h3 used it.
- **Cooperative success:** a success in which each duck did at least 25% of the pushing, measured by contact impulse (the contact force on the box added up over the episode). This is the headline number, under the 80% rule.
- **D2:** the per-duck controller used throughout Stage 1. Each duck runs the same network on its own view plus its partner's position and heading.
- **Solo test:** one duck is held still for the whole episode, to check that the other cannot do the task alone.
- **Measurable:** paired on the same starts, the 95% interval excludes 0 and every seed is on the same side.

All rates are on 200 held-out starts the policy never trained on, with 95% intervals.

## What works

1. **Walking to the box (rendezvous).** Pure reinforcement learning never learned to dock (r1 to r4, about 0%). Copying a scripted approach first (r5) docked, but training then undid it: docking ended the episode, and with it the per-step reward. r6 pays the ducks for docking what they give up by ending the episode, and docks 87.0% (81.6 to 91.0) of the time. [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md)
2. **A metric that catches one-duck pushes.** On the light box about half of r6's "successes" had one duck doing under 25% of the pushing. Cooperative success counts only the shared ones. [cooperative-success](d2-rendezvous/cooperative-success/cooperative.md)
3. **A task that forces cooperation (h1).** The light-box push policy, run unchanged on the 0.60 kg box, reaches 24.0% (18.6 to 30.4) cooperative success. Fine-tuned on it (h1), it reaches 60 to 71% across seeds and sets under the centre rule, and in almost every success the ducks split the push close to evenly. No reward term for sharing was needed: the box is the incentive. [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md)
4. **Finishing the push (h3, the official policy).** Under the centre rule, a "success" could leave half the box outside the target. h3 rewards how much of the box is inside and counts success only at 80% inside. The ducks now push the box fully in. Against h1 (three seeds each), cooperative success under the 80% rule rose 13.5 to 18.8 points on the four test sets, with no measurable loss under the centre rule. [h3 summary](d2-heavybox/h3-overlap/SUMMARY.md)
5. **The whole pipeline runs end to end.** The rendezvous policy, then the push policy, on 200 starts from 0.2 to 0.8 m apart: cooperative success 65.0% under the 80% rule and 75.0% under the centre rule, with h3 seed 1.

## Official numbers (2026-12-07)

| part | policy | cooperative success, 80% rule | cooperative success, centre rule | source |
|---|---|---|---|---|
| rendezvous | r6 seed 1 (`d2-rendezvous-r6-s1`) | docks 168 of 200 (84.0%) in the heavy-box pipeline; 87.0% (81.6 to 91.0) in its own light-box run | light box, with the light-box push: 47.0% (40.2 to 53.9), against 36.5% scripted | [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md) |
| push, heavy box | **h3 seed 1** (`d2-push-heavy-h3-s1`, sha256 `2027c2ee...7929`) | **74.5%** (68.0 to 80.0) clean starts; 76.0% (69.6 to 81.4) with the widest start noise (L2) | 80.5% (74.5 to 85.4) clean; 81.5% (75.5 to 86.3) L2 | [h3 summary](d2-heavybox/h3-overlap/SUMMARY.md) |
| full pipeline | r6 seed 1, then h3 seed 1 | **65.0%** (58.2 to 71.3) | 75.0% (68.6 to 80.5) | [h3 close-out](d2-heavybox/h3-overlap/results/closeout.md) |
| full pipeline, three push seeds | r6 seed 1, then h3 seeds 1 / 2 / 3 | 65.0 / 58.5 / 56.0% | 75.0 / 65.0 / 64.0% | [h3 close-out](d2-heavybox/h3-overlap/results/closeout.md) |

For the official policy, task success equals cooperative success on the clean set (74.5% and 80.5%): every win was shared. Solo tests under the 80% rule: 0 of 200 on the clean set with either duck idle, at most 2 of 200 on any set.

Against h1 (the previous official policy) on the same starts, three seeds each averaged per start:

| | 80% rule | centre rule |
|---|---|---|
| heavy box, clean starts | +15.5 (+11.5 to +19.5), measurable | +4.5 (+1.0 to +8.0), measurable |
| full pipeline | +14.8 (+10.7 to +19.0), measurable | +5.8 (+2.4 to +9.3), measurable |

h1 seed 2 under the 80% rule, for reference: 55.0% (48.1 to 61.7) clean, 51.0% in the pipeline. Its centre-rule numbers (71.0% clean, 64.5% pipeline) were the official ones until 2026-12-07.

**Central controller (Anmol, PR #27, open):** the central stand-still policies fine-tuned for 1M steps on the heavy box reach 72.0 to 77.5% cooperative success under the centre rule on clean starts (2 seeds). Against h1, +4.6 (+0.9 to +8.3) clean, with no measurable difference under start noise. They have not been scored under the 80% rule or against h3. [steering](steering/README.md)

## How the push policy was chosen: h1, h2 and h3

All three are D2 push policies fine-tuned on the heavy box, each with 3 seeds. h2 and h3 both start from h1 seed 2.

| | h1 | h2: box mass 0.50 to 0.70 kg per episode | h3: overlap reward and 80% rule |
|---|---|---|---|
| its own decision rule | passed | **failed**: one seed's lone duck passed 10% in two mass thirds (12/66 heavy, 8/67 middle) | **passed**, all three parts |
| centre rule, fixed 0.60 kg, clean starts, cooperative, against h1 seed 2 | 71.0% | +4.0 (-1.0 to +9.0), no measurable difference | +3.7 (-1.6 to +8.9), no measurable difference |
| 80% rule, clean, against h1 seed 2 | 55.0% | not measured | +13.3 (+7.8 to +18.8), **measurable** |
| solo tests, worst cell, centre rule | seed 2: 11/200 (5.5%) in h3's run | 12/66 (18.2%) in the heavy third | 12/200 (6.0%), seed 1 |
| light-box forgetting, task success against the light-box policy | -56.0 points | not run | -52.8 points |
| PR | merged | [#30](https://github.com/cornell-genai/Microduck-CoPush/pull/30), labelled `failed-run` | [#29](https://github.com/cornell-genai/Microduck-CoPush/pull/29) |

h2 is kept on record as a negative result. The likely cause is that a heavier box got a longer step limit, giving one duck time to push it in alone. That is inferred from the success counts, since no solo speed was measured, and one of the two failing cells was in the middle third. [h2 summary](d2-heavybox/h2-mass-range/SUMMARY.md)

## Known limits

- **The ducks see everything.** D2 gets its partner's exact position and heading, and the box and target poses, with no noise and no field of view. "Decentralized" in Stage 1 means each duck picks its own action, not that it knows less. Stage 2 removes the partner from the view. [d1-revisited notes](d1-revisited/NOTES.md)
- **Most failures are timeouts.** h3 seed 1 timed out in 42 of 200 clean-set episodes (h1 seed 2: 86), and timeouts are still its main failure. In the pipeline it timed out in 58 of 200.
- **The heavy-box policies forget the light box.** On the light box, h3's task success is 52.8 points (46.8 to 58.9) below the light-box policy L2-s2 (97.5%), and its cooperative success 8.3 points (4.3 to 12.4) below (50.5%). That is about where h1 is (no measurable difference in task success; h3 is measurably higher on cooperative success). L2-s2 stays the light-box policy. About half of L2-s2's light-box wins are one duck pushing alone (in 94 of its 195 wins the weaker duck did under 10% of the pushing).
- **Results differ between machines.** The same model file, run on Anmol's machine and on this one, gave different episodes: a replay of his frozen seed 1 matched his saved episodes in only 4 of 10 starts. On one machine, results repeat: the November forgetting check was reproduced exactly on 2026-12-07. Compare policies only within one run on one machine.
- **The rendezvous policy was trained on the light box** and has not been retrained for the heavy one. The pipeline numbers use it as it is (168 of 200 dock).
- **Every D2 heavy-box push policy descends from one policy** (L2-s2, then h1 seed 2). Seeds differ only in the PPO seed. h3's seeds spread widely: in the pipeline, 56.0 to 65.0% under the 80% rule.
- **The 80% rule has not been checked by eye at scale.** The partial h1 review (4 of 30 clips) had the reviewer answer "the box did not end up in the target" for all 4, including 2 that the centre rule counted as successes. That is the problem the 80% rule fixes, but 4 clips is too few to measure anything. A 30-clip review session on h3 seed 1 is set up.

## What is needed before tagging `stage1-v1`

Done on 2026-12-07: h3 seed 1 confirmed as the official push policy, with the 80% rule as the headline; the h3 seeds released with their hashes (checked by download); the light-box forgetting check; the full pipeline with all three push seeds under both rules; h2 opened as a failed run (#30); the h1 review labels committed as a partial session.

Still open (the lead merges and tags):
1. **Merge PR #29 (h3)**, then **PR #30 (h2)**. They conflict with each other in three files, so #30 needs main merged into it after #29. This docs PR links to both summaries.
2. **Review of h3 seed 1** (30 clips, weighted suspicious 3, success 1, failure 1): the session is set up, labelling is pending. Then commit the labels. The review tool v2 is PR #26.
3. **PR #27 (Anmol, central controller):** release the models, state the comparison as a policy comparison, and fix the failing config test. Then merge or close it.
4. **Merge this docs PR (#28)** after #29 and #30.
5. Optional: add D1 (`runs/decentral-p2-d1/model.zip`) to the release if Stage 2 reuses it rather than distilling afresh.

## Links

- Rendezvous: [r6 summary](d2-rendezvous/r6-dock-payout/SUMMARY.md); docking spot sweep: [docking-sweep](d2-steering/docking-sweep/SUMMARY.md); steering and start noise: [d2-steering](d2-steering/README.md)
- Metric: [cooperative-success](d2-rendezvous/cooperative-success/cooperative.md)
- Heavy box: [h0 mass investigation](d2-heavybox/h0-mass-investigation/), [h1 summary](d2-heavybox/h1-heavy-finetune/SUMMARY.md), [h2 summary](d2-heavybox/h2-mass-range/SUMMARY.md) (failed run), [h3 summary](d2-heavybox/h3-overlap/SUMMARY.md) and [close-out](d2-heavybox/h3-overlap/results/closeout.md)
- Central controller: [steering](steering/README.md)
- Stage 2 input: [d1-revisited notes](d1-revisited/NOTES.md)
- Older results: [HISTORY.md](HISTORY.md)
