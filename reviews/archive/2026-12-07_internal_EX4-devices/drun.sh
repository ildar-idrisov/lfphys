#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# usage: drun.sh <n> <cmd...>   (from anywhere; the repository is mounted read-only at /lf)
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ by the R-E4a processing, 2026-12-08: one level deeper]
repo="$(cd "$here/../../.." && pwd)"
n=$1; shift
docker run --rm --name lf-ex4-rea-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys -e PYTHONDONTWRITEBYTECODE=1 lfphys-viz "$@"
