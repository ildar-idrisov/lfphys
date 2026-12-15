#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-W (RB1 world r01): run a command in Docker (lfphys-viz, CPU only) on a snapshot of the repository.
# Usage: run.sh <name> <snapshot dir> <review dir> [<build dir>] -- <command...>
#   the snapshot (git archive HEAD + the uncommitted world files) is mounted read-only at /lf, the review folder at
#   /rev (the scripts and their outputs), a recordings folder of a private build of the world read-only at /rec.
set -e
name=$1; snap=$2; rev=$3; shift 3
extra=""
if [ "$1" != "--" ]; then extra="-v $1:/rec:ro"; shift; fi
shift
exec docker run --rm --name "lf-rb1-rw-$name" --cpuset-cpus 0-3 --cpus 4 --memory "${MEM:-6g}" \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$snap":/lf:ro -v "$rev":/rev $extra -w /rev lfphys-viz "$@"
