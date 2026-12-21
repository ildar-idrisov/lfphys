#!/bin/bash
# root path fixed after the move to reviews/archive/ (P-E3, 2026-12-19): the -v of the review folder below
# usage: run.sh <name> <command...> -- runs a command in lfphys-viz: repository read-only at /lf, re3 scratch rw at
# /work, the review folder rw at /rev; CPUs 12-15, 6 GB; output to re3/out/<name>.txt
cd /home/ildar/hdd/projects/i/lfphys-work/rb1/re3
mkdir -p out
name=$1; shift
docker run --rm --name lf-rb1-re3-$name --memory 6g --cpus 4 --cpuset-cpus 12-15 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v /home/ildar/hdd/projects/i/lfphys:/lf:ro -v /home/ildar/hdd/projects/i/lfphys-work/rb1/re3:/work \
  -v /home/ildar/hdd/projects/i/lfphys/reviews/archive/2026-12-19_internal_RB1-engine-R03:/rev \
  -v /home/ildar/hdd/projects/i/lfphys-work/rb1/f3/runs:/f3runs:ro -w /work \
  lfphys-viz "$@" > out/$name.txt 2>&1
echo "exit $?" >> out/$name.txt
