# z1 rerun summary: the 2-duck no-partner policy on 1 to 5 ducks, on the constant-load boxes

*Run on 2027-01-01. Plan written before the run: [PLAN.md](PLAN.md). The numbers are from
[results/results.md](results/results.md), [results/progress.md](results/progress.md),
[results/episodes.json](results/episodes.json) and [results/results.json](results/results.json); comparison numbers are
from the first z1's files and the scripted counts from the box-design findings. The first z1, on the old boxes, is in
[../z1-zeroshot/](../z1-zeroshot/SUMMARY.md) and is kept as it was.*

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the box; a **step** is one controller
decision (0.2 s); **task success** is the 80% rule (at least 80% of the box in the target, angle within 15 degrees, all
ducks standing, held 1 s); **cooperative success** is a task success in which every duck did at least 1/(2N) of the
pushing by contact impulse; **turn needed** is the clockwise rotation that points the box's pushing face at the target
centre; **constant load** is the box design of 2027-01-01 (0.30 kg of box per duck at N = 3, 4, 5).

## Answer

**The 2-duck policy still does not transfer to 3, 4 or 5 ducks with no training, on the new boxes either.** It now
scores a little above zero at N = 3 and 4 where the old boxes gave exactly zero. One policy (n1 seed 1), one seed.

Clean and L2 test sets pooled, 400 starts per N, 95% Wilson intervals:

| N | box | step limit | cooperative success | task success | falls | box tipped | timeouts | label from the plan |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.45 kg | 115 | 60/400 (15.0%, 11.8 to 18.8) | 60/400 (15.0%) | 0 | 0 | 340 | partial |
| 2 | 0.60 kg | 130 | 271/400 (67.8%, 63.0 to 72.1) | 271/400 (67.8%) | 16 | 0 | 113 | transfers (the trained size) |
| 3 | 0.90 kg | 365 | 20/400 (5.0%, 3.3 to 7.6) | 34/400 (8.5%, 6.1 to 11.6) | 68 | 214 | 84 | does not transfer |
| 4 | 1.20 kg | 403 | 8/400 (2.0%, 1.0 to 3.9) | 22/400 (5.5%, 3.7 to 8.2) | 78 | 236 | 64 | does not transfer |
| 5 | 1.50 kg | 617 | 0/400 (0.0%, 0.0 to 1.0) | 8/400 (2.0%, 1.0 to 3.9) | 108 | 225 | 59 | does not transfer |

On the old boxes (first z1) N = 3, 4 and 5 were 0/400 on both measures. The labels are the plan's descriptions, not a
pass or fail test.

## What went wrong or looked off (read this first)

1. **The box tips over in more than half of the episodes at N = 3, 4 and 5.** An episode ends "box tipped" when the box
   tilts more than 30 degrees. Counts: 214, 236 and 225 of 400, against 53, 13 and 0 of 400 on the old, heavier boxes
   and 0 of 400 at N = 2. The tip comes early (median step 45, 46 and 43). It is most common on the easier starts: at
   N = 3 it ends 85 of 142 straight pushes (turn needed within 15 degrees) and 91 of 132 medium turns, against 33 of
   110 big turns. The scripted controller almost never tipped these boxes (0 to 3 of 400 at N = 4 and 5,
   [../../box-design/FINDINGS.md](../../box-design/FINDINGS.md)); that is not like for like (a 75-step limit, the
   check sets, no scripted run at N = 3 on this box), but 197 and 203 of the tips here at N = 4 and 5 happen by step
   75. A separate look at why the box tips is in [../../box-design/TIPPING.md](../../box-design/TIPPING.md).
2. **Holding one duck still makes the team better, not worse, at N = 3.** On the check set (200 starts), task success
   is 15 with all three ducks, and 38, 97 and 106 with duck A, B or C held still. With a duck held the box tipped 1, 0
   and 0 times, against 107 with all three active. Paired differences on the 200 starts: +11.5 points (5.1 to 17.9) with A held, +41.0 (34.2 to 47.8) with B and
   +45.5 (38.4 to 52.6) with C. So at N = 3 two active ducks do better than three on the 0.90 kg box (the held duck
   still stands at the box, so this is not a true 2-duck team). None of these held-still successes is cooperative by definition. At N = 4: 6 with all four, and 6, 22,
   35, 32 with one held. At N = 5: 2 with all five, and 2, 13, 23, 17, 2.
3. **Many task successes are not cooperative.** At N = 3, 14 of the 34 task successes have a duck below its 1/6 share
   (in two of them one duck did under 0.3% of the pushing); at N = 4, 14 of 22; at N = 5, all 8.
4. **Two things changed at once** (box mass and step limit), so the rise from 0 cannot be assigned to the mass alone.
   Counting only what had happened by the old step limits (117, 135, 198 steps): task success 22, 7 and 0 of 400 and
   cooperative success 12, 5 and 0 of 400 ([results/progress.md](results/progress.md)). So at N = 3 and 4 some of the
   gain is there within the old time, and at N = 5 all 8 task successes needed the longer limit. The sets also differ
   slightly from the first z1's (no start is removed now), so this is a description, not a paired comparison.
5. **Falls went down**: on equal time (by the old step limits) 52, 63 and 89 of 400, against 109, 157 and 262 in the
   first z1; over the whole longer episodes 68, 78 and 108. An episode that ends early with the box tipped cannot end
   with a fall, so the two runs' fall counts are still not like for like.
6. **The "overshoot" rows in results.md use the first z1's label, which is under review**
   ([../z1-zeroshot/results/overshoot_label.md](../z1-zeroshot/results/overshoot_label.md)). The counts with the
   corrected measures are in [results/overshoot_recount.md](results/overshoot_recount.md). Do not read the
   "stand-still use when the box overshoots" table as "the box was turned too far".
7. N = 1 and N = 2 are the same tasks as in the first z1 and came out **identical episode by episode** (600 of 600 at
   each N), on a different pod of the same type. So the pod changed nothing at N = 1 and 2; N = 3 to 5 have no such check.

## By turn needed (clean and L2 pooled)

Cooperative success, then task success in brackets:

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 1 | 4/16 | 10/142 | 23/132 | 23/110 |
| 2 | 12/14 | 136/142 | 105/122 | 18/122 |
| 3 | 1/16 (1) | 16/142 (28) | 3/132 (4) | 0/110 (1) |
| 4 | 2/16 (2) | 6/142 (19) | 0/132 (1) | 0/110 (0) |
| 5 | 0/16 (0) | 0/142 (6) | 0/133 (2) | 0/109 (0) |

What success there is at N = 3 to 5 is mostly on straight pushes (16 of 20 cooperative successes at N = 3, 6 of 8 at N = 4). How the other endings split at N = 3, by the
same four bins: box tipped 5, 85, 91, 33; fall 6, 25, 12, 25; timeout 4, 4, 25, 51.

## How far the box got

Median share of the start distance covered: 78%, 92%, 36%, 22%, 21% for N = 1 to 5 (first z1: 78%, 92%, 28%, 22%,
14%). Episodes ending with none of the box in the target: 12, 36, 276, 289, 272 of 400.

## One duck held still (check set, 200 starts, task success)

Reported as a cost of the design, not expected to be zero (the sets no longer remove starts a smaller team can reach).

| N | all ducks | A held | B held | C held | D held | E held |
|---|---|---|---|---|---|---|
| 1 | 34 | 0 | | | | |
| 2 | 136 | 0 | 0 | | | |
| 3 | 15 | 38 | 97 | 106 | | |
| 4 | 6 | 6 | 22 | 35 | 32 | |
| 5 | 2 | 2 | 13 | 23 | 17 | 2 |

## Push share by position during big turns

From the per-step push log on the first 30 big-turn starts by id of each test set (60 replays per N, all identical to
the evaluation). Share of the contact force in steps where the box rotates at least 10 degrees per second, outer end of
the turn first, mean with a 95% interval:

| N | episodes with turning steps | share by position |
|---|---|---|
| 2 | 59 of 60 | 51.5% (48.6 to 54.4); 48.5% (45.6 to 51.4) |
| 3 | 24 of 60 | 51.4% (45.9 to 56.8); 35.7% (29.3 to 42.1); 13.0% (6.3 to 19.6) |
| 4 | 1 of 60 | not enough episodes |
| 5 | 0 of 60 | none |

At N = 3 the outer duck does about half of the turning push and the inner duck little, but this rests on only 24
episodes, 1 of them a task success. At N = 4 and 5 the box almost never rotates that fast.

## What it might mean (guesses, labelled as guesses)

- Guess: three or more copies of the 2-duck policy push harder together than the lighter box needs, and the box tips.
  The held-still result at N = 3 (two active ducks rarely tip the same box) points that way. The tipping file looks at this.
- Guess: the policy learned its pushing with a partner on a 0.30 kg per duck load and a 0.28 m box; it has never seen a
  box this long, so its view of "the box" (one position and heading) hides where along the box it stands.
- Not a guess: constant load did not by itself make this 2-duck policy (one seed) work on larger teams.

## Run conditions

- Policy: `runs/stage2-nopartner-n1/s1/best.zip`, sha256
  `dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e` (on the policy release).
- Machine: RunPod `cpu5c` pod, 16 vCPUs, Linux x86_64, Python 3.12.4, mujoco 3.10.0, stable_baselines3 2.9.2, numpy
  2.4.1, onnxruntime 1.24.4, torch 2.9.1. One job on the pod. The first pod rented for this run sat on an overloaded
  host (a timing loop ran about 40 times slower than on the f1 pod) and was replaced before any result was produced.
- Sets: `experiments/test_sets/stage3_n{N}_{checks,clean_200,L2_200}.json` (N = 3, 4, 5 rebuilt for constant load; the
  first z1's are in `experiments/test_sets/superseded/design1/`).
- Command: `scripts/rl.sh scripts/rl/run_z1_zeroshot.py --tag constant-load --workers 14`.
- Episodes: 3,000 with all ducks active, 3,000 held-still (200 per held duck), 240 replays with the push log.

## Clips (chosen by the plan's rule, all identical to their evaluation episodes)

[gifs/](gifs/): `n1_big_turn_success_start115.gif`, `n2_big_turn_success_start004.gif`,
`n3_straight_push_success_start119.gif`, `n3_big_turn_failure_start168.gif`, `n4_big_turn_failure_start115.gif`,
`n5_big_turn_failure_start153.gif`. The rule picks the big-turn failure with the most box inside the target, which was a timeout at each N, so none of these shows a tipped box; the
tipping file has frames of tipped episodes.

## Not done

- No clips were reviewed with the review tool.
- One policy seed. The other two n1 seeds were not run.
- No paired comparison with the first z1: the 200-start test sets share 197, 186 and 197 box poses at N = 3, 4, 5.
- The pod's processor model was not recorded for this run, and three of the GIFs are 1.8 to 3.6 MB, over the usual 1 MB.
- The N = 4 and 5 numbers describe the 2-duck policy only; nothing was trained at any N here.
