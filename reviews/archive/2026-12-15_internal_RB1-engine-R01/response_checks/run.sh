#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Response to review R-E1: run a command in Docker (lfphys-viz, CPU only) with a repository tree read-only at /lf and
# this folder at /rc (the review's own scripts are then at /lf/reviews/archive/2026-12-15_internal_RB1-engine-R01/scripts).
# Usage: run.sh <name> <repository root> <command...>
#   e.g. run.sh li <repo> python /rc/probe_li.py > probe_li.txt
#        run.sh b1 <repo> python /lf/reviews/archive/2026-12-15_internal_RB1-engine-R01/scripts/checks_bohm_switch.py
#   probe_equiv.py "before": PYTHONPATH pointing at a copy of the engine package with the files as reviewed.
set -e
name=$1; repo=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
exec docker run --rm --name "lf-rb1-pe1-$name" --cpus 4 --memory 8g \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$repo":/lf:ro -v "$here":/rc -w /rc lfphys-viz "$@"
