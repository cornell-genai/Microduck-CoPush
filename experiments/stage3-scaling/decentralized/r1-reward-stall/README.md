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
