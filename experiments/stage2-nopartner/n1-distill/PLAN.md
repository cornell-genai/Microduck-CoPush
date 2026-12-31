# n1 plan: a per-duck push policy that does not see its partner, on the heavy box

*Written 2026-12-08, before launching. Config: [config.yaml](config.yaml) (PPO stage) and [distill.yaml](distill.yaml) (distillation). Run script: `scripts/rl/run_n1_nopartner.py`. Background: [../../d1-revisited/NOTES.md](../../d1-revisited/NOTES.md), [ROADMAP.md](../../../ROADMAP.md) Stage 2.*

One step is one controller action, 0.2 s. "Cooperative success" is a success under the 80% rule (at least 80% of the box inside the target, angle within 15 degrees, both ducks standing, held 1 s) where each duck did at least 25% of the pushing (contact impulse).

## What changes, and what does not

The task, box, reward, step limit, start noise and training settings are h3's exactly ([../../d2-heavybox/h3-overlap.yaml](../../d2-heavybox/h3-overlap.yaml): 0.60 kg box, 130 steps, reward v1.1-t130 plus 8 x the change in overlap, success on the 80% rule, L2 duck start noise, stage 1 box range, stand-still action, 2M duck steps per seed, checkpoints every 200k). The one change is what each duck sees, which is a pair of settings that belong together:

- `controller.include_partner: false`: no partner entries in a duck's view.
- `obs.history_steps: 4`: the last 4 views stacked, newest first (0.8 s), so a duck can feel its partner through the box.

Everything else that is new is tooling: a `@own` / `@hist:N` tag for the heavy-box evaluation scripts (they hard-wired "sees the partner"), a history override so a policy trained without history (h3) can act inside an env that stacks views, and a distillation script that takes a per-duck teacher.

## What the student sees, field by field

Every number is in the duck's own frame (x along its heading, y to its left). One view is D1's 15 numbers (`copush/decentral.py`, `OWN_NAMES`); the observation is 4 views = 60 numbers.

| field | what it is |
|---|---|
| `box_dx`, `box_dy` | the box centre relative to the duck |
| `box_sin2`, `box_cos2` | the box's angle relative to the duck's heading, as sin and cos of twice the angle (the box is symmetric front to back) |
| `tgt_dx`, `tgt_dy` | the target centre relative to the box, rotated into the duck's frame |
| `err_sin2`, `err_cos2` | the box's angle error against the target angle, as sin and cos of twice the angle |
| `box_vx`, `box_vy` | the box's velocity in the duck's frame (the partner's push shows up here) |
| `box_yaw_rate` | how fast the box is turning |
| `own_vx`, `own_vy` | the duck's own velocity (forward, left) |
| `contact` | 1 if this duck is touching the box |
| `shoepush` | 1 if this duck's low-level policy is the pushing one (Shoe Push) rather than walking |

Nothing about the partner's position or heading. The teacher, h3 seed 1, sees these 15 plus the partner's position and heading (4 numbers), one view, no history.

**Memory length: 4 views (0.8 s).** D1 (November, light box) used no history at all (`history_steps: 1`), and matched D2 on the light box. On the heavy box one duck cannot move the box, so the partner matters more; four views give the box's velocity and turn rate over the last 0.6 s of change. If the student falls short, the history length is the first setting to sweep; it is a config value.

## Method

1. **Distillation** ([distill.yaml](distill.yaml), `scripts/rl/distill.py`): the teacher drives 600 episodes in the student's environment (random box starts, half with action noise of sd 0.15 so the data covers recoveries); every step records each duck's 60-number student view and the teacher's noise-free command for that duck. A student network with the student's inputs is fit by behaviour cloning (actor mean to the teacher's command, critic to the recorded return), then 3 DAgger rounds: the student drives 200 episodes, the teacher labels every visited state from its own full view, the data is added, the student refit. Copy quality (R2 per command) on 100 held-out teacher episodes. Output: `runs/stage2-nopartner-n1/distill/n1.zip`.
2. **The distilled student is evaluated on the heavy check set before any PPO**, and logged. If it has 0 cooperative successes, the run stops there to debug.
3. **PPO fine-tune** from the distilled student, 3 seeds, 2M duck steps each, the h3 settings; every checkpoint (every 200k) is evaluated on the check set; a seed with 0 task successes (80% rule) at 400k stops early. The pick per seed: the most cooperative successes on the check set (ties: task successes, mean final overlap, earlier step).
4. **Evaluation**: the teacher, the distilled student and each seed's pick on the four 200-start heavy test sets (clean, L2, noisy, L1), one deterministic episode per start, in the n1 environment (the policies tagged `@own` or `@partner@hist:1` so each gets its own view). Cooperative success under the 80% rule (headline) and the centre rule, task success, share of the box inside, the two solo tests (one duck idle), push-share buckets, falls, tip-overs, timeouts, steps to success, 95% intervals, broken down by box angle; paired student minus teacher on the same starts (3 seeds averaged).

## Decision rule (check set, decided before the run)

n1 **passes** if both hold:

1. The student's cooperative success (80% rule) on the heavy check set, paired by start with the teacher's, 3 student seeds averaged per start, has a 95% interval whose lower end is above -5 points (the student is within 5 points of the teacher).
2. Both solo tests (duck A idle, duck B idle) are under 10% task success for every pick.

The check set (`experiments/test_sets/stage1_heavy_checks.json`, 200 starts) is for the pick and the decision rule; reported numbers come from the test sets. **Fallback if it falls short:** a distance-limited partner view (each duck sees neighbours only within a short range), which is not this run.

## Run time (expected)

Distillation about 15 minutes (600 + 100 + 3 x 200 episodes of up to 130 steps, 8 workers), then PPO 60 to 90 minutes per seed as h3, plus the check-set evaluations (11 checkpoints per seed) and the 200-start test sets: about 5 to 6 hours in all.
