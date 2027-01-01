"""Two (or N) MicroDucks, one box, one target: the CoPush world on the B0 harness path.

Same physics path as scripts/b0 (CPU MuJoCo, 200 Hz physics, 50 Hz ONNX policy, BAM M6 XL330
actuators), with two ducks instead of one. Not duck-sim / robotd: that runs in wall-clock time,
Shoe Push misbehaves under it, and its second duck is a different robot (docs/archive/WEEK1_STATUS.md §2-3).

World (built with MjSpec, nothing installed into microduck_rl):
  * scenes/copush_base.xml: floor, light, visuals (as scenes/scene_box.xml)
  * robot_groundcontact_backlash.xml attached once per duck, prefixes `a_`, `b_` (and `c_`, `d_`, `e_` with
    env.n_ducks above 2; 1 to MAX_DUCKS ducks, 2 by default), so every duck is the robot velstand and Shoe Push
    were run on in B0
  * box: free joint `box_free`, 28 x 10 x 9 cm (box.size overrides it, for the N-duck boxes of Stage 3), mass
    from the config. box.com_offset_z_m (0.0 by default = a uniform box, the model every earlier config builds)
    lowers the centre of mass with a weighted bottom, compiled into the model (box_ballast)
  * target: flat geom `target`, contype = conaffinity = 0 (visual only)

Ducks spawn in DEFAULT_POSE with the trunk at z 0.125 and the configured yaw, like
b0lib.Rollout.reset: the heading is exact and there is no stand-up phase. (The SIT keyframe fix in
docs/archive/WEEK1_STATUS.md is only needed on the duck-sim path.)

    sim = CoPushSim(load_config())
    sim.reset()
    sim.set_policy("A", "shoepush")
    state = sim.step({"A": (0.2, 0, 0), "B": (0.2, 0, 0)})        # one 0.02 s control step
    state = sim.step({"A": (0.2, 0, 0)}, duration=1.0)             # B keeps its last command

`get_state()` follows copush.state (duck_a / duck_b / box / goal, positions (x, y), yaw in rad)
with extras; see its docstring. With N ducks the state has duck_a ... up to duck_e; `sim.ducks` lists them in order
(duck_a is on the left of the push direction at an in-contact start, copush.env.docking_spots).
"""
from __future__ import annotations

import contextlib
import io
import math
import os
from typing import Dict, List, Optional, Tuple

import mujoco
import numpy as np

from copush.config import policy_path
from copush.duck_policy import DuckPolicy, load_sessions
from copush.metrics import orientation_error, position_error
from copush.overlap import overlap_fraction
from copush.upstream import ROOT, b0lib

_B0 = b0lib()
_IP = _B0.infer_policy()
CONTROL_DT, SIM_DT, DECIMATION = _B0.CONTROL_DT, _B0.SIM_DT, _B0.DECIMATION
SPAWN_Z, BOX_HALF_Z = _B0.SPAWN_Z, _B0.BOX_HALF_Z
FALL_TILT_DEG, FALL_Z = _B0.FALL_TILT_DEG, _B0.FALL_Z
BOX_HALF = (0.14, 0.05, BOX_HALF_Z)                     # the Shoe Push box (the default box.size)
ROBOT_XML = os.path.join(_B0.SCENE_DIR, "robot_groundcontact_backlash.xml")
BASE_XML = os.path.join(ROOT, "scenes", "copush_base.xml")
MAX_DUCKS = 5
ALL_DUCKS = tuple(f"duck_{c}" for c in "abcde")          # every duck name the world can hold, in order
PREFIX = {d: d[-1] + "_" for d in ALL_DUCKS}             # body / joint / actuator prefix of each duck
LETTER = {d: d[-1].upper() for d in ALL_DUCKS}           # "A" ... "E", the command keys
DUCKS = ALL_DUCKS[:2]                                    # the two-duck world (the default; copush.env imports it)
GROUPS = tuple(g for _, g in _B0.BODY_GROUPS)          # feet, thighs, hips, trunk, head
TARGET_RGBA = (0.1, 1.0, 0.3, 0.45)


def duck_key(name: str) -> str:
    """'A' / 'a' / 'duck_a' -> 'duck_a' (any of A to E)."""
    k = name.lower()
    k = k if k.startswith("duck_") else "duck_" + k
    if k not in PREFIX:
        raise KeyError(f"unknown duck {name!r} (use A to E)")
    return k


def n_ducks(cfg: dict) -> int:
    """env.n_ducks (default 2: the two-duck world every config before Stage 3 is), 1 to MAX_DUCKS."""
    n = int((cfg.get("env") or {}).get("n_ducks", 2))
    if not 1 <= n <= MAX_DUCKS:
        raise ValueError(f"env.n_ducks must be 1 to {MAX_DUCKS}, got {n}")
    return n


def duck_names(n: int) -> tuple:
    """The first n duck names: ("duck_a", "duck_b", ...)."""
    if not 1 <= n <= MAX_DUCKS:
        raise ValueError(f"n must be 1 to {MAX_DUCKS}, got {n}")
    return ALL_DUCKS[:n]


def box_half(cfg: dict) -> tuple:
    """Half the box size (x, y, z): box.size = [length, width, height] in m when given, else the Shoe Push box."""
    size = (cfg.get("box") or {}).get("size")
    if size is None:
        return BOX_HALF
    if len(size) != 3 or min(float(v) for v in size) <= 0:
        raise ValueError(f"box.size must be [length, width, height] in m, got {size!r}")
    return (float(size[0]) / 2, float(size[1]) / 2, float(size[2]) / 2)


BALLAST_HEIGHT_FRACTION = 0.2        # the weighted bottom: a plate over the whole footprint, this share of the box height


def box_com_offset(cfg: dict) -> float:
    """box.com_offset_z_m: how far the box's centre of mass sits from its geometric centre, in m, negative = lower
    (0.0 when absent: the uniform box of every config before the box-shape variants)."""
    return float((cfg.get("box") or {}).get("com_offset_z_m") or 0.0)


def box_ballast(size, mass: float, com_offset_z: float) -> dict:
    """The two-part box behind a lowered centre of mass, and its inertial numbers for the compiled model.

    The box is a uniform shell part filling the whole box (length x depth x height = `size`, m) plus a plate lying on
    its bottom: the whole footprint, BALLAST_HEIGHT_FRACTION of the height thick. The plate's share of the mass is
    what puts the combined centre of mass `com_offset_z` (m, zero or negative) from the geometric centre. The total
    mass is `mass` and the outside of the box does not change: only where the mass sits does.

    Returns plate_mass_fraction, plate_mass_kg, shell_mass_kg, plate_height_m, plate_centre_z_m (from the geometric
    centre), com_offset_z_m and inertia (kg m2 about the centre of mass, along the box's own axes: the long axis, the
    depth axis, the vertical). The vertical one equals the uniform box's: the plate covers the same footprint."""
    L, D, H = (float(v) for v in size)
    mass, dz = float(mass), float(com_offset_z)
    t = BALLAST_HEIGHT_FRACTION * H
    zp = -(H - t) / 2                                      # the plate's centre, below the geometric centre
    if not zp - 1e-12 <= dz <= 0.0:
        raise ValueError(f"box.com_offset_z_m must be from {zp:.4f} (all the mass in the bottom plate) to 0 for a box "
                         f"{H} m tall, got {dz}")
    f = dz / zp                                            # the plate's share of the mass
    ms, mp = mass * (1 - f), mass * f
    ixx = ms / 12 * (D * D + H * H) + ms * dz * dz + mp / 12 * (D * D + t * t) + mp * (zp - dz) ** 2
    iyy = ms / 12 * (L * L + H * H) + ms * dz * dz + mp / 12 * (L * L + t * t) + mp * (zp - dz) ** 2
    izz = mass / 12 * (L * L + D * D)
    return {"plate_mass_fraction": f, "plate_mass_kg": mp, "shell_mass_kg": ms, "plate_height_m": t,
            "plate_centre_z_m": zp, "com_offset_z_m": dz, "inertia": (ixx, iyy, izz)}


def fill_duck_entries(cfg: dict, ducks) -> None:
    """Give every duck in `ducks` a config entry (spawn pose and policy): ducks beyond those in the file get duck_a's
    policy and a spawn line 0.20 m apart across y, centred (the two-duck defaults are 0.10 and -0.10)."""
    n = len(ducks)
    for k, d in enumerate(ducks):
        if d not in cfg:
            a = cfg["duck_a"]
            cfg[d] = {"x": float(a["x"]), "y": float(0.10 * (n - 1) - 0.20 * k), "yaw": float(a["yaw"]), "policy": a["policy"]}


def _quat_yaw(yaw: float):
    return [math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]


def _bam_convert(spec: mujoco.MjSpec, bam_model) -> List[str]:
    """infer_policy.load_mujoco_with_bam's actuator conversion, applied to an in-memory spec.

    Position actuators -> torque motors with the voltage-bounded forcerange; their joints'
    damping/frictionloss zeroed (BAM rewrites them every step) and the stiff friction constraint.
    Returns the converted actuator names (both ducks, prefixed).
    """
    force_limit = bam_model.actuator.vin * bam_model.kt.value / bam_model.R.value
    joints = {j.name: j for j in spec.joints}
    names = []
    for act in spec.actuators:
        tgt = act.target
        tgt_name = tgt.name if hasattr(tgt, "name") else str(tgt)
        if "passive_" in tgt_name:          # upstream: startswith("passive_"); ours carry a prefix
            continue
        act.set_to_motor()
        act.forcelimited = True
        act.forcerange = (-force_limit, force_limit)
        act.ctrllimited = False
        act.gear = [1.0, 0, 0, 0, 0, 0]
        names.append(act.name)
        joint = joints.get(tgt_name)
        if joint is not None:
            joint.damping = np.zeros((3, 1))
            joint.frictionloss = 0.0
            joint.solref_friction = _IP.BAM_STIFF_SOLREF_FRICTION
            joint.solimp_friction = _IP.BAM_STIFF_SOLIMP_FRICTION
    return names


def build_spec(cfg: dict, ducks=None) -> mujoco.MjSpec:
    """The world as an MjSpec (actuators still MJCF position servos): the ducks (env.n_ducks of them by default), the
    box and the target."""
    ducks = duck_names(n_ducks(cfg)) if ducks is None else tuple(ducks)
    spec = mujoco.MjSpec.from_file(BASE_XML)
    for duck in ducks:
        # a fresh spec per attach: attach renames the child spec it is given
        child = mujoco.MjSpec.from_file(ROBOT_XML)
        frame = spec.worldbody.add_frame()
        spec.attach(child, frame=frame, prefix=PREFIX[duck])
    b = cfg["box"]
    half = box_half(cfg)
    body = spec.worldbody.add_body(name="box", pos=[b["x"], b["y"], half[2]],
                                   quat=_quat_yaw(math.radians(b["yaw"])))
    body.add_freejoint(name="box_free")
    body.add_geom(name="box_geom", type=mujoco.mjtGeom.mjGEOM_BOX, size=list(half),
                  mass=float(b["mass"]), rgba=[0.75, 0.45, 0.2, 1])
    dz = box_com_offset(cfg)
    if dz != 0.0:
        # a weighted bottom (box_ballast): the body gets its mass, centre of mass and inertia as an explicit inertial
        # at BUILD time, so MuJoCo compiles its weights from them. The geom (the outside of the box) is the same one,
        # and the body frame stays at the geometric centre, so positions, overlap and contacts read as before.
        bal = box_ballast([2 * h for h in half], float(b["mass"]), dz)
        body.explicitinertial = True
        body.mass = float(b["mass"])
        body.ipos = [0.0, 0.0, dz]
        body.iquat = [1.0, 0.0, 0.0, 0.0]
        body.inertia = list(bal["inertia"])
    t = cfg["target"]
    spec.worldbody.add_geom(name="target", type=mujoco.mjtGeom.mjGEOM_BOX,
                            size=[t["size"][0] / 2, t["size"][1] / 2, 0.0005],
                            pos=[t["x"], t["y"], 0.0006], quat=_quat_yaw(math.radians(t["yaw"])),
                            contype=0, conaffinity=0, rgba=list(TARGET_RGBA))
    return spec


class CoPushSim:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.ducks = duck_names(n_ducks(cfg))            # the ducks of this world, in order (duck_a first)
        fill_duck_entries(cfg, self.ducks)
        self.box_half = box_half(cfg)
        self.box_size = (2 * self.box_half[0], 2 * self.box_half[1])   # length, width (m), for the overlap
        ip = _IP
        act = cfg["actuator"]
        vdg = act["vin_drop_gain"] if act["vin_drop_gain"] > 0 else None
        self.bam_model = ip.load_bam_model(ip.BAM_KP_FW, act["vin"], None)
        self.spec = build_spec(cfg, self.ducks)
        names = _bam_convert(self.spec, self.bam_model)
        self.m = m = self.spec.compile()
        m.opt.timestep = SIM_DT
        self.d = d = mujoco.MjData(m)

        from bam.mujoco import MujocoController
        paths = {n: policy_path(cfg, n) for n in cfg["policies"]}
        missing = [p for p in paths.values() if not os.path.exists(p)]
        if missing:
            raise FileNotFoundError("policy file(s) missing, run scripts/fetch_policies.sh:\n  " + "\n  ".join(missing))
        sessions = load_sessions(paths)
        self.bam: Dict[str, object] = {}
        self.pol: Dict[str, DuckPolicy] = {}
        self._free: Dict[str, Tuple[int, int]] = {}
        for duck in self.ducks:
            prefix = PREFIX[duck]
            own = [n for n in names if n.startswith(prefix)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.bam[duck] = MujocoController(self.bam_model, own, m, d,
                                                  vin_drop_gain=vdg, vin_min=ip.BAM_VIN_MIN)
            self.pol[duck] = DuckPolicy(m, d, prefix, self.bam[duck], sessions, cfg[duck]["policy"])
            j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, prefix + "trunk_base_freejoint")
            self._free[duck] = (int(m.jnt_qposadr[j]), int(m.jnt_dofadr[j]))
        jb = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "box_free")
        self._box = (int(m.jnt_qposadr[jb]), int(m.jnt_dofadr[jb]))
        self.box_geom = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "box_geom")
        self.box_body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "box")
        # BAM's update() writes per-step friction/damping into the MODEL (dof_frictionloss,
        # dof_damping), which mj_resetData does not touch; reset() restores these compiled values,
        # or every episode after the first would start from the last one's frictions
        self._dof_frictionloss0 = m.dof_frictionloss.copy()
        self._dof_damping0 = m.dof_damping.copy()
        self._box_mass0 = float(m.body_mass[self.box_body])
        self._box_inertia0 = m.body_inertia[self.box_body].copy()
        self.target_geom = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "target")

        # geom -> (duck, body-part group), for robot geoms only (b0lib.BODY_GROUPS on unprefixed names)
        self.geom_owner: Dict[int, Tuple[str, str]] = {}
        for g in range(m.ngeom):
            bname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or ""
            for duck in self.ducks:
                prefix = PREFIX[duck]
                if bname.startswith(prefix):
                    self.geom_owner[g] = (duck, _B0.body_group(bname[len(prefix):]))
        self._cos_fall = math.cos(math.radians(FALL_TILT_DEG))
        self._f6 = np.zeros(6)
        # env.push_log (off by default, copush.pushlog): also keep each duck's signed contact force on the box (along and
        # across box -> target) and its turning moment about the box centre. Read-only sums; the physics is untouched
        self.push_log = bool((cfg.get("env") or {}).get("push_log", False))
        self.events: List[Tuple[float, str, str]] = []
        self.reset()

    # ── episode ─────────────────────────────────────────────────────────────
    def reset(self) -> dict:
        """Put every duck, the box and the policies back to the config's start state."""
        m, d, cfg = self.m, self.d, self.cfg
        mujoco.mj_resetData(m, d)
        m.dof_frictionloss[:] = self._dof_frictionloss0
        m.dof_damping[:] = self._dof_damping0
        for duck in self.ducks:
            qa, _ = self._free[duck]
            c = cfg[duck]
            d.qpos[qa:qa + 7] = [c["x"], c["y"], SPAWN_Z, *_quat_yaw(math.radians(c["yaw"]))]
            pol = self.pol[duck]
            d.qpos[pol.qpos_idx] = pol.default_pose
        qb, _ = self._box
        b = cfg["box"]
        d.qpos[qb:qb + 7] = [b["x"], b["y"], self.box_half[2], *_quat_yaw(math.radians(b["yaw"]))]
        for duck in self.ducks:
            self.bam[duck].reset(d.qpos)
            self.bam[duck].last_ts = d.time
            self.pol[duck].reset()
            self.pol[duck].set_policy(cfg[duck]["policy"])
        mujoco.mj_forward(m, d)
        self.t = 0.0
        self.fallen = {k: False for k in self.ducks}
        self.contact_step = {k: {} for k in self.ducks}        # impulse by part, last control step
        self.contact_total = {k: {} for k in self.ducks}       # impulse by part, since reset
        self.push_step = {k: 0.0 for k in self.ducks}          # N toward the target, last control step
        self.force_step = {k: 0.0 for k in self.ducks}         # N contact force magnitude, last control step
        self.signed_step = {k: (0.0, 0.0, 0.0) for k in self.ducks}   # push log: N along, N across, N m torque, last control step
        self.events.append((0.0, "reset", "scene reset"))
        return self.get_state()

    def mark_start(self) -> dict:
        """Start the episode clock here (after a settle phase): t = 0, contact totals and the
        sticky fall flags cleared. Physics state is untouched."""
        self.t = 0.0
        self.contact_total = {k: {} for k in self.ducks}
        self.fallen = {k: self._is_fallen(k) for k in self.ducks}
        self.events = []
        return self.get_state()

    def set_box_mass(self, mass: float) -> None:
        """Change the box mass (inertia scaled with it). Takes effect immediately; call reset() after."""
        self.cfg["box"]["mass"] = float(mass)
        self.m.body_mass[self.box_body] = mass
        self.m.body_inertia[self.box_body] = self._box_inertia0 * (mass / self._box_mass0)

    def set_policy(self, duck: str, name: str) -> None:
        k = duck_key(duck)
        if self.pol[k].policy != name:
            self.pol[k].set_policy(name)
            self.events.append((self.t, "policy", f"{k} -> {name}"))

    def toggle_policy(self, duck: str) -> str:
        k = duck_key(duck)
        new = "shoepush" if self.pol[k].policy == "velstand" else "velstand"
        self.set_policy(k, new)
        return new

    def pop_events(self) -> List[Tuple[float, str, str]]:
        ev, self.events = self.events, []
        return ev

    # ── stepping ────────────────────────────────────────────────────────────
    def step(self, commands: Optional[dict] = None, duration: float = CONTROL_DT) -> dict:
        """Advance `duration` seconds (whole control steps, at least one).

        commands: {"A": (vx, vy, vyaw), "B": ...} in each duck's body frame (keys A to E or
        duck_a to duck_e). A duck left out keeps its previous command.
        """
        for name, cmd in (commands or {}).items():
            self.pol[duck_key(name)].set_cmd(*(float(c) for c in cmd))
        n = max(1, int(round(duration / CONTROL_DT)))
        for _ in range(n):
            self._control_step()
        return self.get_state()

    def _control_step(self) -> None:
        m, d = self.m, self.d
        ducks = self.ducks
        for duck in ducks:
            self.pol[duck].step()
        step_imp = {k: {} for k in ducks}
        push = {k: 0.0 for k in ducks}
        fmag = {k: 0.0 for k in ducks}
        qb, _ = self._box
        tg = self.cfg["target"]
        u = np.array([tg["x"] - d.qpos[qb], tg["y"] - d.qpos[qb + 1], 0.0])
        u /= max(np.linalg.norm(u), 1e-9)            # box -> target, at the start of this control step
        plog = self.push_log
        if plog:
            left = np.array([-u[1], u[0], 0.0])      # across the box -> target direction, to its left
            signed = {k: [0.0, 0.0, 0.0] for k in ducks}
        for _ in range(DECIMATION):
            for duck in ducks:
                self.bam[duck].update()
            mujoco.mj_step(m, d)
            fvec = {k: np.zeros(3) for k in ducks}
            if d.ncon:
                geoms = d.contact.geom[:d.ncon]
                for ci in np.nonzero((geoms == self.box_geom).any(axis=1))[0]:
                    g1, g2 = geoms[ci]
                    other = g2 if g1 == self.box_geom else g1
                    owner = self.geom_owner.get(int(other))
                    if owner is None:
                        continue
                    mujoco.mj_contactForce(m, d, int(ci), self._f6)
                    duck, grp = owner
                    step_imp[duck][grp] = step_imp[duck].get(grp, 0.0) + float(abs(self._f6[0])) * SIM_DT
                    # contact frame rows: normal (geom1 -> geom2), then tangents; f6[:3] is the force
                    # geom1 exerts on geom2 in that frame, so flip it when the box is geom1
                    f_on_box = d.contact.frame[ci].reshape(3, 3).T @ self._f6[:3]
                    fvec[duck] += f_on_box if g2 == self.box_geom else -f_on_box
                    if plog:                         # the moment of this contact's force about the box centre (z)
                        fb = f_on_box if g2 == self.box_geom else -f_on_box
                        r = d.contact.pos[ci] - d.xpos[self.box_body]
                        signed[duck][2] += float(r[0] * fb[1] - r[1] * fb[0]) / DECIMATION
            for duck in ducks:
                # clipped per substep, then averaged over the substeps
                push[duck] += max(0.0, float(fvec[duck] @ u)) / DECIMATION
                fmag[duck] += float(np.linalg.norm(fvec[duck])) / DECIMATION
                if plog:
                    signed[duck][0] += float(fvec[duck] @ u) / DECIMATION
                    signed[duck][1] += float(fvec[duck] @ left) / DECIMATION
        self.t = round(self.t + CONTROL_DT, 10)
        for duck in ducks:
            self.push_step[duck], self.force_step[duck] = push[duck], fmag[duck]
            if plog:
                self.signed_step[duck] = tuple(signed[duck])
            self.contact_step[duck] = step_imp[duck]
            tot = self.contact_total[duck]
            for grp, v in step_imp[duck].items():
                tot[grp] = tot.get(grp, 0.0) + v
            if not self.fallen[duck] and self._is_fallen(duck):
                self.fallen[duck] = True
                self.events.append((self.t, "fall", f"{duck} fell"))

    def _is_fallen(self, duck: str) -> bool:
        qa, _ = self._free[duck]
        q = self.d.qpos[qa + 3:qa + 7]
        up_z = 1 - 2 * (q[1] ** 2 + q[2] ** 2)
        return bool(up_z < self._cos_fall or self.d.qpos[qa + 2] < FALL_Z)

    # ── state ───────────────────────────────────────────────────────────────
    def get_state(self) -> dict:
        """copush.state-shaped dict plus extras.

        duck_a / duck_b: position (x, y), yaw (rad), velocity (vx, vy) world frame, trunk_z,
            gravity (projected, body frame), tilt_deg, fallen, policy, cmd (vx, vy, vyaw)
        box: position, yaw, velocity, z;  goal: position, yaw, size
        box_to_target (m), yaw_error (rad; the box is 180-degree symmetric), inside (box centre
            within the target rectangle), overlap (0 to 1: the fraction of the box footprint inside the target
            rectangle, copush.overlap; computed from the poses, read-only)
        contact[duck]: impulse / by_part over the last control step (N*s), total / total_by_part
            since reset; in_contact = any impulse in the last control step
        fallen[duck]: tilt > 60 deg or trunk z < 0.07 at any point since reset (sticky); the
            duck's own `down` is the same test right now (it can go back to False)
        box also has yaw_rate (rad/s) and tilt_deg; contact[duck] also has push_force (N, the duck's
            contact force on the box along box->target, negatives clipped to 0 per physics substep,
            averaged over the control step) and force (mean |contact force| on the box, N)
        """
        d = self.d
        st: dict = {"t": self.t}
        for duck in self.ducks:
            qa, va = self._free[duck]
            q = d.qpos[qa + 3:qa + 7]
            pol = self.pol[duck]
            grav = pol.projected_gravity()
            st[duck] = {
                "position": (float(d.qpos[qa]), float(d.qpos[qa + 1])),
                "yaw": _B0.yaw_of(q),
                "velocity": (float(d.qvel[va]), float(d.qvel[va + 1])),
                "trunk_z": float(d.qpos[qa + 2]),
                "gravity": tuple(float(g) for g in grav),
                "tilt_deg": math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (q[1] ** 2 + q[2] ** 2))))),
                "fallen": self.fallen[duck],
                "down": self._is_fallen(duck),
                "policy": pol.policy,
                "cmd": pol.cmd,
            }
        qb, vb = self._box
        box_xy = (float(d.qpos[qb]), float(d.qpos[qb + 1]))
        box_yaw = _B0.yaw_of(d.qpos[qb + 3:qb + 7])
        bq = d.qpos[qb + 3:qb + 7]
        st["box"] = {"position": box_xy, "yaw": box_yaw,
                     "velocity": (float(d.qvel[vb]), float(d.qvel[vb + 1])), "z": float(d.qpos[qb + 2]),
                     "yaw_rate": float(d.qvel[vb + 5]),
                     "tilt_deg": math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (bq[1] ** 2 + bq[2] ** 2)))))}
        t = self.cfg["target"]
        goal_xy, goal_yaw = (float(t["x"]), float(t["y"])), math.radians(t["yaw"])
        st["goal"] = {"position": goal_xy, "yaw": goal_yaw, "size": tuple(t["size"])}
        st["box_to_target"] = position_error(box_xy, goal_xy)
        st["yaw_error"] = orientation_error(box_yaw, goal_yaw, symmetric=True)
        dx, dy = box_xy[0] - goal_xy[0], box_xy[1] - goal_xy[1]
        lx = dx * math.cos(goal_yaw) + dy * math.sin(goal_yaw)
        ly = -dx * math.sin(goal_yaw) + dy * math.cos(goal_yaw)
        st["inside"] = abs(lx) <= t["size"][0] / 2 and abs(ly) <= t["size"][1] / 2
        st["overlap"] = overlap_fraction(box_xy, box_yaw, self.box_size, goal_xy, goal_yaw, t["size"])
        st["contact"] = {
            duck: {"impulse": sum(self.contact_step[duck].values(), 0.0),
                   "by_part": dict(self.contact_step[duck]),
                   "in_contact": bool(self.contact_step[duck]),
                   "push_force": self.push_step[duck],
                   "force": self.force_step[duck],
                   "total": sum(self.contact_total[duck].values(), 0.0),
                   "total_by_part": dict(self.contact_total[duck])}
            for duck in self.ducks}
        if self.push_log:
            for duck in self.ducks:
                a, c, tq = self.signed_step[duck]
                st["contact"][duck].update(force_along=a, force_across=c, torque=tq)
        st["fallen"] = dict(self.fallen)
        return st
