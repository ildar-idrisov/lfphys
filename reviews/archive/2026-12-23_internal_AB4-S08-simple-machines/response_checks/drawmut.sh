#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# R-W08 drawing mutants (run by P-08: container names lf-ab4-p08-*, port 18752): rebuild (python mutants) + private server on mutd + s08_screens.mjs EN 1280x800
R=${RW08:?the notes folder with mutd/, work/, pw/}
OUT=$R/work/out/drawmut; mkdir -p $OUT
gate() { while true; do m=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); l=$(awk '{print int($1)}' /proc/loadavg); io=$(awk '/full/{split($3,a,"=");print int(a[2])}' /proc/pressure/io); [ "$m" -ge 20 ] && [ "$l" -lt 10 ] && [ "$io" -lt 20 ] && break; sleep 30; done; }
build() { gate; docker run --rm --name lf-ab4-p08-recd --cpus 2 --cpuset-cpus 8-11 --memory 4g --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v $R/mutd:/lf -v $R/work/recd:/rec -w /lf/visualizations lfphys-viz python3 site/record.py --world s08_simple_machines --out /rec > $OUT/build_$1.txt 2>&1; }
srv() { docker rm -f lf-ab4-p08-srvd >/dev/null 2>&1; docker run -d --name lf-ab4-p08-srvd --cpus 2 --cpuset-cpus 8-11 --memory 4g --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -p 18752:8479 -v $R/mutd:/lf:ro -v $R/runsd:/lf/visualizations/runs -v $R/work/recd:/rec:ro -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 \
  -e LFVIZ_RECORDINGS=/rec -w /lf/visualizations lfphys-viz python3 server/serve.py --host 0.0.0.0 --port 8479 --max-workers 1 >/dev/null; sleep 8; }
screens() { gate; docker run --rm --init --name lf-ab4-p08-pw --cpus 2 --cpuset-cpus 8-11 --shm-size=2g --network host --memory=4g \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -v $R/pw:/pw -v $R/mutd/visualizations/tests/browser:/t:ro -v $R/mutd/visualizations/s08_simple_machines/tests:/own:ro \
  -w /pw -e LFVIZ_LANG=en -e SHOTS=/pw/shots_mut \
  mcr.microsoft.com/playwright:v1.58.2-jammy sh -c "cp /t/lfi18n.mjs /pw/ && cp /own/s08_screens.mjs /pw/ && node /pw/s08_screens.mjs 18752 1280x800" > $OUT/screens_$1.txt 2>&1; }
for i in "$@"; do
  if [ "$i" != base ]; then python3 -I $R/work/drawmut.py $i; fi
  docker rm -f lf-ab4-p08-srvd >/dev/null 2>&1
  build $i   # P-08: every mutant built (view.js is in the recordings' key; after mutant 2 the build held its mutated worlds.py)
  srv; screens $i
  echo "$i $(tail -1 $OUT/screens_$i.txt)" >> $OUT/summary.txt
  docker rm -f lf-ab4-p08-srvd >/dev/null 2>&1
  if [ "$i" != base ]; then python3 -I $R/work/drawmut.py $i --revert; fi
  case "$i" in 0|1|2) : ;; esac
done
