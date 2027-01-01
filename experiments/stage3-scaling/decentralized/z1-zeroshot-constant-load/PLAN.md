# z1 rerun plan: the 2-duck no-partner policy on 1 to 5 ducks, on the constant-load boxes

*Written 2027-01-01, before the run. This is the first z1 ([../z1-zeroshot/PLAN.md](../z1-zeroshot/PLAN.md)) run again
on the new N = 3, 4 and 5 tasks. Evaluation only; nothing is trained. The first z1's results stay where they are,
labelled as the old box design.*

Terms are those of the first z1's plan. A **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the
box. **Constant load** is the box design decided on 2027-01-01 for N = 3, 4 and 5: 0.30 kg of box per duck, the load a
duck carries at N = 2.

## What changed since the first z1

| N | first z1 (old box design) | this run |
|---|---|---|
| 1 | 0.45 kg, 115 steps | the same task and sets |
| 2 | 0.60 kg, 130 steps | the same task and sets |
| 3 | 1.20 kg, 117 steps | 0.90 kg, 365 steps |
| 4 | 1.80 kg, 135 steps | 1.20 kg, 403 steps |
| 5 | 2.70 kg, 198 steps | 1.50 kg, 617 steps |

The step limits now count straight travel plus turning time with a 30% margin
([../../results/limits_constant_load.json](../../results/limits_constant_load.json)). The N = 3 to 5 check and test sets
are new files built from the same shared pool of box poses; no start is removed for being reachable by a team missing
one duck, so the held-still test is **reported as a cost and is not expected to be zero**. Why the design changed:
[../../box-design/FINDINGS.md](../../box-design/FINDINGS.md).

## What is run

Exactly the first z1's list, by the same script with `--tag constant-load`
(`scripts/rl/run_z1_zeroshot.py`): the same policy (n1 seed 1, sha256
`dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e`), for each N from 1 to 5 all ducks active on the
check, clean and L2 sets; each duck held still in turn on the check set; the per-step push log on the first 30
big-turn starts by id of each test set (push share by position, stand-still use); the same tables, figures and GIF
rule. N = 1 and 2 are rerun too, so every N in this run comes from one pod.

One addition: the first z1's "overshoot" label is under review
([../z1-zeroshot/results/overshoot_label.md](../z1-zeroshot/results/overshoot_label.md)). This run reports the old
label as the script computes it and, next to it, the corrected measure defined in that file from the first z1's N = 2
logs. The corrected measure is fixed before this run's push logs are read.

## How the result is described

The first z1's three labels, unchanged and still descriptive only: on the clean and L2 test sets pooled (400 starts)
per N, cooperative success with its 95% interval against this policy's own N = 2 rate in this run. **Transfers
zero-shot:** the lower end of the interval is above half the N = 2 rate. **Does not transfer:** the upper end is below
10%. **Partial:** anything else. This run decides nothing; f1 runs at N = 3 whatever it finds.

## Known limits, stated now

- The two z1 runs differ in box mass and in step limit at once (and slightly in which starts are in the sets), so a
  change in success between them cannot be assigned to the mass alone. Where it helps, success within the old step
  limit (117, 135, 198 steps) is also counted from the per-episode step counts.
- Longer episodes give more time to fall; falls are compared on equal time where they are compared.
- One policy (one seed of n1), as the first z1.
- Machine: a RunPod `cpu5c` pod with 16 vCPUs. Its processor can differ from the first z1's pod; N = 1 and 2 are the
  same tasks and sets in both runs, so they show how much the pod alone changes.
