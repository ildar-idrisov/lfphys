#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C00 (review R-S4a): the three worlds' own tests (each with its built recordings folder as LFVIZ_RECORDINGS: the
# implementers' build was made with the patched site/atlas.py, so its keys do not match and the tests that need a
# matching atlas skip or sample — c02 reads their outcomes off the atlases), and the i18n suite's tests that cover a
# world's texts. Run: REC24=… REC25=… REC27=… ./c00_tests.sh > c00_tests.txt   (about 15 CPU-minutes)
here="$(cd "$(dirname "$0")" && pwd)"
"$here/drun.sh" c00 bash -c '
  cd /lf/visualizations
  for w in s24_ohms_law:24 s25_connections:25 s27_emf_internal_resistance:27; do
    n=${w%%:*}; r=/rec${w##*:}
    echo "== $n (LFVIZ_RECORDINGS=$r)"
    LFVIZ_RECORDINGS=$r python3 -m pytest -q -p no:cacheprovider --tb=short -rs $n/tests 2>&1 | tail -25
  done
  echo "== i18n"
  python3 -m pytest -q -p no:cacheprovider --tb=short tests/test_i18n.py \
    -k "every_msgid or s24 or s25 or s27 or flat_object or differently or formats_the_player or built_at_run_time" 2>&1 | tail -8
  echo "== the related links (tests/test_site_registry.py)"
  python3 -m pytest -q -p no:cacheprovider --tb=line tests/test_site_registry.py -k related 2>&1 | tail -6'
