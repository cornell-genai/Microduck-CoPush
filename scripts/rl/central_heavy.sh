#!/bin/sh
# Isolated process group, the team's memory watchdog, and cached RL dependencies.
set -eu
if [ "${COPUSH_HEAVY_GROUP:-}" != "1" ]; then
  export COPUSH_HEAVY_GROUP=1
  exec perl -e 'setpgrp(0, 0); exec @ARGV' sh "$0" "$@"
fi
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PGID="$(ps -o pgid= -p $$ | tr -d ' ')"
perl -e 'setpgrp(0, 0); exec @ARGV' sh "$ROOT/scripts/guard/memwatch.sh" "$PGID" 3 12 "$ROOT" 5 </dev/null >/dev/null &
exec caffeinate -i uv run --project "${COPUSH_PYTHON_PROJECT:-$ROOT}" --no-sync \
  --with gymnasium==1.4.0 --with stable-baselines3==2.9.2 --with tensorboard \
  python "$ROOT/scripts/rl/overnight_central_heavy.py" "$@"
