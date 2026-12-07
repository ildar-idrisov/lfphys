#!/bin/bash
# usage: drun.sh <n> <cmd...>  (the response's runs: containers lf-ex3-pcu-<n>)
n=$1; shift
docker run --rm --name lf-ex3-pcu-$n --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v /home/ildar/hdd/projects/i/lfphys:/lf -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz "$@"
