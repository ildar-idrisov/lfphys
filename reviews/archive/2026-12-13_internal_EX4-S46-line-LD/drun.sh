#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# usage: drun.sh <n> <cmd...>   (from anywhere)
# SNAP = the reviewed tree (read-only at /lf; default: the repository this folder sits in, two levels up);
# REC46 = the built recordings folder of s46 (read-only at /rec46; LFVIZ_RECORDINGS points there);
# SCRATCH = a writable folder outside the repository (at /out). This review's own folder is mounted at /rv (read-only),
# so the scripts run from it even when SNAP is a snapshot without them.
if [ $# -lt 2 ] || [ "$1" = "--help" ] || [ "$1" = "-h" ]; then sed -n '4,8p' "$0"; exit 0; fi   # never the image's default (a server)
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ by the integration step I4b, 2026-12-13: root path fixed, one level deeper]
repo="${SNAP:-$(cd "$here/../../.." && pwd)}"
n=$1; shift
extra=()
[ -n "$REC46" ] && extra+=(-v "$REC46":/rec46:ro -e LFVIZ_RECORDINGS=/rec46)
[ -n "$SCRATCH" ] && extra+=(-v "$SCRATCH":/out)
docker run --rm --name lf-ex4-rs4d-$n --memory 8g --cpus 4 --cpuset-cpus 0-3 -e LFPHYS_NO_GPU=1 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$repo":/lf:ro -v "$here":/rv:ro "${extra[@]}" -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys -e PYTHONDONTWRITEBYTECODE=1 lfphys-viz "$@"
