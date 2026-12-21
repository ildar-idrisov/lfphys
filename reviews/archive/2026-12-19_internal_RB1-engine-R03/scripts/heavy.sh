#!/bin/bash
# usage: heavy.sh <name> <command...>: waits for the host's limits (MemAvailable >= 20 GB, load < 10, io full avg60 < 20),
# then run.sh under the shared heavy lock
cd /home/ildar/hdd/projects/i/lfphys-work/rb1/re3
mkdir -p out
exec flock /home/ildar/hdd/projects/i/lfphys-work/ex4/heavy.lock bash -c '
while true; do
  mem=$(awk "/MemAvailable/{print int(\$2/1048576)}" /proc/meminfo)
  load=$(awk "{print int(\$1)}" /proc/loadavg)
  io=$(awk "/full/{split(\$3,a,\"=\"); print int(a[2])}" /proc/pressure/io)
  if [ "$mem" -ge 20 ] && [ "$load" -lt 10 ] && [ "$io" -lt 20 ]; then break; fi
  echo "$(date +%T) waiting: mem $mem load $load io $io" >> out/'"$1"'.wait; sleep 30
done
echo "$(date +%T) start" >> out/'"$1"'.wait
./run.sh "$@"
echo "$(date +%T) end" >> out/'"$1"'.wait' _ "$@"
