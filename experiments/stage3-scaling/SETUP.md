# Stage 3 shared setup: N ducks push one box (N = 1 to 5)

Built 2026-12-30 on branch `scaling-env`. Both Stage 3 branches (per-duck `decentralized-scale`, central
`centralized-scale`) use this setup unchanged. It covers the push phase only: the ducks start docked
along the box. Rendezvous for N ducks comes later.

Everything here was measured with `scripts/rl/scaling_setup.py` (commands at the end). Nothing was
trained. The smoke episodes at the end are checks that the code runs, not results.

## What changed in the code

- `env.n_ducks` (1 to 5, default 2) picks how many ducks the scene has (`duck_a` to `duck_e`). Each
  duck keeps its own walking policy entry under `ducks:`; a missing entry copies duck A's.
- `box.size: [length, width, height]` overrides the Shoe Push box (0.28 x 0.10 x 0.09 m).
- Docking spots for N ducks: evenly spaced `env.contact_spacing` apart along the long face away from
  the target, centred on the box, duck A on the left of the push direction. N = 2 is bit for bit the
  old placement (`tests/test_scaling.py` pins the old formula). With 3 or more ducks an outer duck is
  never placed past the end of the box (the spacing start noise widens every gap; with 5 ducks it put
  the outer ducks 0.56 m from the centre of a 0.88 m box, and they touched nothing).
- The central controller's action has 2N entries, ordered A, B, C, ... (forward speed, turn rate per
  duck). The per-duck controller runs the same network on every duck's own view; `include_partner`
  (D2's partner view) is refused for N other than 2.
- Cooperative success for N ducks: task success and every duck's contact-impulse share at least
  1/(2N) (25% at N = 2, 16.7% at N = 3, 12.5% at N = 4, 10% at N = 5). Every episode records the
  smallest share (`min_contact_share`). At N = 2 the metric is exactly the old one.
- Chirp, vision and the D2 partner view are two-duck only and raise an error otherwise.

**N = 2 reproduces today's task.** 20 h3 seed-1 episodes on the heavy clean 200-start set, run through
the h3 evaluator's own worker code on this branch, match the cached records field by field
(`results/replay_n2.json`: 20 of 20 identical, including returns, push shares and step counts).

## The task per N

| N | spacing | box (L x W x H) | target (L x W) | mass | step limit | how chosen |
|---|---|---|---|---|---|---|
| 1 | - | 0.28 x 0.10 x 0.09 m | 0.40 x 0.20 m | 0.45 kg | 115 (23 s) | one duck moves it at today's two-duck speed; no N - 1 case |
| 2 | 0.20 m | 0.28 x 0.10 x 0.09 m | 0.40 x 0.20 m | 0.60 kg | 130 (26 s) | today's task (h0, h1, h3), unchanged |
| 3 | 0.20 m | 0.48 x 0.10 x 0.09 m | 0.60 x 0.20 m | 0.90 kg | 365 (73 s) | constant load: 0.30 kg per duck; limit from straight travel plus turning time |
| 4 | 0.20 m | 0.68 x 0.10 x 0.09 m | 0.80 x 0.20 m | 1.20 kg | 403 (80.6 s) | constant load |
| 5 | 0.20 m | 0.88 x 0.10 x 0.09 m | 1.00 x 0.20 m | 1.50 kg | 617 (123.4 s) | constant load |

**N = 3, 4 and 5 changed on 2027-01-01** (section "Constant load" at the end of this file). Until then they were
1.20 kg / 117 steps, 1.80 kg / 135 and 2.70 kg / 198, the lightest masses where a team missing one duck reached at
most half the full team's speed. The sections below on open-loop speeds, the window rule and the set filter describe
how those earlier boxes were chosen and are kept for the record; for N = 1 and 2 they still apply.

Box length is 0.28 + 0.20 (N - 2) m for N of 2 or more: each extra duck adds one spacing. The target
is 0.12 m longer than the box, as today's 0.40 m target is for the 0.28 m box, and 0.20 m wide. Depth
and height stay 0.10 and 0.09 m. Everything else is h3's task: the overnight layout (target 0.60 m
ahead and 0.30 m to the right of the nominal box), Stage 1's box start range (dx, dy within 0.15 m,
box start angle within 45 degrees), the L2 duck start noise, the stand-still action, the 80% overlap rule with the
overlap reward (`w_overlap` 8.0), and a time penalty that costs 3 over a full episode whatever the step
limit (`reward.time_penalty_total: 3.0`; N = 2 keeps h3's per-step value, which is the same number).
The per-N configs are `configs/n1.yaml` to `configs/n5.yaml`; their `scaling:` block states the
numbers and the tests check the config resolves to them.

## Spacing (results/spacing.json)

Two ducks on today's box, push_forward for 4 s at each spacing, one clean start and 10 starts with L2
noise, counting control steps with any duck-duck contact:

| spacing | clean | L2 noise (10 runs) |
|---|---|---|
| 0.12 m | contact (23 steps) | 6 of 10 runs, 101 steps |
| 0.14 m | contact (1 step) | 3 of 10, 51 steps |
| 0.16 m | none | 2 of 10, 76 steps |
| 0.18 m | none | 1 of 10, 5 steps |
| 0.20 m | none | none |
| 0.22 m | none | none |
| 0.24 m | none | none |

0.20 m is the first spacing with no contact under noise (0.18 m plus a margin), and it is today's
value, so N = 2 stays as it was. Every N uses it.

## Open-loop speeds (results/speeds_n{N}.json, cache runs/stage3-scaling/speed_n{N}.json)

Every duck is commanded full forward, no turning, for 10 s (50 control steps), with the box at one of
10 poses from the check pool (so 10 different starts per cell) and the ducks docked without noise.
Speed is the box's travel along the ducks' mean start heading divided by 50 steps, in mm per 0.2 s
control step (multiply by 5 for mm/s). "N - 1" is the fastest of the N configurations with one duck
held still (stand-still action); the held duck's letter is in the file. Ten runs per cell, none fell.
Stage 1's h0 measured the same thing at N = 2 with noise: one duck 3.9 mm/step, two ducks 7.1 mm/step
(here 3.6 and 7.7).

| N | mass | N ducks | N - 1 ducks | ratio N-1 / N | limit from the rule |
|---|---|---|---|---|---|
| 1 | 0.15 kg | 16.2 | 0 | 0 | 55 |
| 1 | 0.20 kg | 14.6 | 0 | 0 | 60 |
| 1 | 0.30 kg | 11.6 | 0 | 0 | 76 |
| 1 | 0.40 kg | 8.9 | 0 | 0 | 99 |
| 1 | **0.45 kg** | 7.6 | 0 | 0 | **115** |
| 1 | 0.50 kg | 6.4 | 0 | 0 | 138 |
| 1 | 0.55 kg | 5.4 | 0 | 0 | 162 |
| 2 | **0.60 kg** | 7.7 | 3.6 | 0.47 | 115 (**130** kept: today's task) |
| 3 | 0.80 kg | 11.8 | 7.1 | 0.60 | 74 |
| 3 | 0.90 kg | 10.4 | 6.1 | 0.59 | 84 |
| 3 | 1.00 kg | 9.8 | 5.1 | 0.52 | 90 |
| 3 | 1.10 kg | 7.8 | 4.3 | 0.55 | 113 |
| 3 | **1.20 kg** | 7.5 | 3.3 | 0.44 | **117** |
| 4 | 1.40 kg | 9.8 | 6.0 | 0.62 | 90 |
| 4 | 1.60 kg | 8.1 | 4.8 | 0.59 | 109 |
| 4 | **1.80 kg** | 6.5 | 3.3 | 0.50 | **135** |
| 4 | 2.00 kg | 5.3 | 2.3 | 0.43 | 166 |
| 4 | 2.20 kg | 4.4 | 1.7 | 0.38 | 201 |
| 5 | 1.80 kg | 9.5 | 6.6 | 0.69 | 93 |
| 5 | 2.10 kg | 7.5 | 5.0 | 0.66 | 117 |
| 5 | 2.40 kg | 5.6 | 3.3 | 0.59 | 157 |
| 5 | **2.70 kg** | 4.4 | 2.0 | 0.45 | **198** |
| 5 | 3.00 kg | 3.3 | 1.3 | 0.38 | 264 |

Speeds in mm per control step; the standard deviation over the 10 runs is in the files (0.2 to 1.5
mm/step for the chosen cells). Bold rows are the chosen masses.

A first pass used the nominal box pose with L2 start noise drawn per run (`speeds_n{N}_L2.json`,
N = 1 to 3). Those numbers are not speeds: with a heading offset the ducks walk off the box after about
2 s in most runs (two ducks at 0.60 kg gave 2.7 to 9.7 mm/step across runs, three ducks at 0.80 kg
looked slower than two of them). The clean runs above replace them; the files stay for the record.

## Step limit and the window rule (results/limits_n{N}.json)

Entry distance = how far the box centre must travel for the box to enter the target, over the 200 test
poses. Pool percentiles: p10 0.443 m, p50 0.562 m, p90 0.672 m (the same for every N, as the poses are
shared and the target grows with the box only along its length).

The planned rule had two halves: the step limit is the time N ducks need for 1.3 x p90
(`ceil(1.3 x 0.672 / speed)`), and the task has a "window" when the fastest N - 1 configuration covers
at most 0.7 x p10 = 0.310 m in that time. **The second half has no solution at any N, including
today's N = 2 task:** one of two ducks covers 0.415 m in the 115 steps the rule gives (0.469 m in the
130 steps the task actually has), and the ratio it would need (at most 0.355 of the N-duck speed) is
below every measured cell. Today's task works anyway (h3 seed 1: 74.5% cooperative success on 200 clean
starts), because the per-start filter below removes the starts N - 1 ducks could finish, and because
one duck pushing an off-centre box turns it rather than driving it straight.

So the masses were chosen by the first half plus the ratio: the lightest measured mass at which the
fastest N - 1 configuration reaches at most 0.50 of the N-duck speed, which is today's ratio (0.47)
with rounding room. Heavier boxes buy a lower ratio at the cost of longer episodes (N = 5 at 3.00 kg
would need 264 steps). N = 2 keeps 130 steps rather than the rule's 115 so the task is unchanged.
N = 1 has no N - 1 case; its mass gives one duck today's two-duck speed.

## Check and test sets (experiments/test_sets/stage3_n{N}_{checks,clean_200,L2_200}.json)

One pool of 320 check poses (Latin hypercube, seed 20261230) and 320 test poses (seed 20261231) over
Stage 1's range around the nominal box (0.35, 0, 90 degrees), shared by every N
(`results/pose_pool.json`). Per N, the pool is walked in order and a pose is dropped when the fastest
N - 1 configuration's open-loop reach (its speed x the config's step limit) covers the pose's entry
distance, or when some duck does not touch the box within 1 s of push_forward from it. The first 200
that pass make the set. The clean and L2 sets hold the same poses; the L2 set records the noise block
and the episode seed draws it. Episode seed = 10000 + id (tests) or 20000 + id (checks), as the heavy
sets. Each file records N, box size and mass, target, step limit, the pool and its seed, the filter
and every removed id.

| N | N - 1 reach | poses examined (checks / tests) | removed by reach | removed by touch |
|---|---|---|---|---|
| 1 | 0 | 220 / 220 | 0 / 0 | 0 / 0 |
| 2 | 0.469 m | 264 / 266 | 44 / 46 | 1 / 1 |
| 3 | 0.391 m | 221 / 224 | 1 / 4 | 0 / 0 |
| 4 | 0.440 m | 241 / 237 | 21 / 17 | 2 / 1 |
| 5 | 0.393 m | 221 / 224 | 1 / 4 | 1 / 1 |

Check sets pick checkpoints only; test sets are never trained on and are the only sets a reported
number comes from.

## Smoke tests (results/smoke_n{N}.json, results/gifs/n{N}_docked.gif)

Per N, 5 episodes with random actions and 5 with the Stage 2 student (`runs/stage2-nopartner-n1/s1/best.zip`,
own view with a 4-step history) on the first check-set starts, plus a GIF of the docked start. They
show the code runs at every N; they are not results.

| N | random actions (5 episodes) | Stage 2 student (5 episodes) | smallest contact share seen |
|---|---|---|---|
| 1 | 5 timeout (best final overlap 0.06) | 5 timeout (best final overlap 0.94) | 1.00 |
| 2 | 1 fall, 4 timeout (best final overlap 0.00) | 1 fall, 4 success | 0.34 |
| 3 | 5 timeout (best final overlap 0.00) | 1 box_tipped, 2 fall, 2 timeout (best final overlap 0.00) | 0.22 |
| 4 | 1 fall, 4 timeout (best final overlap 0.00) | 3 fall, 2 timeout (best final overlap 0.00) | 0.04 |
| 5 | 1 fall, 4 timeout (best final overlap 0.00) | 4 fall, 1 timeout (best final overlap 0.00) | 0.03 |

The student never trained on more than two ducks or on a box longer than 0.28 m, so its episodes at
N = 3 to 5 are zero-shot and expected to fail; they are the "per-duck zero-shot" point of the Stage 3
plan once run on the full test sets with 3 seeds.

## Tests

`tests/test_scaling.py` (names and defaults per N, action scaling, two-duck docking bit-identical to
the old formula, N-duck spacing and the outer-duck clamp, the 1/(2N) threshold, the N-duck metric
equals the old one at N = 2, the per-N configs resolve to their `scaling:` block, set files load and
share the pool, N = 1 and N = 3 environments run, the own-view policy runs on three ducks and the D2
view refuses) and the existing suites. The old-config replay test
(`tests/test_overlap.py::test_old_configs_give_identical_episodes`) fails on this machine today on
unmodified main too (one push share differs by one floating-point ulp in one h1 episode), so it is
not a Stage 3 regression. With that test deselected the full suite passes on this branch: 437 passed (2026-12-30).

## Machine

Apple M3 (arm64), macOS 27.2.1, Python 3.12.4, MuJoCo 3.10.0, Stable-Baselines3 2.9.2, numpy 2.4.1,
onnxruntime 1.24.4, torch 2.9.1. The same policy gives different episodes on another machine; every
result file records this.

## Commands

Run from the repo root, one at a time, at most 2 workers (Stage 2 training was running alongside):

```
scripts/rl.sh scripts/rl/scaling_setup.py replay2                 # N = 2 reproduces h3 s1 (20 episodes)
scripts/rl.sh scripts/rl/scaling_setup.py spacing                 # duck-duck contact per spacing
scripts/rl.sh scripts/rl/scaling_setup.py poses                   # the shared pose pool
scripts/rl.sh scripts/rl/scaling_setup.py speed --n 3 --masses 0.8 0.9 1.0 1.1 1.2 --workers 2
scripts/rl.sh scripts/rl/scaling_setup.py limits --n 3            # the rule per mass
scripts/rl.sh scripts/rl/scaling_setup.py sets --n 3 --workers 2  # after the config's mass and limit are set
scripts/rl.sh scripts/rl/scaling_setup.py smoke --n 3 --workers 2
scripts/rl.sh scripts/rl/scaling_setup.py nminus1 --n 3 --policy student --set checks   # hold each duck in turn
```

## Assumptions and open points

- Spacing 0.20 m for every N: measured with two ducks; with more ducks only neighbours can touch, so
  the pair measurement carries over.
- Box length grows by one spacing per duck; the target grows with it. The target width and the box
  depth and height are unchanged. Another sizing (a wider box, a square target) was not tried.
- "N - 1 ducks" means one duck held still at its docking spot (stand-still action), the fastest of the
  N choices. A duck that walks away instead was not measured.
- The window rule fails at every N, so the masses come from the N - 1 speed ratio (at most 0.50) and
  the step limit from the N-duck half of the rule. Whether these tasks are learnable, and which N
  "works", needs training, which was not run.
- Speeds are open-loop and clean; a trained policy that steers will be slower per step and faster to
  the target. The N = 5 episodes are 40 s long; training there costs about 1.5 x per episode.
- The filter removes starts N - 1 ducks could finish within the limit (as h1's solo-reach filter
  did), so the clean and L2 sets of different N hold different poses; comparisons across N compare
  tasks, not starts.
- The per-N configs set no controller; each branch sets its own (`decentral` with
  `include_partner: false` and `obs.history_steps: 4` for the Stage 2 student, `central` for Anmol's).

## Correction, 2026-12-31: the touch check for the clean and check sets

When the sets were built, "every duck touches the box within 1 s of walking straight ahead" was checked with L2 start
noise for all three kinds of set. For the L2 sets that is right. For the check sets and the clean test sets it should
have used clean starts (`scaling_setup.cmd_sets` passed no noise setting, which kept the config's L2 noise). Rerun with
clean starts (`scripts/rl/check_stage3_touch.py`, `results/touch_check_clean.json`): every kept start passes, and every
start that check had removed from a check or clean set also passes.

| set | starts wrongly removed, now back in | starts that dropped off the end to keep 200 |
|---|---|---|
| N = 2 check | 98 | 237 |
| N = 2 clean | 102 | 241 |
| N = 4 check | 61, 177 | 221, 222 |
| N = 4 clean | 213 | 216 |
| N = 5 check | 89 | 200 |
| N = 5 clean | 106 | 204 |

N = 1 and N = 3 lost no starts and are unchanged, as are all five L2 sets. The six files were rebuilt under the same
names by `scripts/rl/rebuild_stage3_clean_sets.py` (same pool, same pose per id, same episode seeds); the old files are
in `experiments/test_sets/superseded/`. Side effect: at N = 2, 4 and 5 the clean and L2 test sets now differ by one start
(the L2 set rightly lacks the start that does not touch under L2 noise), so a clean-against-L2 comparison pairs 199
starts there. `cmd_sets` now uses clean starts for those sets. The central track must use the rebuilt files.

## Correction, 2026-12-31: the open-loop speeds were measured on a mixed setup

The speeds in `results/speeds_n{N}.json`, and so the masses and step limits chosen from them, were measured with the
simulator built at one box mass and each run's mass set at reset. Setting the mass at reset changes the box's mass and
inertia but not the weights MuJoCo computes from the mass when it builds the model, so those runs are not the same as
runs on a box built at that mass. On 2026-12-30 the simulators were built at 0.30, 0.60, 1.00, 1.40 and 1.80 kg for
N = 1 to 5 (the masses the configs held then); N = 2 is the only size measured at its build mass. Rebuilding at those
masses reproduces the recorded runs exactly.

Re-measured on 2026-12-31 with every simulator built at the run's mass (10 runs per cell, RunPod `cpu5c`), the
all-duck speeds at the config masses are 6.87, 7.64, 7.76, 6.18 and 3.71 mm per step at N = 1 to 5 (recorded: 7.64,
7.66, 7.52, 6.52, 4.42), and the step-limit rule gives 128, 115, 113, 142 and 236 steps (configs: 115, 130, 117, 135,
198). The ratio "missing one duck over all ducks" is 0.46, 0.42, 0.51 and 0.46 at N = 2 to 5, so N = 4 no longer meets
"at most half" exactly. **The configs, the sets and the files in `results/` are unchanged**; the new numbers, the cause
and what was ruled out are in [box-design/FINDINGS.md](box-design/FINDINGS.md) and
[box-design/results/speed_mismatch_cause.md](box-design/results/speed_mismatch_cause.md). `scaling_setup.py speed`
still measures this way for any mass other than the config's; use `scripts/rl/box_design.py openloop`, which builds
the simulator at each mass. Training and evaluation runs build at the config mass and are not affected.

## Constant load, 2027-01-01: the N = 3, 4 and 5 tasks now in use

**Why.** On the earlier boxes each duck carried more as the team grew (0.30 kg per duck at N = 2, 0.54 at N = 5), and
the longer, heavier box became nearly impossible to turn: the scripted controller turned the 5-duck box at 0.10
degrees per second, against 0.76 on a box of 0.30 kg per duck and 2.16 at N = 2. A policy failing there could be
failing to coordinate or simply be overloaded, and the two could not be told apart. Measurements and the trade-off:
[box-design/FINDINGS.md](box-design/FINDINGS.md). The project lead of the per-duck track decided on 2027-01-01:

- **Mass:** 0.30 kg of box per duck for N = 3, 4 and 5 (0.90, 1.20, 1.50 kg). N = 1 and 2 are unchanged.
- **Step limit:** straight travel plus turning time with the 30% margin,
  `ceil(1.3 x (p90 entry distance / N-duck speed + p90 turn needed / turn rate))`. p90 is the 90th percentile over the
  200 starts of the N clean test set. The speed is the all-duck open-loop speed and the turn rate is the scripted push
  controller's (the `toward` steering sign) on 10 big-turn starts, both measured with the simulator **built at the
  mass** (never a mass set at reset; see the correction above). `scripts/rl/scaling_setup.py turnlimit` writes
  [results/limits_constant_load.json](results/limits_constant_load.json) and a test checks the configs hold it.
- **No "a team missing one duck cannot finish" condition** and no start filter for it. Cooperation is read from
  cooperative success (80% rule, each duck at least 1/(2N) of the contact impulse). The one-duck-held-still test is
  still run and is **reported as a cost, not expected to be zero**.

| N | mass | all-duck speed | turn rate | p90 entry | p90 turn needed | straight steps | turning steps | step limit | straight travel only would give |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.90 kg | 10.45 mm per step | 1.47 degrees per second | 0.672 m | 63.4 degrees | 64.3 | 216.2 | **365** (73 s) | 84 |
| 4 | 1.20 kg | 11.75 mm per step | 1.26 degrees per second | 0.672 m | 63.4 degrees | 57.2 | 252.5 | **403** (80.6 s) | 75 |
| 5 | 1.50 kg | 11.77 mm per step | 0.76 degrees per second | 0.672 m | 63.4 degrees | 57.1 | 416.8 | **617** (123.4 s) | 75 |

Things to know about these limits. The turn rates come from a weak scripted controller on 10 starts each (95%
intervals 0.89 to 2.04, 0.97 to 1.54 and 0.57 to 0.95 degrees per second), so the limits are generous for a policy
that turns well and are known only loosely. Most of each limit is turning time. Longer episodes give more time to
fall, so fall rates are not comparable with the earlier boxes without cutting to equal time. The time penalty still
costs 3 over a full episode (`reward.time_penalty_total`).

**Sets.** New files under the same names, built by `scripts/rl/scaling_setup.py sets --n N` from the same shared pose
pool: the first 200 poses in pool order that pass the touch check (every duck touches the box within 1 s of walking
forward), with clean duck starts for the check and clean sets and L2 noise for the L2 set. The touch check removed one
pose (id 106, N = 5, L2 set); every other set is pool ids 0 to 199. `scripts/rl/check_stage3_touch.py` was run again
with clean starts on every check and clean set: no kept start fails
([results/touch_check_clean.json](results/touch_check_clean.json)). Because nothing is removed by reach, the N = 3, 4
and 5 sets hold a few starts the earlier sets had dropped (1 to 21 per set) and lack the later poses that replaced
them. Built on the Mac, as the earlier sets.

**Where the earlier files are.** Configs: `configs/superseded/n3.yaml`, `n4.yaml`, `n5.yaml` (they point at their own
sets). Sets: `experiments/test_sets/superseded/design1/`. The first zero-shot run, the scripted baseline and the
box-design comparison ran on them.
