#!/bin/sh
# Run one check script of this review in the project's image (from the repository root):
#   sh reviews/archive/2026-12-06_internal_EX3-optics/run.sh  (path fixed after the move to archive/)
#  was: sh reviews/2026-12-06_internal_EX3-optics/run.sh NN_name.py [name-suffix]
# Output is written next to the script as NN_name.out.txt.
set -e
R=/lf/reviews/archive/2026-12-06_internal_EX3-optics  # path fixed after the move to archive/ (responder, 2026-12-06)
S=$1
N=${2:-x}
docker run --rm --name "lf-ex3-rvo-$N" --memory 6g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$(pwd)":/lf -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  lfphys-viz python "$R/$S" > "reviews/archive/2026-12-06_internal_EX3-optics/${S%.py}.out.txt" 2>&1  # path fixed after the move to archive/
