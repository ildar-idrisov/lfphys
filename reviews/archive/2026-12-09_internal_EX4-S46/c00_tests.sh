#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C00 (review R-S4b): the world's own tests (fast; the ways on the iron read from the built atlas mounted at /rec) and
# the i18n suite's checks that cover a world's texts. Run: REC=<built recordings> ./c00_tests.sh > c00_tests.txt
here="$(cd "$(dirname "$0")" && pwd)"
REC="${REC:?set REC to a built recordings folder}" "$here/drun.sh" c00 bash -c '
  cd /lf/visualizations
  LFVIZ_RECORDINGS=/rec python3 -m pytest -q -p no:cacheprovider --tb=short s46_oscillating_circuit/tests 2>&1 | tail -15
  python3 -m pytest -q -p no:cacheprovider --tb=short tests/test_i18n.py \
    -k "every_msgid or s46 or flat_object or differently or formats_the_player or built_at_run_time" 2>&1 | tail -8'
