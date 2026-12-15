#!/bin/sh
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
# Review R-E1, check S1: r12's runs with the engine of HEAD (snapshot head/) and after step E (snapshot snap/), two
# processes, then the comparison. Usage: r12_static_same.sh <work dir with head/ and snap/> <review dir>
set -e
W=$1; R=$2
"$R/scripts/run.sh" s1head "$W/head" "$R" python /rev/scripts/r12_static_same.py --out /rev/out/r12_head.npz
"$R/scripts/run.sh" s1new "$W/snap" "$R" python /rev/scripts/r12_static_same.py --out /rev/out/r12_new.npz
"$R/scripts/run.sh" s1cmp "$W/snap" "$R" python /rev/scripts/r12_static_same.py --compare /rev/out/r12_head.npz /rev/out/r12_new.npz
