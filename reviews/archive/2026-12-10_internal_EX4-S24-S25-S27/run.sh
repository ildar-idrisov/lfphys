#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Reruns every check of review R-S4a. REC24, REC25, REC27 must name the built recordings folders of s24, s25 and s27
# (site/record.py --world …), mounted read-only; SCRATCH a writable folder outside the repository (c05's set-ups and
# its copies of the views). The review read the implementers' built sets of 2026-12-10. About 15 CPU-minutes.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
: "${REC24:?set REC24}" "${REC25:?set REC25}" "${REC27:?set REC27}" "${SCRATCH:?set SCRATCH}"
export REC24 REC25 REC27 SCRATCH
cd "$here"
./c00_tests.sh > c00_tests.txt 2>&1
for c in c01_closed_forms c02_atlas_scan c03_dc_start; do
  ./drun.sh "$c" python "/lf/reviews/archive/$(basename "$here")/$c.py" > "$c.txt" 2>&1  # [path after the move to archive/, integration step I4, 2026-12-10]
done
./c04_ways_on_atlas.sh > c04_ways_on_atlas.txt 2>&1
./c05_schematic.sh > c05_schematic.txt 2>&1
