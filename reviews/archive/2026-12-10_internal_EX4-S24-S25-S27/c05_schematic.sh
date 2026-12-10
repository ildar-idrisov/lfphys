#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C05 (review R-S4a): the schematic of every slot combination against the computed circuit. Step 1 in lfphys-viz
# (python), step 2 in the node image (no browser). SCRATCH must name a writable folder (outside the repository).
# Run: SCRATCH=… ./c05_schematic.sh > c05_schematic.txt
set -e
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ (R-S4a processing, integration step I4), root paths fixed 2026-12-10: one level deeper]
repo="$(cd "$here/../../.." && pwd)"
: "${SCRATCH:?set SCRATCH to a writable folder}"
SCRATCH="$SCRATCH" "$here/drun.sh" c05a python "/lf/reviews/archive/$(basename "$here")/c05_schematic_setups.py"
docker run --rm --name lf-ex4-rs4a-c05b --memory 4g --cpus 2 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro -v "$SCRATCH":/out node:20-bookworm-slim node "/lf/reviews/archive/$(basename "$here")/c05_schematic_check.mjs"
