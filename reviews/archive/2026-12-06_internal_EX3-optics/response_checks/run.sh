#!/bin/sh
# Run one response check (or any command) in the project's image, from the repository root:
#   sh reviews/archive/2026-12-06_internal_EX3-optics/response_checks/run.sh <n> python <script> [args]
# The container is named lf-ex3-po-<n> (stopped by name only).
set -e
N=$1
shift
docker run --rm --name "lf-ex3-po-$N" --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$(pwd)":/lf -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  lfphys-viz "$@"
