#!/bin/bash
# usage: drun.sh <n> <cmd...>
n=$1; shift
docker run --rm --name lf-ex3-rvc-$n --memory 6g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v /home/ildar/hdd/projects/i/lfphys:/lf -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz "$@"
