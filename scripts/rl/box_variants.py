#!/usr/bin/env python3
"""Box-shape variants at N = 3 (three ducks): the compiled box, the check sets, the sizing and the step limit.

The current N = 3 box (0.90 kg, 0.48 m long, 0.10 m deep, 0.09 m tall) is propped at 30 degrees in more than half of
the episodes (experiments/stage3-scaling/box-design/TIPPING.md). Three variants keep the mass and the length:

    a   14 cm deep instead of 10; the ducks start the same 4.5 cm behind the rear face
    b   10 cm deep, centre of mass 2.5 cm lower (a weighted bottom, copush.sim.box_ballast)
    c   both

Their configs are experiments/stage3-scaling/configs/variants/n3-{a,b,c}.yaml; `current` below is n3.yaml, the control.
Nothing changes at N = 1, 2, 4 or 5, and nothing is trained here.

    scripts/rl.sh scripts/rl/box_variants.py model                            # the box of each variant, from the compiled model
    scripts/rl.sh scripts/rl/box_variants.py sets --workers 1                 # the variant check sets (existing builder and touch check)
    scripts/rl.sh scripts/rl/box_variants.py size --workers 14 --tag pod      # speed, turn rate and step limit (a cloud pod)
    scripts/rl.sh scripts/rl/box_variants.py size --dry-run --runs 1 --seconds 2 --variants current c   # mechanics only
    scripts/rl.sh scripts/rl/box_variants.py writelimit                       # the measured limits into the variant configs
    scripts/rl.sh scripts/rl/box_variants.py smoke                            # a few steps of each controller per variant

size measures, per variant, with the simulator BUILT at that shape and mass (a worker builds its simulator from the
variant's config and checks the compiled box against the config before and after every run; nothing is set at reset):
  * the open-loop straight-push speed: scaling_setup._speed_job unchanged (every duck at full forward command, which
    is 0.30 m/s, no turn, 10 s, run s from box pose s of the check pose pool with seed s, ducks docked without
    noise), 10 runs, all ducks pushing. This is the protocol behind the current limit's 10.45 mm per step.
  * the scripted turn rate: box_turn_rate._job unchanged (copush/scripted_push.py with steer `toward`, 10 s, from the
    first 10 starts by id of the CURRENT N = 3 check set whose turn needed is above +45 degrees, clean duck starts,
    seed = episode_seed0 + id). Every variant and the control use the same starts.
  * the step limit: scaling_setup.turn_limit, ceil(1.3 x (p90 entry / speed + p90 turn needed / (turn rate x 0.2))),
    with the same p90 inputs as the current N = 3 limit (the N = 3 clean test set; the target is unchanged).
The control (`current`) repeats the two measurements on the box in use; on the machine type that made
experiments/stage3-scaling/results/limits_constant_load.json it should give the recorded runs again, and the output
says run by run whether it does.

Writes: one cache record per run under runs/stage3-scaling/box-variants/<tag>/ (a rerun skips finished runs),
experiments/stage3-scaling/box-design/results/variants_sizing.json and .md (size), variants_sets.json (sets), the
variant check sets under experiments/test_sets/variants/ (sets) and, with writelimit, the step limit in the variant
configs and their check sets. It never writes the Stage 3 setup's own configs, sets or results.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import re
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scaling_setup as S  # noqa: E402  (sets the repo root as the working directory and on sys.path)
import box_design as B  # noqa: E402
import box_turn_rate as T  # noqa: E402

N = 3
VARIANTS = ("current", "a", "b", "c")
NEW = ("a", "b", "c")
CONFIG = {"current": S.CFG[N], **{v: f"{S.E}/configs/variants/n3-{v}.yaml" for v in NEW}}
CHECK_SET = {"current": S.SETS["checks"].format(n=N), **{v: f"experiments/test_sets/variants/stage3_n3{v}_checks.json" for v in NEW}}
WHAT = {"current": "the box in use (the control)", "a": "14 cm deep", "b": "centre of mass 2.5 cm lower", "c": "14 cm deep and centre of mass 2.5 cm lower"}
RUN_ROOT = f"{S.RUN}/box-variants"
DEFAULT_OUT = f"{S.E}/box-design/results/variants_sizing.json"
SETS_OUT = f"{S.E}/box-design/results/variants_sets.json"
STEER = S.TURN_STEER                                       # "toward": the steering sign the step limit uses
G = 9.81
_W: dict = {}


# ── a variant's config and environment ───────────────────────────────────────

def variant_cfg(v: str, noise=None, max_steps=None, extra=None) -> dict:
    """The resolved config of a variant ("current", "a", "b" or "c"), through scaling_setup.n_cfg (so with the
    stand-still action on, as every Stage 3 script runs). noise: S.CLEAN_NOISE or S.L2_NOISE (None keeps the
    config's, which is L2); extra: more overrides, for example {"obs": {"history_steps": 4}} for the Stage 2 student."""
    return S.n_cfg(N, noise=noise, max_steps=max_steps, extra=extra, config=CONFIG[v])


def variant_env(v: str, noise=None, max_steps=None, extra=None, split: str = "eval"):
    """A CoPushEnv built at the variant's shape and mass."""
    from copush.env import CoPushEnv
    return CoPushEnv(variant_cfg(v, noise=noise, max_steps=max_steps, extra=extra), split=split)


# ── the box a config asks for, and the box in a compiled model ───────────────

def expected_shape(cfg: dict) -> dict:
    """What the compiled box must be for a resolved config: size, mass, centre of mass and inertia (a uniform box, or
    copush.sim.box_ballast with a weighted bottom), and where the ducks start."""
    from copush.sim import box_ballast, box_com_offset, box_half
    L, D, H = (2 * h for h in box_half(cfg))
    m, dz = float(cfg["box"]["mass"]), box_com_offset(cfg)
    if dz:
        bal = box_ballast((L, D, H), m, dz)
        inertia, plate = list(bal["inertia"]), {k: bal[k] for k in ("plate_mass_fraction", "plate_mass_kg", "shell_mass_kg", "plate_height_m")}
    else:
        inertia, plate = [m / 12 * (D * D + H * H), m / 12 * (L * L + H * H), m / 12 * (L * L + D * D)], None
    setback = float(cfg["env"]["contact_setback"])
    return {"size_m": [L, D, H], "mass_kg": m, "com_offset_z_m": dz, "com_height_m": H / 2 + dz, "inertia_kg_m2": inertia,
            "weighted_bottom": plate, "contact_setback_m": setback, "start_behind_rear_face_m": setback - D / 2,
            "target_size_m": list(cfg["target"]["size"]), "step_limit": int(cfg["env"]["max_steps"])}


def compiled_model(cfg: dict):
    """The model CoPushSim compiles for a config (the world, the actuator conversion, compile), without loading the
    walking policies: enough to read the box, and much lighter than a simulator."""
    import copy
    from copush import sim as SIM
    cfg = copy.deepcopy(cfg)
    ducks = SIM.duck_names(SIM.n_ducks(cfg))
    SIM.fill_duck_entries(cfg, ducks)
    ip = SIM._IP
    bam = ip.load_bam_model(ip.BAM_KP_FW, cfg["actuator"]["vin"], None)
    spec = SIM.build_spec(cfg, ducks)
    SIM._bam_convert(spec, bam)
    return spec.compile()


def compiled_shape(model) -> dict:
    """The box as the compiled model has it."""
    import mujoco
    b = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "box")
    g = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "box_geom")
    H = 2 * float(model.geom_size[g][2])
    return {"size_m": [2 * float(x) for x in model.geom_size[g]], "mass_kg": float(model.body_mass[b]),
            "com_offset_z_m": float(model.body_ipos[b][2]), "com_offset_xy_m": [float(x) for x in model.body_ipos[b][:2]],
            "com_height_m": H / 2 + float(model.body_ipos[b][2]), "inertia_kg_m2": [float(x) for x in model.body_inertia[b]],
            "inertial_frame_quat": [float(x) for x in model.body_iquat[b]],
            "inverse_weight_times_mass": float(model.body_invweight0[b][0]) * float(model.body_mass[b]),
            "friction": float(model.geom_friction[g][0]),
            "geoms_on_the_box_body": int(sum(1 for i in range(model.ngeom) if int(model.geom_bodyid[i]) == b))}


def shape_errors(got: dict, want: dict) -> list:
    """Every way a compiled box differs from the one its config asks for (an empty list when it is that box)."""
    bad = []
    close = lambda a, b, tol=1e-9: abs(a - b) <= tol                        # noqa: E731
    for i, name in enumerate(("length", "depth", "height")):
        if not close(got["size_m"][i], want["size_m"][i]):
            bad.append(f"{name} {got['size_m'][i]} m, not {want['size_m'][i]}")
    if not close(got["mass_kg"], want["mass_kg"]):
        bad.append(f"mass {got['mass_kg']} kg, not {want['mass_kg']}")
    if not close(got["com_offset_z_m"], want["com_offset_z_m"]) or max(abs(x) for x in got["com_offset_xy_m"]) > 1e-12:
        bad.append(f"centre of mass offset {got['com_offset_xy_m']} / {got['com_offset_z_m']} m, not 0, 0 / {want['com_offset_z_m']}")
    if any(not close(a, b, 1e-9 * max(1.0, abs(b)) + 1e-12) for a, b in zip(got["inertia_kg_m2"], want["inertia_kg_m2"])):
        bad.append(f"inertia {got['inertia_kg_m2']}, not {want['inertia_kg_m2']}")
    if not close(got["inertial_frame_quat"][0], 1.0, 1e-12):
        bad.append(f"inertial frame turned ({got['inertial_frame_quat']})")
    if not close(got["inverse_weight_times_mass"], 1.0, 1e-6):
        bad.append(f"compiled inverse weight x mass is {got['inverse_weight_times_mass']}, not 1: not built at this mass")
    if got["geoms_on_the_box_body"] != 1:
        bad.append(f"{got['geoms_on_the_box_body']} geoms on the box body, not 1")
    return bad


def check_built(model, cfg: dict) -> dict:
    """Stop when a compiled model's box is not the box of its config. Returns the compiled numbers."""
    got = compiled_shape(model)
    bad = shape_errors(got, expected_shape(cfg))
    if bad:
        raise RuntimeError("the simulator was not built at the variant's shape and mass: " + "; ".join(bad))
    return got


def statics(shape: dict, push_height_m=None) -> dict:
    """Hand statics from a box's numbers (formulas, NOT simulator measurements): how hard a level push at the top
    rear edge must be before the box starts to roll onto its front bottom edge, the force that slides it, the push
    height above which it rolls before it slides, how hard it falls back once tilted, and where it falls over."""
    L, D, H = shape["size_m"]
    m, z, mu = shape["mass_kg"], shape["com_height_m"], shape.get("friction", 1.0)
    h = H if push_height_m is None else push_height_m
    lever = lambda deg: (D / 2) * math.cos(math.radians(deg)) - z * math.sin(math.radians(deg))      # noqa: E731
    height = lambda deg: (D / 2) * math.sin(math.radians(deg)) + z * math.cos(math.radians(deg))     # noqa: E731
    return {"note": "hand formulas on the compiled numbers, not measurements",
            "slide_force_n": mu * m * G, "push_at_top_edge_to_start_rolling_n": m * G * (D / 2) / h,
            "push_height_above_which_it_rolls_before_sliding_m": D / (2 * mu),
            "restoring_moment_flat_n_m": m * G * lever(0), "restoring_moment_at_30_deg_n_m": m * G * lever(30),
            "work_to_reach_30_deg_j": m * G * (height(30) - z), "falls_over_past_deg": math.degrees(math.atan2(D / 2, z)),
            "inertia_about_the_front_bottom_edge_kg_m2": shape["inertia_kg_m2"][0] + m * ((D / 2) ** 2 + z ** 2)}


def model_block(v: str) -> dict:
    """One variant: the box its config asks for, the box the compiled model has (they must agree), hand statics."""
    cfg = variant_cfg(v)
    model = compiled_model(cfg)
    got = check_built(model, cfg)
    del model
    want = expected_shape(cfg)
    return {"variant": v, "what": WHAT[v], "config": CONFIG[v], "compiled": got, "config_asks_for": want,
            "contact_setback_m": want["contact_setback_m"], "start_behind_rear_face_m": want["start_behind_rear_face_m"],
            "target_size_m": want["target_size_m"], "step_limit_in_config": want["step_limit"],
            "weighted_bottom": want["weighted_bottom"], "statics": statics(got)}


# ── the starts: where the ducks stand on a variant ───────────────────────────

def _inside(p, centre, yaw_deg, size, margin=0.0) -> bool:
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    dx, dy = p[0] - centre[0], p[1] - centre[1]
    return abs(c * dx + s * dy) <= size[0] / 2 + margin and abs(-s * dx + c * dy) <= size[1] / 2 + margin


def start_geometry(cfg: dict, starts: list, target: dict) -> dict:
    """Where the ducks stand at every start (clean docking, copush.env.docking_spots): how far each duck's centre is
    behind the box's rear face, and whether a duck's centre is inside the box or inside the target. No simulator."""
    from copush.env import docking_spots
    from copush.sim import box_half
    L, D = 2 * box_half(cfg)[0], 2 * box_half(cfg)[1]
    e = cfg["env"]
    gaps, in_box, in_target, spots_by_id = [], [], [], {}
    for s in starts:
        spots = docking_spots(s, target, e["contact_setback"], e["contact_spacing"], None, n=e["n_ducks"], max_offset=L / 2)
        spots_by_id[s["id"]] = spots
        b = math.radians(s["yaw"])
        nrm = (-math.sin(b), math.cos(b))
        for duck, (x, y, _yaw) in spots.items():
            behind = abs((x - s["x"]) * nrm[0] + (y - s["y"]) * nrm[1]) - D / 2      # from the duck's centre to the rear face
            gaps.append(behind)
            if _inside((x, y), (s["x"], s["y"]), s["yaw"], (L, D)):
                in_box.append([s["id"], duck])
            if _inside((x, y), (target["x"], target["y"]), target["yaw"], target["size"]):
                in_target.append([s["id"], duck])
    return {"starts": len(starts), "behind_rear_face_m": {"min": min(gaps), "max": max(gaps)},
            "duck_centres_inside_the_box": in_box, "duck_centres_inside_the_target": in_target, "spots": spots_by_id}


def same_poses(a: list, b: list) -> dict:
    """Do two start lists hold the same ids in the same order with the same box poses?"""
    keys = ("id", "x", "y", "yaw", "dx", "dy", "dyaw")
    diff = [[x.get("id"), y.get("id")] for x, y in zip(a, b) if any(x.get(k) != y.get(k) for k in keys)]
    return {"n": [len(a), len(b)], "identical": len(a) == len(b) and not diff, "differing": diff[:20]}


# ── the step limit's fixed inputs ────────────────────────────────────────────

def p90_inputs() -> dict:
    """The p90 entry distance and p90 turn needed of the current N = 3 limit, computed exactly as
    scaling_setup.cmd_turnlimit does (the N = 3 clean test set, n3.yaml's target), with the recorded row beside them."""
    from copush.angles import turn_needed_deg
    from copush.experiments import load_stage, target_entry_m
    clean = S.read_json(S.SETS["clean"].format(n=N))
    cfg = load_stage(S.CFG[N])[1]
    tg = dict(cfg["layouts"][cfg["env"]["layout"]]["target"])
    e90 = S.quantile([target_entry_m(s, tg, cfg["target"]["size"]) for s in clean["starts"]], 0.90)
    t90 = S.quantile([abs(turn_needed_deg(s, clean["target"])) for s in clean["starts"]], 0.90)
    row = next(r for r in S.read_json(S.TURN_LIMITS_FILE)["rows"] if r["n"] == N)
    if round(e90, 4) != row["entry_p90_m"] or round(t90, 3) != row["turn_p90_deg"]:
        raise RuntimeError(f"p90 inputs {e90}, {t90} are not the recorded ones ({row['entry_p90_m']}, {row['turn_p90_deg']})")
    return {"entry_p90_m": e90, "turn_p90_deg": t90, "from": S.SETS["clean"].format(n=N), "recorded_row": row}


def recorded_control() -> dict:
    """The runs behind the current N = 3 limit (read only): 10 open-loop speeds and 10 turn rates at 0.90 kg."""
    ol, tr = S.read_json(S.OPENLOOP_FILE), S.read_json(S.TURN_RATE_FILE)
    mass = S.LOAD_PER_DUCK_KG * N
    oc = next(c for c in ol["cells"] if c["n"] == N and abs(c["mass_kg"] - mass) < 1e-9 and c["mode"] == "all")
    tc = next(c for c in tr["cells"] if c["n"] == N and abs(c["mass_kg"] - mass) < 1e-9 and c["steer"] == STEER)
    row = next(r for r in S.read_json(S.TURN_LIMITS_FILE)["rows"] if r["n"] == N)
    return {"speed_m_step_mean": row["speed_all_m_step"], "turn_rate_deg_s_mean": row["turn_rate_deg_s"], "step_limit": row["step_limit"],
            "speed_m_step_runs": oc["speed_m_step_runs"], "turn_rate_deg_s_runs": tc["rate_deg_s_runs"],
            "turn_start_ids": tr["per_n"][str(N)]["start_ids"], "machine_openloop": ol["machine"], "machine_turn_rate": tr["machine"],
            "seconds": ol["seconds"], "files": [S.OPENLOOP_FILE, S.TURN_RATE_FILE, S.TURN_LIMITS_FILE]}


# ── where things are written ─────────────────────────────────────────────────

def plan(args) -> dict:
    dry = bool(args.dry_run)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.tag) or ".." in args.tag:
        sys.exit(f"--tag is a folder name (letters, digits, _ . -), got {args.tag!r}")
    tag = f"{args.tag}-dry" if dry else args.tag
    cache = f"{RUN_ROOT}/{tag}"
    out = f"{cache}/variants_sizing.json" if dry else args.out
    return {"dry_run": dry, "tag": tag, "variants": [v for v in VARIANTS if v in args.variants], "runs": int(args.runs),
            "cache_dir": cache, "out_json": out, "out_md": os.path.splitext(out)[0] + ".md"}


def run_file(cache_dir: str, v: str, kind: str, key, steps: int) -> str:
    """One record per run: kind "openloop" with a seed, or "turn" with a start id."""
    name = f"openloop_all_s{key}" if kind == "openloop" else f"turn_{STEER}_id{key}"
    return f"{cache_dir}/{v}_{name}_t{steps}.json"


# ── the runs ─────────────────────────────────────────────────────────────────

def _init(v, steps):
    import torch
    torch.set_num_threads(1)
    S._speed_init(N, steps, "clean")
    T._W.clear()
    _W.clear()
    _W.update(variant=v, steps=steps, env=None)


def _worker_env():
    """This worker's simulator, built once from the variant's config (its shape and mass) and handed to the two
    existing run functions, which build one of their own only when they have none."""
    if _W["env"] is None:
        v, steps = _W["variant"], _W["steps"]
        cfg = variant_cfg(v, noise=S.CLEAN_NOISE, max_steps=steps)
        from copush.env import CoPushEnv
        env = CoPushEnv(cfg, split="eval")
        _W.update(env=env, cfg=cfg, mass=float(cfg["box"]["mass"]), built=check_built(env.sim.m, cfg))
        S._W["env"] = env
        S._W["poses"] = S.read_json(S.POOL_FILE)["pools"]["checks"]["starts"]
        T._W.update(n=N, steps=steps, mass=_W["mass"], env=env, doc=S.read_json(CHECK_SET["current"]))
        _W["first"] = True
    return _W["env"]


def _job(job):
    """One run in a worker: ("openloop", seed) is scaling_setup._speed_job with every duck pushing, ("turn", start) is
    box_turn_rate._job with steer `toward`. The run functions are the existing ones, not copies; only the simulator
    they run in is built here, at the variant's shape."""
    t0 = time.time()
    env, v, steps, mass = _worker_env(), _W["variant"], _W["steps"], _W["mass"]
    if job[0] == "openloop":
        r = S._speed_job((mass, "all", int(job[1]), steps))
        key = int(job[1])
    else:
        r = T._job((mass, STEER, job[1]))
        key = job[1]["id"]
    if S._W["env"] is not env or T._W["env"] is not env:
        raise RuntimeError("a run function built its own simulator; the run was not made at the variant's shape")
    check_built(env.sim.m, _W["cfg"])                           # after the run too: its reset sets the mass again
    r.update(kind=job[0], key=key, variant=v, config=CONFIG[v], built=_W["built"], wall_s=round(time.time() - t0, 2),
             built_env=bool(_W.pop("first", False)))
    return r


def turn_starts(runs: int) -> dict:
    """The first `runs` starts by id of the CURRENT N = 3 check set whose turn needed is above +45 degrees."""
    doc = S.read_json(CHECK_SET["current"])
    every = T.pick_starts(doc["starts"], doc["target"], len(doc["starts"]))
    return {"starts": every[:runs], "available": len(every), "target": doc["target"], "set": CHECK_SET["current"]}


def measure(pl: dict, v: str, starts: list, steps: int, workers: int) -> list:
    """Every run of one variant: cached records made on this shape are read, the rest run in one pool."""
    from copush.memguard import cap_workers
    want = expected_shape(variant_cfg(v))
    done, todo = [], []
    for kind, keys in (("openloop", list(range(pl["runs"]))), ("turn", starts)):
        for k in keys:
            key = k if kind == "openloop" else k["id"]
            r = S.read_json(run_file(pl["cache_dir"], v, kind, key, steps))
            if r is not None and not shape_errors(r["built"], want):
                done.append(r)
            else:
                todo.append((kind, k))
    B.log(pl, f"variant {v} ({WHAT[v]}): {len(todo)} runs to do, {len(done)} cached ({pl['runs']} open-loop seeds, turn start ids "
              f"{[s['id'] for s in starts]}, {steps} steps)")
    t0 = time.time()
    if todo:
        w = max(1, min(cap_workers(workers), len(todo)))
        with Pool(w, initializer=_init, initargs=(v, steps)) as p:
            for i, r in enumerate(p.imap_unordered(_job, todo, chunksize=1), 1):
                S.write_json(run_file(pl["cache_dir"], v, r["kind"], r["key"], steps), r, indent=None)
                done.append(r)
                if i % 10 == 0 or i == len(todo):
                    B.log(pl, f"variant {v}: {i}/{len(todo)} runs, {time.time() - t0:.0f} s, last run {r['wall_s']:.1f} s")
    return done


# ── the summary ──────────────────────────────────────────────────────────────

def variant_summary(v: str, rs: list, p90: dict, runs: int, n_starts: int) -> dict:
    """One variant from its run records: speed, turn rate, the step limit the rule gives."""
    ol = sorted((r for r in rs if r["kind"] == "openloop"), key=lambda r: r["seed"])
    tn = sorted((r for r in rs if r["kind"] == "turn"), key=lambda r: r["id"])
    out = {"variant": v, "what": WHAT[v], "config": CONFIG[v], "complete": len(ol) == runs and len(tn) == n_starts,
           "openloop": None, "turn": None, "limit": None}
    if ol:
        c = B.cell_stats(ol)
        out["openloop"] = {**c, "speed_m_step_runs": [r["speed_m_step"] for r in ol], "seeds": [r["seed"] for r in ol]}
    if tn:
        c = T.cell_stats(tn)
        out["turn"] = {"steer": STEER, **c, "start_ids": [r["id"] for r in tn]}
    speed = out["openloop"] and out["openloop"]["speed_m_step_mean"]
    rate = out["turn"] and out["turn"]["rate_deg_s"]["mean"]
    if speed and rate is not None:
        if speed > 0 and rate > 0:
            out["limit"] = {"speed_m_step": speed, "turn_rate_deg_s": round(rate, 5), "entry_p90_m": round(p90["entry_p90_m"], 4),
                            "turn_p90_deg": round(p90["turn_p90_deg"], 3),
                            **S.turn_limit(speed, p90["entry_p90_m"], p90["turn_p90_deg"], rate)}
            out["limit"]["limit_s"] = round(out["limit"]["step_limit"] * 0.2, 1)
        else:
            out["limit"] = {"speed_m_step": speed, "turn_rate_deg_s": round(rate, 5), "step_limit": None,
                            "note": "no finite limit: the box does not move forward, or does not rotate toward the target"}
    return out


def control_check(cur: dict, rec: dict) -> dict:
    """The control against the recorded runs: the same run gives the same number on the machine type that recorded it."""
    out = {"recorded": {k: rec[k] for k in ("speed_m_step_mean", "turn_rate_deg_s_mean", "step_limit", "machine_openloop", "machine_turn_rate", "files")},
           "measured": None, "openloop_runs_identical": None, "turn_runs_identical": None, "reproduces": None}
    if not cur or not cur["openloop"] or not cur["turn"]:
        return out
    so, st = cur["openloop"], cur["turn"]
    same_o = [round(a, 6) == round(b, 6) for a, b in zip(so["speed_m_step_runs"], rec["speed_m_step_runs"])]
    same_t = [a == b for a, b in zip(st["rate_deg_s_runs"], rec["turn_rate_deg_s_runs"])]
    full = cur["complete"] and len(same_o) == len(rec["speed_m_step_runs"]) and st["start_ids"] == rec["turn_start_ids"]
    out.update(measured={"speed_m_step_mean": so["speed_m_step_mean"], "turn_rate_deg_s_mean": st["rate_deg_s"]["mean"],
                         "step_limit": cur["limit"] and cur["limit"]["step_limit"]},
               openloop_runs_identical=f"{sum(same_o)} of {len(same_o)}", turn_runs_identical=f"{sum(same_t)} of {len(same_t)}",
               same_runs_as_recorded=bool(full), reproduces=bool(full and all(same_o) and all(same_t)))
    return out


def summarize(pl: dict, records: dict, ts: dict, steps: int, seconds: float, workers: int, wall_s: float) -> dict:
    p90 = p90_inputs()
    rec = recorded_control()
    doc = {"created": str(dt.date.today()), "dry_run": pl["dry_run"], "tag": pl["tag"], "machine": S.machine(), "workers": workers,
           "cpu_count": os.cpu_count(), "n_ducks": N, "seconds": seconds, "steps": steps, "runs_per_cell": pl["runs"],
           "wall_s_this_invocation": round(wall_s, 1), "cache_dir": pl["cache_dir"],
           "built": "every run's simulator is built from the variant's config (shape and mass); the worker checks the compiled box "
                    "(size, mass, centre of mass, inertia, inverse weight) against the config before and after the run",
           "openloop_protocol": "scaling_setup._speed_job, all ducks: full forward command (0.30 m/s), no turn; run s uses seed s and box "
                                "pose s of the check pose pool, ducks docked without noise; speed = travel along the ducks' mean start "
                                "heading / steps run",
           "turn_protocol": f"box_turn_rate._job, steer {STEER}: the scripted push controller from the first starts by id of "
                            f"{CHECK_SET['current']} with turn needed above +{T.BIG_TURN_DEG:g} degrees, clean duck starts, seed = "
                            "episode_seed0 + id; rate = rotation toward at the end / the run's duration",
           "turn_starts": {"set": ts["set"], "ids": [s["id"] for s in ts["starts"]], "available": ts["available"]},
           "rule": "step_limit = ceil(1.3 x (p90 entry distance / speed + p90 turn needed / (turn rate x 0.2 s))), scaling_setup.turn_limit",
           "p90": {"entry_p90_m": round(p90["entry_p90_m"], 4), "turn_p90_deg": round(p90["turn_p90_deg"], 3), "from": p90["from"],
                   "note": "the same inputs as the current N = 3 limit; the target is the same for every variant"},
           "variants": {}, "not_measured": []}
    for v in VARIANTS:
        rs = records.get(v) or []
        if not rs:
            doc["not_measured"].append(v)
            continue
        s = variant_summary(v, rs, p90, pl["runs"], len(ts["starts"]))
        s["model"] = model_block(v)
        walls = [r["wall_s"] for r in rs if not r.get("built_env")]
        s["wall_s_per_run_mean"] = round(sum(walls) / len(walls), 2) if walls else None
        doc["variants"][v] = s
    doc["control"] = control_check(doc["variants"].get("current"), rec)
    return doc


def _f(x, fmt="{:.2f}", na="n/a") -> str:
    return na if x is None else fmt.format(x)


def markdown(doc: dict) -> str:
    m = doc["machine"]
    L = ["# Box-shape variants at N = 3: speed, turn rate and step limit", ""]
    if doc["dry_run"]:
        L += [f"**Dry run: {doc['runs_per_cell']} runs per cell, {doc['seconds']:g} s each. A mechanics check, not a result.**", ""]
    L += [f"Made {doc['created']} by `scripts/rl/box_variants.py size` (tag `{doc['tag']}`), {doc['runs_per_cell']} runs per cell, "
          f"{doc['seconds']:g} s ({doc['steps']} control steps) per run, {doc['workers']} workers.",
          f"Machine: {m.get('system')} ({m.get('machine')}), python {m.get('python')}, mujoco {m.get('mujoco')}, numpy {m.get('numpy')}, "
          f"onnxruntime {m.get('onnxruntime')}, torch {m.get('torch')}.", "",
          "Three ducks, 0.90 kg, 0.48 m long in every row. Every simulator is built from the variant's config; nothing is set at "
          "reset. `current` is the box in use, measured again as the control.", "",
          "## The box of each variant (from the compiled model)", "",
          "| variant | what | size (m): long, deep, tall | mass (kg) | centre of mass above the floor (m) | inertia about the long axis (kg m2) | "
          "about the depth axis | about the vertical | setback from the box centre (m) | duck start behind the rear face (m) | target (m) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v, s in doc["variants"].items():
        c, mb = s["model"]["compiled"], s["model"]
        L.append(f"| {v} | {s['what']} | {c['size_m'][0]:.2f}, {c['size_m'][1]:.2f}, {c['size_m'][2]:.2f} | {c['mass_kg']:.2f} | "
                 f"{c['com_height_m']:.3f} | {c['inertia_kg_m2'][0]:.5f} | {c['inertia_kg_m2'][1]:.5f} | {c['inertia_kg_m2'][2]:.5f} | "
                 f"{mb['contact_setback_m']:.3f} | {mb['start_behind_rear_face_m']:.3f} | {mb['target_size_m'][0]:.2f} x {mb['target_size_m'][1]:.2f} |")
    L += ["", "## Speed, turn rate and the step limit", "",
          f"`{doc['rule']}`, with p90 entry {doc['p90']['entry_p90_m']} m and p90 turn needed {doc['p90']['turn_p90_deg']:.1f} degrees "
          "(the inputs of the current N = 3 limit).", "",
          "| variant | runs | speed (mm per step) | sd | turn rate (degrees per second) | sd | 95% interval | rotated toward | straight steps | "
          "turning steps | step limit | straight only | limit in the config now | open-loop endings | turn endings | falls |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v, s in doc["variants"].items():
        o, t, lim = s["openloop"], s["turn"], s["limit"] or {}
        q = t["rate_deg_s"] if t else {}
        ci = "n/a" if not t or q["lo"] is None else f"{q['lo']:.2f} to {q['hi']:.2f}"
        ends = lambda c: "n/a" if not c else ", ".join(f"{k} {n}" for k, n in sorted(c["ended"].items()))      # noqa: E731
        toward = f"{t['runs_rotating_toward']} of {t['runs']}" if t else "n/a"
        L.append(f"| {v} | {o['runs'] if o else 0} + {t['runs'] if t else 0}{'' if s['complete'] else ' (incomplete)'} | "
                 f"{_f(o and o['speed_mm_step_mean'])} | {_f(o and o['speed_mm_step_sd'])} | {_f(q.get('mean'))} | {_f(q.get('sd'))} | {ci} | "
                 f"{toward} | {_f(lim.get('straight_steps'), '{:.1f}')} | "
                 f"{_f(lim.get('turning_steps'), '{:.1f}')} | {_f(lim.get('step_limit'), '{}', lim.get('note') or 'n/a')} | "
                 f"{_f(lim.get('step_limit_straight_only'), '{}')} | {s['model']['step_limit_in_config']} | {ends(o)} | {ends(t)} | "
                 f"{(o['falls'] if o else 0) + (t['falls'] if t else 0)} |")
    if doc["not_measured"]:
        L += ["", "Not measured under this tag: " + ", ".join(doc["not_measured"]) + "."]
    c = doc["control"]
    L += ["", "## The control against the recorded runs", ""]
    if c["measured"] is None:
        L += ["`current` was not measured under this tag."]
    else:
        r, g = c["recorded"], c["measured"]
        L += [f"Recorded ({', '.join(r['files'][:2])}; {r['machine_openloop'].get('system')}): speed {r['speed_m_step_mean'] * 1000:.2f} mm per step, "
              f"turn rate {r['turn_rate_deg_s_mean']:.2f} degrees per second, step limit {r['step_limit']}.",
              f"Measured here: speed {g['speed_m_step_mean'] * 1000:.2f} mm per step, turn rate {_f(g['turn_rate_deg_s_mean'])} degrees per second, "
              f"step limit {g['step_limit']}. Open-loop runs identical to the recorded ones: {c['openloop_runs_identical']}; turn runs: "
              f"{c['turn_runs_identical']}.",
              ("**The control reproduces the recorded runs exactly.**" if c["reproduces"] else
               "**The control does NOT reproduce the recorded runs** (another machine type, or fewer or shorter runs than the recorded 10 "
               "of 10 s): compare the variants with the control measured here, not with the recorded numbers.")]
    L += ["", "## Hand statics per variant (formulas on the compiled numbers, not measurements)", "",
          "| variant | force that slides the box (N) | level push at the top rear edge that starts it rolling (N) | push height above which it "
          "rolls before it slides (m) | restoring moment when flat (N m) | at 30 degrees (N m) | work to reach 30 degrees (J) | falls over "
          "past (degrees) |", "|---|---|---|---|---|---|---|---|"]
    for v, s in doc["variants"].items():
        x = s["model"]["statics"]
        L.append(f"| {v} | {x['slide_force_n']:.2f} | {x['push_at_top_edge_to_start_rolling_n']:.2f} | "
                 f"{x['push_height_above_which_it_rolls_before_sliding_m']:.3f} | {x['restoring_moment_flat_n_m']:.3f} | "
                 f"{x['restoring_moment_at_30_deg_n_m']:.3f} | {x['work_to_reach_30_deg_j']:.3f} | {x['falls_over_past_deg']:.1f} |")
    L.append("")
    return "\n".join(L)


# ── writing a measured limit into a variant config ───────────────────────────

def set_limit_text(text: str, limit: int, source: str) -> str:
    """A variant config's text with the step limit replaced in its three places (env.max_steps, scaling.step_limit,
    scaling.step_limit_source) and in the header's STEP LIMIT line. Anything else is left as written."""
    if '"' in source or "\n" in source:
        raise ValueError("the source text must be one line without double quotes")
    text, a = re.subn(r"(?m)^(\s+max_steps:\s*)\d+", lambda mo: f"{mo.group(1)}{limit}", text)
    text, b = re.subn(r"(?m)^(\s+step_limit:\s*)\d+", lambda mo: f"{mo.group(1)}{limit}", text)
    text, c = re.subn(r'(?m)^(\s+step_limit_source:\s*)".*"', lambda mo: f'{mo.group(1)}"{source}"', text)
    text, d = re.subn(r"(?m)^# STEP LIMIT:.*$", lambda mo: f"# STEP LIMIT: {limit}, {source}.", text)
    if (a, b, c, d) != (1, 1, 1, 1):
        raise ValueError(f"expected one max_steps, step_limit, step_limit_source and STEP LIMIT line, found {(a, b, c, d)}")
    return text


def cmd_writelimit(args) -> int:
    """The measured step limit of each variant into its config and its check set's recorded limit."""
    import json
    from copush.experiments import load_stage
    doc = S.read_json(args.sizing)
    if not doc:
        sys.exit(f"{args.sizing} is missing: run `size` first")
    if doc["dry_run"]:
        sys.exit(f"{args.sizing} is a dry run, not a measurement")
    ok = True
    for v in [x for x in NEW if x in args.variants]:
        s = doc["variants"].get(v)
        lim = s and s["limit"] and s["limit"].get("step_limit")
        if not s or not s["complete"] or lim is None:
            print(f"variant {v}: no limit to write ({'not measured' if not s else 'incomplete' if not s['complete'] else s['limit'].get('note')})")
            ok = False
            continue
        src = (f"measured on this box {doc['created']} (tag {doc['tag']}, {doc['machine'].get('machine')}): speed "
               f"{s['limit']['speed_m_step'] * 1000:.2f} mm per step, turn rate {s['limit']['turn_rate_deg_s']:.2f} degrees per second; "
               f"{os.path.basename(args.sizing)}")
        path = S.rp(CONFIG[v])
        old = open(path).read()
        new = set_limit_text(old, int(lim), src)
        print(f"variant {v}: step limit {lim} ({s['limit']['straight_steps']} straight + {s['limit']['turning_steps']} turning steps, x 1.3); "
              f"{CONFIG[v]} {'would change' if args.print_only else 'written'}")
        if args.print_only:
            continue
        with open(path, "w") as f:
            f.write(new)
        stage, cfg = load_stage(CONFIG[v])
        if cfg["env"]["max_steps"] != lim or stage["scaling"]["step_limit"] != lim:
            sys.exit(f"{CONFIG[v]} does not load with the limit {lim} after writing; check the file")
        chk = S.read_json(CHECK_SET[v])
        if chk:
            chk["max_steps"] = int(lim)
            chk["filter"]["step_limit"] = chk["filter"]["rule_step_limit"] = int(lim)
            chk["step_limit_written"] = {"date": str(dt.date.today()), "from": args.sizing, "was": 365,
                                         "note": "the set was built with the placeholder limit; the starts do not depend on the limit"}
            with open(S.rp(CHECK_SET[v]), "w") as f:
                json.dump(chk, f, indent=1)
            print(f"variant {v}: {CHECK_SET[v]} now records {lim}")
    return 0 if ok else 2


# ── the commands ─────────────────────────────────────────────────────────────

def cmd_model(args) -> int:
    rows = [model_block(v) for v in VARIANTS if v in args.variants]
    print("| variant | size (m) | mass (kg) | centre of mass above the floor (m) | inertia: long axis, depth axis, vertical (kg m2) | "
          "setback (m) | behind the rear face (m) | target (m) | weighted bottom |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        c, wb = r["compiled"], r["weighted_bottom"]
        plate = "none" if not wb else (f"plate {wb['plate_height_m'] * 100:.1f} cm thick holding {100 * wb['plate_mass_fraction']:.1f}% "
                                       f"({wb['plate_mass_kg']:.3f} kg), shell {wb['shell_mass_kg']:.3f} kg")
        print(f"| {r['variant']} | {c['size_m'][0]:.2f} x {c['size_m'][1]:.2f} x {c['size_m'][2]:.2f} | {c['mass_kg']:.4f} | {c['com_height_m']:.4f} | "
              f"{c['inertia_kg_m2'][0]:.6f}, {c['inertia_kg_m2'][1]:.6f}, {c['inertia_kg_m2'][2]:.6f} | {r['contact_setback_m']:.3f} | "
              f"{r['start_behind_rear_face_m']:.3f} | {r['target_size_m'][0]:.2f} x {r['target_size_m'][1]:.2f} | {plate} |")
    for r in rows:
        x = r["statics"]
        print(f"{r['variant']} statics (hand formulas): slide {x['slide_force_n']:.2f} N, push at the top rear edge to start rolling "
              f"{x['push_at_top_edge_to_start_rolling_n']:.2f} N, rolls before sliding above {x['push_height_above_which_it_rolls_before_sliding_m']:.3f} m, "
              f"restoring moment flat {x['restoring_moment_flat_n_m']:.3f} / at 30 degrees {x['restoring_moment_at_30_deg_n_m']:.3f} N m, work to 30 "
              f"degrees {x['work_to_reach_30_deg_j']:.3f} J, falls over past {x['falls_over_past_deg']:.1f} degrees")
    if args.json:
        S.write_json(args.json, {"created": str(dt.date.today()), "machine": S.machine(), "variants": {r["variant"]: r for r in rows}})
        print(f"wrote {args.json}")
    return 0


def cmd_sets(args) -> int:
    """The check set of each variant, by the existing builder (scaling_setup.build_sets: the shared check pose pool in
    order, the first 200 that pass the touch check with clean duck starts), then: the same poses as the current N = 3
    check set, and where the ducks stand."""
    S.guard(args)
    cur = S.read_json(CHECK_SET["current"])
    out = S.read_json(SETS_OUT) or {"what": "the box-shape variant check sets against the current N = 3 check set", "variants": {}}
    out.update(created=str(dt.date.today()), machine=S.machine(), current_set=CHECK_SET["current"])
    cur_geo = start_geometry(variant_cfg("current"), cur["starts"], cur["target"])
    for v in [x for x in NEW if x in args.variants]:
        S.build_sets(N, args.workers, args.force, config=CONFIG[v], paths={"checks": CHECK_SET[v]}, kinds=("checks",), tag=f"n3{v}",
                     extra={"variant": v.upper(), "variant_of": CHECK_SET["current"],
                            "variant_note": f"box-shape variant {v.upper()} ({WHAT[v]}); the same pool, rule and seeds as the current N = 3 check set"})
        doc = S.read_json(CHECK_SET[v])
        cfg = variant_cfg(v)
        geo = start_geometry(cfg, doc["starts"], doc["target"])
        moved = []                                           # how far each duck's spot is from its spot on the current box
        for s in doc["starts"]:
            if s["id"] in cur_geo["spots"]:
                for d, p in geo["spots"][s["id"]].items():
                    q = cur_geo["spots"][s["id"]][d]
                    moved.append(math.hypot(p[0] - q[0], p[1] - q[1]))
        row = {"set": CHECK_SET[v], "config": CONFIG[v], "removed_by_touch_check": doc["filter"]["removed_no_touch_ids"],
               "touch_check_start_noise": "clean", "examined": doc["filter"]["examined"],
               "same_box_poses_as_current": same_poses(doc["starts"], cur["starts"]),
               "same_target_as_current": doc["target"] == cur["target"], "same_episode_seed0": doc["episode_seed0"] == cur["episode_seed0"],
               "duck_start_behind_rear_face_m": geo["behind_rear_face_m"], "current_behind_rear_face_m": cur_geo["behind_rear_face_m"],
               "duck_spot_moved_from_current_m": {"min": min(moved), "max": max(moved)} if moved else None,
               "duck_centres_inside_the_box": geo["duck_centres_inside_the_box"],
               "duck_centres_inside_the_target": geo["duck_centres_inside_the_target"], "max_steps_recorded": doc["max_steps"]}
        out["variants"][v] = row
        print(f"variant {v}: touch check removed {row['removed_by_touch_check']}; same poses as current: {row['same_box_poses_as_current']['identical']}; "
              f"duck start behind the rear face {geo['behind_rear_face_m']['min']:.4f} to {geo['behind_rear_face_m']['max']:.4f} m (current "
              f"{cur_geo['behind_rear_face_m']['min']:.4f}); spots moved {row['duck_spot_moved_from_current_m']}; inside the box "
              f"{len(row['duck_centres_inside_the_box'])}, inside the target {len(row['duck_centres_inside_the_target'])}", flush=True)
    S.write_json(SETS_OUT, out)
    print(f"wrote {SETS_OUT}")
    return 0


def cmd_size(args) -> int:
    pl = plan(args)
    B.check_outputs(pl)
    steps = int(round(args.seconds / T.STEP_S))
    pool_size = len(S.read_json(S.POOL_FILE)["pools"]["checks"]["starts"])
    if pl["runs"] > pool_size:
        sys.exit(f"--runs {pl['runs']} is more than the {pool_size} poses of the check pose pool")
    ts = turn_starts(pl["runs"])
    B.log(pl, f"box variants size: {pl['variants']}, {pl['runs']} runs per cell, {steps} steps, {args.workers} workers, cache "
              f"{pl['cache_dir']}{' (dry run)' if pl['dry_run'] else ''}")
    t0 = time.time()
    records = {}
    for v in pl["variants"]:
        records[v] = measure(pl, v, ts["starts"], steps, args.workers)
    for v in VARIANTS:                                       # variants measured earlier under this tag stay in the output
        if v in records:
            continue
        rs = []
        for kind, keys in (("openloop", list(range(pl["runs"]))), ("turn", [s["id"] for s in ts["starts"]])):
            rs += [r for r in (S.read_json(run_file(pl["cache_dir"], v, kind, k, steps)) for k in keys) if r is not None]
        want = expected_shape(variant_cfg(v))
        records[v] = [r for r in rs if not shape_errors(r["built"], want)]
    doc = summarize(pl, records, ts, steps, args.seconds, args.workers, time.time() - t0)
    S.write_json(pl["out_json"], doc)
    md = markdown(doc)
    with open(S.rp(pl["out_md"]), "w") as f:
        f.write(md)
    print(md, flush=True)
    B.log(pl, f"wrote {pl['out_json']} and {pl['out_md']} ({time.time() - t0:.0f} s)")
    return 0


def cmd_smoke(args) -> int:
    """A few steps of each controller on each variant's own config and check set: the scripted push controller with
    both steering signs and the Stage 2 student. A check that everything loads and runs, not a result."""
    from copush.env import baseline
    out = {"what": "a mechanics check, not a result", "created": str(dt.date.today()), "steps": args.steps, "variants": {}}
    for v in [x for x in VARIANTS if x in args.variants]:
        if not os.path.exists(S.rp(CHECK_SET[v])):
            print(f"variant {v}: {CHECK_SET[v]} is missing (run `sets`); skipped")
            continue
        doc = S.read_json(CHECK_SET[v])
        env = variant_env(v, noise=S.CLEAN_NOISE, extra={"obs": {"history_steps": 4}})
        built = check_built(env.sim.m, env.cfg)
        acts = {"scripted_toward": baseline("scripted_push_toward", env), "scripted_cart": baseline("scripted_push", env)}
        if os.path.exists(S.rp(S.STUDENT)):
            acts["policy"] = S.student_act(env)
        rows = []
        for name, act in acts.items():
            for s in doc["starts"][:args.starts]:
                obs, _ = env.reset(seed=doc["episode_seed0"] + s["id"], options={"box": s})
                st0 = env.state
                nrm = (-math.sin(st0["box"]["yaw"]), math.cos(st0["box"]["yaw"]))
                D = built["size_m"][1]
                behind = [abs((st0[d]["position"][0] - st0["box"]["position"][0]) * nrm[0] + (st0[d]["position"][1] - st0["box"]["position"][1]) * nrm[1]) - D / 2
                          for d in env.ducks]
                tilt, reason, k, touched = 0.0, None, 0, {d: 0.0 for d in env.ducks}
                for k in range(1, args.steps + 1):
                    obs, _, te, tr, info = env.step(act(obs))
                    tilt = max(tilt, env.state["box"]["tilt_deg"])
                    for d in touched:
                        touched[d] += info["contact_time"][d]
                    if te or tr:
                        reason = info["episode_stats"]["reason"]
                        break
                rows.append({"controller": name, "id": s["id"], "steps": k, "ended": reason, "max_box_tilt_deg": round(tilt, 2),
                             "box_moved_m": round(math.dist(env.state["box"]["position"], st0["box"]["position"]), 4),
                             "start_behind_rear_face_m": [round(b, 4) for b in behind],
                             "start_box_moved_while_settling_m": round(math.dist(st0["box"]["position"], (s["x"], s["y"])), 5),
                             "contact_s": {d: round(t, 2) for d, t in touched.items()}, "env_max_steps": int(env.max_steps)})
                print(f"variant {v} {name} start {s['id']}: {k} steps, ended {reason}, max box tilt {tilt:.1f} degrees, box moved "
                      f"{rows[-1]['box_moved_m']} m, ducks start {rows[-1]['start_behind_rear_face_m']} m behind the rear face, contact "
                      f"{rows[-1]['contact_s']}", flush=True)
        out["variants"][v] = {"config": CONFIG[v], "set": CHECK_SET[v], "built": built, "rows": rows}
        env.close()
        del env, acts
    S.write_json(f"{RUN_ROOT}/smoke.json", out)
    print(f"wrote {RUN_ROOT}/smoke.json")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("model", "sets", "size", "writelimit", "smoke"))
    p.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS), help="default: current a b c")
    p.add_argument("--runs", type=int, default=10, help="size: open-loop seeds and turn starts per variant")
    p.add_argument("--seconds", type=float, default=10.0, help="size: the length of a run")
    p.add_argument("--workers", type=int, default=1, help="worker processes, one simulator each (about 1 GB)")
    p.add_argument("--tag", default="pod", help="size: cache folder runs/stage3-scaling/box-variants/<tag>/")
    p.add_argument("--out", default=DEFAULT_OUT, help="size: the JSON output; a Markdown table is written beside it")
    p.add_argument("--dry-run", action="store_true", help="size: tag suffixed -dry and the output in the run folder, never in experiments/")
    p.add_argument("--sizing", default=DEFAULT_OUT, help="writelimit: the size output to read the limits from")
    p.add_argument("--print-only", action="store_true", help="writelimit: say the limits and write nothing")
    p.add_argument("--json", default=None, help="model: also write the numbers to this file")
    p.add_argument("--steps", type=int, default=15, help="smoke: env steps per run")
    p.add_argument("--starts", type=int, default=1, help="smoke: check-set starts per controller")
    p.add_argument("--force", action="store_true", help="sets: rebuild a set file that exists")
    p.add_argument("--min-disk-gb", type=float, default=2.0)
    return p


def main() -> int:
    args = parser().parse_args()
    args.workers = max(1, args.workers)
    return {"model": cmd_model, "sets": cmd_sets, "size": cmd_size, "writelimit": cmd_writelimit, "smoke": cmd_smoke}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
