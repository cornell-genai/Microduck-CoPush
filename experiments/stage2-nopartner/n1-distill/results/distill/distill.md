# Distillation: per-duck teacher (partner in view) -> per-duck policies n1

Teacher `runs/d2-heavybox-h3/s1/best.zip` on 600 training episodes (random starts of `experiments/stage2-nopartner/n1-distill/config.yaml`; 50% with action noise sd 0.15), 53671 sim steps = 107342 per-duck samples, then 3 DAgger round(s) of 200 episodes. Copy quality on 100 held-out episodes (9440 steps, teacher driving). Each student view is stacked over 4 step(s).

## How closely each copies the teacher (held-out episodes)

| variant | inputs | round | samples | R2 forward speed | R2 turn rate | mean abs error speed (m/s) | mean abs error turn (rad/s) |
|---|---|---|---|---|---|---|---|
| n1 | 60 | BC | 107342 | 0.958 | 0.849 | 0.004 | 0.302 |
| n1 | 60 | DAgger 1 | 145274 | 0.966 | 0.868 | 0.004 | 0.271 |
| n1 | 60 | DAgger 2 | 182826 | 0.966 | 0.875 | 0.004 | 0.253 |
| n1 | 60 | DAgger 3 | 218504 | 0.966 | 0.871 | 0.003 | 0.264 |

R2 = 1 means a perfect copy, 0 means no better than always giving the average command. Speed is in [0, 0.3] m/s and turn rate in [-1.5, 1.5] rad/s.

Outputs: `runs/stage2-nopartner-n1/distill/n1.zip` (sha256 8d4be79d96d5).

Wall time 8.5 min.
