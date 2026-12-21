#!/bin/bash
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
#
# Processing of review RFC: the response's checks, each in Docker (image lfphys-viz, CPU, 2 CPUs, 4 GB), run as the
# caller, from the repository root mounted read-only at /lf (the mutants on a copy of it, mounted read-write).
#
#   response_checks/run.sh REPO SCRATCH [tests|mutants|e2e|matrix|probes|schedule|actionlint|all]
#
# REPO: the repository root; SCRATCH: an empty folder outside it (a copy of REPO for the mutants, the end-to-end run's
# recordings). The outputs go to this folder (response_checks/*.txt). Light runs: under 2 minutes each, s03_projectile
# the only real world recorded (about 3 minutes in all). CPUSET (optional): the CPUs the containers may use.
set -euo pipefail
if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] || [ $# -lt 2 ]; then
  sed -n '4,12p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi
REPO=$(cd "$1" && pwd); SCRATCH=$(mkdir -p "$2" && cd "$2" && pwd); WHAT=${3:-all}
HERE=$(cd "$(dirname "$0")" && pwd)
REL=${HERE#"$REPO"/}   # this folder relative to the repository root
D=(docker run --rm --memory 4g --cpus 2 ${CPUSET:+--cpuset-cpus "$CPUSET"} -e LFPHYS_NO_GPU=1 -e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp
   -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)")
if [ "$WHAT" = tests ] || [ "$WHAT" = all ]; then
  "${D[@]}" --name lf-pfc-tests -v "$REPO:/lf:ro" -w /lf/visualizations lfphys-viz python3 -m pytest -q \
    -p no:cacheprovider tests/test_site_parts.py tests/test_recorder.py > "$HERE/tests_parts_recorder.txt" 2>&1 || true
  "${D[@]}" --name lf-pfc-site -v "$REPO:/lf:ro" -w /lf/visualizations lfphys-viz python3 -m pytest -q \
    -p no:cacheprovider -rf tests/test_site_build.py tests/test_site_registry.py > "$HERE/tests_site.txt" 2>&1 || true
fi
if [ "$WHAT" = mutants ] || [ "$WHAT" = all ]; then
  rm -rf "$SCRATCH/copy" && mkdir -p "$SCRATCH/copy"
  (cd "$REPO" && tar --exclude=.git --exclude=visualizations/recordings --exclude=visualizations/runs \
     --exclude=__pycache__ -cf - .) | tar -xf - -C "$SCRATCH/copy"
  "${D[@]}" --name lf-pfc-mut -v "$SCRATCH/copy:/lf" -w /lf lfphys-viz \
    python3 "$REL/../scripts/rfc_mutants.py" --root /lf > "$HERE/rfc_mutants_rerun.txt" 2>&1
  "${D[@]}" --name lf-pfc-mut2 -v "$SCRATCH/copy:/lf" -w /lf lfphys-viz \
    python3 "$REL/pfc_mutants.py" --root /lf > "$HERE/pfc_mutants.txt" 2>&1
fi
if [ "$WHAT" = e2e ] || [ "$WHAT" = all ]; then
  mkdir -p "$SCRATCH/e2e"
  "${D[@]}" --name lf-pfc-e2e -v "$REPO:/lf:ro" -v "$SCRATCH/e2e:/work" -w /lf/visualizations lfphys-viz \
    python3 "/lf/$REL/../scripts/rfc_e2e.py" --world s03_projectile --work /work/s03 --jobs 2 --worker-mem-gb 10 \
    > "$HERE/e2e_s03_projectile.txt" 2>&1
fi
if [ "$WHAT" = matrix ] || [ "$WHAT" = all ]; then
  for r in stale all; do
    "${D[@]}" --name lf-pfc-plan -v "$REPO:/lf:ro" -w /lf/visualizations lfphys-viz \
      python3 site/plan.py --matrix --rerecord "$r" > "$HERE/plan_matrix_$r.json" 2> "$HERE/plan_matrix_$r.err"
  done
  "${D[@]}" --name lf-pfc-cmp -v "$REPO:/lf:ro" -w "/lf/$REL" lfphys-viz \
    python3 pfc_matrix_compare.py > "$HERE/pfc_matrix_compare.txt" 2>&1
fi
if [ "$WHAT" = probes ] || [ "$WHAT" = all ]; then   # after matrix: the review's probes on the processed tree
  mkdir -p "$SCRATCH/probes"
  "${D[@]}" --name lf-pfc-probes -v "$REPO:/lf:ro" -v "$SCRATCH/probes:/work" -w /lf/visualizations lfphys-viz \
    python3 "/lf/$REL/../scripts/rfc_merge_probes.py" --work /work/p --matrix "/lf/$REL/plan_matrix_stale.json" \
    > "$HERE/rfc_merge_probes_rerun.txt" 2>&1
fi
if [ "$WHAT" = schedule ] || [ "$WHAT" = all ]; then   # after matrix: the review's schedule with this MINUTES
  "${D[@]}" --name lf-pfc-sched -v "$REPO:/lf:ro" -w /lf/visualizations lfphys-viz \
    python3 "/lf/$REL/../scripts/rfc_schedule.py" --matrix "/lf/$REL/plan_matrix_stale.json" \
    --jobs "/lf/$REL/../out/ci_run_49668654829_record_jobs.json" > "$HERE/rfc_schedule_rerun.txt" 2>&1
fi
if [ "$WHAT" = actionlint ] || [ "$WHAT" = all ]; then
  docker run --rm --name lf-pfc-al --memory 1g --cpus 1 --user "$(id -u):$(id -g)" -v "$REPO:/repo:ro" \
    -w /repo rhysd/actionlint:1.7.7 -no-color .github/workflows/pages.yml > "$HERE/actionlint.txt" 2>&1 \
    && echo "actionlint 1.7.7: clean (exit 0)" >> "$HERE/actionlint.txt"
fi
