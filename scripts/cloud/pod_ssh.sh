#!/bin/sh
# Run a command on the pod over SSH (or open a shell with no arguments).   scripts/cloud/pod_ssh.sh 'tail runs/z1.log'
set -eu
. "$(dirname "$0")/lib.sh"
pod_ssh "$@"
