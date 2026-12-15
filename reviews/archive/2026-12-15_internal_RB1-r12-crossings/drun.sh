#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-F2: run a command in the lfphys-viz image (CPU only) on a repository tree mounted read-only at /lf.
# Usage: drun.sh NAME TREE CMD...   (NAME: container suffix; TREE: the repository copy, e.g. a `git archive HEAD`
# snapshot with the reviewed files copied in; this review folder is mounted at /rev, writable)
set -e
case "$1" in -h|--help) sed -n 4,6p "$0"; exit 0;; esac
name=$1; tree=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
exec docker run --rm --name "lf-rb1-rf2-$name" --memory 8g --cpus 4 --cpuset-cpus 4-7 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 \
  -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$tree":/lf:ro -v "$here":/rev -w /lf lfphys-viz "$@"
