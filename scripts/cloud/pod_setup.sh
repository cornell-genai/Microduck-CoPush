#!/bin/sh
# Runs ON the pod (sent by: scripts/cloud/lib.sh pod_ssh sh < scripts/cloud/pod_setup.sh), after sync_up.sh.
# Installs system packages, uv, Python 3.12.4 and the locked packages (microduck_rl's uv.lock, plus the two pinned RL
# packages scripts/rl.sh adds), picks a screenless MuJoCo renderer, and records the versions in runs/cloud_pod_versions.txt.
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq tmux rsync ffmpeg perl curl ca-certificates libosmesa6 libegl1 libgl1 libglx-mesa0 libgl1-mesa-dri >/dev/null
command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12.4 >/dev/null 2>&1
CORES="$(nproc)"
cat > ~/copush_env.sh <<EOF
export PATH="\$HOME/.local/bin:\$PATH"
export UV_PYTHON=3.12.4
export MEMGUARD=off                 # the memory guard reads macOS tools; off on Linux
export COPUSH_MEM_LIMIT_GB=0
export WORKERS=$((CORES - 2))       # evaluation workers: cores minus 2
export OMP_NUM_THREADS=1
EOF
. ~/copush_env.sh
cd /root/work/copush
mkdir -p runs
GL=none
for gl in egl osmesa; do
  if MUJOCO_GL=$gl scripts/rl.sh -c "
import mujoco
m = mujoco.MjModel.from_xml_string('<mujoco><worldbody><geom size=\"1\"/></worldbody></mujoco>')
r = mujoco.Renderer(m, 64, 64); d = mujoco.MjData(m); mujoco.mj_forward(m, d); r.update_scene(d); assert r.render().shape == (64, 64, 3)
" >/dev/null 2>&1; then GL=$gl; break; fi
done
echo "export MUJOCO_GL=$GL" >> ~/copush_env.sh
. ~/copush_env.sh
{ echo "pod: $(uname -srm), $(nproc --all) cores, $(awk '{printf "%.0f GB RAM limit", $1/1073741824}' /sys/fs/cgroup/memory.max 2>/dev/null), $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')"
  echo "MUJOCO_GL=$GL"
  scripts/rl.sh -c "
import sys, importlib.metadata as m
print('python', sys.version.split()[0])
for d in sorted(m.distributions(), key=lambda d: d.metadata['Name'].lower()): print(d.metadata['Name'] + '==' + d.version)
"; } > runs/cloud_pod_versions.txt 2>&1
head -4 runs/cloud_pod_versions.txt
echo "SETUP DONE (renderer $GL, workers $WORKERS)"
