#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# usage: drun.sh <n> <cmd...>   (from anywhere; the repository is mounted read-only at /lf)
# extra mounts: REC24, REC25, REC27 = the built recordings folders of s24, s25, s27 (read-only at /rec24, /rec25,
# /rec27; c02 reads the built atlases there); SCRATCH = a writable folder for outputs (at /out)
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ (R-S4a processing (integration step I4)), root path fixed 2026-12-10: one level deeper]
repo="$(cd "$here/../../.." && pwd)"
n=$1; shift
extra=()
[ -n "$REC24" ] && extra+=(-v "$REC24":/rec24:ro)
[ -n "$REC25" ] && extra+=(-v "$REC25":/rec25:ro)
[ -n "$REC27" ] && extra+=(-v "$REC27":/rec27:ro)
[ -n "$SCRATCH" ] && extra+=(-v "$SCRATCH":/out)
docker run --rm --name lf-ex4-rs4a-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro "${extra[@]}" -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys -e PYTHONDONTWRITEBYTECODE=1 lfphys-viz "$@"
