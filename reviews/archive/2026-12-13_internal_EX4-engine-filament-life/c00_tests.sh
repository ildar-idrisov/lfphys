#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# C00 (review R-E4c): the suites that cover the diff. (1) the two new tests; (2) the whole of test_data_electric.py and
# the Filament tests of test_circuit_devices.py; (3) the engine's i18n catalogue tests and the visualizations' msgid
# completeness tests (the engine's msgids are merged there).
# Run: SNAP=… ./c00_tests.sh > c00_tests.txt 2>&1   (--help: this text)
[ "$1" = "--help" ] || [ "$1" = "-h" ] && { sed -n '4,7p' "$0"; exit 0; }
here="$(cd "$(dirname "$0")" && pwd)"
echo "== (1) the two new tests"
"$here/drun.sh" c00a python -m pytest -q -p no:cacheprovider -rs \
  "tests/test_circuit_devices.py::test_filament_life_bound_by_evaporation" \
  "tests/test_data_electric.py::test_tungsten_evaporation_against_its_tables" 2>&1 | tail -5
echo "== (2) test_data_electric.py, and test_circuit_devices.py -k filament"
"$here/drun.sh" c00b python -m pytest -q -p no:cacheprovider -rs tests/test_data_electric.py \
  "tests/test_circuit_devices.py" -k "filament or lamp or electric or tungsten or datasets" 2>&1 | tail -5
echo "== (3) i18n"
"$here/drun.sh" c00c python -m pytest -q -p no:cacheprovider -rs tests/test_i18n_engine.py 2>&1 | tail -5
"$here/drun.sh" c00d bash -c "cd /lf/visualizations && python -m pytest -q -p no:cacheprovider -rs tests/test_i18n.py \
  -k 'flat_object or translated_differently or every_msgid_of_the_code or built_at_run_time or unused or no_cyrillic'" 2>&1 | tail -5
