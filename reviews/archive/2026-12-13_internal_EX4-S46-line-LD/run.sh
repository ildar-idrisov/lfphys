#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Reruns every check of review R-S4d. SNAP: the reviewed tree (default: this repository); REC46: the built recordings
# folder of s46 (read-only); SCRATCH: a writable folder outside the repository (c01 writes the points there for c02
# and c03; c04 reads the reviewed diff, `git diff HEAD` of the reviewed tree, from $SCRATCH/snap_vs_HEAD.diff).
# About 2 CPU-hours, most of it c02 (each burnt-out run of 1 : 8 at 8 V: about 40 CPU-minutes); it takes the project's heavy-work lock ($LOCK).
[ "$1" = "--help" ] || [ "$1" = "-h" ] && { sed -n '4,7p' "$0"; exit 0; }
set -e
here="$(cd "$(dirname "$0")" && pwd)"
: "${REC46:?set REC46}" "${SCRATCH:?set SCRATCH}" "${LOCK:?set LOCK (the heavy-work lock file)}"
export SNAP REC46 SCRATCH
cd "$here"
./drun.sh c01 python /rv/c01_atlas_line.py > c01_atlas_line.txt 2>&1
./drun.sh c03 python /rv/c03_burnout.py > c03_burnout.txt 2>&1
./drun.sh c04 python /rv/c04_i18n.py --diff /out/snap_vs_HEAD.diff > c04_i18n.txt 2>&1
flock "$LOCK" bash -c '
  { echo "#### (1) the shown points nearest melting, fresh, against the build"
    ./drun.sh c02s python -u /rv/c02_reproduce.py --trace x4:0:8 x8:47:6
    echo "#### (2) run A: 1 : 8, 47 Ω, 8 V first in a fresh process, then 1 : 4, 0 Ω, 8 V"
    ./drun.sh c02a python -u /rv/c02_reproduce.py --trace --no-ripple x8:47:8 x4:0:8
    echo "#### (3) run B: the same two after another point"
    ./drun.sh c02b python -u /rv/c02_reproduce.py --trace --no-ripple x4:0:8 x8:47:6 x8:47:8; } > c02_reproduce.txt 2>&1
  ./drun.sh c05 python -u /rv/c05_switch_on.py > c05_switch_on.txt 2>&1
  ./c00_tests.sh > c00_tests.txt 2>&1'
