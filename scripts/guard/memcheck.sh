#!/bin/sh
# Quick look at the computer's memory: what is available, swap, the pressure level, the 5 biggest apps, and how many
# evaluation workers a run would get right now.   sh scripts/guard/memcheck.sh [REQUESTED_WORKERS]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
. "$ROOT/scripts/guard/memlib.sh"
memguard_status "${1:-8}"
