# Stage 3: more ducks on the box

*Front page for the scaling work. Last updated 2027-01-02. Status: the box design for 3 to 5 ducks changed on 2027-01-01 (0.30 kg of box per duck); the zero-shot run was repeated on the new boxes (the 2-duck policy still does not transfer, and now tips the box over in more than half of the episodes) and the fine-tune run (f1) at 3 ducks was stopped early with no measurable gain. The box tips over on the 10 cm deep box; a 14 cm deep box (tried at 3 ducks only) stops the tipping and lifts the untrained 2-duck policy to 22% at 3 ducks, but a short training check on it (l1) stayed flat around 25 to 30% and passed its rule only at each seed's best of five noisy checkpoints. **No migration and no f1 until what limits learning at 3 ducks is understood (diagnosis in the l1 summary).** The tasks for 1, 2, 4 and 5 ducks are unchanged, and nothing is trained at 4 or 5 ducks.*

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
| 3 | 0.48 m | 0.90 kg | 365 (73 s) |
| 4 | 0.68 m | 1.20 kg | 403 (80.6 s) |
| 5 | 0.88 m | 1.50 kg | 617 (123.4 s) |

**Changed on 2027-01-01 for N = 3, 4 and 5.** The box now weighs 0.30 kg per duck, the load a duck carries at N = 2,
and the step limit counts straight travel plus the time to turn the box, with a 30% margin. Before, the mass was set
so that a team with one duck held still moved the box at most half as fast as the full team (1.20, 1.80 and 2.70 kg,
with limits of 117, 135 and 198 steps). That made every duck necessary but overloaded each duck more as the team
grew, and the long heavy box became nearly impossible to turn: a simple scripted controller turned the 5-duck box at
0.10 degrees per second, against 0.76 on the new box and 2.16 at N = 2
([box-design/FINDINGS.md](box-design/FINDINGS.md)). The price of the new design: a team missing one duck can sometimes
finish, so cooperation is read from cooperative success, and the one-duck-held-still test is reported as a cost, not
expected to be zero. The limits are long because the turn rates behind them come from a weak scripted controller.
How each number was measured: [SETUP.md](SETUP.md), section "Constant load". Results made before 2027-01-01 (the
first zero-shot run, the scripted baseline, the box-design comparison) are on the old boxes and say so.

## Where things are

| what | status | read |
|---|---|---|
| Stage 3 plan and rules for both tracks | written 2026-12-30 | [PLAN.md](PLAN.md) |
| The N-duck environment, box sizes, sets | built (pull request #32) | [SETUP.md](SETUP.md) |
| Per-duck, zero-shot at N = 1 to 5 on the new boxes (z1 rerun) | done 2027-01-01: 5.0%, 2.0% and 0.0% at N = 3, 4, 5; the box tips over in 54% to 59% of episodes | [decentralized/z1-zeroshot-constant-load/README.md](decentralized/z1-zeroshot-constant-load/README.md), then its [SUMMARY.md](decentralized/z1-zeroshot-constant-load/SUMMARY.md) |
| Why the box tips on the new boxes, and three box shapes tried at N = 3 | done 2027-01-01: the ducks push at the top rear edge and the learned policy rolls the box over (tipped or propped in 135 of 200 check episodes at N = 3, 7 of 200 at N = 2); **a 14 cm deep box (shape A) was chosen**: 0 of 400 tipped or propped with the scripted controller | [box-design/TIPPING.md](box-design/TIPPING.md) (part 2), clips in [box-design/gifs/](box-design/gifs/) |
| Does the reward favour stopping over pushing on? (r1, analysis of existing 3-duck episodes) | done 2027-01-02: **not supported by its rule.** From the same distance to the target, episodes that kept pushing collected +7.40 of discounted reward against -0.64 for stalled teams (5 of 5 policies). Ducks stop one at a time while the box is still moving at normal speed; why the first one stops is open | [decentralized/r1-reward-stall/README.md](decentralized/r1-reward-stall/README.md) |
| 3 ducks with neighbour information (g1, exploratory) | done 2027-01-02: **not shown to help by its rule.** Each duck was given its 2 nearest teammates' position, heading, speed and contact, as if over radio; after 1M duck steps at 3 ducks the two seeds have 52 and 44 cooperative successes on the 137 starts with turn needed up to +45 degrees (l1 without it: 64 and 49), and 2-duck success fell from 120 to 19 and 65 of 200 (l1 without it: 48 and 83); 2 seeds, check set only | [decentralized/g1-neighbours/README.md](decentralized/g1-neighbours/README.md) |
| Learnability check at N = 3 on the 14 cm deep box (l1) | done 2027-01-01: **not a clean pass.** Tipping fixed (0 of 200), start policy 44 of 200, training flat around 25 to 30%; the rule passes as written only at each seed's best of five checkpoints (65 and 63 of 200, line 60); check set only, 2 seeds | [decentralized/l1-learnable/README.md](decentralized/l1-learnable/README.md), then its [SUMMARY.md](decentralized/l1-learnable/SUMMARY.md) |
| Per-duck, zero-shot at N = 1 to 5 on the old boxes (first z1) | done 2026-12-31: works only at N = 2 | [decentralized/z1-zeroshot/README.md](decentralized/z1-zeroshot/README.md), then its [SUMMARY.md](decentralized/z1-zeroshot/SUMMARY.md) |
| Scripted (non-learned) controller at N = 2 and 3 (old boxes) | done 2026-12-31. It was a gate for f1 and failed (straight-push progress 50.7% at N = 3, needed 80%); **the gate was retired on 2027-01-01** because the controller is weak at N = 2 too (54.1%) | [scripted-baseline/SUMMARY.md](scripted-baseline/SUMMARY.md) |
| Per-duck, fine-tune and specialist at N = 3 (f1), 0.90 kg box, 10 cm deep | **stopped early on 2027-01-01, rule not scored**: three fine-tune seeds and one specialist seed show no measurable gain in cooperative success over the untrained 5% on the check set; the box tips in 37% to 60% of episodes | [decentralized/f1-finetune/SUMMARY.md](decentralized/f1-finetune/SUMMARY.md) |
| Box design: the old masses against 0.30 kg per duck | measured 2026-12-31; **0.30 kg per duck adopted for N = 3, 4, 5 on 2027-01-01** | [box-design/FINDINGS.md](box-design/FINDINGS.md) |
| Central track | on branch `centralized-scale` (Anmol) | not started here |

## Key numbers

Per-duck policy n1 seed 1 with no training at the new team size (zero-shot), clean and L2 test sets pooled, 400 starts
per N, one policy and one seed, run on one RunPod `cpu5c` machine. **New boxes (2027-01-01)**, with the old boxes'
result in the last column:

| ducks (N) | cooperative success | 95% interval | task success | box tipped over | falls | on the old box (2026-12-31) |
|---|---|---|---|---|---|---|
| 1 | 60/400 (15.0%) | 11.8 to 18.8 | 60/400 | 0 | 0 | same task, same result |
| 2 | 271/400 (67.8%) | 63.0 to 72.1 | 271/400 | 0 | 16 | same task, same result |
| 3 | 20/400 (5.0%) | 3.3 to 7.6 | 34/400 | 214 | 68 | 0/400; the box covered 28% of the way; 27% falls |
| 4 | 8/400 (2.0%) | 1.0 to 3.9 | 22/400 | 236 | 78 | 0/400; 22% of the way; 39% falls |
| 5 | 0/400 (0.0%) | 0.0 to 1.0 | 8/400 | 225 | 108 | 0/400; 14% of the way; 66% falls |

![Success against team size, new boxes](decentralized/z1-zeroshot-constant-load/figures/success_vs_team_size.png)

*Cooperative success (blue) and task success (orange) of n1 seed 1 at each team size on the new boxes, 400 test starts
per N, 95% intervals. The same figure for the old boxes:
[decentralized/z1-zeroshot/figures/success_vs_team_size.png](decentralized/z1-zeroshot/figures/success_vs_team_size.png).*

So the 2-duck policy cannot simply be copied onto more ducks, on either box design. Two things stand out on the new
boxes. **The box tips over** (tilts more than 30 degrees, which ends the episode) in 214, 236 and 225 of 400 episodes
at N = 3, 4 and 5, against 53, 13 and 0 on the old boxes ([box-design/TIPPING.md](box-design/TIPPING.md)). And **with
one duck held still the 3-duck team does better**: 38, 97 and 106 task successes of 200 on the check set, against 15
with all three pushing. Training at N = 3 on this box (f1) did not fix it and was stopped early.

**What happened next at N = 3 (2027-01-01, check set, 200 starts):**

| box at N = 3 (0.90 kg, 0.48 m long) | policy | cooperative success | tipped or propped | falls |
|---|---|---|---|---|
| 10 cm deep | n1 seed 1, no training at N = 3 | 10/200 (5.0%) | 135/200 | 34 |
| 10 cm deep | f1, best single reading of 4 runs | 21/200 (10.5%) | not measured (box tipped 74/200) | 22 |
| 14 cm deep (shape A) | n1 seed 1, no training at N = 3 | 44/200 (22.0%) | 0/200 | 78 |
| 14 cm deep (shape A) | l1 seed 1, best checkpoint (1M duck steps) | 65/200 (32.5%) | 0/200 | 63 |
| 14 cm deep (shape A) | l1 seed 2, best checkpoint (800k duck steps) | 63/200 (31.5%) | 0/200 | 64 |

The deeper box removes the tipping. Training on it is flat around 25 to 30% (the last checkpoints of the two l1
seeds average 28.5%; the best checkpoints are single readings picked on the set they are scored on, so they read
high). Ducks fall in 30% to 47% of episodes and big turns are unsolved (on the 63 starts that need more than +45
degrees, the two best checkpoints together have 1 success in 126 episodes).
The 14 cm box exists at N = 3 only and has a check set but no test sets.

**What limits the 3-duck policy (diagnosis from the existing episodes, 2027-01-01, nothing changed):** against the
same policy with 2 ducks (136 of 200 on its check set), about 70% of the missing successes end with a duck falling
(63 to 78 falls of 200 against 12, including 17 to 21 of 69 straight pushes against 1 of 72), about 20% are timeouts
and about 10% are a duck under its share. The timeouts are not a lack of time: in replays at twice the step limit
none of 69 finished, and in 65 the whole team had stood still short of the target. Details and proposals:
[decentralized/l1-learnable/SUMMARY.md](decentralized/l1-learnable/SUMMARY.md), section "Diagnosis".

**Falls investigation (2027-01-01, Mac replays of all 200 check starts, nothing changed):** the falls are not caused
by the deeper box (2 ducks: 9 falls of 200 on a 14 cm box against 8 on the 10 cm box); they come with the 3-duck
task (73 to 86 of 200). Nearly every duck that falls was touching a neighbour, but the three ducks touch each other
in about 70% of steps even in successes (9% with 2 ducks), so crowding is the normal state; what goes with a fall is
an end duck turned and past the end of the box. The box slows before a fall rather than stops. About 30% of 3-duck
episodes end with every duck using the stand-still action for the rest of the episode. Six clips:
[decentralized/l1-learnable/gifs/](decentralized/l1-learnable/gifs/); write-up in the same SUMMARY, section "Falls
investigation".

**Spacing test (s1, 2027-01-01, evaluation only, Mac, one seed of each policy, check set):** ducks started 30 cm
apart instead of 20 cm, on a 0.68 m long box. **Crowding is not confirmed as the main cause by the rule fixed
beforehand** (falls at most half and touching below 30% of steps, both policies). Falls dropped from 86 to 34 of
200 (no training at 3 ducks) and from 73 to 39 (l1 seed 1 at 1M, which needed 36), but ducks still touch in 68%
and 52% of steps in successes because they close up on their own. Cooperative success rose from 36 to 66 and from
58 to 76 of 200, on straight pushes only; team stalls rose from 55 to 93 and from 61 to 73. The net drop in falls
is almost all end ducks that were past the end of the box. Write-up:
[decentralized/s1-spacing/SUMMARY.md](decentralized/s1-spacing/SUMMARY.md). Nothing in use was changed.

**Box-ends test (s2, 2027-01-01, same kind of run):** the 0.68 m box with the ducks back at 20 cm apart, to
separate box length from spacing. **By its rule: both, or not settled.** Falls are 66 and 51 of 200 on it, between
the 0.48 m box (86 and 73) and the 30 cm spacing box (34 and 39). The longer box alone comes with about 10 points
fewer falls for both policies; the wider spacing with fewer still for the policy with no training only. Touching
does not go down on the longer box (84% and 73% of steps in successes), stalls rise, and big turns stay at 0 of 63
on all three boxes. Write-up: [decentralized/s2-box-ends/SUMMARY.md](decentralized/s2-box-ends/SUMMARY.md).

**Neighbour information (g1, 2027-01-02, exploratory, 2 seeds, check sets, one RunPod `cpu5c` pod):** each duck was
given a small input about its 2 nearest teammates (position, heading, speed, touching the box; 0.2 s old, with
noise), starting exactly as n1, and trained 1M duck steps at 3 ducks like l1. **Not shown to help by the rule fixed
beforehand.** On the 137 starts with turn needed up to +45 degrees the two seeds have 52 and 44 cooperative
successes against l1's 64 and 49; falls are 60 and 90 of 200 (l1: 63 and 74) and team stalls 68 and 52 (l1: 63 and
60). At 2 ducks the policy drops from n1's 120 of 200 to 19 and 65 (l1 also drops, to 48 and 83). Ducks still end
about 14 cm apart. Big turns stay at 0 of 63. A drift test on existing episodes, by its own rule, did not support
the idea that the ducks settle at the places the 2-duck policy learned. Write-up and clips:
[decentralized/g1-neighbours/README.md](decentralized/g1-neighbours/README.md).

Nothing from the central track yet.

**The scripted controller** (every duck at full speed with the same simple steering, no learning), check sets, clean
and L2 starts pooled, 400 episodes per cell:

| ducks (N) | box | task success | falls | median progress on straight pushes |
|---|---|---|---|---|
| 2 | 0.60 kg (unchanged) | 16/400 (4.0%) | 13.0% | 54.1% |
| 3 | old, 1.20 kg | 14/400 (3.5%) | 19.5% | 50.7% |
| 4 | old, 1.80 kg | 2/400 (0.5%) | 29.5% | 46.8% |
| 5 | old, 2.70 kg | 0/400 (0.0%) | 50.0% | 32.0% |
| 4 | 0.30 kg per duck, 1.20 kg | 31/400 (7.8%) | 4.8% | 72.1% |
| 5 | 0.30 kg per duck, 1.50 kg | 36/400 (9.0%) | 7.2% | 72.9% |

These rows are the `cart` steering sign, the one fixed before the runs; it later proved to turn the box the wrong way
over a whole push, and the other sign (`toward`) is reported next to it in the two write-ups. The controller is weak
everywhere (the learned policy gets 68% at N = 2), so read the rows against each other, not as what is achievable.
The 0.30 kg per duck rows ran with a 75-step limit against 135 and 198, so their fall rates are over a shorter episode:
in the first 75 steps the old boxes have 8.5% and 11.0% falls at N = 4 and 5 (a paired gap of 3.8 points at each,
95% intervals -7.0 to -0.2 and -7.5 to 0.0).

**Three problems with the old box sizing, found 2026-12-31, and why the design changed** (details in [box-design/FINDINGS.md](box-design/FINDINGS.md)):

1. The open-loop speeds that sized the masses and step limits were measured on a simulator built at an earlier mass,
   which leaves some of MuJoCo's internal weights wrong. N = 2 is unaffected. With consistent speeds the step-limit
   rule gives 128, 115, 113, 142 and 236 steps at N = 1 to 5, against 115, 130, 117, 135 and 198 in the configs.
   Training and evaluation runs were not affected, only the sizing.
2. The old design loads each duck more as the team grows (0.30 kg per duck at N = 2, 0.54 at N = 5). At N = 5 the
   full team moves the box at half the 2-duck speed and the scripted controller falls in half the episodes.
3. The longer, heavier box turns far more slowly: 2.16 degrees per second at N = 2 with the scripted controller, 0.72
   at N = 3, 0.35 at N = 4 and 0.10 at N = 5. The step limits count straight travel only.

On 2027-01-01 the project lead moved N = 3, 4 and 5 to 0.30 kg per duck with step limits that count turning time (the task table above).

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
