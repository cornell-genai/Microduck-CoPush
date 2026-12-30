# Roadmap

The plan, by stage. Each stage has a goal, an owner, a branch, a status, a decision rule (what "done"
means, written before the work) and links to its results. Owners edit their own stage's section;
decisions are added at the bottom, one dated line each. Rules for every experiment are in
[AGENTS.md](AGENTS.md); the older result tables are in [experiments/HISTORY.md](experiments/HISTORY.md).

**Terms used throughout.** *Task success:* at least 80% of the box ends inside the target (angle within
15 degrees, both ducks standing, held 1 s); this "80% rule" is the headline since 2026-12-07. The earlier
*centre rule* (only the box centre inside) is reported next to it, and every result before h3 used it.
*Cooperative success:* task success and each duck did at least 25% of the pushing, measured by contact
impulse (the contact force on the box, added up over the episode). It is the headline number everywhere. *Heavy box:* 0.60 kg with a 130-step (26 s) push limit, the
official task since 2026-11-27; one duck cannot push it in alone. *Light box:* the original 0.15 kg box
with a 100-step limit. *Central:* one network sees the whole scene and commands every duck.
*Per-duck (decentralized):* every duck runs the same network on its own view; *D2* also sees its
partner's position and heading, *D1* does not. *Measurable:* the paired 95% interval over the same
starts excludes 0 and every seed is on the same side. *Solo test:* one duck is held still for the whole
episode, to check that the other cannot do the task alone.

## Final goal

A team of ducks, each deciding for itself from what it can sense, starts anywhere near a box and
pushes it into the target together, and the same policy keeps working as the team grows.

## Stage 1: two-duck cooperative push (closed 2026-12-08, tag `stage1-v1`)

- **Goal:** two ducks start apart, walk to the box, and push the heavy box into the target together.
- **Owners:** Ashwin (per-duck D2 pipeline, the official one), Anmol (central controller).
- **Branches:** all merged to `main` (h3 in [PR #29](https://github.com/cornell-genai/Microduck-CoPush/pull/29),
  h2 as a failed run in [PR #30](https://github.com/cornell-genai/Microduck-CoPush/pull/30)) except Anmol's
  heavy-box central work (`steering`, [PR #27](https://github.com/cornell-genai/Microduck-CoPush/pull/27))
  and the review tool v2 (`review-tool-v2`, [PR #26](https://github.com/cornell-genai/Microduck-CoPush/pull/26)),
  which are not needed for the tag.
- **Status (2026-12-08):** closed. The pipeline works and the numbers are in
  [experiments/STAGE1_SUMMARY.md](experiments/STAGE1_SUMMARY.md). The push policy is h3 seed 1; its
  release, forgetting check and three-seed pipeline are done, and the 80% rule is the default.
- **Decision rule (what "done" meant):** on 200 held-out starts, the rendezvous-then-push pipeline
  reaches cooperative success measurably above the scripted baseline, and the push policy's cooperative
  success is measurably above the light-box policy's on the heavy box with both solo tests under 10%.
  Both hold.

### Official policies

| part | policy | result (200 held-out starts, 95% interval) | where |
|---|---|---|---|
| rendezvous (walk to the box and dock) | r6 seed 1, `runs/d2-rendezvous-r6-dock-payout/s1/model.zip` | docks 87.0% (81.6 to 91.0); with the light-box push policy, cooperative success 47.0% (40.2 to 53.9) against 36.5% scripted | [r6 summary](experiments/d2-rendezvous/r6-dock-payout/SUMMARY.md) |
| push (heavy box) | h3 seed 1, `runs/d2-heavybox-h3/s1/best.zip` (`d2-push-heavy-h3-s1` on the release) | cooperative success 74.5% (68.0 to 80.0) on clean starts, 76.0% (69.6 to 81.4) with the widest start noise; centre rule 80.5% and 81.5%. h1 seed 2, the previous one: 55.0% clean under the 80% rule (71.0% under the centre rule) | [h3 summary](experiments/d2-heavybox/h3-overlap/SUMMARY.md) |
| full pipeline (rendezvous, then push, heavy box) | r6 then h3 seed 1 | cooperative success 65.0% (58.2 to 71.3); centre rule 75.0% (68.6 to 80.5). Push seeds 2 and 3: 58.5% and 56.0% | [h3 close-out](experiments/d2-heavybox/h3-overlap/results/closeout.md) |

### How Stage 1 was built (one line each; the numbers are in the linked summaries)

- **Steering and start noise** ([d2-steering](experiments/d2-steering/README.md)): a stand-still action
  let one duck wait while the other turns the box (long-turn side 15% to 74%); training on wider duck
  start noise (L2) made the policy robust to it. The
  [docking spot sweep](experiments/d2-steering/docking-sweep/SUMMARY.md) showed the rendezvous must land
  within about 2 cm.
- **Rendezvous r1 to r7** ([d2-rendezvous](experiments/d2-rendezvous/r6-dock-payout/SUMMARY.md)): pure
  reinforcement learning (r1 to r4, four reward designs) docked about 0% of the time; copying a scripted
  approach first (r5, behaviour cloning) was the first to dock, but docking collapsed during training
  because docking ended the episode and gave up the per-step reward; r6 pays docking what it gives up
  (the "docking payout") and is the official policy; r7 (3M steps) added nothing measurable.
- **The cooperative success metric** ([cooperative-success](experiments/d2-rendezvous/cooperative-success/cooperative.md),
  2026-11-25): the old task-success count included solo pushes; in about half of r6's successes one duck
  did under 25% of the pushing. The new headline needs both ducks to push.
- **Heavy box h0 to h3** ([d2-heavybox](experiments/d2-heavybox/h1-heavy-finetune/SUMMARY.md)): h0
  measured how heavy a box one duck cannot move (0.60 kg); h1 fine-tuned the push policy on it and
  cooperative success went from 24 to 28% to 60 to 71%, with no sharing reward: the task itself forced
  cooperation (the "lazy agent" problem, fixed through the task rather than the reward). h2 drew the box
  mass per episode from 0.50 to 0.70 kg with a step limit scaled to the mass ([h2 summary](experiments/d2-heavybox/h2-mass-range/SUMMARY.md), PR #30, a failed run): cooperative success rose 7 to 9
  points on held-out starts but a lone duck passed 10% in the heavy and middle thirds, so it failed its rule. h3
  rewarded how much of the box is inside the target and counted success only at 80% inside ([h3 summary](experiments/d2-heavybox/h3-overlap/SUMMARY.md), PR #29): it passed its rule, and on
  the test sets cooperative success under the 80% rule rose 13.5 to 18.8 points against h1 with no
  measurable loss under the centre rule. h3 seed 1 is the official push policy. The comparison is in the
  [Stage 1 summary](experiments/STAGE1_SUMMARY.md#how-the-push-policy-was-chosen-h1-h2-and-h3).
- **Review tool** ([scripts/review](scripts/review/), v1 merged, v2 in PR #26): a page that replays
  evaluation episodes and has a person label them before seeing what the metric said, so we can measure
  how often a person disagrees with the metric.
- **Central controller on the heavy box** (Anmol, [steering](experiments/steering/README.md), PR #27):
  the central stand-still policies fine-tuned for 1M steps reach 72.0 to 77.5% cooperative success on
  clean starts (2 seeds). Against D2 (h1) on the same starts: +4.6 points (+0.9 to +8.3) clean, no
  measurable difference with start noise; training histories differ, so this is a policy comparison,
  not an architecture comparison.
- **Earlier, light box:** Stage 1 random box pose, the central vs decentralized comparisons (D1, D2,
  distilled, from scratch) and partner sensing by chirps are in [experiments/HISTORY.md](experiments/HISTORY.md)
  and [experiments/README.md](experiments/README.md).

## Stage 2: no-partner per-duck policy

- **Owner:** Ashwin. **Branch:** `decentralized-nopartner`. **Folder:** `experiments/decentralized-nopartner/`.
- **Goal:** a per-duck push policy that sees only itself, the box and the target, relative to itself,
  with a short history of recent observations so it can feel the partner through the box's motion. No
  partner positions.
- **Why it matters:** with full state, "decentralized" only means each duck picks its own action; the
  information is the same as central. Removing the partner information makes the central vs
  decentralized comparison real, and removes the fixed "one partner" slot, so the same policy can run
  with any number of ducks (Stage 3).
- **Method:** distil from the official Stage 1 push policy (the teacher sees the full state, the student
  only its own view with `obs.history_steps` greater than 1), then fine-tune with PPO on the heavy box.
  Push phase only (the ducks start docked, with L2 start noise). The D1 code path from November
  (`include_partner: false`) still works on main and the history setting already exists; what has to
  change is the distillation script (its teacher is central, h1 is per-duck) and an `@own` option in the
  heavy-box evaluation scripts. Details and the D1 re-score:
  [experiments/d1-revisited/NOTES.md](experiments/d1-revisited/NOTES.md).
- **Decision rule:** the student's cooperative success on the heavy-box check set is within 5 points of
  the teacher's (paired on the same starts, 3 seeds averaged, the 95% interval's lower end above
  -5 points), with both solo tests under 10%. If it falls short, the fallback is seeing neighbours only
  within a short range (a distance-limited partner view).
- **Status:** starting 2026-12-08, after the Stage 1 tag.

## Stage 3: scaling to more ducks (starts after Stage 2 passes)

- **Question:** as the team grows from 1 to 2 to 3 ducks (4 if the physics allows), how do central and
  per-duck control compare, in cooperative success and in the training needed for each new team size?
- **Shared setup, built once and used by both branches** (on `main` or a shared branch, never copied
  into both scaling branches; whoever builds it first opens a PR to main, the other merges main):
  - N ducks start docked along a box widened to fit them;
  - the box mass is set so that N-1 ducks cannot push it and N can (measured, as h0 did for N=2);
  - per-N check and test sets, 200 starts each, with the same box, target and distance distributions;
  - the step limit checked for each N (two-duck margin rule as in the heavy-box plans);
  - cooperative success generalized to "each duck does at least 1/(2N) of the pushing".
  - Physics note: the window between what N-1 and N ducks can move shrinks with N (2x at N=2, 1.25x at
    N=5), so 5 ducks may not be possible; 4 is to be checked.
- **decentralized-scale** (owner: Ashwin, branch `decentralized-scale`, folder
  `experiments/decentralized-scale/`): run the Stage 2 policy on N ducks with no changes (zero-shot),
  then fine-tune it for 50k, 200k and 1M steps; compare with a specialist trained only on that N with
  a full budget.
- **centralized-scale** (owner: Anmol, branch `centralized-scale`, folder
  `experiments/centralized-scale/`): the central controller retrained for each N (its inputs and
  outputs depend on N), on the same tasks with a fixed training budget; "not reached within budget" is
  a valid result.
- **Fairness rules:** compare at equal training steps; give both the same kind of warm start; run every
  comparison inside one experiment on the same machine type (the same policy gives different episodes
  on different machines); 3 seeds for headline points.
- **Headline graphs:** cooperative success against N (lines: per-duck zero-shot, per-duck fine-tuned,
  central); training steps to reach the specialist's level against N.
- **Decision rule (set now):** per-duck control "scales" if, at N=3, fine-tuning from the N=2 policy
  reaches within 5 points of the N=3 specialist using under 20% of the specialist's training steps.
- **Rendezvous for N ducks** comes after the push-phase results exist.
- **Shared setup status (2026-12-30, branch `scaling-env`, folder `experiments/stage3-scaling/`):** built
  for N = 1 to 5. The environment takes `env.n_ducks` (1 to 5; 2 is the default and reproduces Stage 1
  bit for bit: 20 of 20 h3 seed-1 episodes replayed identical). Per N: ducks 0.20 m apart (the first
  spacing with no duck-duck contact under L2 start noise), box length 0.28 + 0.20 (N - 2) m, mass and
  step limit from open-loop speed sweeps (1 duck 0.45 kg / 115 steps, 2 ducks 0.60 kg / 130 as today,
  3 ducks 1.20 kg / 117, 4 ducks 1.80 kg / 135, 5 ducks 2.70 kg / 198), 200-start check, clean and L2
  test sets per N drawn from one shared pose pool. The planned window rule (N - 1 ducks cover at most
  0.7 x the 10th-percentile entry distance in the time N ducks need for 1.3 x the 90th) has no
  solution at any N, including today's N = 2 task, so masses were chosen by the N - 1 speed ratio
  instead (details in `experiments/stage3-scaling/SETUP.md`). Which N "works" is a training question
  and is open: no Stage 3 policy has been trained.
- **Status:** shared setup built (PR from `scaling-env`); training not started.

## Later (not scheduled)

Realistic sensing (a camera field of view, missed partner sightings, memory; the chirp and vision
settings from November are built and off by default), rendezvous for N ducks, real robots.

## Standards for every experiment

The full list is in [AGENTS.md](AGENTS.md). In short: the heavy box unless a light-box config is pinned
on purpose; cooperative success as the headline with task success next to it; fixed 200-start test sets
and a separate check set for picking checkpoints; 95% intervals and paired comparisons; 3 seeds for
training results; a PLAN.md with the decision rule committed before launch; model files on the policy
release with hashes; watch clips (review tool) before trusting a new metric.

## Decisions so far

- 2026-12-07: the project is organized by stage. Stage 1 closes with the `stage1-v1` tag; Stage 2 is the
  no-partner per-duck policy (Ashwin); Stage 3 compares per-duck and central control as the team grows
  (Ashwin per-duck, Anmol central) on a shared N-duck setup.
- 2026-12-07: h2 (random box mass 0.50 to 0.70 kg) is not adopted: cooperative success rose, but a lone
  duck passed 10% in the heavy third (longest step limit) and in the middle third. A shorter heavy-end
  limit is the next thing to try if the mass range is revisited. It stays on record as a failed run
  (PR #30).
- 2026-12-07: h3 seed 1 is the official heavy-box push policy (it passed its decision rule; h2 did not),
  and the 80% rule is the headline metric, with the centre rule reported next to it. L2-s2 stays the
  light-box policy: h3, like h1, forgets the light box.
- 2026-11-27: the heavy box (0.60 kg, 130 steps) is the official push task and the default config;
  every earlier config pins the light box.
- 2026-11-25: cooperative success (contact impulse, 25%) is the headline metric; every eval reports it
  next to task success.
- 2026-11-21: keep the central stand-still action (Anmol): +30.2 points overall against matched
  controls on the light box.
- 2026-11-15: results are reported on 200-start sets with 95% intervals; the 50-start comparisons were
  mostly noise. Partner sensing tests (chirps, vision) wait until the ducks start apart.
- 2026-11-13: Anmol and Winston work on the central controller; Ashwin on decentralized. The default
  controller in `configs/copush.yaml` is central; D2 stays selectable.
- 2026-11-12: D2 (own view plus partner) matched the central controller on the light box; on 200 starts
  D2 does not measurably beat D1 (seeing the partner does not help when the ducks start side by side).

## Open questions

- After distillation, should the ducks share one network or have separate ones? (Stage 2 keeps one.)
- How much history does a no-partner duck need to feel its partner through the box?
- How far apart can the ducks start before walking to the box dominates training time?
- How do the N-duck test sets keep the "N-1 cannot, N can" window as N grows?
