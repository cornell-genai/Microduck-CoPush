# Why the open-loop speeds recorded on 2026-12-30 do not repeat

Found 2026-12-31 on the Mac (macOS 27.2.1 arm64, python 3.12.4, mujoco 3.10.0, numpy 2.4.1, onnxruntime 1.24.4,
torch 2.9.1: the same versions the recorded files name).

## What was seen

The same open-loop run (same N, mass, mode, seed and box pose, 50 control steps) gives a different speed today than the
per-run record behind `experiments/stage3-scaling/results/speeds_n{N}.json` (the caches
`runs/stage3-scaling/speed_n{N}.json`, written 13:16 to 13:36 on 2026-12-30). The travel differs from the first control
step. Example: N = 4, 1.80 kg, all ducks, seed 0: recorded 0.006854 m per step, today 0.006599.

## The cause

`scripts/rl/scaling_setup.py speed` builds one simulator per worker at the box mass in the N config and sets each
run's mass at reset (`copush/env.py`, `options["mass"]`, which calls `set_box_mass` in `copush/sim.py`).
`set_box_mass` changes the box's `body_mass` and `body_inertia`. It does not recompute the weights MuJoCo derives from
the masses when it compiles the model (`body_invweight0` and the related fields, which the contact solver uses). So a
box set to 1.80 kg in a simulator built at 1.40 kg keeps an inverse weight of 0.7143 (1 / 1.40) instead of 0.5556
(1 / 1.80), and the same run gives a different speed.

When the speeds were measured, the N configs held other masses than they do now (the final masses were chosen from
those speeds and written into the configs afterwards; the first commit of the configs, 35fa5ca at 14:08, already has
the final masses, so the earlier ones are not in git). Building the simulator at the mass below, with today's code and
libraries, reproduces the recorded run exactly: the whole 50-step travel curve is identical.

| N | simulator built at, 2026-12-30 | config mass today | run (all ducks, seed 0) | recorded (m per step) | today, built at the config mass |
|---|---|---|---|---|---|
| 1 | 0.30 kg | 0.45 kg | 0.45 kg | 0.008793 | 0.006961 |
| 2 | 0.60 kg | 0.60 kg | 0.60 kg | 0.006902 | 0.006902 (identical) |
| 3 | 1.00 kg | 1.20 kg | 1.20 kg | 0.007630 | 0.007666 |
| 4 | 1.40 kg | 1.80 kg | 1.80 kg | 0.006854 | 0.006599 |
| 5 | 1.80 kg | 2.70 kg | 2.70 kg | 0.004185 | 0.003561 |

More runs at N = 4, each identical to the record when built at 1.40 kg and different when built at 1.80 kg:

| run (mass, mode, seed) | recorded | built at 1.40 kg | built at 1.80 kg |
|---|---|---|---|
| 1.80 kg, all, 0 | 0.006854 | 0.006854 | 0.006599 |
| 1.80 kg, all, 1 | 0.005715 | 0.005715 | 0.005882 |
| 1.80 kg, duck D held, 0 | 0.002259 | 0.002259 | 0.003102 |
| 2.20 kg, duck B held, 3 | 0.001390 | 0.001390 | 0.001091 |
| 1.40 kg, all, 2 | 0.009832 | 0.009832 | 0.009689 |

At N = 2 a second run (0.60 kg, duck A held, seed 1) is also identical to its record (0.003738).

Other build masses were tried and do not reproduce the record: N = 4 at 0.60 and 1.20 kg; N = 5 at 1.75, 2.00, 2.10,
2.40 kg; N = 3 at 0.80, 0.90, 1.05, 1.10 kg; N = 1 at 0.15, 0.20, 0.35, 0.40, 0.60 kg.

## What it means

- N = 2 is unaffected: its simulator was built at 0.60 kg and run at 0.60 kg.
- At N = 1, 3, 4 and 5 every recorded speed except the row at the build mass of the time was measured on a box whose
  compiled weights belonged to another mass. The masses and step limits in the configs were chosen from those speeds.
  A training or test episode does not set another mass, so it runs at the mass its simulator is built at; the speed
  that describes the task is the one measured with the simulator built at that mass.
- `openloop_mixed_build.md` (the first pod output) has the same mix in its Design 2 rows. `scripts/rl/box_design.py`
  now builds every simulator at the run's mass and checks it; `openloop.md` has the step limits from those speeds.
- Not tested: whether other work that sets the box mass per episode (a mass range in training) is affected in a way
  that matters. The mechanism applies to any mass set after the build.

## Ruled out

- Code changes since the speeds were committed: commit 35fa5ca exported to a scratch folder gives today's 0.006599.
- Library and macOS versions: the recorded machine fields equal today's.
- Run order inside a worker: the same run repeated straight away, and after a run at another mass, is identical.

## What was and was not checked

- One run per N (all ducks, seed 0) at N = 1, 3 and 5; five runs at N = 4; two at N = 2. Not every cached run.
- The walking policy files in `data/policies` were not hashed against `policies/manifest.json` (their folders are
  dated 2026-11-02); the exact reproduction with today's files makes a change unlikely.
- The N configs as they were at cache time were not recovered; the build masses are inferred from the reproduction.
- Only on the Mac. The pod was not used for this.

## How to redo it

From the repo root, with a scratch file `match.py` holding the lines below (it reads the cache and writes nothing):

```python
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "scripts", "rl"))
import scaling_setup as S
n = int(sys.argv[1])                                   # args: N  build masses (comma list, "cfg" = the config's)  runs as mass:mode:seed
cache = S.read_json(f"runs/stage3-scaling/speed_n{n}.json")
n_cfg = S.n_cfg
for build in sys.argv[2].split(","):
    mass = None if build == "cfg" else float(build)
    S.n_cfg = lambda n_, mass=None, _m=mass, **kw: n_cfg(n_, mass=_m, **kw)   # build the simulator at this mass
    S._speed_init(n, 50, "clean")
    for run in sys.argv[3:]:
        m, mode, seed = run.split(":")
        r = S._speed_job((float(m), mode, int(seed), 50))
        c = cache[f"{float(m):.3f}|{mode}|{seed}"]
        sim = S._W["env"].sim
        print(n, "built at", build, run, r["speed_m_step"], "recorded", c["speed_m_step"],
              "identical", r["travel_by_step"] == c["travel_by_step"], "invweight0", sim.m.body_invweight0[sim.box_body][0])
    S._W["env"].close()
```

Commands run (one worker, memory checked first with `sh scripts/guard/memcheck.sh`; logs in `runs/speed_cause_*.log`):

```
MEMGUARD=off COPUSH_MEM_LIMIT_GB=0 scripts/rl.sh match.py 4 cfg,1.4 1.8:all:0 1.8:all:1 1.8:hold_d:0 2.2:hold_b:3 1.4:all:2
MEMGUARD=off COPUSH_MEM_LIMIT_GB=0 scripts/rl.sh match.py 5 cfg,1.75,1.8,2.0,2.1,2.4 2.7:all:0
MEMGUARD=off COPUSH_MEM_LIMIT_GB=0 scripts/rl.sh match.py 3 cfg,1.05,0.8,0.9,1.0,1.1 1.2:all:0
MEMGUARD=off COPUSH_MEM_LIMIT_GB=0 scripts/rl.sh match.py 1 cfg,0.35,0.15,0.2,0.3,0.4,0.6 0.45:all:0
MEMGUARD=off COPUSH_MEM_LIMIT_GB=0 scripts/rl.sh match.py 2 cfg 0.6:all:0 0.6:hold_a:1
```

The N = 4 build masses 0.60 and 1.20 kg were tried with a one-run variant of the same script. The cache files are in
the git-ignored `runs/` folder of the Mac's main checkout, so the comparison needs that machine's `runs/`.
