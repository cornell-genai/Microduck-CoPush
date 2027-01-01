# l1 summary: tipping is fixed, but training is flat; the rule passes only at each seed's best of five noisy checkpoints

*Run on 2027-01-01 on two RunPod `cpu5c` pods (16 virtual processors each; a pod is a rented machine), one seed per
pod. Plan and rule: [PLAN.md](PLAN.md). The l1 numbers are from [results/curve.md](results/curve.md) and
[results/episodes.json](results/episodes.json) (2,200 episodes: the start policy and 5 checkpoints of each seed, 200
check starts each), made by `scripts/rl/run_l1_learnable.py --stage report`; numbers for the 10 cm box and for 2
ducks are from the tipping runs ([../../box-design/TIPPING.md](../../box-design/TIPPING.md)). Words are explained in
the plan; a Wilson interval is the usual 95% interval for a rate. Check set only; no test set exists for this box.*

## Answer

**This is not a clean pass.** Three things are true:

- **Tipping is fixed.** Tipped or propped is 0 of 200 in every evaluation on the 14 cm deep box.
- **The 2-duck policy with no training at N = 3 now gets 44 of 200 (22.0%)** on this box, against 10 of 200 on the
  10 cm box.
- **Training is flat around 25 to 30%.** The ten trained checkpoints run from 42 to 65 of 200 with no steady climb.

**The rule's verdict, as written, is "pass"**, and it is reported as that. But it passed only because the rule
scores each seed's best of five noisy checkpoints:

| seed | best checkpoint | cooperative success | needed | tipped or propped | needed |
|---|---|---|---|---|---|
| 1 | 1M duck steps (331,776 simulator steps) | 65 of 200 (32.5%, 95% interval 26.4 to 39.3) | 60 | 0 of 200 | under 20 |
| 2 | 800k duck steps (266,240 simulator steps) | 63 of 200 (31.5%, 25.5 to 38.2) | 60 | 0 of 200 | under 20 |

**Why the pass says little:**

1. **The seeds clear the line by 5 and 3 episodes of 200, at one checkpoint each, and no other checkpoint of either
   seed reaches 60** (the next best are 54 and 56). Seed 2 fell back to 49 at its last checkpoint. The intervals of
   both best readings reach well below 30%.
2. **The best checkpoint is picked on the same 200 starts it is scored on** (the plan said so beforehand). Picking
   the highest of five noisy readings reads high. A fairer size of the gain: the two seeds at their last checkpoint
   average 28.5%, which is 6.5 points above the start policy on paired starts (95% interval 0.9 to 12.1; seed 2 alone
   is +2.5, -4.1 to 9.1); all ten trained checkpoints together average 26.5%, 4.5 points above (-0.2 to 9.2), which
   is no measurable difference.
3. **The start policy already had 44 of 200 (22.0%) with no training at N = 3.** Most of the distance from f1's 5%
   to here comes from the box shape, not from training.
4. **The curves do not climb.** Seed 1 is flat or falling through 800k (49) and jumps only at 1M; seed 2 peaks at
   800k and drops back to 49 at 1M. Readings move between 42 and 65.
5. **The same 200 starts were used three times:** to choose the box shape, to pick each seed's checkpoint and to
   score it.

What is solid: **the tipping is gone.** Tipped or propped is 0 of 200 in all 11 evaluations (2,200 episodes); the
largest peak tilt at the two best checkpoints is 3.4 degrees and the largest anywhere is 10.8 degrees (under the 15
degrees that counts as propped). On the 10 cm deep box the same start policy tipped or
propped the box in 135 of 200.

## The learning curve

Cooperative successes of 200 on the check set (tipped or propped is 0 everywhere):

| duck steps (simulator steps) | seed 1 | seed 2 | seed 1 falls | seed 2 falls |
|---|---|---|---|---|
| 0, the start policy | 44 | 44 | 78 | 78 |
| 200k (65,536) | 54 | 51 | 87 | 77 |
| 400k (133,120) | 53 | 42 | 88 | 78 |
| 600k (198,656) | 48 | 56 | 83 | 61 |
| 800k (266,240) | 49 | **63** | 93 | 64 |
| 1M (331,776) | **65** | 49 | 63 | 74 |

Step counts are the plan's; the real checkpoints are at 196,608, 399,360, 595,968, 798,720 and 995,328 duck steps.
Paired against the start policy on the same starts, only the two best readings are above it with an interval that
excludes 0: seed 1 at 1M by 10.5 points (3.9 to 17.1) and seed 2 at 800k by 9.5 points (1.8 to 17.2). The other
eight are not. That is 2 of 10 comparisons with no correction for making ten of them, and the start policy was
evaluated on seed 1's pod only, so seed 2's comparison crosses two machines.

![Learning curve, both seeds](figures/l1_learnable.png)

*Caption: [figures/captions.md](figures/captions.md). Policy: the N = 3 specialist from n1 seed 1, seeds 1 and 2,
both drawn. Set: the shape A check set, 200 starts per point. Bars: 95% Wilson intervals.*

## What is still wrong on this box

- **Falls.** A duck falls in 61 to 93 of 200 episodes (30% to 47%) at every trained checkpoint (78 for the start
  policy; 63 and 64 at the two best checkpoints; 38% over all ten). On the 10 cm box the start policy had 34 falls, but most of its episodes ended
  tipped first.
- **Turns.** At the best checkpoints almost all successes are on small turns. By turn needed (below -15, -15 to +15,
  +15 to +45, above +45 degrees; 10, 69, 58 and 63 starts): the start policy gets 1, 37, 6 and 0; seed 1 at 1M gets
  2, 41, 21 and 1; seed 2 at 800k gets 9, 42, 12 and 0. **Above +45 degrees (63 starts, a third of the set), the two
  best checkpoints together have 1 success in 126 episodes.**
- **Timeouts** are a third of episodes (66 and 67 of 200 at the best checkpoints) at a 444-step limit.
- Push split: at the best checkpoints 6 task successes of 71 and 6 of 69 are not cooperative (one duck under 1/6 of
  the push); 12 of 56 for the start policy.

## Run conditions

- Start policy `runs/stage2-nopartner-n1/s1/best.zip` (n1 seed 1), same reward as n1, no reward for how the push is
  split. Box 0.48 x 0.14 x 0.09 m, 0.90 kg, ducks 4.5 cm behind the rear face, 444 steps, target 0.60 x 0.20 m.
  Config: [config-a.yaml](config-a.yaml).
- 995,328 duck steps (331,776 simulator steps) per seed: seed 1 trained in 48.7 minutes, seed 2 in 36.0 minutes,
  plus five 200-start evaluations each. The first 98,304 duck steps took 260 s on seed 1's pod (264 s per 100k); the projection (under
  1 hour and about $0.50 per seed) was far under the 6-hour limit.
- The two pods report different kernel versions (same library versions), so the two seeds are not strictly one
  machine.
- Cost: the pods ran 2.06 and 1.90 hours at $0.56 per hour, $2.22. About $1 of that was idle time after the runs
  had finished, before the pods were deleted (the coordinator's delay).
- Not run: test sets (none exist for this box), the one-duck-held-still test, clips of the trained policies, a third
  seed. Checkpoints and logs: `runs/stage3-scaling/l1-a/` (git-ignored).

## What it means

The deeper box removes the tipping, and the 2-duck policy on it starts at 22% with 3 ducks. Training for 1M duck
steps did not clearly move it: the honest reading is "flat around 25 to 30%", with the pass coming from the best of
five noisy readings per seed. This is not evidence that 3 ducks can be trained to anything like the 2-duck level
(136 of 200, 68%, for the same policy on the 2-duck check set): big turns are unsolved and ducks fall in 30% to 47%
of episodes. Tipping is also not shown to be the only reason the earlier run (f1) did not learn, since training is
flat on the box that does not tip. What limits it is examined in the diagnosis section below.

## Diagnosis: what limits the 3-duck policy (analysis only, nothing changed)

*Asked for by the project lead on 2027-01-01 before any migration or f1. Tables:
[results/diagnosis.md](results/diagnosis.md), made by `scripts/rl/l1_diagnose.py`. Sections 1 to 4 come from the
existing check-set evaluations (200 starts each, run on the pods). Section 5 comes from small replays on a Mac: the
first 60 starts of the shape A check set (fixed before looking), at twice the step limit, with every step recorded,
for the start policy and both seeds' last checkpoints. The Mac's episodes are not the pod's, start by start.
**Correction (found later the same day): those 60-start replays were run with start noise switched on by mistake
(each duck shifted and rotated off its spot), not the clean starts the check set uses. The numbers below that come
from them (the "replays" sentences in points 1, 2 and 4) are kept but superseded by the falls investigation at the
end of this file, which reran all 200 starts clean. The stall finding held. The fall finding changed: on clean
starts the box is slowed before a fall, not nearly stopped (it still moves at 3 mm per step or more in 49 of 86
falls before training).** The
2-duck number used here is the same policy (n1 seed 1) on the 2-duck check set: 136 of 200 (68%), not 75%.*

**The gap.** The 2-duck policy gets 136 of 200 on its check set. The two l1 seeds at their last checkpoint get 65
and 49 on the 3-duck check set (57 on average), so about 79 successes of 200 are missing. Counting how the missing
episodes end, against 2 ducks:

| how the episode ends | 2 ducks | 3 ducks, mean of the two last checkpoints | change | part of the gap |
|---|---|---|---|---|
| a duck fell | 12 | 68.5 (63 and 74) | +56.5 | about 70% |
| timeout | 51 | 67 (66 and 68) | +16 | about 20% |
| task success, one duck under its share | 0 | 7.5 (6 and 9) | +7.5 | about 10% |
| box tipped | 1 | 0 | -1 | |

**1. Falls explain most of it.** A duck falls in 63 to 78 of 200 episodes at 3 ducks (start policy and the three
checkpoints looked at) against 12 at 2 ducks. It is not the longer episode: 50 to 70 of those falls come within the
first 130 steps, the 2-duck limit. It is not only the turns: on straight pushes (turn needed within 15 degrees) 17
to 21 of 69 episodes end in a fall at 3 ducks against 1 of 72 at 2 ducks, which is 57% to 83% of the drop there (94%
to about 55% to 60%; the rest is a duck under its share and a few timeouts). In the replays, in the 2 s before a fall the box is almost stopped (a median of 1.1 to 2.0 mm per step
toward the target, against 3.4 to 4.5 over the episode) while the duck that falls is commanded at 70% to 82% of full
speed on average (the median is 90% to 100%). So the pattern is a duck falling while pushing hard on a box that has
nearly stopped; this is 16 to 18 replayed falls per policy on a Mac, a correlation, not a tested cause. Training did
not reduce the falls (61 to 93 across the ten trained checkpoints, 78 before training). Under this policy the 3-duck
box moves at a median of 5.9 (no training) to 6.8 mm per step, against 10.5 for 2 ducks, although three ducks
walking straight with no controller move this box at 11.2 (`../../box-design/results/variants_sizing.md`).

**2. The timeouts are not a lack of time: the team stops.** Of the 69 replayed episodes that reach step 444 without
ending, none finishes by step 888. In 65 of them every duck was commanded to stand still for 5 s straight, starting
at a median of step 125 to 160 depending on the policy (single stalls start anywhere from step 73 to 407), with the
box a median of about 0.24 m from the target. In 59 of the 69 no duck touches the box in the last 5 s before step
444, and only 2 had the box still moving then. So **there is no sign that a longer step limit would add anything**
(60 starts per policy, on a Mac), and the 444 steps are not what limits success (the median success takes 78 to 97
steps). The policy gives up short
of the target, mostly on turns: the stalls are 0 to 1 on straight pushes, 6 to 10 on +15 to +45 degrees and 10 to
15 above +45 degrees (of 12, 26 and 19 starts). Where it stops on those turns, the angle is usually close (median
error 4 to 20 degrees) and the box is short of the target (median overlap 0.2 to 0.6). In the 200-start evaluations of the start
policy and the three checkpoints looked at, no timeout ends "80% in"; they end under 80% in, with the angle fine (36
for the start policy, 22 to 28 trained) or off (28, and 38 to 45 trained).

**3. By turn needed** (cooperative success; N = 2, then the 3-duck start policy, seed 1 at 1M, seed 2 at 1M):

| turn needed | 2 ducks | 3 ducks, no training | seed 1 at 1M | seed 2 at 1M |
|---|---|---|---|---|
| below -15 degrees | 11/11 | 1/10 | 2/10 | 4/10 |
| -15 to +15 (straight) | 68/72 (94%) | 37/69 (54%) | 41/69 (59%) | 40/69 (58%) |
| +15 to +45 | 43/54 (80%) | 6/58 (10%) | 21/58 (36%) | 5/58 (9%) |
| above +45 | 14/63 (22%) | 0/63 | 1/63 | 0/63 |

About a third of the gap sits on straight pushes (mostly falls), a third to a half on +15 to +45 degrees (falls and
stalls), about a sixth on big turns, which the policy already fails at 2 ducks (22%), and about a tenth on the 10
starts below -15 degrees. Training moved two cells and kept neither across seeds: +15 to +45 degrees for seed 1 (6
to 21; seed 2 has 12 at 800k and 5 at 1M) and below -15 degrees for seed 2 (1 to 9 at 800k, then 4 at 1M).

**4. Push share and stand-still by position** (push share from the pod evaluations, stand-still from the Mac
replays). Before training, on big clockwise turns the outer duck (A, left end) does 47% of the pushing, the middle
duck (B) 23% and the inner duck (C) 30%, and C is told to stand still more (44% of steps before any stall, against
24% and 21% for A and B). So the 2-duck "inner duck waits" pattern partly carries over, with the middle duck doing
least. After training the split is flatter for seed 1 (33%, 32%, 35%) and less so for seed 2 (39%, 32%, 29%), and C
still stands still most (36% to 37%). One duck under its 1/6 share costs 6 to 12 successes of 200, a small part.
With one duck held still this was not run on this box.

**What goes with most of the gap, in order:** (1) ducks falling while pushing a box that has nearly stopped,
including on straight pushes, about 70%; (2) the team standing still short of the target on turns, about 20%; (3)
uneven push share, about 10%. This is a count of how episodes end, not a tested cause. Limits of this accounting: a fall ends the episode, so some of those episodes would have stalled
instead of succeeding; the 2-duck and 3-duck check sets are not the same starts; the replays are 60 starts on
another machine; and nothing here was tested by changing something.

**What it suggests changing (proposals only, nothing done):**

1. **Find why the box stops under three ducks and why a duck then falls**, before more training. Watch clips of the
   falls on straight pushes (the simplest case: 17 to 21 of 69). If ducks jam each other or the middle duck is squeezed,
   the fix is spacing or the docking distance; if it is the pushing gait against a stopped box, the per-duck speed
   command may need to drop when the box is not moving.
2. **Do not lengthen the step limit.** No replayed timeout finished with twice the time. A shorter limit would make
   evaluation and training cheaper at a small cost: 90% of successes finish by about step 120 to 145, 5 or 6 per
   policy take more than 130 steps and 1 to 3 more than 200.
3. **Look at the stand-still action.** Once every duck stands still and none touches the box, nothing in what a duck
   sees changes, so the team rarely restarts (in 9 of the 69 replays a duck moves again after step 444; none
   finishes). The same policy times out on 40 of 63 big turns at 2 ducks, so this is
   probably the known big-turn failure of n1 seed 1 showing up on medium turns with the longer box. That was not
   replayed at 2 ducks, so it is a guess. (Replayed later: the guess is mostly wrong. At 2 ducks only 9 of 59
   timeouts are a team stall; see the falls investigation.) Options to test: forbid standing still unless the box is mostly in the
   target, or a cost for the whole team standing still away from the target.
4. **Training budget.** 1M duck steps is 332k simulator steps, roughly 1,500 to 1,800 episodes per seed (from the
   evaluations' mean episode length of 190 to 230 steps; training episodes were not counted). Flat
   curves after so few episodes do not show the task cannot be learned; they show this recipe does not learn it
   fast. That is an argument for fixing 1 and 3 first, not for a bigger run.
5. Migration and f1 would inherit all of this: on the deeper box 2 ducks do not fall more but stall more (measured
   later, see the falls investigation), and a
   fine-tune against a specialist that sits at 25% to 33% would again be an empty comparison.

## Falls investigation (analysis only: no training, no config change, Mac only)

*Asked for by the project lead on 2027-01-01. Tables: [results/falls.md](results/falls.md), made by
`scripts/rl/l1_falls.py` from per-step replays on a Mac of every check start (200 per case, clean starts, twice the
step limit): 2 ducks on the 10 cm box in use, 2 ducks on a 14 cm box built in memory (same policy n1 seed 1, ducks
the same 4.5 cm behind the rear face), and 3 ducks on the 14 cm box with n1 seed 1 (no training) and with l1 seed 1
at 1M. "Before a fall" is the last 2 s. The Mac's episodes are not the pods' start by start, so counts differ a
little from the evaluations above. One policy seed per case. The script and the clip rule were committed before the
full replays were read. Before that commit I had run two smoke tests (4 starts of the 2-duck 14 cm case and 6
starts of the trained 3-duck case) and seen how each ended; start 3, the first stall clip, was one of those six.*

| case | cooperative | falls | timeouts | timeouts where the whole team stood still |
|---|---|---|---|---|
| 2 ducks, 10 cm box (130 steps) | 132/200 | 8 | 59 | 9 |
| 2 ducks, 14 cm box (130 steps) | 118/200 | 9 | 73 | 23 |
| 3 ducks, 14 cm box, no training (444 steps) | 36/200 | 86 | 70 | 55 |
| 3 ducks, 14 cm box, l1 seed 1 at 1M (444 steps) | 58/200 | 73 | 64 | 61 |

**1. Which duck falls, and crowding.**

- **Every position falls.** On turns the fallers are 22 outer, 15 middle, 22 inner before training and 16, 11, 24
  after. On straight pushes it is the end ducks: 24 end and 4 middle before training, 19 and 4 after (two ends, one
  middle, so an end duck falls about 2.4 to 3 times as often as the middle one; only 4 middle falls).
- **Nearly every duck that falls was touching another duck**: 85 of 87 before training and 71 of 74 after, for a
  median of 8 to 9 of the last 10 steps. Its nearest neighbour comes within a median of 8 cm in those 2 s (typically
  11 cm; they start 20 cm apart). At 2 ducks it is 4 of 8 and 5 of 9, and the closest approach is 14 cm.
- **But the ducks crowd in the successes too.** At 3 ducks two ducks are touching in 68% to 71% of the steps of
  successful episodes (81% to 87% in episodes that end in a fall), against 9% at 2 ducks on the 10 cm box and 27%
  on the 14 cm box. The middle and right-hand ducks touch most (55% of steps in successes), then the left and middle
  (29%). So crowding is the normal state with 3 ducks, and touching alone does not separate a fall from a success.
- **What goes with a fall more often: an end duck past the end of the box.** Of the end ducks that fall, 51 of 68
  (no training) and 34 of 59 (trained) had their centre beyond the end of the box in the last 2 s, having drifted 6
  to 7 cm outward; among end ducks in successful episodes that ever happens to 14 of 86 and 21 of 126. The faller is
  also turned a median of 14 degrees away from the push direction (1.5 to 2.6 degrees earlier in the episode) and
  loses touch with the box at some step for 42 of 87 and 50 of 74 fallers. Limits: 17 and 25 end fallers never went
  past the end, and 19 and 15 fallers are middle ducks; going past the end may be a sign of a duck already turned and
  stumbling, not the cause; the same is seen in the few 2-duck falls (6 of 8 and 8 of 9); and the comparison is with
  end ducks in successes only.

**2. Why the box slows first.** It slows rather than stops: a median of 2.4 to 3.4 mm per step before a fall
against 6.7 earlier in the same episodes (the earlier "1 to 2 mm" came from the noisy-start replays). It is not
turning (about 1 degree per second). By a simple split with thresholds of my choosing: the box is still moving at 3
mm per step or more in 49 of 86 falls before training and 25 of 73 after; stopped with the ducks pushing the same
way in 26 and 29; stopped with the ducks turning it against each other in 7 and 15; turning in 3 and 4; hardly any
push in 1 and 0. The total force on the box does not drop (8.2 and 7.4 N before a fall, 7.8 and 7.7 N earlier), but the part of it toward the target halves
(4.2 to 4.4 N down to 1.9 to 2.1 N) and one duck is off the box part of the time (2.4 to 2.7 ducks touching it,
3.0 earlier). So the reading that fits best is: the ducks bunch up, one is turned and slides toward or past an end,
the push stops pointing at the target, the box slows, and that duck falls. "Pushing against each other" in the
sense of opposed turning moments is the smaller part (7 of 86 and 15 of 73 falls). This is a description of what precedes the
falls, not a tested cause, and why the ducks bunch up is not established.

**3. Is it the deeper box or the third duck?** Not the deeper box. With 2 ducks and the same policy the 14 cm box
gives 9 falls of 200 against 8 on the 10 cm box. So the falls come with the 3-duck task, which differs from the
2-duck one by the third duck and by the longer box (0.48 against 0.28 m) together; these replays do not separate
those two. It is not the longer episode either: 77 of 86 and 65 of 73 falls happen within 130 steps. The deeper box does cost something at 2 ducks, but through stalls, not
falls: cooperative success 118 against 132 of 200, timeouts 73 against 59, team stalls 23 against 9 (same policy,
same starts, no training on the deeper box; one run each, not paired-tested here). At 2 ducks the ducks also touch
more on the deeper box (27% of steps against 9%).

**4. The team-stands-still timeouts.**

- At 3 ducks 55 of 70 (no training) and 61 of 64 (trained) timeouts are a team stall (27.5% and 30.5% of all 200
  starts). With twice the time 0 and 1 of all the timeouts finish, and none of the team stalls does. At 2 ducks 9 of
  59 timeouts are a team stall when the whole 5 s must fit inside the 130-step limit, as counted here, and 18 of 59
  when the stall only has to begin before the limit (37 of 73 on the 14 cm box); the 3-duck counts barely move (56
  and 61). So at 2 ducks the stall is a smaller part of the timeouts, but not as small as 9 of 59 suggests, and my
  earlier guess that the 2-duck timeouts were the same stall is at most partly right.
- **Every duck uses the stand-still action, and for the rest of the episode.** The team stall begins at a median of
  step 141 to 151 (anywhere from step 22 to 417) and each duck is then held standing for a median of about 320 to
  355 of the 444 steps (332 and 345 over all ducks). A duck moves again before the limit in only 5 of 55 and 2 of 61 stalls.
- **They do not stop together.** The first duck stops for good a median of 43 to 57 steps (9 to 11 s) before the
  last one, against 9 to 11 steps at 2 ducks. After training the outer duck is most often first (33 outer, 18
  middle, 10 inner on turns); before training it is even (16, 18, 19).
- In successful episodes the stand-still action is hardly used on straight pushes (a median of 0 steps for every
  duck) and on turns mostly by the outer duck (a median of 12 to 19 steps, about a fifth of the episode; only 10
  and 21 such episodes).
- Where the team stops: a median of 0.23 to 0.30 m from the target, overlap 0.22 to 0.40, angle error 14 to 17
  degrees.

**Clips** (l1 seed 1 at 1M, this Mac; rule fixed before looking: the first 4 falls on straight pushes and the first
2 team stalls, by start id; each clip matches its replay): [gifs/](gifs/).

| clip | start | turn needed | what happens |
|---|---|---|---|
| `l1s1_n3a_fall_straight_start006.gif` | 6 | +4.6 degrees | an end duck falls at step 57 |
| `l1s1_n3a_fall_straight_start007.gif` | 7 | -7.5 degrees | an end duck falls at step 93 |
| `l1s1_n3a_fall_straight_start070.gif` | 70 | -1.4 degrees | an end duck falls at step 44 |
| `l1s1_n3a_fall_straight_start073.gif` | 73 | -5.4 degrees | the middle duck falls at step 34 |
| `l1s1_n3a_team_stands_still_start003.gif` | 3 | +35.2 degrees | the whole team stands still from step 141; clip ends 20 s later |
| `l1s1_n3a_team_stands_still_start011.gif` | 11 | +59.4 degrees | the whole team stands still from step 258; clip ends 20 s later |

The two stall clips are 1.3 MB (start 3) and 1.1 MB (start 11), a little over the usual 1 MB.

**What this suggests (nothing done):** the falls are not a box-depth problem; they come with three ducks bunching up
on the longer box. Things
worth testing next, each as one change: wider spacing between ducks on the 3-duck box (it is 20 cm, the 2-duck
spacing); a longer box so an end duck has more room before it runs off the end; and the stand-still action, which
at 3 ducks ends 28% to 31% of the episodes with the whole team parked short of the target.
