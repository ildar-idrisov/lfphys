#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Response to review R-E3: run a command in Docker (lfphys-viz, CPU only) with a repository tree read-only at /lf and
# this folder at /rc (the review's own scripts are then at /lf/reviews/archive/2026-12-19_internal_RB1-engine-R03/scripts).
# Usage: run.sh <name> <repository root> <command...>
#   e.g. run.sh mut <repo> python3 /lf/reviews/archive/2026-12-19_internal_RB1-engine-R03/scripts/re3_mutants.py
#        run.sh new <repo> python3 /rc/pe3_mutants_new.py
#        run.sh w3 <repo> python3 /rc/w3_lines.py
set -e
name=$1; repo=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
exec docker run --rm --name "lf-rb1-pe3-$name" --cpus 4 --memory 6g \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$repo":/lf:ro -v "$here":/rc -w /rc lfphys-viz "$@"
