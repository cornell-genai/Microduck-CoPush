# Stage 3: more ducks on the box

*Front page for the scaling work. Last updated 2026-12-31. Status: plans written, nothing run yet.*

## What this stage asks

Two simulated MicroDuck robots can already push a heavy box into a target together. Stage 3 puts 1 to 5 ducks along a
longer, heavier box and asks: **can the ducks split up a coordinated turn without being told who does what?** To turn a
box, the ducks on the outside of the turn have to push harder than the ducks on the inside, and each duck's job depends
on where it stands.

Two kinds of controller are compared. A **central** controller is one network that sees every duck and commands all of
them; it has to be retrained for each team size. A **per-duck** policy is one shared network that every duck runs on
its own view (itself, the box and the target, never its teammates); it runs at any team size unchanged. The controller
picks each duck's forward speed and turn rate every 0.2 s; frozen walking and pushing policies move the legs.

## Words used everywhere here

- **N:** the number of ducks on the box.
- **Task success (80% rule):** at least 80% of the box ends inside the target, box angle within 15 degrees, every duck
  standing, held for 1 s.
- **Cooperative success:** a task success where every duck did at least 1/(2N) of the pushing (25% with 2 ducks, about
  17% with 3). This is the headline number.
- **Turn needed:** the clockwise rotation that points the box's pushing face at the target centre. A **big turn** needs
  more than +45 degrees; a **straight push** needs 15 degrees or less either way. Not the same as the **box start
  angle** (how far the box starts rotated from the target's heading, at most 45 degrees).
- **Check set / test sets:** fixed lists of 200 starts per N. The check set picks checkpoints; the clean and L2 test
  sets give reported numbers. **L2** shifts and rotates each duck off its spot at the start.
- **Zero-shot:** using a policy at a new team size with no extra training. **Fine-tuning:** more training from an
  existing policy. **Specialist:** a policy trained at one team size with the full budget.
- **PPO:** proximal policy optimization, the training method.
- **Simulator step / duck step:** a simulator step is one 0.2 s step of the whole team; a duck step is one duck's action
  in it, so one simulator step is N duck steps. Both are reported; per-duck against central is compared in simulator
  steps.

## The task at each team size

| N | box length | mass | step limit |
|---|---|---|---|
| 1 | 0.28 m | 0.45 kg | 115 (23 s) |
| 2 | 0.28 m | 0.60 kg | 130 (26 s) |
| 3 | 0.48 m | 1.20 kg | 117 (23.4 s) |
| 4 | 0.68 m | 1.80 kg | 135 (27 s) |
| 5 | 0.88 m | 2.70 kg | 198 (39.6 s) |

The mass is set so that a team with one duck held still moves the box at most half as fast as the full team. How each
number was measured: [SETUP.md](SETUP.md).

## Where things are

| what | status | read |
|---|---|---|
| Stage 3 plan and rules for both tracks | written 2026-12-30 | [PLAN.md](PLAN.md) |
| The N-duck environment, box sizes, sets | built (pull request #32) | [SETUP.md](SETUP.md) |
| Per-duck, zero-shot at N = 1 to 5 | plan written, not run | [decentralized/z1-zeroshot/PLAN.md](decentralized/z1-zeroshot/PLAN.md) |
| Per-duck, fine-tune and specialist at N = 3 | plan written, not run | [decentralized/f1-finetune/PLAN.md](decentralized/f1-finetune/PLAN.md) |
| Central track | on branch `centralized-scale` (Anmol) | not started here |

## Key numbers

None yet. This table is filled in when z1 and f1 finish; it will show cooperative success against team size for the
per-duck policy zero-shot, fine-tuned and specialist, with 95% intervals and the number of seeds.

## The starting policy

Both per-duck runs start from **n1 seed 1**, the Stage 2 no-partner policy. On the 2-duck heavy-box test sets it gets
577 cooperative successes of 800, and 50 of 229 on big turns. A follow-up, n2, tried to fix the big turns by training
on more of them and did not pass its rule, so n1 seed 1 stays the starting point:
[n2 README](../stage2-nopartner/n2-turning/README.md).

## The decision rule for the per-duck track

Per-duck control "scales" if, at N = 3, fine-tuning from the 2-duck policy gets within 5 points of the N = 3
specialist's cooperative success using under 20% of the specialist's training steps. The exact scoring is in the
[f1 plan](decentralized/f1-finetune/PLAN.md).
