# Central heavy-box machine and versions

The machine for the central heavy-box runs was a MacBook Pro with an Apple M1,
16 GB of memory, and macOS 12.5.1 (arm64).

The project environment on this machine was checked on 2026-12-31: Python 3.12,
MuJoCo 3.10.0, Stable-Baselines3 2.9.2, PyTorch 2.11.0, NumPy 2.5.4, and
Gymnasium 1.4.0. These are the versions installed when checked, not a log written
during training.

The model and config files below identify the two central heavy-box policies and
stand_s2, the light-box warm start for seed 2. File paths are recorded in
[the policy manifest](../../../policies/manifest.json).

| File | SHA-256 |
|---|---|
| `central-heavy-s1.zip` | `4fd10389c118ca82fb3774433227173c606bb081c5430559f850ea594e474bdf` |
| `central-heavy-s1.config.yaml` | `6eef3c5e1a2ce89d33a88dce2866fc5792fff26f2f6f06cdd2d4d1d5854edf5e` |
| `central-heavy-s2.zip` | `b3683ca5fd11b12aa4a908f667bdb252c59e95ac4bf1a8a65b44e43f9a3e9599` |
| `central-heavy-s2.config.yaml` | `defd81e1245658bfe0183cd417f7270addc01a4f95409347952a2eb47c9c164b` |
| `stand_s2.zip` | `3233c1e397a85b37a435ae3f50a88827f88324c244e4567992efa9b7926eb616` |
| `stand_s2.config.yaml` | `6f3c0bb1e68fbabe11b18b8c79793b32e35ec020225d0a11045dc56bc7f726b5` |
