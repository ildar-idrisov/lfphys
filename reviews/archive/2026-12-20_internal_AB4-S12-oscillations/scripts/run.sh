#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-S12: run a command in Docker (lfphys-viz, CPU only) on a snapshot (or a copy) of the repository.
# Usage: run.sh <name> <snapshot dir> <review dir> [<recordings dir>] -- <command...>
#   the snapshot is mounted read-only at /lf, the review folder at /rev (its scripts and outputs), a recordings folder
#   of a private build of the world read-only at /rec. CPUS (default 1, at most 2 without the heavy lock) and MEM
#   (default 4g) set the container's limits; CPUSET its cores within 0-3 (default 0-1).
set -e
case "$1" in -h|--help) sed -n '4,8p' "$0"; exit 0;; esac
name=$1; snap=$2; rev=$3; shift 3
extra=""
if [ "$1" != "--" ]; then extra="-v $1:/rec:ro"; shift; fi
shift
exec docker run --rm --name "lf-ab4-ra3-$name" --cpuset-cpus "${CPUSET:-0-1}" --cpus "${CPUS:-1}" --memory "${MEM:-4g}" \
  --user "$(id -u):$(id -g)" --tmpfs /scratch -e HOME=/scratch -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys ${EXTRA_ENV} \
  -v "$snap":/lf:ro -v "$rev":/rev $extra -w /rev lfphys-viz "$@"
