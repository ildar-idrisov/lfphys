#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# EX4 step E-Cell: download Energizer's three documents, check them, convert the pages, digitise and fit.
# usage: ecell_run.sh [--help] [DOWNLOAD_DIR]
# DOWNLOAD_DIR (default: a fresh temporary folder) receives the PDFs and the converted pages (data: nothing in it is
# executed; it is mounted read-only into the container). Needs poppler (pdftocairo) on the host and Docker with the
# image lfphys-viz (visualizations/docker). Writes ecell_digitise.json, ecell_digitise_calib.txt and ecell_fit.txt
# beside this script. The documents are Energizer's copyright and stay out of the repository.
set -euo pipefail
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then sed -n 4,9p "$0"; exit 0; fi
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
dl="${1:-$(mktemp -d)}"
mkdir -p "$dl/svg"
UA="Mozilla/5.0 (X11; Linux x86_64) lfphys-sources"
get() {  # get <file> <url> <sha256>
  [ -f "$dl/$1" ] || curl -sfL -m 300 -A "$UA" -o "$dl/$1" "$2"
  echo "$3  $dl/$1" | sha256sum -c -
}
get batteryir.pdf https://data.energizer.com/pdfs/batteryir.pdf \
  19c8dc9430dd916c45fab1f5f5f1d10001e06fcf6e59c81cc2a4918c975918dc
get alkaline_appman.pdf https://data.energizer.com/pdfs/alkaline_appman.pdf \
  03dcd59e7cc2ebb91c5a025231754590842ae6007297982a297166a6bacad645
get e91_EBC-1102Q.pdf "https://courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf" \
  9283de2beb50e6dc98e97af4c7f1d90d1377f5eef870fb63585b717394146c37
for p in 1 2; do pdftocairo -svg -f $p -l $p "$dl/batteryir.pdf" "$dl/svg/ir-$p.svg"; done
for p in 4 9 10 11 12; do pdftocairo -svg -f $p -l $p "$dl/alkaline_appman.pdf" "$dl/svg/alk-$p.svg"; done
for p in 1 2; do pdftocairo -svg -f $p -l $p "$dl/e91_EBC-1102Q.pdf" "$dl/svg/e91-$p.svg"; done
name="${ECELL_CONTAINER:-lfphys-ecell-$$}"
drun() {
  docker run --rm --name "$name-$1" --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/lf/lfphys -v "$repo":/lf:ro -v "$dl":/dl:ro \
    -w /lf/lfphys/sources/explore_EX4_2026-12-07 lfphys-viz "${@:2}"
}
drun dig python -I ecell_digitise.py /dl/svg > "$here/ecell_digitise.json" 2> "$here/ecell_digitise_calib.txt"
drun fit python ecell_fit.py ecell_digitise.json > "$here/ecell_fit.txt"
echo "done: $here/ecell_digitise.json, ecell_digitise_calib.txt, ecell_fit.txt"
