# Setup and commands

- [Install](#install)
- [Get the trained policies](#get-the-trained-policies)
- [Run the two-duck simulator](#run-the-two-duck-simulator)
- [RL: checks, baselines and training](#rl-checks-baselines-and-training)
- [Tests](#tests)
- [Overnight queue](#overnight-queue)
- [Outputs and settings](#outputs-and-settings)
- [Troubleshooting](#troubleshooting)
- [Repo layout](#repo-layout)
- [The shared controller interface](#the-shared-controller-interface)
- [Week 1 path: duck-sim / robotd](#week-1-path-duck-sim--robotd)

Every command for running Microduck-CoPush lives here. Run them from the repo root unless a
section says otherwise. The plan is in [ROADMAP.md](ROADMAP.md); rules for AI agents are in
[AGENTS.md](AGENTS.md).

## Install

You need `git`, [`uv`](https://docs.astral.sh/uv/), and Rust (`cargo`, only for the Week 1 path).
Clone this repo next to Pollen's upstream repos (`scripts/setup.sh` clones them if they're
missing):

```
~/CS_Projects/GenAI/
├── Microduck-CoPush/   (this repo)
├── microduck/
└── microduck_rl/
```

```sh
cd Microduck-CoPush
scripts/setup.sh                 # clones/pins upstream repos, uv sync, builds daemons (safe to rerun)
sh scripts/fetch_policies.sh     # once: the ONNX walking/pushing policies
```

What `setup.sh` does:
- It clones both upstream repos and pins them to `upstream.lock`. It never overwrites local
  changes; set `COPUSH_NO_PIN=1` to skip pinning.
- It runs `uv sync` in microduck_rl and here.
- It builds the daemons.
- It installs our scene into microduck_rl as an untracked `scene_copush_box.xml`.

Check that the simulator's environment and policies are in place:

```sh
uv run --project ../microduck_rl python -c "import mujoco, onnxruntime, bam, yaml, mediapy"
ls data/policies/velstand_v8/velstand.onnx data/policies/robert/shoe_push/forward/policy.onnx
```

## Get the trained policies

To warm start from our trained controllers instead of training them again:

```sh
scripts/get_policies.sh     # needs gh, logged in (gh auth login)
```

It downloads the [policies-v1 release](https://github.com/cornell-genai/Microduck-CoPush/releases/tag/policies-v1),
checks each file's SHA-256 and puts it where the experiment configs expect it:

| policy | goes to | what it is | test set |
|---|---|---|---|
| stage1-central | `runs/stage1-random-box-pose/model.zip` | central controller, stage 1 random box starts | 60% |
| stage1-d2 | `runs/decentral-p2-d2/model.zip` | D2 (each duck: own view plus partner), stage 1 random box starts | 74% |
| 01_reference | `runs/overnight-20261112/runs/01_reference/model.zip` | central controller, fixed in-contact start | 50% |

Each file's run, branch, commit, config, steps and checksum are in
[policies/manifest.json](policies/manifest.json). The script never replaces a file of yours that
differs from the release unless you add `--force`.

## Run the two-duck simulator

Two MicroDucks and a 28 × 10 × 9 cm box in one MuJoCo world: CPU MuJoCo, 200 Hz physics, 50 Hz ONNX
walking/pushing policies, BAM servo model. Headless it runs about 20× faster than real time.

```sh
scripts/copush.sh --viewer                                        # watch + drive both ducks from the terminal
scripts/copush.sh --headless --duration 15 --script push_forward  # scripted push -> runs/<timestamp>/
scripts/copush.sh --headless --duration 15 --script push_forward --record   # + video.mp4
scripts/copush.sh --duck-a 0,0.1,0 --box 0.4,0,90 --target 1.2,0,90 --box-mass 0.2   # custom start
```

`copush.sh` runs `scripts/copush_sim.py` in microduck_rl's environment and switches to `mjpython`
for `--viewer` on macOS.

### Keys

In `--viewer` mode, click the **terminal** and type there. The viewer window is only for watching;
letters typed into it trigger MuJoCo's own shortcuts.

| Key | Duck A | Duck B |
|---|---|---|
| forward / back (vx ± 0.05) | W / S | I / K |
| turn left / right (vyaw ± 0.3) | A / D | J / L |
| toggle policy velstand ↔ shoepush | 1 | 2 |
| stop this duck | X | M |

**Space** stops both ducks, **R** resets, **N** writes a note marker to events.log, **Q** quits. A
movement key during `--script` takes over manually. Every 0.5 s a status line shows box→target
distance, inside, each duck's policy, command and contact, and the reward.

### Flags

| Flag | Meaning |
|---|---|
| `--viewer` / `--headless` | window + keys, real time / no window, ~20× real time (default) |
| `--duration S` | sim seconds (headless default 15; viewer runs until Q) |
| `--script push_forward` | velstand vx 0.2 to the box, shoepush vx 0.2 from first contact |
| `--script push_hold` | same, then steer with `HeadingHoldPush` toward the target |
| `--record` | `video.mp4` with overlay (~0.8× real time headless; slows the viewer to ~0.4×) |
| `--duck-a X,Y,YAW` `--duck-b ...` `--box ...` `--target ...` | start poses (m, m, deg; negative numbers are fine) |
| `--box-mass KG` `--target-size L,W` | box mass, target rectangle |
| `--policy-a` / `--policy-b velstand\|shoepush` | policy at reset |
| `--config FILE` | another YAML (e.g. `runs/<ts>/config.yaml`) |
| `--reward progress` · `--quiet` | reward function · no headless status lines |

### Start positions

Edit [configs/copush.yaml](configs/copush.yaml) (metres; yaw in degrees; 0 = facing +x), or use the
flags above:

```yaml
duck_a: {x: 0.0, y: 0.10, yaw: 0, policy: velstand}
box:    {x: 0.35, y: 0.0, yaw: 90, mass: 0.60}     # yaw 90 = long face toward the ducks; 0.60 kg is the heavy box
target: {x: 1.20, y: 0.0, yaw: 90, size: [0.40, 0.20]}
```

Ducks spawn already standing in the policy's default pose at exactly the yaw you set; there is no
stand-up phase.

### Scripting in Python

```python
import sys; sys.path.insert(0, ".")          # run from the repo root
from copush.config import load_config
from copush.sim import CoPushSim

sim = CoPushSim(load_config(overrides={"box": {"x": 0.40}}))   # configs/copush.yaml + a change
state = sim.reset()
while state["t"] < 10.0:
    for duck in ("duck_a", "duck_b"):        # walk up on velstand, push with Shoe Push
        if state[duck]["policy"] == "velstand" and state["contact"][duck]["in_contact"]:
            sim.set_policy(duck, "shoepush")
    state = sim.step({"A": (0.2, 0.0, 0.0), "B": (0.2, 0.0, 0.0)})   # one 0.02 s step
print(f"box to target {state['box_to_target']:.2f} m, inside {state['inside']}, "
      f"fallen {state['fallen']}, A contact {state['contact']['duck_a']['total_by_part']}")
```

Run it with `uv run --project ../microduck_rl python my_push.py`. `get_state()` keys are documented
in `CoPushSim.get_state` ([copush/sim.py](copush/sim.py)). To try a different reward, write a
`(prev_state, state) -> float` function and add it to `REWARDS` in
[copush/rewards.py](copush/rewards.py).

### Command recipes (measured in this sim)

| To | Do | What happens |
|---|---|---|
| Approach the box | velstand, vx 0.2 | ~0.075 m/s; reaches a box 0.35 m ahead in ~3.4 s |
| Push | switch to shoepush (1 / 2) at contact, vx 0.2 | pushes with the hips (90–95% of contact) |
| Steer while pushing | vyaw −1.5 … +1.5 | drifts **left** at 0; over 7 s the box turned +21° (−1.5), +30° (0), +75° (+1.5): right turns are weak |
| Turn in place | velstand, vyaw ≥ 1.2 | 1.2 → 1.26 rad/s (here it already turns from ~0.5) |
| Back up | velstand, vx −0.3 | ~0.07 m/s backward; −0.2 does not move |
| Avoid | shoepush with no box ahead | fell in 5 of 6 tries, after 3–8.5 s |

### Record a trial and check for reward hacking

1. `scripts/copush.sh --headless --duration 15 --script push_forward --record` (or `--viewer` and
   drive, pressing **N** whenever something odd happens).
2. Open `runs/<ts>/video.mp4` and `runs/<ts>/notes.md`. The Outcome section is already filled in.
3. In `events.log`, read the `SUSPECT` lines:
   - `contact_share`: one duck does more than 80% of the pushing
   - `bad_part_*`: the duck pushes with its trunk or head more than its hips
   - `spin`: the box turns but doesn't move
   - `reward_vs_dist`: the reward rises but the box gets no closer
   - `fall_*`: a duck fell
   - `edge`: the box keeps crossing the target edge
4. In `state.csv`, plot `cum_reward` against `box_to_target` and `inside`. Gaming looks like reward
   going up while the distance does not go down.
5. Answer the three questions in notes.md: what the ducks did, whether that was expected, and
   whether the reward was gamed. Describe each NOTE marker.

## RL: checks, baselines and training

RL commands go through `scripts/rl.sh`. It's Python with gymnasium and stable-baselines3 added as a
uv overlay, so microduck_rl's own environment is left alone.

```sh
scripts/rl.sh scripts/rl/check_env.py                                      # older env / reward checks
scripts/rl.sh scripts/rl/baselines.py                                      # baselines + gates per layout (~2 min)
scripts/rl.sh scripts/rl/reachability.py                                   # scripted success over target positions
scripts/rl.sh scripts/rl/train.py --layout close --steps 100000 --name A   # PPO, ~6 min on a laptop
scripts/rl.sh scripts/rl/train.py --layout close --steps 20000 --stand-still   # with the stand-still action
scripts/rl.sh -m tensorboard.main --logdir runs                            # training curves
```

Baseline controllers are `stand`, `random`, `push_forward`, `push_steer`, and `pivot_push`, all in
`copush/env.py`.

### Who decides: the controller setting

By default one learned controller sees the whole scene and picks the commands for both ducks
(central). The decentralized mode gives each duck its own copy of the controller, run on its own
view, with its partner's position in view (D2). That's `controller` in `configs/copush.yaml`:

```yaml
controller:
  mode: central             # or decentral: each duck runs the shared controller on its own view
  include_partner: true     # decentral only; true is D2, false is D1 (own view only)
```

`train.py` takes `--controller central`, `d1` or `d2` to override it. A stage config sets it under
`overrides` (stages built on `configs/overnight.yaml` are central, like 01_reference). With a
decentral controller, PPO counts each duck as its own environment, so `--steps` counts duck steps,
2 per simulator step. Code: `copush/decentral.py`.

```sh
scripts/rl.sh scripts/rl/train.py --layout steer --steps 100000 --name C                  # default: central
scripts/rl.sh scripts/rl/train.py --layout steer --steps 100000 --name D2 --controller d2   # each duck its own copy
```

### Run a stage experiment

Each folder under `experiments/` is one stage (see [experiments/README.md](experiments/README.md)). Set
`C` to the stage's config file, then:

```sh
C=experiments/<stage>/config.yaml
scripts/rl.sh scripts/rl/test_set.py make --config $C            # once: the test set
scripts/rl.sh scripts/rl/stage.py --config $C                    # train (resumes from its last checkpoint)
scripts/rl.sh scripts/rl/test_set.py eval --config $C            # every controller on the test set
scripts/rl.sh scripts/rl/test_set.py side-by-side --config $C --left pivot_push --right stage1
```

The labeled thumbnail clips in `experiments/README.md` come from the side-by-side videos in
`docs/media/`:

```sh
scripts/make_stage_thumbs.sh
```

## Review episodes by eye

A success rate can hide episodes that only look like successes in the numbers (for example one duck pushing the box in
alone). The review tool samples evaluation episodes, replays them, and has you label each one before it shows what the
metric said, so we can measure how often a person disagrees with the metric.

![The review page after a label is saved](scripts/review/screenshot.png)

**Start a session** (one local page, port 8765; Ctrl-C stops it):

```sh
# a full-pipeline rendezvous run
scripts/rl.sh scripts/review/serve.py --run r6-dock-payout --seed-policy s1 --n 30 --reviewer ashwin

# a push-only run: comparison.json does not name the policy file, so pass it as compare_policies.py took it
scripts/rl.sh scripts/review/serve.py --run d2-steering/night5 --seed-policy l2_s2 --n 30 --reviewer ashwin \
    --results runs/d2-steering/night5/results/eval_L2/comparison.json \
    --policy runs/d2-steering-night5/l2-s2/model.zip@partner@standstill
```

- `--run` and `--seed-policy` find the per-episode results file the evaluation wrote (`results.json` from
  `rendezvous_eval.py`, `comparison.json` from `compare_policies.py`); `--results` names it directly.
- **Sampling:** episodes are sorted into successes, failures and suspicious successes (task success without
  cooperative success, success in the last 10% of the time limit, docking error at 90% or more of its tolerance, a
  push success without docking). The sample takes the three groups evenly, random within each, in a shuffled order.
  `--n` (30), `--group success|failure|suspicious`, `--seed` (0; the same seed gives the same sample). A run with no
  more than `--n` episodes is shown whole. Without options the three groups are taken evenly. `--group suspicious` takes only
  that group.
- **Weighted sampling:** `--weights suspicious=3,success=1,failure=1` (or shares such as
  `suspicious=0.6,success=0.2,failure=0.2`) splits the `--n` clips over the groups in proportion to the weights, with
  largest-remainder rounding so the counts sum to `--n` (30 clips with 3:1:1 give 18 suspicious, 6 success, 6 failure).
  Within a group the pick is random with `--seed`, then everything is shuffled. A group that has fewer episodes than its
  share gives the rest to the others in proportion to their weights. A group you do not name gets weight 0. Unknown
  group names, negative weights and all-zero weights are errors, and `--weights` cannot be combined with `--group`.
  The weights and the clips per group are saved in the session file and printed at start (the terminal shows them, the
  page never does, so a reviewer who wants to stay blind should not read that line), and a different `--weights` is a
  different session. `summarize.py` states the weights, says the sample is weighted (so the overall rates are not rates
  over all episodes) and gives the rates per group.
- **Cooperative success** is task success with each duck's share of the pushing at least the threshold
  (`metrics.cooperative_share` in `configs/copush.yaml`, 0.25; `--coop-min` overrides it), computed with
  `copush/cooperation.py`. The share is read from the results file's contact impulses (`contact_impulse`, then
  `contact_share_a`). Only an old results file without those fields falls back to its push share (`push_share_a`).
  The source is printed when a session starts, saved in the label file (`coop_source`, counts per file, and on every
  label) and listed per results file by `summarize.py`, which flags the push-share fallback.
- **A results file with several sets** (`{set: {policy: {mode: [episodes]}}}`, as the heavy-box evaluation writes):
  `--result-set heavy200_L2 --mode both` picks the set and mode (`--seed-policy` names the policy), `--test-set` and
  `--config` give the start set and the env config as paths (the box mass, step limit and reward version come from
  the config; `--max-steps` defaults to its `env.max_steps`), and `--seed-by id` sets the episode seed to the first
  seed plus the start id for sets whose ids are not 0, 1, 2 and so on. Labels are keyed by set and mode too.
- **Other options:** `--results` (the results file), `--policy` (push-only runs), `--max-steps`, `--port` (8765),
  `--no-open`, `--out-dir` (where the label file goes; default `experiments/<run>/reviews`; use a folder under `runs/`
  for a trial) and `--render-only` (render the sampled clips, print whether every replay matched, exit).
- **Clips** are rendered on demand with the evaluation's own starts and seeds and cached in
  `runs/review-cache/` (git-ignored, about 5 to 10 MB per episode). If a replay does not match the recorded episode
  step for step, the page says so. A replay is checked on every field the results file recorded (docking, hits,
  ending, steps, shares and impulses to the stored precision); `--render-only` prints the result per clip.
- **Keys:** `1` to `4` verdict, `Enter` save and reveal, arrows or `N` / `P` next and previous, `Space` play or pause,
  `,` `.` step a frame, `R` replay, `[` `]` speed (0.5x, 1x, 2x; 1x is real time). The letters on the reasons tick them.
- **Saving:** every label is written at once to `experiments/<run>/reviews/<reviewer>_<date>.json` (the run's existing
  folder under `experiments/` when there is one), keyed by run, policy file sha256, start id and episode seed. Running
  the same command again resumes an unfinished session. Commit the label files; never the clips.

**What the labels mean**

| label | meaning |
|---|---|
| real success | the box ends in the target and both ducks did the job together |
| fake success | it may count as a success, but it is not one you would show (one duck did it alone, a lucky bump, ...) |
| real failure | the task was not done |
| unclear | you cannot tell from the clip; left out of the agreement rates |

A label agrees with a metric when "real success" meets a metric success, or "fake success" / "real failure" meets a
metric failure. The first label you save for an episode is the blind one; changing it after the reveal is allowed and
marked, and the rates keep using the blind label.

**Summary** (all reviewers and sessions of a run; no simulator needed):

```sh
scripts/rl.sh scripts/review/summarize.py --run r6-dock-payout
```

It prints the number reviewed, the agreement with task success and with cooperative success (95% Wilson intervals),
the same per sampling group, the count of each reason, every disagreement with its start id, and, with several
reviewers, the episodes they labeled differently.

**The labels are for catching metric bugs, not ground truth.** One person's verdict on a short clip is an opinion, the
sample over-represents suspicious episodes on purpose, and a session of 30 gives wide intervals. Use a disagreement as a
reason to look at the metric, not as a corrected success rate.

## Tests

```sh
scripts/rl.sh -m pytest
```

Use `scripts/rl.sh -m pytest`, not plain `uv run pytest`. The plain version skips the simulation
tests, because that environment has no MuJoCo, so it can look like everything passed when the sim
tests never ran.

## Overnight queue

A queue of PPO runs you can restart (`scripts/rl/overnight.py`, wrapped by `scripts/rl/overnight.sh`
with `caffeinate` so the Mac stays awake). The runs are listed in `configs/overnight.yaml`, and
`configs/overnight_test.yaml` is a 3-run dry run.

Run it from its own git worktree, so a branch switch in the main checkout can't break it overnight.

```sh
# launch (also resumes after a stop, crash or reboot)
nohup scripts/rl/overnight.sh --config configs/overnight.yaml >> runs/overnight-<date>/queue.log 2>&1 &

# check
tail -n 20 runs/overnight-<date>/queue.log                  # which run, crashes, finishes
tail -n 5 runs/overnight-<date>/runs/*/train.log            # evals and checkpoints per run
ps -p "$(cat runs/overnight-<date>/queue.pid)" -o pid,etime,command   # alive? (no queue.pid = finished)

# rewrite SUMMARY.md by hand (safe while the queue runs)
scripts/rl.sh scripts/rl/overnight.py --config configs/overnight.yaml --summary

# stop (allow about 15 s; progress since the last checkpoint of the current run is lost)
kill "$(cat runs/overnight-<date>/queue.pid)"
```

How it behaves:
- **Restart:** the same launch command skips finished runs and resumes the interrupted one from its
  last checkpoint. A run that crashed twice is skipped.
- **Single copy:** a second copy refuses to start while one is running.
- **Hard kill:** if the queue is killed hard (`kill -9`, power loss), the trainer stops by itself
  within a second.
- **Output:** each round writes `SUMMARY.md`, `DECISIONS.md` and `queue.log`. Each run writes
  `runs/<run>/` with its config, `train.log`, checkpoints, TensorBoard logs, videos and
  `results.json`.

## Outputs and settings

Every run writes `runs/<run_id>/`, which is git-ignored. A simulator run holds:
- `config.yaml`: the resolved settings; rerun with `--config runs/<ts>/config.yaml`
- `state.csv`: one row per duck every 0.02 s, with reward next to box_to_target / inside
- `events.log`: policy switches, falls, resets, `SUSPECT` reward flags, `NOTE` markers
- `notes.md`: an automatic outcome summary plus questions for you to answer
- `video.mp4`: only with `--record`

A PPO run also holds TensorBoard logs, checkpoints, short videos with an `index.md`, `model.zip` and
`results.json`.

Settings live in [configs/copush.yaml](configs/copush.yaml):
- the start layout: `close`, `steer` or `hard`, plus `overnight` in `configs/overnight.yaml`
- the reward version (`reward.version`, applied on top of `reward` from `reward_versions`)
- the box task: the default is the heavy box (`box.mass` 0.60 kg, `env.max_steps` 130, reward `v1.1-t130`). The old light
  box (0.15 kg, 100 steps, `v1.1`) is [configs/copush-light-box.yaml](configs/copush-light-box.yaml); an experiment
  config selects it with `base: configs/copush-light-box.yaml` (every config made before the heavy box does)
- PPO hyperparameters
- the video settings

## Memory guard

Two guards run next to every job started with `scripts/rl.sh`.

**The job's own cap** (`scripts/guard/memwatch.sh`) adds up the memory of all the job's processes every 5 s. If one
process passes 3 GB, or the whole job passes 12 GB, it prints `MEMORY GUARD: ...`, adds a line to
`runs/memguard.log` and stops the whole job. It exists because a leaking measurement script once grew to 32 GB on a
16 GB machine. A normal evaluation or training process uses about 1 GB.

- Change the limits for one command: `COPUSH_MEM_LIMIT_GB=5 COPUSH_MEM_TOTAL_GB=14 scripts/rl.sh ...`.
  `COPUSH_MEM_LIMIT_GB=0` turns the watchdog off.
- Before a long run of a new script, run a small case first and check that memory stays flat from one episode to the
  next. A script that builds a new `CoPushEnv` for every episode must close it (`env.close()`) or, better, reuse one.

**The system guard** (`scripts/guard/memlib.sh`, `memguard.sh`) looks after the rest of the computer: a run plus other
apps can push the Mac into heavy swap and make everything slow. It keeps a reserve free (2.5 GB by default; it was 4 GB until 2026-12-30).

- **Before a run starts,** `rl.sh` measures the memory available to new work (free, inactive and purgeable pages) and
  the system memory pressure level, and sizes the evaluation worker pools to what fits after the reserve, at 1.1 GB per
  worker, never more than the script asked for (every worker pool goes through `copush.memguard.cap_workers`). It
  prints the choice and why. A run starts when available memory is at least the reserve plus one worker (3.6 GB with
  the defaults). If not even one worker fits, or pressure is already critical, the run does not start: it prints the 5
  biggest apps, shows a banner (no voice) and exits with code 75. Training runs `ppo.n_envs` simulators (8) whatever
  the worker count, so a run started near the minimum relies on the pause below.
- **While a run is going,** the monitor checks every 30 s. Warning (available memory under the reserve, pressure
  "warn", or swap up by 2 GB within 10 minutes): one notification naming the 3 biggest apps, at most one every 10
  minutes. Critical (available under half the reserve, 1.25 GB with the default, or pressure "critical" on 2 checks in a row): the run is
  **paused** (SIGSTOP to the run's own process group, nothing else), you are told, and it **resumes** by itself once
  available memory is back above the reserve on 2 checks in a row; you are told again. Every pause and resume is
  logged with a timestamp in the run's guard log, `runs/memguard/<run>-<time>.log`. Nothing is ever killed. A paused
  run just waits: training continues from where it was, and evaluations keep their per-episode caches.
- **When a run ends** (after at least 5 minutes), you get one line: the run name, finished or crashed, and the log path.
- **Quick check:** `sh scripts/guard/memcheck.sh` prints available memory, swap, pressure, the 5 biggest apps and how
  many workers a run would get right now.
- A run started from an interactive terminal is in its own job group; a pause looks to the shell like Ctrl-Z, and the
  resume continues it in the background (its output still goes where it was redirected).

Settings, all environment variables with defaults, all in one place at the top of `scripts/guard/memlib.sh`:

| setting | default | what |
|---|---|---|
| `MEMGUARD` | `on` | `off` turns the system guard off (the job's own cap stays) |
| `MEMGUARD_RESERVE_GB` | `2.5` | memory kept free for the rest of the computer |
| `MEMGUARD_GB_PER_WORKER` | `1.1` | what one simulator worker needs |
| `MEMGUARD_INTERVAL_S` | `30` | how often the monitor checks |
| `MEMGUARD_WARN_SPACING_S` | `600` | at most one warning per this many seconds |
| `MEMGUARD_SWAP_GROWTH_GB`, `MEMGUARD_SWAP_WINDOW_S` | `2`, `600` | swap growing by 2 GB within 10 minutes is a warning |
| `MEMGUARD_BANNER` | `on` | macOS notification banner with a sound |
| `MEMGUARD_VOICE` | `pause` | the `say` command: `off`, `pause` (only when a run is paused; not launch refusals or warnings) or `all` |
| `MEMGUARD_NTFY_TOPIC` | unset (off) | phone pushes through ntfy, see below |
| `MEMGUARD_IMESSAGE_TO` | unset (off) | an iMessage number or address, sent through the Messages app |
| `MEMGUARD_STATUS_MIN_S` | `300` | finished or crashed notifications only for runs at least this long |

How it tells you:

- **Banner:** a macOS notification titled "CoPush run", with a sound. Banners slide away after a few seconds; to make
  them stay on screen until clicked, open System Settings > Notifications, find the app that sends them (Script Editor,
  or whichever app `osascript` shows up as the first time) and set it to "Alerts".
- **Voice:** `say "CoPush run paused. Memory is low..."`. On by default only when a run is paused.
- **Phone (off by default):** install the free ntfy app (ntfy.sh, iOS or Android), subscribe to a topic of your own,
  then put `export MEMGUARD_NTFY_TOPIC=<your topic>` in your shell profile (`~/.zshrc`). The topic name is the only
  secret: anyone who knows it can read the messages, so make it long and random (for example 24 random letters and
  digits), and never commit it. Messages are plain HTTP POSTs to `ntfy.sh/<topic>`.
- **iMessage (off by default):** `export MEMGUARD_IMESSAGE_TO=<number or Apple ID email>` in your shell profile; the
  message is sent from your own Messages app through `osascript`. Never commit the number.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `No module named 'yaml'` / `'mujoco'` | You ran this repo's venv (`uv run python ...`). Use `scripts/copush.sh`, or `uv run --project ../microduck_rl python ...`. |
| `` `launch_passive` requires ... `mjpython` on macOS `` | Launch the viewer with `scripts/copush.sh --viewer`, not plain `python`. |
| Keys do nothing / `stdin is not a TTY` | Type in the terminal that launched the sim, not the viewer window, and don't pipe its input. |
| `policy file(s) missing` | `sh scripts/fetch_policies.sh` |
| A duck falls soon after switching to shoepush | Shoe Push needs the box in front of it (it fell in 5 of 6 box-less tries). Switch back with 1 / 2 and walk up on velstand. |
| `No module named pytest`, or tests "pass" with many skipped | Run them with `scripts/rl.sh -m pytest` (adds pytest, gymnasium and stable-baselines3 on top of microduck_rl's environment). |

- **Overnight queue stopped:** read the end of `queue.log`, then run the same launch command again
  to resume.
- **Don't use `scripts/sim.sh drive` for duck B** on the Week 1 path. Upstream `drive` always
  commands and reads duck A ([docs/archive/WEEK1_STATUS.md](docs/archive/WEEK1_STATUS.md)). Use
  `copush.sim_client` instead.

## Repo layout

```
copush/         sim.py (two-duck MuJoCo world), duck_policy.py (per-duck ONNX runner),
                env.py (Gymnasium env + scripted baselines), rewards.py, rl_eval.py, rl_callbacks.py,
                video.py, config.py; plus the Week 1 duck-sim client (sim_client.py, runner.py, ...)
configs/        copush.yaml (scene, layouts, reward versions, PPO, video; the heavy box), copush-light-box.yaml (the old light box), overnight*.yaml (queues)
scripts/        copush.sh / copush_sim.py (sim), rl.sh + rl/ (checks, baselines, train, overnight),
                review/ (watch and label evaluation episodes: serve.py, review.html, summarize.py),
                b0/ (B0 harness), sim.sh, check_m1.py, two_duck_demo.py (Week 1 duck-sim path)
scenes/         copush_base.xml (floor/lights for the two-duck world), B0 and Week 1 scenes
tests/          pytest; simulator tests skip outside microduck_rl's environment
docs/           REWARD_LOG.md, TIMELINE.md, DEMO.md, media/ (README GIFs + mp4s, < 1 MB each),
                archive/ (the October plan, week 1 and B0 reports, kept for reference)
policies/       manifest.json for the trained-policies release (scripts/get_policies.sh)
.claude/skills/ copush-progress (keeps the timeline, demo, README and reward log current)
```

## The shared controller interface

```python
state = {"duck_a": {"position": (x, y), "yaw": rad, "velocity": (vx, vy)},
         "duck_b": {...},
         "box": {...} or None,
         "goal": {"position": (x, y), "yaw": rad} or None}

class MyController(copush.state.Controller):
    def get_actions(self, state):
        return {"duck_a": (vx, vy, vyaw), "duck_b": (vx, vy, vyaw)}   # body frame, robot.move units
```

World frame, metres, radians; yaw wrapped to (-pi, pi]. The sim client adds `trunk_z`, `gravity`
and `time` for health checks; controllers ignore keys they don't use.

## Week 1 path: duck-sim / robotd

This repo is a **client** of Pollen's repos and never copies their code. The Week 1 setup ran each
duck as a real `robotd` driving a MuJoCo body:
- Each duck was commanded like a robot (`robot.move` JSON-RPC, 10 Hz).
- Its state was read back from the simulator's body port.

The two-duck sim above replaced it for CoPush experiments. It runs faster than real time, and Shoe
Push misbehaves under robotd ([docs/archive/WEEK1_STATUS.md](docs/archive/WEEK1_STATUS.md)).

| repo | role | pinned in |
|---|---|---|
| [pollen-robotics/microduck](https://github.com/pollen-robotics/microduck) | `robotd` (the real robot daemon, 50 Hz loop + ONNX policies) and `scripts/duck-sim` | `upstream.lock` |
| [pollen-robotics/microduck_rl](https://github.com/pollen-robotics/microduck_rl) | `duck-body` (MuJoCo body server), scenes, policy runtime | `upstream.lock` |

Setup is the same `scripts/setup.sh` as in [Install](#install). On this path, duck-sim fetches the
policies on the first launch.

All simulator commands go through `scripts/sim.sh`, a thin wrapper over `microduck/scripts/duck-sim`:
- It sets 2 ducks and runs headless by default.
- It loads our body-server extension for the box pose and spawn placement
  (`copush/_bodyext/sitecustomize.py`).
- It passes anything else straight to duck-sim.

**M1 check (headless):**

```sh
uv run python scripts/check_m1.py            # launch, run the 20 s demo, PASS/FAIL table, shut down
uv run python scripts/check_m1.py --runs 3   # three fresh launches
```

**Viewer demo (for watching or screen recording):**

```sh
scripts/sim.sh up --viewer                   # MuJoCo window with two ducks (~30 s to stand up)
uv run python scripts/two_duck_demo.py       # A walks 8 s, B turns 8 s, both stop; CSV in data/runs/
scripts/sim.sh down
```

**Box scene:**

```sh
scripts/sim.sh up --box                      # 2 ducks + 28x10x9 cm, 150 g box 0.6 m ahead of duck A
scripts/sim.sh up --box --viewer             # same, with the window
uv run python scripts/two_duck_demo.py       # CSV now also has box_x, box_y, box_z, box_yaw
```

`--box` is `DUCK_SIM_SCENE=<abs path to scene_copush_box.xml> DUCK_SIM_KEYFRAME=HOME`.

**Plot a run:**

```sh
uv run python scripts/plot_run.py --latest                 # -> data/plots/<run>.png
uv run python scripts/plot_run.py data/runs/<run>.csv
```

**Per-duck tools:**

```sh
DUCK_SIM_DUCK=duck-b scripts/sim.sh ctl health
scripts/sim.sh realtime                      # real-time factor of the shared world
COPUSH_PLACE=";0,0.20,0" scripts/sim.sh up   # spawn duck B at (0, 0.20) instead of (0, 0.5)
```

## Running on RunPod (scripts/cloud/)

RunPod rents computers by the hour. `scripts/cloud/` runs a CoPush job on a rented CPU machine (a "pod") and brings the
results back, so the Mac stays free. First used for the z1 zero-shot run on 2026-12-31.

**Machine type: `cpu5c` (CPU5 Compute-Optimized), 16 vCPUs, 32 GB RAM, $0.56 per hour (price on 2026-12-31).** Every
Stage 3 scaling result (z1, f1, the specialists) uses this one type, so results inside the scaling experiments come from
one machine type. A different type needs its own reproducibility check and a note in the run's README.

**Secrets.** The RunPod API key lives only in `~/.config/copush/secrets.env` (one line, `RUNPOD_API_KEY=...`,
permissions 600), outside the repo. Make the key on runpod.io under Settings, API Keys, with read and write access to
pods. The scripts read it there and never print it. `create_pod.sh` also makes a no-passphrase SSH (secure shell) key
used only for pods, `~/.config/copush/runpod_ssh_ed25519`. No GitHub token goes to a pod: code is copied with rsync.

**Spending limits (the rules for f1 too).** No pod above $1.00 per hour (the scripts refuse). State the budget for a job
before starting it; z1's was $15 and it used well under $1. Spend is this pod's hourly price times its running time
(`stop_pod.sh` prints it), not the account total, since the account is shared. Every pod stops itself 6 hours after it
is created unless you pass a longer time. For f1 (roughly a day of training) pass the hours you need, for example 30, and
check the price times hours against the budget first: 30 hours is about $17. Never leave a pod or a network volume
behind: run `stop_pod.sh` at the end and read its list. Other people's pods on the account are not ours; never touch them.

**The steps.**

```sh
scripts/cloud/create_pod.sh cpu5c 16 0.60 6 copush-f1    # type, vCPUs, price limit per hour, hours until auto-stop, name
scripts/cloud/sync_up.sh runs/stage2-nopartner-n1/s1/best.zip      # code, ../microduck_rl, data/policies, the policies named (sha256 checked)
scripts/cloud/pod_ssh.sh 'sh /root/work/copush/scripts/cloud/pod_setup.sh'    # about 5 minutes: Python 3.12.4, the locked packages, a screenless renderer
scripts/cloud/run_remote.sh repro 'scripts/rl.sh scripts/cloud/repro_check.py run --workers $WORKERS'
scripts/cloud/sync_down.sh && /usr/bin/python3 scripts/cloud/repro_check.py compare      # must show no measurable difference before a real run
scripts/cloud/run_remote.sh f1 'scripts/rl.sh scripts/rl/run_f1_finetune.py --workers $WORKERS'    # runs in tmux; survives disconnecting
scripts/cloud/sync_down.sh --every 900 experiments/stage3-scaling/decentralized/f1-finetune &    # results back every 15 minutes
scripts/cloud/pod_ssh.sh 'tail -3 /root/work/copush/runs/f1.log'   # the log ends with "EXIT <code>" when the job is done
scripts/cloud/sync_down.sh experiments/stage3-scaling/decentralized/f1-finetune      # final sync
scripts/cloud/stop_pod.sh                                 # terminates the pod (its disk is deleted), prints the cost, lists what is left
```

**What differs on the pod.** It is Linux, and the memory guard reads macOS tools, so the guard is off there
(`MEMGUARD=off`, `COPUSH_MEM_LIMIT_GB=0`, set in `~/copush_env.sh` by `pod_setup.sh`) and evaluation workers are the
core count minus 2 (`$WORKERS`, 14 on 16 vCPUs). MuJoCo renders clips without a screen through EGL (`MUJOCO_GL=egl`;
`pod_setup.sh` tests EGL and falls back to OSMesa). Package versions are the same as the Mac's (microduck_rl's `uv.lock`
plus the two pinned packages `scripts/rl.sh` adds); the pod's list is saved in `runs/cloud_pod_versions.txt` and should
be copied into the run's results. `scripts/cloud/pod_exec.sh` runs a short command through RunPod's API when SSH is not
up yet.

**Episodes are not identical across machines.** On 2026-12-31 the pod and the Mac ran n1 seed 1 on the same 1,000
starts: 2 episodes matched in every field, 826 ended the same way, and cooperative success differed by -0.5 points
(-3.0 to +2.0) on the four test sets pooled, not measurable. So compare policies on one machine type, and rerun a
baseline on the pod instead of reusing its Mac numbers.

**Lessons from the second pod session (2026-12-31).**
- **One job at a time on a pod.** A 14-worker run at N = 5 holds about 28 GB of the pod's 32 GB (about 2 GB per
  worker at N = 5). Two jobs at once ran the pod out of memory, workers were killed and both jobs hung. Queue jobs in
  one `run_remote.sh` command joined with `&&`, or start the next one with a wait loop on the first log's `EXIT` line.
- **Sync down only result folders.** `sync_down.sh PATH` copies the pod's copy over the local one, so syncing a folder
  that also holds a plan or a write-up edited locally since the last `sync_up.sh` brings the old text back. Pass the
  `results` subfolder. Likewise `sync_up.sh` deletes files on the pod that are not on the Mac, so sync results down
  before syncing code up.
- **A second pod:** set `COPUSH_POD_STATE=runs/cloud/pod_<name>.json` in front of every `scripts/cloud/` command for
  it; without it the scripts use `runs/cloud/pod.json`.
- **The processor differs between pods of one type** (an AMD EPYC 4564P on 2026-12-31 afternoon, an EPYC 9575F that
  evening). Record it with the results (`pod_setup.sh` prints it).
