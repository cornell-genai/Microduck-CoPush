# h3 summary: reward how much of the box is in the target, and count success only when 80% of it is

*Written 2026-12-07 from [results/results.md](results/results.md) (per episode: [results/episodes.json](results/episodes.json), [results/results.json](results/results.json)). Plan, written before the run: [PLAN.md](PLAN.md). Config: [../h3-overlap.yaml](../h3-overlap.yaml).*

**Verdict: h3 works.** All three parts of the decision rule hold on the check set, with h1 scored in h3's environment. On every test set h3 places the box deeper and wins measurably more episodes under the new rule. Under the old rule (box centre inside) it is level with or better than h1.

## Terms

- **Overlap:** the share of the box footprint (28 x 10 cm) inside the target zone (40 x 20 cm).
- **New rule:** success needs overlap of at least 80%, the box angle within 15 degrees and both ducks standing, held for 1 s.
- **Old rule:** the box centre inside the target (the rule every earlier stage used), held for 1 s at some point in the episode.
- **Cooperative success:** a success in which each duck did at least 25% of the pushing, measured by contact impulse.
- **Measurable:** paired on the same 200 starts with the seeds averaged per start, the 95% interval excludes 0 and every seed is on the same side.

All runs use the 0.60 kg box and a 130-step limit (one step is 0.2 s). There are 3 PPO (proximal policy optimization) seeds, each warm-started from h1 seed 2.

## Decision rule (check set, 200 starts; h1's 3 seeds averaged against h3's 3 picks averaged)

| part | result | passes |
|---|---|---|
| 1. Cooperative success, new rule, measurably above h1 | +15.8 points (+12.0 to +19.7); seeds +18.5, +9.0, +20.0 | yes |
| 2. Mean final overlap measurably higher | +17.9 overlap points (+14.8 to +21.0); seeds +15.3, +12.4, +25.9 | yes |
| 3. Cooperative success, old rule, not measurably worse | +6.7 points (+3.3 to +10.1); seeds +10.5, +2.5, +7.0 (measurably better) | yes |

Picks (most new-rule cooperative successes on the check set): seed 1 at step 2,002,944 (133/200, mean overlap 0.726), seed 2 at 1,401,408 (121/200, 0.706), seed 3 at 1,001,408 (127/200, 0.721). For comparison, h1's three seeds scored 96, 103 and 87 under the new rule (mean overlap 0.572, 0.581, 0.462).

## Test sets (200 starts each, cooperative success, 95% intervals)

| set | h1 s1 / s2 / s3, new rule | h3 s1 / s2 / s3, new rule | h3 minus h1 (3 vs 3), new rule | h3 minus h1, old rule | h3 minus h1, overlap points |
|---|---|---|---|---|---|
| clean | 51.0 / 55.0 / 52.5% | 74.5 / 67.5 / 63.0% | +15.5 (+11.5 to +19.5), measurable | +4.5 (+1.0 to +8.0), measurable | +18.8 (+15.3 to +22.3), measurable |
| L2 | 45.0 / 50.0 / 41.0% | 76.0 / 56.5 / 60.0% | +18.8 (+14.9 to +22.7), measurable | +7.5 (+4.0 to +11.0), no measurable difference (seed 2 at -1.5) | +20.6 (+17.2 to +24.0), measurable |
| noisy | 50.0 / 56.5 / 46.0% | 70.5 / 63.5 / 59.0% | +13.5 (+9.5 to +17.5), measurable | +3.5 (+0.3 to +6.7), measurable | +16.4 (+13.3 to +19.6), measurable |
| L1 | 44.5 / 55.0 / 45.5% | 72.0 / 56.0 / 62.5% | +15.2 (+11.3 to +19.0), measurable | +4.5 (+0.7 to +8.3), no measurable difference (seed 2 at -8.0) | +16.5 (+12.9 to +20.1), measurable |

Against **h1 seed 2 alone** (the official push policy), h3's three picks averaged:

| set | new rule, cooperative | old rule, cooperative | overlap points |
|---|---|---|---|
| check | +12.0 (+6.8 to +17.2), measurable | +3.7 (-1.4 to +8.7), no measurable difference | +13.6, measurable |
| clean | +13.3 (+7.8 to +18.8), measurable | +3.7 (-1.6 to +8.9), no measurable difference | +16.2, measurable |
| L2 | +14.2 (+8.7 to +19.6), measurable | +5.8 (+0.4 to +11.2), no measurable difference (seed 2 at -1.5) | +17.0, measurable |
| noisy | +7.8 (+2.3 to +13.4), measurable | +1.0 (-4.2 to +6.2), no measurable difference | +11.2, measurable |
| L1 | +8.5 (+3.2 to +13.8), measurable | -0.3 (-5.3 to +4.7), no measurable difference | +10.0, measurable |

**Old-rule numbers for the best single pick, h3 seed 1:** clean 80.5% (74.5 to 85.4), L2 81.5% (75.5 to 86.3), noisy 76.0% (69.6 to 81.4), L1 78.0% (71.8 to 83.2). h1 seed 2 scores 71.0% (64.4 to 76.8) clean on the same rule. This is one seed, so it is a pick, not a tested effect.

## Where the box ends (clean set)

| policy | mean final overlap | median | under 50% / 50 to 80% / over 80% |
|---|---|---|---|
| h1 seed 2 | 0.603 (0.545 to 0.661) | 0.85 | 81 / 7 / 112 |
| h3 seed 1 | 0.812 (0.767 to 0.857) | 0.97 | 30 / 13 / 157 |
| h3 seed 2 | 0.759 (0.710 to 0.807) | 0.95 | 44 / 14 / 142 |
| h3 seed 3 | 0.724 (0.675 to 0.773) | 0.91 | 52 / 20 / 128 |

For h3 seed 1, 22 of its 30 "under 50%" episodes end with overlap 0. For h1 seed 2 it is 29 of 81: most of its other under-50% episodes held the centre inside for 1 s at some point, and the box ended partly out. h3 also has fewer timeouts: h3 seed 1 had 42 timeouts against 86 for h1 seed 2.

## Cooperation, solo tests and failures

- **Push share.** Of h3's new-rule successes, 97 to 100% have the weaker duck doing 40 to 50% of the pushing on every set. Over the 2,400 h3 test episodes, 3 new-rule successes had the weaker duck under 10%, all h3 seed 2 on the L2 set. In one of them (start 9) duck A did all of the pushing.
- **Solo tests (one duck idle, the other runs the policy).** Check set and clean set: 0 new-rule successes for every h3 pick, either duck. Elsewhere: h3 seed 1 had 2/200 on L2 with duck B idle (1.0%, 0.3 to 3.6), and 1/200 on each of noisy (both ways) and L1. h3 seed 2 had 1/200 on L2. h1 seed 2 had 1/200 on L1. Each of those is 1 or 2 episodes in 200, so the heavy box still needs both ducks.
- **Solo tests under the old rule** (centre inside held 1 s at some point, counted from [results/episodes.json](results/episodes.json); results.md reports only the new rule). Over the check set and the four test sets, the worst cells are: h3 seed 1, 12/200 (6.0%, duck A idle, noisy); h3 seed 2, 5/200; h3 seed 3, 3/200; h1 seed 2, 11/200 (5.5%). All are under the 10% bar. h3 seed 1 is about as able to push alone as h1 seed 2, and the stricter 80% rule is what brings its solo count to near zero.
- **Falls** are slightly more frequent than h1's, with no paired test: 72 against 61 in 2,400 test episodes each, 0 to 13 per 200 by seed and set. Tip-overs are 0 or 1 per 200, and 1 box was lost in 2,400 h3 test episodes.
- **Steps to a new-rule success,** averaged over the four test sets, are 75.5 for h3 against 72.5 for h1.

## Full pipeline (r6 rendezvous, then the push; `rendezvous_large.json`, 200 starts)

| push policy | docked | cooperative, new rule | cooperative, old rule | mean final overlap |
|---|---|---|---|---|
| h1 seed 2 | 168/200 | 51.0% (44.1 to 57.8) | 64.0% (57.1 to 70.3) | 0.612 |
| h3 seed 1 | 168/200 | **65.0%** (58.2 to 71.3) | **75.0%** (68.6 to 80.5) | 0.744 |

h3 seed 1 minus h1 seed 2, paired: +14.0 (+7.3 to +20.7) new rule, +11.0 (+5.1 to +16.9) old rule. One push seed each, from the main run.

In the pipeline, h1 seed 2's centre-rule task success is 69.5%, the same as in the h1 report. Its centre-rule cooperative success (64.0%) is one episode below the 64.5% in that report. The likely reason is that push share is measured over the whole episode, which here runs on after the centre enters.

**All three push seeds** (added 2026-12-07 by `scripts/rl/h3_closeout.py`; full table in [results/closeout.md](results/closeout.md)):

| push policy | cooperative, new rule | cooperative, old rule | mean final overlap |
|---|---|---|---|
| h1 seeds 1 / 2 / 3 | 42.5 / 51.0 / 41.5% | 62.5 / 64.0 / 60.0% | 0.550 / 0.612 / 0.471 |
| h3 seeds 1 / 2 / 3 | 65.0 / 58.5 / 56.0% | 75.0 / 65.0 / 64.0% | 0.744 / 0.723 / 0.708 |

h3 minus h1, three seeds each averaged per start: **+14.8 (+10.7 to +19.0) new rule, measurable; +5.8 (+2.4 to +9.3) old rule, measurable**; overlap +18.0 points, measurable. Against h1 seed 2 alone: +8.8 (+3.4 to +14.2) new rule, measurable; +4.0 (-0.8 to +8.8) old rule, no measurable difference. Docking is 168/200 for every policy (the same rendezvous policy).

## Forgetting check: the light box (0.15 kg, 100 steps, centre rule, 200 clean starts)

| policy | task success | cooperative success |
|---|---|---|
| frozen L2-s2 (the light-box policy) | 97.5% (94.3 to 98.9) | 50.5% (43.6 to 57.4) |
| h1 seeds 1 / 2 / 3 | 43.5 / 56.5 / 24.5% | 40.0 / 43.0 / 17.5% |
| h3 seeds 1 / 2 / 3 | 46.0 / 50.5 / 37.5% | 46.0 / 47.0 / 33.5% |

**h3 forgot the light box, as h1 did.** Against frozen L2-s2, task success is -52.8 points (-58.9 to -46.8) and cooperative success -8.3 (-12.4 to -4.3), both measurable. Against h1, task success shows no measurable difference (+3.2, -1.0 to +7.3), and cooperative success is measurably higher (+8.7, +5.6 to +11.7). About half of the light-box policy's wins are one duck pushing alone: in 94 of its 195 wins, the weaker duck did under 10% of the pushing (97.5% task, 50.5% cooperative). h3 is a heavy-box policy; L2-s2 stays the light-box one. The frozen and h1 rows match the h1 run's own forgetting check of 2026-11-25 exactly (same machine).

## Clips

- [gifs/deep_placement_start001.gif](gifs/deep_placement_start001.gif): success in 77 steps, box fully inside, the ducks split the push 46/54.
- [gifs/deep_placement_start002.gif](gifs/deep_placement_start002.gif): success in 67 steps, fully inside, 50/50.
- [gifs/failure_start004.gif](gifs/failure_start004.gif): timeout at 130 steps, final overlap 0.
- [gifs/solo_test_duck_a_idle_start001.gif](gifs/solo_test_duck_a_idle_start001.gif): duck A idle, duck B alone; timeout, final overlap 0.

## Known limits

- All three seeds start from one policy (h1 seed 2) and differ only in the PPO seed. On the L1 and L2 sets seed 2 is clearly weaker than seed 1 and below seed 3, though within seed 3's intervals. That is why two old-rule comparisons fail the "every seed on the same side" test.
- The old-rule success in h3's environment means "held 1 s at some point", and the episode then continues. Old-rule numbers here are therefore not identical to h1's own reports.
- The observation does not include overlap. The policy sees the box and target poses, as before.
- Evaluated on this machine only. The same model file has given different episodes on another machine before (see the Stage 1 summary).

## What it means and next step

Rewarding the box's overlap and asking for 80% inside makes the ducks finish the push. They place the box deeper and win more often under the stricter rule (about +15 points, three seeds averaged), with no measurable loss under the old rule (some single-seed differences are below 0, the lowest being seed 2 on L1 at -8.0 against h1 seed 2). The gain holds through the full pipeline (+14.8 points under the new rule, three seeds each).

**Decided 2026-12-07 by the team lead: h3 seed 1 is the official heavy-box push policy** (`d2-push-heavy-h3-s1` on the policy release, sha256 `2027c2ee4ee72dc845bbba4926e32415fdf08762f065494422be71ef006c7929`). The 80% rule is the headline metric, with the centre rule reported next to it. Seeds 2 and 3 are on the release as `d2-push-heavy-h3-s2` and `-s3`. The light-box policy stays L2-s2.
