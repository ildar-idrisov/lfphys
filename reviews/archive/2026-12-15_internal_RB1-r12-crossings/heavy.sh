#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-F2: run a heavy command (> 2 min) under the shared lock of the build, started only when the host has
# MemAvailable >= 24 GB, a 1-min load < 10 and /proc/pressure/io full avg60 < 20 (the build's brief).
# Usage: HEAVY_LOCK=<the build's shared lock file> heavy.sh CMD...
case "$1" in -h|--help) sed -n 4,7p "$0"; exit 0;; esac
LOCK=${HEAVY_LOCK:?set HEAVY_LOCK to the shared lock file}
exec flock "$LOCK" sh -c '
  while :; do
    mem=$(awk "/MemAvailable/ {print int(\$2/1048576)}" /proc/meminfo)
    load=$(awk "{print int(\$1)}" /proc/loadavg)
    io=$(awk "/^full/ {split(\$3,a,\"=\"); print int(a[2])}" /proc/pressure/io)
    if [ "$mem" -ge 24 ] && [ "$load" -lt 10 ] && [ "$io" -lt 20 ]; then break; fi
    echo "$(date -Iseconds) waiting: mem ${mem} GB, load ${load}, io ${io}"; sleep 30
  done
  echo "$(date -Iseconds) gate open"; exec "$@"' sh "$@"
