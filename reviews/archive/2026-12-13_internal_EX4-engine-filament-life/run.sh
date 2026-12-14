#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Reruns every check of review R-E4c. SNAP: the reviewed tree (default: this repository); SCRATCH: a writable folder
# outside the repository holding the reviewed diff as engine_life.diff (c03 reads it at /out/engine_life.diff).
# About 10 CPU-minutes on two cores, most of it c02 (f) and c00.
[ "$1" = "--help" ] || [ "$1" = "-h" ] && { sed -n '4,6p' "$0"; exit 0; }
set -e
here="$(cd "$(dirname "$0")" && pwd)"
: "${SCRATCH:?set SCRATCH}"
export SNAP SCRATCH
cd "$here"
./drun.sh c01 python /rv/c01_sources.py > c01_sources.txt 2>&1
./drun.sh c02 python /rv/c02_life.py > c02_life.txt 2>&1
./drun.sh c03 python /rv/c03_i18n.py --diff /out/engine_life.diff > c03_i18n.txt 2>&1
./c00_tests.sh > c00_tests.txt 2>&1
