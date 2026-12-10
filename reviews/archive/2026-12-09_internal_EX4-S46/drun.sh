#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# usage: drun.sh <n> <cmd...>   (from anywhere; the repository is mounted read-only at /lf)
# extra mounts: set REC=<a built recordings folder> to mount it read-only at /rec (c02, c03 read a built atlas there)
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ (integration step I4; the R-S4b processing had moved it), root path fixed 2026-12-10: one level deeper]
repo="$(cd "$here/../../.." && pwd)"
n=$1; shift
extra=()
[ -n "$REC" ] && extra=(-v "$REC":/rec:ro)
docker run --rm --name lf-ex4-rs4b-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro "${extra[@]}" -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys -e PYTHONDONTWRITEBYTECODE=1 lfphys-viz "$@"
