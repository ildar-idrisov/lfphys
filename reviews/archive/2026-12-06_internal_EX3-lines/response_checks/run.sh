#!/bin/sh
# Usage: run.sh <n> <script.py> [args]  -- runs a response check in the lfphys-viz image (review EX3-lines, response)
n=$1; shift
s=$1; shift
R=/home/ildar/hdd/projects/i/lfphys
exec docker run --rm --name lf-ex3-pl-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 -e OMP_NUM_THREADS=4 \
  -e OPENBLAS_NUM_THREADS=4 -e MKL_NUM_THREADS=4 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v $R:/lf -w /lf/visualizations -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  lfphys-viz python -u /lf/reviews/archive/2026-12-06_internal_EX3-lines/response_checks/$s "$@"
# (path set to the archive when the processed review was moved there, 2026-12-06)
