# D1 revisited: what the "own view only" duck sees, and how it scores on cooperative success

*Written 2026-12-07 as input to Stage 2 (the no-partner per-duck policy, [ROADMAP.md](../../ROADMAP.md)). Code read on main at `fdb26dc`. Re-score: [results/comparison.md](results/comparison.md), per episode [results/comparison.json](results/comparison.json).*

D1 and D2 are the two per-duck (decentralized) controllers from [decentralized-control/](../decentralized-control/README.md), November 2026: every duck runs the same network on its own view, in its own frame. D2 also sees its partner. D2 went on to become the L2-s2 push policy and then h1 (the official heavy-box policy); D1 was never continued.

## 1. What D1 observes, field by field

`copush/decentral.py`, `OWN_NAMES` and `_one_view` (lines 47 and 68): 15 numbers, all in the duck's own frame (x along its heading, y to its left). `include_partner: false` in the config's `controller` block (D1's config: [../decentralized-control/p2-d1/config.yaml](../decentralized-control/p2-d1/config.yaml)).

| field | what it is | about the partner? |
|---|---|---|
| `box_dx`, `box_dy` | the box centre relative to the duck | no |
| `box_sin2`, `box_cos2` | the box's angle relative to the duck's heading, as sin and cos of twice the angle (the box is symmetric front to back) | no |
| `tgt_dx`, `tgt_dy` | the target centre relative to the box, rotated into the duck's frame | no |
| `err_sin2`, `err_cos2` | the box's angle error against the target angle, as sin and cos of twice the angle | no |
| `box_vx`, `box_vy` | the box's velocity, in the duck's frame | indirectly: the partner's push moves the box |
| `box_yaw_rate` | how fast the box is turning | indirectly, the same way |
| `own_vx`, `own_vy` | the duck's own velocity (forward, left) | no |
| `contact` | 1 if this duck is touching the box | no |
| `shoepush` | 1 if this duck's low-level policy is the pushing one (Shoe Push) rather than walking | no |

So D1 sees itself, the box and the target, and nothing about the partner's position or heading. The only way it can feel the partner is through the box: its velocity, turn rate and how the box responds to this duck's own push. D2 adds four numbers (`PARTNER_NAMES`): the partner's position relative to the duck and the partner's heading relative to this duck's, as sin and cos.

**History.** The setting `obs.history_steps` (default 1, `copush/env.py` line 172; `local_obs` in `decentral.py` line 56 stacks the last N views, newest first, repeating the oldest at the start of an episode) already exists and is tested (`tests/test_realistic_sensing.py`). D1 was trained with history 1. The Stage 2 policy is D1's view with `obs.history_steps` greater than 1; no new observation code is needed.

## 2. How D1 was trained

All on the **light box** (0.15 kg, 100-step limit, reward version v1.1), with the ducks starting against the box.

1. **Distillation** (`scripts/rl/distill.py`, config [../decentralized-control/distill/config.yaml](../decentralized-control/distill/config.yaml)): the teacher is the central Stage 1 policy `runs/stage1-random-box-pose/model.zip` (on the policy release as `stage1-central`). It drove 600 training episodes from random box starts in Stage 1's range (half with Gaussian action noise, standard deviation 0.15, so the data covers recoveries); every step recorded each duck's own view and the teacher's noise-free command for that duck. A student network with D1's inputs was fit by supervised learning (behaviour cloning: the action mean to the teacher's command, the value head to the recorded return), then one DAgger round (the student drives 300 episodes, the teacher labels every visited state, refit). 35,341 labelled steps; copy quality R² 0.92 (speed) and 0.95 (turn); from copying alone, 62% task success on the 50-start test set. Output `runs/decentral-distill/d1.zip` (local only; sha256 `4ddd3aa0ac894e073597094e3faf6a84f6c11219589173601485915e4df13d66`).
2. **Phase 1 PPO**, 400k simulator steps (802,816 duck entries) from the distilled weights on the fixed in-contact start (the overnight layout): `runs/decentral-p1-d1`.
3. **Phase 2 PPO**, 1M simulator steps (2,002,944 duck entries) on Stage 1's random box starts (box up to 15 cm off and 45 degrees of box start angle), warm-started from phase 1: `runs/decentral-p2-d1`. Checkpoints were checked on the 50-start check set; no early stop.

D2 followed the same three steps with its own inputs.

## 3. Does the model file exist?

| file | where | sha256 |
|---|---|---|
| `runs/decentral-p2-d1/model.zip` (D1, final) | local only, NOT on the policy release | `03ff85b95503ac4b8b0b35d2840920af6b17c5cf3d6b7c6f00c63e484ed1c8e9` |
| `runs/decentral-p2-d2/model.zip` (D2, final) | policy release `stage1-d2` | `944fffa81e7bcaa1ad21faa7d7bab75c422c2d6af13541a2d1272139704f21d5` |

D1 is only on this machine. If Stage 2 wants to reuse it (rather than distil afresh from h1), it should be added to the release first.

## 4. Re-score with cooperative success, 200 light-box starts

Both policies, one deterministic episode per start of `experiments/test_sets/stage1_large.json` (the 200 held-out light-box starts), the Stage 1 light-box environment, current main (`scripts/rl/compare_policies.py`, 2 workers). Cooperative success = task success and each duck did at least 25% of the pushing by contact impulse. The old committed per-episode files have no contact shares, so this is a rerun, not a recount.

| policy | task success | **cooperative success** | box turned < -15 deg | -15 to +15 | > +15 (long turn) | timeouts | falls | box lost | idle steps |
|---|---|---|---|---|---|---|---|---|---|
| D1 (own view only) | 64.0% (57.1 to 70.3) | **64.0% (57.1 to 70.3)** | 64/67 | 58/67 | 6/66 | 61 | 8 | 3 | 21% |
| D2 (own view + partner) | 66.5% (59.7 to 72.7) | **66.5% (59.7 to 72.7)** | 65/67 | 58/67 | 10/66 | 43 | 16 | 8 | 15% |

Share of the pushing done by the duck doing less, over the task successes:

| policy | successes | 0 to 10% | 10 to 25% | 25 to 40% | 40 to 50% |
|---|---|---|---|---|---|
| D1 | 128 | 0 | 0 | 17 (13%) | 111 (87%) |
| D2 | 133 | 0 | 0 | 3 (2%) | 130 (98%) |

- **Every success of both policies is cooperative.** Unlike the later L2-s2 push policy on the light box (where about half the successes were one-duck pushes), these two share the push in every win. The task-success numbers match the November re-evaluation (64% and 66%; D2 differs by one episode).
- **D2 minus D1, paired on the same starts: +2.5 points (-2.2 to +7.2)** on both measures. No measurable difference, as before. One seed each, light box: this says nothing about the heavy box.
- D1 idles more (21% of steps against 15%) and times out more (61 against 43); D2 falls and loses the box more.

## 5. Does the D1 code path still work, and what would a heavy-box D1 student take?

- **It works on current main.** The rerun above is 200 episodes of D1 through `compare_policies.py --policy ...@own` with no code change, and `tests/test_decentral.py` (7 tests) covers `include_partner: false`. The 5-episode smoke test is included in it.
- **To train a D1-style student from h1 on the heavy box** (Stage 2's method):
  1. `scripts/rl/distill.py` assumes a **central** teacher: it calls `teacher.predict` on the central observation and splits the 4-number action into the two ducks' commands (lines 41 to 60). h1 is a D2 policy, so the teacher step has to become `decentral_action(h1, state, include_partner=True)` and the labels each duck's own 2 numbers. About 30 lines. The env config becomes h1's heavy-box config (`experiments/d2-heavybox/h1-heavy-finetune.yaml`: 0.60 kg, 130 steps, L2 start noise, stand-still action on), with `obs.history_steps` set so the recorded student views include the history.
  2. A PPO fine-tune config like `p2-d1/config.yaml` but on the heavy base, `controller: {mode: decentral, include_partner: false}`, `obs.history_steps: N`, warm start from the new distilled zip; `scripts/rl/stage.py` handles the rest.
  3. The heavy-box evaluation scripts (`run_h1_heavy_finetune.py` and the h2 and h3 run scripts) load policies with `include_partner: True` hard-wired (line 235); they need an `@own` option, as `compare_policies.py` and `side_by_side_policies.py` already have.
  4. Run time: distillation about 10 minutes, then 2M duck steps of PPO per seed (60 to 90 minutes each, as h1), plus the 200-start evaluations.
- **Risk to plan for:** D1 was distilled from a teacher that saw the partner, and copied it less closely than D2 did (R² 0.92 against 0.95). On the heavy box the partner matters more (one duck cannot move the box), so the history length is the setting to sweep if the student falls short of the teacher.
