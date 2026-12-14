# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): peak resident memory of one r01_tdab.py run (a ramp, so that the gauge phases
are recomputed) on the grids lambda/5 and lambda/8, a short time only (the arrays are all allocated at the start).

Usage (Docker): python -I r01_mem.py
"""
import argparse
import os
import resource
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    code = ("import sys, resource; sys.path.insert(0, %r); import r01_tdab as R; "
            "a = R.parser().parse_args(['--case', 'ramp', '--t_max', '0.3', '--h', sys.argv[1]]); r = R.run(a); "
            "print('h', sys.argv[1], 'grid', r['grid'], 'points', r['points'], 'peak RSS %%.0f MB' %% "
            "(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))") % HERE
    for h in ("0.2", "0.125"):
        out = subprocess.run([sys.executable, "-c", code, h], capture_output=True, text=True, check=True)
        print(out.stdout.strip())


if __name__ == "__main__":
    main()
