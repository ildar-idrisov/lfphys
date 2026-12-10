#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Rerun review R-E4a's checks. usage: run.sh [--help] [DOWNLOAD_DIR]
# DOWNLOAD_DIR (default: a fresh temporary folder) receives the two documents C02 and C05 read; they are treated as
# data: nothing from it is executed, and it is mounted read-only into the container.
set -euo pipefail
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then sed -n 4,6p "$0"; exit 0; fi
here="$(cd "$(dirname "$0")" && pwd)"
# [moved to reviews/archive/ by the R-E4a processing, 2026-12-08: one level deeper]
repo="$(cd "$here/../../.." && pwd)"
src="${1:-$(mktemp -d)}"
mkdir -p "$src"
UA="Mozilla/5.0 (X11; Linux x86_64) review-client"
[ -f "$src/56211e.pdf" ] || curl -sL -m 120 -A "$UA" -o "$src/56211e.pdf" \
  https://www.famaf.unc.edu.ar/~pury/famaf.gui/modern1/leybold/56211e.pdf
[ -f "$src/AHTTv600.pdf" ] || curl -sL -m 600 -A "$UA" -o "$src/AHTTv600.pdf" \
  https://ahtt.mit.edu/wp-content/uploads/2024/04/AHTTv600.pdf
sha256sum "$src/56211e.pdf" "$src/AHTTv600.pdf"   # expected prefixes 600bc0739b6de815, d318176a9cac997d
pdftoppm -r 1200 -gray -x 700 -y 8950 -W 4250 -H 3330 "$src/56211e.pdf" "$src/ldfig"
pdftotext -layout "$src/AHTTv600.pdf" "$src/ahtt.txt"

drun() {  # drun <name> <script> [args]: the repository read-only at /lf, the downloads read-only at /src
  local n=$1; shift
  docker run --rm --name "lf-ex4-rea-$n" --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -v "$repo":/lf:ro -v "$src":/src:ro -w /lf/visualizations \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz python -P "$@"
}
R=/lf/reviews/archive/2026-12-07_internal_EX4-devices  # [path after the move to archive/]
drun c00 -m pytest -q -p no:cacheprovider /lf/lfphys/tests/test_iron_core.py /lf/lfphys/tests/test_cell.py \
  /lf/lfphys/tests/test_resistance_wire.py /lf/lfphys/tests/test_circuit_parts.py \
  /lf/lfphys/tests/test_instruments_electric.py /lf/lfphys/tests/test_circuits.py \
  /lf/lfphys/tests/test_circuit_devices.py /lf/lfphys/tests/test_codes.py 2>&1 | tail -3 > "$here/c00_engine_tests.txt"
# WORLDS=1 runs the worlds' tests too (hours: the s26/s32 grid tests); their record is c00_world_tests.txt
[ "${WORLDS:-0}" = 1 ] && drun c00w -m pytest -q -p no:cacheprovider /lf/visualizations/s26_lamp_circuit/tests /lf/visualizations/s32_ac_filter/tests \
  /lf/visualizations/u45_power_electronics/tests /lf/visualizations/u46_electrons_in_wire/tests 2>&1 | tail -3 \
  > "$here/c00_world_tests_rerun.txt" || true
drun c01 $R/c01_core_model.py > "$here/c01_core_model.txt" 2>&1
drun c02 $R/c02_ld_loop.py --pgm /src/ldfig-1.pgm > "$here/c02_ld_loop.txt" 2>&1
drun c03 $R/c03_core_circuit.py > "$here/c03_core_circuit.txt" 2>&1
drun c04 $R/c04_cell.py > "$here/c04_cell.txt" 2>&1
drun c05 $R/c05_wire.py --ahtt /src/ahtt.txt > "$here/c05_wire.txt" 2>&1
drun c06 $R/c06_parts.py > "$here/c06_parts.txt" 2>&1
drun c07 $R/c07_meters.py > "$here/c07_meters.txt" 2>&1
drun c08 $R/c08_fit_ulp.py > "$here/c08_fit_ulp.txt" 2>&1
drun c09 $R/c09_i18n.py > "$here/c09_i18n.txt" 2>&1
echo "done: outputs c0*.txt in $here"
