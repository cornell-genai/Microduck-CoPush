# AGENTS.md

Shared context and rules for every AI coding agent (Codex, Claude Code, or any other) working in
this repo, whoever runs it. These rules are stable; the plan changes in [ROADMAP.md](ROADMAP.md).

## The project

Microduck-CoPush is a Cornell Generative AI club project (fall 2026). Two or more simulated MicroDuck
robots learn to push a box into a target together, in MuJoCo. Each duck walks and pushes with frozen,
pretrained ONNX policies from Pollen Robotics; we train, with PPO (proximal policy optimization), the
controller on top that picks each duck's forward speed and turn rate every 0.2 s.

The project runs in stages. **Read [ROADMAP.md](ROADMAP.md) first**: it has every stage's goal, owner,
branch, status, decision rule and links. Then [README.md](README.md) (the short overview and headline
numbers), [SETUP.md](SETUP.md) (every command) and the experiment folder of the stage you work on.
For Stage 3, read [experiments/stage3-scaling/PLAN.md](experiments/stage3-scaling/PLAN.md) before starting.

## Stages, branches and owners

| stage | what | owner | branch | folder |
|---|---|---|---|---|
| 1 | Two-duck cooperative push on the heavy box: rendezvous, then push. Closed once main is tagged `stage1-v1`. | Ashwin (decentralized), Anmol (central) | merged to `main`; Anmol's central heavy-box work is PR #27 (`steering`) | `experiments/d2-rendezvous/`, `experiments/d2-heavybox/`, `experiments/steering/` |
| 2 | No-partner per-duck policy: each duck sees only itself, the box and the target, with a short history | Ashwin | `decentralized-nopartner` | `experiments/decentralized-nopartner/` |
| 3 | Scaling to more ducks, per-duck control | Ashwin | `decentralized-scale` | `experiments/stage3-scaling/decentralized/` |
| 3 | Scaling to more ducks, central control | Anmol | `centralized-scale` | `experiments/centralized-scale/` |

Older track names (`d2-steering`, `d2-heavybox`, `d2-massrange`, `d2-overlap`, `rendezvous`,
`review-tool-v2`) are Stage 1 work; their folders stay where they are.

## Controllers

- **Central:** one network sees the whole scene and commands every duck. Its inputs and outputs
  depend on the number of ducks. `controller: {mode: central}`.
- **Per-duck (decentralized):** every duck runs the same network on its own view, in its own frame.
  D2 also sees its partner's position and heading (`controller: {mode: decentral, include_partner: true}`);
  D1 sees only itself, the box and the target (`include_partner: false`). Stage 2 builds the D1-style
  policy with a short observation history (`obs.history_steps`).

## The two angles

Two different angles describe a box start. Name the one you mean; never write "angle" alone.

- **Box start angle:** how far the box starts rotated from the target's heading (the `dyaw` of a start,
  `env.box_start.dyaw` in a config). It is a task setting: the heavy-box sets and training draw it from
  -45 to +45 degrees. The "+-45 degrees" in the docs is always this one.
- **Turn needed:** the clockwise rotation that points the box's pushing face at the target centre. It
  depends on the box start angle and on where the box sits, so it goes further: up to about 89 degrees
  in training and 79 on the heavy test sets, whose target is ahead and to the right. Positive is
  clockwise, the long side. One function computes it, `copush.angles.turn_needed_deg`, and nothing else
  may re-derive it.
- **Every per-angle breakdown uses turn needed,** in four bins: below -15, -15 to +15, +15 to +45, above
  +45 degrees (`copush.angles.TURN_BINS`, `by_turn_needed`). Tables made before 2026-12-30 (n1's
  summary, the Stage 1 "three sides") are by box start angle and are labelled so.

## Standards for every experiment

- **The heavy box** (0.60 kg, 130-step push limit, the default in `configs/copush.yaml`) for every
  new push result. A light-box config must say so on purpose with `base: configs/copush-light-box.yaml`
  and a one-line reason.
- **Cooperative success under the 80% rule is the headline**, with task success and the centre rule
  next to it. Task success (80% rule): at least 80% of the box ends inside the target (angle within 15
  degrees, both ducks standing, held 1 s). It is the default in `configs/copush.yaml` since
  2026-12-08 (`reward.success_rule: overlap`, `success_overlap: 0.80`; the overlap reward `w_overlap` stays
  0 unless a config turns it on, as h3 did with 8.0). Centre rule: only the box centre inside; every
  result before h3 used it, and every config from then is pinned to it on purpose
  (`configs/copush-light-box.yaml`, h1, h2). A new config sets `success_rule: centre` only to reproduce
  an old result, with a one-line reason. A run folder's resolved `config.yaml` written before
  2026-12-08 has no `success_rule` line, so reload it through the experiment config, not on its own.
  Every episode records both rules. Cooperative success: task
  success and each duck did at least 25% of the pushing by contact impulse (`copush/cooperation.py`;
  with N ducks the share is at least 1/(2N)).
- **Fixed 200-start test sets** in `experiments/test_sets/`, never trained on, for every number that
  goes in a README, a PR or a decision. **Checkpoints are picked on a separate check set**
  (`*_checks.json`), never on a test set. The 50-start sets are for quick looks only; a rate on 50
  starts is only good to about +-13 points.
- **95% intervals and paired comparisons.** A difference is "measurable" only when the paired 95%
  interval excludes 0 and every seed is on the same side. Otherwise say "no measurable difference".
- **3 seeds for a training result.** One seed is preliminary and is labelled as such. Report success
  overall and per difficulty, with the number of episodes, the interval and the number of seeds.
- **A PLAN.md with the decision rule, committed before launch.** It states what "works" means in
  numbers, which policy is the baseline, and what is reported. A SUMMARY.md after the run answers it
  directly. Never overstate; keep superseded numbers visible, marked with their size.
- **One change per run,** compared with a named previous policy. **Every change is a config setting**
  whose default keeps the old behavior, so earlier configs reproduce (there is a test that replays
  old-config episodes and expects them identical).
- **Model files on the policy release** (`policies/manifest.json`, `scripts/get_policies.sh`) with
  SHA-256 hashes, for every policy a result depends on. Record the machine and library versions too:
  the same policy gives different episodes on different machines.
- **Watch clips before trusting a new metric.** Use the review tool (`scripts/review/`) on a sample of
  episodes and keep the labels in the tracked `reviews/` folder of the run.
- **Compare fairly:** equal training steps, the same kind of warm start, the same test sets, and one
  machine type for every comparison inside one experiment.
- **Memory.** Run anything long through `scripts/rl.sh`, which starts a memory watchdog
  (`scripts/guard/memwatch.sh`). Before a new script loops over many episodes, check that its memory
  stays flat on a few episodes. One simulator process is about 1 GB; eight workers is the ceiling on
  a 16 GB machine. `scripts/rl.sh` also keeps 2.5 GB free for the rest of the computer: it sizes
  evaluation worker pools to what is free, pauses a run when memory is critical and resumes it after
  (`sh scripts/guard/memcheck.sh` shows what is free now; details in SETUP.md).

## Working rules

- **One worktree per branch.** Never two agents writing in the same worktree. In a worktree, `runs/`
  and `data/policies/` are symlinks into the main checkout.
- **Never two compute-heavy jobs at once on one machine** (training, or an evaluation with more than
  two workers). Check what is running first; queue and wait.
- **Where results go:** `experiments/<stage or branch>/<run>/` with `PLAN.md` before launch,
  `SUMMARY.md` after, and small outputs in `results/` (per-episode JSON, tables, a few GIFs under
  about 1 MB). Large outputs (checkpoints, videos, logs) go in the git-ignored `runs/`, linked from the
  SUMMARY.
- **Shared Stage 3 setup** (the N-duck environment, box sizing per N, per-N check and test sets, the
  generalized cooperative metric) lives on `main` or a shared branch, not copied separately into the
  two scaling branches. Whoever builds it first opens a PR to main; the other merges main into their
  branch (no rebasing).
- **Each stage's PR updates two things outside its folder, and only those:** its stage's section of
  [ROADMAP.md](ROADMAP.md) and, if the headline numbers change, the headline table in
  [README.md](README.md). Everything else in README.md, SETUP.md and docs/ is updated by the lead when
  merging.
- Keep the number of .md files small: add to an existing file rather than starting a new one.
  Plain language a new club member understands; explain each acronym the first time; no em dashes.

## Git

- Work on your stage's branch and open a PR. **Only the lead merges.** Never merge someone else's PR
  or push to their branch without being asked.
- Commit under the teammate's own name and email only. Before pushing, run
  `git log --format="%h %an <%ae> %s"` and check every commit.
- No destructive git operations (force push, rebase of shared branches, deleting branches) without
  asking the branch's owner.

## Report after each run

1. Test-set success (200 starts, 95% intervals) against the previous policy, overall and per difficulty.
2. Forgetting check: the new policy on earlier stages' test sets (at least the Stage 1 heavy-box sets).
3. Falls, box lost, overshoots, and push share (is one duck doing all the work?); the solo test (one
   duck held still) for any push policy.
4. One success clip and one failure clip (paths).
5. What it means, in plain words, and the proposed next step.
