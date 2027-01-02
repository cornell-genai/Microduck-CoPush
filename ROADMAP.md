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

- **Owner:** Ashwin. **Branch:** `decentralized-nopartner`. **Folder:** `experiments/stage2-nopartner/` (first run: [n1-distill](experiments/stage2-nopartner/n1-distill/PLAN.md)).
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
  heavy-box evaluation scripts (both done 2026-12-09: `scripts/rl/distill.py` takes a per-duck teacher,
  the evaluation scripts take `@own` / `@partner` and `@hist:N` tags, and a policy trained without history
  can act inside an env that stacks views). Details and the D1 re-score:
  [experiments/d1-revisited/NOTES.md](experiments/d1-revisited/NOTES.md).
- **Decision rule:** the student's cooperative success on the heavy-box check set is within 5 points of
  the teacher's (paired on the same starts, 3 seeds averaged, the 95% interval's lower end above
  -5 points), with both solo tests under 10%. If it falls short, the fallback is seeing neighbours only
  within a short range (a distance-limited partner view).
- **Status (2026-12-30): passed.** n1 (teacher h3 seed 1; the student sees no partner entries and its last 4
  views; distillation with 3 DAgger rounds, then PPO, 3 seeds, 2M duck steps each, as h3) beats the teacher on the
  check set by 5.5 points of cooperative success (+0.1 to +10.9, 3 seeds, measurable) with 0% solo-test success,
  and shows no measurable difference from the teacher on any of the four 200-start test sets (clean 73.5, 78.0 and
  75.5% against 74.5%). Long clockwise turns stay the weak spot for every policy (32 to 59% against the teacher's
  41 to 46%). Summary: [experiments/stage2-nopartner/n1-distill/SUMMARY.md](experiments/stage2-nopartner/n1-distill/SUMMARY.md);
  plan: [PLAN.md](experiments/stage2-nopartner/n1-distill/PLAN.md). The three picks are on the policy release as
  `d2-push-nopartner-n1-s1/s2/s3`.
- **n2, more big turns in training (2026-12-31): did not pass.** n1 seed 1 fine-tuned for 1M steps with about half of
  training starts needing a turn above +45 degrees (3 seeds). On the check set, cooperative success on turns needed above
  15 degrees is -5.0 points against n1 seed 1 (-10.6 to +0.7, no measurable difference) and overall -4.3 (-8.3 to -0.3,
  measurably worse); solo tests 0%. No measurable difference overall on any of the four test sets. n1 seed 1 stays the
  Stage 2 policy. Read first: [experiments/stage2-nopartner/n2-turning/README.md](experiments/stage2-nopartner/n2-turning/README.md).
  D1's November model is on the policy release as `stage1-d1` (hash in `policies/manifest.json`).

## Stage 3: scaling to more ducks (starts after Stage 2 passes)

The full plan is [experiments/stage3-scaling/PLAN.md](experiments/stage3-scaling/PLAN.md); read it
before starting Stage 3 work. In short:

- **Question:** can ducks split up a coordinated turn without being told who does what? To rotate the
  box, the ducks on the outside of the turn must push harder and the inside ducks less, and with more
  ducks on a longer box each duck's job depends on where it stands. We compare a central controller
  (one network sees and commands every duck) with one shared per-duck policy (each duck sees only
  itself, the box and the target) at every team size: how well each does, how much training each new
  team size costs, and whether each learns the "outer ducks push harder" pattern. Expectation: central
  does as well or better when trained per team size; per-duck is much cheaper to extend. At 2 ducks the
  two are level (central against h3: +0.08 points clean, -1.25 noisy, from PR #27).
- **Shared setup (built, PR #32, folder `experiments/stage3-scaling/`):** N = 1 to 5 ducks docked
  along a box that grows 20 cm per duck; mass set so a team with one duck held still moves the box at
  most half as fast (1 duck 0.45 kg / 115 steps, 2 ducks 0.60 kg / 130 as today, 3 ducks 1.20 kg / 117,
  4 ducks 1.80 kg / 135, 5 ducks 2.70 kg / 198); a check set and clean and L2 test sets of 200 starts
  per N; cooperative success is each duck at least 1/(2N) of the pushing. 2 ducks reproduces today's
  task bit for bit. Details in `experiments/stage3-scaling/SETUP.md`.
- **Scope:** the push phase only (ducks start docked, clean and L2 noise). A short approach and then
  rendezvous for N ducks come later. The steering range (box start angle up to 45 degrees) stays until Stage 2's
  per-angle results are in.
- **decentralized-scale** (owner: Ashwin, folder `experiments/stage3-scaling/decentralized/`): the Stage 2
  student on N = 1 to 5 with no changes (zero-shot), then fine-tuned for 50k, 200k and 1M steps, against
  a specialist trained only on that N for 2M steps from the same student. Decision rule: per-duck
  "scales" if, at N = 3, fine-tuning from the 2-duck student reaches within 5 points of the N = 3
  specialist using under 20% of its steps.
  **Box design changed on 2027-01-01 for N = 3, 4, 5: 0.30 kg of box per duck** (0.90, 1.20, 1.50 kg; before 1.20,
  1.80, 2.70 kg) with step limits that count turning time (365, 403, 617 steps; before 117, 135, 198). The old
  sizing overloaded the ducks at N = 4 and 5 and made the long box nearly impossible to turn
  (`experiments/stage3-scaling/box-design/FINDINGS.md`). Cooperation is read from cooperative success; the
  one-duck-held-still test is reported as a cost.
  **Zero-shot (z1, n1 seed 1, one seed, 400 test starts per N): cooperative success 15.0% at N = 1 and 67.8% at
  N = 2; on the new boxes (2027-01-01) 5.0%, 2.0% and 0.0% at N = 3, 4 and 5; on the old boxes (2026-12-31) 0 of
  400 at all three.** On the new boxes the box tips over in 54%, 59% and 56% of the episodes, and the 3-duck team
  does better with one duck held still (38, 97, 106 task successes of 200 against 15).
  **The fine-tune run (f1) at N = 3 was stopped early on 2027-01-01 and its rule is not scored**: three fine-tune
  seeds and one specialist seed showed no measurable gain in cooperative success over the untrained 5% on the check
  set, with the box tipping in 37% to 60% of episodes (`experiments/stage3-scaling/decentralized/f1-finetune/SUMMARY.md`). The
  scripted-controller gate that blocked f1 on 2026-12-31 was retired on 2027-01-01: it mostly measured a weak
  controller (straight-push progress 50.7% at N = 3 against the 80% needed, but only 54.1% at N = 2).
  **Tipping and the box shape (2027-01-01, N = 3 only):** the ducks push at the top rear edge of the box and the
  learned policy rolls it over (tipped or propped up in 135 of 200 check episodes at N = 3, 7 of 200 at N = 2). Of
  three shapes tried with the scripted controller, a 14 cm deep box (instead of 10) was chosen by a rule fixed
  beforehand: 0 of 400 tipped or propped (`experiments/stage3-scaling/box-design/TIPPING.md`).
  **Learnability check (l1) on that box: not a clean pass.** Tipping is fixed (0 of 200 tipped or propped) and the
  untrained 2-duck policy gets 44 of 200 (22%) at N = 3, but two specialist seeds trained for 1M duck steps (332k
  simulator steps) stay flat around 25 to 30%. The rule passes as written only at each seed's best of five noisy
  checkpoints (65 and 63 of 200, line 60). Ducks fall in 30% to 47% of episodes and big turns are unsolved
  (`experiments/stage3-scaling/decentralized/l1-learnable/SUMMARY.md`).
  **Spacing test (s1), evaluation only:** starting the 3 ducks 30 cm apart on a 0.68 m box does not confirm
  crowding as the main cause by its rule: falls drop (86 to 34 and 73 to 39 of 200) but ducks still touch in 68%
  and 52% of steps (`experiments/stage3-scaling/decentralized/s1-spacing/SUMMARY.md`). One seed each, check set.
  **Box-ends test (s2):** the same 0.68 m box with ducks 20 cm apart gives 66 and 51 falls, so by its rule it is
  "both, or not settled": box length and spacing each account for part of the drop
  (`experiments/stage3-scaling/decentralized/s2-box-ends/SUMMARY.md`).
  **Neighbour information (g1, exploratory, 2027-01-02):** giving each duck its 2 nearest teammates' position,
  heading, speed and contact is not shown to help at 3 ducks by its rule: 52 and 44 cooperative successes on the
  137 starts with turn needed up to +45 degrees against l1's 64 and 49, and 2-duck success fell from 120 to 19 and
  65 of 200 (l1 without it also fell, to 48 and 83). 2 seeds, check set only (`experiments/stage3-scaling/decentralized/g1-neighbours/README.md`).
  **Reward check (r1, analysis only, 2027-01-02):** "the reward favours stopping for good" is not supported by its
  rule: from the same distance, episodes that kept pushing earned more than stalled teams in all five policies, and
  ducks stop one at a time while the box is still moving (`experiments/stage3-scaling/decentralized/r1-reward-stall/README.md`).
  **Next (lead's decision, 2027-01-01):** no migration and no f1 until what limits learning at N = 3 is diagnosed
  from the existing episodes. The N = 1, 2, 4 and 5 tasks are unchanged and nothing is trained at N = 4 or 5.
  Six Stage 3 set files were rebuilt and the fix is on main (PR #37; see `experiments/stage3-scaling/SETUP.md`). Runs are on RunPod pod type `cpu5c`. Read
  [experiments/stage3-scaling/README.md](experiments/stage3-scaling/README.md).
- **centralized-scale** (owner: Anmol, folder `experiments/centralized-scale/`): the central controller
  retrained for each N (its inputs and outputs depend on N) from the same kind of warm start, 2M steps
  per N, under the 80% rule; "not reached within budget" is a valid result; models on the release with
  hashes and library versions.
- **Fairness:** same per-N sets, limits and rule; equal training steps; one machine type per
  experiment; 3 seeds for headline points; checkpoints picked on the check set; 95% intervals and paired
  comparisons; PLAN.md before and SUMMARY.md after each launch. No reward for how the push is split
  between ducks: keep reward v1.1 plus the overlap term, as in h3.
- **Every evaluation reports:** cooperative success, task success, share of the box inside, the
  one-duck-held-still test per duck; straight pushes and big turns separately; push share by position
  along the box during turns (the key figure); per-step force and position logs; a big-turn GIF at the
  largest working N.
- **Headline figures:** cooperative success against team size (per-duck zero-shot, fine-tuned,
  specialist, central); training steps to the specialist's level against team size; push share by
  position during turns.
- **Order:** Stage 2 final results with the per-angle breakdown; decide the steering range; merge PR
  #32; add the per-duck force and position logging (one PR to main); per-duck zero-shot, fine-tune
  curve, specialists, with the central track in parallel on its own machine; figures, then the blog.
- **Status:** shared setup built and measured (PR #32); plan written 2026-12-30; training not started.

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
