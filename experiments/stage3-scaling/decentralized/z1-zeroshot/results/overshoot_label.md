# Is the z1 "overshoot" label right? No: it counts a turn the start needs

*Written 2027-01-01 from z1's push logs (n1 seed 1 replayed on big-turn starts; logs made on the z1 cloud pod, see
[pod_versions.txt](pod_versions.txt)). Read-only: nothing was simulated. One policy seed, so preliminary. Not yet
reported to the project lead, so the z1 README and SUMMARY are unchanged and still use the old label. The definitions
below were committed (49edb31) before any episode was counted with them.*

## Verdict

**The old label is wrong as a measure of "the policy turned the box too far".** It fires when the box's heading goes
15 degrees past the target's heading, and on these starts the box has to do that: the target sits ahead and to the
right, so pointing the pushing face at the target centre needs the box a median 29.6 degrees past the target's
heading. At N = 2 the label fires in 56 of 60 replays, and at that step the pushing face is still short of the target
centre by more than 15 degrees in 56 of 56 (median 41 short), with the box a median 0.52 m away and none of it in the
target. It fires in all 8 task successes, 19 to 62 steps before the box is in the target.

**Measured against the target centre, the box is turned too far in 6 of 60 replays at most** (2 of 60 while it is
still more than 0.27 m away, 0 of 60 by the lenient bound), all task failures. The common case is the opposite: in 32
of 60 the face never comes within 15 degrees of the target centre.

**One part of the old story is real, and it is a different failure:** 31 of the 52 failures END with the heading more
than 15 degrees past the target's heading, 10 of them with the box at least 80% inside the target. The box is turned
past, as the approach needs, and is not turned back in time. The old label does not pick these out (it fires in 48
of 52 failures and 8 of 8 successes).

## 1. The geometry, with no policy

Target centre (0.95, -0.3), heading 90 degrees. The box starts near (0.35, 0.0), so the target centre lies about 0.7 m
away, ahead and to the right. Two angles (both in the push log, + = counter-clockwise):

- **heading error**: the box's heading minus the target's heading. Task success needs it within 15 degrees at the end.
- **aim error**: the rotation that would point the pushing face at the target centre (minus the turn needed).

They differ by the direction of the target centre seen from the box: heading error = direction to the target centre
minus aim error. So "the face points at the target centre" (aim error 0) means "heading error = direction to the
target centre", which is not 0 unless the target is dead ahead.

For the 30 box poses replayed at N = 2 (the same 30 in the clean and the L2 set), from the set files alone:

| what | median (25th to 75th percentile; range) | more than 15 degrees past the target's heading |
|---|---|---|
| box start angle (heading error at the start) | +30.8 (24.3 to 38.0; 5.8 to 44.2) | |
| turn needed, clockwise | 58.0 (53.5 to 64.4; 45.4 to 78.7) | |
| heading error that points the face at the target centre from the start | -29.6 (-33.7 to -24.5; -42.2 to -14.6) | 29 of 30 poses |
| the same along a straight line to the target centre | unchanged: the direction does not change on a straight line | 29 of 30 poses |
| heading error at the start of one smooth arc that arrives square (twice the direction) | -59.2 (-67.3 to -49.0; -84.3 to -29.2) | 30 of 30 |
| least heading error that points at ANY end point the 80% rule accepts for a square box | -19.4 (-22.9 to -14.2; -30.2 to -4.1) | 21 of 30 poses |

So crossing 15 degrees past the target's heading is required on 29 of 30 poses to aim at the target centre (58 of
60 replays), and on 21 of 30 even to aim at the most favourable corner of what the 80% rule accepts. The last row
assumes the box travels the way its face points. In the logs it does so only roughly: over 1 s windows at N = 2 the
direction of travel is a median 10.8 degrees off the face direction (90th percentile 21.7), with no steady sideways
drift (signed median +1.1). So "required" is exact for aiming at the centre and approximate for the last row.

The 30 poses replayed at N = 3, 4 and 5 are not quite the same 30 (each N's set drops different starts), but their
aim numbers are the same: median -29.6, range -42.2 to -14.6, 29 of 30 more than 15 degrees past. The "any accepted end
point" number shrinks because the old-design targets are longer (15, 11 and 2 of 30 poses at N = 3, 4, 5).

## 2. What the logged episodes show (N = 2, 60 replays: 8 task successes, 48 timeouts, 4 falls)

"Past" below always means further along the clockwise turn these starts need; negative means not there yet.

**At the old label's step** (56 episodes): time 10.2 s (8.6 to 11.2; range 4.8 to 19.6); distance to the target centre
0.52 m (0.46 to 0.59; range 0.26 to 0.73); some of the box inside the target in 0 of 56; the face relative to the
target centre -41.3 degrees (-45.3 to -35.2; range -64.0 to -18.3), that is short by more than 15 degrees in 56 of
56, within 15 in 0, past in 0. The box is in the middle of a turn it has not finished.

**The aim over the approach** (up to the step the box centre is first within 0.10 m of the target centre):

| aim category | replays | task successes | closest the face got to the target centre, or furthest past (deg) | most the heading went past the target's heading (deg) | heading past at the end (deg) |
|---|---|---|---|---|---|
| short: never within 15 degrees of the target centre | 32 | 2 | -32.6 (-41.1 to -28.4; range -65.4 to -19.2) | 39.5 (28.6 to 52.3; range -33.7 to 66.9) | 12.4 (8.2 to 22.3) |
| reached: within 15, never more than 15 past | 22 | 6 | -2.2 (-12.1 to 1.5; range -14.7 to 13.0) | 61.3 (50.3 to 67.0; range 21.6 to 78.8) | 18.5 (12.1 to 23.5) |
| overshoot: more than 15 past | 6 | 0 | +21.6 (17.6 to 25.5; range 16.3 to 38.4) | 65.5 (54.3 to 73.6; range 50.0 to 79.8) | 31.6 (23.2 to 42.8) |

The face does not oscillate about the target centre: it crosses that direction 0 times in the median episode (at most
4). In the short group the box does turn well past the target's heading (a median 39.5 degrees) and the face still
never gets near the target centre, because the box has travelled on while turning and the target centre now lies
further round.

**The 6 aim overshoots** (clean 72 and 122; L2 9, 69, 116 and 117; all timeouts, none ever 80% inside): they come late,
at 17.6 s (range 15.2 to 23.4), 0.23 m from the target centre (range 0.14 to 0.43), with the heading already 64
degrees past the target's heading (range 46 to 79), and 21 to 51 steps after the old label fired. Only L2 9 and L2 69
show it while still more than 0.27 m away. By the reading fixed beforehand the other 4 are near misses in the last 27
cm; I would not lean on that for L2 117, whose face got 38 degrees past. None is past the lenient arc bound. No pose
has an aim overshoot in both sets.

**Successes against failures:**

| group | replays | direction to the target centre at the start, past the target's heading (deg) | most the heading went past (deg) | at time (s) | turned back by the end (deg) | heading past at the end (deg) | turn-back rate over the last 2 s (deg per s) |
|---|---|---|---|---|---|---|---|
| task success | 8 | 27.6 (23.4 to 29.6) | 40.3 (32.2 to 45.6; range 21.6 to 62.0) | 13.4 (12.8 to 14.8) | 28.2 (23.6 to 39.3) | 7.6 (6.9 to 9.2; range 5.8 to 13.1) | 6.3 (4.1 to 7.6) |
| task failure | 52 | 31.2 (24.2 to 34.5) | 52.1 (37.1 to 63.2; range -33.7 to 79.8) | 16.5 (13.9 to 18.2) | 32.0 (19.1 to 39.4) | 18.8 (11.5 to 26.7; range -33.8 to 58.1) | 1.2 (0.0 to 2.5) |

Every success goes well past the target's heading (21.6 to 62.0 degrees) and comes back: 7 of the 8 have the heading
still more than 15 degrees past at the step 80% of the box is first inside, and square up after that. That is the
shape the geometry asks for: turn past the target's heading to aim at the target, turn back on arrival.

**How episodes end:**

| at the last step | task successes | task failures |
|---|---|---|
| at least 80% inside, heading within 15 | 8 | 0 |
| at least 80% inside, heading more than 15 past | 0 | 10 |
| not 80% inside, heading more than 15 past | 0 | 21 |
| not 80% inside, heading within 15 | 0 | 20 |
| not 80% inside, heading more than 15 short | 0 | 1 |

28 of the 60 get 80% of the box inside at some step (8 successes, 20 failures), and 27 of those 28 arrive with the
heading more than 15 degrees past. Of the 20 failures that got in, 10 end still in the target with the heading past
(end heading 24.0 past, 17.3 to 55.3) and 10 end no longer 80% inside. The 10 that end in the target with the heading
past are 3 short, 7 reached and 0 overshoot by the aim category: they were not pointed past the target centre on the
way in.

![Six N = 2 replays](../figures/overshoot_label_n2_replays.png)

*Box heading against the target's heading (blue) and pushing face against the target centre (orange) over time, for
six N = 2 big-turn replays of n1 seed 1 (`runs/stage2-nopartner-n1/s1/best.zip`) on the clean set
(`experiments/test_sets/stage3_n2_clean_200.json`). Top row: the first 3 task successes by start id (4, 40, 132).
Bottom row: the first 3 task failures (3, 5, 8, all timeouts). The rule for choosing them was fixed before counting.
Positive = past, negative = short; the grey band is within 15 degrees. The dashed line is the step at which the old
label fires (7.0, 8.8, 12.6, 19.6, 9.6 and 9.6 s): the face is then 29.5, 35.3, 34.2, 64.0, 38.7 and 39.3 degrees
short of the target centre. The orange line stops, with a dot, when the box centre is within 0.10 m of the target
centre; where it leaves the bottom of a panel the target centre is more than 90 degrees round from the face. The blue
dot is the step 80% of the box is first inside. Made by `scripts/viz/overshoot_label.py`.*

## 3. What the logs show, and what is a guess

The logs show:

- The old label fires during a turn that is not finished: face short of the target centre in 56 of 56.
- It does not separate outcomes: 8 of 8 successes, 48 of 52 failures. The 4 episodes where it does not fire are all
  failures in which the box barely turned (most heading past -33.7 to +11.8 degrees; 2 falls, 2 timeouts).
- The face is more than 15 degrees past the target centre at some step of the approach in 6 of 60 (10%, 95% interval
  5 to 20); in 2 of 60 (3%, 1 to 11) while more than 0.27 m away; past the arc bound in 0 of 60 (0 to 6).
- 10 of 60 (17%, 9 to 28) end at least 80% inside with the heading more than 15 degrees past. 31 of 52 failures end
  with the heading more than 15 past, wherever the box is.
- Failures go further past the target's heading than successes (median 52 against 40 degrees), reach that point later
  (16.5 against 13.4 s) and are turning back more slowly at the end (1.2 against 6.3 degrees per second).

Guesses, not shown by these logs:

- Why the failures end with the heading past. It fits "the box is turned late or slowly, travels on meanwhile, so the
  target centre ends up further round, the box has to go further past and has more to undo than the time allows". It
  also fits "the policy is poor at the turn back". The logs do not separate the two.
- Whether turning less far would help. Successes turn less far past, but they also start with less turn needed (50.6
  against 59.4 degrees), so the comparison is not like for like.

The intervals treat the 60 replays as independent. They are 30 box poses, each in the clean and the L2 set.

## 4. The definitions, as fixed before counting

Code: `copush/overshoot.py`; tests: `tests/test_overshoot.py`. This section is the text committed in 49edb31, before
any count.

### What was known when the definitions were fixed

- The old label and its count (56 of 60 replays at N = 2) and the lag check
  ([overshoot_lag.md](overshoot_lag.md): at the old label's step the face still points a median 41 degrees short of the
  target centre).
- The first and last record of one logged episode (N = 2, clean, start 3), read while learning the fields.
- Sign checks on every log file (no outcomes): the heading error is the box's yaw minus the target's yaw; a positive
  rate is counter-clockwise; the aim error of a record is computed from the box pose at the end of the previous record.
- The start geometry from the set files (no policy): on the 30 replayed N = 2 poses the heading error at which the
  pushing face points at the target centre is a median -29.6 degrees (range -42.2 to -14.6), and it is below -15 degrees
  on 29 of the 30.

No count of the new measures, and no look at the aim error over time, came before that commit.

### Definitions

"Past" means further along the turn the start needed (clockwise on every big-turn start). Both angles are unwrapped
first: the log folds them to (-90, 90], and a fold is not a turn. Tolerance 15 degrees everywhere, the same as task
success and the old label.

1. **Old label** (`overshoot_step`, unchanged): the heading error was within 15 degrees and is later below -15.
2. **Aim overshoot** (`aim_overshoot_step`), the main measure: on the approach, the pushing face points more than 15
   degrees past the target centre. The approach is the episode up to the step where the box centre first comes within
   0.10 m of the target centre (half the target's short side: closer than that the centre is inside the target and the
   direction to the target centre swings with every centimetre).
3. **Aim overshoot, far** (same function, approach ending at 0.27 m): 15 degrees at 0.27 m is a 7 cm sideways miss,
   the smallest the 80% rule does not forgive for a square box. Always reported next to measure 2.
4. **Arc overshoot** (`arc_overshoot_step`), the lenient bound: a box that arrives square on one smooth arc points
   past the target centre by as much as the bearing (its heading error is twice the bearing). An arc overshoot is the
   face more than 15 degrees past even that.
5. **Heading past in the target** (`end_state`): the episode ends with at least 80% of the box inside the target and
   the heading more than 15 degrees past the target's heading. Also at the entry (the first step with 80% inside).

Each episode also gets an aim category: **short** (the face never came within 15 degrees of the target centre on the
approach), **reached** (it did, and was never more than 15 past) or **overshoot**.

### How the measures are read (fixed beforehand)

- "Does the policy turn the box too far?" is answered by the aim overshoot (2), with (3) and (4) as the less strict
  readings. No aim overshoot at 0.10 m means it was not turned too far by any of them.
- An aim overshoot that shows at 0.10 m but not at 0.27 m happened in the last 27 cm: a near miss in position.
- "Does turning too far cost the task?" is answered by the heading past in the target at the end (5).
- The old label is judged wrong on an episode where it fires and the aim category is short or reached.

By the last rule the old label is wrong on 50 of the 56 episodes where it fires (28 short, 22 reached). On the other 6
an aim overshoot does happen, 21 to 51 steps later.

### Figure rule (fixed beforehand)

Six N = 2 replays: from the clean set the first 3 task successes and the first 3 task failures by start id; if the
clean set has fewer than 3 of a kind, the rest come from the L2 set by start id.

### Added after the first count

Nothing in the measures or thresholds. Descriptive columns were added to the recount script afterwards (how far the
box turned back, the turn-back rate over the last 2 s, the tables per aim category, where the box is at an aim
overshoot, the 1 s slip check); every count was checked to be identical before and after.

## 5. The recount

Full tables: [overshoot_recount.md](overshoot_recount.md); every number and one row per episode:
[overshoot_recount.json](overshoot_recount.json). Made by `scripts/rl/overshoot_recount.py`. The old-label rows of the
stand-still table are identical to z1's own `results.json` at every N (checked).

### N = 2 (60 replays of 30 box poses)

| set | outcome | replays | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | enters the target, heading past | aim short / reached / overshoot |
|---|---|---|---|---|---|---|---|---|---|
| clean | success | 3 | 3 | 0 | 0 | 0 | 0 | 3 | 1 / 2 / 0 |
| clean | failure | 27 | 26 | 2 | 0 | 0 | 5 | 12 | 15 / 10 / 2 |
| L2 | success | 5 | 5 | 0 | 0 | 0 | 0 | 4 | 1 / 4 / 0 |
| L2 | failure | 25 | 22 | 4 | 2 | 0 | 5 | 8 | 15 / 6 / 4 |
| both | success | 8 | 8 | 0 | 0 | 0 | 0 | 7 | 2 / 6 / 0 |
| both | failure | 52 | 48 | 6 | 2 | 0 | 10 | 20 | 30 / 16 / 6 |
| **both** | **all** | **60** | **56** | **6** | **2** | **0** | **10** | **27** | **32 / 22 / 6** |

The old label against the aim category: where it fires, 28 short, 22 reached, 6 overshoot; where it does not, 4 short.

### N = 3, 4, 5 (old box design: these boxes are being replaced) and N = 1

| N | replays | task successes | old label | aim overshoot (0.10 m) | aim overshoot (0.27 m) | arc overshoot | ends in the target, heading past | aim short / reached / overshoot | closest the face got to the target centre (deg) | heading past at the end (deg) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | no push log: z1 replayed N = 2 to 5 only | | | | | | | | | |
| 3 | 60 | 0 | 2 | 0 | 0 | 0 | 0 | 60 / 0 / 0 | -53.4 (-60.2 to -48.5) | -3.5 (-8.2 to 1.9) |
| 4 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 | -56.9 (-64.5 to -52.8) | -17.0 (-23.3 to -10.5) |
| 5 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 60 / 0 / 0 | -57.1 (-65.1 to -52.9) | -27.2 (-33.9 to -17.0) |

Per set the N = 3 to 5 rows split evenly (30 clean and 30 L2, all failures); the 2 old-label episodes at N = 3 are one
in each set. At N = 3 to 5 neither label finds an overshoot, and the new category says why: in all 180 replays the
face never came within 15 degrees of the target centre, and at N = 4 and 5 the box mostly did not even reach the
target's heading. "No overshoot" there means the box was not turned, not that the turn was well judged.

### Stand-still use (ducks with forward command under 0.02 and no turn command), N = 2

Positions are outer end of the turn first, as in the z1 tables.

| group | episodes (task successes) | steps | steps with any duck standing still | by position: outer, inner | episodes with any |
|---|---|---|---|---|---|
| old label fires, whole episode | 56 (8) | 6,963 | 1,849 (26.6%) | 1,337 (19.2%), 800 (11.5%) | 51 |
| old label fires, from its step on | 56 (8) | 4,172 | 1,668 (40.0%) | 1,337 (32.0%), 619 (14.8%) | 51 |
| old label does not fire, whole episode | 4 (0) | 380 | 260 (68.4%) | 130 (34.2%), 260 (68.4%) | 2 |
| aim overshoot, whole episode | 6 (0) | 780 | 411 (52.7%) | 161 (20.6%), 250 (32.1%) | 6 |
| aim overshoot, from its step on | 6 (0) | 235 | 225 (95.7%) | 160 (68.1%), 65 (27.7%) | 6 |
| no aim overshoot, whole episode | 54 (8) | 6,563 | 1,698 (25.9%) | 1,306 (19.9%), 810 (12.3%) | 47 |
| aim short, whole episode | 32 (2) | 3,880 | 1,294 (33.4%) | 1,002 (25.8%), 710 (18.3%) | 28 |
| aim reached, whole episode | 22 (6) | 2,683 | 404 (15.1%) | 304 (11.3%), 100 (3.7%) | 19 |

After a real aim overshoot some duck is standing still in 225 of 235 steps. That is 6 episodes, and the overshoots
come late (a median 17.6 s into a 26 s episode), when ducks stand still a lot in failures of every kind, so this does
not show that standing still is a reaction to the overshoot. N = 3 to 5 have no aim overshoot; their stand-still rows
are in the full table.

## 6. What this would change in the z1 write-up (for the lead; nothing edited)

- SUMMARY point 4 and the section "Stand-still use when the box overshoots", and the README figure caption
  ("Only N = 2 has overshoots to speak of (56 of 60)"): the 56 are episodes in which the box turned 15 degrees past
  the target's heading, which the start needs, not episodes in which it was turned too far.
- The SUMMARY's guess that the outer duck standing still after the overshoot "looks like braking" loses its basis: the
  old label's step is the middle of the turn (median 10.2 s), so "after it" mostly means "later in the episode".
- z1's ending "timeout, angle off" uses the size of the final heading error only (`final_yaw_deg` is unsigned). In
  these replays a final heading off by more than 15 degrees means opposite things: at N = 2 it is past in 31 failures
  and short in 1; at N = 4 and 5 it is short in every case (38 and 50 of 60), the box never having reached the target's
  heading.
- A measure to use from here on: the aim category plus "ends in the target with the heading past".

## 7. Not checked

- N = 1: there is no push log for it (z1 replayed N = 2 to 5 only).
- One policy seed (n1 seed 1), 30 box poses (the first 30 big-turn starts by id of 61), each in two sets. No other
  seed, no other policy, no new simulation.
- No clips were watched. The figure is six heading and aim traces, not video; a clip of clean start 4 exists
  (`gifs/n2_big_turn_success_start004.gif`) and was not opened. The project standard is to watch clips before trusting
  a new metric.
- The thresholds (15 degrees, 0.10 m, 0.27 m, 80%) were fixed beforehand and not varied.
- The arc bound is a simple model (one smooth arc, no slip). The "any accepted end point" geometry is for a square box
  and assumes no slip; the 1 s slip at N = 2 is a median 10.8 degrees.
- The torque and drive numbers of [overshoot_lag.md](overshoot_lag.md) were not re-derived. Its counts (56 of 60, 48
  failures and 8 successes, the 4 others) and its aim at the old label's step (-41.3, -45.3 to -35.2) were, and match.
- The unwrapping assumes an angle changes by less than 90 degrees in one step. The largest aim change in one step
  while more than 0.10 m away is 11.0 degrees (N = 2); this was checked, the heading error was not checked separately
  (its per-step change is the turning rate times 0.2 s, far below 90 degrees).
- Only `tests/test_overshoot.py`, `tests/test_pushlog.py` and `tests/test_angles.py` were run, not the whole test suite.

## 8. How to reproduce

    /usr/bin/python3 scripts/rl/overshoot_recount.py --label "old box design" > runs/overshoot_recount.log 2>&1
    MEMGUARD=off scripts/rl.sh scripts/viz/overshoot_label.py > runs/viz_overshoot_label.log 2>&1
    MEMGUARD=off scripts/rl.sh -m pytest tests/test_overshoot.py -p no:cacheprovider -q > runs/test_overshoot.log 2>&1

For another push-log folder with the same file naming (`n<N>__clean__all.json`, `n<N>__L2__all.json`):

    /usr/bin/python3 scripts/rl/overshoot_recount.py --pushlog-dir <folder> --ns 3 4 5 --label "new box design" --out <folder for results>/overshoot_recount.json
