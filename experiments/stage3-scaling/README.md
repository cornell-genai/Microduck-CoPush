# Stage 3: more ducks on the box

*Front page for the scaling work. Last updated 2026-12-31. Status: the zero-shot run (z1) is done; the fine-tune run (f1) is planned and not started.*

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
| Per-duck, zero-shot at N = 1 to 5 (z1) | **done 2026-12-31: works only at N = 2** | [decentralized/z1-zeroshot/README.md](decentralized/z1-zeroshot/README.md), then its [SUMMARY.md](decentralized/z1-zeroshot/SUMMARY.md) |
| Scripted (non-learned) controller at N = 2 and 3, the gate for f1 | **done 2026-12-31: gate failed** (straight-push progress 50.7% at N = 3, needed 80%; the controller is weak at N = 2 too) | [scripted-baseline/SUMMARY.md](scripted-baseline/SUMMARY.md) |
| Per-duck, fine-tune and specialist at N = 3 (f1) | **not launched** (the gate failed); config, run script and tests are ready | [decentralized/f1-finetune/PLAN.md](decentralized/f1-finetune/PLAN.md) |
| Box design at N = 4 and 5: current masses against 0.30 kg per duck | **measured 2026-12-31; recommendation written, nothing switched** | [box-design/FINDINGS.md](box-design/FINDINGS.md) |
| Central track | on branch `centralized-scale` (Anmol) | not started here |

## Key numbers

Per-duck policy n1 seed 1 with no training at the new team size (zero-shot), clean and L2 test sets pooled, 400 starts
per N, one policy and one seed, run on one RunPod `cpu5c` machine:

| ducks (N) | cooperative success | 95% interval | what happens |
|---|---|---|---|
| 1 | 60/400 (15.0%) | 11.8 to 18.8 | mostly runs out of time |
| 2 | 271/400 (67.8%) | 63.0 to 72.1 | the size it was trained on |
| 3 | 0/400 (0.0%) | 0.0 to 1.0 | the box covers 28% of the way in the median episode; 27% of episodes end in a fall |
| 4 | 0/400 (0.0%) | 0.0 to 1.0 | 22% of the way; 39% falls |
| 5 | 0/400 (0.0%) | 0.0 to 1.0 | 14% of the way; 66% falls |

![Success against team size](decentralized/z1-zeroshot/figures/success_vs_team_size.png)

*Cooperative success (blue) and task success (orange) of n1 seed 1 at each team size, 400 test starts per N, 95%
intervals.*

So the 2-duck policy cannot simply be copied onto more ducks. Whether a little training at N = 3 fixes that is the f1
run's question. f1 has not run: the project lead set a gate on a scripted controller first, and the gate failed.
Nothing from the central track yet.

**The scripted controller** (every duck at full speed with the same simple steering, no learning), check sets, clean
and L2 starts pooled, 400 episodes per cell:

| ducks (N) | box | task success | falls | median progress on straight pushes |
|---|---|---|---|---|
| 2 | current, 0.60 kg | 16/400 (4.0%) | 13.0% | 54.1% |
| 3 | current, 1.20 kg | 14/400 (3.5%) | 19.5% | 50.7% |
| 4 | current, 1.80 kg | 2/400 (0.5%) | 29.5% | 46.8% |
| 5 | current, 2.70 kg | 0/400 (0.0%) | 50.0% | 32.0% |
| 4 | 0.30 kg per duck, 1.20 kg | 31/400 (7.8%) | 4.8% | 72.1% |
| 5 | 0.30 kg per duck, 1.50 kg | 36/400 (9.0%) | 7.2% | 72.9% |

These rows are the `cart` steering sign, the one fixed before the runs; it later proved to turn the box the wrong way
over a whole push, and the other sign (`toward`) is reported next to it in the two write-ups. The controller is weak
everywhere (the learned policy gets 68% at N = 2), so read the rows against each other, not as what is achievable.
The 0.30 kg per duck rows ran with a 75-step limit against 135 and 198, so their fall rates are over a shorter episode:
in the first 75 steps the current boxes have 8.5% and 11.0% falls at N = 4 and 5 (a paired gap of 3.8 points at each,
95% intervals -7.0 to -0.2 and -7.5 to 0.0).

**Three problems with the current box sizing, found 2026-12-31** (details in [box-design/FINDINGS.md](box-design/FINDINGS.md)):

1. The open-loop speeds that sized the masses and step limits were measured on a simulator built at an earlier mass,
   which leaves some of MuJoCo's internal weights wrong. N = 2 is unaffected. With consistent speeds the step-limit
   rule gives 128, 115, 113, 142 and 236 steps at N = 1 to 5, against 115, 130, 117, 135 and 198 in the configs.
   Training and evaluation runs were not affected, only the sizing.
2. The current design loads each duck more as the team grows (0.30 kg per duck at N = 2, 0.54 at N = 5). At N = 5 the
   full team moves the box at half the 2-duck speed and the scripted controller falls in half the episodes.
3. The longer, heavier box turns far more slowly: 2.16 degrees per second at N = 2 with the scripted controller, 0.72
   at N = 3, 0.35 at N = 4 and 0.10 at N = 5. The step limits count straight travel only.

No config or set was changed for any of this; the project lead decides.

**Fixed on 2026-12-31, now on `main` (pull request #37):** six of the Stage 3 set files (check and clean at N = 2, 4
and 5) were rebuilt because the check used to build them ran with the wrong start noise and dropped one or two starts
each. Anyone who evaluated on the old files should rerun; they are kept in `experiments/test_sets/superseded/`. See
[SETUP.md](SETUP.md).

**Where runs happen:** on RunPod, pod type `cpu5c` with 16 vCPUs, for every scaling result, so all of them come from one
machine type (the repo's top-level SETUP.md, "Running on RunPod").

## The starting policy

Both per-duck runs start from **n1 seed 1**, the Stage 2 no-partner policy. On the 2-duck heavy-box test sets it gets
577 cooperative successes of 800, and 50 of 229 on big turns. A follow-up, n2, tried to fix the big turns by training
on more of them and did not pass its rule, so n1 seed 1 stays the starting point:
[n2 README](../stage2-nopartner/n2-turning/README.md).

## The decision rule for the per-duck track

Per-duck control "scales" if, at N = 3, fine-tuning from the 2-duck policy gets within 5 points of the N = 3
specialist's cooperative success using under 20% of the specialist's training steps. The exact scoring is in the
[f1 plan](decentralized/f1-finetune/PLAN.md).
