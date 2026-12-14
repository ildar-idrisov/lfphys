#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C00 (review R-S4c): the suites that cover «Power line». (1) test_s46_line.py without a build (what CI runs: the
# transformed points skip); (2) the same and the screen tests' line rows on the implementers' built set (REC46, whose
# keys match the tree: c02 (a)), so nothing skips; (3) the i18n catalogue and the site registry (news.json).
# Run: REC46=… ./c00_tests.sh > c00_tests.txt 2>&1
here="$(cd "$(dirname "$0")" && pwd)"
: "${REC46:?set REC46}"
T=s46_oscillating_circuit/tests
echo "== (1) test_s46_line.py, no build"
REC46= "$here/drun.sh" c00a python -m pytest -q -p no:cacheprovider -rs "$T/test_s46_line.py" 2>&1 | tail -15
echo "== (2) on the built set"
REC46="$REC46" "$here/drun.sh" c00b python -m pytest -q -p no:cacheprovider -rs "$T/test_s46_line.py" \
  "$T/test_s46_screens.py" -k "line or every_grid_point or bench_is_a_bench" 2>&1 | tail -15
echo "== (3) i18n and the registry"
# (the full two files take over 25 CPU-minutes, every world run headless; the parts that read S46's texts and the news)
REC46= "$here/drun.sh" c00c python -m pytest -q -p no:cacheprovider -rs --durations=5 tests/test_i18n.py -k "flat_object or \
  translated_differently or every_msgid_of_the_code or built_at_run_time or formats_the_player or unused or \
  (every_text_a_world_sends and s46)" 2>&1 | tail -15
REC46= "$here/drun.sh" c00e python -m pytest -q -p no:cacheprovider -rs tests/test_site_registry.py -k "news or \
  catalogue_text or (budgets and s46) or (audience and s46)" 2>&1 | tail -15
REC46= "$here/drun.sh" c00d python site/news.py 2>&1 | tail -8
