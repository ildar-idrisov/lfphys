#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-W: run a heavy step under the host's shared lock, started only when the host has room
# (MemAvailable >= 24 GB, 1-min load < 10, io full avg60 < 20; wait otherwise).
# Usage: heavy.sh <lock file> <command...>
lock=$1; shift
exec flock "$lock" sh -c '
while :; do
  mem=$(awk "/MemAvailable/ {print int(\$2/1048576)}" /proc/meminfo)
  load=$(cut -d" " -f1 /proc/loadavg)
  io=$(awk "/^full/ {split(\$3,a,\"=\"); print a[2]}" /proc/pressure/io)
  if [ "$mem" -ge 24 ] && awk -v l="$load" -v i="$io" "BEGIN {exit !(l < 10 && i < 20)}"; then break; fi
  echo "waiting: mem ${mem} GB, load $load, io $io" >&2; sleep 30
done
exec "$@"' sh "$@"
