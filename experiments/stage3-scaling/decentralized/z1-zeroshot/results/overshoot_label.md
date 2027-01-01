# Is the z1 "overshoot" label right? Definitions, fixed before counting

*Started 2027-01-01. This first version holds only the definitions and the rules for reading them. It was committed
before any episode was counted with the new measures; the verdict, the counts and the figure are added in later commits.
Not yet reported to the project lead, so nothing here is in the z1 README or SUMMARY.*

## What was known when the definitions were fixed

- The old label and its count (56 of 60 replays at N = 2) and the lag check
  ([overshoot_lag.md](overshoot_lag.md): at the old label's step the face still points a median 41 degrees short of the
  target centre).
- The first and last record of one logged episode (N = 2, clean, start 3), read while learning the fields.
- Sign checks on every log file (no outcomes): the heading error is the box's yaw minus the target's yaw; a positive
  rate is counter-clockwise; the aim error of a record is computed from the box pose at the end of the previous record.
- The start geometry from the set files (no policy): on the 30 replayed N = 2 poses the heading error at which the
  pushing face points at the target centre is a median -29.6 degrees (range -42.2 to -14.6), and it is below -15 degrees
  on 29 of the 30.

No count of the new measures, and no look at the aim error over time, came before this commit.

## Definitions (code: `copush/overshoot.py`, tests: `tests/test_overshoot.py`)

Two angles, both in the push log, + = counter-clockwise:

- **Heading error** (`yaw_error_deg`): the box's heading minus the target's heading.
- **Aim error** (`aim_deg`): the rotation that would point the pushing face at the target centre (minus the turn
  needed).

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

## How the measures will be read (fixed beforehand)

- "Does the policy turn the box too far?" is answered by the aim overshoot (2), with (3) and (4) as the less strict
  readings. No aim overshoot at 0.10 m means it was not turned too far by any of them.
- An aim overshoot that shows at 0.10 m but not at 0.27 m happened in the last 27 cm: a near miss in position.
- "Does turning too far cost the task?" is answered by the heading past in the target at the end (5).
- The old label is judged wrong on an episode where it fires and the aim category is short or reached.

## Figure rule (fixed beforehand)

Six N = 2 replays: from the clean set the first 3 task successes and the first 3 task failures by start id; if the
clean set has fewer than 3 of a kind, the rest come from the L2 set by start id.
