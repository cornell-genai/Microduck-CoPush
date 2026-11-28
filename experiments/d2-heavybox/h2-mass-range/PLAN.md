# h2 plan: randomize the box mass, with a push step limit that scales with the mass

*Written 2026-11-28, before launching. Config: [../h2-mass-range.yaml](../h2-mass-range.yaml). Run script: `scripts/rl/run_h2_mass_range.py`. Speed measurements: [speeds.py](speeds.py), [results/speeds_perturbed.json](results/speeds_perturbed.json). Background: [h1 summary](../h1-heavy-finetune/SUMMARY.md).*

One step is one controller action, 0.2 s. All limits are set and stored in steps; seconds are only for reading.

## Why

h1 learned to push one box, 0.60 kg. A real box will not weigh exactly that. h2 draws the box mass fresh every episode so the ducks have to adjust how hard they push and steer to the box in front of them, while every mass in the range still needs both ducks.

## What was measured

Open-loop pushes (both pushing ducks get a constant full-speed forward command, no steering), the same harness as h0, but 20 runs per mass with small duck start noise (L1) and 200 steps each. The first attempt used one run per mass and was not usable: a single run is chaotic (two-duck speed was not even decreasing with mass), and with start noise off every seed gives the same run.

| mass (kg) | two ducks, m/step (mean over 130 steps, ± standard error) | one duck, m/step (the faster duck, first 50 steps) | two / one |
|---|---|---|---|
| 0.45 | 0.0115 ± 0.0008 | 0.0047 ± 0.0002 | 2.46 |
| 0.50 | 0.0103 ± 0.0006 | 0.0043 ± 0.0002 | 2.41 |
| 0.55 | 0.0097 ± 0.0006 | 0.0039 ± 0.0001 | 2.50 |
| 0.60 | 0.0083 ± 0.0007 | 0.0031 ± 0.0003 | 2.71 |
| 0.65 | 0.0068 ± 0.0006 | 0.0027 ± 0.0001 | 2.56 |
| 0.70 | 0.0060 ± 0.0005 | 0.0022 ± 0.0002 | 2.69 |
| 0.75 | 0.0054 ± 0.0005 | 0.0018 ± 0.0002 | 3.05 |
| 0.80 | 0.0042 ± 0.0005 | 0.0014 ± 0.0000 | 2.89 |
| 0.85 (extra) | 0.0043 ± 0.0005 | 0.0011 ± 0.0001 | 3.84 |
| 0.90 (extra) | 0.0038 ± 0.0004 | 0.0009 ± 0.0001 | 4.31 |

- **Which one-duck speed.** An unsteered single duck soon turns the box and stalls, so its average over 130 steps is much lower (about 0.002 m/step at every mass). That is not what a trained duck does: in h1, single ducks that succeeded at 0.60 kg moved the box at about 0.004 m/step. So the one-duck speed used here is the first 50 steps, before the stall. It is the cautious choice for the "one duck must not manage alone" rule.
- **The warning was right.** One duck on the 0.50 kg box (0.0043 m/step, 0.021 m/s) is not far below two ducks on the 0.75 kg box (0.0054 m/step, 0.027 m/s), and above two ducks at 0.80 kg. No single step limit can stop a solo push at the light end and still let two ducks finish at the heavy end.
- The two-duck spread between runs is large (at 0.60 kg the box has moved 1.08 ± 0.41 m after 130 steps (correction 2026-11-28: an earlier version of this line gave the 100-step figure, 0.83 ± 0.31 m)), so these are averages, not guarantees.

## The two rules, and the distances they use

The check and test sets keep h1's filter (the box must travel more than 0.507 m to enter the target). On those sets the distance from the box start to the target CENTRE is 0.64 m at the 10th percentile and 0.80 m at the 90th (0.6425 and 0.797).

1. Two ducks, at every mass in the range, cover the 90th-percentile centre distance with at least 30% margin within the push step limit: at least 1.04 m.
2. One duck, at every mass in the range, covers at most 70% of the 10th-percentile centre distance within the same limit: at most 0.45 m.

Both hold at one mass only if two ducks are at least 2.30 times as fast as one duck there (1.3 x 0.797 / (0.7 x 0.6425)).

## Design chosen: B, the push step limit scales with the mass

- **Design A (one fixed limit) cannot cover a 0.15 kg range.** With a fixed limit the slowest two-duck speed (heaviest box) must be 2.30 times the fastest one-duck speed (lightest box). For 0.50 to 0.70 kg that ratio is 0.0060 / 0.0043 = 1.40: a limit long enough for two ducks at 0.70 kg (173 steps) lets one duck move the 0.50 kg box 0.74 m. The widest range a fixed limit allows is 0.10 kg (0.75 to 0.85 kg, ratio 2.39), and there the two-duck average did not reach 1.04 m within the 200 steps measured. The rule was to prefer A only if it allowed at least 0.15 kg.
- **Design B meets both rules at every mass from 0.50 to 0.70 kg**, the range asked for:

| mass (kg) | push step limit | two ducks' reach (margin over the 90th-percentile centre distance) | one duck's reach (share of the 10th-percentile centre distance) | time penalty per step |
|---|---|---|---|---|
| 0.50 | 101 (20.2 s) | 1.04 m (+31%) | 0.43 m (67%) | 0.02970 |
| 0.55 | 109 (21.8 s) | 1.05 m (+32%) | 0.42 m (66%) | 0.02752 |
| 0.60 | 126 (25.2 s) | 1.05 m (+31%) | 0.39 m (60%) | 0.02381 |
| 0.65 | 156 (31.2 s) | 1.07 m (+34%) | 0.42 m (65%) | 0.01923 |
| 0.70 | 173 (34.6 s) | 1.04 m (+31%) | 0.39 m (60%) | 0.01734 |

- **The limit.** Each point is the measured step at which the average two-duck push reaches 1.04 m, rounded up. Between the points the limit is interpolated linearly and rounded up to a whole step. It is computed from the episode's mass at reset and stored with the episode.
- **Why not wider.** Below 0.50 kg: at 0.45 kg the rules hold only by a hair (one duck's reach 0.44 m against the 0.45 m line, inside the measurement error), and in h0 a single duck still succeeded often at 0.45 kg. Above 0.70 kg: at 0.75 kg the two-duck average reaches 1.02 m only at step 196 of the 200 measured and never reaches 1.04 m, and at 0.80 kg and above it reaches neither, so rule 1 cannot be shown.
- **How tight this is.** Rule 2 is met with one duck at 60 to 67% of the 10th-percentile distance, against a 70% line, and the speeds carry about 5% error. It is met, not comfortably met. The solo tests in the decision rule are the real check.
- **Time penalty.** 3 / limit per step, so a full-length episode costs 3 at every mass.
- **Does the policy see the limit?** No. The observation (box and duck positions, headings, speeds, contact flags) contains neither the mass nor the steps taken or left. That should not change what the best action is, since the goal at every mass is to reach the target as fast as possible, but it means the value estimate cannot know when an episode will be cut off. The same was already true with the fixed limit. The policy can only sense the mass indirectly, from how the box responds.
- **0.60 kg in this design has a 126-step limit**, 4 steps under the official fixed task's 130. The fixed 0.60 kg comparison below uses the official 130.

## What changes from h1 (one change: the mass is drawn per episode, with the limit and time penalty that go with it)

| setting | h1 | h2 |
|---|---|---|
| box mass | 0.60 kg, fixed | uniform 0.50 to 0.70 kg, drawn every episode |
| push step limit | 130 | 101 to 173, from the mass |
| time penalty per step | 3 / 130 | 3 / that episode's limit |
| warm start | L2-s2 | h1's best pick (seed 2, `runs/d2-heavybox-h1/s2/best.zip`) |

Unchanged: L2 duck start noise, stage 1 box range, stand-still action, PPO (proximal policy optimization) settings, 2M duck steps, the other reward terms. The rendezvous phase keeps its own 50-step limit. The defaults do not change: the new settings (`env.max_steps_by_mass`, `reward.time_penalty_total`) are off unless a config turns them on.

## Sets (new files; each start records its box mass and push step limit)

- **Check set** `experiments/test_sets/stage1_massrange_checks.json`: the 200 starts of the heavy check set, each with a mass spread evenly over 0.50 to 0.70 kg. Used to pick checkpoints and for the decision rule.
- **Test sets** `stage1_massrange_clean_200.json` and `stage1_massrange_L2_200.json`: the starts of the 200-start heavy clean and L2 test sets, with the same masses in both.
- No start needs removing: every start needs more than 0.507 m to enter the target, and one duck's reach at the lightest mass within its limit is 0.43 m.
- The noisy and L1 sets are not repeated for h2; clean and L2 are the two ends.
- Training starts are not filtered, as in h1.

## Training

- 3 seeds (PPO seeds 1, 2, 3), all warm-started from h1's best pick. 2M duck steps each.
- A checkpoint every 200k steps, every one kept and evaluated on the check set.
- **Early stop:** a seed with 0 task successes on the check set at 400k steps stops there and is reported.
- **Pick, per seed:** the checkpoint with the most cooperative successes on the check set (contact impulse, 25%); ties go to more task successes, then the earlier checkpoint. h1 saved two near-identical checkpoints at 400k and at 2M; only one of each pair counts here.

## Decision rule (written before the run)

Cooperative success = the box ends in the target and each duck did at least 25% of the pushing (contact impulse). A solo test forces one duck to stand still for the whole episode. Mass thirds: light 0.50 to 0.567 kg, middle 0.567 to 0.633 kg, heavy 0.633 to 0.70 kg.

**h2 works if, on the check set, both hold:**
1. **Cooperative success across the mass range is measurably above h1** evaluated on the same randomized-mass starts with the same limits. Paired on the same 200 starts, the three h2 picks averaged per start minus h1's best pick: the 95% interval excludes 0 and every seed is on the same side.
2. **Both solo tests stay under 10% task success in every mass third**, for every seed's pick. A third has about 67 starts, so 10% is 6 or 7 successes and the interval on each third is wide; the count and interval are reported for each.

Also reported, not part of the rule: h2 against h1 on the fixed 0.60 kg test sets with the 130-step limit, to see whether training on the range costs anything on the official task.

If rule 1 fails, h1 already handles the range as well as h2 and mass randomization buys nothing measurable. If rule 2 fails in the light third, the light end of the range is too easy for one duck and the range should be narrowed from below.

## Evaluation after training (test sets)

h1's best pick and each h2 pick, on the clean and L2 mass-range test sets, overall and by mass third:
- task success, cooperative success by both measures, solo tests (A idle, B idle), the share of the pushing by the duck doing less (0 to 10, 10 to 25, 25 to 40, 40 to 50%), falls, tip-overs, timeouts, steps to success (mean, max, and as a share of the episode's limit); 95% intervals;
- paired comparisons against h1, seeds averaged per start, same "measurable" rule;
- the fixed 0.60 kg check above (clean and L2, 130 steps);
- full pipeline: the r6 rendezvous policy, then the best h2 pick, on `rendezvous_large.json` with a mass drawn per start, against r6 then h1;
- 4 clips: a cooperative success in the light third, one in the heavy third, a failure, a solo test.

## Known limits

- The speeds are open-loop averages over 20 runs with a large spread; a steering policy differs. h1's own two-duck successes moved the box at about the open-loop average, and its single ducks slightly faster than the one-duck figure, which is why the cautious one-duck speed was used.
- The limits between the five measured masses are interpolated.
- All three seeds start from one policy (h1 seed 2) and differ only in the PPO seed.
- Heavier episodes are longer, so with a fixed number of training steps the heavy end gets fewer episodes than the light end.
- The rendezvous policy was trained with the light box and is not retrained.
