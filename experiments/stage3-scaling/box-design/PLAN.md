# Box design plan: two ways to size the box at 4 and 5 ducks (a comparison, nothing is switched)

*Written 2026-12-31, before the run. Front page: [../README.md](../README.md). How the current design was measured:
[../SETUP.md](../SETUP.md).*

Terms as in [../scripted-baseline/PLAN.md](../scripted-baseline/PLAN.md). **Open-loop speed:** how fast the box moves
when every duck is simply commanded full speed ahead with no steering, in mm per 0.2 s control step.

## The two designs

- **Design 1 (current):** the lightest mass at which a team missing one duck moves the box at most half as fast as the
  full team. N = 4: 1.80 kg, 135-step limit. N = 5: 2.70 kg, 198-step limit. Mass per duck grows with the team: 0.30 kg
  at N = 2, 0.40 at N = 3, 0.45 at N = 4, 0.54 at N = 5.
- **Design 2 (constant load):** 0.30 kg of box per duck. N = 4: 1.20 kg. N = 5: 1.50 kg. Step limit from the measured
  N-duck open-loop speed with the rule used before: `ceil(1.3 x the 90th percentile entry distance / N-duck speed)`.

Box lengths, targets and start sets are the same in both. No Stage 3 config, set file or existing result file is
changed; the other mass and step limit are passed to the runs as overrides.

## What is measured, on RunPod pod type `cpu5c` (16 virtual CPUs, 32 GB)

1. **Open-loop speed** (`scripts/rl/box_design.py openloop`): for each N and each design mass, 10 runs of 10 s with all
   ducks, and 10 runs with each duck held still in turn. From these: the N-duck speed, the fastest team missing one
   duck, their ratio, and the step limit the formula gives. N = 2 and N = 3 are measured the same way (at 0.30 kg per
   duck N = 2 is the current box; N = 3 would be 0.90 kg) so the whole range can be read in one table.
2. **A check on earlier numbers.** The speeds recorded on 2026-12-30 did not reproduce on the Mac on 2026-12-31 (found
   while writing the script). The table shows the recorded speed next to the new one for every current mass.
3. **The scripted controller** of the scripted-baseline plan (`cart` variant) on the N = 4 and N = 5 check sets, 200
   starts, clean and L2 start noise, for each design: task and cooperative success, median progress, falls, box
   tip-overs, timeouts. The `toward` variant is run on the same batches and reported next to it.
4. **A team missing one duck,** for both designs: the scripted controller (`cart`, clean starts) with each duck held
   still in turn, counting the starts where the team still reaches task success within the step limit. If the full
   team's own success is near zero this count says little, so a second, geometric count is reported too: the number of
   the 200 clean test-set starts whose entry distance is within what the fastest team missing one duck covers in the
   step limit at its open-loop speed.

5. **How fast the box turns** (added 2026-12-31 at the project lead's request, before any scripted result at N = 4 or 5
   was seen; `scripts/rl/box_turn_rate.py`). A longer box is much harder to rotate: rotational inertia grows with mass
   times length squared, while the ducks' turning leverage grows much less. For both designs at N = 2 to 5: the
   scripted controller on the first 10 check-set starts by id that need a big turn (above +45 degrees), clean starts,
   10 s each, measuring the box's rotation toward the needed direction in degrees per second (`cart` variant for the
   headline, `toward` beside it). From that, the step limit each N would need if it were set from straight travel plus
   turning time with the same 30% margin: `ceil(1.3 x (p90 entry distance / N-duck speed + p90 turn needed / measured
   turn rate))`, with the 90th percentile of the size of the turn needed taken over the 200 clean test-set starts.
6. **Step limits from the new speeds.** For every N from 1 to 5, the step limit the existing rule gives with the speeds
   re-measured on the pod, next to the limit in the config. And the cause of the mismatch between the speeds recorded
   on 2026-12-30 and today's, as far as it can be found.

## What is written

`FINDINGS.md` in this folder: both designs side by side, the trade-off in plain words, and a recommendation with
reasons. There is no pass or fail here. The project lead decides whether the design changes; until then every Stage 3
number uses Design 1.
