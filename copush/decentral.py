"""Decentralized control: each duck runs the same network on its own view.

    from copush.decentral import DuckPairEnv, DuckVecEnv, make_pair_env, decentral_action
    vec = VecMonitor(DuckVecEnv(SubprocVecEnv([make_pair_env(cfg, partner) for _ in range(8)])))
    model = PPO("MlpPolicy", vec, ...)                      # 16 entries: duck A and duck B of 8 sims
    act = lambda obs: decentral_action(model, env.state, partner)   # on a plain CoPushEnv (eval, videos)

Local observation of one duck (local_obs, LOCAL_NAMES), everything in that duck's own frame (x along
its heading, y to its left):
    box position relative to the duck (2), box yaw relative to the duck's heading as sin/cos of 2x
    (2; the box is 180-degree symmetric), target position relative to the box (2), box yaw error vs
    the target as sin/cos of 2x (2), box velocity (2) and yaw rate (1), the duck's own velocity
    (forward, left; 2), touching the box (1), on Shoe Push (1)
    partner (include_partner): partner position relative to this duck (2), partner heading
    relative to this duck's as sin/cos (2)
    with chirps on (config chirp.enabled, copush.chirp) the partner position is the last chirp's noisy
    direction and distance instead, and the heading entries are 0: same size, so a D2 policy can be reused;
    with vision on (copush.vision) the exact entries are used while the partner is in the duck's camera view
    obs.history_steps = N stacks the views of the last N steps, newest first
    obs.neighbours.enabled appends the teammate slots (copush.neighbours) after the stacked own view
Action of one duck: [vx, vyaw] in [-1, 1], mapped exactly like that duck's half of the central action
(copush.env.action_to_cmd). Both ducks get the team reward and the same episode endings.

DuckPairEnv is one simulation seen as two agents: observation (2, n), action (2, 2), so one
SubprocVecEnv worker steps both ducks together. DuckVecEnv flattens N of them into 2N entries
(duck A of sim i is entry 2i, duck B is 2i + 1) so Stable-Baselines3 trains one shared policy.
With env.n_ducks = D ducks (Stage 3) the same classes hold D agents per simulation: observation (D, n), action
(D, 2), D x N entries (duck k of sim i is entry D i + k). The own view is independent of D, so a no-partner policy
(include_partner false, the Stage 2 student) runs on any number of ducks unchanged; include_partner needs D = 2.

The config's `controller` block picks the mode (default: central; decentral with the partner in view is D2):
    partner_view(cfg)           None for a central controller, else include_partner
    make_vec_env(cfg, n)        the training VecMonitor for that mode
    policy_action(model, env, cfg, obs)   one deterministic action on a plain CoPushEnv
"""
from __future__ import annotations

import inspect
import math
from typing import Optional

import gymnasium as gym
import numpy as np
from gymnasium import spaces
from stable_baselines3.common.vec_env import VecEnv, VecEnvWrapper

from copush.env import CoPushEnv
from copush.state import wrap_angle

DUCK_ORDER = ("duck_a", "duck_b")
OWN_NAMES = ["box_dx", "box_dy", "box_sin2", "box_cos2", "tgt_dx", "tgt_dy", "err_sin2", "err_cos2",
             "box_vx", "box_vy", "box_yaw_rate", "own_vx", "own_vy", "contact", "shoepush"]
PARTNER_NAMES = ["mate_dx", "mate_dy", "mate_sin", "mate_cos"]


def local_names(include_partner: bool) -> list:
    return OWN_NAMES + (PARTNER_NAMES if include_partner else [])


def ducks_in(st: dict) -> tuple:
    """The ducks of a state dict, in order (duck_a, duck_b, ...)."""
    from copush.sim import ALL_DUCKS
    return tuple(d for d in ALL_DUCKS if d in st)


def local_obs(st: dict, duck: str, include_partner: bool, history_n: Optional[int] = None) -> np.ndarray:
    """One duck's view of the state dict (CoPushEnv.state), in its own frame. With obs.history_steps > 1 the env
    puts the last steps' states in st["history"], and the views of the last N steps are stacked, newest first
    (the oldest repeats at the start of an episode). history_n overrides the env's N for this policy (at most the
    env's; 1 = the current view only), so a policy trained without history (every Stage 1 policy) can act as the
    teacher, or be evaluated, in an env that stacks views for a student."""
    n = st.get("history_n", 1) if history_n is None else int(history_n)
    if n == 1:
        own = _one_view(st, duck, include_partner)
    else:
        past = st.get("history", [])[: n - 1]
        states = [st] + past + [past[-1] if past else st] * (n - 1 - len(past))
        own = np.concatenate([_one_view(s, duck, include_partner) for s in states])
    nb = st.get("neighbours")                            # obs.neighbours (copush.neighbours): the teammate slots, after the
    return own if nb is None else np.concatenate([own, nb[duck]])    # own stacked view; absent when it is off


def _one_view(st: dict, duck: str, include_partner: bool) -> np.ndarray:
    me = st[duck]
    h = me["yaw"]
    c, s = math.cos(h), math.sin(h)

    def tf(x, y):                                        # world vector -> this duck's frame
        return c * x + s * y, -s * x + c * y

    mx, my = me["position"]
    bx, by = st["box"]["position"]
    gx, gy = st["goal"]["position"]
    rel = wrap_angle(st["box"]["yaw"] - h)
    err = wrap_angle(st["box"]["yaw"] - st["goal"]["yaw"])
    o = [*tf(bx - mx, by - my), math.sin(2 * rel), math.cos(2 * rel),
         *tf(gx - bx, gy - by), math.sin(2 * err), math.cos(2 * err),
         *tf(*st["box"]["velocity"]), st["box"]["yaw_rate"],
         *tf(*me["velocity"]), float(st["contact"][duck]["in_contact"]), float(me["policy"] == "shoepush")]
    if include_partner:
        ducks = ducks_in(st)
        if len(ducks) != 2:
            raise ValueError(f"include_partner (the D2 view) is a two-duck view; the state has {len(ducks)} ducks")
        mate = st[ducks[1 - ducks.index(duck)]]
        if st.get("chirp") and not (st.get("vision") or {}).get(duck):   # chirps (copush.chirp): what this duck last
            dh = wrap_angle(mate["yaw"] - h)             # heard, in its own frame; the heading is 0 (not heard), or
            mode = st.get("chirp_heading")               # (diagnostics) the exact one now, or the one at the last chirp
            head = ((math.sin(dh), math.cos(dh)) if mode == "true" else
                    st["chirp_heading_held"][duck] if mode == "true_held" else (0.0, 0.0))
            o += [*st["chirp"][duck], *head]
        else:                                            # exact: no chirps, or the partner is in view (copush.vision)
            px, py = mate["position"]
            dh = wrap_angle(mate["yaw"] - h)
            o += [*tf(px - mx, py - my), math.sin(dh), math.cos(dh)]
    return np.asarray(o, dtype=np.float32)


def pair_obs(st: dict, include_partner: bool, history_n: Optional[int] = None) -> np.ndarray:
    """One row per duck of the state (two rows in the two-duck world)."""
    return np.stack([local_obs(st, d, include_partner, history_n) for d in ducks_in(st)])


def decentral_action(model, st: dict, include_partner: bool, deterministic: bool = True,
                     history_n: Optional[int] = None) -> np.ndarray:
    """The central action [A vx, A vyaw, B vx, B vyaw, ...] (2 numbers per duck): the shared policy run once per duck
    on that duck's own observation (deterministic by default; deterministic=False samples from the policy's Gaussian;
    history_n: how many stacked views this policy takes, default the env's obs.history_steps)."""
    a, _ = model.predict(pair_obs(st, include_partner, history_n), deterministic=deterministic)
    return np.clip(np.asarray(a, dtype=np.float32), -1.0, 1.0).reshape(-1)


def partner_view(cfg: dict) -> Optional[bool]:
    """None when cfg's controller is central, else whether each duck sees its partner."""
    c = cfg.get("controller") or {"mode": "central"}
    if c["mode"] == "central":
        return None
    if c["mode"] != "decentral":
        raise ValueError(f"controller.mode must be central or decentral, not {c['mode']!r}")
    return bool(c.get("include_partner"))


def make_vec_env(cfg: dict, n_envs: int, split: str = "train"):
    """VecMonitor over n_envs SubprocVecEnv simulations: n_envs entries (central) or 2 * n_envs (decentral)."""
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor
    from copush.env import make_env
    ip = partner_view(cfg)
    if ip is None:
        return VecMonitor(SubprocVecEnv([make_env(cfg, split=split) for _ in range(n_envs)]))
    groups = (cfg.get("rl") or {}).get("mixed_teams")       # off (None) by default: one team size, as always
    if groups and split == "train":
        return VecMonitor(MixedDuckVecEnv([
            DuckVecEnv(SubprocVecEnv([make_pair_env(team_cfg(cfg, g), ip, split) for _ in range(int(g["n_envs"]))])) for g in groups]))
    return VecMonitor(DuckVecEnv(SubprocVecEnv([make_pair_env(cfg, ip, split) for _ in range(n_envs)])))


def team_cfg(cfg: dict, group: dict) -> dict:
    """cfg with one rl.mixed_teams group's overrides merged in (and rl.mixed_teams itself removed)."""
    import copy
    from copush.config import _merge
    out = _merge(copy.deepcopy(cfg), group.get("overrides") or {})
    out["rl"] = {k: v for k, v in out["rl"].items() if k != "mixed_teams"}
    return out


def policy_action(model, env, cfg: dict, obs) -> np.ndarray:
    """The 4-vector action for a plain CoPushEnv: the central obs, or each duck's own view."""
    ip = partner_view(cfg)
    if ip is None:
        return model.predict(obs, deterministic=True)[0]
    return decentral_action(model, env.state, ip)


class DuckPairEnv(gym.Env):
    """A CoPushEnv seen as two agents sharing a policy: observation (2, n), action (2, 2)."""
    metadata = {"render_modes": []}

    def __init__(self, cfg: Optional[dict] = None, include_partner: bool = False, split: str = "train"):
        super().__init__()
        self.env = CoPushEnv(cfg, split=split)
        self.include_partner = include_partner
        if include_partner and self.env.n_ducks != 2:
            raise ValueError(f"include_partner is a two-duck view; env.n_ducks is {self.env.n_ducks}")
        from copush.neighbours import nb_dim
        n = len(local_names(include_partner)) * self.env.history_steps + nb_dim(self.env.neighbours)
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(self.env.n_ducks, n), dtype=np.float32)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(self.env.n_ducks, 2), dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        _, info = self.env.reset(seed=seed, options=options)
        return pair_obs(self.env.state, self.include_partner), info

    def step(self, action):
        _, r, te, tr, info = self.env.step(np.asarray(action, dtype=np.float32).reshape(-1))
        return pair_obs(self.env.state, self.include_partner), r, te, tr, info

    def set_box_range(self, scale: float) -> float:
        return self.env.set_box_range(scale)

    def set_curriculum_level(self, level: int):
        return self.env.set_curriculum_level(level)

    def close(self):
        self.env.close()


def make_pair_env(cfg: Optional[dict] = None, include_partner: bool = False, split: str = "train"):
    def _thunk():
        return DuckPairEnv(cfg, include_partner, split)
    return _thunk


class DuckVecEnv(VecEnvWrapper):
    """N DuckPairEnv workers -> N x D single-duck entries (D ducks per sim, 2 unless Stage 3): observation (n,), action
    (2,). Reward, done and info are the sim's, repeated for its ducks; the terminal observation is split too."""

    def __init__(self, venv):
        pair_obs_space, pair_act_space = venv.observation_space, venv.action_space
        self.per_sim = int(pair_obs_space.shape[0])                   # ducks per simulation
        obs_space = spaces.Box(-np.inf, np.inf, shape=pair_obs_space.shape[1:], dtype=np.float32)
        act_space = spaces.Box(-1.0, 1.0, shape=pair_act_space.shape[1:], dtype=np.float32)
        self.venv = venv
        VecEnv.__init__(self, num_envs=self.per_sim * venv.num_envs, observation_space=obs_space, action_space=act_space)
        self.class_attributes = dict(inspect.getmembers(self.__class__))

    def reset(self):
        obs = self.venv.reset()
        return obs.reshape(self.num_envs, -1)

    def step_async(self, actions):
        self.venv.step_async(np.asarray(actions).reshape(self.venv.num_envs, self.per_sim, -1))

    def step_wait(self):
        obs, rew, done, infos = self.venv.step_wait()
        out = []
        for info in infos:
            for k in range(self.per_sim):
                d = dict(info)
                if "terminal_observation" in info:
                    d["terminal_observation"] = info["terminal_observation"][k]
                out.append(d)
        return obs.reshape(self.num_envs, -1), np.repeat(rew, self.per_sim), np.repeat(done, self.per_sim), out

    def env_method(self, method_name, *args, indices=None, **kwargs):
        if indices is not None:                          # entry indices -> sim indices
            indices = sorted({i // self.per_sim for i in (indices if hasattr(indices, "__iter__") else [indices])})
        return self.venv.env_method(method_name, *args, indices=indices, **kwargs)

    def seed(self, seed=None):
        return self.venv.seed(seed)


class MixedDuckVecEnv(VecEnv):
    """Several DuckVecEnv side by side, each with its own team size (rl.mixed_teams): their single-duck entries are laid
    end to end, so PPO sees one vector env whose entries come from simulators of different sizes. Every entry has the
    same observation and action shape (each duck's own view does not depend on the team size). The groups step together."""

    def __init__(self, parts):
        self.parts = list(parts)
        o, a = self.parts[0].observation_space, self.parts[0].action_space
        for q in self.parts[1:]:
            if q.observation_space.shape != o.shape or q.action_space.shape != a.shape:
                raise ValueError(f"mixed teams need one observation and action shape; got {o.shape} and {q.observation_space.shape}")
        self.sizes = [q.num_envs for q in self.parts]
        self.offsets = [sum(self.sizes[:i]) for i in range(len(self.parts))]
        VecEnv.__init__(self, num_envs=sum(self.sizes), observation_space=o, action_space=a)

    def _split(self, x):
        return [x[o:o + n] for o, n in zip(self.offsets, self.sizes)]

    def reset(self):
        return np.concatenate([q.reset() for q in self.parts])

    def step_async(self, actions):
        for q, a in zip(self.parts, self._split(np.asarray(actions))):
            q.step_async(a)

    def step_wait(self):
        obs, rew, done, infos = [], [], [], []
        for q in self.parts:
            o, r, d, i = q.step_wait()
            obs.append(o), rew.append(r), done.append(d), infos.extend(i)
        return np.concatenate(obs), np.concatenate(rew), np.concatenate(done), infos

    def close(self):
        for q in self.parts:
            q.close()

    def seed(self, seed=None):
        return [x for g, q in enumerate(self.parts) for x in (q.seed(None if seed is None else seed + 1000 * g) or [])]

    def _by_part(self, indices):
        if indices is None:
            return [(q, None) for q in self.parts]
        idx = list(indices) if hasattr(indices, "__iter__") else [indices]
        return [(q, [i - o for i in idx if o <= i < o + n]) for q, o, n in zip(self.parts, self.offsets, self.sizes)
                if any(o <= i < o + n for i in idx)]

    def env_method(self, method_name, *args, indices=None, **kwargs):
        return [x for q, ix in self._by_part(indices) for x in q.env_method(method_name, *args, indices=ix, **kwargs)]

    def get_attr(self, attr_name, indices=None):
        return [x for q, ix in self._by_part(indices) for x in q.get_attr(attr_name, ix)]

    def set_attr(self, attr_name, value, indices=None):
        for q, ix in self._by_part(indices):
            q.set_attr(attr_name, value, ix)

    def env_is_wrapped(self, wrapper_class, indices=None):
        return [False] * (self.num_envs if indices is None else len(list(indices) if hasattr(indices, "__iter__") else [indices]))
