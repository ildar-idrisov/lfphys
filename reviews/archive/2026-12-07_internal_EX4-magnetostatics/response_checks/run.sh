#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Run one check of the response to review R-E4b in the project's image, from the repository root:
#   sh <this folder>/run.sh r01_after.py        a check script; its output goes to out/<script>.out.txt
#   sh <this folder>/run.sh tests               the module's test file, with durations (out/tests.out.txt)
#   sh <this folder>/run.sh before              the same tests against the module as reviewed (before.diff applied in
#                                               reverse to a copy of the package and its tests inside the container
#                                               by apply_diff.py; out/before.out.txt)
# The repository is mounted read-only; containers lf-ex4-pb-<name>, removed on exit.
set -e
D=$(dirname "$0")
S=$1; shift
N=$(echo "${S%.py}" | tr '_' '-' | cut -c1-20)
T="python -m pytest -p no:cacheprovider -q --durations=0 tests/test_magnetostatics.py"
case "$S" in
  tests) CMD="$T"; O=tests ;;
  before) CMD="mkdir /tmp/old && cp -r /lf/lfphys/lfphys /lf/lfphys/tests /tmp/old/ && python /lf/$D/apply_diff.py \
/tmp/old/lfphys/core/em/magnetostatics.py /lf/$D/before.diff && cd /tmp && export \
PYTHONPATH=/tmp/old:/lf/visualizations:/lf/visualizations/server && python -c 'import lfphys; print(lfphys.__file__)' \
&& python -m pytest -p no:cacheprovider -q --rootdir /tmp/old /tmp/old/tests/test_magnetostatics.py"; O=before ;;
  *) CMD="python /lf/$D/$S $*"; O=${S%.py} ;;
esac
docker run --rm --name "lf-ex4-pb-$N" --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 -e OMP_NUM_THREADS=4 \
  -e OPENBLAS_NUM_THREADS=4 -e PYTHONDONTWRITEBYTECODE=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$(pwd)":/lf:ro -w /lf/lfphys -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  lfphys-viz sh -c "$CMD" > "$D/out/$O.out.txt" 2>&1 || echo "exit $?" >> "$D/out/$O.out.txt"
