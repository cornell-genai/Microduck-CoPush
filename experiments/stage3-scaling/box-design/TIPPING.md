# Why the box tips with three or more ducks

*Measured 2027-01-01 on the Mac (arm64, macOS, mujoco 3.10.0, stable-baselines3 2.9.2, numpy 2.4.1, onnxruntime
1.24.4, torch 2.9.1), from the pod's z1 result files and 28 short local replays. Tool:
[`scripts/rl/box_tip_probe.py`](../../../scripts/rl/box_tip_probe.py). A diagnosis only: no config, set, reward or
result file was changed, nothing was trained, and nothing here is a proposal. Companion to
[FINDINGS.md](FINDINGS.md).*

Terms. A **duck** is a simulated MicroDuck robot; **N** is the number of ducks on the box. **z1** is the zero-shot run:
the 2-duck no-partner policy (n1 seed 1) run unchanged on 1 to 5 ducks. The **new boxes** are the constant-load ones
(0.30 kg of box per duck from N = 2: 0.60, 0.90, 1.20, 1.50 kg); the **old boxes** were heavier at N = 3 to 5 (1.20,
1.80, 2.70 kg). The **pod** is the rented cloud computer that made the z1 files. An **env step** is one controller
action, 0.2 s; it is made of 10 **control steps** of 0.02 s. **Tilt** is the angle between the box's own up direction
and the world's. An episode ends **`box_tipped`** when the tilt is above 30 degrees at the end of an env step.
**Turn needed** is the clockwise rotation that points the box's pushing face at the target centre (not the box start
angle). **Clean** and **L2** are the two duck start-noise settings. The **scripted controller** is the non-learned one
(every duck at full speed, the same turn command, sign `toward`). **Open loop** is every duck commanded straight ahead
at 0.2 m/s with no steering.

## The answer first

1. **The box does not fall over. It rolls forward a little at a time and ends propped at 30 degrees on the ducks'
   feet.** The ducks push with their hips on the box's top rear edge; the rear bottom edge lifts; a walking foot gets
   under it; the box then rests on its front bottom edge and on feet, and each further step raises it. This takes 5 to
   15 seconds, not a fraction of a second.
2. **It is real simulated contact physics, not a bug in the measurement or the setup.** The tilt formula, the 30
   degree limit, the built box mass and the box model were all checked and are right.
3. **Two setup facts shape it.** The episode ends at 30 degrees, and this box only falls over by itself past 48
   degrees, so "tipped" here means "propped", not "knocked over". And the box is nearly as tall (0.09 m) as it is deep
   (0.10 m) with friction 1.0, so a push at its top edge rocks it under every controller and at N = 2 as well.
4. **What turns the rocking into a tip is the light box per pushing duck together with what the learned policy does
   with three or more ducks.** On the same four starts, built at 1.20 kg the box never tilted past 8 degrees; the
   scripted controller never tilted it past 8 degrees in up to 73 s; open loop propped it to 21 degrees on two
   starts, but only after 40 to 60 s.
5. **How sure.** The mechanism on this machine: sure (four tipped replays, logs and pictures agree). That the pod's
   tips are the same thing: likely, not observed (see the bad news below). Why the learned policy gets there so much
   sooner than the other controllers, and why two ducks at the same load per duck do not: not settled, guesses only.

## Bad and surprising results first

- **The replays on the Mac do not reproduce the pod's episodes.** Of the six N = 3 starts picked from the pod's record
  (four `box_tipped`, two task successes), none ended at the same step on the Mac, and only two of the four tipped ones
  tipped here. Both of the pod's successes ended in a fall here. The cause is the machine, not the probe: the z1
  script's own episode function, run on the Mac on two of the starts, gave exactly the probe's result.
- **The Mac falls far more often than the pod.** 8 of the 10 learned-policy replays at 0.90 and 1.20 kg ended in a
  duck falling, against 31 of 200 (16%) falls on the pod for N = 3 clean on the 0.90 kg box and 56 of 200 (28%) on the
  old 1.20 kg box. Ten episodes cannot measure a rate, but this is a large
  gap and it was not investigated. At N = 2 the Mac is close to the pod (one of three identical, two end one step
  earlier).
- So the pictures and contact logs below describe tips **on the Mac**. They are tied to the pod's tips only by the
  pod's own push logs (section 2d), which show the same commands and the same slowing box but hold no contact heights.
- **28 replays were run, against the "about 20" asked for**: 22 planned at N = 3, three tool checks (one start without
  rendering, two through the z1 script's own code) and three N = 2 control replays added after the N = 3 results were
  seen (their rule was fixed before they ran). Total 3,542 env steps at N = 3, under half of 20 full episodes.

## What was run

| what | starts | controller | box | result folder under `runs/stage3-scaling/box-tip/main/` |
|---|---|---|---|---|
| the pod's z1 files, no simulator | all 200 per set | learned policy | new and old boxes | (read from `../decentralized/z1-zeroshot*/results/`) |
| replay with pictures | ids 1, 2, 5, 6, 12, 47 | learned policy | 0.90 kg (config) | `n3__clean__policy__all__config/` |
| scripted controller | ids 1, 2, 5, 6 | scripted `toward` | 0.90 kg | `n3__clean__scripted_toward__all__config/` |
| open loop | ids 1, 2, 5, 6 | straight at 0.2 m/s | 0.90 kg | `n3__clean__openloop0.20__all__config/` |
| heavier box | ids 1, 2, 5, 6 | learned policy | built at 1.20 kg | `n3__clean__policy__all__1.20kg/` |
| lighter box | ids 1, 2, 5, 6 | learned policy | built at 0.60 kg | `n3__clean__policy__all__0.60kg/` |
| N = 2 control | ids 2, 5, 6 | learned policy | 0.60 kg (config) | `n2__clean__policy__all__config/` |
| box model per N | none | none | every config | `model.json` |

The starts were picked by a rule fixed before any replay: on the N = 3 clean test set, the first four starts by id
whose pod ending is `box_tipped` (ids 1, 2, 5, 6; turn needed -7.0, -0.5, +53.0, +3.4 degrees) and the first two by id
that are task successes (ids 12, 47). The N = 2 control uses the same ids where the N = 2 clean set holds them (start
1 is not in it); their box poses are identical to the N = 3 set's. Every simulator was built at its box mass; the
built mass was read back from the compiled model each time (0.90, 1.20, 0.60 kg as asked).

Every table below is made by `box_tip_probe.py report`; the full output is
[results/tipping_tables.md](results/tipping_tables.md), one small record per replay is
[results/tipping_replays.json](results/tipping_replays.json) and the box model is
[results/tipping_model.json](results/tipping_model.json).

## 1. What the pod's z1 files say (question 1)

**1a. How often.** Episodes ending `box_tipped`, clean and L2 pooled, 400 per cell, with 95% intervals:

| N | new box | tipped | old box | tipped |
|---|---|---|---|---|
| 1 | 0.45 kg | 0 | 0.45 kg | 0 |
| 2 | 0.60 kg | 0 (0.0 to 1.0%); 1 of 200 on the check set | 0.60 kg | 0 |
| 3 | 0.90 kg | 214, 53.5% (48.6 to 58.3) | 1.20 kg | 53, 13.2% (10.3 to 16.9) |
| 4 | 1.20 kg | 236, 59.0% (54.1 to 63.7) | 1.80 kg | 13, 3.2% (1.9 to 5.5) |
| 5 | 1.50 kg | 225, 56.2% (51.4 to 61.0) | 2.70 kg | 0 |

Clean and L2 are alike (N = 3: 114 and 100 of 200; N = 4: 122 and 114; N = 5: 109 and 116). The check set gives 107,
117 and 121 of 200.

**1b. By turn needed** (new boxes, clean and L2 pooled):

| N | below -15 | -15 to +15 | +15 to +45 | above +45 |
|---|---|---|---|---|
| 3 | 5/16 (31%) | 85/142 (60%) | 91/132 (69%) | 33/110 (30%) |
| 4 | 6/16 (38%) | 88/142 (62%) | 113/132 (86%) | 29/110 (26%) |
| 5 | 4/16 (25%) | 83/142 (58%) | 104/133 (78%) | 34/109 (31%) |

The box tips most on the straight and medium-turn starts and about half as often on the big-turn starts. The below
-15 bin holds only 16 starts.

**1c. When** (the env step at which the episode ended `box_tipped`, clean and L2 pooled):

| N | box | tipped | earliest | 10% by | median | 90% by | latest | step limit |
|---|---|---|---|---|---|---|---|---|
| 3 | new | 214 | 18 | 29 | 45 | 78 | 280 | 365 |
| 4 | new | 236 | 19 | 32 | 46 | 92 | 376 | 403 |
| 5 | new | 225 | 18 | 31 | 43 | 75 | 152 | 617 |
| 3 | old | 53 | 33 | 52 | 81 | 106 | 117 | 117 |
| 4 | old | 13 | 51 | 61 | 95 | 128 | 131 | 135 |

The median tip is at 9 s (step 45), and no tip comes before 3.6 s. The longer step limits of the new boxes are not
what exposes the tips: 90% of them come before step 75 to 92, inside the old limits.

**1d. The same starts on both boxes** (starts both runs hold, by id, clean set):

| N | shared starts | tipped on both | new box only | old box only | neither |
|---|---|---|---|---|---|
| 3 | 197 | 21 | 90 | 4 | 82 |
| 4 | 186 | 5 | 108 | 0 | 73 |
| 5 | 197 | 0 | 107 | 0 | 90 |

Most starts that tip on the old box also tip on the new one (21 of 25 at N = 3), and the new box adds many more.

**1e. One duck held still** (new boxes, check set, 200 starts each): task success / `box_tipped` / falls.

| N | all active | A held | B held | C held | D held | E held |
|---|---|---|---|---|---|---|
| 2 | 136 / 1 / 12 | 0 / 0 / 0 | 0 / 0 / 0 | | | |
| 3 | 15 / 107 / 34 | 38 / 1 / 42 | 97 / 0 / 16 | 106 / 0 / 26 | | |
| 4 | 6 / 117 / 33 | 6 / 48 / 59 | 22 / 34 / 65 | 35 / 26 / 67 | 32 / 30 / 84 | |
| 5 | 2 / 121 / 55 | 2 / 48 / 96 | 13 / 50 / 83 | 23 / 53 / 63 | 17 / 67 / 84 | 2 / 49 / 109 |

With one duck of three held still the tips vanish (1, 0 and 0 of 200). Putting 1a and 1e together, the tip rate
follows the box mass per **active** duck when three or more ducks push: 54 to 59% at 0.30 kg, 13 to 34% at 0.375 to
0.40 kg, 0 to 3% at 0.45 kg, 0% at 0.54 kg. N = 2 is the exception: 0.30 kg per duck and no tips. No `box_tipped`
episode in the pod's files has a duck counted as fallen.

## 2. The replays (questions 2, 4 and 5)

The probe logs one row per control step: the box's height, tilt, its lean split in two (forward and sideways), its
speed and floor contacts; per duck the command, its own tilt, whether it is down, its contact force on the box (upward
and forward parts), the height of its lowest contact point, the face of the box it touches and the body part.

**2a. One row per replay.** "Low contacts" counts control steps in which a duck part touches the box's bottom face.

| controller, box | start | ended | step | max tilt | tilt first over 5 / 15 / 30 degrees (s) | box speed (mm per step) | low contacts per duck | pod's record |
|---|---|---|---|---|---|---|---|---|
| learned, 0.90 kg | 1 | fall | 36 | 7.0 | 3.8 / none / none | 7.6 | 0, 0, 3 | `box_tipped` at 52 |
| learned, 0.90 kg | 2 | **box_tipped** | 83 | 31.0 | 2.6 / 13.0 / 16.2 | 5.8 | 38, 12, 56 | `box_tipped` at 73 |
| learned, 0.90 kg | 5 | fall | 81 | 21.1 | 2.8 / 10.9 / none | 5.5 | 91, 71, 145 | `box_tipped` at 56 |
| learned, 0.90 kg | 6 | **box_tipped** | 39 | 31.0 | 2.4 / 4.7 / 7.7 | 5.9 | 12, 58, 2 | `box_tipped` at 57 |
| learned, 0.90 kg | 12 | fall | 83 | 25.9 | 9.1 / 13.6 / none | 6.9 | 39, 28, 18 | success at 96 |
| learned, 0.90 kg | 47 | fall | 51 | 7.3 | 3.3 / none / none | 6.2 | 2, 0, 2 | success at 130 |
| scripted, 0.90 kg | 1 | success | 50 | 5.1 | 9.3 / none / none | 10.9 | 0, 0, 0 | |
| scripted, 0.90 kg | 2 | timeout | 365 | 7.4 | 14.4 / none / none | 11.8 | 0, 0, 0 | |
| scripted, 0.90 kg | 5 | fall | 115 | 5.9 | 1.8 / none / none | 3.0 | 0, 0, 0 | |
| scripted, 0.90 kg | 6 | timeout | 365 | 4.8 | none | 10.1 | 0, 0, 0 | |
| open loop, 0.90 kg | 1 | timeout | 365 | 6.1 | 68.6 / none / none | 9.5 | 0, 0, 0 | |
| open loop, 0.90 kg | 2 | timeout | 365 | 21.4 | 43.7 / 59.5 / none | 10.2 | 91, 201, 164 | |
| open loop, 0.90 kg | 5 | timeout | 365 | 4.3 | none | 11.3 | 0, 0, 0 | |
| open loop, 0.90 kg | 6 | timeout | 365 | 21.0 | 41.3 / 55.8 / none | 9.6 | 110, 286, 280 | |
| learned, built 1.20 kg | 1 | fall | 93 | 5.5 | 3.4 / none / none | 4.3 | 0, 0, 0 | |
| learned, built 1.20 kg | 2 | fall | 103 | 6.5 | 3.5 / none / none | 2.9 | 0, 0, 2 | |
| learned, built 1.20 kg | 5 | fall | 295 | 4.8 | none | 2.4 | 0, 0, 0 | |
| learned, built 1.20 kg | 6 | fall | 63 | 7.9 | 5.8 / none / none | 4.3 | 0, 0, 0 | |
| learned, built 0.60 kg | 1 | **box_tipped** | 61 | 31.1 | 4.9 / 8.3 / 12.1 | 9.3 | 36, 1, 19 | |
| learned, built 0.60 kg | 2 | fall | 20 | 7.3 | 3.2 / none / none | 11.9 | 3, 1, 1 | |
| learned, built 0.60 kg | 5 | fall | 37 | 11.7 | 2.1 / none / none | 11.4 | 3, 22, 17 | |
| learned, built 0.60 kg | 6 | **box_tipped** | 31 | 31.3 | 2.5 / 5.4 / 6.2 | 10.3 | 9, 30, 0 | |
| N = 2, learned, 0.60 kg | 2 | success | 64 | 5.7 | 2.5 / none / none | 12.5 | 0, 0 | success at 65 |
| N = 2, learned, 0.60 kg | 5 | timeout | 130 | 5.9 | 6.7 / none / none | 7.4 | 3, 0 | timeout at 130 |
| N = 2, learned, 0.60 kg | 6 | success | 61 | 5.8 | 2.7 / none / none | 12.0 | 0, 0 | success at 62 |

What the four tipped replays have in common, from the logs:

- **The direction.** At the end the box leans forward 30.2 to 31.3 degrees (its top moved in the push direction, away
  from the ducks; the ducks' bottom edge is the one in the air) and sideways 0.0 degrees. It is a roll about the box's
  long axis, never an end-over-end tumble.
- **The height.** The box centre ends 0.064 m above the floor (0.045 m when flat), exactly what a box of this size
  resting on its front bottom edge at 30 degrees gives. The floor contacts drop from 4 to 2.
- **It is slow.** On start 6 the tilt passes 5, 15, 25 and 30 degrees at 2.4, 4.7, 6.4 and 7.7 s, with small drops in
  between (23.7 degrees at 5.5 s, 21.7 at 6.0 s, 25.4 at 6.5 s).
- **No duck falls.** The ducks' own tilt stays under 19 degrees in the tipped replays.
- **Where the ducks touch.** In the four tipped replays a duck's strongest contact is a hip in 55 to 61% of its
  control steps and a foot in 8 to 10% (no contact in the rest). The hip contacts sit on the box's top rear edge,
  0.08 to 0.09 m high on a 0.09 m box. Once the box is tilted, contacts appear on its bottom face, 0.02 to 0.03 m
  above the floor.

**2b. Contacts by how far the box is tilted** (control steps of a batch pooled; "low" is a duck contact at or under
the lifted rear bottom edge):

| batch | tilt band (degrees) | control steps | ducks with a low contact | ducks' upward force on the box (N) | box speed (m/s) |
|---|---|---|---|---|---|
| N = 2, learned | 0 to 3 | 1943 | 0.00 | -0.8 | 0.043 |
| N = 2, learned | 3 to 8 | 607 | 0.01 | -1.4 | 0.069 |
| N = 3, learned, 0.90 kg | 0 to 3 | 1383 | 0.00 | -1.3 | 0.036 |
| N = 3, learned, 0.90 kg | 3 to 8 | 1124 | 0.25 | -1.3 | 0.035 |
| N = 3, learned, 0.90 kg | 8 to 15 | 676 | 0.90 | -0.9 | 0.026 |
| N = 3, learned, 0.90 kg | 15 to 25 | 410 | 0.73 | -1.3 | 0.018 |
| N = 3, learned, 0.90 kg | 25 and up | 137 | 0.72 | -2.1 | 0.017 |
| N = 3, learned, 1.20 kg | 0 to 3 | 5020 | 0.00 | -0.7 | 0.014 |
| N = 3, learned, 1.20 kg | 3 to 8 | 520 | 0.04 | -0.7 | 0.024 |
| N = 3, learned, 0.60 kg | 3 to 8 | 547 | 0.20 | -2.2 | 0.060 |
| N = 3, scripted | 0 to 3 | 7706 | 0.00 | -1.2 | 0.047 |
| N = 3, scripted | 3 to 8 | 1244 | 0.02 | -1.7 | 0.064 |
| N = 3, open loop | 3 to 8 | 2475 | 0.04 | -1.7 | 0.061 |
| N = 3, open loop | 8 to 15 | 576 | 1.54 | +0.9 | 0.014 |
| N = 3, open loop | 15 to 25 | 998 | 1.15 | -0.2 | 0.014 |

Two things to read from it. The box rocks into the 3 to 8 degree band under **every** controller and at N = 2. What
differs is how often a duck part is under the rear edge while it rocks: 0.20 to 0.25 ducks per control step for the
learned policy on the 0.60 and 0.90 kg boxes, 0.01 to 0.04 for everything else. And the ducks' net vertical force on
the box is downward in almost every band, so the ducks are not lifting the box with their hips; it is the forward
push high on the box that rolls it and the feet underneath that keep it from rolling back.

**2c. What each controller asked for** (mean commands over the env steps up to where the learned policy's replay
ended; ducks A, B, C):

| N | start | controller | forward command (m/s) | turn command (rad/s, + is counter-clockwise) | box speed (mm per step) | max tilt |
|---|---|---|---|---|---|---|
| 3 | 2 | learned | 0.30, 0.30, 0.30 | +1.24, +1.23, -1.50 | 5.8 | 31.0 |
| 3 | 2 | scripted | 0.30, 0.30, 0.30 | +0.30, +0.30, +0.30 | 11.5 | 7.4 |
| 3 | 2 | open loop | 0.20, 0.20, 0.20 | 0, 0, 0 | 11.7 | 4.2 |
| 3 | 6 | learned | 0.30, 0.30, 0.30 | +1.29, +1.37, -1.50 | 5.9 | 31.0 |
| 3 | 6 | scripted | 0.30, 0.30, 0.30 | -0.19, -0.19, -0.19 | 12.1 | 4.8 |
| 3 | 6 | open loop | 0.20, 0.20, 0.20 | 0, 0, 0 | 11.1 | 3.8 |
| 3 | 1 | learned | 0.30, 0.30, 0.30 | +1.50, +0.98, -1.46 | 7.6 | 7.0 |
| 3 | 5 | learned | 0.29, 0.23, 0.30 | +0.42, -1.00, -1.50 | 5.5 | 21.1 |
| 2 | 2 | learned | 0.30, 0.30 | +0.78, +0.08 | 12.5 | 5.7 |
| 2 | 6 | learned | 0.30, 0.30 | +0.93, +0.18 | 12.0 | 5.8 |

Before a tip the learned policy does not stand still at all (0% of steps in the two tipped replays) and does not
dither. It asks every duck for full forward speed and asks the end ducks for opposite turns at or near the limit of
1.5 rad/s, nearly every step. Start 5 is the one replay where it differs (some standing still, the middle duck turning
with duck C). The box then moves at about half the speed it has under the scripted controller or open loop (5.5 to 7.6
against 10 to 12 mm per step; the scripted run of start 5, a big turn, is the exception at 3.8), and the ducks stand
closer together: the closest two neighbours come within 0.08 m along the box in four of the six learned-policy
replays (0.05 and 0.00 m in the other two), against 0.12 to 0.17 m in seven of the eight scripted and open-loop
replays (0.00 m in the scripted run of start 5) and 0.12 to 0.14 m at N = 2. At N = 2 the same policy's two turn
commands do not oppose each other and the box moves at 12 mm per step on the two starts it solves.

**2d. The pod's own push logs** (per-step commands and positions of the z1 rerun, big-turn starts only, 60 per N;
they hold no contact heights and no tilt):

| N | ended `box_tipped` | forward command, first 30 steps (m/s) | stand-still share | box speed, first 10 steps (mm per step) | last 10 steps before the tip | slower before the tip | end ducks' distance along the box, first and last step (m) |
|---|---|---|---|---|---|---|---|
| 2 | 0 of 60 | 0.30, 0.28 | 2%, 6% | 7.7 | | | |
| 3 | 18 of 60 | 0.30 each | 0% | 7.6 | 3.3 | 18 of 18 | 0.37, 0.25 |
| 4 | 14 of 60 | 0.30 each | 0% | 7.6 | 3.0 | 14 of 14 | 0.61, 0.36 |
| 5 | 20 of 60 | 0.30 each | 0 to 1% | 7.3 | 2.7 | 19 of 20 | 0.77, 0.46 |

On the pod too, every duck is at full forward command with no standing still, the box slows to under half its early
speed before the tip, and the end ducks move toward each other.

**2e. Mass (question 5), as a description.** On the same four starts with the learned policy: built at 1.20 kg the
box never tilted past 7.9 degrees and no duck part went under it (all four ended in a duck falling, at steps 63 to
295); at 0.90 kg two of four tipped (steps 39 and 83) and one more reached 21 degrees; built at 0.60 kg two of four
tipped sooner (steps 31 and 61). Four starts cannot give a rate; the direction agrees with the pod's 400-start rates
in 1a.

## 3. What the pictures show (question 3)

GIFs of the six learned-policy replays are in `runs/stage3-scaling/box-tip/main/n3__clean__policy__all__config/`
(`id001.gif` to `id047.gif`), with stills from the side, the rear and the front under `stills/` in every batch folder.
The frames below were looked at one by one; all are start 6, seen from the side, the target (green) to the right.

| | |
|---|---|
| ![flat](figures/tipping/n3_id6_policy_1.38s_flat.png) | ![15 degrees](figures/tipping/n3_id6_policy_4.70s_tilt15.png) |
| Learned policy, 1.4 s: the box is flat; the ducks stand upright against its rear face, hips at the height of its top edge. | Learned policy, 4.7 s, tilt 15 degrees: the box has rolled forward onto its front bottom edge; the rear bottom edge is in the air and the ducks' feet are right at it. |
| ![30 degrees](figures/tipping/n3_id6_policy_7.80s_tilt30.png) | ![scripted](figures/tipping/n3_id6_scripted_36.50s_flat.png) |
| Learned policy, 7.8 s, tilt 31 degrees, the step the episode ends: the box is propped on its front edge, leaning away from the ducks, which are still upright and still walking into it. The box has not fallen over. | Scripted controller, same start, 36.5 s: the box is flat and the ducks stand a little further back. |

Other frames looked at and what they show: the front and rear views of start 6 at 6.4 and 7.8 s (three ducks shoulder
to shoulder near the middle of the box, upright); start 2 from the side at 16.6 s (the same propped posture); the
open-loop run of start 6 at 55.8 s (the same propped posture at 15 degrees; in that run and in start 2's the box rocks
between 0 and 5 degrees for 55 to 60 s, then jumps to 15 to 21 degrees and stays between 12 and 21 for the 13 to 17 s
left, without reaching 30).

In plain words: the ducks push the box at the very top of its back. Because the box is about as tall as it is deep
and grips the floor well, that push rolls it forward a few degrees before it slides. When the box is light enough per
duck, the roll opens a gap under the back edge, a stepping foot lands in the gap, and the box cannot settle back. The
next steps do the same a little higher. After some seconds the box is leaning 30 degrees forward on the ducks' feet
and the episode is ended as `box_tipped`.

## 4. The tilt measurement and the box per N (question 6)

**The measurement is right.** `copush/sim.py` reports tilt as `acos(1 - 2(qx^2 + qy^2))` from the box's orientation,
which is the angle between the box's up direction and the world's; the probe's own formula from the same orientation
agrees (tested), and the box centre height in the tipped replays (0.064 m) matches a 30 degree lean about the front
bottom edge. `copush/rewards.py` compares the tilt with `reward.box_tilt_deg` (30) once per env step, at its end; the
replays end at 30.2 to 31.3 degrees. The tilt has no direction in it; the probe splits it and finds it all forward.

**The box from the compiled model** (`box_tip_probe.py model`; friction 1.0 on the box and on the floor, 3
contact dimensions, no joint damping, the same contact settings at every N):

| N | config | size (m): long, deep, tall | mass (kg) | per duck (kg) | inertia about the long axis (kg m2) | about the short axis | about the vertical | upward force at the rear edge to start lifting, per duck (N) | work to reach 30 degrees, per duck (J) | step limit |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | current | 0.28, 0.10, 0.09 | 0.45 | 0.45 | 0.00068 | 0.00324 | 0.00332 | 2.21 | 0.084 | 115 |
| 2 | current | 0.28, 0.10, 0.09 | 0.60 | 0.30 | 0.00090 | 0.00432 | 0.00442 | 1.47 | 0.056 | 130 |
| 3 | current | 0.48, 0.10, 0.09 | 0.90 | 0.30 | 0.00136 | 0.01789 | 0.01803 | 1.47 | 0.056 | 365 |
| 4 | current | 0.68, 0.10, 0.09 | 1.20 | 0.30 | 0.00181 | 0.04705 | 0.04724 | 1.47 | 0.056 | 403 |
| 5 | current | 0.88, 0.10, 0.09 | 1.50 | 0.30 | 0.00226 | 0.09781 | 0.09805 | 1.47 | 0.056 | 617 |
| 3 | old | 0.48, 0.10, 0.09 | 1.20 | 0.40 | 0.00181 | 0.02385 | 0.02404 | 1.96 | 0.074 | 117 |
| 4 | old | 0.68, 0.10, 0.09 | 1.80 | 0.45 | 0.00272 | 0.07058 | 0.07086 | 2.21 | 0.084 | 135 |
| 5 | old | 0.88, 0.10, 0.09 | 2.70 | 0.54 | 0.00407 | 0.17606 | 0.17649 | 2.65 | 0.101 | 198 |

- **Nothing in the box makes a 30 degree tilt easier at N = 3 than at N = 2.** The cross-section (0.10 m deep, 0.09 m
  tall), the friction and the contact settings are the same at every N, and under the constant load the force and the
  work needed per duck are identical from N = 2 to N = 5. Only the length and the step limit change.
- **The box is easy to rock at every N.** By simple statics a steady push above 0.05 m (half the depth divided by the
  friction of 1.0) rolls this box before it slides: 4.9 N at the top edge against 8.8 N to slide it at 0.90 kg. The
  ducks' hips push at 0.083 to 0.092 m. This ratio does not depend on the mass or on N, and the logs show the rocking
  everywhere.
- **30 degrees is well short of falling over.** Left alone, this box falls back flat from any tilt under 48.0 degrees.
- **The new boxes are 25 to 44% lighter per duck than the old ones** at N = 3 to 5, which lowers the lift needed per
  duck from 1.96 to 2.65 N down to 1.47 N.

## What is established and what is a guess

Established (measured here or read from the pod's files):

- `box_tipped` is measured correctly and the boxes are built at their config mass.
- On the Mac a tip is a slow forward roll of the box onto its front bottom edge, held up by feet under the rear edge,
  with every duck still standing. Four of four tipped replays.
- On the pod, tips need three or more active ducks and a box of about 0.40 kg per active duck or less; at 0.30 kg they
  end over half of all episodes, at a median of 9 s, most often on straight and medium-turn starts.
- The box rocks a few degrees under every controller and at N = 2. Only the learned policy on a light box gets duck
  parts under it often.
- The learned policy with three ducks commands full speed and opposite turns at the ends; the box moves at half speed.

Guesses (labelled as such; none was tested):

- *Guess:* the pod's tips are the same forward roll as the Mac's. For it: the same commands, slowing box and
  converging ducks in the pod's push logs, and no falls in the pod's tipped episodes. Not observed: the pod logs hold
  no tilt direction or contact height.
- *Guess:* the learned policy tips the box sooner because its opposing turn commands make the ducks work against each
  other, so they keep stepping forward while the box moves slowly, and feet land under it. Against a simple "slow box"
  reading: at 1.20 kg the box was slower still (2.4 to 4.3 mm per step) and did not tip, so slowness alone is not
  enough, and the slowing seen before a tip may partly be the effect of a propped box rather than its cause.
- *Guess:* N = 2 does not tip at the same load per duck because the policy was trained there and its two ducks do not
  oppose each other; with three ducks on a longer box each duck sees positions it never trained on. Not tested: no
  long open-loop or scripted N = 2 run with the tilt recorded exists.
- *Guess:* big-turn starts tip less because the ducks spend those episodes turning the box rather than pushing it
  straight. Not looked at.
- Whether a real duck would wedge a foot under a real box is outside what this simulation can say.

## What was not checked

- The probe was not run on the pod, so no replay matches a pod episode step for step.
- N = 4 and N = 5 were not replayed (only their pod files and push logs were read). L2 and check-set starts were not
  replayed. No held-still replay was made.
- Only four starts per condition, so the replay tables describe episodes and do not measure rates.
- `scripted_cart`, open loop at 0.3 m/s, and N = 2 under the scripted controller or open loop were not run.
- Contacts between ducks were not logged (their crowding is read from positions only).
- Why the Mac falls more than the pod was not investigated.
- Friction, box height and the tilt limit were not varied; the statics above are hand calculations on the compiled
  model's numbers, not simulator experiments.

## Things in earlier work that look different in this light

- [FINDINGS.md](FINDINGS.md) section 2 counts 3 `box_tipped` endings in 1,600 scripted episodes on the constant-load
  boxes at N = 4 and 5. Those runs had a 75-step limit (15 s). Here the open-loop box started to prop only after 41 s,
  and the z1 step limits are 365 to 617. So that count does not cover long episodes.
- The open-loop speed runs in FINDINGS.md were 10 s long and did not record the tilt, so they could not see a propped
  box.
- FINDINGS.md says no clip of its runs was watched; the clips here are the first look at these boxes in motion.

## Options for the project owner (a list, not a recommendation)

These are the levers the findings point at. Choosing among them, or none, is the owner's call; nothing was tried.

- Leave the task as it is and let fine-tuning at N = 3 learn not to prop the box (the 2-duck policy does not tip its
  own box at the same load per duck).
- The tilt at which an episode ends (30 degrees now; the box falls over by itself only past 48).
- The box's cross-section (deeper or lower) or the floor and box friction, which set how easily a push at hip height
  rolls it.
- The box mass per duck (tips are rare from about 0.45 kg per active duck).
- A reward term on the box's tilt instead of, or in addition to, ending the episode.

## Commands

```
/usr/bin/python3 scripts/rl/box_tip_probe.py pick --n 3 --set clean
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 12 47 --gif --stills
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --controller scripted_toward --stills
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --controller openloop --vx 0.2 --stills
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --mass 1.20 --stills
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 3 --set clean --ids 1 2 5 6 --mass 0.60 --stills
scripts/rl.sh scripts/rl/box_tip_probe.py run --n 2 --set clean --ids 2 5 6 --stills
scripts/rl.sh scripts/rl/box_tip_probe.py model
/usr/bin/python3 scripts/rl/box_tip_probe.py report
```

Each simulator run was started with `MEMGUARD=off COPUSH_MEM_LIMIT_GB=0` in front, one process, output to a file under
`runs/`, after `sh scripts/guard/memcheck.sh` showed more than 4 GB free. Memory per process stayed between 1.3 GB
(no pictures) and 2.0 GB (with pictures). Policy: `runs/stage2-nopartner-n1/s1/best.zip`, SHA-256
`dbf709acd617fdbae1762046365fbd8ba7f4612b546c22600154b8252a7cbf3e`.

---

# Part 2: confirming the cause and trying box shapes (plan, written 2027-01-01 before these runs)

The project lead asked for three things at N = 3 only: confirm with numbers that tipping is the main failure, try
three box shapes with the scripted controller, and then a short training check on the chosen shape
([../decentralized/l1-learnable/](../decentralized/l1-learnable/)). Everything in this section was fixed before any
of these runs; results are added below it when they exist.

## Definitions (fixed)

- **Tipped:** the episode ended `box_tipped` (box tilt above 30 degrees at the end of a control step).
- **Propped:** the box tilt was at least 15 degrees for at least 10 consecutive control steps (2 s) at some time in
  the episode.
- **Tipping rate:** the share of episodes that are tipped or propped.
- **Push height:** the height above the floor of a duck's contact points on the box (normal force above 0.1 N),
  force-weighted median per duck and episode; "before tilt" counts only samples before the box first passes 5
  degrees.
- All of these come from one script, `scripts/rl/tip_eval.py`, for every box.

## Step 1: is tipping the main failure at N = 3?

Runs (check sets, 200 starts, all ducks active, a RunPod `cpu5c` pod): n1 seed 1 and the scripted controller (steer
`toward`) at N = 2 (0.60 kg box, 130 steps) and N = 3 (0.90 kg box, 365 steps); and the scripted controller at N = 2
again with a 365-step limit, so the two team sizes can be compared on equal time. Plus the statics of each box from
its compiled model (the push height at which it rolls before it slides).

**Tipping is "the main failure at N = 3" if, for n1 seed 1 on the N = 3 check set, tipped-or-propped episodes are the
largest group among the episodes that are not task successes** (larger than falls, and larger than timeouts that are
neither tipped nor propped). If not, work stops there and what is the largest group is reported.

Clips, rule fixed now: at N = 3 the first 4 tipped-or-propped episodes by start id of the n1 run; at N = 2 the first
2 tipped-or-propped episodes by start id of the n1 run, or the first 2 by start id if fewer than 2 tip.

## Step 2: the three shapes

Mass 0.90 kg and length 0.48 m are kept. **A:** 14 cm deep (ducks start the same 4.5 cm behind the rear face).
**B:** 10 cm deep with the centre of mass 2.5 cm lower (2.0 cm above the floor; a plate in the bottom fifth holding
about 69% of the mass; chosen before any run because it is the offset the earlier 2-duck h0 work tried).
**C:** both. The target stays 0.60 by 0.20 m.

Runs, per shape (current, A, B, C): the scripted controller with both steering signs (`toward` and `cart`) on that
shape's check set (the same 200 box and target poses), **all at a 365-step limit** so the shapes are compared on
equal time and on paired starts; and the open-loop speed and scripted turn rate measured with the simulator built at
that shape, giving each shape's own step limit by the existing rule (straight travel plus turning time, 30% margin).
n1 seed 1 is also run on each shape as extra information; it is not part of the choice.

**The choice (the lead's rule, made concrete before the runs):**

1. A shape's **tipping rate** is tipped-or-propped over both steering signs pooled (400 episodes).
2. A shape **hurts progress** if its median progress on straight pushes (turn needed within 15 degrees, both signs
   pooled) is more than 5 points below the current box's.
3. Among A, B and C that do not hurt progress, take the lowest tipping rate. **If A's paired difference to that best
   shape has a 95% interval that includes 0, take A** (simplest, and backed by the h0 evidence).
4. If none of A, B, C has a lower tipping rate than the current box, or all hurt progress, that is reported and the
   lead decides; the learnability check then runs on the shape chosen by rule 3 anyway only if its tipping rate is
   not above the current box's.

Known before the runs: the scripted controller rarely tips the current box (the learned policy is what tips it), so
the scripted tipping rates may all be low and close together. That is why n1 seed 1 on each shape is also reported.

## Part 2 results (2027-01-01, one RunPod `cpu5c` pod; written before the learnability check was launched)

Tables: [results/tip-eval/step1_report.md](results/tip-eval/step1_report.md) (Step 1),
[results/tip-eval/physics.md](results/tip-eval/physics.md) (statics), [results/variants_sizing.md](results/variants_sizing.md)
(speed, turn rate, step limit per shape) and [results/shape_choice.md](results/shape_choice.md) (the shapes and the
choice). Per-episode files: [results/tip-eval/](results/tip-eval/).

### Step 1: tipping is the main failure at N = 3

Check sets, 200 starts, all ducks active:

| run | task success | tipped | propped | tipped or propped | falls | peak tilt, median | push height before tilt |
|---|---|---|---|---|---|---|---|
| N = 2, n1 seed 1 (130 steps) | 136 | 1 | 6 | 7 (3.5%) | 12 | 5.4 degrees | 0.090 m |
| N = 3, n1 seed 1 (365 steps) | 15 | 107 | 102 | 135 (67.5%) | 34 | 30.2 degrees | 0.090 m |
| N = 2, scripted `toward` (130 steps) | 15 | 2 | 0 | 2 (1.0%) | 34 | 3.5 degrees | 0.090 m |
| N = 2, scripted `toward` (365 steps) | 51 | 2 | 1 | 3 (1.5%) | 53 | 3.7 degrees | 0.090 m |
| N = 3, scripted `toward` (365 steps) | 36 | 2 | 14 | 15 (7.5%) | 57 | 4.6 degrees | 0.090 m |

- **The test fixed above holds.** With n1 seed 1 at N = 3, 185 episodes are not task successes; 132 of them are
  tipped or propped, against 34 falls and 44 timeouts (24 of those timeouts are neither tipped nor propped). Some
  episodes are in two groups: a propped box can end in a fall, a timeout or even a success (3 of the 135 tipped or
  propped episodes are task successes, which is why the count here is 132 and the table says 135). Tipped or propped
  is the largest group. Every row of the table is one run of 200 starts; the policy rows are one policy seed.
- **When:** the median tip is at step 47, and 60 of the 107 tips come before step 50 (10 s).
- **Where the ducks push:** the typical contact before the box tilts is at 0.090 m, the top rear edge of the 0.090 m
  tall box, at both team sizes and under both controllers. The hips carry 75% to 85% of the push. This agrees with
  part 1 (0.083 to 0.092 m): the ducks push at the very top of the box.
- **Statics:** with friction 1.0, a box 0.10 m deep rolls about its front edge before it slides for any push above
  0.050 m (56% of its height). At the top edge it starts to roll at 0.56 of the force that would slide it. This is
  the same for the N = 2 and N = 3 boxes (mass cancels).
- **So statics do not explain why N = 3 tips and N = 2 does not.** Both boxes are in the "rolls first" regime and
  both rock (median rock 2.0 degrees at N = 2 under the policy, 6.3 at N = 3). What differs in these runs is the
  controller: on the same N = 3 starts the learned policy tips or props 60.0 points more often than the scripted one
  (95% interval 52.5 to 67.5). This is one policy seed (n1 seed 1), so it says nothing yet about other seeds. Why the learned policy does this with three ducks is still not established (part 1's guess: the end
  ducks steer against each other and the box slows under full forward commands).
- **Clips**, by the rule fixed above, all identical to their evaluation episodes: [gifs/](gifs/). N = 3: starts 1,
  2, 3 and 4 (tipped at step 170, fall at step 110 after propping, tipped at step 65, tipped at step 35). N = 2:
  starts 3 and 20 (propped then timeout; tipped at step 103).

### Step 2: the three shapes

Scripted controller, both steering signs pooled, 400 episodes per shape, all at 365 steps:

| shape | tipped or propped | peak tilt, median (90th percentile) | falls | task success | median progress, straight pushes | own step limit |
|---|---|---|---|---|---|---|
| current (10 cm deep) | 32 (8.0%, 5.7 to 11.1) | 5.3 (18.7) degrees | 149 (37.2%) | 52 (13.0%) | 35.8% | 365 |
| A (14 cm deep) | 0 (0.0%, 0.0 to 1.0) | 1.5 (2.2) | 169 (42.2%) | 43 (10.8%) | 47.1% | 444 |
| B (centre of mass 2.5 cm lower) | 5 (1.2%, 0.5 to 2.9) | 4.4 (9.0) | 149 (37.2%) | 53 (13.2%) | 20.6% | 368 |
| C (both) | 0 (0.0%, 0.0 to 1.0) | 1.5 (2.1) | 170 (42.5%) | 35 (8.8%) | 39.9% | 605 |

n1 seed 1 on each shape with no training (extra information, 200 starts): tipped or propped 135, 0, 65 and 0 on the
current box, A, B and C; task success 15, 56, 50 and 52; cooperative success 10, 44, 37 and 39; falls 34, 78, 61
and 78.

**The choice: shape A (14 cm deep).** By the rule fixed above: B hurts progress (20.6% against 35.8% on straight
pushes), A and C do not; A and C both have a tipping rate of 0 of 400 and their paired difference is exactly 0, so A
is taken. A's tipping rate is 8.0 points below the current box's (paired 95% interval -10.7 to -5.3).

How much this choice rests on: A and C tie at 0, so the "interval includes 0" clause holds only trivially (neither
shape tips under the scripted controller at all). A is preferred to C because it is the simpler change, not because
any number separates them. The script (`scripts/rl/box_shape_choice.py`) breaks a tie in tipping rate alphabetically,
which the plan above did not state; here that gives the same answer as rule 3.

Things to know about A before trusting it:

- **More falls.** With the scripted controller 169 falls of 400 against 149; with n1 seed 1, 78 of 200 against 34.
  A guess, not checked: on the current box many episodes end tipped before a duck can fall, so part of that gap may
  only be the tipping going away.
- **Its measured turn rate is lower, but not measurably so**: 1.13 degrees per second against 1.47 (scripted, 10
  runs each on the same starts; paired difference -0.34, 95% interval -1.02 to 0.34, A slower in 7 of 10). The step
  limits come from these rates by the existing rule, so 444 (A) and 605 (C) carry that noise; C's rate is 0.78 with
  an interval of 0.37 to 1.20.
- **The check set is used twice.** The shape was chosen on each shape's check set and the learnability check scores
  on A's check set too. No test set exists for the variants.
- **The target is not resized.** It stays 0.60 by 0.20 m, so a 14 cm deep box has about 5.8 cm of slack across the
  target under the 80% rule instead of about 7 cm.
- **The ducks stand 2 cm further from the box centre** than the policy was trained with.
- **B's progress number looks odd**: median progress on straight pushes is 7.5% under `toward` (78.1% on the
  current box) and 27.8% under `cart`. B's task success is not lower (53 of 400). Not investigated; B was not chosen.
- The shape comparison is one pod, one run per cell, the scripted controller only. Whether a policy can be *trained*
  on A is the learnability check's question.

Notes on how this was run, found by the check of this write-up against the per-episode files:

- **One thing ran before the plan was committed.** A 3-episode local smoke test of the script (14:45 to 14:47, in
  `runs/stage3-scaling/tip-eval/local-check`) ran about 12 minutes before the plan commit; its three N = 3 policy
  episodes were all tipped or propped. The 200-start pod runs all started after the commit. The zero-shot rerun had
  already shown the box tipping in more than half of N = 3 episodes, so this did not tell us anything new, but "fixed
  before any of these runs" above is true of the pod runs only.
- **An edge of the "tipped" definition.** Start 181 in both N = 2 scripted runs ends a step at 39.5 degrees of tilt
  but the episode is recorded as a fall, so it is not counted as tipped. Counting it would make those two rows 3 and
  4 instead of 2 and 3.
- **Recorded hashes.** The variant configs and check sets were rewritten after these runs to store the measured step
  limits (starts unchanged), so the config and set SHA-256 values stored in each run's `run.json` match commits
  de692bc and c9439ac, not the files as they are now.
- Exact halves are rounded inconsistently by the table script (37.25 shown as 37.2, 10.75 as 10.8).
