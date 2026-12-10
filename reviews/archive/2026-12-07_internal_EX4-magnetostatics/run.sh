#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Run one check script of review R-E4b in the project's image, from the repository root:
#   sh reviews/archive/2026-12-07_internal_EX4-magnetostatics/run.sh c02_air_coils.py [args]
#   sh reviews/archive/2026-12-07_internal_EX4-magnetostatics/run.sh tests        (the module's own test file, with durations)
# The repository is mounted read-only; the output goes to out/<script>.out.txt next to this file.
set -e
# root paths (here and in the usage lines above) fixed on archiving (moved to reviews/archive/, 2026-12-08)
D=reviews/archive/2026-12-07_internal_EX4-magnetostatics
S=$1; shift
N=$(echo "${S%.py}" | tr '_' '-' | cut -c1-24)
if [ "$S" = tests ]; then
  CMD="python -m pytest -p no:cacheprovider -q --durations=0 tests/test_magnetostatics.py"; W=/lf/lfphys; O=c00_pytest
else
  CMD="python /lf/$D/$S $*"; W=/lf/visualizations; O=${S%.py}
fi
docker run --rm --name "lf-ex4-reb-$N" --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 -e OMP_NUM_THREADS=4 \
  -e OPENBLAS_NUM_THREADS=4 -e PYTHONDONTWRITEBYTECODE=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$(pwd)":/lf:ro -w $W -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  lfphys-viz $CMD > "$D/out/$O.out.txt" 2>&1
