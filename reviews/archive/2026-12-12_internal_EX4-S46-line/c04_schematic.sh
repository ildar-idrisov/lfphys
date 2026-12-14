#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C04 (review R-S4c): the schematic of every «Power line» point against its computed circuit, in the node image (no
# browser). SCRATCH must name the writable folder where c02 wrote c02_line_points.json.
# Run: SCRATCH=… ./c04_schematic.sh > c04_schematic.txt
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ by the integration step I4b, 2026-12-13: root path fixed, one level deeper]
repo="$(cd "$here/../../.." && pwd)"
: "${SCRATCH:?set SCRATCH}"
docker run --rm --name lf-ex4-rs4c-c04 --memory 4g --cpus 2 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$repo":/lf:ro -v "$SCRATCH":/out node:20-bookworm-slim node "/lf/reviews/archive/$(basename "$here")/c04_schematic_check.mjs"
