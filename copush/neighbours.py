"""Neighbour information for the per-duck controller (Stage 3, g1; off by default: obs.neighbours.enabled).

What a duck gets about its teammates, as if each duck shared its own pose over radio:
    for its `slots` (2) nearest teammates, nearest first, 8 numbers each (NB_NAMES):
        present (1 when the slot holds a teammate, else the whole slot is 0)
        where the teammate is relative to this duck: along the box's long side (positive to this duck's left when it
        faces the box) and forward/back (positive toward the box), in metres
        the teammate's heading relative to this duck's, as sin and cos
        the teammate's velocity along the box and forward/back, in m/s
        whether the teammate is touching the box
    The teammate's pose is one control step old (obs.neighbours.delay_steps, 0.2 s) and noisy (position
    pos_noise_m = 0.02 m per axis, heading heading_noise_deg = 5 degrees, drawn once per teammate per step, so every
    listener hears the same message). No teammate actions or commands. With no teammates (1 duck) every slot is 0.
    The size, slots x 8 numbers, does not depend on the number of ducks.

The env adds st["neighbours"] = {duck: array} to the state (copush.env._sense); copush.decentral appends it to the
duck's own stacked view. The noise comes from its own generator, seeded once per episode from the env's, so the start
of an episode does not change when this is switched on.

NeighbourPolicy is the Stable-Baselines3 policy that reads it: the own view goes through the usual two networks
(actor and critic) unchanged; each teammate slot goes through one small shared encoder, the slots that are present
are pooled (mean and max), and the pooled vector is added, through a linear layer, to the first hidden layer of the
actor and of the critic. warm_start() copies a no-partner policy (n1) into it and sets that linear layer to zero, so
at step 0 the new policy gives exactly the old policy's actions and values whatever the teammates do.
"""
from __future__ import annotations

import math

import numpy as np

NB_NAMES = ["present", "d_along", "d_forward", "sin_dh", "cos_dh", "v_along", "v_forward", "touching"]
NB_FEATS = len(NB_NAMES)
DEFAULTS = {"enabled": False, "slots": 2, "pos_noise_m": 0.02, "heading_noise_deg": 5.0, "delay_steps": 1}


def settings(cfg: dict):
    """The obs.neighbours block with its defaults, or None when it is off."""
    nb = ((cfg.get("obs") or {}).get("neighbours")) or {}
    if not nb.get("enabled"):
        return None
    s = {**DEFAULTS, **nb}
    if int(s["delay_steps"]) not in (0, 1):
        raise ValueError(f"obs.neighbours.delay_steps must be 0 or 1, got {s['delay_steps']!r}")
    if int(s["slots"]) < 1 or float(s["pos_noise_m"]) < 0 or float(s["heading_noise_deg"]) < 0:
        raise ValueError("obs.neighbours needs slots >= 1 and noise levels >= 0")
    return s


def nb_dim(s) -> int:
    return 0 if not s else int(s["slots"]) * NB_FEATS


def broadcasts(src: dict, ducks, s: dict, rng) -> dict:
    """What every duck sends this step: its pose in `src` (the state one step ago) with the radio noise on it."""
    out = {}
    for d in ducks:
        x, y = src[d]["position"]
        out[d] = {"position": (x + float(rng.normal(0.0, s["pos_noise_m"])) if s["pos_noise_m"] else x,
                               y + float(rng.normal(0.0, s["pos_noise_m"])) if s["pos_noise_m"] else y),
                  "yaw": src[d]["yaw"] + (math.radians(float(rng.normal(0.0, s["heading_noise_deg"]))) if s["heading_noise_deg"] else 0.0),
                  "velocity": tuple(src[d]["velocity"]), "touching": float(src["contact"][d]["in_contact"])}
    return out


def neighbour_view(st: dict, duck: str, heard: dict, slots: int) -> np.ndarray:
    """One duck's teammate slots (nearest first) from the messages it heard, relative to its own pose now."""
    me, box = st[duck], st["box"]
    mx, my = me["position"]
    nx, ny = -math.sin(box["yaw"]), math.cos(box["yaw"])            # the box's short side ...
    if nx * (box["position"][0] - mx) + ny * (box["position"][1] - my) < 0:
        nx, ny = -nx, -ny                                            # ... pointing from this duck toward the box
    ax, ay = -ny, nx                                                 # the long side, to this duck's left when it faces the box
    mates = sorted((math.hypot(m["position"][0] - mx, m["position"][1] - my), d) for d, m in heard.items() if d != duck)
    o = np.zeros(slots * NB_FEATS, dtype=np.float32)
    for i, (_, d) in enumerate(mates[:slots]):
        m = heard[d]
        rx, ry = m["position"][0] - mx, m["position"][1] - my
        dh = m["yaw"] - me["yaw"]
        vx, vy = m["velocity"]
        o[i * NB_FEATS:(i + 1) * NB_FEATS] = [1.0, rx * ax + ry * ay, rx * nx + ry * ny, math.sin(dh), math.cos(dh),
                                              vx * ax + vy * ay, vx * nx + vy * ny, m["touching"]]
    return o


def sense(st: dict, prev, ducks, s: dict, rng) -> dict:
    """st["neighbours"] for this step: every duck's slots, from the poses of `prev` (one step ago; at reset, or with
    delay_steps 0, the current ones)."""
    src = prev if (prev is not None and int(s["delay_steps"]) == 1) else st
    heard = broadcasts(src, ducks, s, rng)
    return {d: neighbour_view(st, d, heard, int(s["slots"])) for d in ducks}


# ── the policy (imports torch and Stable-Baselines3 only when used) ─────────────────────────────────────────────────

def _policy_classes():
    import torch as th
    from torch import nn
    from stable_baselines3.common.policies import ActorCriticPolicy
    from stable_baselines3.common.torch_layers import MlpExtractor

    class NeighbourMlpExtractor(nn.Module):
        def __init__(self, own_dim, slots, net_arch, activation_fn, enc_hidden, enc_out, device):
            super().__init__()
            base = MlpExtractor(own_dim, net_arch, activation_fn, device)
            self.policy_net, self.value_net = base.policy_net, base.value_net          # the same names as the plain policy's
            self.latent_dim_pi, self.latent_dim_vf = base.latent_dim_pi, base.latent_dim_vf
            self.own_dim, self.slots = int(own_dim), int(slots)
            self.encoder = nn.Sequential(nn.Linear(NB_FEATS, enc_hidden), nn.Tanh(), nn.Linear(enc_hidden, enc_out), nn.Tanh())
            self.nb_pi = nn.Linear(2 * enc_out, self.policy_net[0].out_features, bias=False)
            self.nb_vf = nn.Linear(2 * enc_out, self.value_net[0].out_features, bias=False)

        def split(self, features):
            own = features[:, :self.own_dim]
            nb = features[:, self.own_dim:].reshape(-1, self.slots, NB_FEATS)
            present = nb[..., :1]
            h = self.encoder(nb)
            count = present.sum(1)
            mean = (h * present).sum(1) / count.clamp(min=1.0)
            top = th.where(present > 0, h, th.full_like(h, -1e9)).max(1).values
            top = th.where(count > 0, top, th.zeros_like(top))
            return own, th.cat([mean, top], dim=1)

        @staticmethod
        def run(net, proj, own, pooled):
            x = net[0](own) + proj(pooled)
            for layer in list(net)[1:]:
                x = layer(x)
            return x

        def forward(self, features):
            own, pooled = self.split(features)
            return self.run(self.policy_net, self.nb_pi, own, pooled), self.run(self.value_net, self.nb_vf, own, pooled)

        def forward_actor(self, features):
            own, pooled = self.split(features)
            return self.run(self.policy_net, self.nb_pi, own, pooled)

        def forward_critic(self, features):
            own, pooled = self.split(features)
            return self.run(self.value_net, self.nb_vf, own, pooled)

    class NeighbourPolicy(ActorCriticPolicy):
        def __init__(self, *args, own_dim: int = 60, slots: int = 2, enc_hidden: int = 32, enc_out: int = 16, **kwargs):
            self.own_dim, self.slots, self.enc_hidden, self.enc_out = int(own_dim), int(slots), int(enc_hidden), int(enc_out)
            super().__init__(*args, **kwargs)

        def _build_mlp_extractor(self) -> None:
            self.mlp_extractor = NeighbourMlpExtractor(self.own_dim, self.slots, self.net_arch, self.activation_fn,
                                                       self.enc_hidden, self.enc_out, self.device)

    return NeighbourMlpExtractor, NeighbourPolicy


def __getattr__(name):                                    # NeighbourPolicy / NeighbourMlpExtractor, built on first use
    if name in ("NeighbourPolicy", "NeighbourMlpExtractor"):
        ext, pol = _policy_classes()
        ext.__module__ = pol.__module__ = __name__
        ext.__qualname__, pol.__qualname__ = "NeighbourMlpExtractor", "NeighbourPolicy"
        globals().update(NeighbourMlpExtractor=ext, NeighbourPolicy=pol)
        return globals()[name]
    raise AttributeError(name)


def warm_start(src_path: str, out_path: str, slots: int = 2, enc_hidden: int = 32, enc_out: int = 16, seed: int = 0) -> dict:
    """Save at out_path a NeighbourPolicy PPO model that starts exactly as the no-partner policy at src_path: the same
    weights and PPO settings, the teammate branch's two output layers at zero. Returns what was done."""
    import gymnasium as gym
    import torch as th
    from gymnasium import spaces
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    import copush.neighbours as me

    old = PPO.load(src_path, device="cpu")
    own = int(old.observation_space.shape[0])
    obs_space = spaces.Box(-np.inf, np.inf, shape=(own + slots * NB_FEATS,), dtype=np.float32)

    class _Spaces(gym.Env):                               # never stepped: it only carries the two spaces
        observation_space, action_space = obs_space, old.action_space

        def reset(self, *, seed=None, options=None):
            return obs_space.sample() * 0.0, {}

        def step(self, action):
            raise RuntimeError("not a real environment")

    model = PPO(me.NeighbourPolicy, DummyVecEnv([_Spaces]), n_steps=old.n_steps, batch_size=old.batch_size, n_epochs=old.n_epochs,
                learning_rate=old.learning_rate, gamma=old.gamma, gae_lambda=old.gae_lambda, clip_range=float(old.clip_range(1.0)),
                ent_coef=old.ent_coef, vf_coef=old.vf_coef, max_grad_norm=old.max_grad_norm, seed=seed, device="cpu", verbose=0,
                policy_kwargs={**(old.policy_kwargs or {}), "own_dim": own, "slots": slots, "enc_hidden": enc_hidden, "enc_out": enc_out})
    sd = model.policy.state_dict()
    copied = sorted(old.policy.state_dict())
    sd.update(old.policy.state_dict())
    for k in ("mlp_extractor.nb_pi.weight", "mlp_extractor.nb_vf.weight"):
        sd[k] = th.zeros_like(sd[k])
    model.policy.load_state_dict(sd)
    model.save(out_path)
    new = sorted(k for k in sd if k not in copied)
    return {"source": src_path, "own_dim": own, "obs_dim": int(obs_space.shape[0]), "slots": slots, "copied": copied, "new": new,
            "zeroed": ["mlp_extractor.nb_pi.weight", "mlp_extractor.nb_vf.weight"],
            "new_parameters": int(sum(sd[k].numel() for k in new)), "source_steps": int(old.num_timesteps)}
