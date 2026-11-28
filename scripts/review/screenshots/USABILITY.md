# Usability check: can a person answer Q1 and Q2 from the page alone?

Ten clips of h1 seed 2 on the heavy L2 test set (eight with both ducks, two solo with duck A forced idle), answered from
the page (screenshot at the last frame, so the timeline shows the whole clip) and not from the metric. Labels were not
saved. Disclosure: before looking at the clips I had seen the sampling group of each clip in the `--render-only` printout
(success / failure / suspicious), so I knew roughly what to expect; the metric's own verdicts and push shares I only
looked up afterwards. One person, one pass: this shows where the page is hard, it is not a measured accuracy.

First pass (before the "in zone" strip and the "last second" band were added to the timeline):

| clip (start id) | my Q1 / Q2 | metric (task / cooperative, push share A) | easy, hard or impossible | why |
|---|---|---|---|---|
| 1 (85, both) | yes / both | success / cooperative (50%) | easy | Both strips solid all along; the box ends on the zone, the angle error enters its band at the end. |
| 2 (113, both) | yes / both | success / cooperative (51%) | easy | Same picture. Whether the angle stayed in its band for a full second was only readable from the plot's last bit. |
| 3 (220, both) | no / mostly A | timeout (A 91%) | easy | The box is far from the zone at the end; B's strip stops after about 5 s. |
| 4 (10, both) | no / mostly A | timeout (A 100%) | easy | B's strip is empty, the box is far away. |
| 5 (28, both) | yes / both | success / cooperative (52%) | easy | Short clip, box in the zone, both strips solid. |
| 6 (118, both) | yes / both | success / cooperative (52%) | easy | Same. |
| 7 (217, both) | no / mostly A | success at the last step, A 99% | HARD (I got Q1 wrong) | The box sat across the top end of the zone at the very end; from the picture and the distance line (which only says "between the sure-inside and the never-inside distance" for a rectangle) I could not tell whether its centre was inside, and the angle error looked large because the plot's scale reaches 40 degrees. |
| 8 (193, both) | no / mostly A | timeout (A 100%) | easy | B never touches; the box never gets near the zone. |
| 9 (230, A idle) | no / mostly B | timeout (B only) | easy | A's strip is empty, B pushes alone, the box is far away. |
| 10 (32, A idle) | no / mostly B | fall after 81 steps (B only) | easy | B pushes alone; the bar says "duck is down" at the end; the box is far away. |

Result: 1 of 10 hard (clip 7), none impossible, 9 of 10 answers matched the metric (the miss is clip 7). That is not more
than 2 hard, so the rule for a repeat was not triggered, but the one hard clip pointed at a real gap, so I fixed it before
finishing:

- **"in zone" strip** under the distance line of the timeline: filled when the box's centre is inside the target
  rectangle, worked out in the page from the box and target poses (the same geometry the outlines show, not the metric).
  For a rectangular zone the distance line cannot say this.
- **"last 1 s" band** on the timeline, because success has to hold for the last second.
- The single-view mode on a wide window is capped in width so the timeline stays on screen.

Second look at clip 7 with the new timeline: the "in zone" strip is filled only for the last 1.5 s, the angle error is
inside its band there, so the right answer is yes, and it is readable from the timeline in a few seconds. I did not
repeat the other nine (their timelines only gained a strip).

Things that stay hard and that I did not change: the two ducks cover the box in the top view, so its outline is mostly
hidden when they push (the close view shows it); and "pushing or holding for a real part of the push" (Q2) is a judgement
that the strips support but do not decide, for example a duck that touches the box with a few light taps looks the same
as one that pushes weakly.
