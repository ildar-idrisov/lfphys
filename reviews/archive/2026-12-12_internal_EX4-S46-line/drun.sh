#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# usage: drun.sh <n> <cmd...>   (from anywhere; the repository is mounted read-only at /lf)
# extra mounts: REC46 = the built recordings folder of s46 (read-only at /rec46; LFVIZ_RECORDINGS points there);
# SCRATCH = a writable folder for outputs (at /out)
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ by the integration step I4b, 2026-12-13: root path fixed, one level deeper]
repo="$(cd "$here/../../.." && pwd)"   # the review folder sits in reviews/ (one level deeper after a move to archive/)
n=$1; shift
extra=()
[ -n "$REC46" ] && extra+=(-v "$REC46":/rec46:ro -e LFVIZ_RECORDINGS=/rec46)
[ -n "$SCRATCH" ] && extra+=(-v "$SCRATCH":/out)
docker run --rm --name lf-ex4-rs4c-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro "${extra[@]}" -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys -e PYTHONDONTWRITEBYTECODE=1 lfphys-viz "$@"
