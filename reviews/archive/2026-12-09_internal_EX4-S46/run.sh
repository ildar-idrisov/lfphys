#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Reruns every check of review R-S4b. REC must name a built recordings folder of S46 (site/record.py --world
# s46_oscillating_circuit), mounted read-only at /rec; the review read the implementers' build of 2026-12-09.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
: "${REC:?set REC to a built recordings folder}"
export REC
cd "$here"
./c00_tests.sh > c00_tests.txt 2>&1
for c in c01_closed_forms c02_atlas_scan c03_points_timing c04_ms_table c05_sweep_direction; do
  ./drun.sh "$c" python "/lf/reviews/archive/$(basename "$here")/$c.py" > "$c.txt" 2>&1  # [path after the move to archive/, integration step I4, 2026-12-10]
done
