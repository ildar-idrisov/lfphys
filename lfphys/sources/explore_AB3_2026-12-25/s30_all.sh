#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# s30_all.sh : every prototype script of the S30 design in one container, each output beside it
cd "$(dirname "$0")" || exit 1
r() { n=$1; s=$2; shift 2; python -u $s "$@" > $n.txt.part 2>&1; echo "exit $? $n"; mv $n.txt.part $n.txt; }
r s30_common s30_common.py
r s30_wires s30_wires.py
r s30_lift s30_lift.py
r s30_motor s30_motor.py
r s30_beam s30_beam.py --igrf igrf14coeffs.txt
r s30_budgets s30_budgets.py
r s30_wirebow s30_wirebow.py
r s30_force s30_force.py
# igrf14coeffs.txt (IAGA / NOAA NCEI) is not in the repository: sources_checked.txt has its hash
