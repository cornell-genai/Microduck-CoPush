# r1: does the reward favour stopping for good over pushing on? (analysis only)

*Analysis of existing episodes, no new training and no new evaluations. Part 1 below (the question and the rule) was
written on 2027-01-02 and committed before anything was computed. The results are added under it.*

Words: a **duck** is a simulated MicroDuck robot; **n1 seed 1** is the Stage 2 per-duck policy; **l1** is n1 trained
1M duck steps at 3 ducks; **g1** is the same with neighbour information; a **team stall** is an episode that runs to
the step limit in which every duck was commanded to stand still for 5 s (25 steps) straight; **PPO** is proximal
policy optimization, the training method; the **return** of an episode is its reward summed over its steps.

## Part 1: the question and the rule (before computing)

**The reward in use at 3 ducks** (`reward.version: v1.1-t130` with the l1 and g1 overrides), per 0.2 s step:

| term | what it pays |
|---|---|
| progress | 10 x the metres the box moved toward the target centre this step |
| angle | 1 x the radians the box's angle error shrank this step |
| overlap | 8 x the change in the share of the box inside the target this step |
| time penalty | -3 / 444 per step, so a full 444-step episode costs 3 |
| fall penalty | -10 when a duck falls, and the episode ends |
| box lost or tipped | -10, and the episode ends |
| success bonus | +10 when the success condition has held for 1 s, and the episode ends |

So on paper: a team that stops for good keeps what it earned and pays at most 3 for the time; a team that pushes on
can gain the rest of the progress, the overlap and the bonus, or lose 10 on a fall.

**Data.** The per-step records of the five final policies at 3 ducks on the 14 cm deep box, from the g1 pod
evaluations (`runs/stage3-scaling/g1/evals/{n1s1,l1s1_1M,l1s2_1M,s1_995328,s2_995328}_n3.json`, 200 check starts
each). The reward terms are rebuilt from the recorded box distance, angle error and overlap at every step, the
episode's length and its ending. Before use, the rebuilt terms are checked against the simulator's own terms on a
few episodes replayed on the Mac.

**What is reported.**

1. Whole episodes: the mean return, term by term, of team stalls, of falls, of successes and of the rest, for each
   policy.
2. Where the box is when a team stalls (the step the standing still begins): distance to the target centre, share
   of the box in the target, angle error.
3. The decision itself. For each team stall, the reward it collected from the step the stall began to the end, set
   against episodes that were in a similar state and kept pushing: episodes of the same policy that are not team
   stalls and whose box came within the same 5 cm band of distance to the target, counted from their first step in
   that band. For those: how often a duck fell afterwards, how often they succeeded, and their mean reward from
   there on. Reward from there on is given two ways: summed as is, and discounted at 0.99 per step, which is what
   PPO maximizes (a reward 100 steps ahead counts about a third).

**The rule.** "The reward favours stopping" is **supported** if the team stalls' mean discounted reward from the
stall on is higher than the mean discounted reward from there on of the matched episodes that kept pushing, with
all five policies pooled and in at least four of the five policies on their own. Otherwise it is **not supported**,
and the summary says so plainly. The summed (undiscounted) version is reported next to it but does not decide.

**Known limits, before looking.**
- Episodes that kept pushing were not assigned at random: the same policy chose to push there, so their states can
  differ from the stalled ones in ways the distance band does not capture (angle, how the ducks stand). The matched
  comparison is evidence about what the policy experienced, not an experiment.
- These are final policies acting without exploration noise; during training the ducks act with noise and fall more.
- Check set only, one machine (the pod), 200 starts per policy.

## Part 2: results (2027-01-02)

Full tables: [results/reward.md](results/reward.md). Numbers: [results/reward.json](results/reward.json), one row per
team stall in [results/stalls.json](results/stalls.json). Made by `scripts/rl/r1_reward_stall.py`.

**The check first.** On 6 episodes replayed on the Mac, the rebuilt return matches the simulator's own to within
0.003 on every term ([results/check.json](results/check.json)). A first version was off by up to 0.85 on the angle
term because the stored angle error keeps its sign and the reward uses its size; that was found by this check and
fixed before any table was made.

### The answer

**By the rule, "the reward favours stopping" is NOT SUPPORTED.** From the same 5 cm band of distance to the target,
episodes that kept pushing collected far more reward than the stalled teams did from the stall on: +7.40 against
-0.64 (discounted), all five policies pooled, and the same direction in all five policies (0 of 5 the other way).
Of the matched episodes that kept pushing, 63% went on to succeed and 31% ended with a duck falling.

| policy | team stalls | matched episodes that kept pushing: a duck fell | succeeded | stall, reward from there on (discounted) | pushed on (discounted) | stall (summed) | pushed on (summed) |
|---|---|---|---|---|---|---|---|
| n1 seed 1 | 49 | 33% | 59% | -0.62 | +6.71 | -1.92 | +9.03 |
| l1 seed 1 | 63 | 26% | 72% | -0.64 | +9.01 | -1.97 | +11.20 |
| l1 seed 2 | 60 | 32% | 62% | -0.65 | +7.11 | -2.01 | +9.29 |
| g1 seed 1 | 68 | 29% | 60% | -0.64 | +7.55 | -1.92 | +9.12 |
| g1 seed 2 | 52 | 38% | 61% | -0.65 | +6.26 | -1.90 | +8.14 |
| all five pooled | 292 | 31% | 63% | -0.64 | +7.40 | -1.95 | +9.41 |

Those shares are among episodes that did not later stall. The verifier's own count with later stalls included gives
48% success, 23% falls and 24% stalling later, with pushing on at +6.17 against -0.64: the same answer.

**A harder match, added after seeing those tables, is inconclusive.** The rule's match is on distance only: each
stall is matched with about 95 episodes, most of them passing through that band with the box moving. In the 10 steps
before a team stall begins the box moves a median 1.75 mm per step, where a box being pushed does about 7. So a
second match was tried, **not part of the rule**: the same 5 cm band, and the box nearly stopped (under 1 mm per
step over the last 10 steps), in an episode that did not go on to stall.

| policy | team stalls with a match | different episodes matched | of those: a duck fell | succeeded | timed out or other | stall (discounted) | pushed on (discounted) | stall (summed) | pushed on (summed) |
|---|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 44 of 49 | 28 | 26% | 9% | 65% | -0.62 | -1.65 | -1.94 | -1.68 |
| l1 seed 1 | 58 of 63 | 16 | 41% | 43% | 16% | -0.64 | -0.56 | -1.97 | +2.46 |
| l1 seed 2 | 57 of 60 | 22 | 42% | 10% | 48% | -0.65 | -2.01 | -2.02 | -3.98 |
| g1 seed 1 | 66 of 68 | 27 | 15% | 4% | 81% | -0.64 | -0.53 | -1.90 | -1.21 |
| g1 seed 2 | 41 of 52 | 28 | 72% | 8% | 20% | -0.65 | -5.66 | -1.89 | -6.14 |
| all five pooled | 266 of 292 | 121 | 37% | 15% | 48% | -0.64 | -1.83 | -1.95 | -1.84 |

Discounted, stopping scores higher pooled (-0.64 against -1.83) and in 3 of 5 policies; summed, pushing on is ahead
by a hair (-1.84 against -1.95). An independent check found this comparison fragile, so it decides nothing:

- Many of the matched slow-box steps are a fall already under way: of those that end in a fall, 41% fall within 5
  steps, and the box is slow there because a duck is toppling. Leaving out steps within 10 of a fall turns the
  pooled figure to about 0 against -0.64 (that filter uses the outcome, so it leans the other way).
- The sign depends on the speed threshold (at 3 mm per step it flips) and on one policy (without g1 seed 2 the
  pooled figure is -1.13).
- It rests on 16 to 28 different episodes per policy, and it was chosen after looking.

(The figures in these three points are the verifier's, from its own code; they are not in the results files.)

### What the numbers say, in plain words

1. **A stall is far better paid than a fall and far worse paid than a success.** Whole episodes, mean return: team
   stall +2.6 to +4.2, fall -4.5 to -5.6, success +22.6 to +23.3. This says little about the choice itself: stalled
   teams and teams that fell had earned about the same before the end (5.5 to 7.2 against 5.0 to 6.2 of progress,
   angle and overlap reward), so the gap is the 10 for the fall less the time saved.
2. **Standing still costs little once it has begun.** From the stall on, the time penalty is all there is: about -2
   summed, and -0.64 after discounting (it cannot exceed about 0.68 however long the wait, because PPO counts a
   penalty 100 steps ahead at about a third). A fall costs 5 to 15 times that, depending on discounting and how
   soon it comes.
3. **Where the teams stop:** a median 25.7 cm from the target centre (quartiles 17.4 to 36.0 cm), with a median 27%
   of the box in the target, angle error 17 degrees, beginning around step 142 of 444. 68 of 292 stalls have at
   least half the box in the target and 2 have 80% or more. 289 of 292 are standing still over the last 25 steps.
   So these are mostly not near misses.
4. **From the same distance, pushing on pays** (the rule's comparison): success is about twice as likely as a fall
   among the matched episodes, and a success is worth over 20.
5. **The ducks stop one at a time, while the box is still moving.** Before the first duck stops for good the box
   moves a median 6.9 mm per step over the last 10 steps (quartiles 5.0 to 9.4), which is ordinary pushing speed
   (7.0 in successes), and it was under 1 mm per step in 0 of 288 stalls. The whole team is standing still a
   median 50 steps later (quartiles 21 to 104). The box slows as ducks drop out; it is not stuck when the first one
   quits. (This table was added after the independent check, which found it; section 7 of the results.)

**So, plainly: this data does not support "the reward favours stalling."** By the rule it is not supported, in all
five policies. The harder comparison is inconclusive. And the idea that the box gets stuck first and the ducks then
sensibly give up does not fit the order of events: a duck stops while the box is still moving at normal speed, at a
point where pushing on pays well on average. Why that first duck stops is not answered here. It may be something the
duck sees in its own view (its place along the box, its heading, a teammate in the way), and not the reward.

### Figure

![reward by ending, and stopping against pushing on](figures/r1_reward.png)

Left: mean return of whole episodes by ending. Right: the rule's comparison, reward from there on for stalled teams
against matched episodes that kept pushing from the same distance band.

### Limits

- The comparison is not an experiment: the episodes that kept pushing were not chosen at random. The harder match
  and the order-of-events table were added after seeing the first tables.
- Final policies, acting without exploration noise. During training the ducks act with noise and fall more, so the
  odds the learner saw were worse than these.
- Discounting is applied from the matched step, as PPO's value estimate does; the value network's own estimates
  were not read.
- One machine (the pod), check set only, 200 starts per policy, 3 ducks on the 14 cm deep box only.
