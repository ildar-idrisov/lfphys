#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C04 (review R-S4a): each world's screen tests on the implementers' built atlases (the keys computed with the build's
# recorder hash by the plugin c04_built_key.py; a key matches only where the world's code is this working tree's): the
# every-point tests that skipped or sampled in c00 run on every point, and every way is read off the atlas.
# Run: REC24=… REC25=… REC27=… ./c04_ways_on_atlas.sh > c04_ways_on_atlas.txt
here="$(cd "$(dirname "$0")" && pwd)"
rv="/lf/reviews/archive/$(basename "$here")"  # [path after the move to archive/, integration step I4, 2026-12-10]
"$here/drun.sh" c04 bash -c "
  cd /lf/visualizations
  export PYTHONPATH=\$PYTHONPATH:$rv
  for w in s24_ohms_law:24 s25_connections:25 s27_emf_internal_resistance:27; do
    n=\${w%%:*}; r=/rec\${w##*:}
    echo \"== \$n on its built atlas (LFVIZ_RECORDINGS=\$r)\"
    LFVIZ_RECORDINGS=\$r python3 -m pytest -q -p no:cacheprovider -p c04_built_key --tb=short -rs \$n/tests/test_\${n%%_*}_screens.py 2>&1 | tail -25
  done"
