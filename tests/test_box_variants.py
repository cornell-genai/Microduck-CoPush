"""Box-shape variants at N = 3 (scripts/rl/box_variants.py, experiments/stage3-scaling/configs/variants/): the centre of
mass setting (box.com_offset_z_m) is built into the compiled model and its default changes nothing, the three variant
configs load and differ from n3.yaml only in the shape, their compiled boxes are the ones asked for, their check sets
hold the current N = 3 poses, and the sizing script runs the existing run functions in a simulator built at the shape.
Every simulator and compiled model made here is given back before the next one is built."""
from __future__ import annotations

import gc
import hashlib
import math
import os
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]

import box_variants as V  # noqa: E402
import scaling_setup as S  # noqa: E402
from copush.config import load_config  # noqa: E402
from copush.experiments import load_stage  # noqa: E402
from copush.sim import BALLAST_HEIGHT_FRACTION, box_ballast, box_com_offset  # noqa: E402

L, D, H, M = 0.48, 0.10, 0.09, 0.90
DROP = 0.025                                   # variants B and C: the centre of mass this far below the geometric centre


def _sim_ready() -> bool:
    try:
        import mujoco  # noqa: F401
        import gymnasium  # noqa: F401
        from copush.config import policy_path
        return all(os.path.exists(policy_path(load_config(), k)) for k in ("velstand", "shoepush"))
    except Exception:                                                          # noqa: BLE001
        return False


needs_sim = pytest.mark.skipif(not _sim_ready(), reason="simulator or policies missing")


# ── the weighted bottom: numbers, no duck simulator ──────────────────────────

def test_ballast_is_a_bottom_plate_with_the_asked_centre_of_mass():
    b = box_ballast((L, D, H), M, -DROP)
    t = BALLAST_HEIGHT_FRACTION * H
    assert t == pytest.approx(0.018) and b["plate_height_m"] == pytest.approx(t)
    assert b["plate_centre_z_m"] == pytest.approx(-0.036)                      # the plate lies on the bottom of the box
    assert b["plate_mass_fraction"] == pytest.approx(0.025 / 0.036)            # 69.4% of the mass
    assert b["plate_mass_kg"] + b["shell_mass_kg"] == pytest.approx(M)         # the total mass is unchanged
    assert (b["plate_mass_kg"] * b["plate_centre_z_m"]) / M == pytest.approx(-DROP)   # the two parts' centre of mass
    ixx, iyy, izz = b["inertia"]
    assert izz == pytest.approx(M / 12 * (L * L + D * D))                      # the plate covers the footprint: no change about the vertical
    assert ixx == pytest.approx(0.0012, abs=1e-9) and iyy == pytest.approx(0.01773, abs=1e-9)
    z = box_ballast((L, D, H), M, 0.0)                                         # no offset: the uniform box
    assert z["plate_mass_fraction"] == 0 and z["inertia"] == pytest.approx((M / 12 * (D * D + H * H), M / 12 * (L * L + H * H), izz))
    assert box_ballast((L, D, H), M, -0.036)["shell_mass_kg"] == pytest.approx(0.0)    # the limit: everything in the plate
    for bad in (0.001, -0.037, -0.045):
        with pytest.raises(ValueError):
            box_ballast((L, D, H), M, bad)


def test_the_setting_defaults_to_zero_and_refuses_a_raised_centre_of_mass():
    c = load_config()
    assert c["box"]["com_offset_z_m"] == 0.0 and box_com_offset(c) == 0.0
    assert box_com_offset({"box": {"mass": 0.6}}) == 0.0 and box_com_offset({}) == 0.0     # a resolved config from before the setting
    assert box_com_offset(load_config(overrides={"box": {"com_offset_z_m": -0.01}})) == -0.01
    for bad in (0.01, "low", True):
        with pytest.raises(ValueError):
            load_config(overrides={"box": {"com_offset_z_m": bad}})


def test_ballast_inertia_is_what_mujoco_compiles_for_the_two_part_body():
    """The explicit inertial the simulator is built with equals what MuJoCo itself derives from the two parts (a
    shell geom filling the box and a plate geom on its bottom)."""
    mujoco = pytest.importorskip("mujoco")
    import numpy as np
    for depth in (0.10, 0.14):
        b = box_ballast((L, depth, H), M, -DROP)
        spec = mujoco.MjSpec()
        body = spec.worldbody.add_body(name="box", pos=[0, 0, H / 2])
        body.add_freejoint(name="box_free")
        body.add_geom(name="shell", type=mujoco.mjtGeom.mjGEOM_BOX, size=[L / 2, depth / 2, H / 2], mass=b["shell_mass_kg"])
        body.add_geom(name="plate", type=mujoco.mjtGeom.mjGEOM_BOX, size=[L / 2, depth / 2, b["plate_height_m"] / 2],
                      pos=[0, 0, b["plate_centre_z_m"]], mass=b["plate_mass_kg"])
        two = spec.compile()
        spec = mujoco.MjSpec()
        body = spec.worldbody.add_body(name="box", pos=[0, 0, H / 2])
        body.add_freejoint(name="box_free")
        body.add_geom(name="box_geom", type=mujoco.mjtGeom.mjGEOM_BOX, size=[L / 2, depth / 2, H / 2], mass=M)
        body.explicitinertial = True
        body.mass, body.ipos, body.iquat, body.inertia = M, [0.0, 0.0, -DROP], [1.0, 0.0, 0.0, 0.0], list(b["inertia"])
        one = spec.compile()
        assert float(two.body_mass[1]) == pytest.approx(M) and float(one.body_mass[1]) == M
        assert np.allclose(two.body_ipos[1], [0, 0, -DROP]) and np.allclose(one.body_ipos[1], [0, 0, -DROP])
        assert np.allclose(sorted(two.body_inertia[1]), sorted(one.body_inertia[1]), rtol=1e-9)      # MuJoCo orders the axes its own way
        assert np.allclose(one.body_inertia[1], b["inertia"]) and np.allclose(one.body_iquat[1], [1, 0, 0, 0])
        assert np.allclose(two.body_invweight0[1], one.body_invweight0[1], rtol=1e-9)
        assert one.body_invweight0[1][0] == pytest.approx(1 / M)


# ── the defaults build the model of before ───────────────────────────────────

def _old_build_spec(cfg: dict, ducks):
    """copush.sim.build_spec as it was before box.com_offset_z_m existed (commit 40d4423), line for line."""
    import mujoco
    from copush import sim as SIM
    spec = mujoco.MjSpec.from_file(SIM.BASE_XML)
    for duck in ducks:
        child = mujoco.MjSpec.from_file(SIM.ROBOT_XML)
        frame = spec.worldbody.add_frame()
        spec.attach(child, frame=frame, prefix=SIM.PREFIX[duck])
    b = cfg["box"]
    half = SIM.box_half(cfg)
    body = spec.worldbody.add_body(name="box", pos=[b["x"], b["y"], half[2]],
                                   quat=SIM._quat_yaw(math.radians(b["yaw"])))
    body.add_freejoint(name="box_free")
    body.add_geom(name="box_geom", type=mujoco.mjtGeom.mjGEOM_BOX, size=list(half),
                  mass=float(b["mass"]), rgba=[0.75, 0.45, 0.2, 1])
    t = cfg["target"]
    spec.worldbody.add_geom(name="target", type=mujoco.mjtGeom.mjGEOM_BOX,
                            size=[t["size"][0] / 2, t["size"][1] / 2, 0.0005],
                            pos=[t["x"], t["y"], 0.0006], quat=SIM._quat_yaw(math.radians(t["yaw"])),
                            contype=0, conaffinity=0, rgba=list(SIM.TARGET_RGBA))
    return spec


def _model_hash(cfg: dict, build) -> str:
    """sha256 of the whole compiled model (MuJoCo's own binary form), built as CoPushSim builds it."""
    import copy
    import mujoco
    import numpy as np
    from copush import sim as SIM
    cfg = copy.deepcopy(cfg)
    ducks = SIM.duck_names(SIM.n_ducks(cfg))
    SIM.fill_duck_entries(cfg, ducks)
    spec = build(cfg, ducks)
    SIM._bam_convert(spec, SIM._IP.load_bam_model(SIM._IP.BAM_KP_FW, cfg["actuator"]["vin"], None))
    m = spec.compile()
    buf = np.zeros(mujoco.mj_sizeModel(m), dtype=np.uint8)
    mujoco.mj_saveModel(m, None, buf)
    h = hashlib.sha256(buf.tobytes()).hexdigest()
    del m, buf, spec
    gc.collect()
    return h


@needs_sim
@pytest.mark.parametrize("n", [2, 3])
def test_default_compiled_model_is_identical_to_before(n):
    """The current N = 2 and N = 3 configs compile to the same model, byte for byte, as the builder from before the
    setting, whether the resolved config carries the new key at 0.0 or (an old resolved config) not at all."""
    from copush import sim as SIM
    cfg = S.n_cfg(n)
    assert cfg["box"]["com_offset_z_m"] == 0.0
    before = _model_hash(cfg, _old_build_spec)
    assert _model_hash(cfg, SIM.build_spec) == before
    old = S.n_cfg(n)
    del old["box"]["com_offset_z_m"]
    assert _model_hash(old, SIM.build_spec) == before


@needs_sim
def test_a_lowered_centre_of_mass_changes_the_compiled_model():
    """The check above can tell a different model: the same config with the weighted bottom does not hash the same."""
    from copush import sim as SIM
    cfg = S.n_cfg(1)
    low = S.n_cfg(1)
    low["box"]["com_offset_z_m"] = -0.02
    assert _model_hash(cfg, SIM.build_spec) != _model_hash(low, SIM.build_spec)


# ── the three variant configs ────────────────────────────────────────────────

def _diff(a: dict, b: dict, path=()) -> set:
    """Dotted keys whose values differ between two nested dicts."""
    out = set()
    for k in set(a) | set(b):
        if isinstance(a.get(k), dict) and isinstance(b.get(k), dict):
            out |= _diff(a[k], b[k], path + (k,))
        elif a.get(k) != b.get(k):
            out.add(".".join(path + (k,)))
    return out


SHAPE_KEYS = {"a": {"box.size", "env.contact_setback"}, "b": {"box.com_offset_z_m"},
              "c": {"box.size", "env.contact_setback", "box.com_offset_z_m"}}


@pytest.mark.parametrize("v", V.NEW)
def test_variant_config_loads_and_differs_from_n3_only_in_the_shape(v):
    stage, cfg = load_stage(V.CONFIG[v])
    _, n3 = load_stage(S.CFG[3])
    changed = _diff(cfg, n3)
    assert SHAPE_KEYS[v] <= changed <= SHAPE_KEYS[v] | {"env.max_steps"}       # the step limit changes once it is measured
    deep, low = v in "ac", v in "bc"
    assert cfg["box"]["size"] == [0.48, 0.14 if deep else 0.10, 0.09] and cfg["box"]["mass"] == 0.90
    assert cfg["box"]["com_offset_z_m"] == (-DROP if low else 0.0)
    assert cfg["env"]["contact_setback"] == pytest.approx(0.115 if deep else 0.095)
    assert cfg["env"]["contact_setback"] - cfg["box"]["size"][1] / 2 == pytest.approx(n3["env"]["contact_setback"] - 0.05)   # 4.5 cm behind the rear face
    assert cfg["target"]["size"] == n3["target"]["size"] == [0.60, 0.20] and cfg["env"]["n_ducks"] == 3
    sc = stage["scaling"]
    assert sc["variant"] == v.upper() and sc["n"] == 3 and sc["design"] == "constant_load"
    assert sc["mass_kg"] == cfg["box"]["mass"] and sc["box_length_m"] == cfg["box"]["size"][0] and sc["box_depth_m"] == cfg["box"]["size"][1]
    assert sc["com_offset_z_m"] == cfg["box"]["com_offset_z_m"] and sc["contact_setback_m"] == cfg["env"]["contact_setback"]
    assert sc["step_limit"] == cfg["env"]["max_steps"] > 0 and sc["step_limit_source"]
    assert stage["check_set"] == V.CHECK_SET[v] and "test_sets" not in stage
    assert yaml.safe_load(open(S.rp(V.CONFIG[v])))["name"] == f"stage3-n3-{v}"
    # the loader the Stage 3 scripts use takes the variant file and refuses it for another team size
    assert V.variant_cfg(v) == S.n_cfg(3, config=V.CONFIG[v])
    assert V.variant_cfg(v, noise=S.CLEAN_NOISE)["start_noise"]["duck_heading_std_deg"] == 0.0
    with pytest.raises(ValueError):
        S.n_cfg(2, config=V.CONFIG[v])


def test_the_control_is_the_current_n3_task_built_as_the_recorded_runs_were():
    """`current` through the variant loader is the env config of box_design.py (open loop) and box_turn_rate.py (turn
    rate) at 0.90 kg, so the control repeats the recorded runs."""
    assert V.CONFIG["current"] == S.CFG[3] and V.CHECK_SET["current"] == S.SETS["checks"].format(n=3)
    for steps in (2, 50):
        assert V.variant_cfg("current", noise=S.CLEAN_NOISE, max_steps=steps) == S.n_cfg(3, mass=0.90, noise=S.CLEAN_NOISE, max_steps=steps)
    assert V.STEER == "toward"


# ── the compiled box of each variant ─────────────────────────────────────────

@pytest.fixture(scope="module")
def blocks():
    """One compiled model per variant, read and given back one at a time."""
    out = {}
    for v in V.VARIANTS:
        out[v] = V.model_block(v)
        gc.collect()
    return out


@needs_sim
def test_compiled_boxes_are_the_variants(blocks):
    cur, a, b, c = (blocks[v]["compiled"] for v in V.VARIANTS)
    assert cur["size_m"] == pytest.approx([0.48, 0.10, 0.09]) and cur["com_offset_z_m"] == 0.0 and cur["com_height_m"] == pytest.approx(0.045)
    # A: 14 cm deep, a uniform box
    assert a["size_m"] == pytest.approx([0.48, 0.14, 0.09]) and a["com_offset_z_m"] == 0.0 and a["com_height_m"] == pytest.approx(0.045)
    assert a["inertia_kg_m2"] == pytest.approx([M / 12 * (0.14 ** 2 + H * H), M / 12 * (L * L + H * H), M / 12 * (L * L + 0.14 ** 2)])
    # B: the same outside as the current box, centre of mass 2.5 cm lower
    assert b["size_m"] == cur["size_m"] and b["com_offset_z_m"] == pytest.approx(-DROP) and b["com_height_m"] == pytest.approx(0.020)
    assert b["com_height_m"] == pytest.approx(cur["com_height_m"] - DROP)
    assert b["inertia_kg_m2"] == pytest.approx(list(box_ballast((L, D, H), M, -DROP)["inertia"]))
    assert b["inertia_kg_m2"][2] == pytest.approx(cur["inertia_kg_m2"][2])
    # C: both
    assert c["size_m"] == a["size_m"] and c["com_offset_z_m"] == pytest.approx(-DROP) and c["com_height_m"] == pytest.approx(0.020)
    assert c["inertia_kg_m2"] == pytest.approx(list(box_ballast((L, 0.14, H), M, -DROP)["inertia"]))
    for x in (cur, a, b, c):                                                   # the mass, the build weight, one geom, no sideways offset
        assert x["mass_kg"] == pytest.approx(M, abs=1e-12) and x["inverse_weight_times_mass"] == pytest.approx(1.0, abs=1e-9)
        assert x["geoms_on_the_box_body"] == 1 and x["com_offset_xy_m"] == [0.0, 0.0] and x["inertial_frame_quat"] == [1.0, 0.0, 0.0, 0.0]
        assert x["friction"] == cur["friction"]
    for v in V.VARIANTS:                                                       # the ducks start 4.5 cm behind the rear face on every box
        assert blocks[v]["start_behind_rear_face_m"] == pytest.approx(0.045)
        assert blocks[v]["target_size_m"] == [0.60, 0.20]
        assert not V.shape_errors(blocks[v]["compiled"], blocks[v]["config_asks_for"])


@needs_sim
def test_a_box_of_another_shape_is_refused(blocks):
    """The sizing runs stop when the simulator's box is not the config's: another depth, another centre of mass, or a
    mass set after the build (the mixed setup of experiments/stage3-scaling/box-design/FINDINGS.md)."""
    want = blocks["c"]["config_asks_for"]
    assert V.shape_errors(blocks["c"]["compiled"], want) == []
    for other in ("current", "a", "b"):
        assert V.shape_errors(blocks[other]["compiled"], want)
    mixed = dict(blocks["c"]["compiled"], mass_kg=0.60, inverse_weight_times_mass=0.60 / 0.90)
    assert any("not built at this mass" in e for e in V.shape_errors(mixed, dict(want, mass_kg=0.60)))


def test_hand_statics_follow_the_depth_and_the_centre_of_mass():
    cur = V.statics({"size_m": [L, D, H], "mass_kg": M, "com_height_m": 0.045, "inertia_kg_m2": [0.0013575, 0, 0], "friction": 1.0})
    deep = V.statics({"size_m": [L, 0.14, H], "mass_kg": M, "com_height_m": 0.045, "inertia_kg_m2": [0.002078, 0, 0], "friction": 1.0})
    low = V.statics({"size_m": [L, D, H], "mass_kg": M, "com_height_m": 0.020, "inertia_kg_m2": [0.0012, 0, 0], "friction": 1.0})
    assert cur["slide_force_n"] == pytest.approx(8.829) and cur["push_at_top_edge_to_start_rolling_n"] == pytest.approx(4.905)
    assert cur["falls_over_past_deg"] == pytest.approx(48.0, abs=0.05) and cur["work_to_reach_30_deg_j"] == pytest.approx(3 * 0.0558, abs=2e-4)
    assert deep["push_at_top_edge_to_start_rolling_n"] == pytest.approx(4.905 * 1.4)      # a deeper box is harder to start rolling
    assert low["push_at_top_edge_to_start_rolling_n"] == cur["push_at_top_edge_to_start_rolling_n"]   # a lower centre of mass is not
    assert low["restoring_moment_at_30_deg_n_m"] > cur["restoring_moment_at_30_deg_n_m"] and low["falls_over_past_deg"] > 68


# ── where the ducks start, and the check sets ────────────────────────────────

def test_ducks_start_the_same_distance_behind_the_rear_face_on_every_variant():
    cur_doc = S.read_json(V.CHECK_SET["current"])
    cur = V.start_geometry(V.variant_cfg("current"), cur_doc["starts"], cur_doc["target"])
    assert cur["behind_rear_face_m"]["min"] == pytest.approx(0.045) and cur["behind_rear_face_m"]["max"] == pytest.approx(0.045)
    for v in V.NEW:
        g = V.start_geometry(V.variant_cfg(v), cur_doc["starts"], cur_doc["target"])
        assert g["behind_rear_face_m"]["min"] == pytest.approx(0.045, abs=1e-12) and g["behind_rear_face_m"]["max"] == pytest.approx(0.045, abs=1e-12)
        assert g["duck_centres_inside_the_box"] == [] and g["duck_centres_inside_the_target"] == []
        back = 0.02 if v in "ac" else 0.0                                      # half the extra depth
        for sid, spots in g["spots"].items():
            for d, p in spots.items():
                q = cur["spots"][sid][d]
                assert math.hypot(p[0] - q[0], p[1] - q[1]) == pytest.approx(back, abs=1e-12) and p[2] == q[2]     # the heading is the same


@pytest.mark.parametrize("v", V.NEW)
def test_variant_check_set_holds_the_current_n3_poses(v):
    doc, cur = S.read_json(V.CHECK_SET[v]), S.read_json(V.CHECK_SET["current"])
    assert doc is not None, f"{V.CHECK_SET[v]} is missing: scripts/rl/box_variants.py sets"
    assert len(doc["starts"]) == 200 == doc["n"] and V.same_poses(doc["starts"], cur["starts"])["identical"]
    assert [(s["id"], s["x"], s["y"], s["yaw"]) for s in doc["starts"]] == [(s["id"], s["x"], s["y"], s["yaw"]) for s in cur["starts"]]
    assert doc["target"] == cur["target"] and doc["episode_seed0"] == cur["episode_seed0"] == 20000
    assert doc["pool"] == cur["pool"] and doc["range"] == cur["range"] and doc["start_noise"] is None
    assert doc["filter"]["removed_no_touch_ids"] == [] and doc["filter"]["removed_ids"] == [] and doc["filter"]["rule"].startswith("none")
    _, cfg = load_stage(V.CONFIG[v])
    assert doc["config"] == V.CONFIG[v] and doc["stage"] == f"stage3-n3{v}-checks" and doc["variant"] == v.upper()
    assert doc["box"]["size"] == cfg["box"]["size"] and doc["box"]["mass"] == 0.90 and doc["n_ducks"] == 3
    assert doc["box"].get("com_offset_z_m", 0.0) == cfg["box"]["com_offset_z_m"]
    assert doc["contact_setback"] == cfg["env"]["contact_setback"] and doc["max_steps"] == cfg["env"]["max_steps"]
    assert V.same_poses(cur["starts"], cur["starts"][:199])["identical"] is False      # the comparison can fail


def test_existing_set_builder_defaults_are_unchanged():
    """scaling_setup still builds the N sets from nN.yaml and its own file names unless told otherwise."""
    import inspect
    sig = inspect.signature(S.build_sets)
    assert [p.default for p in list(sig.parameters.values())[2:]] == [False, None, None, None, None, None]
    assert inspect.signature(S._touch_init).parameters["config"].default is None
    assert inspect.signature(S.n_cfg).parameters["config"].default is None
    assert S.scaling_block(3) == load_stage(S.CFG[3])[0]["scaling"] and S.n_cfg(3) == S.n_cfg(3, config=S.CFG[3])


# ── the step limit ───────────────────────────────────────────────────────────

def test_p90_inputs_are_the_current_limits():
    p = V.p90_inputs()
    row = p["recorded_row"]
    assert round(p["entry_p90_m"], 4) == row["entry_p90_m"] == 0.6723 and round(p["turn_p90_deg"], 3) == row["turn_p90_deg"] == 63.427
    rec = V.recorded_control()
    assert len(rec["speed_m_step_runs"]) == len(rec["turn_rate_deg_s_runs"]) == len(rec["turn_start_ids"]) == 10
    assert sum(rec["speed_m_step_runs"]) / 10 == pytest.approx(rec["speed_m_step_mean"], abs=1e-6) == pytest.approx(0.01045, abs=1e-6)
    assert S.turn_limit(rec["speed_m_step_mean"], p["entry_p90_m"], p["turn_p90_deg"], rec["turn_rate_deg_s_mean"])["step_limit"] == 365
    assert [s["id"] for s in V.turn_starts(10)["starts"]] == rec["turn_start_ids"]     # the same ten big-turn starts


def _fake(kind, key, value, **more):
    if kind == "openloop":
        return {"kind": kind, "seed": key, "speed_m_step": value, "ended": "timeout", "fell": [False] * 3, "travel_m": value * 50, "steps": 50, **more}
    return {"kind": kind, "id": key, "mean_rate_deg_s": value, "peak_rate_deg_s": 2 * value, "ended": "ran_all_steps", "rotation_toward_deg": 10 * value,
            "below_15_deg_step": None, "fell_ducks": [], "duration_s": 10.0, **more}


def test_summary_gives_the_rules_limit_on_made_up_runs():
    p90 = {"entry_p90_m": 0.50, "turn_p90_deg": 60.0}
    rs = [_fake("openloop", s, 0.010) for s in range(2)] + [_fake("turn", i, r) for i, r in ((11, 1.0), (19, 2.0))]
    s = V.variant_summary("a", rs, p90, 2, 2)
    assert s["complete"] and s["openloop"]["speed_m_step_mean"] == pytest.approx(0.010) and s["turn"]["rate_deg_s"]["mean"] == pytest.approx(1.5)
    assert s["limit"]["step_limit"] == S.turn_limit(0.010, 0.50, 60.0, 1.5)["step_limit"] == 325 and s["limit"]["limit_s"] == 65.0
    assert s["turn"]["start_ids"] == [11, 19] and s["openloop"]["seeds"] == [0, 1]
    assert not V.variant_summary("a", rs[:3], p90, 2, 2)["complete"]
    back = V.variant_summary("a", rs[:2] + [_fake("turn", 11, -1.0), _fake("turn", 19, -2.0)], p90, 2, 2)
    assert back["limit"]["step_limit"] is None and "no finite limit" in back["limit"]["note"]       # the box turns away: no limit
    rec = {"speed_m_step_mean": 0.010, "turn_rate_deg_s_mean": 1.5, "step_limit": 325, "speed_m_step_runs": [0.010, 0.010],
           "turn_rate_deg_s_runs": [1.0, 2.0], "turn_start_ids": [11, 19], "machine_openloop": {}, "machine_turn_rate": {}, "files": ["x", "y"]}
    assert V.control_check(s, rec)["reproduces"] is True
    assert V.control_check(s, dict(rec, turn_rate_deg_s_runs=[1.0, 2.1]))["reproduces"] is False
    assert V.control_check(None, rec)["measured"] is None


def test_writing_a_limit_changes_the_four_places_and_nothing_else():
    text = open(S.rp(V.CONFIG["c"])).read()
    new = V.set_limit_text(text, 412, "measured on this box 2027-01-02 (tag pod, x86_64): speed 9.87 mm per step")
    doc, old = yaml.safe_load(new), yaml.safe_load(text)
    assert doc["overrides"]["env"]["max_steps"] == 412 and doc["scaling"]["step_limit"] == 412
    assert doc["scaling"]["step_limit_source"].startswith("measured on this box") and "# STEP LIMIT: 412, measured" in new
    old["overrides"]["env"]["max_steps"] = old["scaling"]["step_limit"] = 412
    old["scaling"]["step_limit_source"] = doc["scaling"]["step_limit_source"]
    assert doc == old                                                           # every other setting is as it was
    assert V.set_limit_text(new, 500, "again") .count("500") == 3 and "PLACEHOLDER" not in new       # a second write works too
    with pytest.raises(ValueError):
        V.set_limit_text(text.replace("max_steps", "max_stepz"), 400, "x")
    with pytest.raises(ValueError):
        V.set_limit_text(text, 400, 'a "quoted" source')


def test_outputs_and_cache_names():
    class A:
        tag, out, dry_run, variants, runs = "pod", V.DEFAULT_OUT, False, ["current", "c"], 10
    pl = V.plan(A)
    assert pl["out_json"] == "experiments/stage3-scaling/box-design/results/variants_sizing.json" and pl["out_md"].endswith("variants_sizing.md")
    assert pl["cache_dir"] == "runs/stage3-scaling/box-variants/pod" and pl["variants"] == ["current", "c"]
    A.dry_run = True
    dry = V.plan(A)
    assert dry["cache_dir"].endswith("pod-dry") and dry["out_json"].startswith("runs/")           # a dry run never writes into experiments/
    assert V.run_file("c", "a", "openloop", 3, 50) == "c/a_openloop_all_s3_t50.json"
    assert V.run_file("c", "b", "turn", 11, 50) == "c/b_turn_toward_id11_t50.json"
    import box_design as B
    assert not B.is_protected(pl["out_json"]) and B.is_protected(S.TURN_LIMITS_FILE)


# ── the sizing worker, in a simulator built at the shape ─────────────────────

def _close_workers():
    import box_turn_rate as T
    for w in (V._W, S._W, T._W):
        if w.get("env") is not None:
            w["env"].close()
        w.clear()
    gc.collect()


@needs_sim
def test_sizing_worker_runs_the_existing_functions_on_a_simulator_built_at_the_shape():
    """Variant C (deeper and weighted): one open-loop run and one turn run through the worker, then where the ducks
    stand in that simulator, against the current box's simulator. Two simulators, one after the other."""
    steps = 3
    start = V.turn_starts(1)["starts"][0]
    _close_workers()
    try:
        V._init("c", steps)
        o = V._job(("openloop", 0))
        t = V._job(("turn", start))
        env = V._W["env"]
        assert S._W["env"] is env                                               # the run functions did not build their own
        for r in (o, t):
            assert r["variant"] == "c" and r["built"]["size_m"] == pytest.approx([0.48, 0.14, 0.09])
            assert r["built"]["com_offset_z_m"] == pytest.approx(-DROP) and r["built"]["mass_kg"] == pytest.approx(0.90)
        assert o["kind"] == "openloop" and o["mode"] == "all" and o["seed"] == 0 and len(o["travel_by_step"]) == steps and o["built_env"] is True
        assert t["kind"] == "turn" and t["steer"] == "toward" and t["id"] == start["id"] and t["steps"] == steps and t["built_env"] is False
        assert t["env_box_mass"] == pytest.approx(0.90) and t["env_max_steps"] == steps
        V.check_built(env.sim.m, V._W["cfg"])                                   # still the variant's box after the runs' resets
        env.sim.set_box_mass(0.60)                                              # a mass set after the build is caught
        with pytest.raises(RuntimeError):
            V.check_built(env.sim.m, V._W["cfg"])
        env.sim.set_box_mass(0.90)

        def stand(e, depth):
            from copush.env import baseline
            doc = S.read_json(V.CHECK_SET["current"])
            s = doc["starts"][0]
            obs, _ = e.reset(seed=doc["episode_seed0"] + s["id"], options={"box": s})
            st = e.state
            nrm = (-math.sin(st["box"]["yaw"]), math.cos(st["box"]["yaw"]))
            bx, by = st["box"]["position"]
            behind = [abs((st[d]["position"][0] - bx) * nrm[0] + (st[d]["position"][1] - by) * nrm[1]) - depth / 2 for d in e.ducks]
            moved = math.dist((bx, by), (s["x"], s["y"]))
            act, touch = baseline("push_forward", e), {d: 0.0 for d in e.ducks}
            for _ in range(steps):
                obs, _, te, tr, info = e.step(act(obs))
                for d in touch:
                    touch[d] += info["contact_time"][d]
            return behind, moved, touch, st["box"]["z"]

        c_behind, c_moved, c_touch, c_z = stand(env, 0.14)
    finally:
        _close_workers()
    cur = V.variant_env("current", noise=S.CLEAN_NOISE, max_steps=steps)
    try:
        n_behind, n_moved, n_touch, n_z = stand(cur, 0.10)
    finally:
        cur.close()
        del cur
        gc.collect()
    # after the 0.3 s of standing before the episode starts, every duck is as far behind the rear face as on the current box
    assert c_behind == pytest.approx(n_behind, abs=0.005) and all(0.03 < b < 0.06 for b in c_behind + n_behind)
    assert c_moved < 0.01 and n_moved < 0.01                                    # no duck was placed into the box
    assert min(c_touch.values()) > 0 and min(n_touch.values()) > 0              # every duck touches within the first steps
    assert c_z == pytest.approx(0.045, abs=0.003) and n_z == pytest.approx(0.045, abs=0.003)    # the box rests flat on the floor
