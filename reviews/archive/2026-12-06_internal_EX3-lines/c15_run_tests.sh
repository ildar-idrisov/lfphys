#!/bin/sh
# c15: the diff's own test files on this host (no AVX-512), with their durations; r14's fast tests only.
R=/home/ildar/hdd/projects/i/lfphys
docker run --rm --name lf-ex3-rvl-15 --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 -e OMP_NUM_THREADS=4 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -v $R:/lf -w /lf/lfphys \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz \
  python -m pytest -q -p no:cacheprovider --durations=15 tests/test_tline.py tests/test_thin_wires.py tests/test_fdtd_lumped.py
docker run --rm --name lf-ex3-rvl-16 --memory 8g --cpus 4 -e LFPHYS_NO_GPU=1 -e OMP_NUM_THREADS=4 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -v $R:/lf -w /lf/visualizations \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys lfphys-viz \
  python -m pytest -q -p no:cacheprovider --durations=10 r14_long_circuit/tests/test_r14_long_circuit.py
