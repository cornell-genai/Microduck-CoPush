"""Gymnasium environment for the high-level CoPush coordinator (RL plan steps 1 and 3).

The learner sets each duck's forward speed and turn rate every 0.2 s; the frozen ONNX policies
(velstand, Shoe Push) still decide the joints at 50 Hz. Run with the RL overlay:

    scripts/rl.sh -c "from copush.env import CoPushEnv; ..."      # or scripts/rl.sh my_script.py

    env = CoPushEnv()                      # configs/copush.yaml: fixed start, heavy box, reward v1.1-t130
    obs, info = env.reset(seed=0)
    obs, reward, terminated, truncated, info = env.step(env.action_space.sample())

Action (4, in [-1, 1]): [A vx, A vyaw, B vx, B vyaw] -> vx = 0.15 (a + 1) in [0, 0.3] m/s,
vyaw = 1.5 a in [-1.5, 1.5] rad/s. Action 0 is therefore vx 0.15 (a slow walk), not standing.

Observation (21, OBS_NAMES), all in the TARGET's frame (x along the target's yaw):
    box position - target (2), box yaw error as sin/cos of 2x (2; the box is 180-degree
    symmetric), box velocity (2), box yaw rate (1),
    per duck: position - box (2), heading sin/cos (2), touching box (1), on Shoe Push (1),
    forward speed (1)

N ducks (Stage 3, env.n_ducks, default 2 = everything above unchanged): the world holds duck_a .. up to duck_e
(copush.sim.ALL_DUCKS), `env.ducks` lists them. The central action is 2N numbers, [A vx, A vyaw, B vx, B vyaw, C vx,
...] in that order, and the central observation is 7 + 7N numbers: the box block, then each duck's block in the same
order (obs_names(env.ducks)). At an in-contact start the ducks stand evenly spaced along the box's back face, duck_a
on the LEFT of the push direction and the others to its right (docking_spots). box.size sets the box (length, width,
height) for the wider N-duck boxes; the target size is target.size as before. Chirps and vision are two-duck only.

Policy switching is automatic: velstand until the duck touches the box, Shoe Push from then on,
back to velstand after env.lose_contact_s without contact (Shoe Push falls without a box).

Episodes: env.max_steps steps (130 = 26 s for the default heavy box; the light box used 100 = 20 s), ended early by TaskReward (success, fall, box
tipped/lost). env.layout picks a start mode and target from `layouts`:
    close (default): start_mode in_contact, target 0.40 m straight ahead of the box. Both ducks
        are placed against the box's long face (the side away from the target), contact_spacing
        apart, stand for settle_s on velstand, then switch to Shoe Push; the episode clock starts
        after that.
    hard: start_mode approach, the original scene (walk 0.35 m to the box, target 0.85 m away).
Fixed box by default; env.randomize samples it from env.random using the env's np_random.
env.box_start (off) instead offsets the box pose from box.x / box.y / box.yaw, uniform in +-scale x
dx / dy / dyaw (mass fixed), with the ducks still placed in contact; set_box_range(scale) widens it.
With box_start.hard_frac > 0 that fraction of starts draws its yaw offset from [hard_min_dyaw, dyaw]
(the long-turn side) and the rest from [-dyaw, hard_min_dyaw). With box_start.turn_frac > 0 (n2) that fraction of
starts is instead redrawn, from the same uniform range, until its turn angle (copush.pushlog.start_turn_deg: how far
the pushing face is off the bearing to the target) is above turn_min_deg in size; the rest are plain uniform draws
(copush.rl_callbacks.BoxRangeCallback). reset(options={"box": {"x", "y", "yaw"}}) starts from an
explicit box pose instead (test sets, scripts/rl/test_set.py). Seeds in
env.heldout_seeds are refused with split="train" (keep them for eval). env.curriculum (off) moves
the target with set_curriculum_level(k), driven by copush.rl_callbacks.CurriculumCallback.

Overlap (h3, copush.overlap): the state carries `overlap`, the fraction of the box footprint inside the target. Always
measured: episode stats final_overlap, max_overlap, overlap_at_centre_entry, and both success rules (success_centre /
success_overlap with their steps: the rule's condition held for success_hold_s at the end of some env step). Which rule
ENDS the episode is reward.success_rule (centre by default; overlap needs overlap >= reward.success_overlap instead of the
centre being inside); reward.w_overlap (0 = off) pays for the change in overlap each step.

Reward: TaskReward(effective_reward(cfg)), i.e. reward.version from reward_versions. A fall counts
once a duck has been down fall_min_down_s without a break (v1: immediately).

set_hold(duck, True) keeps a duck on velstand even while it touches the box (scripted baselines use
it to stand still: Shoe Push keeps nudging the box at zero command); the action space has no such
switch unless env.stand_still.enabled (OFF by default): then a duck whose commanded forward speed
is below env.stand_still.vx_threshold is held on velstand at zero speed (no turning) for that
step, and released as soon as its command is above it again. Every policy switch opens a SWITCH_WINDOW_S window in `switch_log`: lowest trunk z, worst
tilt, whether a fall was counted, how far the box moved.

Logging (log_dir set): env_steps.csv, one row per env step with every reward term, per-duck
contact time / push force / contact force, the balance b and the termination reason; events.log
with RewardMonitor flags, policy switches and falls.
"""
from __future__ import annotations

import copy
import csv
import math
import os
from typing import Optional

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from copush import cooperation
from copush.chirp import ChirpSensor
from copush.config import effective_reward, load_config
from copush.massrange import check_points, limit_for_mass
from copush.pushlog import start_turn_deg, step_record
from copush.rewards import TERMS, RewardMonitor, StepSummary, TaskReward, balance
from copush.sim import ALL_DUCKS, BOX_HALF, CONTROL_DT, DUCKS, LETTER, CoPushSim
from copush.state import wrap_angle
from copush.vision import visible

VX_MAX, VYAW_MAX = 0.3, 1.5
SWITCH_WINDOW_S = 1.0
STUMBLE_TILT_DEG, STUMBLE_Z = 26.0, 0.095     # copush.metrics upright thresholds (gravity_z -0.90)
_BOX_OBS = ["box_x", "box_y", "box_sin2e", "box_cos2e", "box_vx", "box_vy", "box_yaw_rate"]
_DUCK_OBS = ("dx", "dy", "sin_h", "cos_h", "contact", "shoepush", "speed")


def obs_names(ducks=DUCKS) -> list:
    """The central observation's entries: the box block, then one block per duck in `ducks` order."""
    return _BOX_OBS + [f"{d[-1]}_{n}" for d in ducks for n in _DUCK_OBS]


def log_columns(ducks=DUCKS) -> list:
    return (["episode", "step", "t"] + [f"{d[-1]}_{n}" for d in ducks for n in ("vx", "vyaw")]
            + [f"r_{k}" for k in TERMS] + ["reward", "return", "box_to_target", "yaw_error_deg",
                                           "inside", "overlap", "box_tilt_deg", "b"]
            + [f"{d[-1]}_{n}" for d in ducks
               for n in ("policy", "contact_time", "push_force", "contact_force", "fallen", "down")]
            + ["reason", "flags"])


OBS_NAMES = obs_names(DUCKS)                   # the two-duck observation (21), a list as before
LOG_COLUMNS = log_columns(DUCKS)
_LETTERS = [LETTER[d] for d in DUCKS]


def action_to_cmd(a) -> dict:
    """[A vx, A vyaw, B vx, B vyaw, ...] in [-1, 1] -> {"A": (vx, 0, vyaw), "B": ..., ...}: one pair per duck."""
    a = np.clip(np.asarray(a, dtype=np.float64), -1.0, 1.0)
    if a.shape[0] % 2:
        raise ValueError(f"the action has 2 numbers per duck, got {a.shape[0]}")
    return {LETTER[d]: (0.5 * VX_MAX * (a[2 * k] + 1), 0.0, VYAW_MAX * a[2 * k + 1])
            for k, d in enumerate(ALL_DUCKS[:a.shape[0] // 2])}


def cmd_to_action(*vals) -> np.ndarray:
    """(vx_a, vyaw_a, vx_b, vyaw_b, ...) in m/s and rad/s -> the action vector (2 numbers per duck)."""
    if len(vals) % 2:
        raise ValueError(f"cmd_to_action takes vx, vyaw per duck, got {len(vals)} values")
    out = []
    for k in range(0, len(vals), 2):
        out += [vals[k] / (0.5 * VX_MAX) - 1, vals[k + 1] / VYAW_MAX]
    return np.array(out, dtype=np.float32)


def docking_spots(box: dict, target: dict, setback: float, spacing: float, noise: Optional[dict] = None,
                  n: int = 2, max_offset: Optional[float] = None) -> dict:
    """The in-contact start poses for a box pose: {duck: (x, y, yaw_deg)}. box and target are {"x", "y"} plus box
    "yaw" in degrees. The n ducks stand `setback` behind the box centre on the long face away from the target, facing
    it, evenly spaced `spacing` apart along the long axis and centred on the box: duck A on the left of the push
    direction, then B, C, ... to its right (start noise: `noise` offsets each heading and setback and the spacing, as
    in CoPushEnv._place_in_contact; the spacing offset applies to every gap). Invariant to a 180-degree box yaw.
    n = 2 gives exactly the two-duck placement every result before Stage 3 used; n = 1 puts duck A on the centre line.
    max_offset (n > 2 only; CoPushEnv passes the box's half length): no duck's centre goes past it along the box, so
    the spacing noise, which widens every gap, cannot push an outer duck off the end of a long box."""
    from copush.sim import duck_names
    b = math.radians(box["yaw"])
    t = (math.cos(b), math.sin(b))                     # long axis
    nrm = (-math.sin(b), math.cos(b))                  # long-face normal
    side = 1.0 if (target["x"] - box["x"]) * nrm[0] + (target["y"] - box["y"]) * nrm[1] >= 0 else -1.0
    face = (side * nrm[0], side * nrm[1])              # push direction
    yaw = math.degrees(math.atan2(face[1], face[0]))
    gap = spacing + (noise["spacing"] if noise else 0.0)
    # duck A on the left of the push direction, as in the approach layout
    left = (-face[1], face[0])
    sgn = 1.0 if left[0] * t[0] + left[1] * t[1] >= 0 else -1.0
    out = {}
    for k, duck in enumerate(duck_names(n)):
        back = setback + (noise["setback"][duck] if noise else 0.0)
        cx, cy = box["x"] - face[0] * back, box["y"] - face[1] * back
        off = sgn * (((n - 1) / 2 - k) * gap)          # n = 2: exactly +-gap / 2, as before
        if max_offset is not None and n > 2:
            off = max(-max_offset, min(max_offset, off))
        out[duck] = (cx + off * t[0], cy + off * t[1], yaw + (noise["heading"][duck] if noise else 0.0))
    return out


START_MIN_DUCK_GAP_M = 0.12        # start noise: duck centers closer than this = the ducks overlap
START_MAX_BOX_SHIFT_M = 0.01       # start noise: the box moved more than this while settling = a duck was placed into it
START_MAX_BOX_TURN_DEG = 2.0


class CoPushEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, cfg: Optional[dict] = None, log_dir: Optional[str] = None, split: str = "train"):
        super().__init__()
        self.cfg = copy.deepcopy(cfg if cfg is not None else load_config())
        self.ecfg = self.cfg["env"]
        self.layout = self.cfg["layouts"][self.ecfg["layout"]]
        self.cfg["target"].update(self.layout["target"])
        self.start_mode = self.layout["start_mode"]
        if self.start_mode not in ("in_contact", "approach"):
            raise ValueError(f"start_mode must be in_contact or approach, got {self.start_mode!r}")
        self.rcfg = effective_reward(self.cfg)
        self.task = TaskReward(self.rcfg)
        # per-episode box task (off by default): env.max_steps_by_mass = [[mass, steps], ...] makes the episode's step limit a
        # function of its box mass; reward.time_penalty_total makes the per-step time penalty total / that episode's limit
        pts = self.ecfg.get("max_steps_by_mass")
        self.limit_points = None if pts is None else check_points(pts)
        tpt = self.rcfg.get("time_penalty_total")
        self.time_penalty_total = None if tpt is None else float(tpt)
        if self.time_penalty_total is not None and self.time_penalty_total <= 0:
            raise ValueError(f"reward.time_penalty_total must be positive, got {tpt!r}")
        self.max_steps = int(self.ecfg["max_steps"])         # this episode's step limit (set at every reset)
        self.sim = CoPushSim(self.cfg)                       # shares self.cfg (randomize edits its box)
        self.ducks = self.sim.ducks                          # ("duck_a", "duck_b", ...): env.n_ducks of them
        self.n_ducks = len(self.ducks)
        self.letters = [LETTER[d] for d in self.ducks]       # the command keys "A", "B", ...
        self.obs_names = obs_names(self.ducks)
        self.log_columns = log_columns(self.ducks)
        self.box0 = dict(self.cfg["box"])
        sn = self.cfg.get("start_noise") or {}
        self.start_noise = {k: float(sn.get(k, 0.0)) for k in ("duck_heading_std_deg", "duck_spacing_std_m", "duck_setback_std_m")}
        if min(self.start_noise.values()) < 0:
            raise ValueError("start_noise standard deviations must not be negative")
        self.start_noise_on = max(self.start_noise.values()) > 0
        # optional hard limits per term (None = the 3-sigma clip, as before); setback has separate back (+) and forward (-) limits
        lim = {k: sn.get(k) for k in ("duck_heading_limit_deg", "duck_spacing_limit_m",
                                      "duck_setback_back_limit_m", "duck_setback_forward_limit_m")}
        if any(v is not None and float(v) < 0 for v in lim.values()):
            raise ValueError("start_noise limits must not be negative (the forward setback limit is a distance, e.g. 0.02)")
        self.start_noise_limits = {k: None if v is None else float(v) for k, v in lim.items()}
        self.max_resamples = int(sn.get("max_resamples", 20))
        self.start_draws = self.start_resamples = 0                 # resample rate = start_resamples / start_draws
        mr = self.cfg["box"].get("mass_range")                # randomized box mass (each reset), or None
        self.mass_range = None if mr is None else (float(mr[0]), float(mr[1]))
        if self.mass_range and not 0 < self.mass_range[0] <= self.mass_range[1]:
            raise ValueError(f"box.mass_range must be [lo, hi] with 0 < lo <= hi, got {mr!r}")
        self.target0 = dict(self.cfg["target"])
        self.curriculum_level = 0
        self.box_scale = float(self.ecfg["box_start"]["scale"])
        if self.ecfg["curriculum"]["enabled"]:
            self.set_curriculum_level(0)
        self.n_ctrl = max(1, int(round(self.ecfg["step_s"] / CONTROL_DT)))
        self.dt = self.n_ctrl * CONTROL_DT
        self.split = split
        self.heldout = tuple(self.ecfg["heldout_seeds"])
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2 * self.n_ducks,), dtype=np.float32)
        self.history_steps = int((self.cfg.get("obs") or {}).get("history_steps", 1))   # observations stacked, newest first
        if self.history_steps < 1:
            raise ValueError(f"obs.history_steps must be at least 1, got {self.history_steps}")
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(len(self.obs_names) * self.history_steps,),
                                            dtype=np.float32)
        from copush.neighbours import settings as _nb_settings
        self.neighbours = _nb_settings(self.cfg)                  # obs.neighbours (copush.neighbours), None when off
        self._nb_rng = None
        self.monitor = RewardMonitor()
        self.episode = 0
        self.log_dir = log_dir
        self._csv = self._events = None
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
            self._csv_file = open(os.path.join(log_dir, "env_steps.csv"), "w", newline="")
            self._csv = csv.DictWriter(self._csv_file, fieldnames=self.log_columns)
            self._csv.writeheader()
            self._events = open(os.path.join(log_dir, "events.log"), "w")
        self.chirp = ChirpSensor(self.cfg["chirp"], self.dt) if self.cfg.get("chirp", {}).get("enabled") else None
        vis = self.cfg.get("vision") or {}
        if vis.get("occlusion") and not vis.get("enabled"):
            raise ValueError("vision.occlusion needs vision.enabled")
        if (self.chirp or vis.get("enabled")) and self.n_ducks != 2:
            raise ValueError("chirp and vision (partner sensing) are two-duck features; env.n_ducks is "
                             f"{self.n_ducks}")
        self.vision = ((float(vis["fov_deg"]), float(vis["range_m"]), self.sim.box_half[:2] if vis.get("occlusion") else None)
                       if vis.get("enabled") else None)
        if self.vision and not self.chirp:
            raise ValueError("vision.enabled needs chirp.enabled: out of view, a duck falls back to its last chirp")
        self.state = None
        self.frame_hook = None          # callable(state, return_so_far) after every control step (videos)
        self.hold = {d: False for d in self.ducks}
        self.push_log_on = bool(self.ecfg.get("push_log", False))    # copush.pushlog: one record per env step in self.push_log
        self.push_log = []
        self.stand_still = self.ecfg["stand_still"]
        self.switch_log = []            # one dict per policy switch, across episodes
        self._open_switches = []
        self._last_pol = {}

    # ── episode ─────────────────────────────────────────────────────────────
    def set_curriculum_level(self, level: int) -> int:
        """Target = box start + distances[level] along +x, offsets[level] sideways (clamped)."""
        cur = self.ecfg["curriculum"]
        level = max(0, min(int(level), len(cur["distances"]) - 1))
        self.curriculum_level = level
        self.cfg["target"]["x"] = self.box0["x"] + cur["distances"][level]
        self.cfg["target"]["y"] = self.box0["y"] + cur["offsets"][level]
        return level

    def set_box_range(self, scale: float) -> float:
        """env.box_start: box offsets are sampled from scale x the full range (clamped to [0, 1])."""
        self.box_scale = max(0.0, min(1.0, float(scale)))
        return self.box_scale

    def _draw_start_noise(self) -> dict:
        """Gaussian start noise from the episode's RNG: a heading offset per duck (deg), one change to the distance between
        the ducks (m), a setback change per duck (m; + = farther back from the box, - = forward into it). Each draw is
        clipped at its start_noise limit when one is given, else at 3 standard deviations (the original behavior; the
        RNG draws are the same either way, so configs without limits reproduce exactly)."""
        def g(std, lo=None, hi=None):
            if std <= 0:
                return 0.0
            lo = -3 * std if lo is None else lo
            hi = 3 * std if hi is None else hi
            return float(np.clip(self.np_random.normal(0.0, std), lo, hi))
        sn, lm = self.start_noise, self.start_noise_limits
        sym = lambda v: (None, None) if v is None else (-v, v)                       # noqa: E731
        fwd, back = lm["duck_setback_forward_limit_m"], lm["duck_setback_back_limit_m"]
        sb = (None if fwd is None else -fwd, back)
        return {"heading": {d: g(sn["duck_heading_std_deg"], *sym(lm["duck_heading_limit_deg"])) for d in self.ducks},
                "spacing": g(sn["duck_spacing_std_m"], *sym(lm["duck_spacing_limit_m"])),
                "setback": {d: g(sn["duck_setback_std_m"], *sb) for d in self.ducks}}

    def _start_ok(self, st: dict) -> bool:
        """A noisy start is kept when every duck is upright after settling, no two ducks are on top of each other,
        and the box did not move while settling (a duck placed into the box shoves it)."""
        if any(st[d]["down"] for d in self.ducks):
            return False
        for i, d1 in enumerate(self.ducks):
            for d2 in self.ducks[i + 1:]:
                if math.dist(st[d1]["position"], st[d2]["position"]) < START_MIN_DUCK_GAP_M:
                    return False
        box = self.cfg["box"]
        moved = math.dist(st["box"]["position"], (box["x"], box["y"]))
        turned = abs(math.degrees(wrap_angle(st["box"]["yaw"] - math.radians(box["yaw"]))))
        return moved <= START_MAX_BOX_SHIFT_M and turned <= START_MAX_BOX_TURN_DEG

    def _place_in_contact(self, noise: Optional[dict] = None) -> None:
        """Every duck against the box's long face on the side away from the target, facing it (with start noise:
        each duck's heading and setback, and their spacing, offset by `noise`)."""
        e = self.ecfg
        spots = docking_spots(self.cfg["box"], self.cfg["target"], e["contact_setback"], e["contact_spacing"], noise,
                              n=self.n_ducks, max_offset=float(self.sim.box_half[0]))
        for duck, (x, y, yaw) in spots.items():
            self.cfg[duck].update({"x": x, "y": y, "yaw": yaw})

    def is_heldout(self, seed: int) -> bool:
        return self.heldout[0] <= seed <= self.heldout[1]

    def reset(self, *, seed: Optional[int] = None, options: Optional[dict] = None):
        if seed is not None and self.split == "train" and self.is_heldout(seed):
            raise ValueError(f"seed {seed} is held out for evaluation (env.heldout_seeds); use split='eval'")
        super().reset(seed=seed)
        box = self.cfg["box"]
        bs = self.ecfg["box_start"]
        opts = options or {}
        pose = opts.get("box")
        if pose is not None:                              # an explicit start (test sets)
            box.update({k: float(pose[k]) for k in ("x", "y", "yaw")})
            self.sim.set_box_mass(self.box0["mass"])
        elif bs["enabled"]:
            u = lambda m: self.box_scale * float(self.np_random.uniform(-m, m))   # noqa: E731
            if bs.get("turn_frac", 0.0) > 0:              # n2: this share of starts is redrawn until it is a long turn
                if bs.get("hard_frac", 0.0) > 0:
                    raise ValueError("env.box_start: set turn_frac or hard_frac, not both")
                long_turn = self.np_random.uniform() < bs["turn_frac"]
                tg = self.cfg["target"]
                for _ in range(1000):
                    dx, dy, dyaw = u(bs["dx"]), u(bs["dy"]), u(bs["dyaw"])
                    pose = {"x": self.box0["x"] + dx, "y": self.box0["y"] + dy, "yaw": self.box0["yaw"] + dyaw}
                    if not long_turn or abs(start_turn_deg(pose, tg)) > bs["turn_min_deg"]:
                        break
                else:
                    raise ValueError(f"env.box_start: no start with a turn above {bs['turn_min_deg']} degrees in 1000 draws")
            elif bs.get("hard_frac", 0.0) > 0:
                dx, dy = u(bs["dx"]), u(bs["dy"])
                lo, hi = bs["hard_min_dyaw"], bs["dyaw"]
                hard = self.np_random.uniform() < bs["hard_frac"]
                dyaw = self.box_scale * float(self.np_random.uniform(lo, hi) if hard else self.np_random.uniform(-hi, lo))
            else:
                dx, dy = u(bs["dx"]), u(bs["dy"])
                dyaw = u(bs["dyaw"])
            box.update({"x": self.box0["x"] + dx, "y": self.box0["y"] + dy, "yaw": self.box0["yaw"] + dyaw})
            self.sim.set_box_mass(self.box0["mass"])
        elif self.ecfg["randomize"]:
            r = self.ecfg["random"]
            box["x"] = float(self.np_random.uniform(*r["box_x"]))
            box["y"] = float(self.np_random.uniform(*r["box_y"]))
            box["yaw"] = float(self.np_random.uniform(*r["box_yaw"]))
            self.sim.set_box_mass(float(self.np_random.uniform(*r["box_mass"])))
        else:
            box.update({k: self.box0[k] for k in ("x", "y", "yaw")})
            self.sim.set_box_mass(self.box0["mass"])
        if opts.get("mass") is not None:                  # an explicit mass wins over the config's and over the draw
            self.sim.set_box_mass(float(opts["mass"]))
        elif self.mass_range:                             # a different box mass every episode (seeded by reset)
            self.sim.set_box_mass(float(self.np_random.uniform(*self.mass_range)))
        self._set_episode_limit(opts.get("max_steps"))
        if self.start_mode == "in_contact":
            for attempt in range(self.max_resamples + 1):          # start noise: redraw starts that fail the check
                noise = self._draw_start_noise() if self.start_noise_on else None
                self._place_in_contact(noise)
                self.sim.reset()
                self.sim.step(self._still_cmds(), duration=self.ecfg["settle_s"])
                for d in self.ducks:
                    self.sim.set_policy(d, "shoepush")
                st = self.sim.mark_start()
                if noise is None:
                    break
                self.start_draws += 1
                if self._start_ok(st):
                    break
                self.start_resamples += 1
        else:
            st = self.sim.reset()
        return self._begin_episode(st, f"episode {self.episode + 1} box=({box['x']:.3f},{box['y']:.3f},"
                                       f"{box['yaw']:.1f}deg,{box['mass']:.3f}kg) seed={seed}")

    def _set_episode_limit(self, explicit=None) -> None:
        """This episode's step limit (an explicit options["max_steps"], else the table at the box mass now, else
        env.max_steps) and, with reward.time_penalty_total, its per-step time penalty (total / limit)."""
        if explicit is not None:
            self.max_steps = int(explicit)
        elif self.limit_points is not None:
            self.max_steps = limit_for_mass(self.limit_points, self.cfg["box"]["mass"])
        else:
            self.max_steps = int(self.ecfg["max_steps"])
        if self.time_penalty_total is not None:
            self.task.c["time_penalty"] = self.time_penalty_total / self.max_steps

    def _still_cmds(self) -> dict:
        return {L: (0, 0, 0) for L in self.letters}

    def begin_push_phase(self, settle: bool = True):
        """Start a push episode from where the ducks stand now (after a rendezvous phase, copush.rendezvous): stand
        env.settle_s on velstand at zero command, switch every duck to Shoe Push and restart the episode clock and
        statistics, as an in_contact reset does after placing the ducks. Returns (observation, info) like reset."""
        if settle:
            self.sim.step(self._still_cmds(), duration=self.ecfg["settle_s"])
        for d in self.ducks:
            self.sim.set_policy(d, "shoepush")
        st = self.sim.mark_start()
        return self._begin_episode(st, f"episode {self.episode + 1} push phase after rendezvous")

    def _begin_episode(self, st: dict, note: str):
        box = self.cfg["box"]
        self.state = st
        self._sense(st, None)
        self.sim.pop_events()
        self.monitor.reset()
        self._close_switches(only_done=False)             # windows cut short by the reset
        self.hold = {d: False for d in self.ducks}
        self._last_pol = {d: self.sim.pol[d].policy for d in self.ducks}
        self.episode += 1
        self.steps, self.ret = 0, 0.0
        self.push_log = []
        self.no_contact = {d: 0.0 for d in self.ducks}
        self.success_held = 0.0                           # the held time of the rule that ends the episode
        self.held_c = self.held_o = 0.0                   # held times of the centre rule and of the overlap rule
        self.ov = {"max": st["overlap"], "entry": st["overlap"] if st["inside"] else None,
                   "success_centre_step": None, "success_overlap_step": None}
        D = self.ducks
        self.was_down = {d: False for d in D}
        self.down_run = {d: 0.0 for d in D}
        self.fell = {d: False for d in D}                 # counted falls (fall_min_down_s)
        self.stats = {"terms": {k: 0.0 for k in TERMS}, "push": {d: 0.0 for d in D},
                      "contact_impulse": {d: 0.0 for d in D},
                      "contact_time": {d: 0.0 for d in D}, "stood_up": {d: 0 for d in D},
                      "cmd_vx": {d: 0.0 for d in D},
                      "min_dist": st["box_to_target"], "start_dist": st["box_to_target"], "flags": []}
        self._event(0.0, "reset", note)
        return self._stacked_obs(st), {"box": dict(box), "target": dict(self.cfg["target"])}

    def set_hold(self, duck: str, on: bool) -> None:
        """on: keep `duck` on velstand (switching now if needed); off: automatic switching again."""
        self.hold[duck] = bool(on)
        if on and self.sim.pol[duck].policy != "velstand":
            self.sim.set_policy(duck, "velstand")

    def _track_switches(self, st: dict) -> None:
        """Open a window for every policy change since the last call; update and close windows."""
        for d in self.ducks:
            pol = self.sim.pol[d].policy
            if self._last_pol.get(d, pol) != pol:
                self._open_switches.append({"episode": self.episode, "t": st["t"], "duck": d,
                                            "from": self._last_pol[d], "to": pol, "box0": st["box"]["position"],
                                            "min_z": st[d]["trunk_z"], "max_tilt": st[d]["tilt_deg"],
                                            "fell": False, "left": round(SWITCH_WINDOW_S / CONTROL_DT),
                                            "box_moved": 0.0})
            self._last_pol[d] = pol
        for w in self._open_switches:
            d = w["duck"]
            w["min_z"] = min(w["min_z"], st[d]["trunk_z"])
            w["max_tilt"] = max(w["max_tilt"], st[d]["tilt_deg"])
            w["fell"] |= self.fell[d]
            w["box_moved"] = math.dist(w["box0"], st["box"]["position"])
            w["left"] -= 1
        self._close_switches(only_done=True)

    def _close_switches(self, only_done: bool) -> None:
        keep = []
        for w in self._open_switches:
            if only_done and w["left"] > 0:
                keep.append(w)
                continue
            w = {k: v for k, v in w.items() if k not in ("left", "box0")}
            w["stumble"] = w["max_tilt"] > STUMBLE_TILT_DEG or w["min_z"] < STUMBLE_Z
            self.switch_log.append(w)
        self._open_switches = keep

    def _auto_switch(self, st: dict) -> None:
        for d in self.ducks:
            c = st["contact"][d]["in_contact"]
            self.no_contact[d] = 0.0 if c else self.no_contact[d] + CONTROL_DT
            pol = st[d]["policy"]
            if self.hold[d]:
                if pol != "velstand":
                    self.sim.set_policy(d, "velstand")
            elif pol == "velstand" and c:
                self.sim.set_policy(d, "shoepush")
            elif pol == "shoepush" and self.no_contact[d] >= self.ecfg["lose_contact_s"] - 1e-9:
                self.sim.set_policy(d, "velstand")

    def step(self, action):
        st0 = self.state
        D, LS = self.ducks, self.letters
        n_act = np.asarray(action).reshape(-1).shape[0]
        if n_act != 2 * self.n_ducks:
            raise ValueError(f"the action has 2 numbers per duck ({2 * self.n_ducks}), got {n_act}")
        cmds = action_to_cmd(action)
        both_held = False
        if self.stand_still["enabled"]:                  # commanded vx below the threshold = stand on velstand
            for d, L in zip(D, LS):
                still = cmds[L][0] < self.stand_still["vx_threshold"]
                if still:
                    cmds[L] = (0.0, 0.0, 0.0)
                if still != self.hold[d]:
                    self.set_hold(d, still)
            both_held = all(cmds[L] == (0.0, 0.0, 0.0) for L in LS)
        push = {d: 0.0 for d in D}
        force = {d: 0.0 for d in D}
        ctime = {d: 0.0 for d in D}
        signed = {d: [0.0, 0.0, 0.0] for d in D} if self.push_log_on else None    # push log: along, across, torque
        down_s, flags = 0.0, []
        rc = self.rcfg
        newly_fell = False
        tol = math.radians(rc["success_yaw_deg"])
        by_overlap = rc.get("success_rule", "centre") == "overlap"
        ov_th = float(rc.get("success_overlap", 0.80)) - 1e-9
        self._track_switches(st0)                        # e.g. set_hold() between steps
        for k in range(self.n_ctrl):
            st = self.sim.step(cmds if k == 0 else None)
            self._auto_switch(st)
            if self.frame_hook is not None:
                self.frame_hook(st, self.ret)
            any_down = False
            for d in D:
                c = st["contact"][d]
                push[d] += c["push_force"] / self.n_ctrl
                force[d] += c["force"] / self.n_ctrl
                ctime[d] += CONTROL_DT if c["in_contact"] else 0.0
                if signed is not None:
                    for i_, k_ in enumerate(("force_along", "force_across", "torque")):
                        signed[d][i_] += c[k_] / self.n_ctrl
                down = st[d]["down"]
                self.down_run[d] = self.down_run[d] + CONTROL_DT if down else 0.0
                if not self.fell[d] and down and self.down_run[d] >= rc["fall_min_down_s"] - 1e-9:
                    self.fell[d] = newly_fell = True
                    self._event(st["t"], "fall", f"{d} counted as fallen (down {self.down_run[d]:.2f} s)")
                if self.was_down[d] and not down:
                    self.stats["stood_up"][d] += 1
                self.was_down[d] = down
                any_down |= down
            down_s += CONTROL_DT if any_down else 0.0
            ok_c = st["inside"] and st["yaw_error"] <= tol and not any_down
            ok_o = st["overlap"] >= ov_th and st["yaw_error"] <= tol and not any_down
            self.held_c = self.held_c + CONTROL_DT if ok_c else 0.0
            self.held_o = self.held_o + CONTROL_DT if ok_o else 0.0
            ok = ok_o if by_overlap else ok_c
            self.success_held = self.held_o if by_overlap else self.held_c
            if st["inside"] and self.ov["entry"] is None:
                self.ov["entry"] = st["overlap"]          # the box centre has just come inside
            self._track_switches(st)
            if k < self.n_ctrl - 1:
                flags += self.monitor.update(st, reward=0.0)[1]
        box_xy = st["box"]["position"]
        lost = all(math.dist(box_xy, st[d]["position"]) > rc["box_lost_dist"] for d in D)
        summary = StepSummary(dist_before=st0["box_to_target"], dist_after=st["box_to_target"],
                              yaw_before=st0["yaw_error"], yaw_after=st["yaw_error"],
                              success_held_s=self.success_held,
                              fell=newly_fell, down_s=down_s, box_tilt_deg=st["box"]["tilt_deg"], box_lost=lost,
                              inside=st["inside"], off_box_s=dict(self.no_contact), push=push,
                              both_held=both_held, in_success_state=ok,
                              overlap_before=st0["overlap"], overlap_after=st["overlap"])
        terms, terminated, reason = self.task.step(summary)
        reward = float(sum(terms.values()))
        flags += self.monitor.update(st, reward=reward)[1]
        self.steps += 1
        self.ret += reward
        if signed is not None:
            self.push_log.append(step_record(st0, st, D, self.steps, self.dt, {
                d: {"force": force[d], "push": push[d], "along": signed[d][0], "across": signed[d][1], "torque": signed[d][2],
                    "contact_s": ctime[d]} for d in D}, {d: cmds[L] for d, L in zip(D, LS)}))
        truncated = not terminated and self.steps >= self.max_steps
        if truncated:
            reason = "timeout"
        self.ov["max"] = max(self.ov["max"], st["overlap"])
        if reason in (None, "success", "timeout"):         # both rules are measured whichever one ends the episode
            hold = rc["success_hold_s"] - 1e-9
            if self.ov["success_centre_step"] is None and self.held_c >= hold:
                self.ov["success_centre_step"] = self.steps
            if self.ov["success_overlap_step"] is None and self.held_o >= hold:
                self.ov["success_overlap_step"] = self.steps
        self.state = st
        self._sense(st, st0)
        pv = list(push.values())
        b = balance(min(pv), max(pv))                    # two ducks: balance(F_A, F_B) as before

        s = self.stats
        for k_, v in terms.items():
            s["terms"][k_] += v
        for d, L in zip(D, LS):
            s["push"][d] += push[d] * self.dt
            s["contact_impulse"][d] += force[d] * self.dt
            s["contact_time"][d] += ctime[d]
            s["cmd_vx"][d] += cmds[L][0]
        s["min_dist"] = min(s["min_dist"], st["box_to_target"])
        s["flags"] += flags
        info = {"terms": terms, "b": b, "push_force": push, "contact_force": force,
                "contact_time": ctime, "reason": reason, "flags": flags,
                "box_to_target": st["box_to_target"], "yaw_error": st["yaw_error"], "inside": st["inside"],
                "overlap": st["overlap"]}
        for t, kind, msg in self.sim.pop_events():
            self._event(t, kind, msg)
        for f in flags:
            self._event(st["t"], "SUSPECT", f)
        if reason:
            self._event(st["t"], "end", f"{reason} after {self.steps} steps, return {self.ret:+.3f}")
        if terminated or truncated:
            tot_push = sum(s["push"].values())
            contact_share = cooperation.shares(s["contact_impulse"])
            coop_th = cooperation.threshold_of(self.cfg, self.n_ducks)
            info["episode_stats"] = {
                "n_ducks": self.n_ducks,
                "return": self.ret, "terms": dict(s["terms"]), "reason": reason, "steps": self.steps,
                "fell": dict(self.fell), "stood_up": dict(s["stood_up"]),
                "reward_version": self.rcfg["version"], "layout": self.ecfg["layout"],
                "mass": float(self.cfg["box"]["mass"]), "max_steps": self.max_steps, "time_penalty": self.task.c["time_penalty"],
                "push_share": {d: (s["push"][d] / tot_push if tot_push > 0 else float("nan")) for d in D},
                # cooperation (copush.cooperation): impulses in N s over the episode; contact = force magnitude on the
                # box, push = its part toward the target. cooperative: success and each duck's contact share >= threshold
                # (metrics.cooperative_share x 2 / N: 25% for two ducks, 1 / (2N) in general); min_contact_share is the
                # smallest duck's share (None when nobody touched the box)
                "contact_impulse": dict(s["contact_impulse"]), "push_impulse": dict(s["push"]),
                "contact_share": contact_share, "cooperative_threshold": coop_th,
                "min_contact_share": cooperation.min_share(contact_share),
                "cooperative": cooperation.is_cooperative_shares(reason == "success", contact_share, coop_th),
                "contact_time": dict(s["contact_time"]), "start_dist": s["start_dist"],
                "cmd_vx_mean": {d: s["cmd_vx"][d] / self.steps for d in D},
                "final_dist": st["box_to_target"], "min_dist": s["min_dist"],
                "final_yaw_deg": math.degrees(st["yaw_error"]), "flags": list(s["flags"]),
                "success_rule": rc.get("success_rule", "centre"), "success_overlap_threshold": float(rc.get("success_overlap", 0.80)),
                "final_overlap": st["overlap"], "max_overlap": self.ov["max"], "overlap_at_centre_entry": self.ov["entry"],
                "success_centre": self.ov["success_centre_step"] is not None, "success_centre_step": self.ov["success_centre_step"],
                "success_overlap": self.ov["success_overlap_step"] is not None,
                "success_overlap_step": self.ov["success_overlap_step"]}
        self._log_row(action, terms, reward, st, b, push, force, ctime, reason, flags)
        return self._stacked_obs(st), reward, terminated, truncated, info

    # ── observation ─────────────────────────────────────────────────────────
    def _sense(self, st: dict, prev) -> None:
        """What the controller senses beyond the exact state, added to the state dict (the decentral observations
        read it from there): chirps (copush.chirp), vision (copush.vision) and, with obs.history_steps > 1, the last steps' states
        (st["history"], newest first, without their own history). prev is the previous step's state, None at reset."""
        if self.chirp:                                    # what each duck hears of its partner
            st["chirp"] = self.chirp.reset(st, self.np_random) if prev is None else self.chirp.update(st, self.np_random)
            st["chirp_heading"] = self.chirp.heading
            if self.chirp.heading == "true_held":
                st["chirp_heading_held"] = self.chirp.heading_held()
        if self.vision:                                   # who sees their partner right now (copush.vision)
            st["vision"] = {d: visible(st, d, *self.vision) for d in self.ducks}
        if self.neighbours:                               # what each duck hears of its teammates (copush.neighbours)
            from copush.neighbours import sense
            if prev is None:                              # its own noise generator, seeded once per episode
                self._nb_rng = np.random.default_rng(int(self.np_random.integers(0, 2 ** 31 - 1)))
            st["neighbours"] = sense(st, prev, self.ducks, self.neighbours, self._nb_rng)
        if self.history_steps > 1:
            if prev is None:
                self._past = []
            else:
                self._past = ([{k: v for k, v in prev.items() if k != "history"}] + self._past)[: self.history_steps - 1]
            st["history"] = list(self._past)
            st["history_n"] = self.history_steps

    def _stacked_obs(self, st: dict) -> np.ndarray:
        """The central observation, stacked over obs.history_steps (newest first; the oldest repeats at the start)."""
        if self.history_steps == 1:
            return self._obs(st)
        past = st.get("history", [])
        states = [st] + past + [past[-1] if past else st] * (self.history_steps - 1 - len(past))
        return np.concatenate([self._obs(s) for s in states])

    def _obs(self, st: dict) -> np.ndarray:
        g = st["goal"]
        gx, gy = g["position"]
        c, s = math.cos(g["yaw"]), math.sin(g["yaw"])

        def tf(x, y):                                  # world vector -> target frame
            return c * x + s * y, -s * x + c * y

        bx, by = st["box"]["position"]
        e = wrap_angle(st["box"]["yaw"] - g["yaw"])
        o = [*tf(bx - gx, by - gy), math.sin(2 * e), math.cos(2 * e),
             *tf(*st["box"]["velocity"]), st["box"]["yaw_rate"]]
        for d in self.ducks:
            x, y = st[d]["position"]
            h = st[d]["yaw"] - g["yaw"]
            vx, vy = st[d]["velocity"]
            o += [*tf(x - bx, y - by), math.sin(h), math.cos(h),
                  float(st["contact"][d]["in_contact"]), float(st[d]["policy"] == "shoepush"),
                  vx * math.cos(st[d]["yaw"]) + vy * math.sin(st[d]["yaw"])]
        return np.asarray(o, dtype=np.float32)

    # ── logging ─────────────────────────────────────────────────────────────
    def _event(self, t: float, kind: str, msg: str) -> None:
        if self._events:
            self._events.write(f"ep={self.episode} t={t:7.2f}  {kind:<8} {msg}\n")

    def _log_row(self, action, terms, reward, st, b, push, force, ctime, reason, flags) -> None:
        if not self._csv:
            return
        cm = action_to_cmd(action)
        row = {"episode": self.episode, "step": self.steps, "t": f"{st['t']:.2f}",
               **{f"{d[-1]}_{n}": f"{cm[L][i]:.3f}" for d, L in zip(self.ducks, self.letters) for n, i in (("vx", 0), ("vyaw", 2))},
               **{f"r_{k}": f"{v:.5f}" for k, v in terms.items()},
               "reward": f"{reward:.5f}", "return": f"{self.ret:.5f}",
               "box_to_target": f"{st['box_to_target']:.5f}", "yaw_error_deg": f"{math.degrees(st['yaw_error']):.3f}",
               "inside": int(st["inside"]), "overlap": f"{st['overlap']:.4f}", "box_tilt_deg": f"{st['box']['tilt_deg']:.3f}", "b": f"{b:.4f}",
               "reason": reason or "", "flags": " | ".join(flags)}
        for d in self.ducks:
            p = d[-1]
            row.update({f"{p}_policy": st[d]["policy"], f"{p}_contact_time": f"{ctime[d]:.2f}",
                        f"{p}_push_force": f"{push[d]:.5f}", f"{p}_contact_force": f"{force[d]:.5f}",
                        f"{p}_fallen": int(st[d]["fallen"]), f"{p}_down": int(st[d]["down"])})
        self._csv.writerow(row)

    def close(self) -> None:
        if self._csv:
            self._csv_file.close()
            self._events.close()
            self._csv = self._events = None


def make_env(cfg: Optional[dict] = None, log_dir: Optional[str] = None, split: str = "train"):
    """Factory for vectorized envs (stable_baselines3 SubprocVecEnv, gymnasium vector)."""
    def _thunk():
        return CoPushEnv(cfg, log_dir=log_dir, split=split)
    return _thunk


# ── baseline controllers (obs -> action), for checks and videos ──────────────

VELSTAND_TURN_MIN = 0.5    # rad/s: velstand does not turn in place below this on this harness


class PushSteer:
    """Scripted baseline: per-duck heading hold toward the target; square the box up; stand still.

    Pushing (box outside the target): each duck runs copush.controllers.HeadingHoldPush (PI on
    heading with an integrated bias, which finds Shoe Push's left drift and low steering gain by
    itself; reference bent toward the box->target line by the box's cross-track error) along the
    line from the box's start to the target, once per env step (5 Hz). A turn command below
    VELSTAND_TURN_MIN on a duck that is on velstand is raised to it (dead zone).
    Inside but crooked (yaw error > the success tolerance): only the duck on the side that must
    advance pushes, at CORRECT_VX, the other stays at vx 0, no turning: the box pivots.
    Inside and square: both ducks are held on velstand at zero speed (env.set_hold), since Shoe
    Push keeps nudging the box at zero command; the success timer then runs out. If the box
    drifts out (or goes crooked) the holds are released and automatic switching puts the ducks
    back on Shoe Push as soon as they touch the box.
    """

    CORRECT_VX = 0.15

    def __init__(self, env: CoPushEnv, vx: float = 0.2, diff: float = 0.0):
        """diff > 0 adds differential speed while pushing: the duck on the outside of the needed
        turn goes faster, vx * (1 + diff * e), the inside one slower, e = bearing error / 0.5 rad
        clipped to [-1, 1] (bearing error: direction box->target minus the ducks' mean heading)."""
        self.env, self.vx, self.diff = env, vx, diff
        self.episode = None
        self.mode = "push"

    def _reset(self):
        from copush.controllers import HeadingHoldPush
        st = self.env.state
        bx, by = st["box"]["position"]
        gx, gy = st["goal"]["position"]
        self.line = math.atan2(gy - by, gx - bx)
        self.ctl = {d: HeadingHoldPush(vx=self.vx, duck=d, line_yaw=self.line, line_origin=(bx, by)) for d in DUCKS}
        self.episode = self.env.episode
        self.mode = "push"

    def _release(self):
        for d in DUCKS:
            if self.env.hold[d]:
                self.env.set_hold(d, False)

    def __call__(self, obs):
        env = self.env
        if self.episode != env.episode:
            self._reset()
        st = env.state
        tol = math.radians(env.rcfg["success_yaw_deg"])
        if st["inside"] and st["yaw_error"] <= tol:
            self.mode = "hold"
            for d in DUCKS:
                env.set_hold(d, True)
            return cmd_to_action(0.0, 0.0, 0.0, 0.0)
        self._release()
        if st["inside"]:
            self.mode = "square"
            # signed box yaw error, folded to (-90, 90] deg: > 0 means turned counter-clockwise
            e = wrap_angle(st["box"]["yaw"] - st["goal"]["yaw"])
            e = (e + math.pi / 2) % math.pi - math.pi / 2
            bx, by = st["box"]["position"]
            c, s_ = math.cos(self.line), math.sin(self.line)
            left = max(DUCKS, key=lambda d: -s_ * (st[d]["position"][0] - bx) + c * (st[d]["position"][1] - by))
            right = "duck_b" if left == "duck_a" else "duck_a"
            pusher = left if e > 0 else right                # advancing the left end turns it clockwise
            v = {d: (self.CORRECT_VX if d == pusher else 0.0) for d in DUCKS}
            return cmd_to_action(v["duck_a"], 0.0, v["duck_b"], 0.0)
        self.mode = "push"
        scale = {d: 1.0 for d in DUCKS}
        if self.diff:
            bx, by = st["box"]["position"]
            gx, gy = st["goal"]["position"]
            hdg = math.atan2(sum(math.sin(st[d]["yaw"]) for d in DUCKS), sum(math.cos(st[d]["yaw"]) for d in DUCKS))
            e = max(-1.0, min(1.0, wrap_angle(math.atan2(gy - by, gx - bx) - hdg) / 0.5))
            c, s_ = math.cos(hdg), math.sin(hdg)
            left = max(DUCKS, key=lambda d: -s_ * (st[d]["position"][0] - bx) + c * (st[d]["position"][1] - by))
            for d in DUCKS:                                  # turn left (e > 0): right duck faster
                scale[d] = max(0.0, 1.0 + self.diff * e * (-1.0 if d == left else 1.0))
        cmd = []
        for d in DUCKS:
            vx, _, vyaw = self.ctl[d].get_actions(st)[d]
            if st[d]["policy"] == "velstand" and 0.0 < abs(vyaw) < VELSTAND_TURN_MIN:
                vyaw = math.copysign(VELSTAND_TURN_MIN, vyaw)
            cmd += [min(VX_MAX, vx * scale[d]), vyaw]
        return cmd_to_action(*cmd)


class PivotThenPush(PushSteer):
    """Scripted baseline: pivot the box toward the target with one duck, then both push (PushSteer).

    pivot    (the box's push direction is more than ALIGN_TOL off the box->target bearing) the
             duck on the inside of the turn is held on velstand at zero speed (env.set_hold) and
             the other pushes alone at pivot_vx: the box swings around its stopped end and the
             pushing duck turns with it.
    regroup  the pivot leaves the stopped duck behind. It is released and walks back to the box on
             velstand, steering to the box's push direction, while the pusher waits at vx 0 (until
             it touches the box, at most REGROUP_MAX_S).
    push     PushSteer along the line from the box's position now to the target: heading hold,
             square the box up inside the target, stand still when inside and square.

    Each phase runs once per episode. With the target straight ahead there is no pivot, so this
    is push_steer there. The box arrives turned by about the pivot angle; PushSteer's squaring
    has to take that out, which limits how far sideways this reaches (see the reachability sweep,
    scripts/rl/reachability.py).
    """

    ALIGN_TOL = math.radians(8.0)   # stopping the pivot earlier (a lead of 4-16 deg) scored worse
    PIVOT_MAX_S, REGROUP_MAX_S = 8.0, 4.0
    WALK_VX = 0.3              # velstand needs ~0.25 m/s commanded to start walking

    def __init__(self, env: CoPushEnv, vx: float = 0.2, pivot_vx: float = 0.2):
        super().__init__(env, vx=vx)
        self.pivot_vx = pivot_vx
        self.phase = "pivot"

    def _reset(self):
        super()._reset()
        self.phase, self.t0 = "pivot", self.env.state["t"]
        self.pusher = self.stopper = None

    def _geom(self, st):
        """bearing box->target, the box's push direction n (the long-face normal nearest the
        bearing), err = bearing - n (> 0: the box must turn counter-clockwise)."""
        bx, by = st["box"]["position"]
        gx, gy = st["goal"]["position"]
        bearing = math.atan2(gy - by, gx - bx)
        err = wrap_angle(bearing - (st["box"]["yaw"] + math.pi / 2))
        err = (err + math.pi / 2) % math.pi - math.pi / 2
        return bearing, bearing - err, err

    def _start_push(self, st, bearing):
        from copush.controllers import HeadingHoldPush
        self.phase, self.line = "push", bearing
        origin = tuple(st["box"]["position"])
        self.ctl = {d: HeadingHoldPush(vx=self.vx, duck=d, line_yaw=bearing, line_origin=origin) for d in DUCKS}

    def __call__(self, obs):
        env = self.env
        if self.episode != env.episode:
            self._reset()
        st = env.state
        t = st["t"] - self.t0
        bearing, n, err = self._geom(st)
        if self.phase == "pivot":
            if st["inside"] or abs(err) <= self.ALIGN_TOL or t >= self.PIVOT_MAX_S:
                self.phase, self.t0, t = ("regroup" if self.pusher else "push"), st["t"], 0.0
            else:
                self.mode = "pivot"
                if self.pusher is None:
                    bx, by = st["box"]["position"]
                    c, s_ = math.cos(n), math.sin(n)
                    left = max(DUCKS, key=lambda d: -s_ * (st[d]["position"][0] - bx) + c * (st[d]["position"][1] - by))
                    right = "duck_b" if left == "duck_a" else "duck_a"
                    self.pusher, self.stopper = (right, left) if err > 0 else (left, right)   # right end forward = turn left
                env.set_hold(self.stopper, True)
                cmd = {self.pusher: (self.pivot_vx, 0.0), self.stopper: (0.0, 0.0)}
                return cmd_to_action(*cmd["duck_a"], *cmd["duck_b"])
        if self.phase == "regroup":
            d = self.stopper
            if env.hold[d]:
                env.set_hold(d, False)
            if st["contact"][d]["in_contact"] or st["inside"] or t >= self.REGROUP_MAX_S:
                self._start_push(st, bearing)
            else:
                self.mode = "regroup"
                h = wrap_angle(n - st[d]["yaw"])
                cmd = {self.pusher: (0.0, 0.0), d: (self.WALK_VX, max(-VYAW_MAX, min(VYAW_MAX, 3.0 * h)))}
                return cmd_to_action(*cmd["duck_a"], *cmd["duck_b"])
        return super().__call__(obs)


def baseline(name: str, env: CoPushEnv, seed: int = 0):
    """random: uniform actions (own seeded RNG) · zero: action 0 = vx 0.15, no turning ·
    stand: vx 0 · push_forward: vx 0.2, no turning (scripts/copush_sim.py --script push_forward) ·
    push_steer: PushSteer (heading hold toward the target, stop inside) ·
    pivot_push: PivotThenPush (one duck stops so the box pivots toward the target, then PushSteer) ·
    scripted_push: copush.scripted_push.ScriptedPush, steer "cart" (any number of ducks: all at full speed, all
    turning opposite to the rotation the box needs, in proportion to the turn needed now) ·
    scripted_push_toward: the same with steer "toward" (the ducks turn the way the box has to turn)."""
    n = getattr(env, "n_ducks", 2)
    if name in ("scripted_push", "scripted_push_toward"):
        from copush.scripted_push import ScriptedPush
        return ScriptedPush(env, steer="toward" if name.endswith("_toward") else "cart")
    if name == "random":
        rng = np.random.default_rng(seed)
        return lambda obs: rng.uniform(-1.0, 1.0, size=2 * n).astype(np.float32)
    if name in ("push_steer", "pivot_push") and n != 2:
        raise ValueError(f"{name} is a two-duck scripted baseline; the env has {n} ducks")
    if name == "push_steer":
        return PushSteer(env)
    if name == "pivot_push":
        return PivotThenPush(env)
    fixed = {"zero": np.zeros(2 * n, dtype=np.float32),
             "stand": cmd_to_action(*([0.0, 0.0] * n)),
             "push_forward": cmd_to_action(*([0.2, 0.0] * n))}
    if name not in fixed:
        raise KeyError(f"unknown baseline {name!r}")
    a = fixed[name]
    return lambda obs: a


BASELINES = ("random", "zero", "stand", "push_forward", "push_steer")
