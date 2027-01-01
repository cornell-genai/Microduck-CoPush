# l1: is the 3-duck task learnable on the 14 cm deep box?

*2027-01-01. A short training check that gates everything else at 3 ducks. Read [SUMMARY.md](SUMMARY.md) for the
answer and its caveats, [PLAN.md](PLAN.md) for the rule (committed before launch).*

**Result: the rule passes, narrowly.** Two seeds of the 3-duck specialist, trained from the 2-duck policy n1 seed 1
for 1M duck steps (333k simulator steps) each, reach 65 and 63 cooperative successes of 200 on the check set at their
best checkpoint (the line is 60), and the box is never tipped or propped (0 of 200 at every checkpoint). The start
policy already had 44 of 200 on this box, the best checkpoint is picked on the set it is scored on, and the last
checkpoints average 28.5%, so the real gain from training is a few points.

![Learning curve, both seeds](figures/l1_learnable.png)

*Cooperative success (top) and tip-over rate (bottom) of the N = 3 specialist on the shape A check set, 200 starts
per point, seeds 1 and 2 both drawn, 95% Wilson intervals; the black diamond is the start policy with no training.
Full caption: [figures/captions.md](figures/captions.md).*

| file | what |
|---|---|
| [SUMMARY.md](SUMMARY.md) | the answer, the learning curve, what is still wrong |
| [PLAN.md](PLAN.md) | the rule and what was known before launch |
| [results/curve.md](results/curve.md) | every checkpoint with intervals, and the rule scored by the script |
| [results/episodes.json](results/episodes.json) | the 2,200 episodes behind every number |
| [config-a.yaml](config-a.yaml) | the training config (the other `config-*.yaml` are the shapes not chosen) |
| [../../box-design/TIPPING.md](../../box-design/TIPPING.md) | why the box tipped and how the 14 cm shape was chosen |

Reproduce the tables and figure from the synced evaluations:
`scripts/rl.sh scripts/rl/run_l1_learnable.py --variant a --stage report figure`.
