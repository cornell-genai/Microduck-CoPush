# Box design findings: two ways to size the box for 4 and 5 ducks

*Measured 2026-12-31 (evening, US Eastern) on RunPod `cpu5c` pods (the turn rates were re-measured on a second pod
of the same type after midnight, see section 4). Plan, written before the runs and extended at 22:26 (turn rate, step
limits from the new speeds) one minute after the first open-loop output was committed: [PLAN.md](PLAN.md). The
`toward` held-still runs were not in the plan. The cause of the speed mismatch was reproduced on the Mac, not the pod.
An independent verifier rechecked every number against the per-episode files; its corrections are applied. Nothing in the Stage 3 configs or sets was changed; the project lead decides. Front page:
[../README.md](../README.md).*

Terms. A **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the box. **Design 1** is the current
Stage 3 box: the lightest mass at which a team missing one duck moves the box at most half as fast. **Design 2** is a
constant load of 0.30 kg of box per duck. **Open-loop speed** is how fast the box moves when every duck is commanded
full speed ahead with no steering, in mm per 0.2 s control step. **Entry distance** is how far the box must travel to
enter the target. **Turn needed** is the clockwise rotation that points the box's pushing face at the target centre; a
**big turn** needs more than +45 degrees; a **straight push** needs between -15 and +15. **Task success** is the 80%
rule (at least 80% of the box inside the target, box heading within 15 degrees of the target's, every duck standing, held 1 s);
**cooperative success** adds that every duck did at least 1/(2N) of the pushing by contact impulse. The **scripted
controller** is the non-learned one of [../scripted-baseline/PLAN.md](../scripted-baseline/PLAN.md): every duck at full
speed with the same proportional turn command, in two sign variants, `cart` and `toward`. **Check set:** 200 fixed
starts per N. **Clean** and **L2** are the two duck start-noise settings (none, and the jitter used in training).
**z1** is the earlier zero-shot run (the 2-duck policy run unchanged on 1 to 5 ducks); **f1** is the planned
fine-tuning run at N = 3. **p90** is the 90th percentile.

## Recommendation first

**Move N = 4 and N = 5 to the constant load (Design 2), set the step limit from straight travel plus turning time,
and let the cooperative-success metric, not the box mass, check that every duck works.** Reasons, each from a
measurement below:

1. **Design 1 overloads the ducks at N = 4 and 5.** The full team moves the box at 6.18 and 3.71 mm per step, against
   7.64 at N = 2. The scripted controller falls in 29.5% and 50.0% of episodes (13.0% at N = 2) and succeeds in 2 and 0
   of 400. With Design 2 the same controller falls in 4.8% and 7.2% and succeeds in 31 and 36 of 400 (`cart` sign,
   fixed before the runs; `toward`: falls 26.8% and 40.5% against 4.5% and 6.8%, successes 5 and 0 of 400 against 14
   and 10). **Part of the gap in falls is exposure time:** Design 2 episodes last 75 steps against 135 and 198.
   Counting only falls in the first 75 steps, Design 1 has 8.5% and 11.0% with `cart` (paired difference -3.8 points
   at each N, 95% intervals -7.0 to -0.2 and -7.5 to 0.0) and 12.5% and 14.5% with `toward` (-8.0 and -7.8 points,
   intervals -11.8 to -4.2 and -11.8 to -3.8). So on equal time Design 2 still falls less, clearly with `toward` and
   only just with `cart`.
2. **Design 1 makes the box nearly impossible to turn.** The scripted controller (`toward` sign) rotates the box at
   0.35 degrees per second at N = 4 and 0.10 at N = 5, against 2.16 at N = 2 (about 22 times slower at N = 5; the
   interval on 0.10 puts that anywhere from about 15 to 46 times). With Design 2 it is 1.26 and 0.76 (2.8 times
   slower at N = 5).
3. **Design 1's step limits at N = 4 and 5 are below what its own rule gives on consistent speeds** (142 against 135,
   236 against 198), though inside the measurement's range (127 to 160, 194 to 302), and that rule counts straight
   travel only.
4. **What Design 2 gives up is real and measured:** a team missing one duck still moves the box at 66% (N = 4) and 77%
   (N = 5) of full speed, and with the scripted controller it still finishes on 11 and 28 of 200 starts with `cart`
   (0 and 8 with `toward`). Design 1 keeps that at 0 (its full team finishes only 2 and 0 of 200). So under Design 2 "every duck is needed" is no longer true of the task; it has to be read from
   the metric (cooperative success) and from held-still tests reported as a cost, not expected to be zero.

What this recommendation does not rest on: any learned policy at N = 4 or 5 (none exists), the test sets (no episode was run on them; their start
poses feed only the geometric counts),
or more than one scripted controller. The scripted controller is weak at every team size, so the absolute success
rates are low in both designs; the comparison between designs is what carries weight.

## 1. Open-loop speed and step limits

10 runs of 10 s per cell, every simulator built at the run's mass
([results/openloop.md](results/openloop.md)). "Missing one" is the fastest of the teams with one duck held still.

| N | design | mass | kg per duck | all ducks (mm per step) | missing one (mm per step) | ratio | step limit |
|---|---|---|---|---|---|---|---|
| 4 | 1 | 1.80 kg | 0.45 | 6.18 | 3.18 | 0.51 | 135 in the config; 142 from the rule |
| 4 | 2 | 1.20 kg | 0.30 | 11.75 | 7.76 | 0.66 | 75 from the rule |
| 5 | 1 | 2.70 kg | 0.54 | 3.71 | 1.71 | 0.46 | 198 in the config; 236 from the rule |
| 5 | 2 | 1.50 kg | 0.30 | 11.77 | 9.01 | 0.77 | 75 from the rule |

The rule is `step limit = ceil(1.3 x 90th percentile entry distance / N-duck speed)`, a 30% margin on straight travel.
No run ended in a fall. The standard deviation over the 10 runs is 0.6 to 1.1 mm per step for the four full teams in
the table (0.4 to 1.5 over all ten cells, N = 1 to 5), so each mean is good to about 0.3 to 1.1 mm per step (95%
interval).

Two things stand out. At 0.30 kg per duck the box moves faster at N = 4 and 5 (11.75, 11.77) than the 2-duck box does
(7.64), so "constant load per duck" is not "constant speed": Design 2 is an easier straight push than N = 2, not an
equal one. And at N = 4 the re-measured ratio is 0.51 (95% bootstrap interval over the 10 runs 0.47 to 0.56), which cannot be
told apart from the rule's 0.50.

### Step limits from the re-measured speeds, every N

| N | config mass | step limit in the config | all-duck speed now | limit the rule gives now | speed recorded 2026-12-30 | limit it gave |
|---|---|---|---|---|---|---|
| 1 | 0.45 kg | 115 | 6.87 | 128 | 7.64 | 115 |
| 2 | 0.60 kg | 130 | 7.64 | 115 | 7.66 | 115 |
| 3 | 1.20 kg | 117 | 7.76 | 113 | 7.52 | 117 |
| 4 | 1.80 kg | 135 | 6.18 | 142 | 6.52 | 135 |
| 5 | 2.70 kg | 198 | 3.71 | 236 | 4.42 | 198 |

By the rule, the limits in the configs are 13 steps short at N = 1, 7 short at N = 4 and 38 short at N = 5, and 4 long
at N = 3. N = 2 keeps the heavy-box standard of 130, which is above the rule's 115. No config was changed. With 10
runs per cell the rule's limit is known only to within 122 to 135 (N = 1), 109 to 118 (N = 3), 127 to 160 (N = 4) and
194 to 302 (N = 5); only the N = 1 config limit lies outside its range
([results/equal_window_and_intervals.md](results/equal_window_and_intervals.md)).

### Why the 2026-12-30 speeds do not repeat (cause found and reproduced)

The speeds behind the Stage 3 masses and limits were measured with the simulator built at one box mass and each run's
mass set afterwards, at reset. That path changes the box's mass and inertia but leaves the weights MuJoCo computes when
it builds the model at the build mass. On 2026-12-30 the simulators appear to have been built at 0.30, 0.60, 1.00,
1.40 and 1.80 kg for N = 1 to 5, the masses the configs held before the final ones were chosen (inferred; the configs
of that moment are not in git). Rebuilding at those masses with today's code reproduces the runs that were checked
exactly, the whole 50-step travel curve (one run per N at N = 1, 3 and 5, five at N = 4, two at N = 2), on the Mac;
code, library and operating-system changes were ruled out. Details, commands and what was not checked:
[results/speed_mismatch_cause.md](results/speed_mismatch_cause.md).

What follows from it:

- **N = 2 is unaffected** (built and run at 0.60 kg). N = 1, 3, 4 and 5 were sized on a mixed setup.
- **Ordinary runs are unaffected.** Training and evaluation build the simulator at the config mass and never change it,
  so z1 and the learned policies ran on a consistent box.
- **The first Design 2 speeds here had the same flaw** and are superseded
  ([results/openloop_mixed_build.md](results/openloop_mixed_build.md) is kept, marked). The difference was 1% to 6% in the all-duck
  speeds (up to 13.5% in single held-duck cells).
- **The first turn rates here had the same flaw for Design 2** (found by the verifier, not by me): the turn-rate
  script built each simulator at the Design 1 mass. The script now builds at the run's mass and every cell was
  re-measured; see section 4.
- **Possibly wider (a guess, not tested):** anything that sets the mass per episode, such as the mass-range runs of
  Stage 1, ran with the same mismatch between the mass and the compiled weights.

## 2. The scripted controller at N = 4 and 5

Check sets, 200 starts run with clean and with L2 duck start noise (400 episodes per cell, the same 200 starts twice).
Full table with every interval: [results/scripted_summary.md](results/scripted_summary.md).

| design | steer | N | task success | cooperative success | falls | box tipped | median progress | median progress, straight pushes |
|---|---|---|---|---|---|---|---|---|
| 1 | cart | 4 | 2/400 (0.5%) | 2/400 | 118/400 (29.5%) | 0 | 21.5% | 46.8% |
| 1 | cart | 5 | 0/400 (0.0%) | 0/400 | 200/400 (50.0%) | 0 | 16.8% | 32.0% |
| 2 | cart | 4 | 31/400 (7.8%) | 31/400 | 19/400 (4.8%) | 0 | 34.2% | 72.1% |
| 2 | cart | 5 | 36/400 (9.0%) | 36/400 | 29/400 (7.2%) | 0 | 22.8% | 72.9% |
| 1 | toward | 4 | 5/400 (1.2%) | 5/400 | 107/400 (26.8%) | 0 | 18.3% | 60.4% |
| 1 | toward | 5 | 0/400 (0.0%) | 0/400 | 162/400 (40.5%) | 0 | 13.4% | 46.2% |
| 2 | toward | 4 | 14/400 (3.5%) | 14/400 | 18/400 (4.5%) | 3 | 32.8% | 75.5% |
| 2 | toward | 5 | 10/400 (2.5%) | 10/400 | 27/400 (6.8%) | 0 | 24.8% | 76.4% |

For scale, the same controller on the current N = 2 and N = 3 boxes
([../scripted-baseline/SUMMARY.md](../scripted-baseline/SUMMARY.md)): `cart` 16 and 14 of 400, falls 13.0% and 19.5%,
straight-push progress 54.1% and 50.7%; `toward` 36 and 16 of 400, falls 15.2% and 20.0%, straight-push progress 74.6%
and 66.9%.

Not in the table: the box was lost in 13 of 400 episodes (Design 1, `cart`, N = 5) and in 3 and 14 of 400 (Design 1,
`toward`, N = 4 and 5), and never under Design 2.

What the table shows: under Design 1 falls rise from about 1 in 8 (`cart`) or 1 in 7 (`toward`) at N = 2 to 1 in 2
(`cart`) or 2 in 5 (`toward`) at N = 5, and successes go to zero. Under Design 2 the N = 4 and N = 5 teams fall in 4.5%
to 7.2% of episodes against 13.0% and 15.2% for the 2-duck team, but over 75 steps against 130. In its first 75 steps
the 2-duck team falls in 4.2% (`cart`) and 10.5% (`toward`), so on equal time Design 2 falls less often than the
2-duck team with `toward` only. The Design 2 teams cover as much or more of a straight push (72% to 76%). Their
success rate against the 2-duck team depends on the sign: higher with `cart` (7.8% and 9.0% against 4.0%), lower with
`toward` (3.5% and 2.5% against 9.0%); no interval was computed for these comparisons across team sizes. Design 2 ran
with a 75-step limit, a little over half the 2-duck limit of 130, and 84% to 91% of its episodes end at the limit, so
its success rates are probably held down by time (not tested with a longer limit; the 2-duck team also runs out of
time in 82% and 74% of episodes at 130 steps).

**Falls on equal time** ([results/equal_window_and_intervals.md](results/equal_window_and_intervals.md)). Most Design 1
falls come after step 75, so the fall columns above compare unequal episode lengths. Falls in the first 75 steps only:

| steer | N | Design 1 | Design 2 | paired Design 2 minus Design 1 (95% bootstrap interval over the 200 starts) |
|---|---|---|---|---|
| cart | 4 | 34/400 (8.5%) | 19/400 (4.8%) | -3.8 points (-7.0 to -0.2) |
| cart | 5 | 44/400 (11.0%) | 29/400 (7.2%) | -3.8 points (-7.5 to 0.0) |
| toward | 4 | 50/400 (12.5%) | 18/400 (4.5%) | -8.0 points (-11.8 to -4.2) |
| toward | 5 | 58/400 (14.5%) | 27/400 (6.8%) | -7.8 points (-11.8 to -3.8) |

On whole episodes the paired differences are larger and every interval excludes 0 (falls -24.8, -42.8, -22.2 and -33.8
points; task success +7.2, +9.0, +2.2 and +2.5 points, in the same row order).

## 3. A team missing one duck

Scripted controller, clean starts, each duck held still in turn (200 starts per held duck).

| design | steer | N | all ducks: task success | task successes with each duck held | starts where some team missing one duck succeeds |
|---|---|---|---|---|---|
| 1 | cart | 4 | 2/200 | A 0, B 0, C 0, D 0 | 0/200 |
| 1 | cart | 5 | 0/200 | A 0, B 0, C 0, D 0, E 0 | 0/200 |
| 2 | cart | 4 | 20/200 | A 1, B 0, C 0, D 10 | 11/200 |
| 2 | cart | 5 | 32/200 | A 12, B 3, C 3, D 1, E 16 | 28/200 |
| 2 | toward | 4 | 8/200 | A 0, B 0, C 0, D 0 | 0/200 |
| 2 | toward | 5 | 7/200 | A 8, B 1, C 0, D 0, E 0 | 8/200 |
| 1 | toward | 4 | 2/200 | A 0, B 0, C 0, D 0 | 0/200 |
| 1 | toward | 5 | 0/200 | A 0, B 0, C 0, D 0, E 0 | 0/200 |

The Design 1 zeros say little by themselves, because the full team hardly succeeds either (2 and 0 of 200). So the
plan's second, geometric count ([results/missing_one_reach.md](results/missing_one_reach.md)): how many of the 200
clean test-set starts lie within what the fastest team missing one duck covers in the step limit at its open-loop
speed, ignoring turning.

| N | design | step limit | fastest team missing one covers | starts within its reach |
|---|---|---|---|---|
| 4 | 1 | 135 (config) | 0.429 m | 0/200 |
| 4 | 1 | 142 (rule) | 0.451 m | 9/200 |
| 4 | 2 | 75 (rule) | 0.582 m | 105/200 |
| 5 | 1 | 198 (config) | 0.338 m | 0/200 |
| 5 | 1 | 236 (rule) | 0.403 m | 2/200 |
| 5 | 2 | 75 (rule) | 0.676 m | 182/200 |

The zeros for Design 1 at the config limit are by construction: when the Stage 3 sets were built, every start within
the missing-one team's open-loop reach was dropped. The same filter under Design 2 would drop about half the starts at
N = 4 and nine in ten at N = 5, so it cannot be used to make every duck necessary there. In the Design 2 held-still runs the
successes that remain come mostly with an end duck held: D at N = 4 and A or E at N = 5 with `cart`, A at N = 5 with
`toward` (which leaves none at N = 4). So which duck the team can do without depends on the steering sign, and with
`toward` at N = 4 no team missing a duck finished any start, though the full team finished only 8 of 200. Holding a
duck does not always lower success: at N = 5 with `toward` the team with duck A held finished more starts (8) than
the full team (7).

## 4. How fast the box turns, and the step limit that implies

A longer box is much harder to rotate. For a uniform box the rotational inertia is mass x (length squared + width
squared) / 12. Relative to the 2-duck box (a formula, not a measurement):

| N | Design 1 | Design 2 |
|---|---|---|
| 3 | 5.4 times | 4.1 times |
| 4 | 16.0 times | 10.7 times |
| 5 | 39.9 times | 22.2 times |

Measured: the scripted controller on the first 10 check-set starts that need a big turn, clean starts, 10 s each, as
the box's rotation toward the needed direction in degrees per second ([results/turn_rate.md](results/turn_rate.md)).

| N | design | mass | `toward`: mean rate (95% interval) | `cart`: mean rate | step limit, straight travel only | step limit with turning time (`toward`) | limit in the config |
|---|---|---|---|---|---|---|---|
| 2 | both | 0.60 kg | 2.16 (1.85 to 2.47) | -3.07 | 115 | 309 | 130 |
| 3 | 1 | 1.20 kg | 0.72 (0.56 to 0.87) | -0.87 | 113 | 689 | 117 |
| 3 | 2 | 0.90 kg | 1.47 (0.89 to 2.04) | -1.14 | 84 | 365 | |
| 4 | 1 | 1.80 kg | 0.35 (0.24 to 0.47) | -0.40 | 142 | 1,311 | 135 |
| 4 | 2 | 1.20 kg | 1.26 (0.97 to 1.54) | -0.75 | 75 | 405 | |
| 5 | 1 | 2.70 kg | 0.10 (0.05 to 0.15) | -0.20 | 236 | 4,479 | 198 |
| 5 | 2 | 1.50 kg | 0.76 (0.57 to 0.95) | -0.62 | 75 | 617 | |

`step limit with turning time = ceil(1.3 x (p90 entry distance / N-duck speed + p90 turn needed / turn rate))`, with
the 90th percentile of the size of the turn needed over the 200 clean test starts (63 to 64 degrees at every N).

**Re-measured.** The first version of this table had the Design 2 rows measured on a simulator built at the Design 1
mass (the mixed setup of section 1; found by the verifier). The script now builds every simulator at the run's mass,
and all cells were run again on a second `cpu5c` pod. The Design 1 and N = 2 rows came out identical to the first
run; the Design 2 rows moved from 1.55, 1.14 and 0.80 degrees per second (limits 351, 438, 588) to the values above.
The first output is kept, marked superseded: [results/turn_rate_mixed_build.md](results/turn_rate_mixed_build.md).
Two runs ended early in a fall (N = 4 Design 1 `cart`, N = 5 Design 2 `toward`); their rate is over the time they ran.

How to read it:

- **The plan named `cart` as the headline and it gives no finite limit at any N**, because with `cart` the box ends
  rotated away from the needed direction in 10 of 10 runs in every cell. `toward` rotates it toward in 10 of 10 runs
  in every cell but one (9 of 10 at N = 3, Design 2), so the `toward` column is the informative one. That is a departure from the plan, made after seeing
  the numbers, and is said here plainly.
- **The absolute limits are set by a weak turner and should not be used as they stand.** The learned 2-duck policy's
  box is rotating at about 6 degrees per second (1 s mean, median over 56 overshoot episodes, z1 push logs) when it
  comes within 15 degrees of the target's heading. That is a rate at one moment, not a 10 s mean; the scripted
  controller's own peak 1 s rate at N = 2 is 6.56. No whole-push turn rate of the learned policy was computed. Even
  so, 309 steps at N = 2 against a config limit of 130 agrees in direction with z1, where the learned
  policy succeeded on only 15% of big turns.
- **The scaling across N is the finding.** In Design 1 the turn rate falls to a third at N = 3, a sixth at N = 4 and
  about one twenty-second at N = 5. In Design 2 it falls to 68%, 58% and 35%. The 10 starts are not identical across
  N (8 ids are shared by all four), and the N = 5 Design 1 interval of 0.05 to 0.15 puts its drop anywhere from about
  15 to 46 times. Whatever a good controller's rate is at N = 2, a limit
  sized for straight travel alone leaves less and less room for turning as the team grows, far more so in Design 1.

### The cart-like counter-rotation, and whether it explains the learned policy's overshoot

When every duck is commanded to turn one way, the box first swings slightly the other way, like a cart pushed from
behind: on 6 starts, with ducks turning opposite to the needed rotation (`cart`), the box rotated toward the needed
direction by a mean of 1.5 (N = 3) and 2.3 (N = 2) degrees in the first 2 s ([../scripted-baseline/results/sign_check.md](../scripted-baseline/results/sign_check.md)).
Over 10 s this reverses and the box follows the ducks' heading, which is why `cart`, chosen from that short check,
turned out to be the wrong sign for a whole push.

Could the same delay explain why the learned 2-duck policy turns the box past the target's heading on big turns (56 of 60
replays in z1)? **Tested on z1's push logs, and not supported**
([../decentralized/z1-zeroshot/results/overshoot_lag.md](../decentralized/z1-zeroshot/results/overshoot_lag.md)):

- In 56 of 56 overshoot episodes the ducks' net torque on the box is still clockwise at the step the box passes 15
  degrees beyond the target's heading. The box is being driven, not coasting. Once the drive does stop, the rotation
  stops within a median 0.6 s and 0.2 degrees.
- Under the learned policy there is no wrong-way start: 0 of 60 replays rotate the wrong way by more than 0.5 degrees
  in the first 2 s.
- At that crossing the pushing face still points a median 41 degrees left of the target centre. A guess, not tested:
  on these starts the policy is turning the box to aim at the target, which needs a rotation beyond the target's own
  heading, and z1's "overshoot" label counts that as overshooting. The logs hold no duck headings, so a delay between a
  duck's command and its own turning cannot be ruled out.

## The trade-off in plain words

**Design 1 forces every duck to be needed but overloads each duck as the team grows.** To make a team of 4 crawl when
one duck stops, the box has to be heavy enough that 4 ducks only just move it well; for 5 ducks, heavier still per
duck. The result at N = 5 is a box that 5 ducks push at half the 2-duck speed, that a simple controller cannot keep
upright behind (half the episodes end in a fall with `cart`, 40.5% with `toward`, over 198 steps), and that turns
about 22 times slower than the 2-duck box. A policy
failing at N = 5 under Design 1 could be failing to coordinate, or simply be overloaded. The two cannot be told apart.

**Design 2 keeps the load per duck constant but lets a team missing one duck finish more often.** Every duck carries
the 0.30 kg share it carries at N = 2, falls stay low (lower than Design 1 on equal time too, by 4 to 8 points) and
the box still turns. The price is that 4 of 5 ducks can do
the job, slower: the task no longer proves cooperation by itself. Cooperation then has to be checked by the metric,
which already requires every duck to do at least 1/(2N) of the pushing, and by reporting what holding a duck still
costs.

## Recommendation, with reasons

1. **Adopt Design 2 at N = 4 and 5** (1.20 kg and 1.50 kg). It removes the overload that confounds "does control
   scale" with "is each duck overloaded": falls 4.8% and 7.2% against 29.5% and 50.0% (`cart`, unequal episode lengths;
   8.5% and 11.0% for Design 1 in the first 75 steps), straight-push speed 11.75 and 11.77 mm per step against 6.18
   and 3.71, turn rate 1.26 and 0.76 degrees per second against 0.35 and 0.10 (`toward`). The turn rate and the speed
   are the strongest of these; the fall gap on equal time is small with `cart`.
2. **Keep cooperative success as the headline and treat held-still runs as a measured cost.** Under Design 2 a
   held-still success is expected sometimes (11 and 28 of 200 with `cart`, 0 and 8 with `toward`), so "0% with a duck held"
   can no longer be a pass condition at N = 4 and 5. Report, for each held duck, how success changes.
3. **Do not reuse Design 1's start filter.** It would remove 105 of 200 starts at N = 4 and 182 of 200 at N = 5. The
   existing sets can be kept as they are (same box lengths, same starts).
4. **Set step limits from straight travel plus turning time, with the turn rate of a competent controller,** not from
   straight travel alone. 75 steps (the straight-travel rule under Design 2) would leave no time to turn. This needs
   one more measurement once a policy that turns the N-duck box exists; until then a limit well above the rule's,
   stated as provisional, is safer than a tight one.
5. **Consider N = 3 too (for the lead to weigh).** N = 3 at 1.20 kg moves at the 2-duck speed (7.76 against 7.64) but
   turns at a third of the 2-duck rate; at 0.90 kg it would turn at 68% (interval 0.89 to 2.04 degrees per second, so loosely known). f1 is planned on the 1.20 kg box.
6. **Whatever the design, re-measure and fix the step limits that are short by the current rule** (N = 1 clearly;
   N = 4 and 5 within the range of 10 runs), or state that they are kept on purpose.

A middle option that was not measured: a mass between the two (for example a "missing one at most two thirds as fast"
rule). It would sit between the two rows of every table here.

## What was not checked

- No learned policy was run on either design at N = 4 or 5, and none was trained.
- Only the check sets were run. The Design 2 runs reuse the Design 1 starts; no Design 2 set was built.
- One scripted controller, weak at every team size, with its primary sign (`cart`) shown to be the wrong one over a
  whole push. Its low success rates limit what the held-still counts can show.
- Turn rates come from 10 starts per cell and open-loop speeds from 10 runs per cell.
- The scripted runs of sections 2 and 3 build the simulator at the run's mass (by reading the code); the built mass is
  not recorded per episode there, and those result files do not record the code commit.
- No clip of any of these runs was watched.
- The first pod's processor (AMD EPYC 9575F, from its setup log, which is in the git-ignored `runs/cloud/`) differs
  from z1's pod and from the second pod used for the turn-rate re-measurement (both AMD EPYC 4564P), all of type
  `cpu5c`. The only comparison made: the Design 1 and N = 2 turn rates were identical on the two processors.
- Whether the mass-setting mismatch affected any earlier Stage 1 result was not tested.
