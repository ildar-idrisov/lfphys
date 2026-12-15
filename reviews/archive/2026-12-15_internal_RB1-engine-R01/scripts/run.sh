#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-E1 (RB1 engine): run a command in Docker (lfphys-viz, CPU only) on a snapshot of the repository.
# Usage: run.sh <name> <snapshot dir> <review dir> <command...>
#   the snapshot (git archive HEAD + the uncommitted files) is mounted read-only at /lf, the review folder at /rev,
#   the old module of step E (lfphys-work/rb1/e/orig) at /orig if ORIG is set.
set -e
name=$1; snap=$2; rev=$3; shift 3
extra=""
[ -n "$ORIG" ] && extra="-v $ORIG:/orig:ro"
exec docker run --rm --name "lf-rb1-re1-$name" --cpuset-cpus 8-11 --cpus 4 --memory 8g \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$snap":/lf:ro -v "$rev":/rev $extra -w /rev lfphys-viz "$@"
