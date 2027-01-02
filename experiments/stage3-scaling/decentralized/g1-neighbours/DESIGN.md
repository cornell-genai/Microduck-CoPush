# g1 design: what each duck is told about its teammates (exploratory)

Words: a **duck** is a simulated MicroDuck robot; **N** is the number of ducks; **n1** is the Stage 2 per-duck
policy, which sees only itself, the box and the target; **PPO** is proximal policy optimization, the training
method.

## What the drift test says for the design

The drift test ([results/drift.md](results/drift.md)) did not support its hypothesis as written: the end ducks do
not settle at the 2-duck places (10 cm from the box centre) and the middle duck does not stay within 5 cm of it.
What the traces do show is that the ducks close up along the box whatever their start: end ducks finish about 14 to
17 cm from the centre from a 20 cm start and from a 30 cm start alike, the middle duck ends 6 to 8 cm off centre,
and in the figures the whole team often slides to one side. So each duck steers along the box with no idea where
the others are, and the team ends up packed. That does not point to a cause neighbour information could not help
with, so the work continues; it does say the most useful thing to tell a duck is **where its neighbours are along
the box**.

## The observation (as built, `copush/neighbours.py`, config `obs.neighbours`)

Each duck keeps its whole existing input: its own view of the box and the target, stacked over the last 4 steps (60
numbers). It also gets, for its **2 nearest teammates**, nearest first, 8 numbers each:

| number | meaning |
|---|---|
| present | 1 if the slot holds a teammate; otherwise the whole slot is 0 |
| along the box | where the teammate is relative to this duck along the box's long side (metres, positive to its left when it faces the box) |
| forward/back | where the teammate is relative to this duck toward the box (metres, positive toward the box) |
| heading (2) | the teammate's heading relative to this duck's, as sine and cosine |
| velocity (2) | the teammate's velocity along the box and forward/back (m/s) |
| touching | 1 if the teammate is touching the box |

As if each duck shared its own pose over radio: the message is **one step (0.2 s) old**, with noise of **2 cm** on
the position (each axis) and **5 degrees** on the heading, drawn once per teammate per step so every listener hears
the same message. No teammate actions or commands are shared. With 1 duck both slots are empty; with 2 ducks one
is. The input is 60 + 16 = 76 numbers for any number of ducks.

## The network

The own view goes through n1's two networks (actor and critic, 60 to 64 to 64) unchanged. Each teammate slot goes
through one small shared encoder (8 to 32 to 16); the slots that are present are pooled with a mean and a maximum
(32 numbers, all zero when there is no teammate); a linear layer adds the pooled vector into the first hidden layer
of the actor, and another into the critic. Because the slots are pooled, the network does not depend on how many
teammates there are. It adds 4,912 numbers (corrected 2027-01-02; first written as 2,896) to n1's about 16,500.

## Starting exactly as n1

The two linear layers that feed the teammate branch into the actor and the critic start at zero, and every other
weight is n1 seed 1's. So at step 0 the new policy gives n1's actions and values bit for bit, whatever the teammates
do, and training decides whether to use the new input. (Zeroing the layer after the pooling, not the encoder's own
last layer, keeps the "adds exactly zero" property through the maximum.) Checked before training: the new policy
acts in 20 three-duck episodes and n1 is given the same own view at every step
([results/warm_start_check.json](results/warm_start_check.json)); a test does the same on 500 random inputs.

One difference from how l1 started: l1 loaded n1 with its optimizer state; the new policy has a new optimizer,
because its parameter list is different. The PPO settings are the same.

## Two alternatives not chosen

- **A forward camera cone only.** The ducks push side by side facing the box, so a neighbour is to the side and
  out of a forward cone exactly when it matters (crowding along the box). The Stage 1 vision work also needed a
  fallback for "partner not in view", which is more to build and to learn.
- **All-around short-range sensing** (for example distance readings in a ring). It would see a neighbour's body
  but not its heading, its speed or whether it is on the box, and needs a ray sensor built and checked in the
  simulator. A shared pose is closer to what a radio between robots gives, and is cheap to add.

Both remain possible later, as more realistic stand-ins for the same information.

## Off by default

`obs.neighbours.enabled` is false in `configs/copush.yaml`. With it off the state, the observation and every
episode are as before (tests: `tests/test_neighbours.py`, and the old-config replay test).
