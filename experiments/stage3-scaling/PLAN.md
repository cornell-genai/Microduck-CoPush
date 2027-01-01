# Stage 3 plan: more ducks, per-duck against central control

*Written 2026-12-30, before any Stage 3 training. Read this before starting Stage 3 work on either
branch. The environment it uses is described in [SETUP.md](SETUP.md); the project-wide rules are in
[AGENTS.md](../../AGENTS.md) and the stage list in [ROADMAP.md](../../ROADMAP.md).*

Terms used below. A **duck** is a simulated MicroDuck robot. The **controller** is the small network we
train; every 0.2 s it picks each duck's forward speed and turn rate, and frozen walking and pushing
policies move the legs. One **step** is one controller action, 0.2 s. **PPO** (proximal policy
optimization) is the training method. **N** is the number of ducks on the box. **Cooperative success**
is a success under the **80% rule** (at least 80% of the box inside the target, box angle within 15
degrees of the target's, every duck standing, held for 1 s) where every duck did its share of the
pushing: at least 1/(2N) of the total contact impulse (the push force summed over time), so 25% with
2 ducks, about 17% with 3, 12.5% with 4 and 10% with 5. **Task success** is the 80% rule alone.
**Clean** starts put every duck exactly on its spot; **L2 noise** shifts and rotates each duck off its
spot (heading up to 30 degrees, spacing up to 8 cm, set-back up to 6 cm). A **check set** is a fixed
list of 200 starts used to pick checkpoints; a **test set** is a separate fixed list of 200 starts,
never trained on, used for every reported number.

Two angles, which are not the same thing. The **box start angle** is how far the box starts rotated
from the target's heading; it is a task setting, drawn from -45 to +45 degrees. The **turn needed** is
the clockwise rotation that points the box's pushing face at the target centre; it depends on the box
start angle and on where the box sits, and reaches about 89 degrees (positive is clockwise, the long
side). A **straight push** has a turn needed within 15 degrees either way; a **big turn** has a turn
needed above +45 degrees. Every per-angle breakdown in Stage 3 is by turn needed, in four bins: below
-15, -15 to +15, +15 to +45, above +45 degrees (`copush.angles`, defined in [AGENTS.md](../../AGENTS.md)).

## 1. Where we are

- **Stage 1 is done.** Two ducks walk to the box (rendezvous policy r6 seed 1) and push it into the
  target (push policy h3 seed 1, the official one). The full pipeline gets 65.0% cooperative success
  under the 80% rule (95% interval 58.2 to 71.3, 200 starts). Summary:
  [experiments/STAGE1_SUMMARY.md](../STAGE1_SUMMARY.md).
- **Stage 2 is finishing.** It builds a **no-partner per-duck student**: a policy that sees only
  itself, the box and the target (never its teammate), learned by copying h3 (distillation) and then
  fine-tuned with PPO. On the check set it matched h3 at 2 ducks. The final test-set results are
  pending; when they exist they will be in
  `experiments/stage2-nopartner/n1-distill/SUMMARY.md` on branch `decentralized-nopartner`.
- **The Stage 3 environment is built** in pull request #32 (this branch). N = 1 to 5 ducks start docked
  along a box that grows 20 cm per duck. **Box design changed on 2027-01-01 for N = 3, 4 and 5** (decided by
  the lead of the per-duck track after [box-design/FINDINGS.md](box-design/FINDINGS.md)): the box weighs 0.30 kg per
  duck, the load a duck carries at N = 2, and the step limit counts straight travel plus turning time with a 30%
  margin. Before that the mass was set so that a team with one duck held still moved the box at most half as fast as
  the full team (1.20, 1.80 and 2.70 kg; limits 117, 135 and 198); on those boxes turning became nearly impossible as
  the team grew (the scripted controller turned the 5-duck box at 0.10 degrees per second, against 0.76 on the
  constant-load box). The task per N:

  | N | box (length x width x height) | target (length x width) | mass | step limit |
  |---|---|---|---|---|
  | 1 | 0.28 x 0.10 x 0.09 m | 0.40 x 0.20 m | 0.45 kg | 115 (23 s) |
  | 2 | 0.28 x 0.10 x 0.09 m | 0.40 x 0.20 m | 0.60 kg | 130 (26 s) |
  | 3 | 0.48 x 0.10 x 0.09 m | 0.60 x 0.20 m | 0.90 kg | 365 (73 s) |
  | 4 | 0.68 x 0.10 x 0.09 m | 0.80 x 0.20 m | 1.20 kg | 403 (80.6 s) |
  | 5 | 0.88 x 0.10 x 0.09 m | 1.00 x 0.20 m | 1.50 kg | 617 (123.4 s) |

  On the new boxes a team missing one duck can sometimes finish, so the **one-duck-held-still test is reported as a
  cost and is not expected to be zero**; cooperation is read from cooperative success. The central track uses the
  same configs and sets (rule "Same tasks" below), so it moves to the new boxes too; the old configs and sets are
  kept in `configs/superseded/` and `experiments/test_sets/superseded/design1/`.

  Each N has a check set and two test sets (clean and L2 noise), 200 starts each, in
  `experiments/test_sets/stage3_n{N}_*.json`. How every number was measured is in
  [SETUP.md](SETUP.md).
- **2 ducks in this environment is today's task exactly.** 20 of 20 h3 seed-1 episodes replayed
  through the new code came out identical, field by field.

## 2. The question

**Main question: can ducks split up a coordinated turn without being told who does what?** To rotate
a box, the ducks on the outside of the turn must push harder and the ducks on the inside less. With
more ducks along a longer box, each duck's job depends on where it stands.

**The comparison.** A **central controller** is one network that sees all the ducks and commands all
of them. A **per-duck policy** is one shared network that every duck runs on its own view; here that
view is only itself, the box and the target. We compare the two at every team size on three things:
how well each does, how much training each new team size costs, and whether each learns the "outer
ducks push harder" pattern.

**What we expect, stated honestly.** Central control probably does as well or better when it is
trained for each team size, since it sees everything. Per-duck control is probably much cheaper to
extend, since the same network works for any team size without changes. Either answer is informative.

**The 2-duck baseline is level.** At 2 ducks the two kinds of control are about even: against h3,
Anmol's central heavy-box policy scores +0.08 points on clean starts and -1.25 points on noisy starts
(from pull request #27's numbers). So any difference that appears with more ducks comes from team
size, not from a head start.

## 3. Scope

- **Now: the push phase only.** Ducks start docked along the box, on clean starts and on L2 noise.
- **Later, not now:** a short approach (ducks start 10 to 30 cm behind their spots and walk in), and
  after that full rendezvous (each duck walks from a random start to its spot) for N ducks.
- **Steering range.** The box start angle is currently up to 45 degrees either side of the target's
  heading (which makes the turn needed as large as about 89 degrees).
  Whether to widen it is decided after Stage 2's per-angle results. Do not change it until then.

## 4. Per-duck track (branch `decentralized-scale`, owner Ashwin)

- **Start from the Stage 2 student.** It works for any N with no changes, because it never sees its
  teammates.
- **Zero-shot:** evaluate it at N = 1 to 5 on the 200-start sets, with no extra training.
- **Fine-tune curve:** fine-tune it at each N for 50k, 200k and 1M steps.
- **Specialist reference:** a per-duck policy trained only on that N with a full budget (2M steps),
  starting from the same Stage 2 student.
- **Decision rule:** per-duck control "scales" if, at N = 3, fine-tuning from the 2-duck student
  reaches within 5 points of the N = 3 specialist's cooperative success using under 20% of the
  specialist's training steps.

## 5. Central track (branch `centralized-scale`, owner Anmol)

- The central controller's input (every duck's pose) and output (speed and turn for every duck, 2N
  numbers) depend on N, so it is retrained for each team size. It cannot be reused across N.
- **For each N:** train from the same kind of warm start as the per-duck track gets (copy a scripted
  or existing controller first), on the same per-N tasks, with a fixed budget of 2M steps. "Not reached
  within budget" is a valid result.
- **Use the 80% success rule**, which is now the default. Do not carry over the centre-rule settings
  from pull request #27.
- **Models go on the `policies-v1` release** with SHA-256 hashes (a fingerprint of each file), and the
  library versions are recorded, as the same policy gives different episodes on different machines.

## 6. Rules for both tracks (fairness)

- **Same tasks:** the same per-N sets, step limits, box sizes and success rule.
- **Compare at equal training steps.** Report steps, not wall-clock time. There are two step counts and
  every result reports both. A **simulator step** is one 0.2 s step of the whole team. A **duck step** is
  one duck's action in one simulator step, so one simulator step is N duck steps. The per-duck policy
  learns from duck steps (N per simulator step); the central controller gets one action per simulator
  step. **For any comparison between per-duck and central, simulator steps are the common unit.**
- **One machine type per experiment.** Run every comparison inside one experiment on the same machine
  type; results differ slightly across machines.
- **3 seeds for headline points.** 1 seed is fine while exploring, labelled as preliminary.
- **Pick checkpoints on the check set, never the test set.** Report 95% intervals and paired
  comparisons (the same start under both policies).
- **PLAN.md before, SUMMARY.md after.** Each launch has a PLAN.md with its decision rule committed
  first and a SUMMARY.md answering it afterwards.
- **Reward: do not add any reward for how the push is split between ducks.** Neither "push equally"
  nor "outer ducks push harder". Equal pushing is wrong for turns, and rewarding the turn pattern would
  hand the ducks the answer, so the key finding in section 7 would show nothing. Keep reward v1.1 plus
  the overlap term, as in h3.

## 7. What every evaluation reports

- **Cooperative success** under the 80% rule (each duck at least 1/(2N) of the contact impulse), task
  success, the share of the box inside the target, and the **one-duck-held-still test** for each duck in
  turn (that duck's commands are replaced by stand still; the team should fail).
- **Straight pushes and big turns, separately, at every N.** A straight push has a small turn needed
  (within 15 degrees); a big turn has a large one (above +45 degrees); see the terms at the top. Overall numbers hide
  the turns, and the turns are what test cooperation.
- **Push share by position along the box during turns.** For each duck, how hard it pushed, sorted by
  where it stands relative to the turn direction (outer end to inner end). This is the key figure: if
  the outer ducks push harder in a per-duck policy that never sees its teammates, each duck worked out
  its role from where it stands.
- **Per-step logging** of each duck's push force and position along the box, so the blog can show
  force bars synced to video.
- **GIFs:** a big turn at the largest working N for each track.

## 8. Headline figures (for the eventual blog post)

1. Cooperative success against team size: per-duck zero-shot, per-duck fine-tuned, per-duck
   specialist, central.
2. Training steps to reach the specialist's level against team size, per-duck against central.
3. Push share by position along the box during turns, per team size, per-duck against central.

## 9. Order of work

1. Stage 2 final results, including the per-angle breakdown.
2. Decide the steering range.
3. Merge pull request #32 (the environment and this plan).
4. Add the per-duck force and position logging to the evaluation (shared code, one pull request to
   main).
5. Per-duck zero-shot, then the fine-tune curve, then the specialists. The central track runs in
   parallel on its own machine.
6. Figures, then the blog page.

## Assumptions made while writing this plan

- The Stage 2 summary path is the run folder's planned location; the file does not exist yet.
- "Within 5 points" in the decision rule is on cooperative success under the 80% rule, on the N = 3
  test sets, 3 seeds each.
- "The same kind of warm start" for the central track means a copy of an existing or scripted
  controller for that N, chosen by the central track and named in its PLAN.md.
- The per-step force logging (order item 4) is shared code and is not part of pull request #32.
