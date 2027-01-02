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

**But that match is loose, and a harder one points the other way.** The rule's match is on distance only, and it
matches each stall with about 95 episodes, most of them simply passing through that band with the box moving. The
stalled teams were not in that state: in the 10 steps before a stall begins the box moves a median 1.7 mm per step,
where a moving box does about 11. So a harder match was added **after seeing the tables above; it is not part of
the rule and is weaker evidence**: the same 5 cm band, and the box nearly stopped (under 1 mm per step over the last
10 steps), in an episode that did not go on to stall.

| policy | team stalls with a match | different episodes matched | of those: a duck fell | succeeded | timed out or other | stall (discounted) | pushed on (discounted) | stopping scores higher |
|---|---|---|---|---|---|---|---|---|
| n1 seed 1 | 44 of 49 | 28 | 26% | 9% | 65% | -0.62 | -1.65 | yes |
| l1 seed 1 | 58 of 63 | 16 | 41% | 43% | 16% | -0.64 | -0.56 | no |
| l1 seed 2 | 57 of 60 | 22 | 42% | 10% | 48% | -0.65 | -2.01 | yes |
| g1 seed 1 | 66 of 68 | 27 | 15% | 4% | 81% | -0.64 | -0.53 | no |
| g1 seed 2 | 41 of 52 | 28 | 72% | 8% | 20% | -0.65 | -5.66 | yes |
| all five pooled | 266 of 292 | 121 | 37% | 15% | 48% | -0.64 | -1.83 | yes |

Once the box has nearly stopped, teams that kept pushing succeeded in only 15% of the matched cases and a duck fell
in 37%; their reward from there on averaged -1.83 against -0.64 for stopping. It is mixed (3 of 5 policies, and l1
seed 1 and g1 seed 1 are the other way by a hair), it rests on 16 to 28 different episodes per policy, and it was
chosen after looking. Read it as a lead, not a finding.

### What the numbers say, in plain words

1. **A stall is far better paid than a fall and far worse paid than a success.** Whole episodes, mean return: team
   stall +2.6 to +4.2, fall -4.5 to -5.6, success +22.6 to +23.3. A stalled team keeps about 6 to 7 of reward already
   earned (progress about +3.3 to +4.3, overlap about +1.7 to +2.9) and pays 3 for the time. A fall costs 10.
2. **Standing still costs almost nothing once it has begun.** From the stall on, the time penalty is all there is:
   about -2 summed, and only -0.64 after discounting, because PPO counts a penalty 100 steps ahead at about a third.
   One fall costs about 15 times that.
3. **Where the teams stop:** a median 25.7 cm from the target centre (quartiles 17.4 to 36.0 cm), with a median 27%
   of the box in the target, angle error 17 degrees, starting around step 142 of 444. 68 of 292 stalls have at least
   half the box in the target and 2 have 80% or more. 289 of 292 are still standing still at the end: they stop for
   good. So these are mostly not near misses; the team gives up with about a quarter of a metre to go.
4. **From a moving box, pushing on pays** (the rule's comparison): the chance of success is about twice the chance
   of a fall and success is worth over 20.
5. **From a box that has already stopped, it may not** (the later, weaker comparison): success is rare there, and
   then 10 for a fall against 0.64 for waiting makes stopping the better-paid choice.

So the data does not support "the reward favours stalling" as a general statement, and it does not support it by
the rule fixed beforehand. What the data is consistent with is narrower: **the box gets stuck first, and once it is
stuck the reward gives the ducks little reason to keep trying and a large reason not to.** Why the box gets stuck
(ducks crowding, pushing against each other, a big turn needed) is not answered here.

### Figure

![reward by ending, and stopping against pushing on](figures/r1_reward.png)

Left: mean return of whole episodes by ending. Right: the rule's comparison, reward from there on for stalled teams
against matched episodes that kept pushing from the same distance band.

### Limits

- The comparison is not an experiment: the episodes that kept pushing were not chosen at random, and the harder
  match was picked after seeing the first tables.
- Final policies, acting without exploration noise. During training the ducks act with noise and fall more, so the
  odds the learner saw were worse than these.
- Discounting is applied from the matched step, as PPO's value estimate does; the value network's own estimates
  were not read.
- One machine (the pod), check set only, 200 starts per policy, 3 ducks on the 14 cm deep box only.
