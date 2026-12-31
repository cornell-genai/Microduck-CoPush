# n2 plan: more long turns in training, to fix the no-partner policy's weak spot

*Written 2026-12-30, before launching. Config: [config.yaml](config.yaml). Run script: `scripts/rl/run_n2_turning.py`.
Diagnosis it rests on: [diagnosis/diagnosis.md](diagnosis/diagnosis.md) and
[diagnosis/push_by_position_n1_s1.md](diagnosis/push_by_position_n1_s1.md). Previous run: [n1](../n1-distill/SUMMARY.md).*

Terms. A **duck** is a simulated MicroDuck robot. One **step** is one controller action, 0.2 s. **PPO** (proximal policy
optimization) is the training method. **Cooperative success** is a success under the **80% rule** (at least 80% of the box
inside the target, box angle within 15 degrees of the target's, both ducks standing, held 1 s) where each duck did at
least 25% of the pushing (contact impulse). The **centre rule** only asks for the box centre inside. The **check set** is
200 fixed starts used to pick checkpoints; the four **test sets** are 200 fixed starts each, never trained on. The **solo
test** holds one duck still for the whole episode. **n1** is the Stage 2 policy: each duck sees only itself, the box and
the target, with its last 4 views. A difference is **measurable** when its paired 95% interval excludes 0 and every seed is
on the same side.

**Turn angle** of a start: the rotation that points the box's pushing face at the target centre, positive = clockwise.
The target is ahead and to the right of the box, so clockwise is the long side. This is not the box's start yaw offset
(at most 45 degrees) that the n1 summary's three-column table used; that table's "turned > +15 deg" column holds turn
angles of about 40 to 69 degrees.

## Diagnosis (n1 seed 1, the n1 seed with the most cooperative successes on the check set: 147, 145 and 140 of 200)

From the cached evaluations, four test sets pooled (800 episodes):

| turn angle | episodes | cooperative success | mean steps to success (limit 130) | share of n1's training starts |
|---|---|---|---|---|
| below -15 | 33 | 31 (94%) | 67 | 5.7% |
| -15 to +15 | 264 | 258 (98%) | 64 | 31.3% |
| +15 to +45 | 274 | 238 (87%) | 75 | 33.5% |
| above +45 | 229 | 50 (22%) | 99 | 29.5% |

- **The weak spot is turns above 45 degrees, not everything above 15.** From +15 to +45 the policy wins 87%; above +45 it
  wins 22%. The other seeds and the teacher h3 show the same cliff (above +45: seed 2 45%, seed 3 34%, h3 35%).
- **Long turns are not rare in training.** n1 trained on uniform box offsets, which already puts 68.7% of starts above
  15 degrees on either side and 29.5% above +45. This contradicts the assumption in the task brief that big turns are
  seldom seen.
- **How the 179 failures above +45 end:** timeout with the box angle more than 15 degrees off at the last step 107 (60%),
  timeout with the angle fine but under 80% of the box inside 37 (21%), fall 33 (18%), box tipped 1, timeout with both met
  but not held 1. At the last step of those timeouts the box is near the target (median 0.14 m from its centre, median
  47% inside) with a median angle error of 23 degrees (10th to 90th percentile 8 to 76); 41 of 145 had 80% inside at some
  point and lost it.
- **From 60 replays with per-step logging** (45 above +45, 15 from +15 to +45; 30 failures, 30 successes; all 60 identical
  to the cached evaluation): the box angle came within 15 degrees at some point in 29 of the 30 failures (median step 17)
  and left that band again in all 29. The box is turned clockwise past the target's angle on the way (median net rotation
  50 degrees clockwise) and is not turned back in time. Of the 23 timeouts among them, 17 had the angle off at the last
  step, and in 7 of those 17 the error was still shrinking (more than 1 degree over the last 2 s).
- **Time is tight but is not the main story.** Successes above +45 take 99 steps on average and 44% of them finish after
  step 100. But only 7 of the 30 replayed failures (23%) are timeouts whose angle was still improving at the end.
- **Who pushes during turns (n1 seed 1, same 60 replays):** in steps where the box rotates at least 10 degrees per
  second, the duck on the outer end of the turn supplies 53.8% of the contact force (95% interval 51.8 to 55.7; successes
  52.4%, 50.8 to 54.1; failures 55.1%, 51.5 to 58.6). That is a small lean toward the outer duck, close to equal
  pushing. It is partly true by mechanics, since a box turns toward the side that pushes less. Measured by the turn the
  task still needs instead of the box's own rotation (a measure added after the first was read), the outer duck's share is
  51.4% (49.4 to 53.3): equal within the interval.

## The one change

**Option (a), adjusted: 30% of training starts are redrawn until the turn angle is above 45 degrees**
(`env.box_start: {turn_frac: 0.30, turn_min_deg: 45.0}`; both signs count, though no start in range is below -45). The
other 70% are the uniform draws n1 trained on. Starts above +45 go from 29.5% of training to about half (50.6% in 100,000
simulated draws); starts above 15 on either side go from 68.7% to 77.8%. Box offsets stay inside the same range, so no
start is new, only more frequent. The check and test sets are unchanged.

Why this and not the brief's wording: the brief's option (a) asked for turns above 15 degrees (both signs) to be about
half of training, but they are already 68.7%, so that would have lowered them. The failures sit above +45, so that bin
is the one raised to about half.

Why not option (b), a longer step limit: its condition was that long-turn failures are mostly timeouts whose angle was
still improving at the last step. They are not (7 of 30 replayed failures). A guess, not a finding: the step limit may
still cost some successes on the longest turns, and it is the next thing to test if n2 does not work.

**Nothing else changes.** Same view (own view, 4 stacked, no partner), same reward as n1 (v1.1-t130 plus 8 x the change in
overlap), same box (0.60 kg), same 130-step limit, same start noise. No reward for how the push is split between ducks.

## Method

- Fine-tune from n1 seed 1's pick (`runs/stage2-nopartner-n1/s1/best.zip`, step 1,201,408, sha256 dbf709acd617...,
  `d2-push-nopartner-n1-s1` on the release). 3 seeds (PPO seeds 1, 2, 3), 1,000,000 duck steps each (500,000 simulator
  steps: half of n1's fine-tune budget, counted the way n1's 2M was).
- A checkpoint every 200,000 steps, all kept, each evaluated on the check set. The pick per seed is the checkpoint with
  the most cooperative successes on the check set (ties: task successes, mean final overlap, earlier step). A seed with
  0 task successes on the check set at 400,000 steps stops and is reported as stopped.
- Baseline: n1 seed 1's pick, the same policy n2 starts from. Its evaluations are the cached ones from the n1 run (same
  sets, same task, same view; today's 80 replays reproduced them exactly).

## Decision rule (fixed before launch, scored on the check set)

n2 **works** if all three hold, comparing n2 (3 seeds averaged per start) with n1 seed 1 on the same starts:

1. Cooperative success (80% rule) on starts with a turn above 15 degrees, both signs pooled (134 of the 200 check starts;
   n1 seed 1 wins 84 of them, 62.7%), is measurably above n1's.
2. Cooperative success over all 200 check starts (n1 seed 1: 147, 73.5%) is not measurably worse than n1's. "Measurably
   worse" means the paired interval is entirely below 0 and every seed is below n1.
3. Both solo tests (duck A held still, duck B held still) are under 10% task success for every pick.

A seed that stops early counts as a failed seed: with fewer than 3 picks n2 does not work.

Caveats stated now. The picks are chosen on the same check set the rule is scored on, from 5 checkpoints each, which
favours n2 (n1 seed 1's own pick was chosen on it from 10, which favours n1). The four test sets are the unbiased read and
are reported next to the rule; if they disagree with the check set, the summary says so first. n2 also has 1M more
training steps than n1 seed 1's pick; the control for that is n1 seed 1's own later checkpoints (trained on to 2.0M with
uniform starts), already evaluated on the check set, reported by turn angle next to n2.

## What is reported

For n1 seed 1 and each n2 pick, on the check set and all four test sets: cooperative success under the 80% rule
(headline) and the centre rule, overall and by turn angle (below -15, -15 to +15, +15 to +45, above +45), both solo tests,
timeouts, falls, tip-overs, steps to success, 95% intervals, and paired differences (3 seeds averaged). The check-set curve
per seed, with a note if it is still rising at 1M. The per-step push log on long turns for n1 seed 1 and the best n2 pick:
the outer duck's share of the pushing. Three clips: a long-turn success, a long-turn failure, a straight push. Bad, null
and surprising results are reported first.

## Run time (expected)

Training about 45 minutes per seed (n1 took 69 to 108 minutes for twice the steps), 15 check-set evaluations, then 39
test and solo evaluations at about 100 s each with 8 workers: about 4 hours on this Mac (Apple M3, 16 GB), longer if the
memory guard grants fewer workers.
