# Microduck-CoPush

Two simulated MicroDuck robots (small walking robots from Pollen Robotics) learn to push a box into a
target together, in the MuJoCo physics simulator. Each duck walks and pushes with frozen, pretrained
low-level networks; on top of them we train, with reinforcement learning (RL: learning by trial and
error from a score called the reward, here with the PPO algorithm, Proximal Policy Optimization), a
small controller that picks each duck's forward speed and turn rate every 0.2 s. The question behind
the project: does a team work as well when every duck decides for itself, from what it can sense, as
when one central brain commands them all, and which one scales to bigger teams? A Cornell Generative
AI club project, fall 2026.

## Status

One line per stage; the plan, owners, branches and decision rules are in [ROADMAP.md](ROADMAP.md).

- **Stage 1, two-duck cooperative push: closing.** The ducks start apart, walk to a 0.60 kg box that one
  duck cannot move alone, and push it into the target together. Headline numbers below. A newer push
  policy (h3, which pushes the box fully in) is recommended to replace the current one, pending the
  lead's confirmation. What remains before the `stage1-v1` tag is in
  [experiments/STAGE1_SUMMARY.md](experiments/STAGE1_SUMMARY.md).
- **Stage 2, no-partner per-duck policy: next.** A duck that sees only itself, the box and the target
  (no partner positions), with a short memory, distilled from the Stage 1 policy. Branch
  `decentralized-nopartner`.
- **Stage 3, scaling to more ducks: planned.** Per-duck control (`decentralized-scale`) against a
  central controller retrained per team size (`centralized-scale`), on a shared N-duck setup.

## Headline results (Stage 1)

**Cooperative success** means the box ends inside the target and each duck did at least 25% of the
pushing (measured by contact impulse, the contact force on the box added up over the episode).
**Task success** means the box ends inside the target, whoever pushed it. All numbers are on 200
held-out starts the policy never trained on, with 95% intervals (the range the true rate falls in 95%
of the time).

| what | cooperative success | task success | clip |
|---|---|---|---|
| **Full pipeline:** rendezvous (each duck walks from a random start 0.2 to 0.8 m away to its spot behind the box), then the heavy-box push. Rendezvous policy r6 seed 1, push policy h1 seed 2. One push seed, so preliminary. | **64.5%** (57.7 to 70.8) | 69.5% (62.8 to 75.5) | <img src="experiments/d2-rendezvous/r6-dock-payout/gifs/success_both_ducks_push_start021.gif" width="300" alt="Start 21: scripted rendezvous on the left, learned rendezvous on the right; both pairs dock and push the box into the target together"><br>Rendezvous then push (light box; scripted approach left, learned right). |
| **Heavy-box push** (0.60 kg, 130-step limit, ducks start docked with start noise): h1 seed 2, the official push policy. The light-box policy run unchanged on this box: 24.0% (18.6 to 30.4). | **71.0%** (64.4 to 76.8) clean starts; 65.0% (58.2 to 71.3) with the widest start noise | 71.0% (64.4 to 76.8) | <img src="experiments/d2-heavybox/h1-heavy-finetune/gifs/cooperative_success_start001.gif" width="300" alt="Both ducks push the 0.60 kg box into the target together"><br>Both ducks push (53% and 47% of the pushing). |
| **Why the heavy box:** on the original 0.15 kg box a "success" was often one duck pushing alone, and the old metric counted it. In this clip duck B does all the pushing and duck A never touches the box. | not cooperative | task success | <img src="experiments/d2-rendezvous/r6-dock-payout/gifs/success_start000.gif" width="300" alt="Start 0 on the light box: duck B pushes the box in alone while duck A never touches it; counted as a task success but not a cooperative one"><br>Solo push, light box: a task success that is not a cooperative one. |

Every run's own summary, with per-difficulty numbers, the solo tests and the paired comparisons, is
linked from [experiments/STAGE1_SUMMARY.md](experiments/STAGE1_SUMMARY.md). Older results (the light-box
stages, central against decentralized from scratch, partner sensing) are in
[experiments/HISTORY.md](experiments/HISTORY.md), unchanged.

## How it works

Each duck's low-level walking and pushing come from frozen networks. The controller we train sees the
box, the target and (for the central and D2 controllers) the other duck, and outputs each duck's speed
and turn command. It learns in simulation from a reward: points for moving the box toward the target
and turning it to the right angle, a small cost per step, +10 for success, -10 for a fall or a lost
box. The exact values are in [configs/copush.yaml](configs/copush.yaml) and explained in
[docs/REWARD_LOG.md](docs/REWARD_LOG.md); the diagrams are in [docs/DIAGRAMS.md](docs/DIAGRAMS.md).

![How it works: what the ducks see goes to the controller network (the part we train), which picks speed and turn; frozen walking and pushing policies move the ducks in the simulator; the simulator gives a reward, and a PPO update changes the controller's weights](docs/media/diagrams/system_loop.svg)

## How to run

Every command, with troubleshooting, is in [SETUP.md](SETUP.md). The short version:

```sh
# 1. install (clones and pins the upstream duck repos, runs uv sync); see SETUP.md "Install"
scripts/setup.sh

# 2. download the trained policies into runs/ (checks each file's SHA-256)
scripts/get_policies.sh

# 3. evaluate a policy on a 200-start test set (the heavy box is the default task)
scripts/rl.sh scripts/rl/compare_policies.py --config experiments/d2-heavybox/h1-heavy-finetune.yaml \
    --test-set experiments/test_sets/stage1_heavy_clean_200.json \
    --policy h1=runs/d2-heavybox-h1/s2/best.zip@partner --workers 4 --out /tmp/h1-eval

# 4. review episodes by eye (opens a local page on port 8765)
scripts/rl.sh scripts/review/serve.py --run r6-dock-payout --seed-policy s1 --n 30 --reviewer <you>
```

Training a stage, the memory watchdog, the overnight queue and the simulator viewer:
[SETUP.md](SETUP.md).

## Links

| | |
|---|---|
| [ROADMAP.md](ROADMAP.md) | the plan by stage: goals, owners, branches, decision rules, decisions so far |
| [AGENTS.md](AGENTS.md) | rules for every experiment and for every coding agent working here |
| [experiments/STAGE1_SUMMARY.md](experiments/STAGE1_SUMMARY.md) | Stage 1 in one place: what works, the official numbers, known limits |
| [experiments/HISTORY.md](experiments/HISTORY.md) | the older result tables, unchanged |
| [experiments/README.md](experiments/README.md) | the experiment folders and the test sets |
| [SETUP.md](SETUP.md) | install, run the simulator, train, test, troubleshoot |
| [docs/TIMELINE.md](docs/TIMELINE.md) | every milestone and experiment round, with clips |
| [docs/REWARD_LOG.md](docs/REWARD_LOG.md) | each reward version: what changed and why |
