#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Reruns every check of review R-S4c. REC46 must name the built recordings folder of s46 (site/record.py --world
# s46_oscillating_circuit), mounted read-only; SCRATCH a writable folder outside the repository (c02 writes the line
# points there for c01 and c04). The review read the implementers' built set of 2026-12-12 (code hash dffc009b4541).
# About 40 CPU-minutes, most of it c00 (3) and c03; run it under the project's heavy-work lock.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
: "${REC46:?set REC46}" "${SCRATCH:?set SCRATCH}"
export REC46 SCRATCH
cd "$here"
# [moved to reviews/archive/ by the integration step I4b, 2026-12-13: root path fixed, one level deeper]
d="/lf/reviews/archive/$(basename "$here")"
./c00_tests.sh > c00_tests.txt 2>&1
./drun.sh c02 python "$d/c02_atlas_line.py" > c02_atlas_line.txt 2>&1
./drun.sh c01 python "$d/c01_line_physics.py" > c01_line_physics.txt 2>&1
./drun.sh c03 python "$d/c03_steady_state.py" > c03_steady_state.txt 2>&1
./c04_schematic.sh > c04_schematic.txt 2>&1
